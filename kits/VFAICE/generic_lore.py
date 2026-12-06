"""Optional authoring helper; no native execution or external dependencies."""
from pathlib import Path
import json
from copy import deepcopy
ROOT=Path(__file__).resolve().parent

def _modules():
    return json.loads((ROOT/'templates/generic-lore/library.json.example').read_text(encoding='utf-8'))['modules']

def catalog():
    return [{'id':m['id'],'name':m['name'],'family':m['family'],'entries':len(m['entries'])} for m in _modules()]

def compose(ids):
    """Select families explicitly; return one disabled native candidate and core guidance."""
    if not isinstance(ids,list) or not ids or any(type(x) is not str for x in ids) or len(ids)!=len(set(ids)):
        raise ValueError('Select distinct known module IDs')
    lookup={m['id']:m for m in _modules()}
    if any(x not in lookup for x in ids):raise ValueError('Unknown module ID')
    selected=[lookup[x] for x in ids]
    core='Preserve the player’s authority over their persona. Unknown values and facts remain unknown. Keep essential rules in verified persistent model-facing fields; apply consequences only to confirmed events. '
    core+=' '.join(m['core'] for m in selected)
    rows=[(m,e) for m in selected for e in m['entries']]
    native=_native(rows)
    return {'native':native,'core_addendum':core,'selected':list(ids),'native_verified':False,'free_release_certified':False,'scope':'Disabled authoring candidate. Review triggers, actual placement and budgets before enabling; no state, script or native attachment.'}

def _native(rows):
    from VFAICE_CORE.native import audit_native
    entries=[]
    for i,(m,e) in enumerate(rows):
        entries.append(dict(chapter=m['name'],title=e['title'],content=e['content'],activation='auto',keys=deepcopy(e['keys']),secondary={'any':[],'all':[],'none':[],'notAll':[]},probability=100,minMessages=0,maxMessages=None,priority=3,revealMinCloseness=0,position=i,enabled=False))
    candidate=dict(schema='vflip_lorebook_v1',schema_version=1,name='Selected generic roleplay references',description='Disabled review candidate; adapt and enable only selected entries.',scan_depth=None,token_budget=None,min_activations=None,max_recursion_steps=None,entries=entries)
    if audit_native(candidate)['status']=='blocked':raise ValueError('Native static audit blocked candidate')
    return candidate
