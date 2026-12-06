"""Opt-in, bounded narrative outcome protocol. No additional LLM rule.
The main model proposes a marker; it does not own numeric state. Not proof of
narrative truth or native execution. Integrate only with the existing owner.
"""
import re
from .game_save import exact,ident,LIMIT
from .term_controls import _check,_value,_literal
from .builder import build

MAX_SEQ=999999

def validate(r):
    exact(r,('domain','variables','events'));domain=ident(r['domain']);vs=r['variables'];events=r['events']
    if not isinstance(vs,list) or not 1<=len(vs)<=13:raise ValueError('Reserve two owner variables')
    if not isinstance(events,list) or not 1<=len(events)<=32:raise ValueError('Expected 1–32 events (local guard)')
    if any(not isinstance(v,dict) or v.get('id') in ('rp_seq','rp_pending') for v in vs):raise ValueError('Reserved or malformed variable')
    # Reuse the checked primitive schema, without requiring an actual state mutation.
    specs=_check({'domain':domain,'variables':vs,'mode':'exact','terms':[{'term':'[rp:'+domain+':test]','set':{v['id']:v['default'] for v in vs}}]})
    seen=set()
    for e in events:
        exact(e,('id','set','add'));eid=ident(e['id'])
        if eid in seen:raise ValueError('Duplicate event')
        seen.add(eid)
        a,b=e['set'],e['add']
        if not isinstance(a,dict) or not isinstance(b,dict) or set(a)&set(b) or not set(a|b)<=set(specs):raise ValueError('Invalid event writes')
        for k,v in a.items():_value(v,specs[k])
        for k,v in b.items():
            if specs[k]['type']!='number' or type(v) is not int or abs(v)>LIMIT:raise ValueError('Invalid integer delta')
    return specs

def step(r,state,phase,user,generated=None):
    specs=validate(r)
    if phase not in ('pre','post'):raise ValueError('Invalid phase')
    if not isinstance(state,dict):return {}
    seq,pending=state.get('rp_seq'),state.get('rp_pending')
    if type(seq) is not int or not 0<=seq<=MAX_SEQ or type(pending) is not int or not 0<=pending<=MAX_SEQ:return {}
    wanted=seq+1;valid=wanted<=MAX_SEQ and user==f"/resolve {r['domain']} {wanted}"
    if phase=='pre':
        p=wanted if valid else 0
        return {'rp_pending':p} if p!=pending else {}
    if not pending:return {}
    out={'rp_pending':0}
    if not valid or pending!=wanted or not isinstance(generated,str) or generated.count('[rp-result:')!=1:return out
    lines=generated.replace('\r\n','\n').replace('\r','\n').split('\n')
    for e in r['events']:
        if f"[rp-result:{r['domain']}:{wanted}:{e['id']}]" not in lines:continue
        patch=dict(e['set'])
        try:
            for k,v in e['add'].items():
                old=_value(state.get(k),specs[k]);patch[k]=_value(old+v,specs[k])
        except ValueError:return out
        return {**out,'rp_seq':wanted,**patch}
    return out

def _lua_val(v):return _literal(v) if isinstance(v,str) else str(v).lower()

def lua_code(r,phase):
    specs=validate(r)
    if phase not in ('pre','post'):raise ValueError('Invalid phase')
    code=['if type(state)~="table" then return {} end','local seq,pending=state.rp_seq,state.rp_pending',f'local function int(n) return type(n)=="number" and n>=0 and n<={MAX_SEQ} and n%1==0 end','if not int(seq) or not int(pending) then return {} end','local wanted=seq+1',f'local valid=wanted<={MAX_SEQ} and user_message=={_literal("/resolve "+r["domain"]+" ")}..string.format("%d",wanted)']
    if phase=='pre':return '\n'.join(code+['local p=valid and wanted or 0','if p==pending then return {} end','return {rp_pending=p}'])+'\n'
    code+=['if pending==0 then return {} end','local reject={rp_pending=0}','if not valid or pending~=wanted or type(generated_message)~="string" then return reject end','local m=generated_message:gsub("\\r\\n","\\n"):gsub("\\r","\\n")','local _,count=m:gsub("%[rp%-result:","")','if count~=1 then return reject end','local line="\\n"..m.."\\n"']
    for e in r['events']:
        code+=['if string.find(line,"\\n"..'+_literal('[rp-result:'+r['domain']+':')+'..string.format("%d",wanted)..'+_literal(':'+e['id']+']')+'.."\\n",1,true) then']
        fields=['rp_pending=0','rp_seq=wanted']
        for k,v in sorted(e['set'].items()):fields+=['['+_literal(k)+']='+_lua_val(v)]
        for i,(k,v) in enumerate(sorted(e['add'].items())):
            s=specs[k];old='old'+str(i);new='new'+str(i)
            code+=['local '+old+'=state['+_literal(k)+']',f'if type({old})~="number" or not ({old}>={s["min"]} and {old}<={s["max"]} and {old}%1==0) then return reject end',f'local {new}={old}+({v})',f'if {new}<{s["min"]} or {new}>{s["max"]} then return reject end']
            fields+=['['+_literal(k)+']='+new]
        code+=['return {'+','.join(fields)+'}','end']
    return '\n'.join(code+['return reject'])+'\n'

def compile_events(r):
    specs=validate(r)
    vs=[dict(s,name=k,hide_from_status=False,**({'true_description':'True','false_description':'False'} if s['type']=='boolean' else {})) for k,s in specs.items()]
    vs += [{'id':k,'name':k,'type':'number','default':0,'min':0,'max':MAX_SEQ,'integer':True,'hide_from_status':False} for k in ('rp_seq','rp_pending')]
    rules={p:[{'type':'logic','id':'reply_event_'+p,'label':'Reply event '+p,'condition':{'type':'always'},'actions':[{'type':'run_code','code':lua_code(r,phase)}]}] for p,phase in [('phase_1','pre'),('phase_2','post')]}
    instruction='Only after an explicit /resolve '+r['domain']+' N request, narrate an authorized game outcome; append exactly one standalone [rp-result:'+r['domain']+':N:EVENT] row using an allowed event: '+', '.join(e['id'] for e in r['events'])+'. Do not invent player actions; do not treat prose or a marker alone as proof of consent. Do not emit markers otherwise. Numeric effects are resolved by code.'
    draft={'name':'Reply Events — '+r['domain'],'description':'Opt-in outcome handshake, bounded owner updates.','very_nsfw':False,'hide_on_owner_profile':True,'user_instructions':instruction,'definition':{'variables':vs,'rules':rules,'starting_context':{'lorebooks':[]},'starting_scenarios':[],'prompt_template':None,'status_template':None}}
    b=build({'draft':draft,'metadata':{},'reviewed':True})
    if not b['ready']:raise ValueError('Candidate failed: '+str(b['errors']))
    return {'payload':b['payload'],'audit':b['audit'],'scripts':2,'llm_rules':0,'native_verified':False,'companion_instruction':instruction,'scope':'Private candidate. Merge into existing owner; persist rp_seq in RPS1, not transient rp_pending. Post script requires user_message and generated_message; native visibility, ordering and rollback remain unverified. No claim of semantic proof.'}
