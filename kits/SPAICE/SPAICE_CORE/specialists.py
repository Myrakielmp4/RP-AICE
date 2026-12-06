"""Independent, explicit-confirmation RPG domains. Generated restricted Lua, not a shared runtime.
All numbers are fictional. Each book is a single tracked subject, relationship or bracket.
"""
import re
from .editor_plan import audit_editor_plan, preview_gates
from .portfolio import audit_portfolio

MAX_SEQ = 1000000
# operation -> (target, kind, cap); kind add/sub reject overflow, clamp_sub/add clamp,
# learn/forget use fixed boolean slots, tournament is single-elimination, evolution is linear.
DOMAINS = {
 'stats': ({'strength':(10,100),'agility':(10,100),'intellect':(10,100)},
           {'train_strength':('strength','add',10),'train_agility':('agility','add',10),'train_intellect':('intellect','add',10)},
           'One subject’s permanent fictional training attributes. No automatic combat modifiers or skill checks; confirm earned training before updates.'),
 'relations': ({'trust':(0,100),'affinity':(0,100)},
           {'trust_gain':('trust','add',10),'trust_loss':('trust','sub',10),'affinity_gain':('affinity','add',10),'affinity_loss':('affinity','sub',10)},
           'One explicitly identified relationship. Scores are fictional tracking aids, never proof of attraction, consent, loyalty, or the player’s feelings. No automatic romance or action.'),
 'combat': ({'hp':(100,100),'stamina':(100,100)},
           {'damage':('hp','clamp_sub',10000),'heal':('hp','clamp_add',10000),'spend':('stamina','sub',100),'recover':('stamina','clamp_add',100)},
           'One combatant, fixed illustrative HP and stamina maxima. Apply only already-resolved damage, healing or expenditure; no attack roll, initiative, technique validation, automatic death or player action.'),
 'techniques': ({**{f'slot{i}':(False,None) for i in range(1,7)}},
           {'learn':('slot','learn',6),'forget':('slot','forget',6)},
           'Six technique slots for one subject. Define the actual names, prerequisites and effects in the associated lore before use. A learned flag alone does not establish successful execution or satisfy combat costs.'),
 'tournament': ({'wins':(0,3),'eliminated':(False,None)},
           {'win':('wins','win',1),'loss':('eliminated','loss',1)},
           'One entrant in an illustrative three-win single-elimination bracket. Record confirmed match results only; three wins complete this bracket, a loss eliminates the entrant. No automatic scheduling or adjudication.'),
 'evolution': ({'stage':(0,3)}, {'advance':('stage','add',1)},
           'One tracked creature and a configured linear path of up to four stages (0–3). Confirm canon, conditions, choice and outcome before advancing. No branching, reversal, or automatic evolution; adapt these separately.'),
}
GATES = {
 'stats': [('high_strength','High strength','strength','gte',80,'Use established physical capability in plausible tasks, not automatic success.')],
 'relations': [('established_trust','Established trust','trust','gte',70,'Use earned trust as context. Preserve individual boundaries and the option to refuse.')],
 'combat': [('zero_hp','Zero HP','hp','eq',0,'Resolve consequences according to the setting and confirmed circumstances. Do not automatically establish death.')],
 'techniques': [(f'known_{i}',f'Known technique {i}',f'slot{i}','eq',True,f'Consult the authored description of technique slot {i}; availability is not a successful use.') for i in range(1,7)],
 'tournament': [('eliminated','Eliminated','eliminated','eq',True,'The tracked entrant cannot progress further in this bracket.'),('complete','Completed bracket','wins','eq',3,'Resolve the confirmed bracket completion and any rewards in their owning domains.')],
 'evolution': [(f'stage_{i}',f'Confirmed stage {i}','stage','eq',i,f'Use only the authored canonical identity and abilities of stage {i}.') for i in range(4)]}

def catalog():return list(DOMAINS)

def domain(key):
    if not isinstance(key,str) or key not in DOMAINS:raise ValueError('Unknown specialist domain')
    return DOMAINS[key]

def step(key,state,message):
    fields,ops,_=domain(key)
    if not isinstance(state,dict) or not isinstance(message,str) or type(state.get('seq')) is not int or not 0<=state['seq']<=MAX_SEQ:return {}
    for k,(default,cap) in fields.items():
        v=state.get(k)
        if (type(v) is not bool if cap is None else type(v) is not int or not 0<=v<=cap):return {}
    m=re.fullmatch(r'\[sp:'+key+r'=([1-9][0-9]{0,6}):([a-z_]+):([1-9][0-9]{0,4})\]',message)
    if not m:return {}
    seq,op,n=int(m[1]),m[2],int(m[3])
    if seq!=state['seq']+1 or seq>MAX_SEQ or op not in ops:return {}
    k,kind,limit=ops[op]
    if n>limit:return {}
    if kind in ('learn','forget'):
        k='slot'+str(n);value=kind=='learn'
        if state[k]==value:return {}
    elif kind in ('win','loss'):
        if state['eliminated'] or state['wins']>=3:return {}
        value=state['wins']+1 if kind=='win' else True
    else:
        value=state[k]+n*(1 if kind in ('add','clamp_add') else -1);cap=fields[k][1]
        if kind.startswith('clamp'):value=min(cap,max(0,value))
        if not 0<=value<=cap or value==state[k]:return {}
    return {k:value,'seq':seq}

def lua_code(key):
    fields,ops,_=domain(key)
    # Literal domain and operation names come exclusively from the static table.
    lines=['-- Confirmed standalone domain commands; no external state.', 'if type(state) ~= "table" or type(user_message) ~= "string" then return {} end', 'local function bounded(v, cap) return type(v)=="number" and v>=0 and v<=cap and v%1==0 end',f'if not bounded(state.seq, {MAX_SEQ}) then return {{}} end']
    for k,(_,cap) in fields.items():lines.append(f'if '+(f'type(state.{k}) ~= "boolean"' if cap is None else f'not bounded(state.{k}, {cap})')+' then return {} end')
    lines += [f'local seq, op, raw = string.match(user_message, "^%[sp:{key}=([1-9][0-9]*):([a-z_]+):([1-9][0-9]*)%]$")','if not seq or #seq>7 or #raw>5 then return {} end','seq, raw = tonumber(seq), tonumber(raw)',f'if seq ~= state.seq+1 or seq>{MAX_SEQ} then return {{}} end']
    for op,(k,kind,limit) in ops.items():
        lines += [f'if op=="{op}" and raw<={limit} then']
        if kind in ('learn','forget'):
            v='true' if kind=='learn' else 'false'
            for i in range(1,7):lines += [f'  if raw=={i} and state.slot{i}~={v} then return {{slot{i}={v}, seq=seq}} end']
        elif kind in ('win','loss'):
            v='state.wins+1' if kind=='win' else 'true'
            lines += [f'  if not state.eliminated and state.wins<3 then return {{{k}={v},seq=seq}} end']
        else:
            expr=f'state.{k}'+('+' if kind in ('add','clamp_add') else '-')+'raw';cap=fields[k][1]
            if kind.startswith('clamp'):expr=f'math.max(0,math.min({cap},{expr}))'
            lines += [f'  local v={expr}',f'  if bounded(v,{cap}) and v~=state.{k} then return {{{k}=v,seq=seq}} end']
        lines += ['  return {}','end']
    return '\n'.join(lines+['return {}',''])

def pack(key):
    fields,ops,guide=domain(key);specs={**fields,'seq':(0,MAX_SEQ)}
    variables=[{'id':k,'name':k.replace('_',' ').title(),'type':'boolean','default':v} if cap is None else {'id':k,'name':k.replace('_',' ').title(),'type':'number','default':v,'min':0,'max':cap,'integer':True} for k,(v,cap) in specs.items()]
    name='Specialist — '+key.title();body=guide+' Only standalone confirmed OOC commands update the state. Use the next local sequence number; never assume shared state or read another Playbook. A rejected command is not an established event.'
    chapters=[{'key':'core','title':name+' — scope','default_enabled':True}];texts=[{'title':chapters[0]['title'],'text':body}]
    for ck,title,var,op,val,text in GATES[key]:
        chapters.append({'key':ck,'title':name+' — '+title,'default_enabled':False,'condition':{'op':op,'variable':var,'value':val}});texts.append({'title':chapters[-1]['title'],'text':text})
    code=lua_code(key);plan={'schema':'spaice.editor-plan/v1','variables':variables,'rules':{'before':[{'id':key+'_step','kind':'script','condition':{'op':'always'},'writes':list(specs),'code':code}],'after':[]},'lorebooks':[{'key':key,'default_enabled':True,'chapters':chapters}]}
    commands=[f'[sp:{key}=N:{op}:AMOUNT]' for op in ops]
    draft={'name':name,'description':guide,'short_description':'Independent confirmed RPG state.','user_instructions':'; '.join(commands),'fallback_user_instructions':body,'definition':{'variables':variables,'starting_context':{'lorebooks':[]},'rules':{'phase_1':[{'type':'logic','id':key+'_step','label':name,'condition':{'type':'always'},'actions':[{'type':'run_code','code':code}]}],'phase_2':[]},'starting_scenarios':[],'status_template':None,'prompt_template':None},'lorebooks':[],'lorebook_ids':[],'very_nsfw':False}
    return {'native_verified':False,'ready':audit_editor_plan(plan)['ready'],'initial_state':{k:v for k,(v,_) in specs.items()},'commands':commands,'operation_limits':{op:limit for op,(_,_,limit) in ops.items()},'portfolio_row':{'id':key,'purpose':guide,'state_ownership':{k:key+'.'+k for k in specs},'requires_playbooks':[],'plan':plan},'playbook_request':{'draft':draft,'metadata':{},'reviewed':False},'lorebook_request':{'draft':{'name':name,'content':texts},'metadata':{'short_description':guide,'tags':[],'fandom_tags':[],'nsfw':False,'very_nsfw':False},'reviewed':False},'setup':['Identify the single subject/pair/entrant and author the relevant canonical lore. Illustrative limits require adaptation.','Create and attach the actual lorebook, configure gates manually and review candidate before export.','Test command acceptance, replays and isolation in Saucepan. No external state, automatic event detection, cross-book calls or synchronized data.']}

def replay(request):
    if not isinstance(request,dict) or set(request)-{'domains','messages'}:raise ValueError('Expected domains and messages')
    keys=request.get('domains');messages=request.get('messages')
    if not isinstance(keys,list) or not keys or any(not isinstance(k,str) or k not in DOMAINS for k in keys) or len(set(keys))!=len(keys):raise ValueError('Select unique known specialist domains')
    if not isinstance(messages,list) or len(messages)>1000 or any(not isinstance(m,str) for m in messages):raise ValueError('Expected at most 1000 string messages')
    packs={k:pack(k) for k in keys};states={k:p['initial_state'] for k,p in packs.items()};trace=[]
    for m in messages:
        updates={k:step(k,states[k],m) for k in keys}
        for k in keys:states[k].update(updates[k])
        trace.append({'updates':updates})
    return {'native_verified':False,'ready':audit_portfolio({'playbooks':[p['portfolio_row'] for p in packs.values()]})['ready'],'states':states,'availability':{k:preview_gates(packs[k]['portfolio_row']['plan'],states[k])['availability'] for k in keys},'trace':trace,'scope':'Local reference replay of packaged commands only; no platform scheduling, shared state, Luau or LLM execution.'}
