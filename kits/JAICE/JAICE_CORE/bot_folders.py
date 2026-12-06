"""Optional numbered JanitorAI authoring folders and direct reading.

The directory is an authoring source, NOT a native JanitorAI import format.
Bio is one HTML document; all presentation is inline, never a CSS sidecar.
"""
from __future__ import annotations
import html
import json
import re
from pathlib import Path
from .audit import analyze_text, narrative
from .workspace import WorkspaceError
from .avatar import AVATAR_NAME,inspect_avatar,placeholder_bytes

HOME = Path(__file__).resolve().parent.parent
BOT_KINDS = {'bot.single':'single', 'bot.duo':'duo', 'bot.world':'world'}
CANONICAL = ('01_Options.txt', '02_Bio.html', '03_Personality.md', '04_Scenario.md', '06_Example_dialogs.md')
LEGACY = ('Options.txt', 'Bio.html', 'Bio.css', 'Personality.md', 'Scenario.md', 'Example_dialogs.md')
NEW_OPENER = re.compile(r'^05_First_messages/[^/]+\.md$', re.I)
OLD_OPENER = re.compile(r'^First_messages/[^/]+\.md$', re.I)
RATING = {'limited':'Limited', 'limitless':'Limitless'}
OPTIONS_KEYS = ('Title', 'Chat Name', 'Tags', 'Content rating', 'Linked scripts')
ALLOWED_OVERRIDES = {'name','title','chat_name','tags','content_rating','linked_scripts',
                     'personality','scenario','example_dialogs','first_messages','bio_html'}
FIELD_MAP = {
    'personality':'03_Personality.md', 'scenario':'04_Scenario.md',
    'example_dialogs':'06_Example_dialogs.md', 'bio_html':'02_Bio.html'
}


def get_templates(kind):
    if kind not in BOT_KINDS:raise WorkspaceError('Template de dossier inconnu : '+str(kind))
    source = HOME/'templates'/'bots'/BOT_KINDS[kind]
    asset = source / AVATAR_NAME
    if not asset.is_file() or asset.read_bytes() != placeholder_bytes():
        raise WorkspaceError('Placeholder PNG canonique absent ou modifié dans le template : '+kind)
    files = {p.relative_to(source).as_posix():p.read_text(encoding='utf-8')
             for p in source.rglob('*') if p.is_file() and p.name != AVATAR_NAME}
    if set(files) != set(CANONICAL)|{p for p in files if NEW_OPENER.fullmatch(p)} or not any(NEW_OPENER.fullmatch(p) for p in files):
        raise WorkspaceError('Template JAICE incorrect : '+kind)
    return dict(sorted(files.items()))


def _clean_line(field, value):
    if not isinstance(value,str) or not value.strip() or '\n' in value or '\r' in value or len(value)>512:
        raise WorkspaceError(field+' : ligne de texte non vide (max 512 caractères) attendue')
    return value.strip()


def _validate_options(title, chat_name, tags, content_rating, linked_scripts):
    title=_clean_line('Title',title);chat_name=_clean_line('Chat Name',chat_name)
    # Content Rating is an independent selector; old rating labels inside Tags
    # are migrated out before enforcing the ten-tag maximum.
    from .tags import separate_rating
    try:
        tags,content_rating=separate_rating(tags,content_rating)
    except ValueError as exc:
        raise WorkspaceError('Tags / Content rating : '+str(exc)) from exc
    if not isinstance(linked_scripts,list) or any(not isinstance(x,str) or not x or '\n' in x or '\r' in x or Path(x).suffix.lower() not in ('.js','.mjs','.cjs') for x in linked_scripts):
        raise WorkspaceError('Linked scripts : chemins JS relatifs attendus')
    if len(set(linked_scripts))!=len(linked_scripts):raise WorkspaceError('Scripts liés en doublon')
    for name in linked_scripts:
        if Path(name).is_absolute() or '..' in Path(name).parts or '\\' in name or name.startswith('.jaice'):
            raise WorkspaceError('Chemin de script lié hors du workspace : '+name)
    return {'title':title,'chat_name':chat_name,'tags':tags,
            'content_rating':content_rating,'linked_scripts':linked_scripts}


def _format_options(opts):
    return (f'Title: {opts["title"]}\nChat Name: {opts["chat_name"]}\n'
            f'Tags: {", ".join(opts["tags"])}\nContent rating: {opts["content_rating"]}\n'
            'Linked scripts:\n'+''.join('- '+x+'\n' for x in opts['linked_scripts']))


def parse_options(text):
    seen={};links=[];in_links=False
    for ln,line in enumerate(text.splitlines(),1):
        raw=line.strip()
        if not raw or raw.startswith('#'):continue
        if in_links and raw.startswith('- '):links.append(raw[2:].strip());continue
        if ':' not in raw:raise WorkspaceError(f'Options ligne {ln} : syntaxe Clé: valeur attendue')
        key,value=map(str.strip,raw.split(':',1))
        if key not in OPTIONS_KEYS:raise WorkspaceError('Option inconnue '+key)
        if key in seen:raise WorkspaceError('Option dupliquée '+key)
        seen[key]=value;in_links=(key=='Linked scripts')
        if in_links and value and value.casefold() not in ('none','aucun','(none)'):
            links.extend(x.strip() for x in value.split(',') if x.strip())
    absent=set(OPTIONS_KEYS)-set(seen)
    if absent:raise WorkspaceError('Options : champs manquants '+', '.join(sorted(absent)))
    return _validate_options(seen['Title'],seen['Chat Name'],
                             [x.strip() for x in seen['Tags'].split(',') if x.strip()],
                             seen['Content rating'],links)


def check_bio(source):
    """Use the same public HTML audit as JSON cards and standalone bio files."""
    from .audit import audit_html
    issues=audit_html(source, public_bio=True)
    errors=[];notes=[]
    for issue in issues:
        msg=issue['rule']+' : '+issue['message']
        if issue['severity']=='blocking' or issue['rule']=='CSS_DECLARATION':errors.append(msg)
        elif issue['rule'].startswith('BIO_'):notes.append(msg)
    return list(dict.fromkeys(errors)),list(dict.fromkeys(notes))


def create_bot_directory(ws, kind, path, fields=None):
    if not isinstance(path,str) or not path.strip() or Path(path).suffix or path.endswith('/'):
        raise WorkspaceError('Chemin de dossier sans extension requis')
    target=ws._safe(path)
    if target.exists():raise WorkspaceError('Dossier de bot déjà existant : '+path)
    sources=get_templates(kind)
    fields=fields or {}
    if not isinstance(fields,dict) or set(fields)-ALLOWED_OVERRIDES:
        raise WorkspaceError('Overrides de fiche inconnus : '+str(sorted(set(fields)-ALLOWED_OVERRIDES) if isinstance(fields,dict) else 'objet attendu'))
    opts=parse_options(sources['01_Options.txt'])
    overrides={k:v for k,v in fields.items() if k in ('title','chat_name','tags','content_rating','linked_scripts')}
    if 'name' in fields:overrides['title']=fields['name'];overrides.setdefault('chat_name',fields['name'])
    opts=_validate_options(**(opts|overrides))
    sources['01_Options.txt']=_format_options(opts)
    for key,file in FIELD_MAP.items():
        if key in fields:
            if not isinstance(fields[key],str) or not fields[key].strip():raise WorkspaceError('Contenu vide : '+key)
            sources[file]=fields[key]
    if 'first_messages' in fields:
        msgs=fields['first_messages']
        if not isinstance(msgs,list) or not msgs or len(msgs)>100 or any(not isinstance(s,str) or not s.strip() for s in msgs):
            raise WorkspaceError('first_messages : 1 à 100 messages non vides')
        sources={k:v for k,v in sources.items() if not NEW_OPENER.fullmatch(k)}
        for i,msg in enumerate(msgs,1):
            sources[f'05_First_messages/{i:02d}_'+('Opening' if i==1 else 'Alternative')+'.md']=msg.rstrip()+'\n'
    from .policy import policy_audit
    policy_bot={**opts,'name':opts['title'],'bio_html':sources['02_Bio.html'],
                'personality':sources['03_Personality.md'],'scenario':sources['04_Scenario.md'],
                'mes_example':sources['06_Example_dialogs.md'],
                'first_messages':[text for name,text in sources.items() if NEW_OPENER.fullmatch(name)]}
    policy_blockers=[x for x in policy_audit(policy_bot) if x['severity']=='blocking']
    if policy_blockers:raise WorkspaceError('Template non conforme : '+policy_blockers[0]['rule']+' — '+policy_blockers[0]['message'])
    bio_issues,_=check_bio(sources['02_Bio.html'])
    if bio_issues:raise WorkspaceError('Bio invalide : '+bio_issues[0])
    written=[]
    try:
        for file,text in sorted(sources.items()):
            if NEW_OPENER.fullmatch(file) and any(i['severity']=='blocking' for i in narrative(text,'First Message : ')):
                raise WorkspaceError('Ouverture contrôlant {{user}} : '+file)
            report=analyze_text(file,text)
            blockers=[f for f in report['findings'] if f['severity']=='blocking']
            if blockers:raise WorkspaceError('Template invalide : '+file+' — '+blockers[0]['rule'])
            ws._safe(path+'/'+file)
        for file,text in sorted(sources.items()):
            ws.write(path+'/'+file,text);written.append(path+'/'+file)
        ws.write_binary(path+'/'+AVATAR_NAME,placeholder_bytes());written.append(path+'/'+AVATAR_NAME)
    except Exception:
        for file in written:ws._safe(file).unlink(missing_ok=True)
        if target.exists():
            for directory in sorted((p for p in target.rglob('*') if p.is_dir()),key=lambda p:len(p.parts),reverse=True):
                if not any(directory.iterdir()):directory.rmdir()
            if not any(target.iterdir()):target.rmdir()
        raise
    return {'path':path,'template':kind,'files':written,'avatar':path+'/'+AVATAR_NAME,'first_messages':sum(NEW_OPENER.fullmatch(x) is not None for x in sources),
            'format':'JANITOR_AUTHORING_DIRECTORY_NOT_NATIVE_IMPORT'}


def _layout(files):
    if '01_Options.txt' in files:return 'numbered',CANONICAL,NEW_OPENER
    if 'Options.txt' in files:return 'legacy',LEGACY,OLD_OPENER
    return 'unknown',CANONICAL,NEW_OPENER


def read_bot_directory(ws,path):
    target=ws._safe(path)
    if not target.is_dir():raise WorkspaceError('Dossier de bot introuvable : '+path)
    files={p.relative_to(target).as_posix() for p in target.rglob('*') if p.is_file() and not p.is_symlink()}
    layout,required,opener_rule=_layout(files)
    def opening_order(path):
        name=Path(path).name
        match=re.match(r'^(\d+)_',name)
        return (int(match.group(1)) if match else 1_000_000, name.casefold())
    openings=sorted((x for x in files if opener_rule.fullmatch(x)),key=opening_order)
    errors=[];warnings=[];findings=[]
    if layout=='numbered':
        for stray in sorted(set(LEGACY)&files):
            errors.append('BOT_DEPRECATED_FILE : '+stray+' est un ancien fichier non utilisé ; migrer ou supprimer explicitement')
    if layout=='legacy':warnings.append('Ancien dossier non numéroté : utiliser migrate_bot pour créer une copie canonique')
    ignored_files=sorted(files-set(required)-set(openings)-({AVATAR_NAME} if AVATAR_NAME in files else set()))
    if ignored_files:warnings.append('Fichiers non exportés dans la fiche : '+', '.join(ignored_files[:12]))
    if not openings:errors.append('BOT_MISSING_OPENER : aucun 05_First_messages/*.md')
    for file in required:
        if file not in files:errors.append('BOT_MISSING_FILE : '+file)
    avatar=inspect_avatar(ws,path)
    if layout=='numbered' and not avatar['valid']:
        errors.append('BOT_AVATAR_INVALID : '+avatar.get('error','07_Avatar.png absent'))
    if avatar['valid']:
        warnings.append('BOT_AVATAR_REVIEW : '+avatar['warning'])
    sources={}
    for file in [x for x in required if x in files]+openings:
        text=ws.read(path+'/'+file);sources[file]=text
        if file.endswith('.md') and not text.strip():errors.append('BOT_EMPTY_FIELD : '+file)
        report=analyze_text(file,text,root=ws.root)
        findings.extend(dict(x,file=file) for x in report['findings'])
        errors.extend(x['rule']+' : '+file for x in report['findings'] if x['severity']=='blocking')
    opts_file='01_Options.txt' if layout=='numbered' else 'Options.txt'
    bio_file='02_Bio.html' if layout=='numbered' else 'Bio.html'
    person_file='03_Personality.md' if layout=='numbered' else 'Personality.md'
    scenario_file='04_Scenario.md' if layout=='numbered' else 'Scenario.md'
    example_file='06_Example_dialogs.md' if layout=='numbered' else 'Example_dialogs.md'
    try:opts=parse_options(sources.get(opts_file,''))
    except WorkspaceError as e:
        errors.append('BOT_OPTIONS : '+str(e));opts={'title':'','chat_name':'','tags':[],'content_rating':'','linked_scripts':[]}
    for name in opts['linked_scripts']:
        try:
            if not ws._safe(name).is_file():errors.append('BOT_MISSING_SCRIPT : '+name)
        except WorkspaceError:errors.append('BOT_UNSAFE_SCRIPT_PATH : '+name)
    if bio_file in sources:
        problems,notes=check_bio(sources[bio_file]);errors.extend(problems);warnings.extend(notes)
    if layout=='legacy' and sources.get('Bio.css','').strip():
        warnings.append('Bio.css legacy n’est pas appliqué dans JanitorAI : migrer en styles inline')
    texts=[sources[name] for name in openings]
    compiled={'name':opts['title'],'chat_name':opts['chat_name'],'title':opts['title'],
              'personality':sources.get(person_file,''),'scenario':sources.get(scenario_file,''),
              'first_mes':texts[0] if texts else '', 'first_messages':texts,
              'first_message_sources':[path+'/'+name for name in openings],
              'mes_example':sources.get(example_file,''),'tags':opts['tags'],
              'content_rating':opts['content_rating'],'linked_scripts':opts['linked_scripts'],
              'bio_html':sources.get(bio_file,''),'avatar_file':avatar['file'] if avatar['valid'] else None}
    if layout=='legacy':
        compiled['bio_css']=sources.get('Bio.css','')
        compiled['bio_css_note']='Non importé automatiquement : migrer le dossier pour inline CSS.'
    check=analyze_text('_assembled_bot.json',json.dumps(compiled,ensure_ascii=False))
    findings.extend(dict(f,file='_assembled_bot.json') for f in check['findings'])
    errors.extend(f['rule']+' : '+f['message'] for f in check['findings'] if f['severity']=='blocking')
    return {'ready':not errors,'layout':layout,'path':path,'files':sorted(sources),'ignored_files':ignored_files,'openers':len(openings),
            'first_messages':[{'file':path+'/'+name,'content':sources[name]} for name in openings],
            'title':opts['title'],'chat_name':opts['chat_name'],'tags':opts['tags'],
            'content_rating':opts['content_rating'],'linked_scripts':opts['linked_scripts'],
            'errors':errors,'warnings':warnings,'findings':findings,'avatar':avatar,'compiled':compiled,
            'scope':'Source de travail uniquement ; champs et ouvertures à saisir dans JanitorAI.'}






