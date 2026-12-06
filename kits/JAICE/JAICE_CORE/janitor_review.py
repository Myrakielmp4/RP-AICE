"""Janitor-first, evidence-led review of one bot and its sandbox scripts.

This orchestrates existing concrete tools; it does not guess canon, LLM behaviour,
JanitorAI persistence or moderation decisions.  The output distinguishes a
direct content gate from the expert checks required before publication.
"""
from pathlib import Path
import json
import re
from .audit import narrative, strict_json, analyze_text, bot_data, opening_views
from .bot_folders import read_bot_directory
from .release import validate_release
from .js_coupling import analyze_context_coupling
from .workspace import WorkspaceError

REVIEW_TOPICS=(
    ('canon_and_relationships','Comparer nom, âge, apparence, histoire, relations et chronologie aux sources canoniques du projet.'),
    ('voice_and_examples','Tester la voix et les exemples avec désaccord, refus, silence, réparation, initiative et conséquences.'),
    ('player_agency','Lire chaque ouverture et chaque réponse de {{char}} : aucune action, perception, émotion, parole ou décision imposée à {{user}}.'),
    ('story_vs_logic','Conserver la personnalité dans la fiche et la logique ES6+ dans les scripts ; vérifier que les règles de monde n’écrasent pas le personnage.'),
    ('script_memory','Tester les capsules Scenario/Personality, le reset, l’ordre des moteurs, la croissance et la récupération d’état ; la persistance réelle JanitorAI est inconnue.'),
    ('content_warnings','Vérifier le rating, les tags officiels, les CW visibles, Dead Dove et toutes les guidelines applicables sur le contenu complet.'),
    ('visual_avatar_and_bio','Examiner visuellement avatar et images de bio, provenance/droits et présentation HTML réelle sur JanitorAI.'),
    ('runtime_uncertainty','Report unverified runtime assumptions; local simulation does not certify platform behavior.'),
)


def review_bot(ws,path,scripts=None,simulate_scripts=False,canon_contract=None,lorebooks=None):
    """Return actionable data and explicit uncertainty for a JanitorAI authoring source."""
    if not isinstance(path,str) or not path.strip():
        raise WorkspaceError('Chemin de bot requis')
    if scripts is None:scripts=[]
    if not isinstance(scripts,list) or len(scripts)>48 or any(not isinstance(x,str) for x in scripts):
        raise WorkspaceError('scripts : liste de chemins JS attendue')
    is_folder=ws._safe(path).is_dir()
    if is_folder:
        folder=read_bot_directory(ws,path)
        data=folder['compiled']
        entries=[(entry['file'],entry['content']) for entry in folder['first_messages']]
        source_files=[*folder['files']]
        if folder['avatar']['valid']:source_files.append(folder['avatar']['file'])
        ignored=folder['ignored_files']
        source_notes=['Other supplied files outside the recognized bot fields: '+', '.join(ignored)] if ignored else []
        folder_warnings=folder['warnings']
    else:
        data,dupes=strict_json(ws.read(path))
        if not isinstance(data,dict):raise WorkspaceError('Document de bot JSON objet attendu')
        if dupes:raise WorkspaceError('Clés JSON dupliquées dans la fiche : '+', '.join(dupes[:10]))
        data=bot_data(data)
        views,_=opening_views(data)
        entries=[(path+'#'+loc,text) for loc,text in views]
        source_files=[path]
        ignored=[]
        source_notes=[];folder_warnings=[]
    # Let the release gate validate the declared links before reading resources.
    paths=list(dict.fromkeys(scripts))
    gate=validate_release(ws,path,paths,simulate_scripts=simulate_scripts,lorebooks=lorebooks)
    publish_gate=validate_release(ws,path,paths,simulate_scripts=False,mode='publish',lorebooks=lorebooks)
    paths=gate['declared_script_paths']
    inspected=[row['file'] for row in gate['scripts'] if row['status']=='inspected']
    unavailable=[p for p in paths if p not in inspected]
    valid_links=[row['file'] for row in gate['scripts'] if row['status'] in ('inspected','unavailable')]
    opener_reports=[]
    for filename,content in entries:
        opener_reports.append({
            'file':filename,
            'characters':len(content),
            'words':len(re.findall(r'\S+',content)),
            'findings':narrative(content),
            'ends_with_question':content.rstrip().endswith('?'),
            'notes':['Positionnement, rythme, initiative PNJ, naturel de la scène et point d’entrée du joueur : revue experte requise'],
        })
    bot_diagnostics=(analyze_text('_assembled_bot.json',json.dumps(data,ensure_ascii=False),root=ws.root) if is_folder else analyze_text(path,ws.read(path),root=ws.root))['findings']
    script_summaries=[{'path':row['file'],'bytes':row.get('bytes'),
                       'under_project_limit':row['bytes']<=400000 if 'bytes' in row else None,
                       'status':row['status']} for row in gate['scripts']]
    # Coupling is explicitly partial when any declared resource cannot be inspected.
    coupling_paths=inspected[:48]
    coupling=analyze_context_coupling({p:ws.read(p) for p in coupling_paths}) if coupling_paths else {'scripts':[],'shared_writes':[],
        'dependencies':[],'capsule_collisions':[],
        'summary':{'script_count':0,'shared_write_fields':0,'dependency_edges':0,'dynamic_or_indirect_accesses':0,
                   'capsule_collision_count':0,'unresolved_capsule_calls':0}}
    link_errors=any('SCRIPT_LINK_INVALID' in b or 'BOT_OPTIONS' in b for b in gate['blockers'])
    partial=bool(unavailable or link_errors or len(inspected)>48)
    if partial:source_notes.append('Script review incomplete: inspect all unresolved links and resources before claiming complete coverage.')
    from .janitor_consistency import canon_matrix,opening_matrix,resource_overlap
    from .memory_trace import trace_memory
    canon=canon_matrix(ws,path,canon_contract,inspected) if canon_contract and not partial else None
    if canon_contract and partial:source_notes.append('Canon contract review deferred: complete script inventory unavailable.')
    openings_comparison=opening_matrix(ws,path)
    memory=None
    if simulate_scripts and paths and gate['simulation'] and gate['ready'] and not partial:
        memory=trace_memory(ws,paths,['Hello.','/remember a clue','I disagree.','Thank you.'],
                            scenario=data.get('scenario',''),persist=True)
    reviews=[{'id':key,'verified':False,'instruction':prompt} for key,prompt in REVIEW_TOPICS]
    return {
        'bot':path,'format':'NUMBERED_FOLDER' if is_folder and folder['layout']=='numbered' else ('LEGACY_FOLDER' if is_folder else 'WORKING_JSON'),
        'meta':{'name':data.get('name'),'chat_name':data.get('chat_name'),'content_rating':data.get('content_rating','Unspecified'),
                'tags':data.get('tags',[])},
        'source_files':sorted(set(source_files)),
        'source_only_files':ignored,'source_notes':source_notes,
        'openings':opener_reports,'opening_matrix':openings_comparison,
        'canon_matrix':canon,'memory_trace':memory,
        'resource_overlap':resource_overlap(ws,path,valid_links[:48],lorebooks),
        'field_sizes':{k:len(data[k]) for k in ('personality','scenario','mes_example','bio_html') if isinstance(data.get(k),str)},
        'avatar':folder['avatar'] if is_folder else {'status':'no_embedded_image_review','visually_verified':False},
        'bot_diagnostics':bot_diagnostics,
        'script_contract':{'linked_scripts':paths,'unavailable_scripts':unavailable,'coverage_complete':not partial,'scripts':script_summaries,'context_coupling':coupling['summary'],
                           'shared_writes':coupling['shared_writes'],
                           'capsule_collisions':coupling['capsule_collisions'],
                           'script_accesses':coupling['scripts'],
                           'dynamic_or_indirect_accesses':coupling['summary']['dynamic_or_indirect_accesses']},
        'prepublication_gate':{'ready':publish_gate['ready'],'blockers':publish_gate['blockers'],
                               'mode':'publish','moderation_approved':False},
        'local_gate':{'ready':gate['ready'],'status':gate['status'],'blockers':gate['blockers'],
                      'bot_findings':bot_diagnostics,'integration_findings':gate['integration_findings'],
                      'simulations':gate['simulation'],'simulations_executed':bool(gate['simulation']),'lorebooks':gate['lorebooks']},
        'folder_warnings':folder_warnings,
        'expert_review_required':reviews,
        'public_readiness':'NOT_CERTIFIED',
        'recommended_next_steps':[
            'Correct mechanical blockers before delivering the requested content.' if not gate['ready'] else 'Examiner manuellement les points narratifs et de conformité non couverts automatiquement.',
            'Vérifier les interactions entre scripts et la mémoire en modes persistants et non persistants.' if paths else 'Ajouter uniquement les scripts nécessaires au personnage.',
            'Examiner les écarts du contrat canon fourni et toutes les formulations équivalentes.' if canon and not canon['ready'] else 'Comparer le canon aux sources originales avant publication.',
            'Review the visual and guideline requirements; report runtime uncertainty.'
        ],
        'scope':'A local gate covers inspected technical requirements, not literary quality, moderation approval or native runtime.',
    }
