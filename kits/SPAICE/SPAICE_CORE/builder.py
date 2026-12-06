"""Build reviewed Saucepan companion, lorebook and Playbook candidates locally."""
from copy import deepcopy
from .native import audit,is_uuid,kind,finite_number
from uuid import uuid4

def build(request):
    """Compile only reviewed text and explicitly provided metadata. No remote writes."""
    if not isinstance(request,dict) or not isinstance(request.get('draft'),dict) or not isinstance(request.get('metadata'),dict):raise ValueError('Expected draft and metadata objects')
    d=deepcopy(request['draft']);m=request['metadata'];errors=[]
    def need(key,typ):
        v=m.get(key)
        if type(v) is not typ or (typ is str and not v.strip()):errors.append('metadata.'+key+' required as '+typ.__name__)
        return v
    if request.get('reviewed') is not True:errors.append('Explicit editorial review required (reviewed: true)')
    if kind(d)=='playbook':return build_playbook(d,m,request.get('reviewed'))
    k=kind(d) if 'card' in d else 'lorebook' if 'content' in d else 'unknown'
    if k not in {'companion','lorebook'}:raise ValueError('Unsupported draft')
    common=('name','card','display_name','example_dialogue','advanced_prompt','formatting_instructions','starting_scenarios') if k=='companion' else ('name','content')
    # A reviewed draft is not permission to discard unrecognized content. The
    # creation wrapper has an explicit field contract; backups use repair-backup.
    mirrored={'short_description','tags','fandom_tags'}
    mirrored.update(('full_description','sus','very_sus','locked_starting_message','open_definition','temperature_offset_percentage') if k=='companion' else ('nsfw','very_nsfw'))
    allowed_metadata=mirrored|{'object_id','image_id'}|({'chapter_ids'} if k=='lorebook' else set())
    for key in sorted(m.keys()-allowed_metadata):
        errors.append('metadata.'+key+': unsupported creation field; resolve explicitly or use backup maintenance')
    for key in d:
        if key not in common and key not in mirrored and key!='access_level' and not (k=='lorebook' and key=='image_id' and d[key] in ('',None)):
            errors.append('draft.'+key+': unsupported creation field; resolve explicitly or use backup maintenance')
    if 'access_level' in d and d['access_level']!='private':
        errors.append('draft.access_level conflicts with private creation; set publication in the editor')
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
        offset=m.get('temperature_offset_percentage',d.get('temperature_offset_percentage',0))
        if not finite_number(offset):errors.append('temperature_offset_percentage must be a finite number')
        p['temperature_offset_percentage']=offset
        for key in ('sus','very_sus'):p[key]=need(key,bool)
        for key in ('locked_starting_message','open_definition'):
            v=m.get(key,d.get(key,False))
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
            # Keep explicit chapter IDs. Generate only genuinely absent IDs.
            used={v.lower() for v in (object_id,image) if isinstance(v,str)}
            used.update(e['id'].lower() for e in content if isinstance(e,dict) and is_uuid(e.get('id')))
            ids=[]
            for i,e in enumerate(content):
                if isinstance(e,dict) and 'id' in e:
                    ids.append(e['id']);continue
                value=str(uuid4())
                while value in used:value=str(uuid4())
                used.add(value);ids.append(value);generated.append(f'content[{i}].id')
        if not isinstance(content,list) or not content:errors.append('At least one reviewed chapter required')
        elif not isinstance(ids,list) or len(ids)!=len(content) or not all(is_uuid(x) for x in ids) or len({x.lower() for x in ids})!=len(ids) or any(x.lower() in {v.lower() for v in (object_id,image) if isinstance(v,str)} for x in ids):errors.append('Chapter UUIDs must be distinct and different from object/image UUIDs')
        else:
            for i,e in enumerate(content):
                if not isinstance(e,dict):errors.append('Invalid chapter object');continue
                for key in sorted(e.keys()-{'title','text','id'}):
                    errors.append(f'content[{i}].{key}: unsupported chapter field; resolve explicitly or use backup maintenance')
                if 'id' in e and (not is_uuid(e['id']) or e['id'].lower()!=ids[i].lower()):
                    errors.append(f'content[{i}].id: conflicts with metadata.chapter_ids')
                content[i]={'title':e.get('title'),'text':e.get('text'),'id':e.get('id',ids[i])}
    for key in sorted(mirrored & d.keys()):
        if type(d[key]) is not type(p.get(key)) or d[key]!=p.get(key):
            # Numeric temperature offsets can be represented as int or float.
            if key=='temperature_offset_percentage' and finite_number(d[key]) and finite_number(p.get(key)) and d[key]==p[key]:continue
            errors.append('draft.'+key+': conflicts with output metadata; reconcile before building')
    r=audit(p) if not errors else None
    if r and not r['structure_ok']:errors.extend(f['location']+': '+f['message'] for f in r['findings'] if f['severity']=='blocking')
    return {'ready':not errors,'payload':p if not errors else None,'errors':errors,'audit':r,'native_verified':False,'generated_uuid_fields':generated if not errors else [],'scope':'Private candidate; generated UUIDs are fictive local identifiers, not remote assets. Supplied UUID syntax checked; ownership/import and semantic review not verified. No remote mutation.'}


def build_playbook(d,m,reviewed):
    """New private candidate, not a lossless backup update. No remote IDs synthesized."""
    errors=[];generated=[]
    if reviewed is not True:errors.append('Explicit editorial review required (reviewed: true)')
    for key in ('name','description'):
        if not isinstance(d.get(key),str) or not d[key].strip():errors.append(key+' required as nonblank string')
    obj=m.get('object_id');image=m.get('image_id')
    for key,val in (('object_id',obj),('image_id',image)):
        if val is not None and not is_uuid(val):errors.append('metadata.'+key+' must be a UUID or omitted')
    if obj is None:
        obj=image if image is not None else str(uuid4())
        if image is None:generated.append('id')
    if image is None:
        image=obj
        if 'id' in generated:generated.append('image_id')
    d['id']=obj;d['image_id']=image;d['access_level']='private';d['collaboration_type']='private'
    defaults={'short_description':'','user_instructions':'','fallback_user_instructions':'','lorebooks':[],'lorebook_ids':[],'tags':[],'fandom_tags':[],'hide_on_owner_profile':False,'allow_use_as_template':False,'definition_protection':'open','image_crop_zoom':None,'image_crop_x':None,'image_crop_y':None}
    for k,v in defaults.items():d.setdefault(k,v)
    # Content classification must be an explicit reviewed draft or metadata choice.
    if 'very_nsfw' in m:d['very_nsfw']=m['very_nsfw']
    if type(d.get('very_nsfw')) is not bool:errors.append('very_nsfw required as explicit boolean in draft or metadata')
    if isinstance(d.get('definition'),dict):
        for key in ('status_template','prompt_template'):d['definition'].setdefault(key,None)
    r=audit(d) if not errors else None
    if r:
        # Unknown forms can be inspected and preserved during maintenance, but not
        # certified by the new-candidate builder. Require verified examples first.
        for f in r['findings']:
            if f['severity']=='blocking' or f['rule'].endswith('_UNOBSERVED') or f['rule'] in {'EXPRESSION_PLACEHOLDER','MANIFEST_MISSING','EMPTY_CONDITIONS','RULE_PHASE_UNKNOWN','VARIABLE_TYPE'}:
                errors.append(f['location']+': '+f['message'])
    return {'ready':not errors,'payload':d if not errors else None,'errors':errors,'audit':r,'native_verified':False,'generated_uuid_fields':generated if not errors else [],'scope':'Private candidate from observed Playbook fields; root id is a user-required local UUID extension absent from the supplied native export. Image ID is fictive unless supplied. Attached resource references must be supplied and rebound if needed. No remote or Luau runtime verification.'}
