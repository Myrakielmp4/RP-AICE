"""Read-only cross-platform revision planning; no conversion or publication."""
import json
from pathlib import Path
from collections import defaultdict, deque
from resource_coherence import fingerprint
from universe_maintenance import compare
from .migration_ledger import audit as audit_mapping
from .native import strict_load
from .trace_audit import ROUTES

SCHEMA = 'rp-aice.universe-sync/v1'
MAX_BYTES = 48 * 1024 * 1024


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def shape(value, required, optional=()):
    require(isinstance(value, dict) and set(required) <= set(value) <= set(required) | set(optional), 'Invalid universe sync object fields')


def name(value):
    return isinstance(value, str) and bool(value.strip()) and len(value) <= 512


def closure(resources, roots):
    seen=set(roots); queue=deque(roots)
    while queue:
        ident=queue.popleft()
        for dep in resources.get(ident, {}).get('requires', []):
            if dep not in seen:
                seen.add(dep); queue.append(dep)
    return seen


def review(request):
    shape(request, ('schema','maintenance','exports_complete','exports'))
    require(request['schema']==SCHEMA and type(request['exports_complete']) is bool, 'Invalid universe sync schema or coverage')
    require(len(json.dumps(request, ensure_ascii=False, allow_nan=False, separators=(',',':')).encode('utf-8')) <= MAX_BYTES, 'Universe sync input exceeds local bound')
    exports=request['exports']; require(isinstance(exports,list) and len(exports)<=2000, 'Invalid export inventory or local bound')
    maintenance=request['maintenance']; impact=compare(maintenance)
    before,after=(maintenance[k]['resources'] for k in ('before','after'))
    complete=maintenance['inventory_complete']; affected=set(impact['affected_resources']); changed_scope=set(impact['scope_or_kind_changes'])
    conflicts={r for item in impact['after_inventory']['fact_conflicts']+impact['after_inventory']['multiple_primary_candidates'] for r in item['resources']}
    profile_ids=set(impact['affected_profiles']); profiles=defaultdict(set)
    for side in ('before','after'):
        for p in maintenance[side]['profiles']:
            if p['id'] in profile_ids:
                for rid in p['active']: profiles[rid].add(p['id'])
    result=[]; batches=defaultdict(list); groups=defaultdict(list); seen=set()
    for e in exports:
        shape(e, ('id','tool','edition','source_bindings','baseline','baseline_sha256','observed','observed_sha256','mapping_rows'), ('mapping_review',))
        ident,tool=e['id'],e['tool']
        require(name(ident) and ident not in seen and isinstance(tool,str) and tool in ROUTES and name(e['edition']), 'Invalid or duplicate export identity or route')
        seen.add(ident)
        bindings=e['source_bindings']; require(isinstance(bindings,dict) and bool(bindings) and len(bindings)<=512, 'Explicit source bindings required')
        for rid,sha in bindings.items():
            require(name(rid) and rid in before and fingerprint(before[rid])==sha, 'Stale or unknown source binding')
        baseline,observed=e['baseline'],e['observed']
        require(isinstance(baseline,dict) and bool(baseline) and fingerprint(baseline)==e['baseline_sha256'], 'Stale or invalid export baseline')
        require((observed is None and e['observed_sha256'] is None) or (isinstance(observed,dict) and fingerprint(observed)==e['observed_sha256']), 'Stale or invalid export observation')
        require(isinstance(e['mapping_rows'],list) and len(e['mapping_rows'])<=4096, 'Invalid mapping rows or local bound')
        mapping={'source':{rid:before[rid]['fields'] for rid in bindings}, 'target':baseline,'rows':e['mapping_rows']}
        if 'mapping_review' in e: mapping['review']=e['mapping_review']
        mr=audit_mapping(mapping)
        old=closure(before,bindings); new=closure(after,bindings); relevant=old|new
        absent_before=old-before.keys(); absent_after=new-after.keys(); removed=(old & before.keys())-after.keys()
        missing=absent_after|removed
        local_changed=observed is not None and fingerprint(observed)!=fingerprint(baseline)
        impact_ids=affected & relevant; profile_review=sorted({pid for rid in relevant for pid in profiles[rid]})
        scope=changed_scope & relevant
        # Any declared cross-scope dependency or mixed source scope must be reviewed.
        scope_pairs={(before[r]['world'],before[r]['branch']) for r in old if r in before}|{(after[r]['world'],after[r]['branch']) for r in new if r in after}
        mixed_scope=len(scope_pairs)>1
        conflict_ids=conflicts & relevant
        if local_changed: status='reconcile_local_changes'
        elif missing: status='source_removed_review' if complete['after'] and removed else 'source_not_supplied'
        elif scope or mixed_scope: status='scope_review'
        elif not mr['review_complete']: status='mapping_review_required'
        elif conflict_ids: status='canon_review_required'
        elif impact_ids: status='review_for_regeneration'
        elif profile_review: status='context_review_required'
        elif absent_before or observed is None or not all(complete.values()): status='evidence_incomplete'
        else: status='unchanged_in_supplied_inventory'
        entry={'id':ident,'tool':tool,'edition':e['edition'],'status':status,'source_affected':bool(impact_ids),'affected_source_ids':sorted(impact_ids), 'source_ids':sorted(bindings),'dependency_ids':sorted(relevant-set(bindings)), 'missing_before':sorted(absent_before),'missing_after':sorted(missing),'removed_from_supplied_after':sorted(removed) if complete['after'] else [], 'scope_changes':sorted(scope),'mixed_scope':mixed_scope,'canon_review_ids':sorted(conflict_ids),'affected_profiles':profile_review,'local_changes':local_changed,'observation_supplied':observed is not None,'baseline_sha256':e['baseline_sha256'],'observed_sha256':e['observed_sha256'],'historical_mapping':mr}
        result.append(entry)
        if status!='unchanged_in_supplied_inventory':
            batches[tool].append(ident)
            groups[(tool,e['edition'])].append(ident)
    return {'schema':SCHEMA,'request_sha256':fingerprint(request),'exports_complete_declared':request['exports_complete'],'maintenance':impact,'exports':result,'batches':{k:sorted(v) for k,v in sorted(batches.items())},'batch_groups':[{'tool':tool,'edition':edition,'exports':sorted(ids)} for (tool,edition),ids in sorted(groups.items())],'review_status':'PROVISIONAL','native_verified':False,'semantic_verified':False,'free_release_certified':False,'automatic_regeneration':False}


def read_review(path):
    path=Path(path)
    require(path.is_file(),'Expected regular input file')
    with path.open('rb') as f: raw=f.read(MAX_BYTES+1)
    require(len(raw)<=MAX_BYTES,'Universe sync input exceeds local bound')
    try: return review(strict_load(raw.decode('utf-8-sig')))
    except (RecursionError,KeyError,UnicodeError) as exc: raise ValueError('Invalid universe sync input') from exc
