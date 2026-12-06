"""Local Caveduck design, audit and deterministic tests. No native runtime emulation."""
from collections import Counter, defaultdict
from itertools import product
import html, re, hashlib, json
from native import validate_draft

def require(ok, message):
    if not ok: raise ValueError(message)

def text(s, limit=None, empty=False):
    require(isinstance(s,str) and (empty or bool(s.strip())), 'Expected text')
    n=len(s.encode('utf-16-le'))//2
    require(limit is None or n<=limit, f'Text exceeds {limit} UTF-16 units')
    return s

def integer(v, lo=None, hi=None):
    require(type(v) is int and (lo is None or v>=lo) and (hi is None or v<=hi),'Invalid integer or range')
    return v

def obj(v, required, optional=()):
    require(isinstance(v,dict) and set(required)<=set(v)<=set(required)|set(optional),'Unexpected or missing fields')
    return v

def array(v, limit):
    require(isinstance(v,list) and len(v)<=limit,'Invalid list or too many entries')
    return v

def own(d, kind):
    d=validate_draft(d);require(d['target']=='caveduck' and d['kind']==kind,'Expected Caveduck '+kind);return d['sections']

def fold(s):return ' '.join(s.casefold().split())
def finding(code,where,detail):return dict(code=code,path=where,detail=detail,review_required=True)
def fingerprint(v):return hashlib.sha256(json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def audit_lore(book):
    s=own(book,'lorebook');entries=s['entries'];findings=[];keys=defaultdict(list);bodies=defaultdict(list);names=[]
    for i,e in enumerate(entries):
        names.append(e['name']);bodies[fold(e['content'])].append(i)
        for k in e['keywords']:
            keys[k.casefold()].append(i)
            if len(k.strip())<=2:findings.append(finding('short-key',f'/entries/{i}',k))
            if k!=k.strip():findings.append(finding('edge-space',f'/entries/{i}',k))
    require(len(set(names))==len(names),'Unique local entry names required for reliable test references')
    for k,ids in keys.items():
        if len(set(ids))>1:findings.append(finding('shared-key','/entries',{'keyword':k,'positions':ids,'over_cap':len(set(ids))>10}))
    for ids in bodies.values():
        if len(ids)>1:findings.append(finding('duplicate-content','/entries',ids))
    return {'native_verified':False,'entries':len(entries),'findings':findings,'sha256':fingerprint(book)}

def simulate(book, previous, current, previous_widget='', case_sensitive=False):
    audit_lore(book);require(type(case_sensitive) is bool,'Choose case sensitivity explicitly')
    sources=[text(x,100000,True) for x in (previous,current,previous_widget)]
    matches=[]
    for i,e in enumerate(book['sections']['entries']):
        hit=[k for k in e['keywords'] if any((k if case_sensitive else k.casefold()) in (s if case_sensitive else s.casefold()) for s in sources)]
        if hit:matches.append({'name':e['name'],'position':i,'keys':hit,'content_sha256':fingerprint(e['content'])})
    return {'native_verified':False,'matching_assumption':'literal substring; optional case-sensitive; no cross-message matching or recursion','candidates':matches,'selected':[x['name'] for x in matches[:10]],'excluded':[x['name'] for x in matches[10:]],'selected_content':[x['content_sha256'] for x in matches[:10]]}

def test_lore(book,cases):
    results=[]
    for c in array(cases,1000):
        obj(c,('previous','current','expected'),('previous_widget','case_sensitive'))
        exp=array(c['expected'],10);[text(x) for x in exp]
        r=simulate(book,c['previous'],c['current'],c.get('previous_widget',''),c.get('case_sensitive',False));results.append({'passed':r['selected']==exp,'expected':exp,'actual':r['selected']})
    return {'passed':bool(results) and all(x['passed'] for x in results),'cases':results,'native_verified':False}

def compare_lore(before,after,cases):
    changes=[]
    for c in array(cases,1000):
        obj(c,('previous','current'),('previous_widget','case_sensitive'))
        a=simulate(before,**c);b=simulate(after,**c)
        if a['selected']!=b['selected'] or a['selected_content']!=b['selected_content']:changes.append({'case':c,'before':a['selected'],'after':b['selected'],'content_changed':a['selected_content']!=b['selected_content']})
    return {'changed':bool(changes),'changes':changes,'native_verified':False}

def compare_observed(book,previous,current,observed,previous_widget='',case_sensitive=False):
    r=simulate(book,previous,current,previous_widget,case_sensitive);names={e['name'] for e in book['sections']['entries']};array(observed,10);[text(n) for n in observed];require(len(set(observed))==len(observed) and set(observed)<=names,'Unknown or duplicate observation')
    return {'predicted':r['selected'],'observed':observed,'missing':list(x for x in r['selected'] if x not in observed),'unexpected':list(x for x in observed if x not in r['selected']),'order_equal':r['selected']==observed,'native_verified':False,'evidence':'creator-supplied Prompt Watch observation'}

def shortcut_plan(shortcuts):
    seen=set();out=[]
    for s in array(shortcuts,150):
        obj(s,('name','content'),('description',));n=text(s['name'],20);require(not any(c in n for c in '/{}\r\n\t') and n.casefold() not in seen,'Invalid or duplicate shortcut name');seen.add(n.casefold());out.append({'name':n,'content':text(s['content'],400),'description':text(s.get('description',''),30,True)})
    return out

def validate_variables(variables):
    seen=set()
    for v in array(variables,3):
        obj(v,('name','min','max','increase','decrease','bands'));name=text(v['name'],100);require(name.casefold() not in seen,'Duplicate variable');seen.add(name.casefold());lo=integer(v['min'],-1000000,1000000);hi=integer(v['max'],lo,1000000);text(v['increase'],10000);text(v['decrease'],10000);next_lo=lo
        for b in array(v['bands'],100):
            obj(b,('min','max','content'));require(integer(b['min'])==next_lo,'Bands must be contiguous and ordered');next_lo=integer(b['max'],next_lo,hi)+1;text(b['content'],10000)
        require(next_lo==hi+1,'Bands must cover full local variable range')
    return variables

def validate_values(variables,values):
    require(isinstance(values,dict) and set(values)=={v['name'] for v in variables},'Every variable requires an explicit value')
    for v in variables:integer(values[v['name']],v['min'],v['max'])
    return values

def check_transition(variables,before,after):
    vs=validate_variables(variables);validate_values(vs,before);validate_values(vs,after);out=[]
    for v in vs:
        n=v['name'];a=before[n];b=after[n];band=lambda value:next(x['content'] for x in v['bands'] if x['min']<=value<=x['max']);out.append({'name':n,'before':a,'after':b,'delta':b-a,'before_band':band(a),'after_band':band(b),'rule_to_review':v['increase'] if b>a else v['decrease'] if b<a else 'No change'})
    return {'changes':out,'native_verified':False,'scope':'Numeric observation check, not an LLM state transition prediction'}

def widget_plan(widget):
    obj(widget,('states',));seen=set();rows=[];states=[]
    for s in array(widget['states'],30):
        obj(s,('name','instruction'),('label',));name=text(s['name'],60);require(re.fullmatch(r'[^{}<>\r\n\t]+',name) and name==name.strip() and not name.isupper() and name.casefold() not in seen and name.casefold() not in ('char','user'),'Invalid or duplicate state name');seen.add(name.casefold());ins=text(s['instruction'],10000);label=text(s.get('label',name),100);states.append({'name':name,'instruction':ins});rows.append('<p>'+html.escape(label)+': {{'+html.escape(name)+'}}</p>')
    require(bool(rows),'Widget needs at least one state')
    return {'states':states,'html':'<div>'+''.join(rows)+'</div>','instruction_units':sum(len(s['instruction'].encode('utf-16-le'))//2 for s in states),'native_verified':False,'scope':'Generated static widget HTML candidate; test in native preview'}

DICE={'1D6':(1,6),'2D6':(2,6),'3D6':(3,6),'1D20':(1,20),'1D100':(1,100)}
def dice_plan(d):
    obj(d,('name','type','trigger','outcomes'));text(d['name'],100);require(d['type'] in DICE,'Unsupported dice');count,sides=DICE[d['type']];tr=d['trigger'];obj(tr,('mode',),('every','condition'))
    if tr['mode']=='interval':obj(tr,('mode','every'));integer(tr['every'],1,1000000)
    elif tr['mode']=='condition':obj(tr,('mode','condition'));text(tr['condition'],200)
    else:raise ValueError('Unknown dice trigger')
    counts=Counter(map(sum,product(range(1,sides+1),repeat=count)));total=sides**count;next_lo=count;out=[]
    for b in array(d['outcomes'],100):
        obj(b,('min','max','content'));require(integer(b['min'])==next_lo,'Dice outcomes must cover range without gaps or overlaps in order');hi=integer(b['max'],next_lo,count*sides);text(b['content'],200);n=sum(counts[i] for i in range(next_lo,hi+1));out.append({**b,'combinations':n,'probability':n/total});next_lo=hi+1
    require(next_lo==count*sides+1,'Incomplete dice outcomes')
    return {'name':d['name'],'total_combinations':total,'outcomes':out,'native_verified':False,'scope':'Exact combinatorial probability assuming fair independent dice'}

def dice_select(dice,turn,matched_conditions,multiple=False):
    integer(turn,1);require(type(multiple) is bool,'Multiple must be boolean');array(dice,8);names=[];eligible=[]
    for d in dice:dice_plan(d);names.append(d['name'])
    require(len(set(names))==len(names),'Duplicate dice names');array(matched_conditions,8);[text(x) for x in matched_conditions];conditions={d['name'] for d in dice if d['trigger']['mode']=='condition'};require(set(matched_conditions)<=conditions,'Unknown matched condition')
    for d in dice:
        t=d['trigger'];n=d['name']
        if (t['mode']=='interval' and turn%t['every']==0) or (t['mode']=='condition' and n in matched_conditions):eligible.append(n)
    limit=3 if multiple else 1
    return {'eligible':eligible,'selected':eligible[:limit],'excluded':eligible[limit:],'native_verified':False,'scope':'Local turn modulo assumption; condition matches supplied by reviewer'}

def plan_bundle(request):
    obj(request,('character',),('world','lorebook','shortcuts','variables','episodes','widgets','dice','private_markers','reviewed','example_modes'))
    d=request['character'];s=own(d,'character');findings=[];vs=validate_variables(request.get('variables',[]));world=request.get('world');lore=request.get('lorebook');shortcuts=shortcut_plan(request.get('shortcuts',[]));ws=request.get('widgets',{});ds=request.get('dice',{});require(isinstance(ws,dict) and isinstance(ds,dict),'Expected named widget and dice maps');require(len(ws)<=3 and len(ds)<=8,'Local bundle limits: 3 widgets, 8 dice')
    for k in ws:text(k,100)
    for k in ds:text(k,100);require(k==ds[k]['name'],'Dice reference must equal name')
    widgets={k:widget_plan(v) for k,v in ws.items()};dice={k:dice_plan(v) for k,v in ds.items()};opening=s['openings'];es=request.get('episodes',[{} for _ in opening]);array(es,3);require(len(es)==len(opening),'Episode setup must correspond to every opening')
    private=list(array(request.get('private_markers',[]),100));array(private,100);[text(x) for x in private];public={'description':s.get('publication',''),'tags':s.get('tags',[])};result=[];seen=set()
    if s.get('secret'):private.append(s['secret'])
    if s.get('variable_plan') and not vs:findings.append(finding('unmapped-variable-plan','/sections/variable_plan','Resolve descriptive plan manually'))
    for i,e in enumerate(es):
        obj(e,(),('initial','secret','blocks','widget','dice','multiple_dice','public_dice','persona_guide'));init=validate_values(vs,e.get('initial',{}));secret=text(e.get('secret',s.get('secret','')),10000,True);private.append(secret);blocks=e.get('blocks');widget=e.get('widget');linked=array(e.get('dice',[]),8);[text(x) for x in linked];require(len(set(linked))==len(linked) and set(linked)<=set(ds),'Unknown or duplicate dice reference');require(widget is None or isinstance(widget,str) and widget in ws,'Unknown widget reference')
        for flag in ('multiple_dice','public_dice'):require(type(e.get(flag,False)) is bool,'Dice flag must be boolean')
        if widget and len(secret.encode('utf-16-le'))//2+widgets[widget]['instruction_units']>10000:findings.append(finding('shared-secret-widget-budget',f'/episodes/{i}','Local combined estimate exceeds 10,000; verify native accounting'))
        if blocks is not None:
            array(blocks,10);require(bool(blocks),'Empty episode blocks');parts=[]
            for b in blocks:
                obj(b,('role','text'));require(b['role'] in ('player','character','narration'),'Unknown episode role');parts.append(text(b['text'],10000));
                if b['role']=='player':findings.append(finding('player-block',f'/episodes/{i}','Review player agency'))
            text('\n'.join(parts),10000)
            if '\n'.join(parts)!=opening[i]:findings.append(finding('opening-replacement',f'/episodes/{i}','Original opening differs; retained for explicit review'))
        if fold(opening[i]) in seen:findings.append(finding('duplicate-opening',f'/episodes/{i}','Repeated opening'))
        seen.add(fold(opening[i]));guides=s.get('persona_guides',[]);guide=text(e.get('persona_guide',guides[i] if i<len(guides) else ''),300,True)
        result.append({'original_opening':opening[i],'mode':'split' if blocks is not None else 'prose','blocks':blocks,'secret':secret,'initial':init,'widget':widget,'dice':linked,'multiple_dice':e.get('multiple_dice',False),'public_dice':e.get('public_dice',False),'persona_guide':guide})
    fields={'name':s.get('character_name','') if s.get('character_name','').strip() else s['title'],'description':'\n'.join(x for x in (s.get('description',''),s.get('personality','')) if x),'world_description':s.get('premise',''),'world_title':s.get('world_title',''),'style':s.get('style',''),'production_type':s.get('production_type','roleplay')}
    example_dialogues=[];examples=s.get('examples',[])
    if 'example_modes' in request:
        modes=request['example_modes'];require(isinstance(modes,list) and len(modes)==len(examples),'Choose one example mode per source dialogue');require(all(mode in ('always','contextual') for mode in modes),'Unknown example dialogue mode')
        example_dialogues=[{'text':example,'mode':mode} for example,mode in zip(examples,modes)]
    elif examples:findings.append(finding('unmapped-examples','/sections/examples','Preserved in source; map example dialogue to Always Applied or Contextually Applied after explicit editorial review'))
    if any(fold(x) and fold(x) in fold(fields['name']) for x in private):findings.append(finding('private-overlap','/character_fields/name','Declared private text detected in character name'))
    if world:
        w=own(world,'world');fields['world_title']=w['title'];fields['world_description']=w['setting']
        if s.get('premise') and s['premise']!=w['setting']:findings.append(finding('world-vs-premise','/world','Shared worldview differs from source premise; retain source and review placement'))
    if lore:
        l=own(lore,'lorebook');findings.extend(audit_lore(lore)['findings']);fixed=fold(fields['description']+' '+fields['world_description'])
        for i,x in enumerate(l['entries']):
            if fold(x['content']) in fixed:findings.append(finding('duplicated-fixed-lore',f'/lorebook/entries/{i}','Entry repeats fixed context'))
    for path,value in [('publication',public),('openings',[{'opening':e['original_opening'],'blocks':e['blocks'],'persona_guide':e['persona_guide']} for e in result]),('widgets',ws)]:
        exposed=fold(json.dumps(value,ensure_ascii=False));
        if any(fold(x) and fold(x) in exposed for x in private):findings.append(finding('private-overlap','/'+path,'Declared private text detected in potentially visible field'))
    reviewed=request.get('reviewed',False);require(type(reviewed) is bool,'Review flag must be boolean')
    return {'ready':reviewed and not findings,'native_verified':False,'scope':'Manual editor plan; not native import; source retained','public':public,'character_fields':fields,'example_dialogues':example_dialogues,'episodes':result,'variables':vs,'widgets':widgets,'dice':dice,'keyword_book':lore,'shortcuts':shortcuts,'findings':findings,'source':request,'source_sha256':fingerprint(request),'review_required':['canon, player agency, field mapping, privacy and permissions','Prompt Watch, state transitions, widget preview and actual dice execution']}

def audit_character(character):
    s=own(character,'character');findings=[];openings=s['openings'];seen=set()
    for i,op in enumerate(openings):
        if fold(op) in seen:findings.append(finding('duplicate-opening',f'/openings/{i}','Repeated opening'))
        seen.add(fold(op))
        if re.search(r'\b(?:you|\{\{user\}\})\s+(?:decide|say|feel|think|choose|agree)\b',op,re.I):findings.append(finding('agency-indicator',f'/openings/{i}','Possible player action, speech or internal state; inspect context'))
    secret=fold(s.get('secret',''))
    for field in ('publication','openings','persona_guides'):
        value=s.get(field,'');value='\n'.join(value) if isinstance(value,list) else value
        if secret and secret in fold(value):findings.append(finding('private-overlap','/'+field,'Secret text also appears in potentially visible field'))
    return {'native_verified':False,'findings':findings,'field_units':{k:len(v.encode('utf-16-le'))//2 for k,v in s.items() if isinstance(v,str)},'review_required':['canon, goals, voice, player agency, continuity, secret disclosure conditions']}

def context_budget(capacity,fixed,response,lore,widget_output,reserve):
    integer(capacity,1);require(isinstance(fixed,dict),'Expected measured component costs');[text(k) for k in fixed];[integer(v,0) for v in fixed.values()];[integer(v,0) for v in (response,lore,widget_output,reserve)];require(widget_output<=response,'Widget output is part of response allocation');used=sum(fixed.values())+response+lore+reserve
    return {'capacity':capacity,'fixed':fixed,'response':response,'main_response_remaining':response-widget_output,'lore':lore,'reserve':reserve,'history_remaining':capacity-used,'over_budget':used>capacity,'native_verified':False,'scope':'Creator-supplied token counts; local allocation, not native context policy'}
