"""Optional cross-resource coverage audit; not a native converter or semantic proof."""
import re
from .reverse import digest


def _nonblank(x):
    return isinstance(x, str) and bool(x.strip())


def _leaves(value, path):
    if isinstance(value, dict) and value:
        for key, child in value.items():
            if not isinstance(key, str):
                raise ValueError('JSON object keys must be strings')
            yield from _leaves(child, path + '/' + key.replace('~', '~0').replace('/', '~1'))
    elif isinstance(value, list) and value:
        for i, child in enumerate(value):
            yield from _leaves(child, path + '/' + str(i))
    else:
        yield path


def _resolve(root, pointer):
    if not isinstance(pointer, str) or not pointer.startswith('/') or re.search(r'~(?![01])', pointer):
        raise ValueError('Expected non-root JSON pointer')
    value = root
    for token in pointer[1:].split('/'):
        key = token.replace('~1', '/').replace('~0', '~')
        if isinstance(value, dict) and key in value:
            value = value[key]
        elif isinstance(value, list) and re.fullmatch(r'0|[1-9][0-9]*', key) and len(key) <= 16 and int(key) < len(value):
            value = value[int(key)]
        else:
            raise ValueError('Unresolved JSON pointer: ' + pointer)
    return value


def _cover(root, pointers, seen):
    if not isinstance(pointers, list):
        raise ValueError('Expected pointer array')
    values = []
    for pointer in pointers:
        value = _resolve(root, pointer)
        leaves = set(_leaves(value, pointer))
        if seen.intersection(leaves):
            raise ValueError('Overlapping mapping at ' + pointer)
        seen.update(leaves)
        values.append(value)
    return values


def audit(request):
    if not isinstance(request, dict) or set(request) - {'source','target','rows','review'}:
        raise ValueError('Expected source, target, rows and optional review')
    source, target, rows = (request.get(k) for k in ('source','target','rows'))
    if not isinstance(source, dict) or not source or not isinstance(target, dict) or not isinstance(rows, list):
        raise ValueError('Expected nonempty source resource map, target resource map and row array')
    if any(not _nonblank(k) for group in (source, target) for k in group):
        raise ValueError('Resource names must be nonblank strings')
    source_seen, target_seen = set(), set()
    review_rows, exact_failures, retained_rows = [], [], []
    for i, row in enumerate(rows):
        if not isinstance(row, dict) or set(row) - {'source','target','mode','reason'}:
            raise ValueError('Invalid ledger row')
        mode = row.get('mode')
        if mode not in ('exact','adapted','retained','added'):
            raise ValueError('Unknown mapping mode')
        s = _cover(source, row.get('source'), source_seen)
        t = _cover(target, row.get('target'), target_seen)
        if mode == 'exact':
            if len(s) != 1 or len(t) != 1:
                raise ValueError('Exact requires one source and one target pointer')
            if digest(s[0]) != digest(t[0]):
                exact_failures.append(i)
        else:
            if not _nonblank(row.get('reason')):
                raise ValueError('Non-exact mappings require a reason')
            if (bool(s), bool(t)) != {'adapted':(True,True),'retained':(True,False),'added':(False,True)}[mode]:
                raise ValueError('Wrong source/target cardinality for '+mode)
            review_rows.append(i)
            if mode == 'retained':retained_rows.append(i)
    missing_source = sorted({p for k,v in source.items() for p in _leaves(v, '/'+k.replace('~','~0').replace('/','~1'))} - source_seen)
    missing_target = sorted({p for k,v in target.items() for p in _leaves(v, '/'+k.replace('~','~0').replace('/','~1'))} - target_seen)
    fingerprint = digest({'source':source,'target':target,'rows':rows})
    review = request.get('review')
    accepted = False
    if review is not None:
        if not isinstance(review, dict) or set(review) != {'ledger_sha256','accepted_rows','reference'}:
            raise ValueError('Invalid review attestation')
        indices = review['accepted_rows']
        if not isinstance(indices,list) or any(type(i) is not int or i not in review_rows for i in indices) or len(indices)!=len(set(indices)) or not _nonblank(review['reference']):
            raise ValueError('Invalid reviewed rows or reference')
        accepted = review['ledger_sha256'] == fingerprint and set(indices) == set(review_rows)
    coverage = not (missing_source or missing_target)
    return {'schema':'rp-aice-bridge.migration-ledger-report/v1',
            'source_sha256':digest(source),'target_sha256':digest(target),'ledger_sha256':fingerprint,
            'coverage_complete':coverage,'unmapped_source':missing_source,'unmapped_target':missing_target,
            'exact_checks_ok':not exact_failures,'exact_failures':exact_failures,'review_rows':review_rows,
            'review_complete':coverage and not exact_failures and not retained_rows and (not review_rows or accepted),
            'retained_only_rows':retained_rows,
            'conservation_status':'blocked' if missing_source or exact_failures or retained_rows else 'provisional' if review_rows or missing_target else 'mapped_exact',
            'replacement_allowed':False,
            'review_attestation_matched':accepted,'semantic_verified':False,'native_verified':False,
            'scope':'Structural coverage of supplied JSON only. Review attestation is not authenticated. No route build gate replaced; no proof of semantic equivalence, source completeness or native behavior.'}
