"""Conservative trace of JanitorAI Scenario capsules in the local simulator.

A trace is evidence about the local Node harness, never persistence on JanitorAI.
"""
import re
from pathlib import Path
from .js import tokenize
from .simulate import simulate
from .workspace import WorkspaceError

MARKER=re.compile(r'\[\[URE::([a-zA-Z0-9_.-]{1,100})::(BEGIN|END)\]\]')


def capsules_in(scenario):
    stack={};count={};segments=[];issues=[]
    for match in MARKER.finditer(scenario):
        key,kind=match.group(1),match.group(2)
        if kind=='BEGIN':
            if key in stack:
                issues.append({'rule':'MEMORY_NESTED_CAPSULE','severity':'blocking','capsule':key})
            else:stack[key]=match
        else:
            if key not in stack:
                issues.append({'rule':'MEMORY_ORPHAN_END','severity':'blocking','capsule':key})
            else:
                start=stack.pop(key)
                count[key]=count.get(key,0)+1
                segments.append((start.start(),match.end(),key,scenario[start.end():match.start()]))
    for key in stack:
        issues.append({'rule':'MEMORY_UNCLOSED_CAPSULE','severity':'blocking','capsule':key})
    for key,n in count.items():
        if n>1:issues.append({'rule':'MEMORY_DUPLICATE_CAPSULE','severity':'blocking','capsule':key,'count':n})
    residual=scenario
    # Remove only fully paired capsules. Do not invent a strategy for broken markers.
    for lo,hi,_,_ in sorted(segments,reverse=True):residual=residual[:lo]+residual[hi:]
    capsules=[{'id':key,'count':count[key],
               'payload_bytes':sum(len(content.encode('utf-8')) for _,_,k,content in segments if k==key)}
              for key in sorted(count)]
    return {'capsules':capsules,'issues':issues,'residual_text':residual.strip()}


def trace_memory(ws,paths,messages,scenario='',persist=True,budget_bytes=30000):
    if not isinstance(paths,list) or not 1<=len(paths)<=8 or any(not isinstance(x,str) for x in paths):
        raise WorkspaceError('1 à 8 scripts attendus pour memory_trace')
    if len(set(paths))!=len(paths) or any(Path(p).suffix.lower() not in ('.js','.mjs','.cjs') for p in paths):
        raise WorkspaceError('Chemins JS distincts requis pour memory_trace')
    if not isinstance(messages,list) or not 1<=len(messages)<=120 or any(not isinstance(x,str) for x in messages):
        raise WorkspaceError('1 à 120 messages attendus pour memory_trace')
    if not isinstance(scenario,str) or len(scenario.encode('utf-8'))>200000:
        raise WorkspaceError('Scénario initial requis (max 200 Ko)')
    if not isinstance(budget_bytes,int) or not 100<=budget_bytes<=200000:
        raise WorkspaceError('budget_bytes hors bornes de simulation')
    scripts=[{'name':p,'source':ws.read(p)} for p in paths]
    # Ownership is declared by an ordinary JS binding. Do not infer ownership
    # from a capsule mentioned in comments or read-only compatibility code.
    owners={}
    for script in scripts:
        tokens,_=tokenize(script['source'])
        for i,t in enumerate(tokens[:-2]):
            if t.value=='ownCapsule' and tokens[i+1].value=='=' and tokens[i+2].kind=='string':
                key=tokens[i+2].value[1:-1]
                if re.fullmatch(r'[a-zA-Z0-9_.-]{1,100}',key):
                    owners.setdefault(key,set()).add(script['name'])
    collisions=[{'rule':'MEMORY_OWNER_COLLISION','severity':'blocking','capsule':key,
                 'scripts':sorted(paths),'message':'Plusieurs scripts revendiquent la même capsule ; vérifier leur propriété avant publication'}
                for key,paths in sorted(owners.items()) if len(paths)>1]
    result=simulate(scripts,messages,character={'scenario':scenario},persist=persist)
    details=[];findings=list(collisions)
    base=scenario.strip()
    for turn in result['turns']:
        scanned=capsules_in(turn['scenario'])
        text=scanned['residual_text']
        preserved=base in text if base else True
        t={'number':turn['turn'],'scenario_bytes':turn['scenario_bytes'],
           'original_scenario_preserved':preserved,'capsules':scanned['capsules'],
           'over_budget':turn['scenario_bytes']>budget_bytes,'unrecognized_state_possible':True}
        details.append(t)
        if not preserved:findings.append({'rule':'MEMORY_AUTHOR_TEXT_LOST','severity':'blocking','turn':turn['turn'],
                                          'message':'Le texte de scénario original ne figure plus hors des capsules URE'})
        if t['over_budget']:findings.append({'rule':'MEMORY_BUDGET_EXCEEDED','severity':'warning','turn':turn['turn'],
                                             'budget_bytes':budget_bytes})
        for issue in scanned['issues']:findings.append({**issue,'turn':turn['turn']})
    if not result['success']:
        findings.extend(result['findings'])
    return {'paths':paths,'persist':persist,'capsule_owners':{key:sorted(value) for key,value in owners.items()},'turns':details,'findings':findings,
            'success':result['success'],'ready':result['success'] and not any(x['severity']=='blocking' for x in findings)
                      and not any(t['over_budget'] for t in details),
            'scope':'Test local Node vm (scripts de confiance). Seules les capsules [[URE::...]] sont analysées ; toute autre forme de stockage exige revue. Persistance réelle JanitorAI non vérifiée.'}
