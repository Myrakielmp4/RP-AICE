"""Assistant-side, source-bound editing. Neither semantic review nor native import."""
import hashlib
import json
import re
from collections import defaultdict


def digest(fields):
    return hashlib.sha256(json.dumps(fields, sort_keys=True, ensure_ascii=True, separators=(',', ':'), allow_nan=False).encode('ascii')).hexdigest()


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _fields(fields):
    if not isinstance(fields, dict) or not fields or len(fields) > 1024 or any(not _text(k) or not isinstance(v, str) for k,v in fields.items()):
        raise ValueError('Expected nonempty stable field IDs and string values (local maximum 1024)')
    if sum(map(len, fields.values())) > 4_000_000:
        raise ValueError('Local input text bound exceeded')
    return fields


def _shape(value, keys):
    if not isinstance(value, dict) or set(value) != set(keys.split()):
        raise ValueError('Expected exactly: '+keys)


def apply_revision(plan):
    """Apply explicit nonoverlapping codepoint spans atomically to the supplied baseline."""
    _shape(plan, 'scope baseline_sha256 fields edits guards')
    fields = _fields(plan['fields'])
    if not _text(plan['scope']) or digest(fields) != plan['baseline_sha256']:
        raise ValueError('Missing scope or stale baseline digest')
    edits, guards = plan['edits'], plan['guards']
    if not isinstance(edits,list) or not 1 <= len(edits) <= 1024 or not isinstance(guards,list) or len(guards)>4096:
        raise ValueError('Invalid edits/guards (local bounds)')
    grouped = defaultdict(list)
    for e in edits:
        _shape(e, 'field start end before after issue reason')
        f,a,b = e['field'],e['start'],e['end']
        if not _text(f) or f not in fields or type(a) is not int or type(b) is not int or not 0 <= a < b <= len(fields[f]):
            raise ValueError('Invalid field or span')
        if not isinstance(e['before'],str) or not isinstance(e['after'],str) or fields[f][a:b]!=e['before'] or e['before']==e['after'] or not _text(e['issue']) or not _text(e['reason']):
            raise ValueError('Unbound, unchanged or unjustified edit')
        grouped[f].append(e)
    if sum(len(e['after']) for e in edits)>4_000_000:
        raise ValueError('Local replacement text bound exceeded')
    output = dict(fields)
    for f,group in grouped.items():
        chunks=[];cursor=0
        for e in sorted(group,key=lambda e:e['start']):
            if e['start'] < cursor: raise ValueError('Overlapping edits')
            chunks.extend((fields[f][cursor:e['start']],e['after']));cursor=e['end']
        chunks.append(fields[f][cursor:]);output[f]=''.join(chunks)
    _fields(output)
    seen=set()
    for g in guards:
        _shape(g,'field quote')
        f,q=g['field'],g['quote']
        if not _text(f) or f not in fields or not _text(q) or q not in fields[f] or (f,q) in seen:
            raise ValueError('Unbound or duplicate protected literal')
        seen.add((f,q))
        if output[f].count(q) != fields[f].count(q):
            raise ValueError('Protected literal occurrence count changed: '+f)
    deletions=[{'field':e['field'],'start':e['start'],'end':e['end'],'before_sha256':digest(e['before'])} for e in edits if e['before'].strip() and not e['after'].strip()]
    return {'conservation_status':'blocked' if deletions else 'provisional','unreconciled_deletions':deletions,'replacement_allowed':False,'scope':plan['scope'],'baseline_sha256':plan['baseline_sha256'],'result_sha256':digest(output),'fields':output,'changed_fields':sorted(grouped),'issues_to_recheck':sorted({e['issue'] for e in edits}),'semantic_verified':False,'native_verified':False,'status':'candidate_requires_review','edit_count':len(edits)}


def repetition_candidates(fields):
    """Find identical paragraphs in one field only; fenced code excluded conservatively."""
    _fields(fields)
    result=[]
    for f,text in fields.items():
        # Skip entire fields containing fenced code, to avoid interpreting code as prose.
        if re.search(r'(?m)^\s*(?:```|~~~)',text):continue
        groups=defaultdict(list)
        start=0
        for sep in list(re.finditer(r'\r?\n[ \t]*\r?\n',text))+[None]:
            end=sep.start() if sep else len(text)
            raw=text[start:end];q=raw.strip();offset=start+len(raw)-len(raw.lstrip())
            if len(q)>=20: groups[q].append({'start':offset,'end':offset+len(q)})
            if sep:start=sep.end()
        for q,locations in groups.items():
            if len(locations)>1: result.append({'field':f,'quote':q,'locations':locations,'status':'candidate','reason':'Exact repeated paragraph; inspect scope and deliberate reinforcement before editing.'})
    return result
