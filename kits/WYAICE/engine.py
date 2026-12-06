"""Bounded local design contract; not Wyvern's native JSON schema/runtime."""
from copy import deepcopy
import re, math, operator, json
ID=re.compile(r'[A-Za-z_][A-Za-z0-9_]{0,63}\Z')
OPS={'eq':operator.eq,'ne':operator.ne,'gt':operator.gt,'ge':operator.ge,'lt':operator.lt,'le':operator.le}
PHASES={'before','after','item'}
def require(ok,msg):
 if not ok: raise ValueError(msg)
def fields(x,required,optional=()):
 require(isinstance(x,dict) and set(required)<=set(x)<=set(required)|set(optional),'Invalid fields: '+str(sorted(required)))
def ident(x):require(isinstance(x,str) and ID.fullmatch(x) and x not in {'__proto__','constructor','prototype'},'Invalid stable ID');return x
def text(x):require(isinstance(x,str) and len(x)<=100000,'Expected bounded text');return x
def number(x):return type(x) in (float,int) and abs(x)<=10**12 and math.isfinite(x)
def value(spec,x):
 t=spec['type'];require((t=='number' and number(x)) or (t=='boolean' and type(x) is bool) or (t=='text' and isinstance(x,str)) or (t=='json' and isinstance(x,(dict,list))), 'Wrong value type: '+t)
 if t=='number':
  require(not spec.get('integer',False) or int(x)==x,'Integer required');require(spec.get('min',-10**12)<=x<=spec.get('max',10**12),'Value out of bounds')
 if t=='text':text(x);require(len(x)<=spec.get('max_length',100000),'Text too long')
 if t=='json':require(len(json.dumps(x,allow_nan=False))<=100000,'JSON state too large')
 return deepcopy(x)
def spec(s,variable):
 fields(s,{'type','default'} if variable else {'type'}, {'min','max','integer','hidden','max_length'} if variable else {'min','max','integer','max_length'})
 require(s['type'] in ({'number','boolean','text','json'} if variable else {'number','boolean','text'}),'Unsupported type')
 for k in ('hidden','integer'):
  if k in s:require(type(s[k]) is bool,k+' must be boolean')
 if set(s)&{'min','max','integer'}:
  require(s['type']=='number' and number(s.get('min',-10**12)) and number(s.get('max',10**12)) and s.get('min',-10**12)<=s.get('max',10**12),'Invalid bounds')
 if 'max_length' in s:require(s['type']=='text' and type(s['max_length']) is int and 0<=s['max_length']<=100000,'Invalid text limit')
 if variable:value(s,s['default'])
def condition(c,variables,depth=0):
 require(depth<16 and isinstance(c,dict),'Invalid condition or nesting')
 if set(c) in ({'all'},{'any'},{'not'}):
  k=next(iter(c));xs=[c[k]] if k=='not' else c[k];require(isinstance(xs,list) and 0<len(xs)<=100,'Invalid condition group');[condition(x,variables,depth+1) for x in xs];return
 fields(c,{'var','op','value'});require(c['var'] in variables and c['op'] in OPS,'Unknown variable or operator');s=variables[c['var']];value(s,c['value']);require(c['op'] in ('eq','ne') or s['type']=='number','Ordering requires numeric variable')
def eval_condition(c,state):
 if 'all' in c:return all(eval_condition(x,state) for x in c['all'])
 if 'any' in c:return any(eval_condition(x,state) for x in c['any'])
 if 'not' in c:return not eval_condition(c['not'],state)
 return OPS[c['op']](state[c['var']],c['value'])
def actions(xs,variables,params):
 require(isinstance(xs,list) and 0<len(xs)<=100,'Invalid actions')
 for a in xs:
  require(isinstance(a,dict),'Invalid action');k=a.get('kind')
  if k in ('context','emit'):fields(a,{'kind','text'});text(a['text']);continue
  require(k in ('set','add','toggle'),'Unsupported action');fields(a,{'kind','var'}, {'value','arg','factor'});require(a['var'] in variables,'Unknown action variable');s=variables[a['var']]
  if k=='toggle':require(set(a)=={'kind','var'} and s['type']=='boolean','Invalid toggle');continue
  require(('arg' in a)!=('value' in a),'Provide exactly one literal or argument')
  if k=='add':require(s['type']=='number' and number(a.get('factor',1)),'Invalid numeric add')
  else:require('factor' not in a,'Factor only for add')
  if 'arg' in a:require(a['arg'] in params and params[a['arg']]['type']==s['type'],'Unknown or incompatible argument')
  elif k=='set':value(s,a['value'])
  else:require(number(a['value']),'Expected numeric delta')
def validate_engine(e):
 fields(e,{'schema','host','variables','rules','commands','presets'});require(e['schema']=='wyaice.engine/v1' and e['host'] in ('both','world','character'),'Invalid engine header')
 v=e['variables'];require(isinstance(v,dict) and 0<len(v)<=256,'Invalid variables')
 for k,s in v.items():ident(k);spec(s,True)
 require(isinstance(e['presets'],dict) and len(e['presets'])<=128,'Invalid presets')
 for k,p in e['presets'].items():ident(k);require(isinstance(p,dict) and set(p)<=set(v),'Unknown preset variable');[value(v[i],x) for i,x in p.items()]
 for typ in ('rules','commands'):
  require(isinstance(e[typ],list) and len(e[typ])<=256,'Invalid '+typ);seen=set()
  for r in e[typ]:
   common={'id','when','actions'}
   fields(r,common|({'phase','once'} if typ=='rules' else {'caller','parameters'}),{'enabled'})
   i=ident(r['id']);require(i not in seen,'Duplicate ID');seen.add(i);require(type(r.get('enabled',True)) is bool,'Invalid enabled flag');condition(r['when'],v)
   if typ=='rules':require(r['phase'] in PHASES and type(r['once']) is bool,'Invalid rule phase/once');p={}
   else:
    require(r['caller'] in ('player','narrator','both'),'Invalid caller');p=r['parameters'];require(isinstance(p,dict) and len(p)<=32,'Invalid parameters')
    for k,s in p.items():ident(k);spec(s,False)
   actions(r['actions'],v,p)
 return deepcopy(e)
def initial(e,preset=None):
 state={k:deepcopy(v['default']) for k,v in e['variables'].items()}
 if preset is not None:require(preset in e['presets'],'Unknown preset');state.update(deepcopy(e['presets'][preset]))
 return state
def apply_actions(r,state,variables,args):
 draft=deepcopy(state);messages=[];context=[]
 for a in r['actions']:
  k=a['kind']
  if k in ('emit','context'):(messages if k=='emit' else context).append(a['text']);continue
  name=a['var'];x=args[a['arg']] if 'arg' in a else a.get('value')
  if k=='add':x=draft[name]+x*a.get('factor',1)
  elif k=='toggle':x=not draft[name]
  draft[name]=value(variables[name],x)
 return draft,messages,context
def simulate(engine,steps,preset=None,mode='character'):
 e=validate_engine(engine);require(mode in ('character','world') and e['host'] in ('both',mode),'Incompatible host mode');require(isinstance(steps,list) and len(steps)<=1000,'Invalid steps');v=e['variables'];state=initial(e,preset);once=set();trace=[];passed=True
 for s in steps:
  fields(s,{'phase'},{'command','args','caller','item_success','expect','expect_status'});phase=s['phase'];require(phase in PHASES,'Invalid phase');records=[];messages=[];context=[]
  try:
   if 'command' in s:
    require(phase!='item','Item event is not a command');r=next((x for x in e['commands'] if x['id']==s['command']),None);require(r is not None and r.get('enabled',True),'Unavailable command');require(s.get('caller') in ('player','narrator') and r['caller'] in ('both',s['caller']),'Caller not allowed');p=r['parameters'];a=s.get('args',{});require(isinstance(a,dict) and set(a)==set(p),'Arguments mismatch');a={k:value(p[k],x) for k,x in a.items()};require(eval_condition(r['when'],state),'Condition not met');state,messages,context=apply_actions(r,state,v,a);records.append(r['id'])
   else:
    require(not set(s)&{'args','caller'},'Arguments without command')
    if phase=='item':require(mode=='world' and type(s.get('item_success')) is bool,'Item fixture requires world mode and success flag')
    if phase!='item' or s['item_success']:
     # Local step transaction; no claims about native journal granularity.
     staged=deepcopy(state);seen=set(once)
     for r in e['rules']:
      if not r.get('enabled',True) or r['phase']!=phase or r['id'] in seen or not eval_condition(r['when'],staged):continue
      staged,m,c=apply_actions(r,staged,v,{});messages+=m;context+=c;records.append(r['id'])
      if r['once']:seen.add(r['id'])
     state=staged;once=seen
   status='accepted';error=None
  except ValueError as exc:status='rejected';error=str(exc);messages=[];context=[];records=[]
  expected_status=s.get('expect_status','accepted');require(expected_status in ('accepted','rejected'),'Invalid expected status');expect=s.get('expect',{});require(isinstance(expect,dict) and set(expect)<=set(v),'Unknown assertion variable');[value(v[k],x) for k,x in expect.items()];ok=all(state[k]==x for k,x in expect.items()) and status==expected_status;passed=passed and ok;trace.append({'status':status,'error':error,'executed':records,'context':context,'messages':messages,'state':deepcopy(state),'assertions_passed':ok})
 return {'native_verified':False,'mode':mode,'has_party':False,'state':state,'public_state':{k:x for k,x in state.items() if not v[k].get('hidden',False)},'once':sorted(once),'trace':trace,'passed':passed}
def migration(old,new,state,once):
 a=validate_engine(old);b=validate_engine(new);require(isinstance(state,dict) and set(state)==set(a['variables']),'Old state must be complete');require(isinstance(once,list) and all(isinstance(x,str) and any(r['id']==x and r['once'] for r in a['rules']) for x in once),'Unknown once receipt');[value(a['variables'][k],x) for k,x in state.items()];out=initial(b);retained=[];reset=[];added=[]
 for k,s in b['variables'].items():
  if k not in state:added.append(k);continue
  try:
   require(s['type']==a['variables'][k]['type'],'Changed type');out[k]=value(s,state[k]);retained.append(k)
  except ValueError:reset.append(k)
 oldrules={r['id']:r for r in a['rules']};newrules={r['id']:r for r in b['rules']};keep=[i for i in once if oldrules.get(i)==newrules.get(i)]
 return {'native_verified':False,'state':out,'retained':retained,'reset':reset,'added':added,'removed':sorted(set(state)-set(out)),'once':sorted(set(keep)),'once_reset':sorted(set(once)-set(keep))}
def compile_command(engine,id):
 e=validate_engine(engine);r=next((x for x in e['commands'] if x['id']==id),None);require(r is not None and r.get('enabled',True),'Unknown or disabled command');v=e['variables'];p=r['parameters'];a=r['actions'];require(len(a)==1 and a[0]['kind']=='add','Compiler supports single numeric add only');act=a[0];name=act['var'];c=r['when'];require(set(c)=={'var','op','value'} and v[c['var']]['type']=='number','Compiler requires simple numeric comparison');require(all(s['type']=='number' for s in p.values()),'Compiler requires numeric parameters');require(set(p)==({act['arg']} if 'arg' in act else set()),'Unused or missing parameters');s=v[name];ops={'eq':'==','ne':'~=','gt':'>','ge':'>=','lt':'<','le':'<='};lines=[]
 for k,ps in p.items():
  x='args["'+k+'"]';lines.append(f'if type({x}) ~= "number" or {x} ~= {x} or {x} < {ps.get("min",-10**12)} or {x} > {ps.get("max",10**12)} then error("invalid argument") end');
  if ps.get('integer'):lines.append(f'if {x} % 1 ~= 0 then error("integer required") end')
 lines.append(f'if not (engine.get("{c["var"]}") {ops[c["op"]]} {c["value"]}) then error("condition not met") end');delta='args["'+act['arg']+'"]' if 'arg' in act else str(act['value']);lines.append(f'local next_value = engine.get("{name}") + ({delta}) * ({act.get("factor",1)})');lines.append(f'if next_value ~= next_value or next_value < {s.get("min",-10**12)} or next_value > {s.get("max",10**12)} then error("out of bounds") end')
 if s.get('integer'):lines.append('if next_value % 1 ~= 0 then error("integer required") end')
 lines.extend([f'engine.set("{name}", next_value)','return next_value']);status='\n'.join(k+': {{values.'+k+'}}' for k,x in v.items() if not x.get('hidden') and x['type'] in ('number','boolean','text'))
 return {'native_verified':False,'scope':'copy Lua into engine-local script; attach to command with declared parameters and caller in editor','lua':'\n'.join(lines)+'\n','status_handlebars':status,'command':deepcopy(r),'variables':deepcopy(v)}
