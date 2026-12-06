"""Optional assistant-side review of successive resource_coherence snapshots.
Never edits, merges, publishes or establishes native activation.
"""
import argparse
import json
from pathlib import Path
from collections import defaultdict, deque
from resource_coherence import audit, fingerprint

SCHEMA = 'rp-aice.universe-maintenance/v1'
MAX_BYTES = 24 * 1024 * 1024


def _fact_key(claim, resources):
    r = resources[claim['resource']]
    return (r['world'], r['branch'], claim['subject'], claim['property'], claim['epoch'])


def _inventory(snapshot, complete):
    resources = snapshot['resources']
    duplicates, facts = defaultdict(list), defaultdict(list)
    missing, cross = [], []
    reverse = defaultdict(set)
    degree = dict.fromkeys(resources, 0)
    for rid, row in sorted(resources.items()):
        duplicates[(row['world'], row['branch'], row['kind'], row['sha256'])].append(rid)
        for dep in sorted(row['requires']):
            reverse[dep].add(rid)
            if dep not in resources:
                missing.append({'resource':rid,'requires':dep,'status':'absent_from_declared_complete_inventory' if complete else 'not_supplied'})
                continue
            degree[rid] += 1
            if (row['world'], row['branch']) != (resources[dep]['world'], resources[dep]['branch']):
                cross.append({'resource':rid,'requires':dep})
    q = deque(sorted(r for r in degree if not degree[r]))
    while q:
        for consumer in sorted(reverse[q.popleft()]):
            degree[consumer] -= 1
            if degree[consumer] == 0:
                q.append(consumer)
    for claim in snapshot['claims']:
        if claim['status'] == 'fact':
            facts[_fact_key(claim, resources)].append(claim)
    conflicts, primaries = [], []
    for key, rows in sorted(facts.items()):
        if len({c['value'] for c in rows}) > 1:
            conflicts.append({'key':list(key),'claims':sorted(c['id'] for c in rows),'resources':sorted({c['resource'] for c in rows})})
        primary = [c for c in rows if c['role'] == 'primary']
        if len({c['resource'] for c in primary}) > 1:
            primaries.append({'key':list(key),'claims':sorted(c['id'] for c in primary),'resources':sorted({c['resource'] for c in primary})})
    return dict(missing_dependencies=missing, cross_scope_dependencies=cross,
                cycle_or_downstream=sorted(r for r in degree if degree[r]),
                exact_duplicate_candidates=sorted(v for v in duplicates.values() if len(v)>1),
                fact_conflicts=conflicts, multiple_primary_candidates=primaries, inventory_complete_declared=complete), reverse, facts


def _closure(roots, reverse):
    seen=set(roots); q=deque(sorted(seen))
    while q:
        for consumer in sorted(reverse[q.popleft()] - seen):
            seen.add(consumer); q.append(consumer)
    return seen


def compare(request):
    """Use the existing graph audit on both source-bound snapshots.
    Completeness is caller-declared, and fact conflicts are editorial candidates
    across the supplied canon, not claims about simultaneous model context.
    """
    if not isinstance(request,dict) or set(request) != {'schema','before','after','before_sha256','after_sha256','inventory_complete'} or request['schema']!=SCHEMA:
        raise ValueError('Invalid universe maintenance request')
    if len(json.dumps(request, ensure_ascii=False, allow_nan=False, separators=(',',':')).encode('utf-8')) > MAX_BYTES:
        raise ValueError('Local input bound exceeded')
    coverage=request['inventory_complete']
    if not isinstance(coverage,dict) or set(coverage)!={'before','after'} or any(type(v) is not bool for v in coverage.values()):
        raise ValueError('Explicit inventory coverage required')
    before, after = request['before'], request['after']
    # Audit validates resource and claim bounds, exact fields and profile references.
    ba, aa = audit(before), audit(after)
    if ba['request_sha256'] != request['before_sha256'] or aa['request_sha256'] != request['after_sha256']:
        raise ValueError('Stale snapshot digest')
    bi, br, bf = _inventory(before, coverage['before'])
    ai, ar, af = _inventory(after, coverage['after'])
    b, a = before['resources'], after['resources']
    only_b, only_a = b.keys()-a.keys(), a.keys()-b.keys()
    changed={r for r in a.keys() & b.keys() if fingerprint(a[r])!=fingerprint(b[r])}
    scope_changes={r for r in changed if any(a[r][k]!=b[r][k] for k in ('world','branch','kind'))}
    bc={c['id']:c for c in before['claims']}; ac={c['id']:c for c in after['claims']}
    changed_claims={k for k in bc.keys()|ac.keys() if bc.get(k)!=ac.get(k)}
    claim_resources=set(); fact_keys=set()
    for claims, resources in ((bc,b),(ac,a)):
        for cid,c in claims.items():
            if cid in changed_claims:
                claim_resources.add(c['resource'])
            if c['status']=='fact' and (cid in changed_claims or c['resource'] in changed|only_b|only_a):
                fact_keys.add(_fact_key(c,resources))
    related={c['resource'] for index in (bf,af) for k in fact_keys for c in index.get(k,[])}
    roots=changed|only_b|only_a|claim_resources|related
    # Separate old/new traversal avoids inventing a dependency path that never existed.
    affected=_closure(roots,br)|_closure(roots,ar)
    bp={p['id']:p for p in before['profiles']}; ap={p['id']:p for p in after['profiles']}
    affected_profiles={pid for pid in bp.keys()|ap.keys() if bp.get(pid)!=ap.get(pid)}
    affected_profiles.update(pid for index in (bp,ap) for pid,p in index.items() if affected.intersection(p['active']))
    return {'schema':SCHEMA,'request_sha256':fingerprint(request),'before_sha256':ba['request_sha256'],'after_sha256':aa['request_sha256'],
            'added':sorted(only_a) if coverage['before'] else [], 'newly_supplied':sorted(only_a) if not coverage['before'] else [],
            'removed':sorted(only_b) if coverage['after'] else [], 'not_supplied_after':sorted(only_b) if not coverage['after'] else [],
            'changed_resources':sorted(changed),'scope_or_kind_changes':sorted(scope_changes),
            'changed_claim_resources':sorted(claim_resources),'related_fact_resources':sorted(related),
            'affected_resources':sorted(affected),'affected_profiles':sorted(affected_profiles),
            'before_inventory':bi,'after_inventory':ai,'before_audit':ba,'after_audit':aa,
            'semantic_verified':False,'native_verified':False,'automatic_merge':False,'status':'candidate_requires_review'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('request',type=Path)
    args=parser.parse_args()
    try:
        if not args.request.is_file():
            raise ValueError('Expected regular input file')
        with args.request.open('rb') as f:
            raw=f.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:
            raise ValueError('Local input bound exceeded')
        result=compare(json.loads(raw.decode('utf-8-sig')))
    except (ValueError,TypeError,KeyError,OSError,RecursionError) as exc:
        parser.error(str(exc))
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()
