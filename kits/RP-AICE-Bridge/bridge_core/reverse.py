"""Reviewed Saucepan -> Janitor authoring and Tavern interchange candidates.
No native import certification; no automatic semantic activation conversion.
"""
import json, hashlib
from copy import deepcopy
from .platform_policy import plan,strings

def encoded(d):
    return json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False).encode('utf-8')
def digest(d):
    return hashlib.sha256(json.dumps(d,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def text(d,k,required=False):
    v=d.get(k,'')
    if not isinstance(v,str) or (required and not v.strip()):raise ValueError('Invalid text: '+k)
    return v

def reverse_companion(request):
    if not isinstance(request,dict) or not isinstance(request.get('source'),dict):raise ValueError('Expected source Companion object')
    s=request['source']; name=text(s,'name',True);display=text(s,'display_name',True);core=text(s,'card',True)
    starts=s.get('starting_scenarios')
    if not isinstance(starts,list) or not starts:raise ValueError('At least one starting scenario required')
    if any(not isinstance(x,dict) for x in starts):raise ValueError('Invalid starting scenario')
    titles=[text(x,'title',True) for x in starts]; messages=[text(x,'message',True) for x in starts]
    blocks=[core]
    for k,label in [('advanced_prompt','Advanced guidance (review instruction placement)'),('formatting_instructions','Response formatting')]:
        t=text(s,k)
        if t.strip():blocks.append('# '+label+'\n'+t)
    p=plan({'source':'saucepan','target':'janitor','universe':request.get('universe'),'tags':s.get('tags',[]),'cw_tags':request.get('cw_tags',[]),'tag_map':request.get('tag_map',{})})
    if 'selected_tags' in request or 'omitted_tags' in request:
        selected=strings(request.get('selected_tags'));omitted=strings(request.get('omitted_tags'));u=request.get('universe');mapping=request.get('tag_map',{})
        if not u or not selected or selected[0]!=u or len(selected)>10:raise ValueError('Reviewed selection must start with universe and contain at most ten tags')
        cw={mapping.get(t,t) for t in strings(request.get('cw_tags',[]))}
        all_tags={u}|{mapping.get(t,t) for t in strings(s.get('tags',[]))+strings(request.get('cw_tags',[])) if t!=u}
        if set(selected)-all_tags or set(omitted)!=all_tags-set(selected) or not cw<=set(selected):raise ValueError('Review must account for all omitted tags and retain every CW')
        p['tags']={**p['tags'],'selected':selected,'cw':sorted(cw),'unmapped':[],'overflow':[],'reviewed_omissions':omitted,'ready':True}
    d={'name':display,'chat_name':name,'description':text(s,'full_description'),'personality':'\n\n'.join(blocks),'scenario':'','first_mes':messages[0],'alternate_greetings':messages[1:],'mes_example':text(s,'example_dialogue'),'tags':p['tags']['selected']}
    return {'schema':'rp-aice-bridge.reverse-companion/v1','draft':d,'source_sha256':digest(s),'universe':request.get('universe'),'starting_titles':titles,'short_description':text(s,'short_description'),'tag_plan':p['tags'],'source_flags':{k:deepcopy(s[k]) for k in ('sus','very_sus','fandom_tags') if k in s},'native_verified':False,'status':'review_required','notes':['Core and guidance are preserved as a draft; explicitly decide what belongs in Scenario, Personality and post-history guidance. No inferred baseline or player action.','Public description is source Markdown/text, not certified Janitor HTML. Copy/edit in editor; Tavern description below is not this public bio.','Retain original source, review flags and CW; scenario titles, portraits, access, image, playbooks, lorebooks, fandom and unknown metadata need separate editorial handling. Do not infer target classification.']}

def build_janitor(request):
    def blocked(reason):return {'ready':False,'payload':None,'native_verified':False,'errors':[reason]}
    if not isinstance(request,dict) or request.get('reviewed') is not True or request.get('classification_reviewed') is not True:return blocked('Explicit editorial and classification review required')
    p=request.get('plan')
    if not isinstance(p,dict) or p.get('schema')!='rp-aice-bridge.reverse-companion/v1' or not isinstance(p.get('draft'),dict):return blocked('Expected reverse Companion plan')
    if not isinstance(p.get('tag_plan'),dict) or p['tag_plan'].get('ready') is not True:return blocked('Resolve tag omissions and universe in the migration plan before build')
    d=p['draft'];universe=p.get('universe');tags=strings(d.get('tags'))
    if not isinstance(universe,str) or not universe.strip() or universe not in tags or len(tags)>10:return blocked('Universe tag and maximum ten tags required')
    if tags!=p['tag_plan'].get('selected'):return blocked('Tag edits require updated reviewed tag plan')
    for k in ('name','chat_name','personality','first_mes'):text(d,k,True)
    for k in ('description','scenario','mes_example'):text(d,k)
    alt=d.get('alternate_greetings')
    if not isinstance(alt,list) or any(not isinstance(x,str) or not x.strip() for x in alt):return blocked('Invalid alternate greetings')
    # Observed Tavern V2 interchange, not claimed Janitor native backup.
    data={'name':d['chat_name'],'description':'','personality':d['personality'],'scenario':d['scenario'],'first_mes':d['first_mes'],'mes_example':d['mes_example'],'creator_notes':'','system_prompt':'','post_history_instructions':'','alternate_greetings':alt,'tags':tags,'creator':'','character_version':'','extensions':{}}
    return {'ready':True,'payload':{'spec':'chara_card_v2','spec_version':'2.0','data':data},'editor_fields':{'display_name':d['name'],'chat_name':d['chat_name'],'bio':d['description'],'personality':d['personality'],'scenario':d['scenario'],'first_messages':[d['first_mes']]+alt,'example_dialogue':d['mes_example'],'tags':tags},'native_verified':False,'scope':'Reviewed Tavern V2 interchange candidate and separate Janitor editor fields. No native restore, upload, image embedding, classification or runtime certification.'}

def plan_janitor_lore(source,name=None,source_format=None):
    from .lore_profiles import static_lore_source,static_control_paths,EMBEDDED_BOOKS,BINDING_REVIEW
    kind,root,prefix,field,rows=static_lore_source(source,source_format)
    if kind=='janitor_native_lorebook':raise ValueError('Same-format native work belongs to JAICE')
    d={'name':name if name is not None else root.get('name',''),'entries':[]}
    text(d,'name',True);mapping=[];review=[]
    def note(path,reason):review.append({'path':path,'reason':reason})
    for row in rows:
        path=row['path'];entry=row['entry']
        if row['dynamic'] or not row['body'].strip():note(path,'Withheld: dynamic or empty entry; resolve outside static adapter');continue
        d['entries'].append({'source_id':path,'title':row['title'],'text':row['body'],'keys':row['keys']})
        mapping.append({'source':path,'target':'/entries/'+str(len(d['entries'])-1)})
        note(path,'Review literal keys, disabled state and visibility; static candidate disabled'+('; dynamic keys withheld' if row['unsafe_keys'] else ''))
        if row['unsafe_keys'] and row['key_field'] in entry:note(path+'/'+row['key_field'],'Dynamic or ambiguous keys withheld; supply reviewed literal replacements or retain outside static adapter')
        for tail,reason in static_control_paths(row):note(path+tail,reason)
    for k in root:
        if k not in (field,'name'):note(prefix+'/'+k.replace('~','~0').replace('/','~1'),'Source-level metadata not translated')
    note('@activation','Do not assume equivalent activation, ordering, script API or free entitlement. All parts disabled.')
    if source_format in EMBEDDED_BOOKS:note('@binding',BINDING_REVIEW)
    return {**({'source_format':source_format} if source_format is not None else {}),'schema':'rp-aice-bridge.janitor-lore-plan/v1','source_kind':kind,'source_sha256':digest(source),'draft':d,'draft_sha256':digest(d),'mapping':mapping,'review':review,'native_verified':False,'status':'editorial_review_required','free_release_status':'PROVISIONAL'}

def partition_lore(request):
    """Greedy ordered split, exact UTF-8 bytes with stated JSON serialization.
    Entries have reviewed literal trigger keys; keep disabled for editor review.
    """
    if not isinstance(request,dict) or request.get('reviewed') is not True:return {'ready':False,'parts':[],'native_verified':False,'errors':['Explicit review required']}
    name=text(request,'name',True);limit=request.get('max_bytes');entries=request.get('entries')
    if type(limit) is not int or limit<=0 or not isinstance(entries,list) or not entries:raise ValueError('Positive explicit byte budget and entries required')
    from .lore_profiles import static_review_errors,literal_keys,has_decorator
    if 'source_format' in request and 'source' not in request:return {'ready':False,'parts':[],'native_verified':False,'errors':['Explicit book selection requires full original source']}
    if 'source' in request:
        try:
            plan=plan_janitor_lore(request['source'],name,request.get('source_format'))
            errors=static_review_errors(request,plan)
            if request.get('reviewed_draft_sha256')!=digest({'name':name,'entries':entries}):errors.append('Reviewed draft fingerprint mismatch')
            if [e.get('source_id') if isinstance(e,dict) else None for e in entries]!=[e['source_id'] for e in plan['draft']['entries']]:errors.append('Keep exact source identity order; replan before partition')
        except (ValueError,TypeError) as exc:errors=[str(exc)]
        if errors:return {'ready':False,'parts':[],'native_verified':False,'errors':errors}
    normalized=[];seen=set()
    for e in entries:
        if not isinstance(e,dict) or set(e)-{'source_id','title','text','keys'}:raise ValueError('Resolve gates and unknown metadata before partition')
        sid=text(e,'source_id',True)
        if sid in seen:raise ValueError('Duplicate source identifier')
        seen.add(sid);keys=e.get('keys')
        if not keys or not literal_keys(keys):raise ValueError('Explicit reviewed literal trigger keys required')
        if has_decorator(text(e,'text',True)):raise ValueError('Decorators require separate mechanics review')
        normalized.append((sid,{'key':keys,'keysecondary':[],'comment':text(e,'title',True),'content':text(e,'text',True),'constant':False,'selective':True,'selectiveLogic':0,'order':100,'position':0,'disable':True,'probability':100,'useProbability':True,'depth':4,'excludeRecursion':True,'activationScript':''}))
    def payload(group,part):
        return {'name':f'{name} — Part {part}','entries':{str(i):{'uid':i,**e} for i,(_,e) in enumerate(group)}}
    groups=[];current=[]
    for item in normalized:
        if len(encoded(payload(current+[item],len(groups)+1)))<=limit:current.append(item);continue
        if current:groups.append(current);current=[]
        if len(encoded(payload([item],len(groups)+1)))>limit:return {'ready':False,'parts':[],'native_verified':False,'errors':['Entry exceeds supplied budget: '+item[0]]}
        current=[item]
    if current:groups.append(current)
    parts=[]
    for i,g in enumerate(groups,1):
        p=payload(g,i);parts.append({'payload':p,'bytes':len(encoded(p)),'mapping':{sid:str(j) for j,(sid,_) in enumerate(g)}})
    return {'ready':True,'parts':parts,'max_bytes':limit,'native_verified':False,'scope':'Ordered greedy partition of reviewed static entries, using JAICE static-reference shape. Exact UTF-8 indent=2, ensure_ascii=False, no trailing newline; entries disabled until reviewed in target. No claim of native byte limit, semantic trigger equivalence, or import.'}
