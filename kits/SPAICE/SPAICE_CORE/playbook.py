"""Community guide budgets plus observed native sample checks; no execution."""
import math
LIMITS={'variables':15,'rules':15,'llm_rules':3,'scripts':3,'lorebooks':4,'starting_scenarios':19,'text_chars':200}
ROOT_KEYS={'starting_context','variables','rules','starting_scenarios'}
def number(x):return type(x) in (int,float) and (type(x) is int or math.isfinite(x))
def _text_volume(strings):
    chars=size=0
    for text in strings:
        chars+=len(text)
        if size is not None:
            try:size+=len(text.encode('utf-8'))
            except UnicodeEncodeError:size=None
    return chars,size


def _context_inventory(root):
    """Stored observed fields only; no prediction of model visibility or execution."""
    phases={}
    for phase in ('phase_1','phase_2'):
        rules=root['rules'][phase];code=[];expressions=[];unknown_rules=unknown_actions=0
        for rule in rules:
            if rule.get('type')!='logic':unknown_rules+=1;continue
            for action in rule['actions']:
                typ=action.get('type')
                if typ=='run_code':code.append(action['code'])
                elif typ=='set_from_expression':expressions.append(action['expression'])
                elif typ not in ('set','toggle'):unknown_actions+=1
        phases[phase]={'rules':len(rules),'run_code_actions':len(code),'run_code_source_utf8_bytes':_text_volume(code)[1],
                       'expression_actions':len(expressions),'expression_source_utf8_bytes':_text_volume(expressions)[1],
                       'unobserved_rule_types':unknown_rules,'unobserved_action_types':unknown_actions}
    variables=root['variables'];visibility={'hidden':0,'visible':0,'unspecified':0}
    for v in variables:
        visibility['hidden' if v.get('hide_from_status') is True else 'visible' if v.get('hide_from_status') is False else 'unspecified']+=1
    chars,size=_text_volume(v['default'] for v in variables if v.get('type')=='text')
    templates={}
    for k in ('prompt_template','status_template'):
        value=root.get(k)
        templates[k]={'status':'absent' if k not in root else 'null' if value is None else 'declared',
                      'source_utf8_bytes':_text_volume([value])[1] if isinstance(value,str) else None}
    return {'phases':phases,'unobserved_phase_keys':sorted(set(root['rules'])-{'phase_1','phase_2'}),
            'variables':{'count':len(variables),'status_visibility':visibility,'text_default_chars':chars,'text_default_utf8_bytes':size},
            'templates':templates,'actual_injected_tokens':None,'live_state_utf8_bytes':None,
            'scope':'Known observed source fields, not complete unknown rule forms. Status visibility does not establish model visibility; default text and template/code source bytes are not live state, rendered output, injection or tokens.'}


def audit_playbook(d,kind):
    from .native import report
    findings=[]; metrics={}; unknown=['Native sample plus community guide V.2 budgets; not official validator or live import','Runtime writes, LLM rule schema, chapter gating action/condition schema, phase semantics and Luau API require editor inspection and Logic Tester','Remote lorebook/chapter existence, polarity, ownership and retrieval require current editor evidence','Nonempty scenario presets, active Playbook count, branch/regeneration and generated prose not verified']
    def add(code,path,msg,level='blocking'):
        findings.append(dict(rule=code,location=path,message=msg,severity=level,confidence='local-observed-or-guide'))
    def array(v,path,limit,code):
        if not isinstance(v,list):add('FIELD_TYPE',path,'Expected array');return []
        if len(v)>limit:add(code,path,f'{len(v)} exceeds guide limit {limit}')
        return v
    root=d.get('definition') if kind=='playbook' else d
    if kind=='playbook':
        for k in ('name','description'):
            if not isinstance(d.get(k),str):add('FIELD_TYPE',k,'Expected string')
    if not isinstance(root,dict):add('FIELD_TYPE','definition','Expected object');return report(kind,findings,unknown,metrics)
    for k in ROOT_KEYS-root.keys():add('MISSING_ROOT',k,'Missing guide root field')
    variables=array(root.get('variables'),'variables',15,'VARIABLE_LIMIT');metrics['variables']=len(variables)
    ids=set()
    for i,v in enumerate(variables):
        p=f'variables[{i}]'
        if not isinstance(v,dict):add('VARIABLE_SHAPE',p,'Expected object');continue
        id=v.get('id');typ=v.get('type');default=v.get('default')
        if not isinstance(id,str) or not id.strip():add('VARIABLE_ID',p,'Expected nonblank stable ID')
        elif id in ids:add('VARIABLE_ID_DUPLICATE',p,id)
        else:ids.add(id)
        if typ=='text':
            if not isinstance(default,str):add('VARIABLE_DEFAULT',p,'Expected text default')
            elif len(default)>200:add('TEXT_LIMIT',p,'Text default exceeds 200 characters')
        elif typ=='boolean':
            if type(default) is not bool:add('VARIABLE_DEFAULT',p,'Expected boolean default')
        elif typ=='number':
            if not number(default):add('VARIABLE_DEFAULT',p,'Expected finite number default')
            lo,hi=v.get('min'),v.get('max')
            if ('min' in v and not number(lo)) or ('max' in v and not number(hi)):add('NUMBER_BOUNDS',p,'Invalid numeric bound')
            elif (number(lo) and number(hi) and lo>hi) or (number(default) and ((number(lo) and default<lo) or (number(hi) and default>hi))):add('NUMBER_BOUNDS',p,'Default or range inconsistent')
            if v.get('integer') is True and number(default) and default%1:add('NUMBER_INTEGER',p,'Integer variable has fractional default')
            if 'status_tiers' in v:
                tiers=v['status_tiers'];prev=lo if number(lo) else None
                if not isinstance(tiers,list):add('FIELD_TYPE',p+'.status_tiers','Expected array')
                else:
                    for j,t in enumerate(tiers):
                        q=f'{p}.status_tiers[{j}]'
                        if not isinstance(t,dict):add('FIELD_TYPE',q,'Expected object');continue
                        if j==len(tiers)-1:
                            if 'upper_bound' in t:add('TIER_FINAL',q,'Final tier omits upper_bound')
                        else:
                            b=t.get('upper_bound')
                            if not number(b) or (prev is not None and b<=prev) or (number(hi) and b>hi):add('TIER_BOUNDS',q,'Bound must rise, exceed min and not exceed max')
                            if number(b):prev=b
        else:add('VARIABLE_TYPE',p,'Unknown type; verify against editor','warning')
    rules=root.get('rules');n=0
    if not isinstance(rules,dict):add('FIELD_TYPE','rules','Expected phase mapping')
    else:
        for phase in ('phase_1','phase_2'):
            if not isinstance(rules.get(phase),list):add('FIELD_TYPE','rules.'+phase,'Expected array')
            else:n+=len(rules[phase])
        if n>15:add('RULE_LIMIT','rules',f'{n} exceeds 15 rules')
        if set(rules)-{'phase_1','phase_2'}:add('RULE_PHASE_UNKNOWN','rules','Extra phase keys require editor verification','warning')
    metrics['rules_in_known_phases']=n
    scenarios=array(root.get('starting_scenarios'),'starting_scenarios',19,'SCENARIO_LIMIT');metrics['starting_contexts']=len(scenarios)+1
    context=root.get('starting_context')
    if not isinstance(context,dict):add('FIELD_TYPE','starting_context','Expected object')
    elif 'lorebooks' in context:metrics['lorebooks_in_default_context']=len(array(context['lorebooks'],'starting_context.lorebooks',4,'LOREBOOK_LIMIT'))
    from .playbook_native import check_native
    check_native(d,root,variables,add,metrics)
    if not any(f['severity']=='blocking' for f in findings):metrics['context_inventory']=_context_inventory(root)
    r=report(kind,findings,unknown,metrics);r['scope']='Observed sample structural checks plus community-guide budgets; no live import or runtime verification';return r
