"""HammerAI offline review: documented literal retrieval, explicit resource projections.
All structured inputs here are HAICE worksheets, not native HammerAI schemas.
"""
from copy import deepcopy
from itertools import combinations
import math,re,hashlib,json
from native import validate


def require(ok,message):
    if not ok: raise ValueError(message)

def integer(v,name,minimum=0,maximum=2**63-1):
    require(type(v) is int and minimum<=v<=maximum,'Invalid '+name)
    return v

def string(v,name,blank=False):
    require(isinstance(v,str) and (blank or bool(v.strip())), 'Invalid '+name)
    v.encode('utf-8'); return v

def shape(v,keys,name):
    require(isinstance(v,dict) and set(v)==set(keys),'Unexpected fields: '+name)

def array(v,name,max_count=4096):
    require(isinstance(v,list) and len(v)<=max_count,'Invalid '+name)
    return v

def digest(v):
    return hashlib.sha256(json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def entries(book):
    out=[]; seen=set()
    for e in array(book,'lore',512):
        shape(e,('id','keys','value'),'entry')
        i=string(e['id'],'id'); require(i not in seen,'Duplicate id: '+i); seen.add(i)
        keys=[k.strip() for k in string(e['keys'],'keys').split(',')]
        require(all(keys),'Empty comma-separated key: '+i)
        require(len(keys)<=128 and len(e['keys'])<=10000,'Local key safety limit')
        string(e['value'],'value');out.append((e,keys))
    require(sum(len(ks) for _,ks in out)<=1024,'Local total key safety limit')
    return out

def body_volume(rows):
    values=[e['value'] for e in rows]
    return {'entries':len(values),'body_chars':sum(len(v) for v in values),'body_utf8_bytes':sum(len(v.encode('utf-8')) for v in values)}

def audit_lore(book):
    es=entries(book); overlaps=[]; duplicates=[]; repeated=[]; short=[]
    for e,ks in es:
        folded=[k.casefold() for k in ks]
        if len(set(folded))<len(folded): repeated.append(e['id'])
        short.extend({'id':e['id'],'key':k} for k in ks if len(k)<3)
    for (a,ak),(b,bk) in combinations(es,2):
        if a['value']==b['value']: duplicates.append([a['id'],b['id']])
        for k in ak:
            for l in bk:
                x,y=k.casefold(),l.casefold()
                if x in y or y in x:overlaps.append({'ids':[a['id'],b['id']],'keys':[k,l]})
    chars=sum(len(e['keys'])+len(e['value']) for e,_ in es)
    return {'native_verified':False,'entries':len(es),'overlaps':overlaps,'duplicate_values':duplicates,'repeated_keys':repeated,'short_keys':short,'context_inventory':{'stored':body_volume(book),'scope':'Original body lengths, not measured prompt tokens'},'key_value_characters':chars,'over_documented_10000_character_reference':chars>10000,'source_sha256':digest(book)}

def simulate_lore(book,history):
    es=entries(book); h=array(history,'history',10000)
    for m in h:
        shape(m,('role','text'),'message');require(m['role'] in ('user','character'),'Unsupported role');string(m['text'],'message',True)
    indices=sorted(i for role in ('user','character') for i in [j for j,m in enumerate(h) if m['role']==role][-2:])
    matches={}
    for e,keys in es:
        hit=[{'message_index':i,'key':k} for i in indices for k in keys if k.casefold() in h[i]['text'].casefold()]
        if hit:matches[e['id']]=hit
    return {'native_verified':False,'model':'literal, per-role last two, no recursion; casefold/trim local assumptions','window':indices,'active':list(matches),'matches':matches,'context_volume':{'stored':body_volume(book),'active_candidates':body_volume(e for e,_ in es if e['id'] in matches),'untriggered':body_volume(e for e,_ in es if e['id'] not in matches),'scope':'Local candidate bodies only; native insertion and actual token costs unverified'},'values':[e['value'] for e,_ in es if e['id'] in matches]}

def compare_lore(before,after,history):
    a=simulate_lore(before,history);b=simulate_lore(after,history)
    old={e['id']:e for e in before};new={e['id']:e for e in after}
    shared=old.keys()&new.keys()
    return {'native_verified':False,'before':a,'after':b,'lost':[i for i in a['active'] if i not in b['active']],'gained':[i for i in b['active'] if i not in a['active']],'changed_entries':sorted(i for i in shared if old[i]!=new[i]),'removed_entries':[i for i in old if i not in new],'added_entries':[i for i in new if i not in old],'shared_entry_order_changed':[i for i in old if i in shared]!=[i for i in new if i in shared]}

def test_lore_cases(book,cases):
    results=[];ids={e['id'] for e,_ in entries(book)}
    for c in array(cases,'cases'):
        shape(c,('history','expected'),'case'); exp=array(c['expected'],'expected');require(all(isinstance(i,str) and i in ids for i in exp) and len(set(exp))==len(exp),'Unknown/duplicate expected id')
        r=simulate_lore(book,c['history']);results.append({'passed':set(exp)==set(r['active']),'expected':exp,'actual':r['active']})
    require(bool(results),'No test cases');return {'native_verified':False,'passed':all(r['passed'] for r in results),'cases':results}

def context_budget(capacity,fixed,response,overhead,costs,active,history):
    integer(capacity,'capacity',1);integer(fixed,'fixed');integer(response,'response',1);integer(overhead,'overhead')
    require(isinstance(costs,dict),'Expected measured costs');
    for k,v in costs.items():string(k,'id');integer(v,'cost')
    ids=array(active,'active');require(all(isinstance(i,str) and i in costs for i in ids) and len(set(ids))==len(ids),'Unknown/duplicate active id')
    h=array(history,'history costs',10000)
    for v in h:integer(v,'history cost')
    lore=sum(costs[i] for i in ids);mandatory=fixed+response+overhead+lore;remaining=capacity-mandatory;kept=0
    if remaining>=0:
        for v in reversed(h):
            if v>remaining:break
            remaining-=v;kept+=1
    return {'native_verified':False,'complete_prompt_budget':False,'zero_cost_active':[i for i in ids if costs[i]==0],'policy':'local contiguous suffix; no assumption about native eviction','lore_tokens':lore,'mandatory_tokens':mandatory,'overflow':mandatory>capacity,'history_kept':kept,'history_dropped':len(h)-kept,'remaining':remaining}

def plan_model(weights_bytes,overhead_bytes,context_tokens,model_max_context,layers,kv_heads,head_dim,kv_bits,sequences,free_vram_bytes,free_ram_bytes,free_disk_bytes,gpu_supported,unified_memory):
    for name,v,minimum in [('weights_bytes',weights_bytes,1),('overhead_bytes',overhead_bytes,0),('context_tokens',context_tokens,1),('model_max_context',model_max_context,1),('layers',layers,1),('kv_heads',kv_heads,1),('head_dim',head_dim,1),('kv_bits',kv_bits,1),('sequences',sequences,1),('free_vram_bytes',free_vram_bytes,0),('free_ram_bytes',free_ram_bytes,0),('free_disk_bytes',free_disk_bytes,0)]:integer(v,name,minimum)
    require(kv_bits in (4,8,16,32),'Unsupported KV bit width');require(type(gpu_supported) is bool and type(unified_memory) is bool,'Boolean flags required')
    require(context_tokens<=model_max_context,'Context exceeds declared model limit')
    kv=(2*layers*kv_heads*head_dim*context_tokens*sequences*kv_bits+7)//8
    total=weights_bytes+overhead_bytes+kv
    if unified_memory:
        # free_ram_bytes denotes the available shared pool, never sum RAM+VRAM.
        placement='shared_capacity_possible' if total<=free_ram_bytes else 'insufficient_reported_capacity'
    elif gpu_supported and total<=free_vram_bytes:placement='gpu_capacity_possible'
    elif total<=free_ram_bytes:placement='cpu_capacity_possible'
    elif gpu_supported and total<=free_ram_bytes+free_vram_bytes:placement='split_capacity_only'
    else:placement='insufficient_reported_capacity'
    return {'native_verified':False,'placement':placement,'kv_bytes':kv,'required_bytes':total,'disk_fit':weights_bytes<=free_disk_bytes,'assumptions':'dense transformer full KV cache, supplied free memory, no allocation guarantee; overhead supplied separately; disk excludes temporary download files'}

PARAMS={'temperature','top_p','top_k','repetition_penalty','min_p','system_prompt','context_size','max_response_tokens','mlock'}
def audit_settings(character,global_overrides,mode,mlock):
    require(mode in ('local','cloud','proxy'),'Unknown model mode');require(type(mlock) is bool,'mlock must be boolean')
    for obj in (character,global_overrides):
        require(isinstance(obj,dict) and set(obj)<=PARAMS,'Unknown settings (no credentials accepted)')
        for k,v in obj.items():
            if k in ('context_size','max_response_tokens','top_k'):integer(v,k,0 if k=='top_k' else 1)
            elif k=='system_prompt':string(v,k,True)
            elif k=='mlock':require(type(v) is bool,'Invalid mlock')
            else:
                require(type(v) in (float,int) and math.isfinite(v),'Invalid sampler')
                require(0<=v<=1 if k in ('top_p','min_p') else v>0 if k=='repetition_penalty' else v>=0,'Invalid sampler range: '+k)
    effective={**character,**global_overrides}; warnings=[]
    if effective.get('max_response_tokens',0)>=effective.get('context_size',2**63):warnings.append('response budget reaches/exceeds context')
    if mode=='local' and effective.get('mlock',mlock):warnings.append('MLock requires sufficient free RAM; monitor real allocation')
    if mode!='local':warnings.append('prompts leave the local inference environment; verify provider and storage separately')
    return {'native_verified':False,'effective':effective,'overridden':sorted(set(character)&set(global_overrides)),'offline_inference':mode=='local','warnings':warnings,'scope':'explicit global overrides only; slider limits and runtime applicability not certified'}

# Public form counters observed in the indexed editor on 2026-12-06.
# UTF-16 units are a conservative local reference, not a verified native counting algorithm.
EDITOR_LIMITS={'display_name':100,'introduction':80,'creator_note':2000,'name':100,'personality':5000,'scenario':2200,'first_message':2200}
RATING_LABELS={'SFW':'Safe','NSFW':'Mature','Safe':'Safe','Mature':'Mature'}

def plan_editor(card,book,save_location,public_note,rating,private_markers=None,introduction=None,display_name=None,place_post_history=False):
    d=validate(card)['data'];entries(book);require(save_location in ('local','cloud'),'Invalid save location')
    require(isinstance(rating,str) and rating in RATING_LABELS,'Explicit rating required')
    string(public_note,'public note',True)
    require(type(place_post_history) is bool,'place_post_history must be boolean')
    intro='' if introduction is None else string(introduction,'introduction',True)
    display='' if display_name is None else string(display_name,'display name',True)
    core_sources=[k for k in ('description','personality') if d[k]]
    personality='\n\n'.join(d[k] for k in core_sources)
    relocated=place_post_history and bool(d['post_history_instructions'].strip())
    system='\n\n'.join(v for v in (d['system_prompt'],d['post_history_instructions']) if v) if relocated else d['system_prompt']
    fields={'name':d['name'],'display_name':display,'introduction':intro,'personality':personality,'scenario':d['scenario'],'first_message':d['first_mes'],'alternate_first_messages':deepcopy(d['alternate_greetings']),'example_dialogue':d['mes_example'],'system_prompt':system,'creator_note':public_note,'lore':[{'keys':e['keys'],'value':e['value']} for e in book],'save_location':save_location,'rating':RATING_LABELS[rating]}
    for marker in array([] if private_markers is None else private_markers,'private markers'):
        string(marker,'private marker'); require(not any(marker.casefold() in text.casefold() for text in leaf_text(fields)),'Private marker in proposed editor fields')
    limits={k:{'limit':n,'body_chars':len(fields[k]),'utf16_units':len(fields[k].encode('utf-16-le'))//2} for k,n in EDITOR_LIMITS.items()}
    over=[k for k,r in limits.items() if r['utf16_units']>r['limit']]
    blockers=[]
    if not intro.strip():blockers.append('introduction_required')
    if not system.strip():blockers.append('system_prompt_required')
    if d['post_history_instructions'].strip() and not relocated:blockers.append('post_history_unplaced')
    blockers.extend('field_reference_exceeded:'+k for k in over)
    review=['field placement/combined definition','canon and agency','rights/rating/public note','model mode separate from storage location','verify imported fields before use','review actual editor counters and all required media']
    if relocated:review.append('Post-history text relocated into System Prompt by explicit request; original timing is not preserved. Review behavior before release.')
    return {'native_verified':False,'source_sha256':digest(card),'lore_sha256':digest(book),'editor_fields':fields,'core_source_fields':core_sources,'source_rating':rating,'field_limits':limits,'over_reference_fields':over,'delivery_blockers':blockers,'post_history_relocated':relocated,'post_history_position_preserved':False if d['post_history_instructions'].strip() else None,'review_only':{k:deepcopy(d[k]) for k in ('creator_notes','post_history_instructions','creator','character_version','tags','extensions')},'review_required':review}

def reconcile_import(expected,observed):
    require(isinstance(expected,dict) and isinstance(observed,dict),'Expected field dictionaries')
    return {'native_verified':False,'missing':sorted(expected.keys()-observed.keys()),'unexpected':sorted(observed.keys()-expected.keys()),'changed':sorted(k for k in expected.keys()&observed.keys() if expected[k]!=observed[k]),'same':expected==observed}


def leaf_text(v):
    if isinstance(v,str):yield v
    elif isinstance(v,dict):
        for x in v.values():yield from leaf_text(x)
    elif isinstance(v,list):
        for x in v:yield from leaf_text(x)

def audit_bundle(card,book):
    d=validate(card)['data']; lore=audit_lore(book); openings=[d['first_mes']]+d['alternate_greetings'];fixed=[d[k] for k in ('description','personality','scenario','system_prompt','post_history_instructions')]
    duplicate=[[a,b] for a,b in combinations(range(len(openings)),2) if openings[a]==openings[b]]
    normalized=[[a,b] for a,b in combinations(range(len(openings)),2) if openings[a]!=openings[b] and openings[a].strip().casefold()==openings[b].strip().casefold()]
    exact_fixed=[e['id'] for e in book if any(e['value'] in x for x in fixed)]
    normalized_fixed=[e['id'] for e in book if e['id'] not in exact_fixed and any(e['value'].strip().casefold() in x.casefold() for x in fixed)]
    return {'native_verified':False,'card_sha256':digest(card),'lore':lore,'duplicate_openings':duplicate,'normalized_opening_matches':normalized,'lore_in_fixed_fields':exact_fixed,'normalized_lore_in_fixed_fields':normalized_fixed,'opening_lore':[simulate_lore(book,[{'role':'character','text':o}])['active'] for o in openings],'macro_inventory':sorted(set(re.findall(r'\{\{[^{}]+\}\}', '\n'.join(leaf_text(d))))),'review_required':['agency, canon and content warnings','opening activation timing not verified','macro binding and example dialogue','private data exposure']}

def compare_observed(book,history,observed):
    local=simulate_lore(book,history);ids={e['id'] for e in book};obs=array(observed,'observed');require(all(isinstance(i,str) and i in ids for i in obs) and len(obs)==len(set(obs)),'Unknown/duplicate observed id')
    return {'native_verified':False,'local':local['active'],'observed':obs,'missing':[i for i in local['active'] if i not in obs],'unexpected':[i for i in obs if i not in local['active']],'same':set(obs)==set(local['active'])}
