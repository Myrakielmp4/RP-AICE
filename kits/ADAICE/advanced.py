"""Offline AI Dungeon diagnostics. No native execution, tokenizer or semantic rank claims."""
from collections import defaultdict
from itertools import combinations
import hashlib, json, re
from native import validate_cards, validate_scenario

REQUIRED=('last_action','front_memory','authors_note','plot_essentials','ai_instructions','story_summary')
MODEL='documented allocation; integer rounding and ranking are local approximations'

def integer(v,name,minimum=0):
    if type(v) is not int or v<minimum or v>10**9: raise ValueError(f'{name}: integer between {minimum} and 1e9 required')
    return v

def scan_depth(card_budget):
    return max(4,card_budget//100) if card_budget>500 else 4

def context_budget(capacity,required,memory_bank=True):
    """Capacity is effective input context, after any external reservations."""
    integer(capacity,'capacity',1)
    if type(memory_bank) is not bool or not isinstance(required,dict) or set(required)-set(REQUIRED): raise ValueError('Expected required component token costs and Boolean memory_bank')
    requested={k:integer(required.get(k,0),k) for k in REQUIRED}
    cap=capacity*70//100
    included={k:requested[k] for k in REQUIRED[:2]}
    left=max(0,cap-sum(included.values()))
    for k in REQUIRED[2:]:
        included[k]=min(left,requested[k]);left-=included[k]
    total=sum(included.values());dynamic=max(0,capacity-total)
    lore=dynamic//4; mem=dynamic//4 if memory_bank else 0
    return {'native_verified':False,'model':MODEL,'capacity':capacity,'required_cap':cap,'requested':requested,'included':included,'trimmed':{k:requested[k]-included[k] for k in REQUIRED},'required_total':total,'required_over_cap':max(0,total-cap),'overflow':max(0,total-capacity),'dynamic':dynamic,'story_cards':lore,'history':dynamic-lore-mem,'memory_bank':mem,'scan_actions':scan_depth(lore)}

def body_volume(cards):
    result={'entries':0,'body_chars':0,'body_utf8_bytes':0}
    for c in cards:
        body=c['value']
        result['entries']+=1
        result['body_chars']+=len(body)
        result['body_utf8_bytes']+=len(body.encode('utf-8'))
    return result

def source_volume(cards):
    return {'stored':body_volume(cards),'metadata_chars':{k:sum(len(c.get(k,'')) for c in cards) for k in ('keys','title','type','description')},'creator_options':sum(c.get('useForCharacterCreation',False) for c in cards),'note':'Source text inventory only. Metadata is separate from narrative Entry bodies; Character Creator uses type and notes separately.'}

def simulate(cards,actions,card_budget,costs,ranking='recent'):
    cards=validate_cards(cards);integer(card_budget,'card_budget')
    if not isinstance(actions,list) or not all(isinstance(a,str) for a in actions): raise ValueError('Actions must be chronological text array, current input included if applicable')
    if not isinstance(costs,list) or len(costs)!=len(cards): raise ValueError('Supply measured token costs in card order, including relevant formatting overhead')
    costs=[integer(c,'card cost',1) for c in costs]
    if ranking not in ('recent','frequent'): raise ValueError('Unknown local ranking')
    depth=scan_depth(card_budget);start=max(0,len(actions)-depth)
    recent=[(i,a.lower()) for i,a in enumerate(actions[start:],start)]
    matches=[]
    for i,c in enumerate(cards):
        keys=c['keys'].lower().split(',') # Spaces are significant, do not strip.
        hits=[{'action':idx,'keys':list(dict.fromkeys(k for k in keys if k in text))} for idx,text in recent]
        hits=[h for h in hits if h['keys']]
        if hits: matches.append({'index':i,'hits':hits,'latest':hits[-1]['action'],'frequency':len(hits),'cost':costs[i]})
    order=sorted(matches,key=lambda m:(-m['latest'],-m['frequency'],m['index']) if ranking=='recent' else (-m['frequency'],-m['latest'],m['index']))
    remaining=card_budget;selected=[];omitted=[]
    for m in order:
        i=m['index']
        if m['cost']<=remaining: selected.append(i);remaining-=m['cost']
        else: omitted.append(i)
    candidates={m['index'] for m in matches}
    volume=source_volume(cards)
    volume.update(candidate_bodies=body_volume(cards[i] for i in sorted(candidates)),selected_bodies=body_volume(cards[i] for i in selected),budget_excluded_bodies=body_volume(cards[i] for i in omitted),untriggered_bodies=body_volume(c for i,c in enumerate(cards) if i not in candidates))
    return {'context_volume':volume,'native_verified':False,'model':'literal lowercase substring; no automatic pin/recursive retrieval; full-card greedy selection (local hypothesis)','ranking':ranking,'scan_actions':depth,'scanned_indices':list(range(start,len(actions))),'candidates':[m['index'] for m in matches],'matches':matches,'selected':selected,'omitted':omitted,'used':card_budget-remaining,'remaining':remaining}

def normalized(s):return ' '.join(s.lower().split())

def audit_cards(cards):
    cards=validate_cards(cards); findings=[];keys=defaultdict(set);entries=defaultdict(list);normalized_entries=defaultdict(list)
    def add(code,indices,**evidence):findings.append({'code':code,'cards':sorted(indices),'status':'review','evidence':evidence})
    for i,c in enumerate(cards):
        entries[c['value']].append(i)
        normalized_entries[normalized(c['value'])].append(i)
        title=c.get('title','')
        if title and title.lower() not in c['value'].lower():add('title_absent',[i],field='value')
        local=set()
        for k in c['keys'].split(','):
            low=k.lower();keys[low].add(i)
            if k!=k.strip():add('trigger_space',[i],trigger=k)
            if len(k.strip())<=2:add('short_trigger',[i],trigger=k)
            if low in local:add('duplicate_trigger',[i],trigger=k)
            local.add(low)
        if c.get('useForCharacterCreation') and not c.get('type','').strip():add('creator_type_missing',[i])
    for k,ids in keys.items():
        if len(ids)>1:add('shared_trigger',ids,trigger=k)
    for ids in entries.values():
        if len(ids)>1:add('duplicate_entry',ids)
    for ids in normalized_entries.values():
        if len({cards[i]['value'] for i in ids})>1:add('normalized_entry_match',ids)
    # Bound quadratic overlap work; never imply complete review after cap.
    checked=0;limit=200000;truncated=False
    for a,b in combinations(sorted(keys),2):
        if checked>=limit:truncated=True;break
        checked+=1
        if (a in b or b in a) and keys[a]!=keys[b]:add('overlapping_trigger',keys[a]|keys[b],triggers=[a,b])
    return {'volume':source_volume(cards),'native_verified':False,'count':len(cards),'entry_characters':sum(len(c['value']) for c in cards),'findings':findings,'overlap_pairs_checked':checked,'overlap_review_truncated':truncated,'replacement_warning':'Import replaces the collection. Export a backup first.'}

def audit_scenario(scenario,private_terms=None):
    s=validate_scenario(scenario);terms=[] if private_terms is None else private_terms
    if not isinstance(terms,list) or any(not isinstance(t,str) or not t.strip() for t in terms):raise ValueError('private_terms must contain nonblank strings')
    findings=[]
    def add(code,path,**evidence):findings.append({'code':code,'path':path,'status':'review','evidence':evidence})
    if not s['ai_instructions'].strip():add('instructions_missing','ai_instructions')
    # Heuristic only: second person is conventional in AID, not inherently a flaw.
    if re.search(r'\b(?:you (?:decide|choose|say|think|feel|agree)|tu (?:décides|choisis|penses|acceptes)|vous (?:décidez|choisissez|pensez|acceptez))\b',s['opening'],re.I):add('player_agency','opening')
    for i,c in enumerate(s['story_cards']):
        for field in ('plot_essentials','ai_instructions','authors_note'):
            if normalized(c['value']) in normalized(s[field]):add('duplicate_fixed_lore',f'story_cards/{i}/value',other=field)
    # Explicit creator-marked secrets only; report path/index, not the secret itself.
    exposed=[('public_description',s['public_description']),('title',s['title']),('opening',s['opening'])]
    for i,c in enumerate(s['story_cards']):
        # Published Scenario card previews may expose title, type and entry, even behind spoiler warnings.
        exposed.extend((f'story_cards/{i}/{f}',c.get(f,'')) for f in ('title','type','value'))
        if c.get('useForCharacterCreation'):exposed.append((f'story_cards/{i}/description',c.get('description','')))
    for path,text in exposed:
        for i,t in enumerate(terms):
            if t.lower() in text.lower():add('private_exposure',path,term_index=i)
    return {'native_verified':False,'findings':findings,'lore_audit':audit_cards(s['story_cards']) if s['story_cards'] else None,'model_facing_fields':['opening','ai_instructions','plot_essentials','authors_note','story_cards[].value'],'editorial_only':True}

def compare_activation(before,after,actions,card_budget,before_costs,after_costs,ranking='recent'):
    """Positional source comparison and separate activation/cost comparison."""
    a=simulate(before,actions,card_budget,before_costs,ranking);b=simulate(after,actions,card_budget,after_costs,ranking)
    common=set(a['selected'])&set(b['selected']);changed=sorted(i for i in common if before[i]!=after[i] or before_costs[i]!=after_costs[i])
    shared=range(min(len(before),len(after)))
    source_fields={str(i):sorted(k for k in before[i].keys()|after[i].keys() if k not in before[i] or k not in after[i] or before[i][k]!=after[i][k]) for i in shared if before[i]!=after[i]}
    return {'native_verified':False,'identity':'array position; insertion/deletion/reordering can appear as positional changes; reconcile original identities independently','before':a,'after':b,'source_added':list(range(len(before),len(after))),'source_removed':list(range(len(after),len(before))),'source_changed':[i for i in shared if str(i) in source_fields],'source_fields_changed':source_fields,'cost_changed':[i for i in shared if before_costs[i]!=after_costs[i]],'added_candidates':sorted(set(b['candidates'])-set(a['candidates'])),'removed_candidates':sorted(set(a['candidates'])-set(b['candidates'])),'added_selected':sorted(set(b['selected'])-set(a['selected'])),'removed_selected':sorted(set(a['selected'])-set(b['selected'])),'selection_order_changed':a['selected']!=b['selected'],'changed_selected':changed,'same':before==after and before_costs==after_costs and a==b}

def test_cases(cards,cases):
    if not isinstance(cases,list) or not cases:raise ValueError('Nonempty test case list required')
    results=[]
    for i,c in enumerate(cases):
        if not isinstance(c,dict) or set(c)-{'actions','card_budget','costs','ranking','expect_candidates','expect_selected'} or not {'actions','card_budget','costs','expect_candidates'}<=c.keys():raise ValueError('Invalid case fields')
        r=simulate(cards,c['actions'],c['card_budget'],c['costs'],c.get('ranking','recent'))
        for k in ('expect_candidates','expect_selected'):
            if k in c and (not isinstance(c[k],list) or any(type(j) is not int or j<0 or j>=len(cards) for j in c[k]) or len(set(c[k]))!=len(c[k])):raise ValueError('Expected distinct valid card indices')
        ok=sorted(r['candidates'])==sorted(c['expect_candidates']) and ('expect_selected' not in c or r['selected']==c['expect_selected'])
        results.append({'case':i,'passed':ok,'candidates':r['candidates'],'selected':r['selected']})
    return {'native_verified':False,'passed':all(r['passed'] for r in results),'cases':results}

def digest(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def plan_merge(existing,incoming):
    a=validate_cards(existing);b=validate_cards(incoming);signatures={c['keys'].lower():c for c in a}
    for c in b:
        if c['keys'].lower() in signatures:raise ValueError('Same trigger string: review duplicate/conflict manually; no implicit replacement')
    merged=validate_cards(a+b)
    return {'native_verified':False,'replacement_required':True,'source_sha256':digest({'existing':a,'incoming':b}),'cards_sha256':digest(merged),'cards':merged,'audit':audit_cards(merged)}

def build_merge(existing,incoming,source_sha256,cards_sha256,replacement_acknowledged,reviewed):
    p=plan_merge(existing,incoming)
    if replacement_acknowledged is not True or reviewed is not True:raise ValueError('Review and full replacement acknowledgement required')
    if source_sha256!=p['source_sha256'] or cards_sha256!=p['cards_sha256']:raise ValueError('Source or candidate changed; replan')
    return p['cards']
