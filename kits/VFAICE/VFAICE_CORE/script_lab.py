"""Read-only evidence review; never execute supplied scriptSource or claim native tests."""
import json
from .editor import issue

SCHEMA='vfaice.script-observations/v1'
EVENTS={'normal','first','regenerate','edit','delete','branch','gap'}
STATUSES={'executed','skipped','unavailable'}
MAX_ROWS=500  # local workbench guard, NOT a platform limit
MAX_BYTES=8_000_000

def _encoded(v):
    return json.dumps(v,ensure_ascii=False,allow_nan=False,separators=(',',':'),sort_keys=True).encode('utf-8')

def _same(a,b):
    if type(a) in (int,float) and type(b) in (int,float):return a==b
    if type(a) is not type(b):return False
    if isinstance(a,dict):return a.keys()==b.keys() and all(_same(a[k],b[k]) for k in a)
    if isinstance(a,list):return len(a)==len(b) and all(_same(x,y) for x,y in zip(a,b))
    return a==b

def audit_script_trace(data):
    if not isinstance(data,dict) or data.get('schema')!=SCHEMA:raise ValueError('Expected '+SCHEMA)
    rows=data.get('observations')
    if not isinstance(rows,list) or not 1<=len(rows)<=MAX_ROWS:raise ValueError('Expected 1–500 observations (local guard).')
    if len(_encoded(data))>MAX_BYTES:raise ValueError('Observation file exceeds local size guard.')
    budgets=data.get('budgets',{})
    if not isinstance(budgets,dict) or any(k not in ('text_bytes','state_bytes') or type(v) is not int or v<0 for k,v in budgets.items()):raise ValueError('Budgets are optional author-selected nonnegative integer byte limits.')
    findings=[]; states={}; streams=set(); counts=dict(executed=0,skipped=0,unavailable=0); matched=0; observed=0; measurements=[]
    def warn(code,path,message):findings.append(issue(code,path,'warning',message))
    for i,r in enumerate(rows):
        path=f'observations.{i}'
        if not isinstance(r,dict):raise ValueError('Expected observation object.')
        ids=tuple(r.get(k) for k in ('chat','entry','branch'))
        if any(not isinstance(k,str) or not k.strip() or len(k)>120 for k in ids):raise ValueError('Supply nonempty synthetic chat/entry/branch labels (120 char local guard).')
        event=r.get('event'); status=r.get('status')
        if not isinstance(event,str) or event not in EVENTS or not isinstance(status,str) or status not in STATUSES:raise ValueError('Unrecognized event/status.')
        streams.add(ids); counts[status]+=1
        if event!='normal' or status=='unavailable':states.pop(ids,None)
        if status!='executed':
            if 'input_state' in r or 'output' in r:warn('nonexecuted_payload',path,'Payload on nonexecuted observation; ignored. Record actual execution separately.')
            continue
        if 'input_state' not in r:warn('input_state_unavailable',path+'.input_state','Input not observed; no transition comparison.')
        else:
            incoming=r['input_state']
            if event=='first' and incoming is not None:warn('first_state_nonnull',path+'.input_state','Template documents null on first invocation; verify scope and capture.')
            if ids in states:
                observed+=1
                if _same(states[ids],incoming):matched+=1
                else:warn('state_mismatch',path+'.input_state','Observed input differs from preceding recorded output in the same contiguous stream; review missing calls or persistence.')
        states.pop(ids,None)
        out=r.get('output')
        if not isinstance(out,dict):warn('output_unavailable',path+'.output','Return object not observed; do not infer from model prose.');continue
        valid_text=isinstance(out.get('text'),str)
        if not valid_text:warn('output_text_type',path+'.output.text','Documented return text is a string.')
        if 'state' not in out:warn('output_state_missing',path+'.output.state','State missing; distinct from explicit null.')
        m={'observation':i,'text_bytes':len(out['text'].encode('utf-8')) if valid_text else None,'state_bytes':len(_encoded(out['state'])) if 'state' in out else None}
        measurements.append(m)
        for k in ('text_bytes','state_bytes'):
            if k in budgets and m[k] is not None and m[k]>budgets[k]:warn('local_'+k.replace('_bytes','_budget'),path+'.output',f'Exceeds author-selected {k} budget; not a platform limit.')
        # Only a complete observed return qualifies as prior state evidence.
        if valid_text and 'state' in out:states[ids]=out['state']
    return {'schema':'vfaice.script-observation-audit/v1','status':'reviewable','counts':counts,'streams':len(streams),'compared_transitions':observed,'matched_transitions':matched,'measurements':measurements,'findings':findings,'runtime_verified':False,'platform_limits_verified':False,'interpretation':'Caller-supplied observations only. Continuity comparisons exclude declared lifecycle boundaries and gaps; no execution, isolation guarantee or server validation.'}

def make_script_lab():
    """Two inert synthetic test entries, not a simulator or production script engine."""
    entries=[]
    for label in ('A','B'):
        source='''function run(context) {
  const owner = "LABEL";
  const prior = context && context.state;
  const valid = prior && prior.owner === owner && Number.isSafeInteger(prior.count) && prior.count >= 0;
  const input = prior === null ? "null" : valid ? "own" : prior && typeof prior.owner === "string" && prior.owner !== owner ? "foreign" : "invalid";
  const count = valid ? Math.min(prior.count + 1, 1000000) : 1;
  return { text: "[VFAICE LAB " + owner + ": " + count + "; input=" + input + "]", state: { owner: owner, count: count } };
}
'''.replace('LABEL',label)
        entries.append(dict(title='VFAICE Lab '+label,content='',contentKind='script',scriptSource=source,activation='constant',keys=[],probability=100,minMessages=0,priority=3,revealMinCloseness=0,position=len(entries),enabled=True))
    return dict(schema='vflip_lorebook_v1',schema_version=1,name='VFAICE — Private Script Lab',description='Disposable synthetic test only. Do not publish.',scan_depth=None,token_budget=None,min_activations=None,max_recursion_steps=None,entries=entries)
