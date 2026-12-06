"""Bounded Character Tavern authoring and review. No network or native simulation claim."""
from copy import deepcopy
from collections import Counter
import hashlib,json,re
from native import create,validate

def require(ok,message):
    if not ok: raise ValueError(message)
def text(v, name, blank=False):
    require(isinstance(v,str) and (blank or bool(v.strip())), 'Invalid text: '+name)
    v.encode('utf-8');return v
def strings(v,name):
    require(isinstance(v,list),'Expected list: '+name)
    return [text(x,name) for x in v]
def integer(v,name):
    require(type(v) is int and v>=0,'Expected nonnegative integer: '+name);return v
def mapping(v,allowed,required=()):
    require(isinstance(v,dict) and set(required)<=set(v)<=set(allowed),'Unsupported or missing fields');return v
def digest(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def report(**kw):return dict(native_verified=False,**kw)

def build_book(b):
    mapping(b,{'name','description','entries','extensions','scan_depth'},{'entries'})
    require(b.get('extensions',{})=={},'Opaque book extensions not supported')
    require(isinstance(b['entries'],list) and len(b['entries'])<=4096,'Invalid entries or local 4096 limit')
    out={'extensions':{},'entries':[]};ids=set()
    for k in ('name','description'):
        if k in b:out[k]=text(b[k],k,True)
    if 'scan_depth' in b:out['scan_depth']=integer(b['scan_depth'],'scan_depth')
    for e in b['entries']:
        mapping(e,{'id','name','keys','content','enabled','insertion_order','extensions','constant','case_sensitive','use_regex','position'},{'id','name','keys','content','enabled','insertion_order'})
        require(e.get('extensions',{})=={} and e.get('use_regex',False) is False,'Unsupported regex or extensions')
        uid=integer(e['id'],'id');require(uid not in ids,'Duplicate entry ID');ids.add(uid)
        keys=strings(e['keys'],'keys');require(len(set(k.casefold() for k in keys))==len(keys),'Duplicate keys')
        require(type(e['enabled']) is bool and type(e.get('constant',False)) is bool and type(e.get('case_sensitive',False)) is bool,'Invalid boolean')
        require(keys or e.get('constant',False),'Missing trigger')
        require(not any(k.startswith('/') or k.startswith('@@') for k in keys),'Unsupported decorator/regex-like key')
        content=text(e['content'],'content');require(not any(l.lstrip().startswith('@@') for l in content.splitlines()),'Unsupported decorator')
        require(e.get('position','before_char') in ('before_char','after_char'),'Unsupported position')
        r=deepcopy(e);r.pop('use_regex',None);r['extensions']={};integer(r['insertion_order'],'insertion_order');text(r['name'],'name');out['entries'].append(r)
    return out

def build_card(q):
    mapping(q,{'fields','version','book','group_only_greetings','nickname'},{'fields'})
    v=q.get('version','2.0');require(v in ('2.0','3.0'),'Unsupported version')
    c=create(q['fields']);d=c['data']
    if 'book' in q:
        d['character_book']=build_book(q['book'])
    if v=='3.0':
        c.update(spec='chara_card_v3',spec_version=v);d['group_only_greetings']=strings(q.get('group_only_greetings',[]),'group openings')
        if 'nickname' in q:d['nickname']=text(q['nickname'],'nickname',True)
        for e in d.get('character_book',{}).get('entries',[]):e['use_regex']=False
    else:require(not set(q)&{'group_only_greetings','nickname'},'V3-only fields')
    return c

def read_card(c):
    mapping(c,{'spec','spec_version','data'},{'spec','spec_version','data'});v=c['spec_version'];require(v in ('2.0','3.0') and c['spec']=='chara_card_v'+v[0],'Invalid card envelope')
    require(isinstance(c['data'],dict),'Expected card data');d=deepcopy(c['data']);q={'version':v}
    if 'character_book' in d:q['book']=d.pop('character_book')
    if v=='3.0':
        require('group_only_greetings' in d,'Missing V3 group openings');q['group_only_greetings']=d.pop('group_only_greetings')
        if 'nickname' in d:q['nickname']=d.pop('nickname')
        for e in q.get('book',{}).get('entries',[]):require(e.get('use_regex') is False,'V3 requires explicit literal entry')
    validate({'spec':'chara_card_v2','spec_version':'2.0','data':d});q['fields']=d
    return build_card(q)

def body_volume(values):
    rows=list(values)
    return {'entries':len(rows),'body_chars':sum(len(v) for v in rows),'body_utf8_bytes':sum(len(v.encode('utf-8')) for v in rows)}

def lore_inventory(b):
    rows=b['entries']
    return {'stored':body_volume(e['content'] for e in rows),'disabled':body_volume(e['content'] for e in rows if not e['enabled']),'enabled_constant':body_volume(e['content'] for e in rows if e['enabled'] and e.get('constant',False)),'enabled_conditional':body_volume(e['content'] for e in rows if e['enabled'] and not e.get('constant',False)),'scope':'Original body lengths, not actual token costs or native activation.'}

def normalized_extra_count(values):
    variants={}
    for v in values:variants.setdefault(v.strip().casefold(),set()).add(v)
    return sum(len(v)-1 for v in variants.values())

def audit_card(c):
    d=read_card(c)['data'];openings=[d['first_mes']]+d['alternate_greetings']+d.get('group_only_greetings',[]);warnings=[]
    if len(set(openings))!=len(openings):warnings.append('duplicate_openings')
    if normalized_extra_count(openings):warnings.append('normalized_opening_match')
    if any(re.search(r'\{\{user\}\}\s+(?:said|says|felt|feels|decided|decides|walked|walks)\b',s,re.I) for s in openings):warnings.append('possible_player_agency_violation')
    if len(d['name'].strip())<3:warnings.append('name_below_documented_minimum')
    if len(d['description'])>40000:warnings.append('definition_exceeds_documented_2025_limit')
    if any(len(s)>60000 for s in openings):warnings.append('opening_exceeds_documented_2025_limit')
    if len(d['alternate_greetings'])>100:warnings.append('alternate_count_exceeds_documented_2025_limit')
    if d.get('group_only_greetings'):warnings.append('group_opening_import_preservation_unverified')
    if len(set(t.casefold() for t in d['tags']))!=len(d['tags']):warnings.append('duplicate_tags')
    b=d.get('character_book',{'entries':[]});keys=Counter(k.casefold() for e in b['entries'] if e['enabled'] for k in e['keys']);dupes=Counter(e['content'] for e in b['entries'])
    return report(valid=True,warnings=warnings,fields={k:len(v) for k,v in d.items() if isinstance(v,str)},opening_count=len(openings),lore_entries=len(b['entries']),shared_keys=sorted(k for k,n in keys.items() if n>1),duplicate_content_count=sum(n-1 for n in dupes.values()),normalized_content_match_count=normalized_extra_count(e['content'] for e in b['entries']),lore_inventory=lore_inventory(b),declared_scan_depth=b.get('scan_depth'),opening_inventory={'primary':body_volume([d['first_mes']]),'alternate':body_volume(d['alternate_greetings']),'group_only':body_volume(d.get('group_only_greetings',[]))},source_sha256=digest(c))

def plan_import(q):
    mapping(q,{'card','container','existing_fields','legacy_checkbox'},{'card','container'});c=read_card(q['card']);d=c['data'];kind=q['container'];require(kind in ('json','png'),'Only JSON or PNG card supported')
    existing=strings(q.get('existing_fields',[]),'existing fields');legacy=[k for k in ('personality','scenario','mes_example','post_history_instructions') if d[k].strip()];legacy_on=q.get('legacy_checkbox',False);require(type(legacy_on) is bool,'Invalid checkbox')
    fields={'name':d['name'],'definition':d['description'],'greeting':d['first_mes'],'alternate_greetings':d['alternate_greetings'],'tags':d['tags']}
    if 'character_book' in d:fields['lorebook']=d['character_book']
    if legacy_on:fields.update({k:d[k] for k in legacy})
    review=['creator_notes','creator','character_version','system_prompt']+([k for k in legacy if not legacy_on])+[k for k in ('nickname','group_only_greetings') if k in d]
    unmapped_legacy=[] if legacy_on else legacy
    unmapped_model=[k for k in ('system_prompt','nickname','group_only_greetings') if (d.get(k,'').strip() if k!='group_only_greetings' else d.get(k,[]))]
    blockers=[]
    if not d['description'].strip():blockers.append('empty_core_definition')
    if unmapped_legacy:blockers.append('legacy_fields_not_mapped')
    if unmapped_model:blockers.append('model_fields_require_manual_review')
    return report(content_ready=not blockers,content_blockers=blockers,unmapped_legacy_fields=unmapped_legacy,unmapped_model_fields=unmapped_model,schema='ctaice.import-plan/v1',source_sha256=digest(q['card']),defaults={'visibility':'Private','original_content':False},portrait_required=kind=='json',tagline_required=True,warning_review_required=True,editor_fields=fields,review_legacy_fields=legacy,recommend_legacy_checkbox=bool(legacy),review_only_fields=review,possible_stale_fields=sorted(set(existing)-set(fields)-({'portrait'} if kind=='png' else set())),fresh_editor_required=True,notes=['Editorial placement only; compare actual import. Review and explicitly relocate legacy fields, never concatenate automatically.','Content readiness checks only the proposed model-field mapping and nonblank Definition; review-only metadata, semantic conservation, native behavior and publication remain separate.'])

def publication(q):
    mapping(q,{'card','visibility','tagline','public_description','private_markers','rights','permission_reference','classification_reviewed','warnings','portrait','fresh_editor_confirmed','content_reviewed'},{'card','visibility','tagline','rights','warnings','portrait'})
    audit=audit_card(q['card']);require(q['visibility'] in ('Private','Public','Unlisted'),'Invalid visibility');require(q['rights'] in ('own','permission','unknown'),'Invalid rights');warnings=strings(q['warnings'],'warnings');require(set(warnings)<=set(['Spicy','Mature','Youth']) and len(warnings)==len(set(warnings)),'Review supported warning labels')
    blocks=[];p=q['portrait'];mapping(p,{'width','height','bytes'},{'width','height','bytes'});w,h,n=[integer(p[k],k) for k in ('width','height','bytes')]
    if not (w>0 and h>0 and w*3==h*2 and 0<n<=20_000_000):blocks.append('portrait_ratio_or_size')
    if not text(q['tagline'],'tagline',True).strip():blocks.append('missing_tagline')
    if q.get('classification_reviewed') is not True:blocks.append('classification_not_reviewed')
    if q.get('fresh_editor_confirmed') is not True:blocks.append('fresh_editor_not_confirmed')
    if q.get('content_reviewed') is not True:blocks.append('content_not_reviewed')
    if q['visibility']!='Private' and (q['rights']=='unknown' or (q['rights']=='permission' and not (isinstance(q.get('permission_reference'),str) and q['permission_reference'].strip()))):blocks.append('publication_rights_unconfirmed')
    if any(x.endswith('_limit') for x in audit['warnings']):blocks.append('historical_limit_requires_review')
    if 'name_below_documented_minimum' in audit['warnings']:blocks.append('name_below_documented_minimum')
    public_fields={'tagline':q['tagline'],'public_description':text(q.get('public_description',''),'public_description',True)}
    d=read_card(q['card'])['data'];
    if not d['description'].strip():blocks.append('empty_core_definition')
    markers=strings(q.get('private_markers',[]),'private_markers')
    surface=[*public_fields.values(),d['name'],d['first_mes'],*d['alternate_greetings'],*d.get('group_only_greetings',[]),*d['tags']]
    if any(m.casefold() in t.casefold() for m in markers for t in surface):blocks.append('private_marker_in_public_metadata')
    r=report(ready=not blocks,blockers=blocks,original_content=q['rights']=='own',visibility=q['visibility'],warnings=warnings,card_sha256=digest(q['card']),publication_sha256=digest(q),audit_warnings=audit['warnings'],scope='Editorial checklist only; image dimensions supplied by creator, no upload or moderation certification')
    if not blocks:r['public_fields']=public_fields
    return r

def lore_probe(q):
    mapping(q,{'book','history','sent_from','matching'},{'book','history','sent_from'});b=build_book(q['book']);h=strings(q['history'],'history');start=integer(q['sent_from'],'sent_from');require(start<=len(h),'Invalid sent_from');mode=q.get('matching','whole-word');require(mode in ('whole-word','substring'),'Invalid matching hypothesis')
    candidates=[];disabled=[];matches={}
    for e in b['entries']:
        uid=e['id']
        if not e['enabled']:disabled.append(uid);continue
        hits=[]
        for k in e['keys']:
            pattern=re.escape(k)
            if mode=='whole-word':pattern=r'(?<!\w)'+pattern+r'(?!\w)'
            if any(re.search(pattern,s,0 if e.get('case_sensitive') else re.I) for s in h[start:]):hits.append(k)
        if hits or e.get('constant'):candidates.append(uid);matches[str(uid)]=hits
    candidate_ids=set(candidates);volume=lore_inventory(b)
    volume.update(candidate_bodies=body_volume(e['content'] for e in b['entries'] if e['id'] in candidate_ids),enabled_unmatched=body_volume(e['content'] for e in b['entries'] if e['enabled'] and e['id'] not in candidate_ids))
    return report(candidates=candidates,disabled=disabled,matched_keys=matches,sent_message_count=len(h)-start,matching_hypothesis=mode,declared_scan_depth=b.get('scan_depth'),context_volume=volume,scope='Candidate probe only; uses the supplied transmitted history suffix, not an inferred native scan-depth window. Actual activation and ordering unknown.')

def compare_observed(q):
    mapping(q,{'expected','observed'},{'expected','observed'})
    def ids(v):
        require(isinstance(v,list),'Expected ID list');a=[integer(x,'id') for x in v];require(len(a)==len(set(a)),'Duplicate IDs');return set(a)
    a,b=ids(q['expected']),ids(q['observed']);return report(missing=sorted(a-b),unexpected=sorted(b-a),same=a==b)

def context_budget(q):
    mapping(q,{'capacity','fixed','reserve','confirmed','possible'},{'capacity','fixed','reserve','confirmed','possible'});cap,fixed,reserve=[integer(q[k],k) for k in ('capacity','fixed','reserve')];a,b=q['confirmed'],q['possible'];require(isinstance(a,dict) and isinstance(b,dict) and not set(a)&set(b),'Overlapping or invalid cost maps')
    for d in (a,b):
        for k,v in d.items():text(k,'cost ID');integer(v,'cost')
    high=cap-fixed-reserve-sum(a.values());low=high-sum(b.values());return report(history_min=max(0,low),history_max=max(0,high),worst_overflow=max(0,-low),certain_overflow=max(0,-high),zero_cost_confirmed=[k for k,v in a.items() if v==0],zero_cost_possible=[k for k,v in b.items() if v==0],complete_prompt_budget=False,scope='Supplied costs only; verify whether zero costs are measured or missing. No native allocator claim')

def reconcile_import(q):
    mapping(q,{'request','source_sha256','observed'},{'request','source_sha256','observed'});p=plan_import(q['request']);require(q['source_sha256']==p['source_sha256'],'Source fingerprint mismatch; replan');o=q['observed'];require(isinstance(o,dict),'Expected observed editor field map');a=p['editor_fields'];missing=sorted(set(a)-set(o));extra=sorted(set(o)-set(a));changed=sorted(k for k in set(a)&set(o) if a[k]!=o[k]);return report(same=not(missing or extra or changed),content_ready=p['content_ready'] and not(missing or extra or changed),content_blockers=p['content_blockers']+(['editor_field_mismatch'] if missing or extra or changed else []),unmapped_legacy_fields=p['unmapped_legacy_fields'],unmapped_model_fields=p['unmapped_model_fields'],missing_fields=missing,unexpected_fields=extra,changed_fields=changed,source_sha256=p['source_sha256'],scope='Compare manually captured normalized field map, not raw native export; same describes only the mapped fields, not complete content conservation; extra fields require review')

def audit_chat_settings(q):
    mapping(q,{'auto_memory','custom_main_prompt','difficulty','story_drive','response_length','manual_summary','memory_snippet'},{'auto_memory','difficulty','story_drive'});require(type(q['auto_memory']) is bool,'Expected boolean auto_memory');require(q['difficulty'] in ('Forgiving','Fair','Harsh','Nightmare'),'Unknown documented difficulty');require(q['story_drive'] in ('You lead','Living world'),'Unknown documented story drive');w=[]
    if 'response_length' in q:require(q['response_length'] in ('Short','Medium','Long','Novel'),'Unknown documented writing style length')
    if 'custom_main_prompt' in q:
        p=text(q['custom_main_prompt'],'custom_main_prompt',True)
        if q['auto_memory'] and '{{summary}}' not in p:w.append('cam_summary_macro_missing')
        if not q['auto_memory'] and isinstance(q.get('manual_summary'),str) and q['manual_summary'].strip() and '{{summary}}' not in p:w.append('manual_summary_macro_missing')
        if p.count('{{summary}}')>1:w.append('summary_macro_repeated')
    for k in ('manual_summary','memory_snippet'):
        if k in q:text(q[k],k,True)
    if q['auto_memory'] and q.get('manual_summary','').strip():w.append('manual_summary_inactive_during_cam')
    return report(warnings=w,review_required=['Check native prompt preview and summary inclusion','Difficulty and story drive guide model behavior; no deterministic success rate','Review memory after edited or deleted messages'],scope='Local chat setting review, not a native preset')
