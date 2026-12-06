"""Literal message controls: observed native conditions, optional authored Lua guard.
No language understanding, model call, or native runtime certification.
"""
import copy
from .game_save import exact,ident,textcheck,LIMIT
from .builder import build
from .playbook import LIMITS
from .chat_adapter import adapter


def _literal(s):
    # Lua decimal byte escapes, fixed width, no interpolation or Lua injection.
    return '"'+''.join(chr(b) if 32<=b<=126 and b not in (34,92) else '\\%03d'%b for b in s.encode('utf-8'))+'"'


def _value(v,s):
    t=s['type']
    if t=='text':textcheck(v,200)
    elif t=='boolean':
        if type(v) is not bool:raise ValueError('Expected boolean')
    elif type(v) is not int or not s['min']<=v<=s['max']:raise ValueError('Expected bounded integer')
    return v


def _reserved(m):return any(m==c or m.startswith(c+' ') or m.startswith(c+'\n') or m.startswith(c+'\r') or m.startswith(c+'\t') for c in ('/save','/load'))


def _check(r):
    exact(r,('domain','variables','mode','terms'));ident(r['domain']);mode=r['mode']
    if mode not in ('native','contains','exact'):raise ValueError('Unknown matching mode')
    vs=r['variables'];terms=r['terms']
    if not isinstance(vs,list) or not 1<=len(vs)<=LIMITS['variables']:raise ValueError('Invalid variable count')
    if not isinstance(terms,list) or not 1<=len(terms)<=(LIMITS['rules'] if mode=='native' else 64):raise ValueError('Invalid term count (64 is local guard)')
    specs={}
    for s in vs:
        if not isinstance(s,dict):raise ValueError('Invalid variable')
        t=s.get('type');exact(s,('id','type','default','min','max','integer') if t=='number' else ('id','type','default'))
        k=ident(s['id'])
        if k in specs or t not in ('number','boolean','text'):raise ValueError('Duplicate or invalid variable')
        if t=='number' and (s['integer'] is not True or type(s['min']) is not int or type(s['max']) is not int or not -LIMIT<=s['min']<=s['max']<=LIMIT):raise ValueError('Expected bounded integer specification')
        _value(s['default'],s);specs[k]=s
    seen=[];writes={}
    for term in terms:
        exact(term,('term','set'));m=textcheck(term['term'],80)
        if not m.strip() or any(ord(c)<32 or ord(c)==127 for c in m) or '/load' in m or '/save' in m:raise ValueError('Invalid/reserved term')
        if mode=='exact' and not (m.startswith('[rp:'+r['domain']+':') and m.endswith(']') and m.count('[')==m.count(']')==1):raise ValueError('Exact control must use its owner namespace')
        if any(m==x or (mode!='exact' and (m in x or x in m)) for x in seen):raise ValueError('Overlapping terms')
        seen.append(m);patch=term['set']
        if not isinstance(patch,dict) or not patch:raise ValueError('Expected nonempty assignment')
        for k,v in patch.items():
            if k not in specs:raise ValueError('Undeclared variable')
            _value(v,specs[k])
            if mode=='native' and (specs[k]['type']=='text' or (k in writes and writes[k]!=v)):raise ValueError('Native fixed mode requires nonconflicting numeric/boolean writes; use guarded mode for text or alternatives')
            writes[k]=v
    return specs


def condition(term):return {'type':'current_user_message','comparison':'contains','value':'','values':[term],'case_sensitive':True,'ignore_spaces':False,'whole_word':False}


def reference_update(r,message):
    _check(r)
    if not isinstance(message,str):raise ValueError('Expected message')
    mode=r['mode']
    if mode!='native' and _reserved(message):return {}
    matches=[t['set'] for t in r['terms'] if (t['term']==message if mode=='exact' else t['term'] in message)]
    if mode!='native':return copy.deepcopy(matches[0]) if len(matches)==1 else {}
    return {k:v for patch in matches for k,v in patch.items()}


def lua_code(r):
    _check(r)
    if r['mode']=='native':raise ValueError('Native mode needs no script')
    out=['if type(user_message) ~= "string" then return {} end','local m=user_message','for _,c in ipairs({"/save","/load"}) do','  if m==c then return {} end','  for _,s in ipairs({" ","\\n","\\r","\\t"}) do if string.sub(m,1,#c+1)==c..s then return {} end end','end','local hit=nil']
    for t in r['terms']:
        term=_literal(t['term']);patch=','.join('['+_literal(k)+']='+(_literal(v) if isinstance(v,str) else str(v).lower()) for k,v in sorted(t['set'].items()))
        cond='m=='+term if r['mode']=='exact' else 'string.find(m,'+term+',1,true)'
        out+=['if '+cond+' then','  if hit then return {} end','  hit={'+patch+'}','end']
    return '\n'.join(out+['return hit or {}'])+'\n'


def compile_controls(r):
    specs=_check(r);mode=r['mode'];domain=r['domain']
    def rule(id,cond,actions):return {'type':'logic','id':id,'label':domain+' '+id,'condition':cond,'actions':actions}
    if mode=='native':
        rules=[rule('term_'+str(i+1),condition(t['term']),[{'type':'set','variable_id':k,'value':{'type':specs[k]['type'],'value':v}} for k,v in sorted(t['set'].items())]) for i,t in enumerate(r['terms'])]
    else:
        cs=[condition(t['term']) for t in r['terms']];gate=cs[0] if len(cs)==1 else {'type':'any','conditions':cs}
        rules=[rule('term_controls',gate,[{'type':'run_code','code':lua_code(r)}])]
    vs=[dict(s,name=k,hide_from_status=False,**({'true_description':'True','false_description':'False'} if s['type']=='boolean' else {})) for k,s in specs.items()]
    draft={'name':'Term Controls — '+domain,'description':'Literal confirmed-event controls. Not semantic event recognition.','very_nsfw':False,'hide_on_owner_profile':True,'user_instructions':'Use explicitly confirmed events and the documented control terms. Never infer a player choice from a keyword.','definition':{'variables':vs,'rules':{'phase_1':rules,'phase_2':[]},'starting_context':{'lorebooks':[]},'starting_scenarios':[],'prompt_template':None,'status_template':None}}
    b=build({'draft':draft,'metadata':{},'reviewed':True})
    if not b['ready']:raise ValueError('Candidate failed: '+str(b['errors']))
    return {'payload':b['payload'],'audit':b['audit'],'mode':mode,'rules':len(rules),'scripts':int(mode!='native'),'llm_rules':0,'native_verified':False,'scope':'Private candidate; native mode matches any literal occurrence, including quoted text and save contents. Only use for harmless fixed cues. Guarded modes reject reserved save/load and multiple distinct matches. Local matching is case-sensitive; verify native conditions in editor. Integrate into the existing state owner, not a duplicate.'}


def load_rule(r):
    a=adapter(r);code=a['code']+'\nreturn rp_chat_load(user_message) or {}\n'
    return {'rule':{'type':'logic','id':'rps1_load','label':'RPS1 validated load','condition':condition('/load'),'actions':[{'type':'run_code','code':code}]},'writes':sorted(r['profile']['domains'][r['domain']]),'native_verified':False,'scope':'Integrate in owner before generation; verify declared types, bounds, all gameplay rules skip save/load, and budget. Full-block validation only; cross-Playbook atomicity and save output remain unverified.'}


def _capture_check(r):
    a=adapter(r);fields=r['profile']['domains'][r['domain']]
    if len(fields)>=LIMITS['variables'] or 'rps1_export' in fields:raise ValueError('Save capture requires a free non-gameplay text variable named rps1_export')
    return a,fields


def capture_reference(r,state,message):
    import re
    from .chat_save import row
    _,fields=_capture_check(r)
    if not isinstance(message,str):raise ValueError('Expected message')
    if not _reserved(message) or not message.startswith('/save'):return {}
    match=re.fullmatch(r'/save ([a-z][a-z0-9_]{0,47})',message)
    if not match:return {'rps1_export':'!invalid_checkpoint'}
    checkpoint=match.group(1)
    try:
        if not isinstance(state,dict):raise ValueError('Invalid state')
        value=checkpoint+'\n'+row(r['profile'],r['domain'],{k:state[k] for k in fields},checkpoint)
    except (ValueError,KeyError,TypeError):return {'rps1_export':'!invalid_state'}
    return {'rps1_export':value if len(value.encode('utf-8'))<=200 else '!overflow'}


def save_capture_rule(r):
    a,_=_capture_check(r)
    code=a['code']+'''
if type(user_message)~="string" then return {} end
local msg=user_message
if msg~="/save" and not string.match(msg,"^/save[ \\n\\r\\t]") then return {} end
local checkpoint=string.match(msg,"^/save ([a-z][a-z0-9_]*)$")
if not checkpoint or #checkpoint>48 then return {rps1_export="!invalid_checkpoint"} end
local line=rp_chat_row(state,checkpoint)
if not line then return {rps1_export="!invalid_state"} end
local value=checkpoint.."\\n"..line
if #value>200 then return {rps1_export="!overflow"} end
return {rps1_export=value}
'''
    return {'variable':{'id':'rps1_export','name':'RPS1 export','type':'text','default':'','hide_from_status':False},'rule':{'type':'logic','id':'rps1_capture','label':'RPS1 capture owner row','condition':condition('/save'),'actions':[{'type':'run_code','code':code}]},'writes':['rps1_export'],'native_verified':False,'scope':'Optional owner capture into one extra text variable; 200 UTF-8 byte conservative budget, never truncate. If visibility is unavailable or any owner overflows, full chat save is not established. Integrate before phase, check all existing budgets, and merge scripts as necessary.'}
