"""Original Saucepan mechanics design modules, composed before deployment.
Only observed run_code native shape; gates delivered via editor plan. No foreign runtime.
"""
from pathlib import Path
from copy import deepcopy
import json
from .editor_plan import audit_editor_plan
from .native import audit
from .clock import clock_pack
from .economy import economy_pack
ROOT=Path(__file__).resolve().parent.parent/'templates'/'mechanics'
ORDER=('continuity','social','narrative','simulation','economy','discovery','scale','needs')

def load(id):
    if id not in ORDER:raise ValueError('Unknown mechanic: '+str(id))
    return json.loads((ROOT/(id+'.json')).read_text(encoding='utf-8'))

def catalog():
    return [{'id':d['id'],'name':d['name'],'variables':len(d['variables']),'chapters':len(d['chapters']),'adaptation':d['adaptation'],'notes':d['notes']} for d in map(load,ORDER)]

def script(variables):
    # Data generated only from bundled trusted variable specifications, not arbitrary user strings.
    lines=['-- SPAICE URE: explicit standalone absolute OOC updates. No history replay.', 'if type(user_message) ~= "string" then return {} end', 'local key, value = string.match(user_message, "^%[ure:([a-z_]+)=([^%[%]\\r\\n]+)%]$")','if not key or not value or #value > 200 or not string.find(value, "%S") then return {} end']
    for v in variables:
        id=v['id'];lines.append('if key == "'+id+'" then')
        if v['type']=='number':
            lines.extend(['    if not string.match(value, "^%d+$") then return {} end','    local n = tonumber(value)','    if not n or n < '+str(v['min'])+' or n > '+str(v['max'])+' or n % 1 ~= 0 then return {} end','    return {'+id+' = n}'])
        elif v['type']=='boolean':lines.extend(['    if value == "true" then return {'+id+' = true} end','    if value == "false" then return {'+id+' = false} end','    return {}'])
        else:
            if 'choices' in v:lines.append('    if not ('+' or '.join('value == "'+x+'"' for x in v['choices'])+') then return {} end')
            lines.append('    return {'+id+' = value}')
        lines.append('end')
    return '\n'.join(lines+['return {}',''])

def compose(options):
    if not isinstance(options,dict):raise ValueError('Expected options object')
    ids=options.get('modules',['continuity','social','narrative','simulation'])
    if not isinstance(ids,list) or not ids or any(not isinstance(x,str) or x not in ORDER for x in ids) or len(set(ids))!=len(ids):raise ValueError('Select distinct known mechanics')
    use_clock=options.get('clock',False)
    if type(use_clock) is not bool or ('clock_rates' in options and not use_clock):raise ValueError('Clock options require clock=true')
    if use_clock and 'needs' not in ids:raise ValueError('Clock composition requires needs module')
    use_tx=options.get('transactions',False)
    if type(use_tx) is not bool or ('initial_balance' in options and not use_tx):raise ValueError('Transaction options require transactions=true')
    if use_tx and 'economy' not in ids:raise ValueError('Transactions require economy module')
    modules=[load(i) for i in ids];raw=[v for m in modules for v in m['variables']]
    chapters=[(m['id'],c) for m in modules for c in m['chapters']]
    if use_tx:
        tx=economy_pack({'initial_balance':options.get('initial_balance',0)})
        raw=[v for v in raw if v['id'] not in ('balance','currency','transaction')]+tx['plan']['variables']
        chapters=[(m,c) for m,c in chapters if m!='economy']
        for c,gate in zip(tx['lorebook_request']['draft']['content'],tx['plan']['lorebooks'][0]['chapters']):chapters.append(('economy_tx',{**c,**gate}))
    tx_fields={'balance','transaction_seq'} if use_tx else set()
    if use_clock:
        clock=clock_pack({'rates':options.get('clock_rates',{})})
        # One owner of needs. Retire independent day counter rather than imply two clocks agree.
        raw=[v for v in raw if v['id']!='story_day']
        raw.extend(v for v in clock['plan']['variables'] if v['id']=='story_hour')
        clock_code=clock['plan']['rules']['before'][0]['code']
        clock_fields={'story_hour','hunger','thirst','fatigue'}
        code='local function clock_control()\n'+clock_code+'end\nif type(user_message) == "string" then\n    local field = string.match(user_message, "^%[ure:([a-z_]+)=")\n    if field == "hour" or field == "hunger" or field == "thirst" or field == "fatigue" then return clock_control() end\nend\n'+script([v for v in raw if v['id'] not in clock_fields|tx_fields])
        chapters=[(m,c) for m,c in chapters if m!='needs']
        for c,gate in zip(clock['lorebook_request']['draft']['content'],clock['plan']['lorebooks'][0]['chapters']):chapters.append(('clock',{**c,**gate}))
        if 'simulation' in ids:
            chapters.append(('clock',{'key':'day_reference','title':'Clock — day reference','text':'Story Hour is the sole elapsed-time counter. The fictional day offset is floor(Story Hour / 24); do not infer calendar date or advance a second independent counter. Other simulation indices require explicit confirmed updates.','default_enabled':True}))
        raw_commands=[{**v,'id':'hour'} if v['id']=='story_hour' else v for v in raw]
    else:
        code=script([v for v in raw if v['id'] not in tx_fields]);raw_commands=raw
    if use_tx:
        code='local function transaction_control()\n'+tx['plan']['rules']['before'][0]['code']+'end\nif type(user_message) == "string" and string.match(user_message, "^%[ure:tx=") then return transaction_control() end\n'+code
        raw_commands=[v for v in raw_commands if v['id'] not in tx_fields]
    vs=[{k:v for k,v in x.items() if k!='choices'} for x in raw]
    # One consolidated lorebook and one script in this specialist Playbook; gate schemas remain editor-only.
    book='URE — '+', '.join(m['name'] for m in modules)
    plan={'schema':'spaice.editor-plan/v1','variables':vs,'rules':{'before':[{'id':'ure_control','kind':'script','condition':{'op':'always'},'code':code,'writes':[v['id'] for v in vs]}],'after':[]},'lorebooks':[{'key':'ure','default_enabled':True,'chapters':[{**{k:v for k,v in c.items() if k!='text'},'key':m+'_'+c['key']} for m,c in chapters]}]}
    result=audit_editor_plan(plan)
    core='Preserve established canon and the player’s authority over their persona. Treat standalone [ure:field=value] as an explicit OOC update of an agreed fictional state, never an in-world action. Unspecified facts remain unknown. Do not advance time, alter relationships, consume resources or infer consent solely from message count or a stored index. Variables are bounded working state, not a complete archive. Follow actual scene evidence and keep private knowledge attributed.'
    if use_clock:core+=' Absolute [ure:hour=N] advances needs by confirmed elapsed hours; maximum step 168 hours. Do not use a separate day counter.'
    if use_tx:core+=' Confirmed wallet transactions use [ure:tx=N:credit:AMOUNT] or [ure:tx=N:debit:AMOUNT]. Fix the currency unit in canon; never treat a currency change as a conversion. Do not directly assign the balance or sequence through OOC commands.'
    lore={'name':book,'content':[{'title':c['title'],'text':c['text']} for _,c in chapters]}
    native={'name':book,'description':'Composed URE mechanics with explicit OOC controls and conditional lore configured in the editor.','short_description':'Modular roleplay continuity and optional simulation.','user_instructions':'Standalone OOC control: [ure:field=value]. See setup for selected fields.'+(' Use [ure:hour=N] for absolute story hour, not story_hour.' if use_clock else ''),'fallback_user_instructions':core,'definition':{'variables':deepcopy(vs),'starting_context':{'lorebooks':[]},'rules':{'phase_1':[{'id':'ure_control','type':'logic','label':'Absolute OOC state updates','condition':{'type':'always'},'actions':[{'type':'run_code','code':code}]}],'phase_2':[]},'starting_scenarios':[],'status_template':None,'prompt_template':None},'lorebooks':[],'lorebook_ids':[],'very_nsfw':False}
    # Do not deliver build requests when composition exceeds the editor budgets.
    return {'ready':result['ready'],'native_verified':False,'modules':ids,'plan':plan,'audit':result,'lorebook_drafts':[lore] if result['ready'] else [],'playbook_request':{'draft':native,'metadata':{},'reviewed':False} if result['ready'] else None,'lorebook_requests':[{'draft':lore,'metadata':{'short_description':'Selected URE reference chapters.','tags':[],'fandom_tags':[],'nsfw':False,'very_nsfw':False},'reviewed':False}] if result['ready'] else [],'core_addendum':core,'clock':use_clock,'transactions':use_tx,'commands':[{'field':v['id'],'type':v['type'],'default':v['default'],**({'choices':v['choices']} if 'choices' in v else {}),**({'min':v['min'],'max':v['max']} if v['type']=='number' else {})} for v in raw_commands]+([{"field":"tx","type":"transaction","format":"[ure:tx=N:credit|debit:AMOUNT]"}] if use_tx else []),'setup':['Choose modules and review defaults; do not assume they describe canon.','Build/create lorebook first, obtain real IDs, attach it to the Playbook in Saucepan. Configure each chapter default and condition from plan. Native Playbook candidate is intentionally unattached.','Keep Core addendum in Companion. Review and build requests separately. Test exact commands and conditions with Logic Tester; do not treat local simulation as platform certification.'],'scope':'Original modular authoring packs. Explicit absolute OOC commands; no auto inference, no generated message processing, no external LLM calls. No native verification. Multiple selected modules share one script and lorebook.'}
