"""Offline audit of creator-declared native observations. No remote verification."""
from datetime import date
import re

PLATFORM='saucepan'
CASES={'companion_roundtrip': {'kinds': ['companion']},
 'lorebook_roundtrip': {'kinds': ['lorebook']},
 'playbook_roundtrip': {'kinds': ['playbook']},
 'collection_roundtrip': {'kinds': ['collection']},
 'opening_behavior': {'kinds': ['companion']},
 'semantic_retrieval': {'kinds': ['companion', 'lorebook'],
                        'requires': ['lorebook']},
 'playbook_state': {'kinds': ['companion', 'playbook'],
                    'requires': ['playbook']},
 'playbook_replay': {'kinds': ['companion', 'playbook'],
                     'requires': ['playbook']},
 'playbook_isolation': {'kinds': ['companion', 'playbook'],
                        'requires': ['playbook']},
 'attachment_integration': {'kinds': ['companion',
                                      'lorebook',
                                      'playbook',
                                      'collection'],
                            'requires': ['companion']}}

_HEX=re.compile(r'[0-9a-f]{64}\Z')
_ID=re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,79}\Z')
_UNKNOWN={'unknown','tbd','todo','n/a','pending','replace me'}

def specified(v):return isinstance(v,str) and bool(v.strip()) and v.strip().casefold() not in _UNKNOWN

def identity(v):return isinstance(v,str) and bool(_ID.fullmatch(v))

def hash_ok(v):return isinstance(v,str) and bool(_HEX.fullmatch(v))

def audit_acceptance(report):
    errors=[];scope={};results={};resources={};scoped_cases=set()
    def error(path,msg):errors.append({'path':path,'message':msg})
    def obj(value,path):
        if isinstance(value,dict):return value
        error(path,'Expected object');return {}
    def arr(value,path):
        if isinstance(value,list):return value
        error(path,'Expected array');return []
    d=obj(report,'$')
    if d.get('schema')!='rp-aice.native-evidence/v1':error('schema','Expected evidence worksheet v1')
    target=obj(d.get('target'),'target')
    if target.get('platform')!=PLATFORM:error('target.platform','Incorrect platform')
    for key in ('deployment','configuration'):
        if not specified(target.get(key)):error('target.'+key,'Explicit observed deployment/configuration required')
    try:
        observed=target.get('observed_at');parsed=date.fromisoformat(observed)
        if parsed.isoformat()!=observed:raise ValueError('Noncanonical date')
    except (ValueError,TypeError):error('target.observed_at','Expected ISO observation date')
    kinds={k for row in CASES.values() for k in row['kinds']}
    for i,(ident,row) in enumerate(obj(d.get('resources'),'resources').items()):
        p=f'resources[{i}]'
        if not identity(ident):error(p,'Use a stable local resource ID');continue
        row=obj(row,p);kind=row.get('kind');sha=row.get('sha256')
        if not isinstance(kind,str) or kind not in kinds or not hash_ok(sha):error(p,'Expected supported resource kind and lowercase SHA-256 snapshot');continue
        resources[ident]=row
    if not resources:error('resources','At least one resource snapshot required')
    for i,row in enumerate(arr(d.get('scope'),'scope')):
        p=f'scope[{i}]';row=obj(row,p);ident=row.get('id');case=row.get('case');refs=row.get('resources')
        if not identity(ident) or ident in scope:error(p+'.id','Invalid or duplicate trial ID');continue
        if not isinstance(case,str) or case not in CASES:error(p+'.case','Unknown native case');continue
        if not isinstance(refs,list) or not refs or any(not identity(x) or x not in resources for x in refs) or len(set(refs))!=len(refs):error(p+'.resources','Declare unique known resource snapshots');continue
        if not all(resources[x]['kind'] in CASES[case]['kinds'] for x in refs):error(p+'.resources','Resource kind outside case scope');continue
        if not set(CASES[case].get('requires',()))<= {resources[x]['kind'] for x in refs}:error(p+'.resources','Missing required resource kinds for integration case');continue
        scope[ident]={x:resources[x]['sha256'] for x in refs};scoped_cases.add(case)
    if not scope:error('scope','Declare at least one applicable trial')
    for i,row in enumerate(arr(d.get('results'),'results')):
        p=f'results[{i}]';row=obj(row,p);ident=row.get('id');status=row.get('status')
        if not identity(ident) or ident not in scope or ident in results:error(p+'.id','Duplicate or unscoped result');continue
        if status not in ('PASS','FAIL','BLOCKED','PENDING'):error(p+'.status','Expected PASS, FAIL, BLOCKED or PENDING');continue
        if status in ('PASS','FAIL'):
            if row.get('method')!='native':error(p+'.method','Native PASS/FAIL requires native observation, not offline evidence')
            if row.get('resource_hashes')!=scope[ident]:error(p+'.resource_hashes','Evidence must bind to declared resource snapshots')
            if not specified(row.get('evidence_ref')):error(p+'.evidence_ref','Sanitized evidence reference required')
        if status in ('PASS','FAIL','BLOCKED') and not specified(row.get('observation')):error(p+'.observation','Specific observation or blocker required')
        results[ident]=status
    missing=sorted(scope.keys()-results.keys());pending=sorted(x for x,s in results.items() if s=='PENDING');blocked=sorted(x for x,s in results.items() if s in ('FAIL','BLOCKED'))
    status='invalid' if errors else 'blocked' if blocked else 'incomplete' if missing or pending else 'reported_complete'
    return {'valid':not errors,'status':status,'missing':missing,'pending':pending,'blocked':blocked,'reported_passes':sorted(x for x,s in results.items() if s=='PASS') if not errors else [],'unscoped_cases':sorted(set(CASES)-scoped_cases),'findings':errors,'native_verified':False,'release_authorized':False,'scope':'Validation of declared evidence only; no evidence authentication, content evaluation, or native runtime certification.'}
