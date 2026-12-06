"""Deterministic subset of the editorial plan. Never execute input code or call a model."""
from random import Random
from copy import deepcopy
from .editor_plan import audit_editor_plan, preview_gates, fits

class Unavailable(Exception):pass

def simulate(request):
    if not isinstance(request,dict):raise ValueError('Expected request object')
    p=request.get('plan');audit=audit_editor_plan(p)
    if not audit['ready']:raise ValueError('Invalid editor plan')
    turns=request.get('turns',[]);mode=request.get('llm_mode','skip');seed=request.get('seed',0)
    if not isinstance(turns,list) or len(turns)>1000 or mode not in ('skip','fallback') or type(seed) is not int:raise ValueError('Invalid simulation options (local maximum 1000 turns)')
    state=preview_gates(p,request.get('state',{}))['state'];specs={v['id']:v for v in p['variables']};rng=Random(seed);trace=[];complete=True
    by_id={r['id']:r for phase in ('before','after') for r in p['rules'][phase]}
    for i,t in enumerate(turns):
        if not isinstance(t,dict) or any(not isinstance(t[k],str) for k in ('user','previous_companion','generated') if k in t):raise ValueError('Turn messages must be strings')
        outcomes=t.get('outcomes',{})
        if not isinstance(outcomes,dict):raise ValueError('Expected outcomes object keyed by rule ID')
        for rid,updates in outcomes.items():
            r=by_id.get(rid)
            if r is None or r['kind'] not in ('script','llm'):raise ValueError('Outcome must target a script or LLM rule: '+str(rid))
            if r['kind']=='llm' and mode=='fallback':raise ValueError('Cannot supply LLM outcomes in fallback mode')
            allowed=r['writes'] if r['kind']=='script' else r['may_update']
            if not isinstance(updates,dict) or any(k not in allowed or not fits(v,specs[k]) for k,v in updates.items()):raise ValueError('Invalid or out-of-scope outcome for '+rid)
        consumed=set()
        record={'turn':i+1,'initial':deepcopy(state),'rules':[]}
        def evaluate(c,phase):
            op=c['op']
            if op=='always':return True
            if op=='all':return all(evaluate(x,phase) for x in c['conditions'])
            if op=='any':return any(evaluate(x,phase) for x in c['conditions'])
            if op=='chance':return rng.random()*100<c['percent']
            if op=='message':
                source=c['source']
                if c['comparison']!='contains' or source=='scan' or (source=='generated' and phase=='before') or source not in t:raise Unavailable('Message source or comparison not simulated')
                return c['value'] in t[source]
            a,b=state[c['variable']],c['value']
            return {'eq':lambda:a==b,'ne':lambda:a!=b,'gt':lambda:a>b,'gte':lambda:a>=b,'lt':lambda:a<b,'lte':lambda:a<=b,'contains':lambda:b in a,'not_contains':lambda:b not in a,'starts_with':lambda:a.startswith(b)}[op]()
        def actions(aa):
            # Atomic local policy: unsupported action does not partially apply this rule.
            result=deepcopy(state)
            for a in aa:
                op,k=a['op'],a['variable'];s=specs[k]
                if op=='set':v=a['value']
                elif op=='toggle':v=not result[k]
                elif op in ('increase','decrease'):v=max(s['min'],min(s['max'],result[k]+a['value']*(1 if op=='increase' else -1)))
                else:raise Unavailable('Expression not executed')
                if not fits(v,s):raise Unavailable('Invalid resulting state')
                result[k]=v
            state.update(result)
        for phase in ('before','after'):
            for r in p['rules'][phase]:
                e={'id':r['id'],'phase':phase,'status':'not_triggered'};old=deepcopy(state)
                try:
                    if evaluate(r['condition'],phase):
                        if r['kind']=='logic':actions(r['actions']);e['status']='applied'
                        elif r['id'] in outcomes:
                            state.update(deepcopy(outcomes[r['id']]));consumed.add(r['id']);e['status']='supplied_outcome'
                        elif r['kind']=='llm' and mode=='fallback':
                            if evaluate(r['fallback']['condition'],phase):actions(r['fallback']['actions']);e['status']='fallback_applied'
                            else:e['status']='fallback_not_triggered'
                        else:raise Unavailable('Script or LLM not executed')
                except Unavailable as exc:complete=False;e.update(status='unmodeled',reason=str(exc))
                e['updates']={k:v for k,v in state.items() if old[k]!=v};record['rules'].append(e)
            record[phase+'_state']=deepcopy(state);record[phase+'_availability']=preview_gates(p,state)['availability']
        if set(outcomes)-consumed:raise ValueError('Outcomes supplied for untriggered or unmodeled conditions: '+', '.join(sorted(set(outcomes)-consumed)))
        trace.append(record)
    return {'native_verified':False,'complete':complete,'supplied_outcomes':sum(e['status']=='supplied_outcome' for t in trace for e in t['rules']),'scope':'Local editor-plan model; sequential writes, atomic rule actions, clamped increments, literal case-sensitive matching and seeded chance are simulation conventions; no Luau, regex, retrieval or LLM; fallback only when explicitly selected; supplied script/LLM updates are replay inputs, not executed or validated for semantic correctness','state':state,'trace':trace}
