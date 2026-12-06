"""Community guide budgets plus observed native sample checks; no execution."""
import math
LIMITS={'variables':15,'rules':15,'llm_rules':3,'scripts':3,'lorebooks':4,'starting_scenarios':19,'text_chars':200}
ROOT_KEYS={'starting_context','variables','rules','starting_scenarios'}
def number(x):return type(x) in (int,float) and (type(x) is int or math.isfinite(x))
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
    r=report(kind,findings,unknown,metrics);r['scope']='Observed sample structural checks plus community-guide budgets; no live import or runtime verification';return r
