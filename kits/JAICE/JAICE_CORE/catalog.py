"""Direct access to bundled authoring templates."""
from __future__ import annotations
import json
from pathlib import Path
from .workspace import WorkspaceError

HOME=Path(__file__).resolve().parent.parent
BOTS={
    'bot.single':('bots/single','Un personnage : dossiers de champs Markdown, options TXT et bio HTML unique'),
    'bot.duo':('bots/duo','Deux PNJ : dossiers de champs Markdown, options TXT et bio HTML unique'),
    'bot.world':('bots/world','Narrateur de monde : dossiers de champs Markdown, options TXT et bio HTML unique')
}
SCRIPTS={
    'script.base':('scripts/base.js','Standalone base template'),
    'script.commands':('scripts/commands.js','Standalone commands template'),
    'script.events':('scripts/events.js','Standalone events template'),
    'script.memory':('scripts/memory.js','Standalone memory template'),
    'script.triggers':('scripts/triggers.js','Standalone triggers template'),

    'script.ure.umwc':('scripts/01_UMWC_MEMORY_WORLD_TEMPLATE.js','URE UMWC : mémoire / monde / continuité (vrai JS complet)'),
    'script.ure.lcse':('scripts/02_LCSE_CHARACTERS_SOCIAL_TEMPLATE.js','URE LCSE : personnages / relations / émotions (vrai JS complet)'),
    'script.ure.rine':('scripts/03_RINE_NARRATIVE_INTEGRITY_TEMPLATE.js','URE RINE : intégrité narrative / agence (vrai JS complet)'),
    'script.ure.awse':('scripts/04_AWSE_WORLD_SIMULATION_TEMPLATE.js','URE AWSE : simulation / physique / ressources (vrai JS complet)')
}

LOREBOOKS={
    "lorebook.static":("lorebooks/static-reference.json", "Janitor JSON editor entry-array template; based on user-supplied native example")
}

def _read_packaged(path):
    try:return json.loads(path.read_text(encoding='utf-8'))
    except (OSError,ValueError) as exc:raise WorkspaceError('Ressource JAICE embarquée indisponible : '+str(path)) from exc

def template_list():
    entries=[]
    for kind,lookup in [('bot',BOTS),('script',SCRIPTS),('lorebook',LOREBOOKS)]:
        for id,(rel,description) in lookup.items():
            path=HOME/'templates'/rel
            entries.append({'id':id,'kind':kind,'description':description,'format':'directory' if path.is_dir() else path.suffix,'bytes':sum(f.stat().st_size for f in path.rglob('*') if f.is_file()) if path.is_dir() else path.stat().st_size})
    return {'templates':entries,'scope':'Templates originaux à personnaliser ; aucune compatibilité du runtime JanitorAI revendiquée.'}

def read_template(template_id):
    if template_id in BOTS:
        from .bot_folders import get_templates
        return {'id':template_id,'kind':'bot','format':'directory','files':get_templates(template_id), 'binary_assets':['07_Avatar.png (placeholder PNG neutre ; revue visuelle requise après remplacement)']}
    elif template_id in SCRIPTS: rel=SCRIPTS[template_id][0];kind="script"
    elif template_id in LOREBOOKS: rel=LOREBOOKS[template_id][0];kind="lorebook"
    else: raise WorkspaceError("Template inconnu : "+str(template_id))
    return {"id":template_id,"kind":kind,"source":(HOME/"templates"/rel).read_text(encoding="utf-8")}

def generate_template(ws,template_id,path,fields=None):
    if template_id in BOTS:
        if isinstance(path,str) and not path.lower().endswith('.json'):
            from .bot_folders import create_bot_directory
            return create_bot_directory(ws,template_id,path,fields)
        rel=f'bots_json/{template_id.split(".",1)[1]}.json';ext='.json'
    elif template_id in SCRIPTS:
        rel=SCRIPTS[template_id][0];ext='.js'
    elif template_id in LOREBOOKS:
        rel=LOREBOOKS[template_id][0];ext='.json'
    else:raise WorkspaceError('Identifiant de template inconnu : '+str(template_id))
    if not isinstance(path,str) or Path(path).suffix.lower()!=ext:raise WorkspaceError('Extension '+ext+' attendue')
    if ws._safe(path).exists():raise WorkspaceError('Fichier déjà existant : création refusée, utiliser write avec SHA')
    source=(HOME/'templates'/rel).read_text(encoding='utf-8')
    fields=fields or {}
    if not isinstance(fields,dict):raise WorkspaceError('fields doit être un objet JSON')
    if ext=='.json':
        original=_read_packaged(HOME/'templates'/rel)
        if template_id in LOREBOOKS:
            import uuid
            entry=original[0]
            if any(k not in entry for k in fields):raise WorkspaceError('Champ de lorebook inconnu')
            for k,v in fields.items():
                if type(v) is not type(entry[k]):raise WorkspaceError('Type invalide pour '+k)
                entry[k]=v
            if 'id' not in fields:entry['id']=str(uuid.uuid4())
            if 'key' in fields and 'keysRaw' not in fields:entry['keysRaw']=', '.join(entry['key'])
            source=json.dumps(original,ensure_ascii=False,indent=2)+'\n'
            result=ws.write(path,source)
            return {**result,'template':template_id,'scope':'Brouillon de tableau JSON pour éditeur JanitorAI; import réel non vérifié'}
        if any(k not in original for k in fields):raise WorkspaceError('Champ inconnu : '+', '.join(k for k in fields if k not in original))
        for k,v in fields.items():
            if type(v) is not type(original[k]):raise WorkspaceError('Type invalide pour '+k)
            original[k]=v
        if template_id in BOTS and fields.get('name') and 'chat_name' not in fields:original['chat_name']=fields['name']
        source=json.dumps(original,ensure_ascii=False,indent=2)+'\n'
    elif fields:raise WorkspaceError('Les variantes de scripts doivent être modifiées après génération (pas d’injection de paramètres arbitraires)')
    result=ws.write(path,source)
    return {**result,'template':template_id,'scope':'Source de travail, pas un format natif d’import JanitorAI'}

