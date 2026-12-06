"""Dependency inventory of validated editor plans; not native runtime dataflow."""
import re
from .editor_plan import audit_editor_plan
from .luau_review import review_luau


def analyze_plan(plan):
    audit=audit_editor_plan(plan)
    base={'ready':audit['ready'],'native_verified':False,'audit':audit,
          'scope':'Declared writers and condition/gate readers; lexical code references only, prompts and dynamic indexing not resolved. Shared writers are review hints, not conflicts. Status or external consumer usage may be absent.'}
    if not audit['ready']:
        # Never traverse or execute a rejected plan. Surface the authoritative audit
        # findings while preserving the established dependency diagnostic code.
        findings=[]
        for finding in audit['findings']:
            f=dict(finding)
            if f['code']=='PHASE_INPUT':
                f.update(code='PHASE_SOURCE',audit_code='PHASE_INPUT')
                match=re.match(r'^rules\.before\[(\d+)\]',f['path'])
                if match and isinstance(plan,dict) and isinstance(plan.get('rules'),dict):
                    rows=plan['rules'].get('before')
                    index=int(match.group(1))
                    if isinstance(rows,list) and index<len(rows) and isinstance(rows[index],dict) and isinstance(rows[index].get('id'),str):
                        f['rule']=rows[index]['id']
            findings.append(f)
        return {**base,'findings':findings}
    variables={v['id']:{'writers':[], 'condition_readers':[], 'chapter_readers':[], 'action_readers':[], 'code_readers':[]} for v in plan['variables']}
    findings=[];code_findings=[];rules=[]
    def mark(v,field,owner):
        if v in variables and owner not in variables[v][field]:variables[v][field].append(owner)
    def condition(c,owner,field,phase):
        if c['op'] in ('eq','ne','gt','gte','lt','lte','contains','not_contains','starts_with'):mark(c['variable'],field,owner)
        if c['op'] in ('all','any'):
            for child in c['conditions']:condition(child,owner,field,phase)
    def code(src,owner,phase,kind,path):
        r=review_luau({'code':src,'variables':list(variables),'phase':phase,'kind':kind})
        for v in r['metrics']['direct_state_references']:mark(v,'code_readers',owner)
        code_findings.extend({**f,'rule':owner,'path':path} for f in r['findings'])
    def actions(aa,owner,phase):
        for i,a in enumerate(aa):
            v=a['variable'];mark(v,'writers',owner)
            if a['op'] in ('toggle','increase','decrease'):mark(v,'action_readers',owner)
            if a['op']=='expression':code(a['code'],owner,phase,'expression',f'action[{i}]')
    for phase in ('before','after'):
        for r in plan['rules'][phase]:
            owner=r['id'];condition(r['condition'],owner,'condition_readers',phase)
            if r['kind']=='logic':actions(r['actions'],owner,phase)
            elif r['kind']=='script':
                for v in r['writes']:mark(v,'writers',owner)
                code(r['code'],owner,phase,'script','code')
            else:
                for v in r['may_update']:mark(v,'writers',owner)
                condition(r['fallback']['condition'],owner,'condition_readers',phase)
                actions(r['fallback']['actions'],owner,phase)
            rules.append({'id':owner,'phase':phase,'kind':r['kind']})
    for b in plan['lorebooks']:
        for c in b['chapters']:
            if 'condition' in c:condition(c['condition'],b['key']+'/'+c['key'],'chapter_readers',None)
    return {**base,'variables':variables,'rules':rules,'findings':findings,'code_findings':code_findings,
            'shared_writers':[{'variable':v,'writers':d['writers']} for v,d in variables.items() if len(d['writers'])>1],
            'unreferenced':[v for v,d in variables.items() if not any(d.values())],
            'read_without_writer':[v for v,d in variables.items() if not d['writers'] and any(d[k] for k in d if k!='writers')]}
