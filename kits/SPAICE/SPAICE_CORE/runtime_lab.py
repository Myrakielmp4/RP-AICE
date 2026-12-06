"""Disposable zero-extra-LLM-rule probes for the native editor. No runtime claims."""
from .builder import build


def _check(domain, phase):
    if domain not in ('A', 'B') or phase not in ('phase_1', 'phase_2'):
        raise ValueError('Unknown laboratory domain or phase')


def expected_update(domain, phase, state, message):
    """Local reference for one invocation, NOT a model of regeneration/scheduling."""
    _check(domain, phase)
    if not isinstance(state, dict) or message != f'[spaice-lab:{domain}]':
        return {}
    key = 'counter' if phase == 'phase_1' else 'after_count'
    old = state.get(key)
    if type(old) is not int or not 0 <= old < 10:
        return {}
    if phase == 'phase_1':
        return {'counter':old+1,'flag':True,'note':domain+'_UPDATED'}
    return {'after_count':old+1}


def lua_code(domain, phase):
    _check(domain, phase)
    key = 'counter' if phase == 'phase_1' else 'after_count'
    updates = f'{key}=n+1' + (f', flag=true, note="{domain}_UPDATED"' if phase=='phase_1' else '')
    return '\n'.join([f'if user_message ~= "[spaice-lab:{domain}]" or type(state) ~= "table" then return {{}} end',
                      f'local n=state.{key}',
                      'if type(n)~="number" or not (n>=0 and n<10 and n%1==0) then return {} end',
                      'return {'+updates+'}'])


def make_lab():
    """Reviewed synthetic candidates, private; no remote resources or LLM rules."""
    payloads=[]
    for domain in ('A','B'):
        variables=[{'id':k,'name':f'{domain} {k}','type':'number','default':0,'min':0,'max':10,'integer':True,'hide_from_status':False} for k in ('counter','after_count')]
        variables += [{'id':'flag','name':domain+' flag','type':'boolean','default':False,'hide_from_status':False,'true_description':'On','false_description':'Off'},
                      {'id':'note','name':domain+' note','type':'text','default':domain+'_IDLE','hide_from_status':False}]
        rules={phase:[{'type':'logic','id':'lab_'+phase,'label':domain+' '+phase,'condition':{'type':'always'},'actions':[{'type':'run_code','code':lua_code(domain,phase)}]}] for phase in ('phase_1','phase_2')}
        draft={'name':'SPAICE LAB — '+domain,'description':'Disposable isolation and regeneration experiment. Do not publish.','short_description':'Private runtime experiment.','user_instructions':f'Send exactly [spaice-lab:{domain}] in a disposable test chat. Observe variable status, not prose.','fallback_user_instructions':'No narrative claims or additional model calls are required by this Playbook.','hide_on_owner_profile':True,'allow_use_as_template':False,'very_nsfw':False,'definition':{'variables':variables,'starting_context':{'lorebooks':[]},'rules':rules,'starting_scenarios':[],'status_template':None,'prompt_template':None},'lorebooks':[],'lorebook_ids':[]}
        result=build({'draft':draft,'metadata':{},'reviewed':True})
        if not result['ready']:
            raise ValueError('Lab candidate failed local validation: '+str(result['errors']))
        payloads.append(result['payload'])
    return {'schema':'spaice.runtime-lab/v1','native_verified':False,'additional_llm_rules':0,'playbooks':payloads,
            'observations':{'regeneration':None,'visibility':None,'status_display':None,'after_phase_user_message':None,'isolation':None,'text_persistence':None},
            'scope':'Observed-shape private candidates. Run in disposable chats only. Normal chat generation may cost credits; no LLM rules are installed. Logic Tester cannot certify actual chat rollback, display or scheduling. See references/RUNTIME_LAB.md.'}
