"""Local editorial plans and deterministic pin tests, not Talemate save files.
No AI calls, native mutations, or executable node modules. See references/SCENE_MODEL.md.
"""
from copy import deepcopy
import hashlib, json, math, operator, re
from native import validate, create

MAX_BYTES=8*1024*1024
MAX_ITEMS=4096
BINARY={'==','!=','>','<','>=','<=','in','not_in'}
UNARY={'is_true','is_false','is_null','is_not_null'}
AI_OPTIONS=('determine_content_context','generate_description','extract_attributes','generate_dialogue_instructions','generate_example_dialogue','generate_story_intent','generate_episode_titles')

def bounded(obj):
    try:
        raw=json.dumps(obj,ensure_ascii=False,allow_nan=False,sort_keys=True,separators=(',',':')).encode('utf-8')
    except (TypeError,UnicodeError,RecursionError) as e:raise ValueError('Invalid JSON') from e
    if len(raw)>MAX_BYTES:raise ValueError('Local input exceeds 8 MiB')
    return raw

def digest(obj):return hashlib.sha256(bounded(obj)).hexdigest()
def fields(obj, required, optional=()):
    if not isinstance(obj,dict) or not set(required)<=set(obj) or set(obj)-set(required)-set(optional):raise ValueError('Unexpected or missing fields: '+str(required))
def text(v):
    if not isinstance(v,str) or not v.strip():raise ValueError('Expected nonblank text')
    return v

def flag(v):
    if type(v) is not bool:raise ValueError('Expected boolean')
    return v

def integer(v):
    if type(v) is not int or v<0:raise ValueError('Expected nonnegative integer')
    return v

def items(v):
    if not isinstance(v,list) or len(v)>MAX_ITEMS:raise ValueError('Expected bounded list')
    return v

def unique(v):
    a=[text(x) for x in items(v)]
    if len(set(a))!=len(a):raise ValueError('Duplicate values')
    return a

def book_entries(book):
    # Metadata is copied as inert evidence, not interpreted as instructions.
    fields(book,('entries','extensions'),('name','description','scan_depth','token_budget','recursive_scanning'))
    if not isinstance(book['extensions'],dict):raise ValueError('Expected book extensions object')
    for key in ('name','description'):
        if key in book and not isinstance(book[key],str):raise ValueError('Invalid book text')
    for key in ('scan_depth','token_budget'):
        if key in book:integer(book[key])
    if 'recursive_scanning' in book:flag(book['recursive_scanning'])
    entries=items(book['entries'])
    for e in entries:
        fields(e,('keys','content','extensions','enabled','insertion_order'),('case_sensitive','name','priority','id','comment','selective','secondary_keys','constant','position'))
        text(e['content']);flag(e['enabled']);integer(e['insertion_order'])
        if not isinstance(e['extensions'],dict):raise ValueError('Expected entry extensions object')
        for k in ('keys','secondary_keys'):
            if k in e:unique(e[k])
        for k in ('case_sensitive','selective','constant'):
            if k in e:flag(e[k])
        for k in ('name','comment'):
            if k in e and not isinstance(e[k],str):raise ValueError('Invalid entry text')
        for k in ('priority','id'):
            if k in e:integer(e[k])
        if 'position' in e and e['position'] not in ('before_char','after_char'):raise ValueError('Unknown position')
    return entries

def plan_import(r):
    bounded(r);fields(r,('card','cast','player','import_alternates','shared','import_book','retain_metadata'),('ai_generation','writing_style','perspectives'))
    original=deepcopy(r['card']);c=deepcopy(original)
    if not isinstance(c,dict) or not isinstance(c.get('data'),dict):raise ValueError('Expected V2 card')
    has_book='character_book' in c['data'];book=c['data'].pop('character_book',None)
    d=validate(c)['data'];entries=book_entries(book) if has_book else []
    cast=unique(r['cast']);names=[x.casefold() for x in cast]
    if len(names)!=len(set(names)):raise ValueError('Cast name collision (case insensitive)')
    p=r['player'];fields(p,('mode','name'),('description','scene'));name=text(p['name']);mode=p['mode']
    if mode not in ('new','detected','existing'):raise ValueError('Invalid player mode')
    if mode=='detected' and name.casefold() not in names:raise ValueError('Player must be selected from cast')
    if mode!='detected' and name.casefold() in names:raise ValueError('Player collides with cast')
    if mode=='existing':text(p.get('scene'))
    elif 'scene' in p:raise ValueError('Source scene only valid for existing player')
    if 'description' in p and not isinstance(p['description'],str):raise ValueError('Invalid player description')
    for k in ('import_alternates','shared','import_book','retain_metadata'):flag(r[k])
    if 'perspectives' in r:flag(r['perspectives'])
    if 'writing_style' in r:text(r['writing_style'])
    ai=dict.fromkeys(AI_OPTIONS,False)
    overrides=r.get('ai_generation',{});fields(overrides,(),AI_OPTIONS)
    for k,v in overrides.items():ai[k]=flag(v)
    warnings=['Character Book activation metadata is inert in Talemate; review eligibility, disabled entries and secrets before import.']
    world=[]
    if r['import_book']:
        for i,e in enumerate(entries):
            world.append({'id':f'book-{i+1}','text':e['content'],'label':e.get('name') or e.get('comment') or f'Entry {i+1}','shared':r['shared'],'pin':False,'metadata':deepcopy({k:v for k,v in e.items() if k!='content'}) if r['retain_metadata'] else {},'review_required':True})
    private={k:deepcopy(d[k]) for k in ('creator_notes','system_prompt','post_history_instructions','creator','character_version','tags','personality','scenario','mes_example')}
    if book is not None:private['character_book']=deepcopy(book)
    private['alternate_greetings']=deepcopy(d['alternate_greetings'])
    if len(cast)>1:warnings.append('Multiple selected actors require independent reviewed descriptions; do not copy the same persona to all actors.')
    if len({x.strip().casefold() for x in [d['first_mes']]+d['alternate_greetings']})<1+len(d['alternate_greetings']):warnings.append('Repeated openings require editorial review.')
    if any(ai.values()):warnings.append('AI-generated import fields require comparison with canon.')
    if any(not e['enabled'] for e in entries):warnings.append('Disabled source book entries may become manual context; review individually before allowing retrieval.')
    openings=[d['first_mes']]+(d['alternate_greetings'] if r['import_alternates'] else [])
    return {'schema':'rp-aice.talemate.import-plan/v1','source_sha256':digest(original),'request_sha256':digest(r),'cast':deepcopy(cast),'player':deepcopy(p),'episodes':[{'id':f'episode-{i+1}','intro':v,'independent':True} for i,v in enumerate(openings)],'description':d['description'],'name':d['name'],'world_entries':world,'shared':r['shared'],'perspectives':r.get('perspectives',False),'writing_style':r.get('writing_style'),'ai_generation':ai,'private_review':private,'warnings':warnings,'native_verified':False,'editorial_only':True}

def condition(c):
    fields(c,('path','op'),('value',));p=text(c['path']);op=c['op']
    if any(not x or x in ('.','..') for x in p.split('/')):raise ValueError('Invalid slash path')
    if op not in BINARY|UNARY or ('value' in c)!=(op in BINARY):raise ValueError('Invalid operator or operand')
    if op in ('>','<','>=','<=') and type(c['value']) not in (int,float):raise ValueError('Ordered comparison requires numeric operand')

def index(values,required,optional=()):
    result={}
    for v in items(values):
        fields(v,required,optional);k=text(v['id'])
        if k in result:raise ValueError('Duplicate id: '+k)
        result[k]=v
    return result

def scene_index(s):
    bounded(s);fields(s,('characters','perspectives','entries','pins','tracked_states'))
    flag(s['perspectives']);chars=index(s['characters'],('id','name','player'));names=[]
    for c in chars.values():names.append(text(c['name']).casefold());flag(c['player'])
    if len(names)!=len(set(names)) or sum(c['player'] for c in chars.values())!=1:raise ValueError('Exactly one player and unique cast names required')
    entries=index(s['entries'],('id','text','known_by','tokens'))
    for e in entries.values():
        text(e['text']);integer(e['tokens'])
        if e['known_by'] is not None and not set(unique(e['known_by']))<=set(chars):raise ValueError('Unknown knowledge audience')
    pins={}
    for p in items(s['pins']):
        fields(p,('entry','mode'),('active','groups','question'))
        e=text(p['entry']);mode=p['mode']
        if e not in entries or e in pins:raise ValueError('Missing or duplicate pin entry: '+e)
        pins[e]=p
        if mode=='manual':fields(p,('entry','mode','active'));flag(p['active'])
        elif mode=='prompt':fields(p,('entry','mode','question'));text(p['question'])
        elif mode=='game':
            fields(p,('entry','mode','groups'))
            if not items(p['groups']):raise ValueError('Empty condition groups')
            for g in p['groups']:
                fields(g,('operator','conditions'))
                if g['operator'] not in ('AND','OR') or not items(g['conditions']):raise ValueError('Invalid condition group')
                for c in g['conditions']:condition(c)
        else:raise ValueError('Invalid pin mode')
    tracked=index(s['tracked_states'],('id','owner','method','tokens','value'))
    for t in tracked.values():
        if t['owner'] is not None and t['owner'] not in chars:raise ValueError('Unknown tracked state owner')
        if t['method'] not in ('passive','sequential','conversation','all'):raise ValueError('Unknown attachment method')
        integer(t['tokens'])
    return chars,entries,pins,tracked

def entry_volume(entries):
    rows=list(entries)
    return {'entries':len(rows),'body_chars':sum(len(e['text']) for e in rows),'body_utf8_bytes':sum(len(e['text'].encode('utf-8')) for e in rows),'declared_tokens':sum(e['tokens'] for e in rows),'unmeasured_tokens':[e['id'] for e in rows if e['tokens']==0]}

def tracked_volume(states):
    rows=list(states)
    return {'entries':len(rows),'declared_tokens':sum(t['tokens'] for t in rows),'unmeasured_tokens':[t['id'] for t in rows if t['tokens']==0]}

def audit_scene(s):
    chars,entries,pins,tracked=scene_index(s);findings=[];exact={};normalized={}
    for k,e in entries.items():
        exact.setdefault(e['text'],[]).append(k)
        normalized.setdefault(' '.join(e['text'].casefold().split()),[]).append(k)
        if e['known_by'] is not None and not s['perspectives']:findings.append({'code':'restricted_without_perspectives','entry':k,'detail':'Local audience policy is not native verification; Standard also has explicit knowledge controls.'})
        if e['tokens']==0:findings.append({'code':'unmeasured_tokens','entry':k})
    def audience_key(k):
        a=entries[k]['known_by']
        return None if a is None else tuple(sorted(a))
    for ids in exact.values():
        if len(ids)>1:findings.append({'code':'duplicate_context','entries':ids,'different_audiences':len({audience_key(k) for k in ids})>1})
    for ids in normalized.values():
        if len({entries[k]['text'] for k in ids})>1:findings.append({'code':'normalized_context_match','entries':ids,'different_audiences':len({audience_key(k) for k in ids})>1})
    for k,p in pins.items():
        if p['mode']=='prompt':findings.append({'code':'ai_condition_requires_observation','entry':k})
    for k,t in tracked.items():
        if t['tokens']==0:findings.append({'code':'unmeasured_tracked_tokens','state':k})
    inventory={'entries':{'stored':entry_volume(entries.values()),'pinned':entry_volume(e for k,e in entries.items() if k in pins),'unpinned':entry_volume(e for k,e in entries.items() if k not in pins)},'tracked_states':{'stored':tracked_volume(tracked.values()),'by_method':{m:tracked_volume(t for t in tracked.values() if t['method']==m) for m in ('passive','sequential','conversation','all')}}}
    return {'schema':'rp-aice.talemate.scene-audit/v1','findings':findings,'context_inventory':inventory,'counts':{'characters':len(chars),'entries':len(entries),'pins':len(pins),'tracked_states':len(tracked)},'native_verified':False,'semantic_review_required':True}

MISSING=object()
def lookup(state,path):
    for part in path.split('/'):
        if not isinstance(state,dict) or part not in state:return MISSING
        state=state[part]
    return state

def equal(a,b):
    if type(a) is bool or type(b) is bool:return type(a) is type(b) and a==b
    if type(a) is not type(b) and not (type(a) in (int,float) and type(b) in (int,float)):return False
    if isinstance(a,list):return len(a)==len(b) and all(equal(x,y) for x,y in zip(a,b))
    if isinstance(a,dict):return set(a)==set(b) and all(equal(a[k],b[k]) for k in a)
    return a==b

def matches(c,state):
    a=lookup(state,c['path']);op=c['op'];b=c.get('value')
    if op=='is_null':return a is MISSING or a is None
    if op=='is_not_null':return a is not MISSING and a is not None
    if op=='is_true':return a is True
    if op=='is_false':return a is False
    if a is MISSING:return False
    if op=='==':return equal(a,b)
    if op=='!=':return not equal(a,b)
    if op in ('>','<','>=','<='):
        if type(a) not in (int,float):return False
        return {'>':operator.gt,'<':operator.lt,'>=':operator.ge,'<=':operator.le}[op](a,b)
    if isinstance(a,str) and isinstance(b,str):found=b in a
    elif isinstance(a,list):found=any(equal(x,b) for x in a)
    elif isinstance(a,dict) and isinstance(b,str):found=b in a
    else:return False
    return found if op=='in' else not found

def evaluate_pins(s,state,audience,prompt_results=None):
    chars,entries,pins,_=scene_index(s);bounded(state)
    if not isinstance(state,dict) or audience not in chars:raise ValueError('Expected game state and known character audience')
    if prompt_results is None:prompt_results={}
    if not isinstance(prompt_results,dict) or any(k not in pins or pins[k]['mode']!='prompt' or type(v) is not bool for k,v in prompt_results.items()):raise ValueError('Unexpected prompt evaluation')
    active=[];unknown=[];excluded=[]
    for k,p in pins.items():
        mode=p['mode']
        if mode=='manual':on=p['active']
        elif mode=='prompt':
            if k not in prompt_results:unknown.append(k);continue
            on=prompt_results[k]
        else:on=any((all if g['operator']=='AND' else any)(matches(c,state) for c in g['conditions']) for g in p['groups'])
        if on:
            allowed=entries[k]['known_by']
            if allowed is not None and audience not in allowed:excluded.append(k)
            else:active.append(k)
    return {'visible_active':active,'unknown':unknown,'excluded_by_audience':excluded,'audience_status':'local_policy' if s['perspectives'] else 'unverified','native_verified':False}

def case_eval(s,c):
    fields(c,('state','audience'),('prompt_results','expected'))
    return evaluate_pins(s,c['state'],c['audience'],c.get('prompt_results'))

def test_pins(s,cases):
    results=[]
    for i,c in enumerate(items(cases)):
        expected=unique(c.get('expected'));actual=case_eval(s,c)
        passed=sorted(expected)==sorted(actual['visible_active']) and not actual['unknown'] and actual['audience_status']!='unverified'
        results.append({'index':i,'expected':expected,'actual':actual,'passed':passed})
    if not results:raise ValueError('At least one test required')
    return {'passed':all(x['passed'] for x in results),'cases':results,'native_verified':False}

def compare_pins(before,after,cases):
    ac,a,ap,at=scene_index(before);bc,b,bp,bt=scene_index(after)
    changed=[]
    for i,c in enumerate(items(cases)):
        x,y=case_eval(before,c),case_eval(after,c)
        if x!=y:changed.append({'index':i,'before':x,'after':y})
    pairs={'characters':(ac,bc),'entries':(a,b),'pins':(ap,bp),'tracked_states':(at,bt)}
    source_changes={name:{'added':sorted(y.keys()-x.keys()),'removed':sorted(x.keys()-y.keys()),'modified':sorted(k for k in x.keys()&y.keys() if not equal(x[k],y[k]))} for name,(x,y) in pairs.items()}
    all_changed={name:sorted(v['added']+v['removed']+v['modified']) for name,v in source_changes.items()}
    return {'changed_characters':all_changed['characters'],'changed_entries':all_changed['entries'],'changed_pins':all_changed['pins'],'changed_tracked_states':all_changed['tracked_states'],'source_changes':source_changes,'source_order_changed':[name for name,(x,y) in pairs.items() if list(x)!=list(y)],'player_changed':next(k for k,c in ac.items() if c['player'])!=next(k for k,c in bc.items() if c['player']),'perspectives_changed':before['perspectives']!=after['perspectives'],'changed_cases':changed,'native_verified':False,'scope':'Local source IDs and explicit case results; reconcile renamed IDs, shared-world links and native save data separately.'}

def context_budget(s,r):
    fields(r,('state','audience','capacity','fixed','response','reserve','task'),('prompt_results',));_,entries,_,tracked=scene_index(s)
    task=r['task']
    if task not in ('dialogue','narration','planning'):raise ValueError('Invalid task')
    for k in ('capacity','fixed','response','reserve'):integer(r[k])
    result=evaluate_pins(s,r['state'],r['audience'],r.get('prompt_results'))
    pins=sum(entries[k]['tokens'] for k in result['visible_active'])
    # Non-dialogue audience access is broader in native engine; this is a character-scoped estimate only.
    states=[t for t in tracked.values() if t['method']=='all' or (task=='dialogue' and t['method']=='conversation' and t['owner'] in (None,r['audience']))]
    cost=sum(t['tokens'] for t in states);remaining=r['capacity']-r['fixed']-r['response']-r['reserve']-pins-cost
    uncertain=set(result['unknown'])
    if not s['perspectives']:uncertain.update(result['excluded_by_audience'])
    else:uncertain={k for k in uncertain if entries[k]['known_by'] is None or r['audience'] in entries[k]['known_by']}
    unmeasured_pins=[k for k in result['visible_active'] if entries[k]['tokens']==0]
    unmeasured_states=[t['id'] for t in states if t['tokens']==0]
    complete=not (unmeasured_pins or unmeasured_states)
    uncertain_cost=sum(entries[k]['tokens'] for k in uncertain)
    return {'mandatory_costs_complete':complete,'mandatory_fit':False if remaining<0 else (True if complete else None),'complete_prompt_budget':False,'unmeasured_active_pins':unmeasured_pins,'unmeasured_attached_states':unmeasured_states,'uncertain_pin_tokens':uncertain_cost,'unmeasured_uncertain_pins':sorted(k for k in uncertain if entries[k]['tokens']==0),'unbudgeted_context_entries':[k for k in entries if k not in result['visible_active'] and k not in uncertain],'remaining':remaining,'remaining_if_unknown_active':remaining-uncertain_cost,'audience_status':result['audience_status'],'pin_tokens':pins,'tracked_tokens':cost,'active_pins':result['visible_active'],'unknown_pins':result['unknown'],'unbudgeted_tracked_states':[t['id'] for t in tracked.values() if t not in states],'over_budget':remaining<0,'scope':'character-scoped mandatory allocation; semantic retrieval and actual prompt packing not simulated','native_verified':False}

def compare_observed(s,r):
    fields(r,('state','audience','observed'),('prompt_results',));_,entries,_,_=scene_index(s);observed=set(unique(r['observed']))
    if not observed<=set(entries):raise ValueError('Unknown observed entry')
    result=evaluate_pins(s,r['state'],r['audience'],r.get('prompt_results'));expected=set(result['visible_active']);unknown=set(result['unknown'])
    return {'unexpected_observed':sorted(observed-expected-unknown),'missing_observed':sorted(expected-observed),'unknown':sorted(unknown),'native_verified':False,'scope':'observed active pins only, not relevance retrieval'}


def audit_import_observation(r, observed):
    """Compare a creator-supplied inventory with an editorial import plan, not a native save parser."""
    from collections import Counter
    p=plan_import(r);bounded(observed);fields(observed,('cast','player','episodes','world_texts'))
    cast=unique(observed['cast']);text(observed['player']);episodes=[text(x) for x in items(observed['episodes'])];world=[text(x) for x in items(observed['world_texts'])]
    desired=p['cast']+([p['player']['name']] if p['player']['mode']!='detected' else [])
    comparisons={'cast':(sorted(x.casefold() for x in desired),sorted(x.casefold() for x in cast)), 'player':(p['player']['name'].casefold(),observed['player'].casefold()),'episodes':([e['intro'] for e in p['episodes']],episodes),'world_texts':(Counter(e['text'] for e in p['world_entries']),Counter(world))}
    differences=[k for k,(a,b) in comparisons.items() if a!=b]
    return {'matches':not differences,'differences':differences,'source_sha256':p['source_sha256'],'scope':'creator-supplied inventory only; generated text, metadata, access and runtime still require review','native_verified':False}


def build_card_book(fields,book):
    """Assemble an authored standard V2 card with a validated embedded book; not a foreign conversion."""
    bounded({'fields':fields,'book':book});card=create(fields);book_entries(book);card['data']['character_book']=deepcopy(book);bounded(card);return card
