"""Local FictionLab editorial and continuity contracts; never native retrieval emulation."""
from copy import deepcopy
import hashlib,json,unicodedata,re
from native import validate_draft

MAX_ITEMS=10000  # local resource bound, not a platform limit

def shape(x,required,optional=()):
    if not isinstance(x,dict) or set(required)-set(x) or set(x)-set(required)-set(optional):
        raise ValueError('Invalid object fields; expected '+', '.join(required))
    return x

def text(x,nonblank=True):
    if not isinstance(x,str) or (nonblank and not x.strip()):raise ValueError('Expected text')
    x.encode('utf-8');return x

def items(x):
    if not isinstance(x,list) or len(x)>MAX_ITEMS:raise ValueError('Expected bounded list')
    return x

def strings(x,unique=True):
    a=[text(v) for v in items(x)]
    if unique and len(set(a))!=len(a):raise ValueError('Duplicate list element')
    return a

def integer(x,lo,hi):
    if type(x) is not int or not lo<=x<=hi:raise ValueError(f'Expected integer {lo}..{hi}')
    return x

def norm(x):return unicodedata.normalize('NFKC',x).casefold().strip()
def units(x):return len(x.encode('utf-16-le'))//2

def source_digest(x):
    return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf-8')).hexdigest()

def unique_ids(rows):
    ids=[text(r['id']) for r in rows]
    if len(set(ids))!=len(ids):raise ValueError('Duplicate resource ID')
    return ids

def project_data(p):
    shape(p,('draft','opening_index','story_cards','chat','private_markers','tag_options'))
    d=validate_draft(p['draft'])
    if d['target']!='fictionlab' or d['kind']!='scenario':raise ValueError('Expected FictionLab scenario')
    s=d['sections'];integer(p['opening_index'],0,len(s['openings'])-1)
    cards=items(p['story_cards'])
    for c in cards:
        shape(c,('id','name','content','triggers','pinned'))
        for k in ('id','name','content'):text(c[k])
        strings(c['triggers'])
        if type(c['pinned']) is not bool:raise ValueError('Expected pinned boolean')
    unique_ids(cards)
    chat=shape(p['chat'],('plan','instructions','user_character'))
    if chat['plan'] not in ('free','plus'):raise ValueError('Choose free or plus chat profile')
    text(chat['instructions'],False);text(chat['user_character'],False)
    # Conservative UTF-16 budget. Docs specify characters, not counting semantics.
    if units(chat['instructions'])>(300 if chat['plan']=='free' else 1000):raise ValueError('Custom LLM Instructions exceeds chat profile character budget')
    strings(p['private_markers']);strings(p['tag_options'])
    return d,cards

def audit_project(p):
    d,cards=project_data(p);s=d['sections'];findings=[]
    def add(code,where,detail):findings.append({'code':code,'where':where,'detail':detail})
    seen={}
    for i,op in enumerate(s['openings']):
        if norm(op) in seen:add('duplicate_opening',f'openings/{i}',f'Opening matches {seen[norm(op)]}')
        seen[norm(op)]=i
        # Heuristic: not a semantic conclusion; quoted speech can false-positive.
        if s['player_role']=='character' and re.search(r'\{\{user\}\}\s+(?:said|says|decided|decides|felt|feels|walked|walks|thought|thinks)\b',op,re.I):add('player_agency_review',f'openings/{i}','Review potential assigned player action')
    keys={};bodies={};names={}
    for c in cards:
        cid=c['id'];n=norm(c['name']);b=norm(c['content'])
        if n in names:add('duplicate_card_name',cid,names[n])
        if b in bodies:add('duplicate_card_content',cid,bodies[b])
        names[n]=cid;bodies[b]=cid
        if not c['pinned'] and not c['triggers']:add('no_declared_trigger',cid,'Retrieval unknown; check native editor')
        for k in c['triggers']:
            nk=norm(k)
            if nk in keys and keys[nk]!=cid:add('trigger_collision',cid,keys[nk])
            keys[nk]=cid
        for k in ('premise','setting','history','instructions'):
            if b and b==norm(s.get(k,'')):add('fixed_context_duplicate',cid,k)
    if not p['tag_options'] and s.get('tags'):add('tag_options_unverified','tags','No observed dropdown list supplied')
    for tag in s.get('tags',[]):
        if p['tag_options'] and tag not in p['tag_options']:add('tag_not_in_supplied_options','tags',tag)
    for i,marker in enumerate(p['private_markers']):
        for k in ('title','publication'):
            if norm(marker) in norm(s.get(k,'')):add('private_marker_public',k,f'Marker index {i}')
        for j,t in enumerate(s.get('tags',[])):
            if norm(marker) in norm(t):add('private_marker_public',f'tags/{j}',f'Marker index {i}')
        for j,opening in enumerate(s['openings']):
            if norm(marker) in norm(opening):
                add('private_marker_public' if j==p['opening_index'] else 'private_marker_unplaced_opening',f'openings/{j}',f'Marker index {i}')
    return {'valid':True,'native_verified':False,'retrieval_model':'not simulated; use observed activations','findings':findings,'opening_count':len(s['openings']),'card_count':len(cards),'chat_instruction_units':units(p['chat']['instructions']),'source_sha256':source_digest(p)}

def plan_editor(p):
    d,cards=project_data(p);audit=audit_project(p);s=d['sections'];i=p['opening_index']
    if any(f['code'] in ('private_marker_public','tag_not_in_supplied_options') for f in audit['findings']):raise ValueError('Resolve publication findings before planning')
    # All fields below are placement candidates, not an import schema. No review_only metadata here.
    editor={'title':s['title'],'player_role':s['player_role'],'opening':s['openings'][i],'public_synopsis':s.get('publication',''),'tags':s.get('tags',[]),'scenario_instructions':s.get('instructions',''),'world_and_plot':{k:s[k] for k in ('premise','setting','history','style') if k in s},'cast':s.get('cast',[]),'locations':s.get('locations',[]),'objects':s.get('objects',[]),'story_card_candidates':deepcopy(cards)}
    return {'native_verified':False,'format':'local editor placement plan; review visibility and classification before copying','editor':editor,'chat_only':deepcopy(p['chat']),'unplaced':{'alternate_openings':[v for j,v in enumerate(s['openings']) if j!=i],'story_cards_text':s.get('story_cards',[]),'memory_plan':s.get('memory_plan',''),'examples':s.get('examples',[]),'review_only_keys':sorted(d['review_only'])},'source_sha256':source_digest(p),'findings':audit['findings']}

def compare_observed(req):
    shape(req,('project','cases'));_,cards=project_data(req['project']);known=set(unique_ids(cards));cases=items(req['cases']);result=[]
    if not cases:raise ValueError('At least one test case required')
    for c in cases:
        shape(c,('id','expected_active','expected_inactive','observed_active'))
        text(c['id']);a=set(strings(c['expected_active']));b=set(strings(c['expected_inactive']))
        if not a|b or a&b or (a|b)-known:raise ValueError('Invalid expectations')
        if c['observed_active'] is None:result.append({'id':c['id'],'status':'unobserved','missing':[],'unexpected':[]});continue
        o=set(strings(c['observed_active']))
        if o-known:raise ValueError('Unknown observed card')
        missing=sorted(a-o);unexpected=sorted(b&o)
        result.append({'id':c['id'],'status':'failed' if missing or unexpected else 'passed','missing':missing,'unexpected':unexpected})
    unique_ids(cases)
    return {'native_verified':False,'evidence':'creator-supplied observations; not independent runtime validation','passed':all(c['status']=='passed' for c in result),'cases':result,'project_sha256':source_digest(req['project'])}

def validate_history(h):
    for m in items(h):
        shape(m,('id','role','text'));text(m['id']);text(m['text'])
        if m['role'] not in ('user','assistant','system'):raise ValueError('Unsupported local message role')
    unique_ids(h);return h

def memory_data(m):
    shape(m,('history','cards'));h=validate_history(m['history']);cards=items(m['cards'])
    for c in cards:
        shape(c,('id','summary','source_ids','source_sha256'));text(c['id']);text(c['summary']);strings(c['source_ids'])
        if not c['source_ids']:raise ValueError('Missing provenance')
        if not re.fullmatch('[0-9a-f]{64}',text(c['source_sha256'])):raise ValueError('Invalid source hash')
    unique_ids(cards);return h,cards

def audit_memory(m):
    h,cards=memory_data(m);positions={r['id']:i for i,r in enumerate(h)};reports=[]
    for c in cards:
        ids=c['source_ids'];observed=None
        if any(i not in positions for i in ids):status='source_missing'
        else:
            p=[positions[i] for i in ids]
            if p!=list(range(p[0],p[0]+len(p))):status='source_not_contiguous'
            else:
                observed=source_digest(h[p[0]:p[-1]+1]);status='source_unchanged' if observed==c['source_sha256'] else 'source_changed'
        reports.append({'id':c['id'],'status':status,'observed_sha256':observed})
    return {'native_verified':False,'cards':reports,'source_sha256':source_digest(m),'semantic_review_required':True}

def plan_branch(req):
    shape(req,('memory','through'));h,cards=memory_data(req['memory']);ids=unique_ids(h);through=text(req['through'])
    if through not in ids:raise ValueError('Unknown branch point')
    prefix=deepcopy(h[:ids.index(through)+1]);branch={'history':prefix,'cards':cards};a=audit_memory(branch);keep=[c['id'] for c in a['cards'] if c['status']=='source_unchanged'];review=[c['id'] for c in a['cards'] if c['status']!='source_unchanged']
    return {'native_verified':False,'source_sha256':source_digest(req['memory']),'history':prefix,'keep':keep,'review':review,'cards_for_review':[deepcopy(c) for c in cards if c['id'] in review],'retained_candidates':[deepcopy(c) for c in cards if c['id'] in keep],'audit':a,'note':'No native deletion or copy performed. Even unchanged source requires semantic review.'}

def plan_memory_command(req):
    shape(req,('history','count'));h=validate_history(req['history']);n=integer(req['count'],1,len(h));selected=h[-n:]
    return {'native_verified':False,'command':f'/memory-cards {n}','recap_command':f'/recap {n}','source_ids':unique_ids(selected),'source_sha256':source_digest(selected),'note':'Verify selected native message range and generated summary; local roles/IDs are editorial, not native export IDs.'}

def context_budget(req):
    """Measured costs only. Unknown retrieval is an explicit uncertainty interval."""
    shape(req,('capacity','response_reserve','technical_reserve','fixed','history','cards'))
    cap=integer(req['capacity'],1,10**9);history=integer(req['history'],0,10**9)
    base=sum(integer(req[k],0,10**9) for k in ('response_reserve','technical_reserve','fixed'))
    cards=items(req['cards']);totals={'active':0,'unknown':0,'inactive':0}
    for c in cards:
        shape(c,('id','tokens','status'));text(c['id']);cost=integer(c['tokens'],0,10**9)
        if c['status'] not in totals:raise ValueError('Unknown card status')
        totals[c['status']]+=cost
    unique_ids(cards);certain=cap-base-totals['active'];worst=certain-totals['unknown']
    return {'native_verified':False,'capacity':cap,'fixed_and_reserves':base,'card_costs':totals,'history_headroom_certain':certain,'history_headroom_worst_case':worst,'history_overflow_certain':max(0,history-max(0,certain)),'history_overflow_worst_case':max(0,history-max(0,worst)),'fixed_overflow_certain':max(0,-certain),'fixed_overflow_worst_case':max(0,-worst),'note':'Local bound with supplied measured costs; not native context allocation or retrieval order.'}
