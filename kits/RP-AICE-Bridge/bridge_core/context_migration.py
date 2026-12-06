"""Source-bound contextual migration review, not a native converter or runtime."""
import json
from pathlib import Path
from context_placement import audit, compare, digest, require, text, rows, SCENARIOS
from .migration_ledger import audit as audit_mapping, _resolve
from .trace_audit import ROUTES
from .native import strict_load

SCHEMA = 'rp-aice.context-migration/v1'
MAX_BYTES = 48 * 1024 * 1024


def _object(obj, required, optional=()):
    require(isinstance(obj, dict) and set(required) <= set(obj) <= set(required) | set(optional), 'Invalid context migration object fields')


def _pointer(identifier):
    return '/' + identifier.replace('~','~0').replace('/','~1')


def _availability(p, name, ident):
    c = p['cases'][name]
    if ident in c['active']:
        return 'active'
    if ident in c['unknown'] or not c['complete']:
        return 'unknown'
    return 'absent'


def _evidence(raw, resources):
    if raw is None:
        return None
    _object(raw, ('artifact','artifact_sha256','bindings'))
    artifact = raw['artifact']
    require(isinstance(artifact, dict) and digest(artifact) == raw['artifact_sha256'], 'Stale or invalid supplied artifact snapshot')
    seen = set()
    for link in rows(raw['bindings']):
        _object(link, ('resource','pointer','start'))
        ident, start = link['resource'], link['start']
        require(text(ident) and ident in resources and ident not in seen and type(start) is int and start >= 0, 'Invalid artifact binding')
        value = _resolve(artifact, link['pointer']); body = resources[ident]['text']
        require(isinstance(value, str) and start <= len(value) and value[start:start+len(body)] == body, 'Artifact binding does not match exact resource span')
        seen.add(ident)
    return {'artifact_sha256':raw['artifact_sha256'],'bound_resources':len(seen),'unbound_resources':sorted(set(resources)-seen),'bindings_sha256':digest(raw['bindings']),'native_verified':False}


def review_migration(request):
    _object(request, ('schema','source','destination','mapping_rows'), ('mapping_review',))
    require(request['schema'] == SCHEMA, 'Invalid context migration schema')
    require(len(json.dumps(request, ensure_ascii=False, allow_nan=False).encode('utf-8')) <= MAX_BYTES, 'Context migration request exceeds local bound')
    reports, tools, placements, resources, evidence = {}, {}, {}, {}, {}
    for name in ('source','destination'):
        side = request[name]; _object(side, ('tool','placement'), ('evidence',))
        tool = side['tool']; require(isinstance(tool,str) and tool in ROUTES, 'Unknown specialist tool')
        p = side['placement']; reports[name] = audit(p); tools[name] = tool; placements[name] = p
        resources[name] = {r['id']:r for r in p['resources']}
        evidence[name] = _evidence(side.get('evidence'), resources[name])
    require(tools['source'] != tools['destination'], 'Use same-platform placement comparison for revisions')
    a,b = placements['source'],placements['destination']
    require(all(a['scope'][k] == b['scope'][k] for k in ('world','branch','consumer')), 'Compare the same logical world, branch and consumer')
    source,target = resources['source'],resources['destination']
    mapping_rows = rows(request['mapping_rows'], 2000)
    # Use the existing coverage ledger on supplied text slices. Whole resource
    # pointers only, so mapping rows identify exact reviewed activation units.
    ptr = [{_pointer(k):k for k in group} for group in (source,target)]
    pairs=[]; source_index={}; target_index={}
    for i,row in enumerate(mapping_rows):
        _object(row, ('source','target','mode'), ('reason',))
        pair=[]
        for name,lookup,index in zip(('source','target'),ptr,(source_index,target_index)):
            vals=row[name]
            require(isinstance(vals,list) and len(vals)<=2000 and all(isinstance(v,str) and v in lookup for v in vals), 'Mapping must use whole supplied resource pointers')
            selected=[lookup[v] for v in vals]
            for ident in selected:
                require(ident not in index, 'Overlapping resource mappings');index[ident]=i
            pair.append(selected)
        pairs.append(pair)
    m={'source':{k:v['text'] for k,v in source.items()},'target':{k:v['text'] for k,v in target.items()},'rows':mapping_rows}
    if 'mapping_review' in request:m['review']=request['mapping_review']
    mapping=audit_mapping(m)
    findings=[]; blocks=set()
    def finding(code, **details):
        findings.append(dict(code=code, **details))
    if not mapping['exact_checks_ok']:
        blocks.add('mapping_exact_mismatch');finding('mapping_exact_mismatch',rows=mapping['exact_failures'])
    if not mapping['coverage_complete']:finding('mapping_incomplete',source=mapping['unmapped_source'],destination=mapping['unmapped_target'])
    if not mapping['review_complete']:finding('mapping_review_incomplete')
    for name in ('source','destination'):
        if evidence[name] is None or evidence[name]['unbound_resources']:
            finding('artifact_binding_incomplete',side=name)
        for f in reports[name]['findings']:
            if name=='destination' and f['code'] in ('required_absent','paid_limit','context_overflow'):
                blocks.add('destination_'+f['code'])
            finding('placement_review',side=name,tool=tools[name],detail=f)
    comparable_cases={}
    for name in SCENARIOS:
        comparable_cases[name] = a['cases'][name]['condition'] == b['cases'][name]['condition']
        if not comparable_cases[name]:finding('case_conditions_differ',case=name)
    for i,(left,right) in enumerate(pairs):
        if not left or not right:
            finding('retained_or_added_slice_review',row=i,source=left,destination=right)
            continue
        if len(left)!=1 or len(right)!=1:
            finding('multi_slice_mapping_review',row=i,source=left,destination=right)
            if any(source[x]['layer'] != 'public' for x in left) and any(target[y]['layer'] == 'public' for y in right):
                finding('public_exposure_review',row=i,scope='multi-slice candidate; no precise exposure inferred')
            continue
        x,y=left[0],right[0]
        xl,yl=source[x]['layer'],target[y]['layer']
        if xl!=yl:
            finding('layer_changed',row=i,source=xl,destination=yl)
            if xl!='public' and yl=='public':finding('public_exposure_review',row=i)
        for name in SCENARIOS:
            if not comparable_cases[name]:continue
            v,w=_availability(a,name,x),_availability(b,name,y)
            if 'unknown' in (v,w):finding('activation_unknown',case=name,row=i,source=v,destination=w)
            elif v!=w: finding('activation_expanded' if w=='active' else 'activation_reduced',case=name,row=i,source=v,destination=w)
    obligations={name:{r['id']:r for r in p['requirements']} for name,p in placements.items()}
    checks=[]
    for ident,x in obligations['source'].items():
        y=obligations['destination'].get(ident)
        row=source_index.get(x['resource']); status='exact_passage'
        if y is None:
            status='missing_destination_requirement';finding(status,requirement=ident)
        elif row is None or row!=target_index.get(y['resource']):
            status='requirement_mapping_unlinked';finding(status,requirement=ident)
        elif x['quote']!=y['quote']:
            status='adaptation_review';finding(status,requirement=ident)
        if y is not None and set(x['cases'])!=set(y['cases']):
            finding('requirement_case_coverage_changed',requirement=ident,source=x['cases'],destination=y['cases'])
        # Narrowing or deleting a destination annotation cannot erase a source
        # obligation. Check the explicitly linked exact passage independently.
        # If the destination requirement is absent, exact one-to-one mapping
        # of the full text is enough to locate the passage, not to certify it.
        linked=None
        if status=='exact_passage':
            linked=y['resource']
        elif y is None and row is not None and mapping_rows[row]['mode']=='exact' and row not in mapping['exact_failures']:
            linked=pairs[row][1][0]
        availability_by_case={}
        for name in SCENARIOS:
            if name not in x['cases']:continue
            availability=(_availability(b,name,linked) if linked is not None and comparable_cases[name] else 'unresolved')
            availability_by_case[name]=availability
            if availability in ('unknown','absent') and (y is None or name not in y['cases']):
                finding('source_requirement_'+availability,requirement=ident,case=name,resource=linked)
                if availability=='absent':blocks.add('destination_source_requirement_absent')
        checks.append({'id':ident,'status':status,'mapping_row':row,'source':x,'destination':y,'source_required_case_availability':availability_by_case,'semantic_equivalence_verified':False})
    for ident in sorted(obligations['destination'].keys()-obligations['source'].keys()):
        finding('destination_added_requirement',requirement=ident)
    # State ownership is deliberately not inferred from equal names, nor do
    # differences prove a native state migration or failure.
    if a['writers'] or b['writers']:
        finding('writer_mapping_review',source=a['writers'],destination=b['writers'])
    budget_comparison=None
    if a['scope']==b['scope'] and a['ledger']['limit']==b['ledger']['limit'] and all(comparable_cases.values()):
        def signature(p):return {r['id']:(r['quote'],frozenset(r['cases'])) for r in p['requirements']}
        if signature(a)==signature(b):
            comparison=compare(a,b)
            budget_comparison={'deltas':comparison['deltas'],'note':comparison['note']}
    return {'schema':'rp-aice.context-migration-report/v1','request_sha256':digest(request),'source_tool':tools['source'],'destination_tool':tools['destination'],'placement':reports,'mapping':mapping,'evidence':evidence,'requirements':checks,'comparable_case_conditions':comparable_cases,'budget_comparison':budget_comparison,'findings':findings,'review_status':'BLOCKED' if blocks else 'PROVISIONAL','block_reasons':sorted(blocks),'handoff':{'source_tool':tools['source'],'destination_tool':tools['destination'],'destination_review_required':True},'native_verified':False,'semantic_equivalence_verified':False,'free_release_certified':False,'interpretation':'Supplied slice and artifact snapshots, reviewer-declared activation and arithmetic only. No native attachment, actual state migration, automatic edit or certification.'}


def read_review(path):
    path=Path(path);require(path.is_file(),'Expected regular input file')
    with path.open('rb') as f:raw=f.read(MAX_BYTES+1)
    require(len(raw)<=MAX_BYTES,'Context migration request exceeds local byte bound')
    try:return review_migration(strict_load(raw.decode('utf-8-sig')))
    except RecursionError as exc:raise ValueError('Review JSON nesting too deep') from exc
