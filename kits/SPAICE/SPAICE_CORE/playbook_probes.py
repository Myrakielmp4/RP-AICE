"""Isolated Saucepan editor experiments, never certified native exports.
Hypotheses live here, not in the ordinary candidate builder. No remote calls.
"""
from copy import deepcopy
from uuid import uuid4
from .native import is_uuid, audit


def make_probes(request):
    if not isinstance(request, dict):
        raise ValueError('Expected probe request object')
    ref = request.get('lorebook')
    if ref is not None:
        if (not isinstance(ref, dict) or not is_uuid(ref.get('id'))
                or not all(isinstance(ref.get(k), str) and ref[k].strip() for k in ('name','access_level'))
                or not isinstance(ref.get('chapters'),list) or len(ref['chapters']) != 1
                or not isinstance(ref['chapters'][0],dict) or not is_uuid(ref['chapters'][0].get('id'))
                or not isinstance(ref['chapters'][0].get('title'),str) or not ref['chapters'][0]['title'].strip()
                or ref['id'].lower()==ref['chapters'][0]['id'].lower()):
            raise ValueError('Supply one existing lorebook manifest with exactly one selected chapter and valid UUIDs')
        ref = {k:deepcopy(ref[k]) for k in ('id','name','access_level','chapters')}
        ref['chapters']=[{k:ref['chapters'][0][k] for k in ('id','title')}]
    ids=request.get('object_ids',{})
    if not isinstance(ids,dict) or not all(is_uuid(v) for v in ids.values()) or len({v.lower() for v in ids.values()})!=len(ids):
        raise ValueError('object_ids must map probe names to distinct valid UUIDs')
    used={v.lower() for v in ids.values()}
    if ref:
        remote={ref['id'].lower(),ref['chapters'][0]['id'].lower()}
        if used & remote:raise ValueError('Probe object UUID must differ from attached resource UUIDs')
        used |= remote
    probes=[]
    def add(key, evidence, question, steps, expected, configure, needs_ref=False):
        d=None
        if not needs_ref or ref is not None:
            uid=ids.get(key)
            if uid is None:
                uid=str(uuid4())
                while uid.lower() in used:uid=str(uuid4())
                used.add(uid.lower())
            d={'id':uid,'image_id':uid,'name':'SPAICE LAB — '+key,'description':question,
               'short_description':'Private schema experiment; not for publication.','user_instructions':'Use only in a disposable test chat.','fallback_user_instructions':'',
               'access_level':'private','collaboration_type':'private','definition_protection':'open','tags':[],'fandom_tags':[],
               'very_nsfw':False,'hide_on_owner_profile':True,'allow_use_as_template':False,'image_crop_zoom':None,'image_crop_x':None,'image_crop_y':None,
               'lorebooks':[],'lorebook_ids':[],
               'definition':{'variables':[
                 {'id':'counter','name':'Counter','type':'number','default':0,'min':0,'max':10,'integer':True,'hide_from_status':False,'status_tiers':[{'upper_bound':5,'description':'Low'},{'description':'High'}]},
                 {'id':'flag','name':'Flag','type':'boolean','default':False,'hide_from_status':False,'true_description':'True','false_description':'False'},
                 {'id':'note','name':'Note','type':'text','default':'idle','hide_from_status':False}],
                 'starting_context':{'lorebooks':[]},'rules':{'phase_1':[],'phase_2':[]},'starting_scenarios':[],'status_template':None,'prompt_template':None}}
            configure(d,d['definition'])
        a=audit(d) if d is not None else None
        probes.append({'id':key,'evidence':evidence,'question':question,'steps':steps,'expected_if_hypothesis_holds':expected,
                       'payload':d,'definition_only':deepcopy(d['definition']) if d is not None else None,
                       'blocked_reason':'Supply one actual test lorebook and selected chapter UUID via request.lorebook' if d is None else None,
                       'local_findings':a['findings'] if a else [],'native_verified':False})
    def condition(typ,**kw):return {'type':typ,**kw}
    def set_value(id,typ,value):return {'type':'set','variable_id':id,'value':{'type':typ,'value':value}}
    def rule(root,c,action,phase='phase_1'):
        root['rules'][phase].append({'type':'logic','id':'probe_rule','label':'Probe rule','condition':c,'actions':[action]})
    def var(typ,id,comparison,value):return condition('variable',condition={'type':typ,'variable_id':id,'comparison':comparison,'value':value})
    def msg(typ):return condition(typ,comparison='contains',value='',values=['SPAICE_TEST'],case_sensitive=True,ignore_spaces=False,whole_word=False)
    flag=set_value('flag','boolean',True)
    add('control','observed_shape','Baseline: known logic rule and literal boolean set.',
        ['Open in a disposable editor; keep flag false initially.','Run before-generation with a message containing SPAICE_TEST; repeat without marker on a fresh state.'],
        'Marker sets flag true; unrelated message leaves flag false.',lambda d,r:rule(r,msg('current_user_message'),flag))
    add('expression','observed_shape','Bounded increment using an observed expression action and guide-reported param.',
        ['Set counter to 0 then 9 then 10; run before-generation for each.'], '1, 10, 10 respectively.',
        lambda d,r:rule(r,condition('always'),{'type':'set_from_expression','variable_id':'counter','expression':'return math.min(10, param.counter + 1)'}))
    add('luau','observed_shape','Update-table Luau action using guide-reported state and user_message.',
        ['Test a marker and nonmarker from flag=false.','Test marker again from flag=true.'], 'Flag becomes true on marker and otherwise unchanged.',
        lambda d,r:rule(r,condition('always'),{'type':'run_code','code':'if string.find(user_message or "", "SPAICE_TEST", 1, true) and not state.flag then\n  return {flag = true}\nend\nreturn {}'}))
    add('text_set','inferred','Hypothesis: text literal uses the same type/value wrapper as number and boolean.',
        ['Run before-generation from note=idle.'], 'note becomes confirmed.',lambda d,r:rule(r,condition('always'),set_value('note','text','confirmed')))
    add('boolean_condition','inferred','Hypothesis: boolean variable comparison uses equal plus true.',
        ['Set flag true then false in separate initial states.'], 'counter becomes 7 only for true.',lambda d,r:rule(r,var('boolean','flag','equal',True),set_value('counter','number',7)))
    add('text_condition','inferred','Hypothesis: text variable comparison uses equal plus string.',
        ['Set note to idle then confirmed in separate states.'], 'flag becomes true only for confirmed.',lambda d,r:rule(r,var('text','note','equal','confirmed'),flag))
    add('numeric_gte','inferred','Hypothesis: observed count comparison greater_than_or_equal also works for numeric variable.',
        ['Test counter=4,5,6 with flag=false.'], 'false, true, true.',lambda d,r:rule(r,var('number','counter','greater_than_or_equal',5),flag))
    add('generated_message','inferred','Community reports generated companion message condition; discriminator spelling is a guess.',
        ['Use after-generation with generated response containing SPAICE_TEST, then without marker on fresh state.'], 'Only generated text with marker sets flag.',lambda d,r:rule(r,msg('generated_companion_message'),flag,'phase_2'))
    def gate(d,r,enabled,key):
        d['lorebooks']=[deepcopy(ref)];d['lorebook_ids']=[ref['id']]
        r['starting_context']['lorebooks']=[{'lorebook_id':ref['id'],'default_enabled':enabled,'chapters':[{'chapter_id':ref['chapters'][0]['id'],key:var('number','counter','equal',5)}]}]
    for enabled,key in ((False,'enable_if'),(True,'disable_if')):
        add('gate_'+key,'inferred','Hypothesis: chapter '+key+' stores the same condition object as a logic rule; polarity is guide-reported.',
            ['Attach test book in Simple Mode first; check exported IDs.','Inspect availability at counter=0,5,0.','Re-export to see canonical shape; verify actual chat retrieval separately.'],
            'Off/on/off' if not enabled else 'On/off/on',lambda d,r,e=enabled,k=key:gate(d,r,e,k),True)
    def llm(d,r):
        r['rules']['phase_2']=[{'type':'llm','id':'probe_llm','label':'Marker judgment','prompt':'Is the generated reply an explicit statement that the harbor is open? Answer true only for an explicit statement.', 'actions':[flag]}]
    add('llm_rule','inferred','Hypothesis: llm rule discriminator, prompt and actions. Actual response contract and keys unknown.',
        ['Do not execute with real chats or spend credits without approval.','Use Simple Mode to create equivalent LLM rule; inspect round-trip export.','If accepted, test explicit yes and ambiguous no with LLM enabled, then off.'], 'Only explicit affirmative state triggers flag; no invented state on disabled or failed call.',llm)
    def scenario(d,r):
        r['starting_scenarios']=[{'id':'harbor_open','name':'Harbor open','starting_context':{'variables':{'counter':5}}}]
    add('starting_scenario','inferred','Hypothesis: named initial preset with variable overrides inside starting_context.',
        ['Create default and alternate starts in editor.','Compare export, start both in new chats.'], 'Default counter=0, alternate counter=5.',scenario)
    add('status_template','inferred','Nonempty status template is guide-reported; test literal rendering first.',
        ['Inspect status in editor and chat; re-export.'], 'Literal SPAICE STATUS appears in status, not automatically in prose.',lambda d,r:r.update(status_template='SPAICE STATUS'))
    add('prompt_template','inferred','Nonempty prompt_template is not in supplied export; literal marker only to determine placement.',
        ['Inspect editor and generated context if available, not secret content; re-export.'], 'Marker is preserved as a string; its runtime effect remains to establish.',lambda d,r:r.update(prompt_template='SPAICE PROMPT MARKER'))
    unknown=set(ids)-{p['id'] for p in probes}
    if unknown:raise ValueError('Unknown probe names in object_ids: '+', '.join(sorted(unknown)))
    return {'native_verified':False,'scope':'Private editor experiments; never a certified import. Inferred payloads may be rejected or silently ignored. Baselines also require native tests. Logic Tester excludes LLM calls and cannot prove retrieval. No remote requests.', 'probes':probes}
