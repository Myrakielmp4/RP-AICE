"""Observed Saucepan backups: validation is local and deliberately bounded."""
import json,re,math
from uuid import UUID
from collections import Counter
from .narrative_semantics import audit_bot_fields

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
    def finite_float(x):
        v=float(x)
        if not math.isfinite(v):raise ValueError("Nonfinite JSON number: "+x)
        return v
    return json.loads(text,object_pairs_hook=pairs,parse_constant=invalid,parse_float=finite_float)

def finite_number(value):
    if type(value) not in (int,float):return False
    try:return math.isfinite(value)
    except OverflowError:return False

def kind(d):
    if not isinstance(d,dict):return 'unknown'
    if 'definition' in d and ('name' in d or 'description' in d):return 'playbook'
    if {'variables','rules'}<=d.keys() and ('starting_context' in d or 'starting_scenarios' in d):return 'playbook_definition'
    if 'card' in d or ('starting_scenarios' in d and 'display_name' in d):return 'companion'
    if 'content' in d and 'name' in d:return 'lorebook'
    if 'companions' in d and 'lorebook_display' in d:return 'collection'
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
    if k in ('playbook','playbook_definition'):
        from .playbook import audit_playbook
        return audit_playbook(d,k)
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
    if k=='unknown':add('UNKNOWN_FORMAT','$','Not a recognized companion, lorebook, collection or playbook shape');return report(k,findings,unknown,{})
    for key in ('name','access_level'):
        if field(d,key,str) and not d[key].strip():add('EMPTY_FIELD',key,'Required nonblank field')
    if isinstance(d.get('access_level'),str) and d['access_level'] not in ACCESS:add('UNKNOWN_ACCESS','access_level','Check current editor value','warning')
    if 'id' in d and not is_uuid(d['id']):add('ID_UNRESOLVED','id','Use a verified backup ID; creation/restore identity not certified','warning')
    tags(d)
    metrics={}
    if k=='companion':
        if not finite_number(d.get('temperature_offset_percentage')):
            add('FIELD_TYPE','temperature_offset_percentage','Expected finite number (required by native import)')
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
        from .diagnostics import companion_diagnostics
        diagnostic=companion_diagnostics(d);metrics.update(diagnostic['metrics']);findings.extend(diagnostic['findings'])
        unknown.append('Companion tag inventory is a supplied validator snapshot; cap, fandom tags and future changes unverified')
        for f in audit_bot_fields(d):
            f['confidence']='heuristic';f['candidate_severity']=f['severity'];f['severity']='warning'
            f.setdefault('location',f.get('source_field','text')+':'+str(f.get('source_line',f.get('line',1))));findings.append(f)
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
                    ident=e['id'].lower() if is_uuid(e['id']) else e['id']
                    if ident in seen:add('DUPLICATE_CHAPTER_ID',loc+'id','Duplicate chapter ID')
                    seen.add(ident)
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
    else:
        for key in ('companions','lorebooks'):
            if field(d,key,list):
                for i,x in enumerate(d[key]):
                    if not is_uuid(x):add('UNRESOLVED_LINK',f'{key}[{i}]','Expected real UUID','warning')
        if field(d,'lorebook_display',str) and d['lorebook_display'] not in {'companion_lorebooks','custom_lorebooks','none'}:add('UNKNOWN_DISPLAY','lorebook_display','Check current enum','warning')
        unknown.append('Collection contract partial; verify all remote links and create manually in editor; no native import')
    return report(k,findings,unknown,metrics)

def split_chunks(s):
    # Approximation to announced chapter/blank-line/divider splitting, not semantic retrieval.
    s=s.replace('\r\n','\n').replace('\r','\n')
    return [x.strip() for x in re.split(r'\n[ \t]*\n|(?m:^\s*---\s*$)',s) if x.strip()]

def report(k,findings,unknown,metrics):
    return dict(kind=k,structure_ok=not any(f['severity']=='blocking' for f in findings),findings=findings,unknown=list(dict.fromkeys(unknown)),metrics=metrics,native_verified=False,scope='Local observed-shape checks; not import or moderation approval')

def overlap(resources):
    """Exact repeated blocks, candidates only. No inference of semantic equivalence."""
    if not isinstance(resources,dict):raise ValueError('Expected named resource mapping')
    blocks={}
    for name,d in resources.items():
        if kind(d)=='companion': texts=[(k,d[k]) for k in ('card','advanced_prompt','formatting_instructions') if isinstance(d.get(k),str)]
        elif kind(d)=='lorebook' and isinstance(d.get('content'),list): texts=[(f'content[{i}]',c['text']) for i,c in enumerate(d['content']) if isinstance(c,dict) and isinstance(c.get('text'),str)]
        else:continue
        for loc,t in texts:
            for b in split_chunks(t):
                norm=' '.join(b.casefold().split())
                if len(norm)>=60:blocks.setdefault(norm,[]).append([name,loc])
    return [{'text':k,'locations':v} for k,v in blocks.items() if len({x[0] for x in v})>1]
