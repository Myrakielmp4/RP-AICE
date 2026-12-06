"""Bounded reviewed Tavern V2 / Saucepan Companion -> vFlip Character candidate.
No runtime or live import claim. Source content is data, never executed.
"""
from copy import deepcopy
from .reverse import digest
from .import_formats import inspect_external

# Observed vFlip Character v1 fields; intentionally omit links, media and runtime
# controls requiring a separate native authoring review. Caps are conservative
# captured/reported editor thresholds, not a server contract.
CAPS = {'name':60,'chatName':40,'bio':20000,'personality':140000,
        'scenario':40000,'greeting':80000,'greetingSetup':4000,
        'systemPrompt':20000,'postHistoryInstructions':8000}
SECTIONS = frozenset(('appearance','background','psychology','behavior','relationships','voice','guidance','sexuality','intimacy'))
EXTRA = frozenset(('definitionSections','firstMessages','exampleDialogue','tags','age','gender','contentRating','visibility'))

def _text(obj,key,required=False):
    value=obj.get(key,'')
    if not isinstance(value,str) or (required and not value.strip()):
        raise ValueError('Expected '+('nonblank ' if required else '')+'text: '+key)
    return value

def _ptr(s):return str(s).replace('~','~0').replace('/','~1')

def plan_vflip(source):
    if not isinstance(source,dict):raise ValueError('Expected source object')
    draft=dict(name='',chatName='',bio='',personality='',definitionSections={},scenario='',greeting='',greetingSetup='',firstMessages=[],exampleDialogue='',tags=[],systemPrompt='',postHistoryInstructions='',visibility='private')
    mapping=[]; review=[]
    def map_(s,t):mapping.append({'source':s,'target':t})
    def note(s,reason):review.append({'path':s,'reason':reason})
    def openers(first,alts):
        if not isinstance(alts,list) or any(not isinstance(x,str) or not x.strip() for x in alts):raise ValueError('Malformed alternate openings')
        if not isinstance(first,str) or not first.strip():raise ValueError('Primary opening required')
        draft['greeting']=first;draft['firstMessages']=[{'text':x,'setup':''} for x in alts]
    if source.get('spec') in ('chara_card_v2','chara_card_v3'):
        if source.get('spec')=='chara_card_v3':
            from .lore_profiles import validate_embedded_card
            validate_embedded_card(source,'ccv3-embedded')
        else:
            info=inspect_external(source)
            if not info['shape_ok'] or source.get('spec_version')!='2.0':raise ValueError('Expected supported Tavern V2 shape/version')
        s=source['data']; kind=source['spec']; prefix='/data/'
        draft['name']=draft['chatName']=_text(s,'name',True);map_(prefix+'name','name/chatName')
        blocks=[(title,_text(s,k)) for k,title in [('description','Identity'),('personality','Personality')]]
        draft['personality']='\n\n'.join('# '+title+'\n'+t for title,t in blocks if t.strip())
        for k in ('description','personality'):map_(prefix+k,'personality (editorial allocation required)')
        for k,target in [('scenario','scenario'),('mes_example','exampleDialogue')]:draft[target]=_text(s,k);map_(prefix+k,target)
        openers(_text(s,'first_mes',True),s.get('alternate_greetings',[]));map_(prefix+'first_mes','greeting');map_(prefix+'alternate_greetings','firstMessages')
        used={'name','description','personality','scenario','mes_example','first_mes','alternate_greetings'}
        for k in source:
            if k not in ('spec','spec_version','data'):note('/'+_ptr(k),'Unmapped envelope field; preserve source and resolve manually')
    elif not any(k in source for k in ('spec','schema')) and {'card','display_name','starting_scenarios'}<=source.keys():
        s=source;kind='saucepan_companion';prefix='/'
        for k,target in [('display_name','name'),('name','chatName'),('card','personality'),('full_description','bio'),('example_dialogue','exampleDialogue')]:
            draft[target]=_text(s,k,k in ('display_name','name','card'));map_(prefix+k,target)
        starts=s['starting_scenarios']
        if not isinstance(starts,list) or not starts or any(not isinstance(x,dict) for x in starts):raise ValueError('At least one valid starting scenario required')
        msgs=[_text(x,'message',True) for x in starts];openers(msgs[0],msgs[1:]);used={'display_name','name','card','full_description','example_dialogue','starting_scenarios'}
        for i,row in enumerate(starts):
            map_(f'/starting_scenarios/{i}/message','greeting' if i==0 else f'firstMessages/{i-1}/text')
            for k in row:
                if k!='message':note(f'/starting_scenarios/{i}/'+_ptr(k),'Starter-specific title, portrait or metadata needs editorial reconciliation')
    else:raise ValueError('Supported vFlip target sources: Tavern V2/V3 or Saucepan Companion')
    for k in s:
        if k not in used:note(prefix+_ptr(k),'Unmapped source field; review privacy, classification, prompts, links, tags or mechanics; do not copy automatically')
    note('@identity','Redistribute model-facing identity into native fields; review continuity and source meaning')
    note('@public_profile','Review public bio, tags, content warnings, adult age and gender explicitly; no inferred classification')
    note('@openings','Review all opening variants and their private setup; preserve player agency')
    return {'schema':'rp-aice-bridge.vflip-character-plan/v1','source_kind':kind,'source_sha256':digest(source),'draft':draft,'mapping':mapping,'review':review,'native_verified':False,'status':'editorial_review_required'}

def build_vflip(request):
    errors=[]
    def fail(msg):errors.append(msg)
    def result(payload=None):return {'ready':not errors,'payload':payload if not errors else None,'errors':errors,'native_verified':False,'scope':'Reviewed, bounded native-shaped Character candidate; not import or runtime certification'}
    if not isinstance(request,dict):fail('Expected request object');return result()
    if request.get('reviewed') is not True or request.get('classification_reviewed') is not True:fail('Explicit editorial and classification review required')
    try:plan=plan_vflip(request.get('source'))
    except (ValueError,TypeError) as e:fail(str(e));return result()
    if request.get('source_sha256')!=plan['source_sha256']:fail('Source fingerprint mismatch')
    resolutions=request.get('resolutions');expected={x['path'] for x in plan['review']}
    if not isinstance(resolutions,dict) or set(resolutions)!=expected or any(not isinstance(v,str) or not v.strip() for v in resolutions.values()):fail('Every review path requires an explicit resolution; no unrecognized paths')
    a=request.get('avatar')
    if not isinstance(a,dict):fail('Expected reviewed avatar object');return result()
    if set(a)-set(CAPS)-EXTRA:fail('Unsupported target fields; configure media, links and runtime separately in VFAICE')
    def valid_text(v,path,cap=None,required=False):
        if not isinstance(v,str) or (required and not v.strip()):fail(path+' must be '+('nonblank ' if required else '')+'text');return
        try:n=len(v.encode('utf-16-le'))//2
        except UnicodeEncodeError:fail(path+' contains malformed Unicode');return
        if cap is not None and n>cap:fail(path+' exceeds conservative editor threshold; no truncation')
    for k,cap in CAPS.items():valid_text(a.get(k),k,cap,k in ('name','chatName','personality','greeting'))
    valid_text(a.get('exampleDialogue'),'exampleDialogue')
    rating=a.get('contentRating');age=a.get('age')
    if rating not in ('limited','limitless'):fail('Explicit limited or limitless rating required')
    if not isinstance(age,str) or not age.isascii() or not age.isdecimal() or len(age.lstrip('0'))<2 or (len(age.lstrip('0'))==2 and age.lstrip('0')<'18'):fail('Explicit adult age as decimal string required for this bounded adapter')
    if a.get('gender') not in ('male','female','non-binary'):fail('Explicit observed gender option required')
    if a.get('visibility')!='private':fail('New candidates must be private')
    sections=a.get('definitionSections')
    if not isinstance(sections,dict) or set(sections)-SECTIONS:fail('Invalid native definition sections')
    else:
        for k,v in sections.items():
            valid_text(v,'definitionSections.'+k,16000)
            if rating=='limited' and k in ('sexuality','intimacy'):fail('Limited candidate must omit these sections; reconcile source explicitly')
    tags=a.get('tags')
    if not isinstance(tags,list) or len(tags)>80 or any(not isinstance(x,str) or not x.strip() for x in tags):fail('Expected at most 80 nonblank string tags')
    alts=a.get('firstMessages')
    if not isinstance(alts,list) or len(alts)!=len(plan['draft']['firstMessages']):fail('Preserve the number of source alternate openings')
    else:
        for i,row in enumerate(alts):
            if not isinstance(row,dict) or set(row)!={'text','setup'}:fail(f'firstMessages[{i}] must contain text and setup');continue
            valid_text(row['text'],f'firstMessages[{i}].text',80000,True);valid_text(row['setup'],f'firstMessages[{i}].setup',4000)
    return result({'schema':'vflip_character_v1','schema_version':1,'avatar':deepcopy(a)})
