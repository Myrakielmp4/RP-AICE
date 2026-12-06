"""Errata text fragment export subset and offline editorial story analysis.
No API requests, file mutation, executable plugins, or inference of native retrieval.
"""
from copy import deepcopy
from datetime import datetime
import hashlib, json, re, uuid
from portable_limits import units
from native import TEXT, FIELDS

KINDS={'character','knowledge','guideline','prose','marker'}
ROW={'type','name','description','content','tags','sticky'}
EXTRA={'id','refs','placement','archived','version'}
ID=re.compile(r'[a-z]{2,4}-[a-z0-9]{4,12}\Z')
MAX_BYTES=8*1024*1024
MAX_FRAGMENTS=4096

def require(condition,reason):
    if not condition: raise ValueError(reason)

def exact(obj,keys,label):
    require(type(obj) is dict and set(obj)==keys,'Unsupported or missing fields: '+label)

def text(value,label,limit=None,nonblank=False):
    require(type(value) is str and (not nonblank or bool(value.strip())),'Invalid text: '+label)
    value.encode('utf-8')
    require(limit is None or units(value)<=limit,'Text exceeds UTF-16 limit: '+label)
    return value

def strings(value,label,unique=False):
    require(type(value) is list and all(type(x) is str and x.strip() for x in value),'Invalid string list: '+label)
    for x in value: text(x,label)
    require(not unique or len(set(value))==len(value),'Duplicate values: '+label)
    return value

def integer(v,label,minimum=0):
    require(type(v) is int and v>=minimum,'Invalid integer: '+label)
    return v

def bounded(obj):
    try:
        raw=json.dumps(obj,ensure_ascii=False,allow_nan=False,sort_keys=True,separators=(',',':')).encode('utf-8')
    except (TypeError,UnicodeError,RecursionError) as e: raise ValueError('Invalid JSON') from e
    require(len(raw)<=MAX_BYTES,'Local 8 MiB input bound exceeded')
    return raw

def digest(obj): return hashlib.sha256(bounded(obj)).hexdigest()

def row(f,local=False):
    exact(f,ROW|(EXTRA if local else set()),'fragment')
    require(type(f['type']) is str and f['type'] in KINDS,'Unsupported fragment type')
    text(f['name'],'name',100,True);text(f['description'],'description',250)
    text(f['content'],'content',nonblank=f['type']!='marker');strings(f['tags'],'tags')
    require(type(f['sticky']) is bool,'sticky must be boolean')
    require(f['type'] not in {'prose','marker'} or not f['sticky'],'Prose/marker context is governed by chain, not sticky in this profile')
    if local:
        require(type(f['id']) is str and ID.fullmatch(f['id']),'Invalid fragment ID')
        strings(f['refs'],'refs',True);require(all(ID.fullmatch(x) for x in f['refs']),'Invalid reference ID')
        require(f['placement'] in ('user','system'),'Invalid placement')
        require(type(f['archived']) is bool,'archived must be boolean');integer(f['version'],'version',1)
    return f

def export_header(r):
    try: require(str(uuid.UUID(r['source']))==r['source'],'Expected canonical source UUID')
    except (ValueError,TypeError,AttributeError) as e: raise ValueError('Invalid source UUID') from e
    stamp=text(r['exportedAt'],'exportedAt',nonblank=True)
    require(bool(re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})',stamp)),'Timestamp must include time and offset')
    require(datetime.fromisoformat(stamp.replace('Z','+00:00')).tzinfo is not None,'Missing timezone')

def build_bundle(request):
    bounded(request);exact(request,{'source','exportedAt','storyName','fragments'},'bundle request');export_header(request)
    text(request['storyName'],'storyName',nonblank=True)
    rows=request['fragments'];require(type(rows) is list and 0<len(rows)<=MAX_FRAGMENTS,'Invalid fragment count')
    for f in rows: row(f)
    out={'_errata':'fragment-bundle','version':1,**deepcopy(request)};bounded(out);return out

def audit_bundle(obj):
    exact(obj,{'_errata','version','source','exportedAt','storyName','fragments'},'bundle envelope')
    require(obj['_errata']=='fragment-bundle' and type(obj['version']) is int and obj['version']==1,'Unsupported bundle envelope')
    build_bundle({k:v for k,v in obj.items() if k not in ('_errata','version')})
    seen=set();warnings=['This documented text-only bundle profile does not encode placement, refs, IDs, version history or timeline membership; verify in editor.']
    for f in obj['fragments']:
        key=(f['type'],f['name'].casefold())
        if key in seen: warnings.append('Duplicate name/type: '+f['name'])
        seen.add(key)
    if any(f['type'] in {'prose','marker'} for f in obj['fragments']):warnings.append('Bundle does not specify prose chain order or variants; set and verify separately.')
    return {'valid':True,'native_verified':False,'sha256':digest(obj),'count':len(obj['fragments']),'warnings':warnings}

def body_volume(rows):
    rows=list(rows)
    return {'fragments':len(rows),'body_chars':sum(len(f['content']) for f in rows),'body_utf8_bytes':sum(len(f['content'].encode('utf-8')) for f in rows)}

def audit_story(story):
    bounded(story);exact(story,{'schema','name','timeline','fragments','chain'},'editorial story')
    require(story['schema']=='eraice.story/v1','Expected editorial story schema')
    text(story['name'],'name',nonblank=True);text(story['timeline'],'timeline',nonblank=True)
    rows=story['fragments'];require(type(rows) is list and len(rows)<=MAX_FRAGMENTS,'Invalid fragment count')
    index={};warnings=[];seen=set()
    for f in rows:
        row(f,True);require(f['id'] not in index,'Duplicate fragment ID: '+f['id']);index[f['id']]=f
        key=(f['type'],f['name'].casefold())
        if key in seen: warnings.append('Duplicate name/type: '+f['name'])
        seen.add(key)
    for f in rows:
        for ref in f['refs']:
            require(ref in index,'Unresolved reference: '+ref)
            if index[ref]['archived']:warnings.append(f['id']+' references archived '+ref)
            if ref==f['id']:warnings.append('Self reference: '+ref)
    chain=story['chain'];require(type(chain) is list and len(chain)<=MAX_FRAGMENTS,'Invalid chain')
    used=set();active=[];inactive=[];markers=[]
    for slot in chain:
        exact(slot,{'variants','selected'},'chain slot')
        variants=strings(slot['variants'],'variants',True);require(variants and slot['selected'] in variants,'Missing selected variant')
        for v in variants:
            require(v in index and not index[v]['archived'] and index[v]['type'] in ('prose','marker'),'Invalid chain reference: '+v)
            require(v not in used,'Repeated chain fragment: '+v);used.add(v)
        if any(index[v]['type']=='marker' for v in variants):
            require(len(variants)==1,'Marker cannot have prose variants');markers.append(slot['selected'])
        else:
            active.append(slot['selected']);inactive.extend(v for v in variants if v!=slot['selected'])
    sticky=[f['id'] for f in rows if f['sticky'] and not f['archived']]
    status={}
    active_ids=set(active);inactive_ids=set(inactive);marker_ids=set(markers);sticky_ids=set(sticky)
    for f in rows:
        k=f['id']
        if f['archived']:s='archived'
        elif k in active_ids:s='active_prose'
        elif k in inactive_ids:s='inactive_variant'
        elif k in marker_ids:s='markers'
        elif f['type']=='prose':s='detached_prose'
        elif f['type']=='marker':s='detached_marker'
        elif k in sticky_ids:s='sticky'
        else:s='retrievable_nonsticky'
        status[k]=s
    excluded={'archived','inactive_variant','detached_prose','detached_marker'}
    risks=[{'source':f['id'],'target':r,'target_status':status[r]} for f in rows if status[f['id']] not in excluded for r in f['refs'] if status[r] in excluded]
    groups={'archived':'archived','sticky':'sticky','retrievable_nonsticky':'retrievable_nonsticky','active_prose':'active_prose','inactive_variants':'inactive_variant','detached_prose':'detached_prose','markers':'markers','detached_markers':'detached_marker'}
    inventory={'stored':body_volume(rows),**{label:body_volume(f for f in rows if status[f['id']]==state) for label,state in groups.items()}}
    return {'valid':True,'native_verified':False,'sha256':digest(story),'active_prose':active,'inactive_variants':inactive,'markers':markers,'sticky':sticky,'detached_prose':[f['id'] for f in rows if status[f['id']]=='detached_prose'],'detached_markers':[f['id'] for f in rows if status[f['id']]=='detached_marker'],'fragment_status':status,'context_inventory':inventory,'reference_risks':risks,'warnings':warnings}

def plan_branch(req):
    exact(req,{'story','timeline','selections','keep_through'},'branch request');base=req['story'];a=audit_story(base)
    timeline=text(req['timeline'],'timeline',100,True);require(timeline!=base['timeline'],'New timeline name required')
    end=req['keep_through'];require(type(end) is int and -1<=end<len(base['chain']),'Invalid last retained slot')
    out=deepcopy(base);out['timeline']=timeline;out['chain']=out['chain'][:end+1]
    require(type(req['selections']) is dict,'Selections must be an object')
    for k,v in req['selections'].items():
        require(type(k) is str and re.fullmatch(r'0|[1-9][0-9]{0,5}',k) and int(k)<=end,'Selection outside retained chain')
        slot=out['chain'][int(k)];require(v in slot['variants'],'Selection outside slot');slot['selected']=v
    b=audit_story(out)
    detached=[v for slot in base['chain'][end+1:] for v in slot['variants']]
    switched=[{'slot':i,'before':old['selected'],'after':new['selected']} for i,(old,new) in enumerate(zip(base['chain'],out['chain'])) if old['selected']!=new['selected']]
    review=['fragments','prose_chain','librarian','generation_logs','character_chat','block_and_agent_config','shared_story_metadata']
    return {'native_verified':False,'source_sha256':a['sha256'],'candidate_sha256':b['sha256'],'story':out,'detached_prose':b['detached_prose'],'detached_chain_fragments':detached,'switched_variants':switched,'reference_risks':b['reference_risks'],'continuity_review_required':bool(detached or switched or b['reference_risks']),'review_surfaces':review,'warnings':['Local copy; verify timeline name uniqueness in the real project. No deletion or native mutation.','Native forks copy branch content and librarian/chat/config data before truncating prose; reconcile inherited facts and summaries against the chosen branch.']}

def compare_stories(before,after):
    a=audit_story(before);b=audit_story(after);x={f['id']:f for f in before['fragments']};y={f['id']:f for f in after['fragments']}
    common=set(x)&set(y);changed=sorted(k for k in common if x[k]!=y[k])
    fields_changed={k:sorted(field for field in x[k] if x[k][field]!=y[k][field]) for k in changed}
    return {'native_verified':False,'before_sha256':a['sha256'],'after_sha256':b['sha256'],'added':sorted(set(y)-set(x)),'removed':sorted(set(x)-set(y)),'changed':changed,'changed_fields':fields_changed,'same_version_changed':[k for k in changed if x[k]['version']==y[k]['version']],'version_regressed':sorted(k for k in common if y[k]['version']<x[k]['version']),'source_order_changed':list(x)!=list(y),'timeline_changed':before['timeline']!=after['timeline'],'name_changed':before['name']!=after['name'],'chain_changed':before['chain']!=after['chain'],'before_active':a['active_prose'],'after_active':b['active_prose'],'before_reference_risks':a['reference_risks'],'after_reference_risks':b['reference_risks'],'identity':'local fragment ID in supplied worksheets; native timeline ancestry and version history require separate review'}

def context_budget(req):
    exact(req,{'story','capacity','reserve','fixed','costs','retrieved'},'context request');s=req['story'];a=audit_story(s);index={f['id']:f for f in s['fragments']}
    cap=integer(req['capacity'],'capacity',1);reserve=integer(req['reserve'],'reserve');fixed=integer(req['fixed'],'fixed');costs=req['costs']
    require(type(costs) is dict and all(k in index for k in costs),'Unknown cost ID')
    for k,v in costs.items():integer(v,'cost '+k)
    retrieved=strings(req['retrieved'],'retrieved',True)
    require(all(k in index and not index[k]['archived'] and index[k]['type'] in ('character','knowledge','guideline') for k in retrieved),'Invalid retrieved fragment')
    mandatory=list(dict.fromkeys(a['sticky']+retrieved));prose=a['active_prose'];require(all(k in costs for k in mandatory+prose),'Measured cost missing')
    used=reserve+fixed+sum(costs[k] for k in mandatory);kept=[]
    for k in reversed(prose):
        if used+costs[k]>cap:break
        used+=costs[k];kept.append(k)
    kept.reverse();included=mandatory+kept;refs=sorted({r for k in included for r in index[k]['refs']}-set(included))
    context_volume={'included':body_volume(index[k] for k in included),'mandatory':body_volume(index[k] for k in mandatory),'retained_prose':body_volume(index[k] for k in kept),'excluded_prose':body_volume(index[k] for k in prose if k not in kept),'unretrieved_nonsticky':body_volume(f for f in s['fragments'] if a['fragment_status'][f['id']]=='retrievable_nonsticky' and f['id'] not in included)}
    return {'complete_prompt_budget':False,'context_volume':context_volume,'unretrieved_ref_status':{k:a['fragment_status'][k] for k in refs},'native_verified':False,'policy':'local contiguous recent prose suffix; explicit retrieval; no automatic summarization','used':used,'remaining':max(0,cap-used),'overflow':max(0,used-cap),'prose':kept,'excluded_prose':[k for k in prose if k not in kept],'included':included,'unretrieved_refs':refs,'system':[k for k in mandatory if index[k]['placement']=='system'],'user':[k for k in mandatory if index[k]['placement']=='user']}

def plan_card(card):
    """Native import preflight only. Not a foreign converter or generated bundle."""
    bounded(card);exact(card,{'spec','spec_version','data'},'card envelope');v=card['spec'];require(v in ('chara_card_v2','chara_card_v3') and card['spec_version']==('2.0' if v.endswith('2') else '3.0'),'Invalid card version')
    d=card['data'];require(type(d) is dict and FIELDS<=set(d),'Missing card fields')
    for k in TEXT:text(d[k],k,100 if k=='name' else None,k in ('name','first_mes'))
    require(d['description'].strip() or d['personality'].strip(),'Missing character core')
    for k in ('tags','alternate_greetings'):strings(d[k],k)
    require(type(d['extensions']) is dict,'Invalid card extensions')
    groups=d.get('group_only_greetings',[]);strings(groups,'group_only_greetings')
    require(v.endswith('3') or 'group_only_greetings' not in d,'V3 group openings in V2')
    warnings=[];items=[]
    def item(kind,name,content,path,sticky=False,placement='user',selected=True,tags=()):
        # Full content never truncated; names are proposed and may need manual shortening.
        text(name,'proposed name',nonblank=True)
        if units(name)>100:warnings.append('Proposed fragment name exceeds 100 UTF-16 units: '+path)
        items.append({'type':kind,'name':name,'content':content,'source_path':path,'sticky':sticky,'placement':placement,'selected':selected,'tags':list(tags)})
    item('character',d['name'],'\n\n'.join(x for x in (d['description'],d['personality']) if x.strip()),'data.description+personality',tags=d['tags'])
    if d['scenario'].strip():item('knowledge','Scenario',d['scenario'],'data.scenario')
    item('prose','Opening',d['first_mes'],'data.first_mes')
    if d['system_prompt'].strip():item('guideline','System Prompt',d['system_prompt'],'data.system_prompt',True,'system')
    review=['data.'+k for k in sorted(set(d)-{'name','description','personality','scenario','first_mes','system_prompt','tags','alternate_greetings','group_only_greetings','character_book'}) if d[k] not in ('',[],{},None)]
    if 'character_book' in d:
        b=d['character_book'];require(type(b) is dict and type(b.get('entries')) is list and len(b['entries'])<=MAX_FRAGMENTS,'Invalid character book')
        for k in sorted(set(b)-{'entries'}):review.append('data.character_book.'+k)
        for i,e in enumerate(b['entries']):
            path=f'data.character_book.entries[{i}]';require(type(e) is dict,'Invalid book entry');keys=strings(e.get('keys'),path+'.keys');content=text(e.get('content'),path+'.content',nonblank=True)
            enabled=e.get('enabled',True);constant=e.get('constant',False);position=e.get('position','after_char')
            require(type(enabled) is bool and type(constant) is bool and position in ('before_char','after_char'),'Invalid book controls at '+path)
            name=e.get('name') or e.get('comment') or ', '.join(keys[:3]) or f'Lore {i+1}'
            guideline=constant or position=='before_char'
            item('guideline' if guideline else 'knowledge',name,content,path,guideline,'system' if guideline else 'user',enabled,keys)
            for k in sorted(set(e)-{'keys','content','enabled','constant','position','name','comment'}):review.append(path+'.'+k)
            warnings.append(path+': tags do not establish native activation equivalence; review type, sticky and placement in importer.')
    if len(d['alternate_greetings']) or groups:warnings.append('Alternate/group greetings must remain separate variants; verify selection manually.')
    if review:warnings.append('Review-only fields retained in source; not automatically injected.')
    return {'native_verified':False,'source_sha256':digest(card),'items':items,'opening_variants':[d['first_mes'],*d['alternate_greetings']],'group_openings':groups,'review_only':review,'warnings':warnings}

def reconcile_import(req):
    """Compare a creator-supplied observation of the default import selection.
    Source paths are explicitly assigned by the reviewer, never guessed by name.
    """
    bounded(req);exact(req,{'card','source_sha256','observed'},'observation request')
    plan=plan_card(req['card']);require(req['source_sha256']==plan['source_sha256'],'Source fingerprint mismatch; replan')
    expected={f['source_path']:f for f in plan['items'] if f['selected']};actual={}
    observations=req['observed'];require(type(observations) is list and len(observations)<=MAX_FRAGMENTS+4,'Invalid observation count')
    for f in observations:
        exact(f,{'type','name','content','source_path','sticky','placement','selected','tags'},'observation')
        path=text(f['source_path'],'source_path',nonblank=True);require(path not in actual,'Duplicate source path: '+path)
        require(type(f['type']) is str and f['type'] in KINDS,'Invalid observed type')
        text(f['name'],'name',nonblank=True);text(f['content'],'content');strings(f['tags'],'tags')
        require(type(f['sticky']) is bool and type(f['selected']) is bool and f['placement'] in ('user','system'),'Invalid observed control')
        require(f['selected'],'Only imported items belong in observed list');actual[path]=f
    missing=sorted(set(expected)-set(actual));unexpected=sorted(set(actual)-set(expected));changed=[]
    for k in sorted(set(actual)&set(expected)):
        fields=sorted(f for f in expected[k] if expected[k][f]!=actual[k][f])
        if fields:changed.append({'source_path':k,'fields':fields})
    return {'native_verified':False,'source_sha256':plan['source_sha256'],'same':not(missing or unexpected or changed),'missing':missing,'unexpected':unexpected,'changed':changed,'scope':'Default import selection, manually identified observations. Does not verify native runtime or prose chain.'}
