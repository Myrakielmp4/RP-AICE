"""Offline review of supplied native acceptance evidence; never a runtime certification."""
from .native import inspect

CASES = tuple(f'N{i:02}' for i in range(1,11))
PROFILE_LIMITS = {'P0':4,'P1':7,'P2':10}
TARGET_FIELDS = ('version','os','api_family','backend','model','tokenizer','configuration')


def _specified(value):
    return isinstance(value,str) and bool(value.strip()) and value.strip().casefold() not in ('unknown','tbd','todo','n/a','pending','replace me')


def audit_acceptance(report):
    errors=[]; scoped=set(); results={}
    def error(path, message): errors.append({'path':path,'message':message})
    if not isinstance(report,dict):
        error('$','Expected report object'); report={}
    profile=report.get('profile')
    limit=PROFILE_LIMITS.get(profile) if isinstance(profile,str) else None
    if limit is None:error('profile','Expected P0, P1 or P2')
    target=report.get('target')
    if not isinstance(target,dict): error('target','Expected target configuration object');target={}
    for key in TARGET_FIELDS:
        if not _specified(target.get(key)):error('target.'+key,'Explicit target information required')
    if target.get('api_family') not in ('chat_completion','text_completion'):error('target.api_family','Use one API family per report')
    scope=report.get('scope')
    if not isinstance(scope,list):error('scope','Expected array of case IDs');scope=[]
    for i,c in enumerate(scope):
        if not isinstance(c,str) or c not in CASES: error(f'scope[{i}]','Unknown case ID');continue
        if c in scoped:error(f'scope[{i}]','Duplicate case ID')
        if limit is not None and CASES.index(c)>=limit:error(f'scope[{i}]','Case outside selected profile')
        scoped.add(c)
    if not {'N01','N04'}<=scoped:error('scope','Baseline N01 and N04 required')
    if profile=='P1' and not scoped.intersection(CASES[4:7]):error('scope','P1 requires a configured native case')
    if profile=='P2' and 'N08' not in scoped:error('scope','P2 requires manual Quick Reply case N08')
    rows=report.get('results')
    if not isinstance(rows,list):error('results','Expected result array');rows=[]
    for i,row in enumerate(rows):
        p=f'results[{i}]'
        if not isinstance(row,dict):error(p,'Expected result object');continue
        c=row.get('id');s=row.get('status')
        if not isinstance(c,str) or c not in scoped:error(p+'.id','Case outside declared scope');continue
        if c in results:error(p+'.id','Duplicate result');continue
        if s not in ('PASS','FAIL','BLOCKED','PENDING'):error(p+'.status','Expected PASS, FAIL, BLOCKED or PENDING');continue
        if s=='PASS':
            if row.get('method')!='native':error(p+'.method','PASS requires native observation, not offline evidence')
            for k in ('observation','evidence_ref'):
                if not _specified(row.get(k)):error(p+'.'+k,'Native PASS requires explicit evidence reference and observation')
        if s in ('FAIL','BLOCKED') and not _specified(row.get('observation')):error(p+'.observation','Explain failure or blocker')
        results[c]=s
    missing=sorted(scoped-results.keys()); pending=sorted(c for c,s in results.items() if s=='PENDING'); blocked=sorted(c for c,s in results.items() if s in ('FAIL','BLOCKED'))
    status='invalid' if errors else 'blocked' if blocked else 'incomplete' if missing or pending else 'reported_complete'
    return {'valid':not errors,'status':status,'missing':missing,'pending':pending,'blocked':blocked,'reported_passes':sorted(c for c,s in results.items() if s=='PASS'),'unscoped':sorted(set(CASES)-scoped),'findings':errors,'native_verified':False,'stable_release_authorized':False}


def compare_native(before,after,*,limit=200):
    """Strict same-kind JSON comparison: no normalization or compatibility inference."""
    a,b=inspect(before),inspect(after)
    allowed=('card-v1','card-v2','card-v3','world-info')
    if not a['valid'] or not b['valid'] or a['kind']!=b['kind'] or a['kind'] not in allowed:
        return {'valid':False,'status':'invalid','differences':[],'message':'Expected two valid same-kind native cards or World Info objects'}
    changes=[]; count=0
    def change(path,kind):
        nonlocal count
        count+=1
        if len(changes)<limit:changes.append({'path':path,'change':kind})
    def walk(x,y,path):
        if type(x) is not type(y):change(path,'type_changed');return
        if isinstance(x,dict):
            for k in sorted(x.keys()|y.keys()):
                p=path+'/'+k.replace('~','~0').replace('/','~1')
                if k not in x:change(p,'added')
                elif k not in y:change(p,'removed')
                else:walk(x[k],y[k],p)
        elif isinstance(x,list):
            for i in range(max(len(x),len(y))):
                p=path+'/'+str(i)
                if i>=len(x):change(p,'added')
                elif i>=len(y):change(p,'removed')
                else:walk(x[i],y[i],p)
        elif x!=y:change(path,'changed')
    walk(before,after,'')
    return {'valid':True,'status':'different' if count else 'identical','kind':a['kind'],'difference_count':count,'truncated':count>len(changes),'differences':changes,'native_verified':False}
