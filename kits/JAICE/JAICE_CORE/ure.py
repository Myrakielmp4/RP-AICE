"""First-party JAICE orchestration of user-supplied Universal Roleplay Engines 0.1.0.

The four JS templates are adapted from the user-supplied URE kit.
Each remains autonomous; this host-side tool does not coordinate native scripts.
"""
from __future__ import annotations
import json
import re
from pathlib import Path
from .catalog import HOME, SCRIPTS
from .workspace import WorkspaceError
from .audit import analyze_text
from .common import sha

ENGINES = (
    ('umwc','script.ure.umwc','AUTHOR_WORLD','ure_memory_v06',
     'Monde, preuves, lore, mémoire, chronologie, souvenirs à provenance explicite'),
    ('lcse','script.ure.lcse','AUTHOR_SOCIAL','ure_social_v06',
     'Personnages, relations, langage vocal / écrit / gestuel, psychologie et émotions'),
    ('rine','script.ure.rine','AUTHOR_NARRATIVE','ure_integrity_v06',
     'Cohérence, agence du joueur, formats Markdown, POV, contrôle des réponses accessibles'),
    ('awse','script.ure.awse','AUTHOR_SIMULATION','ure_simulation_v06',
     'Échelles et dimensions, simulation physique, ressources, écologie, jeu / magie facultatifs'),
)


def _full_script(engine_id):
    rel=SCRIPTS[engine_id][0]
    source=(HOME/'templates'/rel).read_text(encoding='utf-8')
    return source




def profile_suite(ws,paths):
    if not isinstance(paths,list) or not paths or len(paths)>8 or any(not isinstance(p,str) for p in paths):
        raise WorkspaceError('1 à 8 chemins JS attendus')
    found=[];issues=[];capsules=[]
    for path in paths:
        if not path.lower().endswith('.js'):raise WorkspaceError('Les moteurs sont des scripts .js')
        source=ws.read(path)
        count=len(source.encode('utf-8'))
        matches=[(item[0],item[2],item[3]) for item in ENGINES if 'const '+item[2]+' = {' in source]
        if len(matches)!=1:
            issues.append({'path':path,'issue':'AUTHOR_BLOCK_MISSING_OR_AMBIGUOUS'});continue
        short,author,capsule=matches[0]
        pattern=r'\bconst\s+'+author+r'\s*=\s*\{\s*enabled:\s*(true|false)\b'
        match=re.search(pattern,source)
        if not match:issues.append({'path':path,'issue':'AUTHOR_ENABLED_UNRECOGNIZED'})
        if count>400_000:issues.append({'path':path,'issue':'SCRIPT_SIZE_LIMIT'})
        test=analyze_text(path,source,root=ws.root)
        if any(f['severity']=='blocking' for f in test['findings']):
            issues.append({'path':path,'issue':'LINT_BLOCKING', 'rules':[f['rule'] for f in test['findings'] if f['severity']=='blocking'][:3]})
        capsules.append(capsule)
        found.append({'path':path,'engine':short.upper(),'owner':author,'capsule':capsule,'author_enabled':bool(match and match.group(1)=='true'),
                      'bytes':count,'sha256':sha(source),'blocking':test['counts'].get('blocking',0),
                      'note':'enabled ne démontre pas que les règles d’univers sont valides'})
    if len(capsules)!=len(set(capsules)):
        issues.append({'issue':'CAPSULE_COLLISION','detail':'Plusieurs scripts URE de même rôle peuvent se réécrire mutuellement.'})
    return {'ready':not issues,'engines':found,'issues':issues,'source':'URE v0.1.0 / JAICE-maintained template revisions',
            'limitations':['platform_persistence_not_verified','post_process_hook_not_verified',
                           'chat_history_shape_not_verified','script_execution_order_not_verified'],
            'policy':'La simulation locale teste le JavaScript, pas les capacités réelles de JanitorAI.'}


def matrix_suite(ws,paths,messages,turns=12,budget_bytes=30_000):
    """Test execution-order and simulated-persistence matrix with bounded state.

    Four local combinations are deliberately independent runs. This cannot
    certify the actual scheduling, history availability or storage of JanitorAI.
    """
    from .simulate import simulate
    if not isinstance(turns,int) or type(turns) is not int or not (1<=turns<=60):
        raise WorkspaceError('URE matrix : 1 à 60 tours attendus')
    if not isinstance(budget_bytes,int) or type(budget_bytes) is not int or not (2000<=budget_bytes<=180000):
        raise WorkspaceError('URE matrix : budget_bytes entre 2000 et 180000 requis')
    if not isinstance(messages,list) or not messages or len(messages)>30 or any(not isinstance(x,str) for x in messages):
        raise WorkspaceError('URE matrix : liste de messages texte non vide, 30 maximum')
    reviewed=profile_suite(ws,paths)
    if not reviewed['ready']:raise WorkspaceError('URE matrix : profile des scripts invalide : '+str(reviewed['issues'][:3]))
    scripts=[{'name':p,'source':ws.read(p)} for p in paths]
    sequence=[messages[i%len(messages)] for i in range(turns)]
    original='[JAICE_URE_BASELINE_PROBE] Unchanged base scene.'
    cases=[]
    for order,arr in (('forward',scripts),('reverse',list(reversed(scripts)))):
        for persist in (True,False):
            result=simulate(arr,sequence,character={'scenario':original},persist=persist)
            duplicate=[];missing=[];invalid=[];baseline=True;peak=0
            for turn in result['turns']:
                scene=turn['scenario']
                if not scene.startswith(original):baseline=False
                peak=max(peak,turn['scenario_bytes'])
                for rec in reviewed['engines']:
                    key=rec['capsule']
                    begin,end='[[URE::'+key+'::BEGIN]]','[[URE::'+key+'::END]]'
                    a,z=scene.count(begin),scene.count(end)
                    if a>1 or z>1:
                        if key not in duplicate:duplicate.append(key)
                    elif a==z==0:
                        if key not in missing:missing.append(key)
                    else:
                        try:
                            if a!=1 or z!=1 or scene.index(end)<scene.index(begin):raise ValueError('marker pair')
                            raw=scene.split(begin,1)[1].split(end,1)[0]
                            data=json.loads(raw,parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))
                            if not isinstance(data,dict) or not isinstance(data.get('b'),dict):raise ValueError('packet shape')
                        except (ValueError,TypeError):
                            if key not in invalid:invalid.append(key)
            cases.append({'order':order,'persist':persist,'success':result['success'],
                          'turns':len(result['turns']),'max_scenario_bytes':peak,
                          'end_scenario_bytes':result['turns'][-1]['scenario_bytes'] if result['turns'] else 0,
                          'budget_exceeded':peak>budget_bytes, 'baseline_preserved':baseline,
                          'duplicate_capsules':duplicate,'missing_capsules':missing,'invalid_capsules':invalid,'runtime_findings':result['findings'][:5]})
    return {'ready':all(c['success'] and c['baseline_preserved'] and not c['duplicate_capsules'] and not c['missing_capsules'] and not c['invalid_capsules'] and not c['budget_exceeded'] for c in cases),
            'cases':cases,'budget_bytes':budget_bytes,'limitations':reviewed['limitations'],
            'scope':'Local Node vm matrix, not proof of JanitorAI execution order/persistence.'}
