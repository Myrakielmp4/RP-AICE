"""Repeatable test vectors for the editor-plan model. Does not execute source code."""
from .editor_plan import audit_editor_plan, preview_gates
from .simulation import simulate


def run_suite(request):
    if not isinstance(request,dict):raise ValueError('Expected suite object')
    plan=request.get('plan');audit=audit_editor_plan(plan)
    if not audit['ready']:raise ValueError('Invalid editor plan')
    cases=request.get('cases')
    if not isinstance(cases,list) or not 1<=len(cases)<=100:raise ValueError('Expected 1–100 cases (local limit)')
    ids=set();total=0
    for case in cases:
        if not isinstance(case,dict) or not isinstance(case.get('id'),str) or not case['id'].strip() or case['id'] in ids:raise ValueError('Expected distinct nonblank case IDs')
        ids.add(case['id']);turns=case.get('turns',[])
        if isinstance(turns,list):total+=len(turns)
    if total>10000:raise ValueError('Suite exceeds 10000-turn local limit')
    records=[];counts={'pass':0,'fail':0,'error':0}
    for case in cases:
        rec={'id':case['id'],'status':'error'}
        try:
            ex=case.get('expect')
            if not isinstance(ex,dict) or not ex or set(ex)-{'state','availability','complete'}:raise ValueError('Expected nonempty state, availability or complete assertion')
            if 'complete' in ex and type(ex['complete']) is not bool:raise ValueError('Expected boolean complete assertion')
            for key in ('state','availability'):
                if key in ex and (not isinstance(ex[key],dict) or not ex[key]):raise ValueError('Expected nonempty '+key+' assertion map')
            r=simulate({'plan':plan,**{k:case[k] for k in ('turns','state','seed','llm_mode') if k in case}})
            actual={'complete':r['complete'],'state':r['state'],'availability':preview_gates(plan,r['state'])['availability']}
            differences=[]
            if actual['complete']!=ex.get('complete',True):differences.append({'field':'complete','expected':ex.get('complete',True),'actual':actual['complete']})
            for key in ('state','availability'):
                for k,v in ex.get(key,{}).items():
                    if k not in actual[key]:raise ValueError('Unknown assertion field '+key+'.'+k)
                    value=actual[key][k]
                    # JSON boolean is distinct from a numeric value, while 1 and 1.0 compare numerically.
                    if value!=v or (type(value) is bool)!=(type(v) is bool):differences.append({'field':key+'.'+k,'expected':v,'actual':value})
            rec.update(status='fail' if differences else 'pass',differences=differences,complete=r['complete'],supplied_outcomes=r['supplied_outcomes'],turns=len(r['trace']))
        except (ValueError,TypeError,OverflowError,KeyError) as e:rec['error']=str(e)
        records.append(rec);counts[rec['status']]+=1
    return {'ready':counts['pass']==len(cases),'native_verified':False,'counts':counts,'cases':records,'scope':'Local scenario assertions on final state and gate availability; complete is model coverage, not runtime correctness. Explicit supplied outcomes are test fixtures; no Luau, LLM, or native execution.'}
