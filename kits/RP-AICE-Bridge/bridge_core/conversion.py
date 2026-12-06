"""Conservative host-side conversion to reviewed Saucepan-shaped candidates.
Never executes input, publishes, invents remote IDs or certifies import.
"""
import hashlib,json
from copy import deepcopy
from .import_formats import inspect_external
from .native import audit,is_uuid,kind
from uuid import uuid4
from .tag_inventory import COMPANION_TAGS
from .lore_profiles import EMBEDDED_BOOKS, BINDING_REVIEW, validate_embedded_card, static_lore_source, static_review_errors, has_decorator, static_control_paths
from .reverse import digest as source_digest


def convert(source, name=None, source_format=None):
    if not isinstance(source,(dict,list)):raise ValueError('Expected source object or native Janitor array')
    review=[]; mapping=[]; unmapped=[]
    if source_format is not None or isinstance(source,list):
        k,root,prefix,field,rows=static_lore_source(source,source_format)
        info={'shape_ok':True,'errors':[]}
    elif source.get('spec')=='chara_card_v3':
        validate_embedded_card(source,'ccv3-embedded')
        k='chara_card_v3';info={'shape_ok':True,'errors':[]}
    else:
        info=inspect_external(source);k=info['kind']
    if source_format is None and k not in {'chara_card_v2','chara_card_v3','vflip_character_v1','vflip_authoring_only','sillytavern_world_info','vflip_lorebook_v1','lorebook_v3','janitor_native_lorebook'}:
        raise ValueError('Unsupported source format: '+k)
    if k!='vflip_authoring_only' and not info['shape_ok']:raise ValueError('; '.join(info['errors']))
    def note(path,reason):review.append({'path':path,'reason':reason})
    def mapped(path,target):mapping.append({'source':path,'target':target})
    def string(value,path):
        if not isinstance(value,str):raise ValueError(path+' must be a string')
        return value
    def tags(values,path):
        if not isinstance(values,list) or any(not isinstance(t,str) for t in values):raise ValueError(path+' must be a string array')
        valid=[]
        for t in values:
            if t not in COMPANION_TAGS:
                if t not in unmapped:unmapped.append(t)
                note(path,'Tag not in supplied Companion enum; review manually: '+t)
            elif t not in valid:valid.append(t)
        mapped(path,'tags (suggestions only)');return valid
    if k in {'chara_card_v2','chara_card_v3','vflip_character_v1','vflip_authoring_only'}:
        d={'name':'','display_name':'','card':'','example_dialogue':'','advanced_prompt':'','formatting_instructions':'','starting_scenarios':[],'tags':[]}; blocks=[]; used=set()
        def read(obj,key,prefix,default=''):
            used.add(key);return string(obj.get(key,default),prefix+key)
        def block(label,text,path):
            if text.strip():
                blocks.append('# '+label+'\n'+text)
            if text.strip():mapped(path,'card')
        def openers(first,alternates,path):
            if not isinstance(alternates,list) or any(not isinstance(x,str) for x in alternates):raise ValueError(path+' must be a string array')
            for i,text in enumerate([first]+alternates):
                if not text.strip():note(path,'Empty starter omitted; review source');continue
                d['starting_scenarios'].append({'title':'Default' if i==0 else f'Alternate {i}','message':text,'portrait_id':None})
            mapped(path,'starting_scenarios')
        if k in ('chara_card_v2','chara_card_v3'):
            a=source['data'];prefix='data.'
            d['name']=d['display_name']=read(a,'name',prefix);mapped(prefix+'name','name/display_name')
            for field,label in [('description','Identity'),('personality','Personality'),('scenario','Scenario baseline')]:block(label,read(a,field,prefix),prefix+field)
            d['example_dialogue']=read(a,'mes_example',prefix);mapped(prefix+'mes_example','example_dialogue')
            used.add('alternate_greetings');openers(read(a,'first_mes',prefix),a.get('alternate_greetings',[]),prefix+'first_mes / alternate_greetings')
            for key in ('creator_notes','system_prompt','post_history_instructions','character_book','extensions'):
                used.add(key)
                if a.get(key):note(prefix+key,'Manual review: private notes, prompt authority, embedded lore or platform mechanics; not copied automatically')
        elif k=='vflip_character_v1':
            a=source['avatar'];prefix='avatar.'
            d['display_name']=read(a,'name',prefix);chat_name=read(a,'chatName',prefix)
            d['name']=chat_name if chat_name.strip() else d['display_name']
            mapped(prefix+('chatName' if chat_name.strip() else 'name'),'name');mapped(prefix+'name','display_name')
            if not chat_name.strip():note(prefix+'chatName','Optional chat name empty or absent; public name used as fallback')
            d['full_description']=read(a,'bio',prefix);mapped(prefix+'bio','full_description (review before publication)')
            block('Personality',read(a,'personality',prefix),prefix+'personality');used.add('definitionSections')
            for key,val in a.get('definitionSections',{}).items():block(key,string(val,prefix+'definitionSections.'+key),prefix+'definitionSections.'+key)
            block('Scenario baseline',read(a,'scenario',prefix),prefix+'scenario')
            d['example_dialogue']=read(a,'exampleDialogue',prefix);mapped(prefix+'exampleDialogue','example_dialogue')
            used.add('firstMessages');alternates=[]
            for i,item in enumerate(a.get('firstMessages',[])):
                path=f'{prefix}firstMessages[{i}]'
                if isinstance(item,dict):
                    alternates.append(string(item.get('text'),path+'.text'))
                    for key in item:
                        if key!='text':note(path+'.'+key,'Starter-specific metadata/setup not mapped; resolve before build, even if message text duplicates another starter')
                else:alternates.append(string(item,path))
            openers(read(a,'greeting',prefix),alternates,prefix+'greeting / firstMessages')
            note(prefix+'definitionSections','Review overlapping or conflicting personality and section text; distinct source sections are retained')
        else:
            a=source;prefix='';used.add('warning');note('warning','Authoring-only source; not a native vFlip import')
            d['name']=read(a,'chat_name',prefix);d['display_name']=read(a,'name',prefix);mapped('chat_name','name');mapped('name','display_name')
            block('Character',read(a,'bio',prefix),'bio');block('Scenario baseline',read(a,'scenario',prefix),'scenario')
            used.add('alternate_first_messages');openers(read(a,'first_message',prefix),a.get('alternate_first_messages',[]),'first_message / alternate_first_messages')
        used.add('tags');d['tags']=tags(a.get('tags',[]),prefix+'tags');d['card']='\n\n'.join(blocks)
        for key in a:
            if key not in used:note(prefix+key,'Unmapped source field; retain original and review semantic equivalence')
        note('card','Review always-on scope, agency, canon, scene-specific material and Core size; no semantic rewrite performed')
        note('public profile','Supply reviewed public description, preview, tags, warnings and real image reference; never infer classification')
        target='companion'
    else:
        if source_format is None and k!='janitor_native_lorebook':_,root,prefix,field,rows=static_lore_source(source)
        pointer_mode=bool(prefix) or source_format is not None or k=='janitor_native_lorebook'
        target='lorebook';d={'name':name or root.get('name',''),'content':[]}
        if not isinstance(d['name'],str) or not d['name'].strip():raise ValueError('Supply a lorebook name (--name for unnamed World Info or Janitor array)')
        for row in rows:
            path=row['legacy_path'];e=row['entry']
            if row['dynamic']:
                note(path,'Script, unknown entry kind or decorator withheld; separate mechanics migration required');continue
            if row['disabled']:
                note(path,'Disabled entry withheld from draft; keep source, do not activate implicitly');continue
            if not row['body'].strip():note(path,'Empty entry withheld');continue
            if row['unsafe_keys']:
                key=row['key_field']
                tail=('/'+key if pointer_mode else '.'+key) if key in e else ''
                note(path+tail,'Dynamic or ambiguous keys withheld; semantic cues cannot replace their logic')
            text=('Semantic cues: '+', '.join(row['keys'])+'\n' if row['keys'] else '')+row['body']
            d['content'].append({'title':row['title'],'text':text});mapped(path,'content['+str(len(d['content'])-1)+']')
            if k=='janitor_native_lorebook' and 'constant' not in e:note(path,'Source constant flag absent; activation remains unknown, not explicitly conditional.')
            for tail,reason in static_control_paths(row,pointer=pointer_mode):
                if k=='janitor_native_lorebook' and tail=='/constant' and e['constant'] is True:reason+=' Explicit constant: preserve indispensable always-on guidance through a reviewed destination field; semantic retrieval is not equivalent.'
                note(path+tail,reason)
        for key in root:
            if key not in {'name',field,'schema','schema_version'}:note(key if not prefix and source_format is None else prefix+'/'+key.replace('~','~0').replace('/','~1'),'Source-level lore metadata not reproduced; review before build')
        note('content','Semantic cues are not keyword gates; review all chapters for secret access and constant/conditional behavior. One source entry per draft chapter; regroup and rechunk deliberately.')
        note('metadata','Supply reviewed lorebook metadata and actual target chapter/image references')
        if source_format in EMBEDDED_BOOKS:note('@binding',BINDING_REVIEW)
    for key in source:
        if k in {'chara_card_v2','chara_card_v3','vflip_character_v1'} and key not in {'data','avatar','schema','schema_version','spec','spec_version'}:note(key,'Unmapped source envelope field')
    digest=hashlib.sha256(json.dumps(source,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
    return {**({'source_format':source_format} if source_format is not None else {}),'schema':'rp-aice-bridge.conversion-plan/v1','target_platform':'saucepan','source_kind':k,'target_kind':target,'source_sha256':digest,'draft':d,'draft_sha256':source_digest(d),'mapping':mapping,'review':review,'unmapped_tags':unmapped,'native_verified':False,'status':'editorial_review_required','conservation_status':'provisional','replacement_allowed':False}


def plan_card_resources(request):
    """Coordinate two independent native candidates, never attach or publish.

    Source and scope remain bound to the entire card. Each subplan keeps the
    existing destination review/build contract. No automatic character downgrade.
    """
    if type(request) is not dict or set(request)-{'source','source_format','target','name'}:
        raise ValueError('Expected explicit card resource planning request')
    source=request.get('source');fmt=request.get('source_format');target=request.get('target')
    if fmt not in EMBEDDED_BOOKS:raise ValueError('Explicit embedded edition required')
    if target=='saucepan':
        lore=convert(source,request.get('name'),fmt)
        character=convert(source)
    elif target=='vflip':
        from .static_targets import plan_vflip_lore
        from .vflip_target import plan_vflip
        lore=plan_vflip_lore(source,request.get('name'),fmt)
        character=plan_vflip(source)
    else:raise ValueError('Paired character/lorebook draft supported for Saucepan or vFlip only')
    return {'schema':'rp-aice-bridge.card-resources-plan/v1','source_format':fmt,'target':target,
            'source_sha256':source_digest(source),'character':character,'lorebook':lore,
            'binding':{'source':'/data/character_book','attached':False,'review':BINDING_REVIEW},
            'status':'editorial_review_required','native_verified':False,'free_release_status':'PROVISIONAL'}


def build(request):
    """Compile only reviewed text and explicitly provided metadata. No remote writes."""
    if not isinstance(request,dict) or not isinstance(request.get('draft'),dict) or not isinstance(request.get('metadata'),dict):raise ValueError('Expected draft and metadata objects')
    d=deepcopy(request['draft']);m=request['metadata'];errors=[]
    def need(key,typ):
        v=m.get(key)
        if type(v) is not typ or (typ is str and not v.strip()):errors.append('metadata.'+key+' required as '+typ.__name__)
        return v
    if request.get('reviewed') is not True:errors.append('Explicit editorial review required (reviewed: true)')
    k=kind(d) if 'card' in d else 'lorebook' if 'content' in d else 'unknown'
    if k not in {'companion','lorebook'}:raise ValueError('Unsupported draft')
    # Source-bound route is optional for manually authored drafts, mandatory when
    # using the conversion plan. Retain the old manual builder contract.
    if 'source_format' in request and 'source' not in request:errors.append('Explicit book selection requires full original source')
    if 'source' in request:
        try:
            plan=convert(request['source'],request.get('name'),request.get('source_format'))
            if plan['target_kind']!=k:raise ValueError('Source selection does not match draft kind')
            errors.extend(static_review_errors(request,plan))
            if request.get('reviewed_draft_sha256')!=source_digest(d):errors.append('Reviewed draft fingerprint mismatch')
            if k=='lorebook' and (type(d['content']) is not list or len(d['content'])!=len(plan['draft']['content'])):errors.append('Chapter count changed; replan before source-bound build')
        except (ValueError,TypeError) as exc:errors.append(str(exc))

    common=('name','card','display_name','example_dialogue','advanced_prompt','formatting_instructions','starting_scenarios') if k=='companion' else ('name','content')
    p={key:d[key] for key in common if key in d};p['access_level']='private'
    for key in ('short_description','tags','fandom_tags'):p[key]=need(key,str if key=='short_description' else list)
    generated=[]
    object_id=m.get('object_id');image=m.get('image_id')
    for key,value in (('object_id',object_id),('image_id',image)):
        if value is not None and not is_uuid(value):errors.append('metadata.'+key+' must be a UUID or omitted')
    if object_id is None:
        if image is None:
            object_id=str(uuid4());generated.append('id')
        else:object_id=image  # legacy single-UUID requests
    p['id']=object_id
    if image is None:
        image=object_id
        if 'id' in generated:generated.append('image.id' if k=='companion' else 'image_id')
    if k=='companion':
        p['full_description']=need('full_description',str);p['image']={'id':image}
        for key in ('sus','very_sus'):p[key]=need(key,bool)
        for key in ('locked_starting_message','open_definition'):
            v=m.get(key,False)
            if type(v) is not bool:errors.append('metadata.'+key+' must be bool')
            p[key]=v
        if not isinstance(p.get('starting_scenarios'),list) or not p['starting_scenarios']:errors.append('At least one reviewed starter required')
        if isinstance(p.get('starting_scenarios'),list):
            for e in p['starting_scenarios']:
                if isinstance(e,dict) and e.get('portrait_id') is not None:errors.append('Resolve portrait references in target editor; no automatic transfer')
    else:
        p['image_id']=image
        for key in ('nsfw','very_nsfw'):p[key]=need(key,bool)
        ids=m.get('chapter_ids');content=p.get('content')
        if isinstance(content,list) and content and ids is None:
            ids=[];used={v.lower() for v in (object_id,image) if isinstance(v,str)}
            for i in range(len(content)):
                value=str(uuid4())
                while value in used:value=str(uuid4())
                used.add(value);ids.append(value);generated.append(f'content[{i}].id')
        if not isinstance(content,list) or not content:errors.append('At least one reviewed chapter required')
        elif not isinstance(ids,list) or len(ids)!=len(content) or not all(is_uuid(x) for x in ids) or len({x.lower() for x in ids})!=len(ids) or any(x.lower() in {v.lower() for v in (object_id,image) if isinstance(v,str)} for x in ids):errors.append('Chapter UUIDs must be distinct and different from object/image UUIDs')
        else:
            for i,e in enumerate(content):
                if not isinstance(e,dict):errors.append('Invalid chapter object');continue
                if any(not isinstance(e.get(key),str) or not e[key].strip() for key in ('title','text')):errors.append('Chapter title and text must be nonblank')
                elif has_decorator(e['text']):errors.append('Decorators require separate mechanics review')
                content[i]={'title':e.get('title'),'text':e.get('text'),'id':ids[i]}
    r=audit(p) if not errors else None
    if r and not r['structure_ok']:errors.extend(f['location']+': '+f['message'] for f in r['findings'] if f['severity']=='blocking')
    return {'conservation_status':'provisional','replacement_allowed':False,'ready':not errors,'payload':p if not errors else None,'errors':errors,'audit':r,'native_verified':False,'generated_uuid_fields':generated if not errors else [],'scope':'Private candidate; generated UUIDs are fictive local identifiers, not remote assets. Supplied UUID syntax checked; ownership/import and semantic review not verified. No remote mutation.'}
