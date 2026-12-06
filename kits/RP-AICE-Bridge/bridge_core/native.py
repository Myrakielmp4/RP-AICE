"""Observed Saucepan backups: validation is local and deliberately bounded."""
import json,re,math
from uuid import UUID
from collections import Counter

ACCESS={'public','unlisted','private','development'}
COMPANION_TEXT=('name','display_name','short_description','full_description','card','example_dialogue','advanced_prompt','formatting_instructions')

def strict_load(text):
    def pairs(items):
        d={}
        for k,v in items:
            if k in d: raise ValueError('Duplicate JSON key: '+k)
            d[k]=v
        return d
    def invalid(x): raise ValueError('Nonstandard JSON constant: '+x)
    def finite(x):
        n=float(x)
        if not math.isfinite(n):raise ValueError("Nonfinite JSON number: "+x)
        return n
    return json.loads(text,object_pairs_hook=pairs,parse_constant=invalid,parse_float=finite)

def kind(d):
    if not isinstance(d,dict):return 'unknown'
    if 'card' in d or ('starting_scenarios' in d and 'display_name' in d):return 'companion'
    if 'content' in d and 'name' in d:return 'lorebook'
    return 'unknown'

def is_uuid(x):
    if not isinstance(x,str):return False
    try:return str(UUID(x))==x.lower()
    except ValueError:return False

def audit(d, tag_inventory=None):
    if tag_inventory is not None and (not isinstance(tag_inventory,list) or any(not isinstance(t,str) or not t.strip() for t in tag_inventory)):
        raise ValueError('Tag inventory must be a list of nonblank strings')
    k=kind(d)
    if k=='companion' and tag_inventory is None:
        from .tag_inventory import COMPANION_TAGS
        tag_inventory=list(COMPANION_TAGS)
    findings=[]; unknown=[]
    def add(code,where,msg,level='blocking'):
        findings.append(dict(rule=code,location=where,message=msg,severity=level,confidence='mechanical' if level=='blocking' else 'review'))
    def field(obj,key,typ,where='',required=True):
        if key not in obj and not required:return False
        if type(obj.get(key)) is not typ:
            add('FIELD_TYPE',where+key,f'Expected {typ.__name__}');return False
        return True
    def tags(obj):
        for key in ('tags','fandom_tags'):
            if field(obj,key,list,required=(key=='tags' and k!='collection')):
                vals=obj[key]; valid=[x for x in vals if isinstance(x,str) and x.strip()]
                if len(valid)!=len(vals):add('TAG_TYPE',key,'Expected nonblank string slugs')
                if len(set(valid))!=len(valid):add('TAG_DUPLICATE',key,'Duplicate tags','warning')
                if key=='tags':
                    if tag_inventory is None:unknown.append('Tag enum for this resource and tag cap not verified')
                    else:
                        for i,t in enumerate(vals):
                            if isinstance(t,str) and t.strip() and t not in tag_inventory:add('TAG_NOT_IN_SUPPLIED_ENUM',f'{key}[{i}]',t)
    if k=='unknown':add('UNKNOWN_FORMAT','$','Not a recognized companion or lorebook shape');return report(k,findings,unknown,{})
    for key in ('name','access_level'):
        if field(d,key,str) and not d[key].strip():add('EMPTY_FIELD',key,'Required nonblank field')
    if isinstance(d.get('access_level'),str) and d['access_level'] not in ACCESS:add('UNKNOWN_ACCESS','access_level','Check current editor value','warning')
    if 'id' in d and not is_uuid(d['id']):add('ID_UNRESOLVED','id','Use a verified backup ID; creation/restore identity not certified','warning')
    tags(d)
    metrics={}
    if k=='companion':
        for key in COMPANION_TEXT:
            if field(d,key,str,required=key in ('name','display_name','short_description','full_description','card')):metrics[key+'_chars']=len(d[key])
        if isinstance(d.get('card'),str) and not d['card'].strip():add('EMPTY_CORE','card','Companion core is empty')
        for key in ('sus','very_sus','locked_starting_message','open_definition'):
            field(d,key,bool,required=key in ('sus','very_sus'))
        if field(d,'starting_scenarios',list):
            metrics['openers']=len(d['starting_scenarios'])
            if not d['starting_scenarios']:add('EMPTY_OPENERS','starting_scenarios','No authored starting scenario; verify intended behavior','warning')
            for i,e in enumerate(d['starting_scenarios']):
                loc=f'starting_scenarios[{i}].'
                if not isinstance(e,dict):add('STARTER_SHAPE',loc,'Expected object');continue
                field(e,'title',str,loc)
                if field(e,'message',str,loc) and not e['message'].strip():add('EMPTY_OPENER',loc+'message','Empty opener')
                if e.get('portrait_id') is not None and not is_uuid(e['portrait_id']):add('PORTRAIT_REF',loc+'portrait_id','Unresolved portrait reference','warning')
        if not isinstance(d.get('image'),dict) or not is_uuid(d['image'].get('id')):unknown.append('Remote companion image reference unresolved; use uploaded image and real ID')
        from .import_formats import companion_diagnostics
        diagnostic=companion_diagnostics(d);metrics.update(diagnostic['metrics']);findings.extend(diagnostic['findings'])
        unknown.append('Companion tag inventory is a supplied validator snapshot; cap, fandom tags and future changes unverified')
        unknown.extend(['Review adult depiction, public warnings, visibility, provider policy and player agency semantically','Native restore and field limits not verified'])
    elif k=='lorebook':
        field(d,'short_description',str)
        field(d,'nsfw',bool);field(d,'very_nsfw',bool)
        if field(d,'image_id',str) and not is_uuid(d['image_id']):unknown.append('Remote lorebook image reference unresolved')
        if field(d,'content',list):
            metrics['chapters']=len(d['content']); seen=set(); titles=Counter();chunks=0;chars=0
            for i,e in enumerate(d['content']):
                loc=f'content[{i}].'
                if not isinstance(e,dict):add('CHAPTER_SHAPE',loc,'Expected object');continue
                if field(e,'id',str,loc):
                    if e['id'] in seen:add('DUPLICATE_CHAPTER_ID',loc+'id','Duplicate chapter ID')
                    seen.add(e['id'])
                    if not is_uuid(e['id']):add('CHAPTER_ID',loc+'id','UUID shape expected from samples','warning')
                if field(e,'title',str,loc):
                    titles[e['title'].strip().casefold()]+=1
                    if not e['title'].strip():add('EMPTY_TITLE',loc+'title','Empty chapter title','warning')
                if field(e,'text',str,loc):
                    v=e['text'];chars+=len(v);chunks+=len(split_chunks(v))
                    if not v.strip():add('EMPTY_CHAPTER',loc+'text','Empty chapter','warning')
            for t,n in titles.items():
                if n>1:add('DUPLICATE_TITLE','content',f'{t}: {n} chapters','warning')
            metrics.update(chunks_estimate=chunks,stored_text_chars=chars)
        unknown.append('Semantic retrieval, current chunking and context cap not tested natively')
    return report(k,findings,unknown,metrics)

def split_chunks(s):
    # Approximation to announced chapter/blank-line/divider splitting, not semantic retrieval.
    return [x.strip() for x in re.split(r'\n[ \t]*\n|(?m:^\s*---\s*$)',s) if x.strip()]

def report(k,findings,unknown,metrics):
    return dict(kind=k,structure_ok=not any(f['severity']=='blocking' for f in findings),findings=findings,unknown=list(dict.fromkeys(unknown)),metrics=metrics,native_verified=False,scope='Local observed-shape checks; not import or moderation approval')
