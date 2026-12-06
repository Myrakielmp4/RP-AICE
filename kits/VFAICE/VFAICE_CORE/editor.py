"""Offline audit of VFAICE editor plans, never a native vFlip importer."""
import re
from .persona_fields import PERSONA_CAPS, PERSONA_PRONOUNS, PERSONA_LABELS
from .narrative_semantics import detect_player_agency
SCHEMA='vfaice.editor-plan/v1'
ADV=('appearance','background','psychology','behavior','relationships','voice','ai_guidance','sexuality','intimacy')
TEXT={
 'character':('name','chat_name','gender','bio','chat_style','personality','scenario','system_override','post_history_instructions','character_note','example_dialogue','content_rating','visibility','soundcloud_url','voice_description','chat_background',*ADV),
 'persona':(*PERSONA_LABELS,'description'),
 'world':('name','description','story','premise','setting','group_scenario','user_role','cover','soundcloud_url','content_rating','navigation'),
 'lorebook':('name','description','write'),
 'script':('name','source','active'),
 'post':('name','body'),
}
ARRAY={'character':('tags','first_messages','lorebook_refs','gallery','story_visuals'),'persona':('character_refs','lorebook_refs'), 'world':('characters','rooms','lorebook_refs','tags','chapters','endings','initial_cast','story_visuals'),'lorebook':('script_refs',),'script':('trigger_keys',),'post':('tags',)}
EXTRA={'persona':('use_in_chats',),'character':('age','control','visitor_persona_locked','automatic_controls','story_director','bio_image_spacing'),'script':('priority','probability','min_messages','reveal_at_closeness'),'world':('visitor_persona_locked','animate_locations','cast_settings')}
LIMITS={'character':{'name':60,'chat_name':40,'bio':20000,'personality':140000,'scenario':40000,'system_override':20000,'post_history_instructions':8000,'character_note':4000,**dict.fromkeys(ADV,16000)},'persona':PERSONA_CAPS}
OPTIONS={'player_agency':('strict','guided'),'initiative':('low','balanced','high'),'reply_size':('short','medium','long')}

def issue(code,path,severity='warning',message=''):
    return dict(code=code,path=path,severity=severity,message=message)
def report(findings):
    return {'status':'blocked' if any(x['severity']=='blocking' for x in findings) else 'reviewable','native_validated':False,'scope':'offline editor-plan checks; not native import validation','findings':findings}
def audit(data):
    f=[]
    def add(c,p,s='warning',m=''): f.append(issue(c,p,s,m))
    if not isinstance(data,dict) or data.get('schema')!=SCHEMA:
        return report([issue('schema','schema','blocking','Expected internal editor plan; foreign formats go to Bridge.')])
    k=data.get('kind'); d=data.get('fields')
    if not isinstance(k,str) or k not in TEXT: return report([issue('kind','kind','blocking')])
    if not isinstance(d,dict): return report([issue('fields','fields','blocking')])
    if not isinstance(d.get('name'),str) or not d['name'].strip(): add('name','fields.name','blocking','Nonempty working label required.')
    known=set(TEXT[k]+ARRAY[k]+EXTRA.get(k,()))
    for key,v in d.items():
        p='fields.'+str(key)
        if key not in known: add('unknown_field',p,m='Preserve source; inspect target editor before mapping.')
        elif key in TEXT[k]:
            if not isinstance(v,str): add('type',p,'blocking','Expected text.')
            elif key in LIMITS.get(k,{}) and len(v.encode('utf-16-le',errors='surrogatepass'))//2>LIMITS[k][key]: add('historical_limit',p,m='Exceeds source-reported editor limit; confirm counting method.')
        elif key in ARRAY[k]:
            if k=='world' and key=='story_visuals' and isinstance(v,str):add('legacy_world_visuals',p,m='Legacy design notes; retain and count actual visual entries separately.')
            elif not isinstance(v,list): add('type',p,'blocking','Expected list.')
            elif key not in ('rooms','first_messages','story_visuals','chapters','endings') and any(not isinstance(x,str) or not x.strip() for x in v): add('type',p,'blocking','Expected nonempty text items.')
            elif k=='character' and key in ('tags','gallery','story_visuals') and len(v)>{'tags':80,'gallery':8,'story_visuals':50}[key]: add('historical_limit',p,m='Exceeds current reported editor count.')
    if k=='persona':
        if isinstance(d.get('pronouns'),str) and d['pronouns'] not in PERSONA_PRONOUNS:add('persona_pronouns','fields.pronouns',m='Not an option in the captured editor; retain the identity and verify manually.')
        if 'use_in_chats' in d and type(d['use_in_chats']) is not bool:add('type','fields.use_in_chats','blocking','Expected boolean for manual editor handoff.')
    if k=='character':
        if 'age' in d:
            a=d['age']
            if type(a) is not int: add('type','fields.age','blocking')
            elif a<18: add('age_minimum','fields.age','blocking','Character editor requires 18+; upper limit not reported.')
        if isinstance(d.get('gender'),str) and d['gender'] not in ('female','male','nonbinary'): add('historical_option','fields.gender')
        if 'control' in d:
            c=d['control']
            if not isinstance(c,dict): add('type','fields.control','blocking')
            else:
                for key,v in c.items():
                    if key not in OPTIONS: add('unknown_field','fields.control.'+str(key))
                    elif not isinstance(v,str) or v not in OPTIONS[key]: add('historical_option','fields.control.'+key)
        for key in ('visitor_persona_locked','automatic_controls'):
            if key in d and type(d[key]) is not bool:add('type','fields.'+key,'blocking')
        for key,allowed in {'visibility':('public','private'),'content_rating':('limited','limitless')}.items():
            if key in d and d[key] not in allowed:add('historical_option','fields.'+key,m='Unexpected editor option.')
        if 'bio_image_spacing' in d and (type(d['bio_image_spacing']) is not int or d['bio_image_spacing']<0):add('type','fields.bio_image_spacing','blocking','Expected nonnegative integer; upper bound unknown.')
        if 'story_director' in d and not isinstance(d['story_director'],dict):add('type','fields.story_director','blocking','Expected internal design object, not native payload.')
        if isinstance(d.get('story_visuals'),list):
            for i,v in enumerate(d['story_visuals']):
                if not isinstance(v,dict):add('type',f'fields.story_visuals.{i}','blocking')
        if isinstance(d.get('first_messages'),list):
            for i,t in enumerate(d['first_messages']):
                p=f'fields.first_messages.{i}'
                if isinstance(t,str): parts=[(p,t,80000)]
                elif isinstance(t,dict):
                    parts=[(p+'.text',t.get('text'),80000),(p+'.setup',t.get('setup',''),4000)]
                    for extra in sorted(set(t)-{'text','setup'}):
                        add('unknown_field',p+'.'+extra,m='Preserve source opening metadata; verify current editor mapping.')
                else:add('type',p,'blocking');continue
                for path,value,cap in parts:
                    if not isinstance(value,str):add('type',path,'blocking');continue
                    if len(value.encode('utf-16-le',errors='surrogatepass'))//2>cap:add('historical_limit',path,m='Opening text limit currently reported; setup cap historical.')
                    for hit in detect_player_agency(value,'first_message'):
                        add('agency',path,m=hit.get('message','Review player agency.'))
    if k=='lorebook' and isinstance(d.get('write'),str) and re.search(r'(?im)^\s*```(?:js|javascript|ts|typescript)\b|\bfunction\s+run\s*\(',d['write']):
        add('write_code','fields.write','blocking','Write is semantic lore, not a script execution surface; inspect current editor.')
    if k=='script':
        add('script_contract_unverified','fields.source',m='No current runtime contract or execution test; no deploy-ready claim.')
        if not isinstance(d.get('source'),str) or not d['source'].strip(): add('source','fields.source','blocking')
        if 'active' in d and isinstance(d['active'],str) and d['active'] not in ('always','keyword'): add('historical_option','fields.active')
        if d.get('active')=='keyword' and not (isinstance(d.get('trigger_keys'),list) and any(isinstance(x,str) and x.strip() for x in d['trigger_keys'])): add('trigger_keys','fields.trigger_keys','blocking')
        for key,(lo,hi) in {'priority':(1,5),'probability':(0,100),'min_messages':(0,100000)}.items():
            if key in d:
                v=d[key]
                if type(v) is not int: add('type','fields.'+key,'blocking')
                elif not lo<=v<=hi: add('historical_limit','fields.'+key)
        if 'reveal_at_closeness' in d: add('unverified_scale','fields.reveal_at_closeness',m='Verify scale and semantics in editor.')
    if k=='world':
        for key,cap in {'tags':80,'rooms':6,'characters':12,'story_visuals':100}.items():
            v=d.get(key)
            if isinstance(v,list) and len(v)>cap:add('historical_limit','fields.'+key,m=f'Exceeds current reported editor count {cap}.')
        for key in ('animate_locations','visitor_persona_locked'):
            if key in d and type(d[key]) is not bool:add('type','fields.'+key,'blocking')
        if 'cast_settings' in d and not isinstance(d['cast_settings'],dict):add('type','fields.cast_settings','blocking')
        if 'navigation' in d and d['navigation'] not in ('free_exploration','story_unlock'):add('historical_option','fields.navigation',m='Expected internal editor-plan mode, not a native enum.')
        if 'content_rating' in d and d['content_rating'] not in ('limited','limitless'):add('historical_option','fields.content_rating')
        chapter_count=0
        for key in ('chapters','endings','story_visuals'):
            if isinstance(d.get(key),list):
                if key!='story_visuals':chapter_count+=len(d[key])
                for i,v in enumerate(d[key]):
                    if not isinstance(v,dict):add('type',f'fields.{key}.{i}','blocking','Expected internal design object.')
        if chapter_count>40:add('historical_limit','fields.chapters',m='Combined chapter and ending count exceeds current editor maximum 40.')
        if isinstance(d.get('characters'),list) and len(d['characters'])<2:add('publication_cast_count','fields.characters',m='Current editor reports 2–12 characters; incomplete draft allowed.')
    if k=='world' and isinstance(d.get('rooms'),list):
        seen=set()
        for i,r in enumerate(d['rooms']):
            p=f'fields.rooms.{i}'
            if not isinstance(r,dict) or not isinstance(r.get('name'),str) or not r['name'].strip(): add('room_name',p,'blocking');continue
            key=r['name'].strip().casefold()
            if key in seen:add('duplicate_room',p,m='Check distinct room identity; same names may be deliberate.')
            seen.add(key)
    return report(f)

def inspect_bundle(rows):
    if not isinstance(rows,list): return report([issue('bundle','rows','blocking')])
    f=[];ids=set();deps=[]
    for i,r in enumerate(rows):
        p=f'rows.{i}'
        if not isinstance(r,dict) or not isinstance(r.get('id'),str) or not r['id'].strip(): f.append(issue('id',p,'blocking'));continue
        ident=r['id']
        if ident in ids:f.append(issue('duplicate_id',p,'blocking'))
        ids.add(ident)
        for hit in audit(r.get('plan'))['findings']:f.append({**hit,'path':p+'.plan.'+hit['path']})
        req=r.get('requires',[])
        if not isinstance(req,list) or any(not isinstance(x,str) or not x.strip() for x in req): f.append(issue('requires',p,'blocking'));continue
        deps.extend((p,x) for x in req)
    for p,x in deps:
        if x not in ids:f.append(issue('missing_dependency',p,'blocking','Declared local dependency not supplied.'))
    return report(f)
