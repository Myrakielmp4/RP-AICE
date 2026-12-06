"""Private native candidate inventory. No conversion, publication, execution or file mutation."""
import hashlib
import json
from collections import defaultdict, Counter, deque
from .native import inspect

KINDS = {'card-v1', 'card-v2', 'card-v3', 'world-info', 'quick-reply-v2', 'regex', 'chat-preset'}
FIELDS = {'id', 'kind', 'content', 'target_name', 'requires'}


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _native_name(kind, content):
    if kind.startswith('card-'):
        return content.get('name') if kind == 'card-v1' else content['data'].get('name')
    if kind == 'quick-reply-v2':
        return content.get('name')
    if kind == 'regex':
        return content.get('scriptName')
    return None


def audit_batch(request):
    """Review explicitly supplied native objects and declared in-batch dependencies.

    This is not a loader, converter, dependency discovery engine or runtime test.
    Hashes identify canonical JSON values, not the original file bytes.
    """
    if not isinstance(request, dict) or set(request) != {'items'} or not isinstance(request['items'], list) or not request['items']:
        raise ValueError('Expected nonempty items array')
    records = {}
    for row in request['items']:
        if not isinstance(row, dict) or set(row)-FIELDS or not {'id','kind','content'} <= row.keys():
            raise ValueError('Invalid registry record')
        ident, kind = row['id'], row['kind']
        if not _text(ident) or ident != ident.strip() or ident in records:
            raise ValueError('Invalid or duplicate registry ID')
        if not isinstance(kind, str) or kind not in KINDS:
            raise ValueError('Unsupported native kind; route cross-platform conversion to RP-AICE Bridge')
        if ('target_name' in row and not _text(row['target_name'])) or (kind in {'world-info','chat-preset'} and 'target_name' not in row):
            raise ValueError('Supply explicit target_name for external names')
        deps = row.get('requires', [])
        if not isinstance(deps, list) or any(not _text(x) or x != x.strip() for x in deps) or len(set(deps)) != len(deps) or ident in deps:
            raise ValueError('Invalid declared dependencies')
        records[ident] = row

    results = {}
    hashes, names = defaultdict(list), defaultdict(list)
    for ident,row in records.items():
        content, kind = row['content'],row['kind']
        result = dict(id=ident,kind=kind,status='candidate',issues=[],sha256=None)
        results[ident] = result
        try:
            encoded = json.dumps(content, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode('utf-8')
            result['sha256'] = hashlib.sha256(encoded).hexdigest()
            report = inspect(content)
            valid = report['valid'] and report['kind'] == kind
            warnings = sum(f['level']=='warning' for f in report['findings'])
            errors = sum(f['level']=='error' for f in report['findings'])
            result.update(warning_count=warnings,error_count=errors)
            if not valid:
                result['status']='blocked';result['issues'].append('native_invalid_or_kind_mismatch')
                continue
            if warnings:
                result['status']='review';result['issues'].append('native_warnings')
            target = row.get('target_name') or _native_name(kind,content)
            namespace = 'card' if kind.startswith('card-') else kind
            if _text(target):names[(namespace,target.strip().casefold())].append(ident)
            hashes[(kind,result['sha256'])].append(ident)
        except (ValueError,TypeError,KeyError,AttributeError,OverflowError,RecursionError):
            result['status']='blocked';result['issues'].append('native_validation_failed')

    def flag(ident, code, blocked=False):
        r=results[ident]
        if code not in r['issues']:r['issues'].append(code)
        if blocked:r['status']='blocked'
        elif r['status']!='blocked':r['status']='review'

    for group in hashes.values():
        if len(group)>1:
            for i,ident in enumerate(group):
                flag(ident,'duplicate_payload')
                if i:results[ident]['duplicate_of']=group[0]
    collisions = [group for group in names.values() if len(group)>1]
    for group in collisions:
        for ident in group:flag(ident,'target_name_collision')
    for ident,row in records.items():
        if any(dep not in records for dep in row.get('requires',[])):flag(ident,'missing_dependency',True)
    # Visit each declared dependency once instead of repeatedly scanning all records.
    # Cycles without a blocker remain candidates; no inference about native linkage.
    dependents = defaultdict(list)
    for ident,row in records.items():
        for dep in row.get('requires',[]):
            if dep in records: dependents[dep].append(ident)
    pending = deque(ident for ident,r in results.items() if r['status']=='blocked')
    while pending:
        for ident in dependents[pending.popleft()]:
            if results[ident]['status']!='blocked':
                flag(ident,'blocked_dependency',True)
                pending.append(ident)
    counts=Counter(r['status'] for r in results.values())
    return dict(valid=not counts['blocked'],review_required=bool(counts['review'] or counts['blocked']),
                counts={k:counts[k] for k in ('candidate','review','blocked')},items=list(results.values()),
                name_collisions=collisions,coverage='static native candidates and explicit registry dependencies only; no conversion, import or runtime certification')
