"""Local quality gates for supplied content (never claim native certification)."""
import json
from pathlib import Path
from .audit import analyze_text,bot_data,opening_views,strict_json
from .simulate import simulate,SimulationError
from .workspace import WorkspaceError
from .bot_folders import read_bot_directory
from .js import tokenize,aliases_for,context_path

def script_integration_findings(files):
    """Recognize potentially destructive cross-script replacements, not guaranteed bugs.

    Analysis uses executable tokens, ignoring comments/strings and a few simple aliases.
    """
    writes={}
    for path,source in files.items():
        t,issues=tokenize(source)
        if any(i['severity']=='blocking' for i in issues):continue
        alias=aliases_for(t)
        fields=set();replacements=set()
        for i,tok in enumerate(t):
            if tok.value!='context' and tok.value not in alias:continue
            if i and t[i-1].value in ('.','?.','const','let','var'):continue
            target,end,dynamic=context_path(t,i,alias)
            if dynamic or not target or end>=len(t):continue
            if target in ('context.character.scenario','context.character.personality'):
                if t[end].value in ('=','+=','-=','*=','/=','??=','||=','&&='):
                    fields.add(target)
                    if t[end].value=='=':replacements.add(target)
        writes[path]=(fields,replacements)
    findings=[]
    for field in ('context.character.scenario','context.character.personality'):
        writers=sorted(path for path,(targets,_) in writes.items() if field in targets)
        replacers=sorted(path for path,(_,targets) in writes.items() if field in targets)
        if len(writers)>1 and replacers:
            findings.append({'rule':'SCRIPTS_FIELD_OVERWRITE','severity':'warning','field':field,
                             'writers':writers,'replacers':replacers,
                             'message':'Un script utilise = sur '+field+' alors que plusieurs scripts modifient ce champ ; vérifier l’ordre et la perte de notes.'})
    return findings


def validate_release(workspace,bot,scripts,simulate_scripts=False,mode='draft',avatar_review_confirmed=False,lorebooks=None):
    """Technical direct-content gate or stricter, non-certifying prepublication review.

    A human checkbox does not constitute automated visual approval.  JanitorAI
    moderation and actual runtime behavior remain outside this local gate.
    """
    if mode not in ('draft','publish'):
        raise WorkspaceError('mode attendu : draft ou publish')
    if not isinstance(bot,str):raise WorkspaceError('Chemin de fiche de bot attendu')
    if not isinstance(scripts,list) or len(scripts)>64 or any(not isinstance(p,str) for p in scripts) or len(set(scripts))!=len(scripts):
        raise WorkspaceError('0 à 64 scripts distincts acceptés par la validation locale (limite de sûreté, non plafond JanitorAI)')
    scripts=list(scripts)
    if lorebooks is None:lorebooks=[]
    if not isinstance(lorebooks,list) or any(not isinstance(p,str) for p in lorebooks):
        raise WorkspaceError('Expected lorebook paths as a list of strings')
    lorebooks=list(dict.fromkeys(lorebooks))
    is_folder=workspace._safe(bot).is_dir()
    folder=None
    if is_folder:
        folder=read_bot_directory(workspace,bot)
        data=folder['compiled']
        report=analyze_text('_assembled_bot.json',json.dumps(data,ensure_ascii=False),root=workspace.root)
        blockers=list(folder['errors'])
        # All scripts declared in Options.txt must be included in validation even when
        # the caller has not explicitly listed them.
        scripts=list(dict.fromkeys([*scripts,*folder['linked_scripts']]))
    else:
        doc=workspace.read(bot);report=analyze_text(bot,doc,root=workspace.root)
        blockers=[]
        try:data=bot_data(strict_json(doc)[0])
        except ValueError:data={}
        if isinstance(data,dict) and 'linked_scripts' in data:
            declared=data['linked_scripts']
            if not isinstance(declared,list):
                blockers.append('SCRIPT_LINK_INVALID: linked_scripts must be a list of relative JS paths')
            else:
                for index, name in enumerate(declared):
                    if not isinstance(name,str):
                        blockers.append(f'SCRIPT_LINK_INVALID: linked_scripts[{index}] must be a relative JS path')
                    elif name not in scripts:
                        scripts.append(name)
    blockers.extend(f'{bot}: {f["rule"]}: {f["message"]}' for f in report['findings'] if f['severity']=='blocking')
    if not isinstance(data,dict) or not opening_views(data)[0]:
        blockers.append('Fiche JanitorAI avec ouverture requise')
    if mode == 'publish':
        rating=data.get('content_rating','Unspecified') if isinstance(data,dict) else 'Unspecified'
        if not isinstance(rating,str) or rating.casefold() not in ('limited','limitless'):
            blockers.append('PUBLISH_RATING_UNSPECIFIED : choisir explicitement Limited ou Limitless')
        if is_folder:
            if folder['avatar']['status'] == 'placeholder':
                blockers.append('PUBLISH_AVATAR_PLACEHOLDER : remplacer le PNG neutre par un avatar autorisé')
            if folder['avatar']['valid'] and not avatar_review_confirmed:
                blockers.append('PUBLISH_AVATAR_REVIEW_REQUIRED : confirmer manuellement la revue visuelle et les droits')
            html=data.get('bio_html','')
            from .bot_folders import HOME as BOT_HOME
            # An unchanged demonstration biography must never be treated as a
            # publishable public biography, even if all its tags are valid.
            exemplar=(BOT_HOME/'templates'/'bots')
            if any(html.strip()==(exemplar/kind/'02_Bio.html').read_text(encoding='utf-8').strip()
                   for kind in ('single','duo','world')) or 'Replace these examples before publication.' in html:
                blockers.append('PUBLISH_BIO_DEMO : personnaliser la bio HTML de démonstration')
        else:
            if not avatar_review_confirmed:
                blockers.append('PUBLISH_AVATAR_REVIEW_REQUIRED : avatar hors du JSON, revue visuelle externe à confirmer')
    if len(scripts)>64:
        blockers.append('SCRIPT_LINK_INVALID: combined inventory exceeds the local 64-script review limit; review in batches')
        return_scripts=scripts[:64]
    else:
        return_scripts=scripts
    script_reports=[]
    script_sources={}
    for name in return_scripts:
        try:
            if Path(name).suffix.lower() not in ('.js','.cjs','.mjs') or any(c in name for c in ('\n','\r','\x00',':')):
                raise WorkspaceError('Expected relative JS path')
            workspace._safe(name)
        except (WorkspaceError, OSError, ValueError) as exc:
            blockers.append(f'{name!r}: SCRIPT_LINK_INVALID: {exc}')
            script_reports.append({'file':name,'status':'invalid_link'})
            continue
        try:
            text=workspace.read(name)
        except (WorkspaceError,OSError,UnicodeError) as exc:
            blockers.append(f'{name}: SCRIPT_UNAVAILABLE: {exc}')
            script_reports.append({'file':name,'status':'unavailable'})
            continue
        size=len(text.encode('utf-8'))
        if size>400_000:
            blockers.append(name+': dépasse 400000 octets (règle du projet)')
            script_reports.append({'file':name,'bytes':size,'status':'over_project_limit'})
            continue
        script_sources[name]=text;r=analyze_text(name,text,root=workspace.root)
        blockers.extend(f'{name}: {f["rule"]}: {f["message"]}' for f in r['findings'] if f['severity']=='blocking')
        script_reports.append({'file':name,'status':'inspected','bytes':r['bytes'],'objective_score':r['objective_score'],'findings':r['counts']})
    lorebook_reports=[]
    for name in lorebooks:
        if Path(name).suffix.lower()!='.json' or workspace._safe(name)==workspace._safe(bot):
            raise WorkspaceError('Expected a separate JSON lorebook: '+name)
        try:
            text=workspace.read(name)
        except (WorkspaceError,OSError,UnicodeError) as exc:
            blockers.append(name+': LOREBOOK_UNAVAILABLE: '+str(exc))
            lorebook_reports.append({'file':name,'status':'unavailable'})
            continue
        r=analyze_text(name,text,root=workspace.root,janitor_lorebook=mode=='publish')
        hard=[f for f in r['findings'] if f['severity']=='blocking']
        blockers.extend(f'{name}: {f["rule"]}: {f["message"]}' for f in hard)
        size=workspace._safe(name).stat().st_size
        if size>400_000 and not any(f['rule']=='LOREBOOK_SIZE_LIMIT' for f in hard):
            blockers.append(name+': LOREBOOK_SIZE_LIMIT: exceeds 400,000 UTF-8 bytes')
        if r['syntax_ok']:
            obj,_=strict_json(text)
            if not isinstance(obj,list) and (not isinstance(obj,dict) or not isinstance(obj.get('entries'),(dict,list)) or any(k in obj for k in ('personality','scenario','first_mes','first_messages'))):
                blockers.append(name+': LOREBOOK_SCHEMA_UNRECOGNIZED: local gate cannot establish lorebook structure; inspect the actual schema')
        lorebook_reports.append({'file':name,'bytes':size,'syntax_ok':r['syntax_ok'],'findings':r['findings'],'profile':r['metadata'].get('lorebook_profile')})
    from .policy import script_policy_audit
    script_policy=[]
    for script_path,script_source in script_sources.items():
        findings_for_script=script_policy_audit(script_source,script_path)
        script_policy.extend(findings_for_script)
        blockers.extend(script_path+': '+x['rule']+': '+x['message'] for x in findings_for_script
                        if x['severity']=='blocking')
    integration_findings=script_integration_findings(script_sources)+script_policy
    simulation=[]
    if scripts and simulate_scripts and not blockers:
        payload=[{'name':p,'source':source} for p,source in script_sources.items()]
        for persist in (False,True):
            try:r=simulate(payload,['Hello.','/remember a clue','I disagree.','Thank you.'],
                    character={'name':data.get('name','Character'),'scenario':data.get('scenario',''),'personality':data.get('personality','')},persist=persist)
            except SimulationError as e:
                blockers.append('SIMULATOR_UNAVAILABLE: '+str(e));continue
            failed=[i for i in r['findings'] if i['severity']=='blocking']
            if failed:blockers.append(f'RUNTIME_{"PERSIST" if persist else "RESET"}: {failed[0]["rule"]}: {failed[0]["message"]}')
            simulation.append({'persist':persist,'success':r['success'],'turns':len(r['turns']),'findings':failed[:5],
                               'scenario_bytes_end':r['turns'][-1]['scenario_bytes'] if r['turns'] else None})
    from .tags import analyze_tags,recommend_tags
    tag_report=analyze_tags(data)
    tag_recommendations=recommend_tags(data)
    return {'ready':not blockers,'mode':mode,'avatar_review_confirmed':bool(avatar_review_confirmed), 'avatar':folder['avatar'] if folder else {'status':'not_part_of_working_json'},
            'source_only_files':folder['ignored_files'] if folder else [],
            'authoring_warnings':folder['warnings'] if folder else [],
            'publication_constraints':{'authoring_layout':'JAICE internal authoring convention, not an official JanitorAI required directory', 'script_bytes_400000':'Project resource limit; official JanitorAI cap not verified', 'content_rating':'Local publish gate and manual guideline verification', 'native_validation':'Native runtime not certified'},
            'moderation_approved':False,
            'status':'LOCAL_GATES_PASSED' if not blockers else 'BLOCKED',
            'blockers':blockers,'bot':{'file':bot,'format':'DIRECTORY' if is_folder else 'WORKING_JSON',
                    'openers':folder['openers'] if folder else None,'findings':report['counts'],
                    'objective_score':report['objective_score'], 'tags':tag_report,
                    'tag_recommendations':{'official':tag_recommendations['recommended_official'],
                                           'custom':tag_recommendations['recommended_custom'],
                                           'not_added':tag_recommendations['not_added']}},
            'declared_script_paths':scripts,'scripts':script_reports,'lorebooks':lorebook_reports,'integration_findings':integration_findings,'simulation':simulation,'format':'DIRECT_CONTENT_REVIEW',
            'limits':'400000 bytes/script or lorebook: project rule; official platform constraints not independently verified',
            'scope':'Structure, règles locales et simulation Node; la qualité littéraire et le runtime JanitorAI réel sont hors de ce certificat.'}


