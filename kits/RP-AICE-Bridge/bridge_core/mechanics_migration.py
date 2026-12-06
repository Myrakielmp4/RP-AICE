"""Read-only comparison of supplied scalar lifecycle contracts, not transpilation."""
import json
from pathlib import Path
from mechanics_lifecycle import audit, digest
from .migration_ledger import audit as audit_mapping
from .trace_audit import ROUTES
from .native import strict_load

SCHEMA='rp-aice.mechanics-migration/v1'
MAX_BYTES=72*1024*1024

def require(ok,message):
    if not ok: raise ValueError(message)

def obj(value, required, optional=()):
    require(isinstance(value,dict) and set(required)<=set(value)<=set(required)|set(optional),'Invalid mechanics migration fields')

def text(v): return isinstance(v,str) and bool(v.strip())
def pointer(v): return '/'+v.replace('~','~0').replace('/','~1')
def index(rows): return {r['id']:r for r in rows}
def same(a,b): return type(a) is type(b) and a==b

def review_migration(r):
    obj(r,('schema','source','destination','state_map','artifact_rows','destination_features'),('mapping_review',))
    require(r['schema']==SCHEMA,'Unknown migration schema')
    try: raw=json.dumps(r,ensure_ascii=False,allow_nan=False,sort_keys=True,separators=(',',':')).encode('utf-8')
    except (TypeError,ValueError,UnicodeError,RecursionError) as e: raise ValueError('Invalid request JSON') from e
    require(len(raw)<=MAX_BYTES,'Local migration byte guard exceeded')
    reports={};plans={};tools={}
    for side in ('source','destination'):
        v=r[side];obj(v,('tool','plan'),('observations',))
        require(isinstance(v['tool'],str) and v['tool'] in ROUTES,'Unknown specialist tool')
        tools[side]=v['tool'];plans[side]=v['plan'];reports[side]=audit(v['plan'],v.get('observations'))
    require(tools['source']!=tools['destination'],'Use same-platform lifecycle review for revisions')
    a,b=plans['source'],plans['destination']
    require(all(a['scope'][k]==b['scope'][k] for k in ('world','branch','consumer')),'Mismatched logical scope')
    A,B=index(a['states']),index(b['states']); aa,bb=index(a['artifacts']),index(b['artifacts'])
    findings=[];blocks=set()
    def note(code,block=False,**detail):
        findings.append(dict(code=code,**detail))
        if block:blocks.add(code)
    rows=r['artifact_rows'];require(isinstance(rows,list) and len(rows)<=4000,'Invalid artifact rows')
    ap,bp={pointer(k):k for k in aa},{pointer(k):k for k in bb}
    # Whole-resource pointers, no inferred source identity or activation.
    links={}
    for row in rows:
        obj(row,('source','target','mode'),('reason',))
        for name,lookup in [('source',ap),('target',bp)]:
            require(isinstance(row[name],list) and all(isinstance(p,str) and p in lookup for p in row[name]),'Use whole artifact pointers')
        targets={bp[p] for p in row['target']}
        for p in row['source']:
            require(ap[p] not in links,'Repeated artifact mapping');links[ap[p]]=targets
        if len(row['source'])>1 or len(row['target'])>1:note('artifact_split_merge_review',row=row)
    ledger_request={'source':{k:v['text'] for k,v in aa.items()},'target':{k:v['text'] for k,v in bb.items()},'rows':rows}
    if 'mapping_review' in r:ledger_request['review']=r['mapping_review']
    ledger=audit_mapping(ledger_request)
    if not ledger['exact_checks_ok']:note('artifact_exact_mismatch',True,rows=ledger['exact_failures'])
    if not ledger['coverage_complete']:note('artifact_coverage_incomplete',True,source=ledger['unmapped_source'],destination=ledger['unmapped_target'])
    if not ledger['review_complete']:note('artifact_review_incomplete')
    used_source={s['owner'] for s in A.values() if s['owner'] is not None}|{s['actor'] for c in a['cases'] for s in c['steps']}
    used_target={s['owner'] for s in B.values() if s['owner'] is not None}|{s['actor'] for c in b['cases'] for s in c['steps']}
    for ident in sorted(used_source):
        if not links.get(ident):note('active_source_artifact_unmapped',True,artifact=ident)
    features=r['destination_features'];require(isinstance(features,dict) and set(features)<=set(bb),'Unknown destination artifact')
    for ident in sorted(bb):
        f=features.get(ident)
        if f is None:note('destination_feature_unknown',artifact=ident);continue
        obj(f,('placement','free','evidence'))
        require(f['placement'] in ('code','native_control','narrative','conditional_lore','archive','unknown') and f['free'] in ('verified','partial','unverified','paid') and text(f['evidence']),'Invalid destination feature evidence')
        if f['free']=='paid':
            note('archived_paid_feature' if f['placement']=='archive' and ident not in used_target else 'paid_destination_feature',not(f['placement']=='archive' and ident not in used_target),artifact=ident)
        elif f['free']!='verified':note('free_evidence_unresolved',artifact=ident)
        if f['placement']=='archive' and ident in used_target:note('inactive_destination_artifact',True,artifact=ident)
        if f['placement'] in ('narrative','conditional_lore'):note('narrative_adaptation',artifact=ident)
        elif f['placement']=='unknown':note('destination_placement_unknown',artifact=ident)
    # A preserved copy alone cannot replace an active actor or state owner.
    for ident in sorted(used_source):
        targets=links.get(ident,set())
        if targets and all(features.get(t,{}).get('placement')=='archive' for t in targets):
            note('active_source_artifact_archive_only',True,artifact=ident,targets=sorted(targets))
    m=r['state_map'];require(isinstance(m,dict) and set(m)<=set(A) and all(isinstance(v,str) and v in B for v in m.values()) and len(set(m.values()))==len(m),'Invalid or overlapping state mapping')
    compatible=True
    if set(m)!=set(A) or set(m.values())!=set(B):
        note('state_coverage_incomplete',True,source=sorted(set(A)-set(m)),destination=sorted(set(B)-set(m.values())));compatible=False
    def owner_matches(x,y):return (x is None and y is None) or (x is not None and y is not None and y in links.get(x,set()))
    for x,y in sorted(m.items()):
        u,v=A[x],B[y];fields=('kind','initial','min','max','values','max_bytes')
        differences=[k for k in fields if (k in u)!=(k in v) or k in u and not same(u[k],v[k])]
        if not owner_matches(u['owner'],v['owner']):differences.append('owner')
        if not text(u.get('unit')) or not text(v.get('unit')):
            note('state_unit_unknown',source=x,destination=y);compatible=False
        elif u['unit']!=v['unit']:differences.append('unit')
        if differences:note('state_contract_difference',True,source=x,destination=y,fields=differences);compatible=False
    ac,bc=index(a['cases']),index(b['cases']);comparable=expected_match=observed_match=0
    if set(ac)!=set(bc):note('case_coverage_difference',source_only=sorted(set(ac)-set(bc)),destination_only=sorted(set(bc)-set(ac)))
    same_basis=reports['source']['basis']==reports['destination']['basis']
    if not same_basis:note('observation_basis_difference')
    for cid in sorted(ac.keys() & bc.keys()):
        x,y=ac[cid],bc[cid];sx,sy=x['steps'],y['steps']
        aligned=compatible and x['kind']==y['kind'] and len(sx)==len(sy) and all(all(s.get(k)==t.get(k) for k in ('id','operation','input','event','checkpoint')) and owner_matches(s['actor'],t['actor']) for s,t in zip(sx,sy))
        if not aligned:note('case_not_comparable',case=cid);continue
        comparable+=len(sx);match=True
        for s,t in zip(sx,sy):
            different=[k for k,v in s['expected'].items() if not same(v,t['expected'][m[k]])]
            if different:note('expected_state_difference',True,case=cid,step=s['id'],states=different);match=False
            else:expected_match+=1
        # Conservative whole-case credit only; never infer matched transition from an isolated snapshot.
        if match and same_basis and all(reports[side]['status']=='MATCHED_SUPPLIED' and reports[side]['matched_transitions']==reports[side]['planned_steps'] for side in reports):observed_match+=len(sx)
    for side,report in reports.items():
        if report['status']=='MISMATCH':note(side+'_observation_mismatch',True)
        elif report['status']!='MATCHED_SUPPLIED':note(side+'_observation_incomplete')
    return {'schema':SCHEMA+'-report','review_status':'BLOCKED' if blocks else 'PROVISIONAL','blockers':sorted(blocks),'findings':findings,'source_tool':tools['source'],'destination_tool':tools['destination'],'source_audit':reports['source'],'destination_audit':reports['destination'],'artifact_mapping':ledger,'comparable_steps':comparable,'matching_expected_steps':expected_match,'matching_observed_transitions':observed_match,'native_verified':False,'semantic_equivalence_certified':False,'free_release_certified':False,'scope':'Supplied scalar contracts and snapshots only. No execution, transpilation, native activation, authenticated evidence or release approval.'}

def read_review(path):
    with Path(path).open('rb') as f:raw=f.read(MAX_BYTES+1)
    require(len(raw)<=MAX_BYTES,'Local migration byte guard exceeded')
    try:return review_migration(strict_load(raw.decode('utf-8-sig')))
    except RecursionError as e:raise ValueError('JSON nesting too deep') from e
