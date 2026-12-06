"""Static checks of creator-supplied v1 export shapes, not a runtime emulator."""
import re, math
from .editor import issue
SOURCES=set('user_phrase reply_phrase moment room cast_present chapter metric band scar flag variable event_count turns_since turn_count'.split())
EFFECTS=set('flag_set variable_delta variable_set event_record unlock_room lock_room unlock_character lock_character'.split())
OPS=set('contains eq neq lt lte gt gte set'.split())

def number(v): return type(v) in (int,float) and (type(v) is int or math.isfinite(v))
def audit_script(row,path):
 f=[]
 def warn(c,p,m): f.append(issue(c,path+'.'+p,'warning',m))
 s=row.get('scriptSource')
 if not isinstance(s,str): return [issue('type',path+'.scriptSource','blocking','Expected script source text.')]
 if not s.strip():warn('empty_script','scriptSource','Empty script.')
 if not re.search(r'\bfunction\s+run\s*\(',s):warn('script_entrypoint_candidate','scriptSource','No literal function run(...) found; inspect manually. Not a parser.')
 if re.search(r'\bcontext\s*\.\s*(character|chat)\b',s):warn('foreign_runtime_candidate','scriptSource','Possible Janitor API; vFlip template documents char/recentMessages/messageCount. Bridge owns adaptation.')
 return f

def audit_director(d,path):
 f=[]
 def warn(c,p,m):f.append(issue(c,path+'.'+p,'warning',m))
 metrics=d.get('metrics'); bands=d.get('bands'); keys=set()
 if isinstance(metrics,list):
  for i,m in enumerate(metrics):
   p=f'metrics.{i}'
   if not isinstance(m,dict):warn('director_shape',p,'Expected object.');continue
   k=m.get('key'); a,b,v=(m.get(x) for x in ('min','max','initial'))
   if not isinstance(k,str) or not k.strip():warn('director_metric_key',p,'Missing metric key.')
   elif k in keys:warn('director_metric_key',p,'Duplicate metric key.')
   else:keys.add(k)
   if not all(number(x) for x in (a,b,v)) or not a<=v<=b:warn('director_metric_range',p,'Review min <= initial <= max.')
 if isinstance(bands,list) and isinstance(metrics,list):
  for i,b in enumerate(bands):
   if not isinstance(b,dict):warn('director_shape',f'bands.{i}','Expected object.');continue
   k=b.get('metricKey')
   if not isinstance(k,str) or k not in keys:warn('director_metric_ref',f'bands.{i}.metricKey','No matching declared metric.')
 return f

def audit_native_chapters(rows,path):
 f=[]
 def warn(c,p,m):f.append(issue(c,p,'warning',m))
 def group(g,p,depth=0):
  if depth>16:warn('native_group_depth',p,'Local traversal guard, not platform cap.');return
  if not isinstance(g,dict):warn('native_group_shape',p,'Expected object.');return
  if g.get('mode') not in ('all','any','not'):warn('native_group_mode',p+'.mode','Unobserved mode; preserve and inspect.')
  cs=g.get('conditions')
  if not isinstance(cs,list) or not cs:warn('native_group_shape',p+'.conditions','Expected nonempty array; draft may be incomplete.');return
  for i,c in enumerate(cs):
   q=f'{p}.conditions.{i}'
   if not isinstance(c,dict):warn('native_condition_shape',q,'Expected object.');continue
   if 'conditions' in c:group(c,q,depth+1);continue
   s=c.get('source');op=c.get('operator');k=c.get('key');v=c.get('value')
   if not isinstance(s,str) or s not in SOURCES:warn('native_condition_source',q,'Unobserved source; preserve and inspect.');continue
   if not isinstance(op,str) or op not in OPS:warn('native_condition_operator',q,'Unobserved operator.')
   if s in ('variable','event_count','turns_since','scar','flag','metric','cast_present') and (not isinstance(k,str) or not k.strip()):warn('native_blank_key',q+'.key','Target missing; creator reported locked selectors in World. Do not invent a name.')
   if s in ('user_phrase','reply_phrase','moment','room','chapter','band') and (not isinstance(v,str) or not v.strip()):warn('native_blank_value',q+'.value','Missing condition value.')
   if s in ('metric','variable','event_count','turns_since','turn_count') and not number(v):warn('native_condition_value',q+'.value','Expected numeric comparator value.')
   if s in ('scar','flag','cast_present') and type(v) is not bool:warn('native_condition_value',q+'.value','Expected boolean value.')
 for i,c in enumerate(rows):
  p=f'{path}.{i}'
  if not isinstance(c,dict):warn('native_chapter_shape',p,'Expected object.');continue
  if c.get('kind') not in ('chapter','ending'):warn('native_chapter_kind',p+'.kind','Unobserved kind.')
  group(c.get('when'),p+'.when')
  es=c.get('then')
  if not isinstance(es,list):warn('native_effect_shape',p+'.then','Expected array.');continue
  for j,e in enumerate(es):
   q=f'{p}.then.{j}'
   if not isinstance(e,dict):warn('native_effect_shape',q,'Expected object.');continue
   t=e.get('type');k=e.get('key');v=e.get('value')
   if not isinstance(t,str) or t not in EFFECTS:warn('native_effect_type',q,'Unobserved effect; preserve and inspect.');continue
   if not isinstance(k,str) or not k.strip():warn('native_blank_key',q+'.key','Target missing; inspect editor availability.')
   if t in ('variable_delta','variable_set','event_record'):
    if not number(v):warn('native_effect_value',q+'.value','Expected numeric value.')
   elif type(v) is not bool:warn('native_effect_value',q+'.value','Expected boolean value.')
 return f
