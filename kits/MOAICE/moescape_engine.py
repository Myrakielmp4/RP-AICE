"""Moescape-specific local diagnostics. No native runtime, network or execution."""
import re, unicodedata
from collections import defaultdict
from native import validate_draft

LIMIT=4096
ASSUMPTIONS=['Each enabled book scans its last N actual user/assistant messages; confirm native scan-depth semantics, especially depth 1.','NFC, casefolded whole-word/phrase matching; no regex or wildcard semantics inferred.','Actor macros in keywords modelled by literal substitution; verify in editor.','At most one retrieved entry across attachments; native ranking, tie-breaking, truncation and recursion unverified. No winner invented when several match.','4096 UTF-16 units is a conservative local full-entry fit test, not a native character-count assertion.']

def fields(x,required,optional=()):
 if not isinstance(x,dict) or not set(required)<=set(x) or set(x)-set(required)-set(optional):raise ValueError('Missing or unknown request fields: '+str(required))
 return x

def text(x,limit=500_000,nonblank=False):
 if not isinstance(x,str) or len(x)>limit or (nonblank and not x.strip()):raise ValueError('Invalid text or local size cap exceeded')
 x.encode('utf-8');return x

def integer(x,lo=0,hi=10_000_000):
 if type(x) is not int or not lo<=x<=hi:raise ValueError('Integer outside local bounds')
 return x

def array(x,cap=20000):
 if not isinstance(x,list) or len(x)>cap:raise ValueError('Expected bounded array')
 return x

def own(d,kind):
 d=validate_draft(d)
 if d['target']!='moescape' or d['kind']!=kind:raise ValueError('Expected Moescape '+kind+' worksheet')
 return d

def norm(s):return unicodedata.normalize('NFC',s).casefold()
def body(s):return norm(' '.join(s.split()))
def utf16(s):return len(s.encode('utf-16-le'))//2

def books(bs):
 array(bs,100);ids=set();total=0;chars=0
 for b in bs:
  fields(b,('id','scan_depth','enabled','visibility','draft'))
  id=text(b['id'],80,True)
  if not re.fullmatch(r'[A-Za-z0-9_-]+',id) or id in ids:raise ValueError('Unique ASCII book ID required')
  ids.add(id);integer(b['scan_depth'],1,100)
  if type(b['enabled']) is not bool or b['visibility'] not in ('private','public','unknown'):raise ValueError('Invalid book settings')
  for e in own(b['draft'],'lorebook')['sections']['entries']:
   total+=len(e['keywords']);chars+=len(e['content'])+sum(map(len,e['keywords']))
   if total>20000 or chars>5_000_000:raise ValueError('Local lore analysis cap exceeded')
 return bs

def keyword(k,names=None):
 text(k,512,True)
 if k!=k.strip() or k.startswith('/') or '*' in k:raise ValueError('Unsupported keyword syntax for local literal model')
 if names is not None:
  def sub(m):
   name=names.get((m.group(1) or m.group(2)).lower())
   if name is None:raise ValueError('Macro requires actor name')
   return name
  k=re.sub(r'\{\{(char|user)\}\}|\{(char|user)\}',sub,k,flags=re.I)
  if '{' in k or '}' in k:raise ValueError('Unknown macro')
 else:
  if re.search(r'[{}]',re.sub(r'\{\{(?:char|user)\}\}|\{(?:char|user)\}','',k,flags=re.I)):raise ValueError('Unknown macro')
 return k

def pattern(k):
 k=norm(k)
 return re.compile((r'(?<!\w)' if re.match(r'\w',k[0]) else '')+re.escape(k)+(r'(?!\w)' if re.match(r'\w',k[-1]) else ''))

def finding(code,severity,detail,**kwargs):return dict(code=code,severity=severity,detail=detail,**kwargs)
def report(fs,**kw):return dict(native_verified=False,blocking=any(f['severity']=='blocker' for f in fs),findings=fs,**kw)

def audit_lore(bs):
 bs=books(bs);fs=[];keys=defaultdict(set);bodies=defaultdict(list);names=defaultdict(list);sizes={}
 for b in bs:
  for i,e in enumerate(b['draft']['sections']['entries']):
   id=f"{b['id']}:{i}";size=utf16(e['content']);sizes[id]={'codepoints':len(e['content']),'utf16':size}
   if size>LIMIT:fs.append(finding('entry-fit','blocker','Full entry exceeds conservative retrieval capacity; split only after reviewing meaning',entry=id))
   if not b['enabled']:continue
   bodies[body(e['content'])].append(id);names[body(e['name'])].append(id)
   for k in e['keywords']:
    try:keyword(k)
    except ValueError as ex:fs.append(finding('unsupported-key','blocker',str(ex),entry=id,keyword=k));continue
    nk=norm(k)
    if id in keys[nk]:fs.append(finding('equivalent-key','minor','Equivalent keys in local model',entry=id,keyword=k))
    keys[nk].add(id)
    if len(nk)<3:fs.append(finding('broad-key','minor','Short key may trigger too often; test actual conversations',entry=id,keyword=k))
 for mapping,code,detail in [(keys,'shared-key','Competing entries may match one key; no native ranking assumed'),(bodies,'duplicate-content','Equivalent normalized lore content'),(names,'duplicate-name','Repeated entry labels; inspect distinct identities')]:
  for k,ids in mapping.items():
   if len(ids)>1:fs.append(finding(code,'moderate',detail,entries=sorted(ids),**({'keyword':k} if code=='shared-key' else {})))
 return report(fs,book_count=len(bs),entry_sizes=sizes,semantic_review_required=True)

def simulate(req):
 fields(req,('lorebooks','messages'),('character_name','user_name','expected'))
 bs=books(req['lorebooks']);ms=array(req['messages'],200)
 if not ms:raise ValueError('Messages required')
 for m in ms:
  fields(m,('role','text'))
  if m['role'] not in ('user','assistant'):raise ValueError('Expected actual chat role')
  text(m['text'],100000)
 names={k:text(req[v],512,True) if v in req else None for k,v in [('char','character_name'),('user','user_name')]}
 entries={};patterns={};depths={};sizes={}
 for b in bs:
  if not b['enabled']:continue
  for i,e in enumerate(b['draft']['sections']['entries']):
   id=f"{b['id']}:{i}";entries[id]=e;depths[id]=b['scan_depth'];sizes[id]=utf16(e['content'])
   patterns[id]=[(k,pattern(keyword(k,names))) for k in e['keywords']]
 count=sum(map(len,patterns.values()))
 if sum(len(m['text']) for m in ms)*max(1,count)>50_000_000 or count*len(ms)>1_000_000:raise ValueError('Local matching work cap exceeded')
 hits=[]
 for m in ms:
  h={};t=norm(m['text'])
  for id,ps in patterns.items():
   matched=[k for k,p in ps if p.search(t)]
   if matched:h[id]=matched
  hits.append(h)
 turns=[];witness_count=0
 for at in range(len(ms)):
  evidence=defaultdict(list)
  for j in range(max(0,at-99),at+1):
   for id,ks in hits[j].items():
    if at-j<depths[id]:
     witness_count+=len(ks)
     if witness_count>250000:raise ValueError('Local evidence output cap exceeded; reduce corpus or depth')
     evidence[id].append({'message':j,'keywords':ks})
  candidates=sorted(evidence);selected=None
  if not candidates:status='none'
  elif len(candidates)>1:status='ambiguous'
  elif sizes[candidates[0]]>LIMIT:status='oversize_or_uncertain'
  else:status='single_candidate';selected=candidates[0]
  turns.append(dict(at=at,candidates=candidates,evidence=dict(evidence),selected=selected,selection=status,max_injected_entries=1,oversize_candidates=[i for i in candidates if sizes[i]>LIMIT]))
 checks=[]
 for c in array(req.get('expected',[]),1000):
  fields(c,('at','candidates'));at=integer(c['at'],0,len(ms)-1);want=array(c['candidates'])
  if any(not isinstance(i,str) or i not in entries for i in want) or len(set(want))!=len(want):raise ValueError('Expected unique enabled candidate IDs')
  actual=turns[at]['candidates'];checks.append(dict(at=at,expected=sorted(want),actual=actual,passed=sorted(want)==actual))
 return dict(native_verified=False,model='moescape-single-entry-local/v1',assumptions=ASSUMPTIONS,turns=turns,checks=checks,passed=all(c['passed'] for c in checks) if checks else None)

def context_budget(req):
 fields(req,('context_tokens','output_reserve','overhead_tokens','fixed_tokens','history_tokens','candidate_lore_tokens'))
 cap=integer(req['context_tokens'],1);output=integer(req['output_reserve'],1);over=integer(req['overhead_tokens']);fixed=req['fixed_tokens']
 fields(fixed,(),('character','persona','memory_box','preset','system_prompt','other'))
 fixed_total=sum(integer(x) for x in fixed.values());hist=[integer(x) for x in array(req['history_tokens'],10000)];lore=[integer(x) for x in array(req['candidate_lore_tokens'])];reserve=max(lore,default=0)
 room=cap-output-over-fixed_total-reserve;keep=[];used=0
 if room>=0:
  for i in reversed(range(len(hist))):
   if used+hist[i]>room:break
   keep.append(i);used+=hist[i]
 keep.reverse();status='fixed_overflow' if room<0 else 'history_trimmed' if len(keep)<len(hist) else 'fits'
 return dict(native_verified=False,status=status,lore_reserve=reserve,remaining_history_tokens=room,retained_history_indices=keep,evicted_history_indices=list(range(len(hist)-len(keep))),retained_history_tokens=used,unused_tokens=max(0,room-used),assumptions=['Caller-supplied token counts; use model tokenizer and include all overhead.','Worst-case one candidate entry, not sum of lorebooks.','Contiguous newest history retained as local planning model; native eviction order not verified.'])

def editor_name(s):
 name=s.get('character_name','')
 return name if name.strip() else s['title']

def audit_character(d):
 s=own(d,'character')['sections'];fs=[];seen={}
 for i,t in enumerate(s['openings']):
  n=body(t)
  if n in seen:fs.append(finding('duplicate-opening','moderate','Repeated alternative opening',openings=[seen[n],i]))
  seen[n]=i
  if re.search(r'(?:\byou|\{\{user\}\})\s+(?:decide|feel|think|say|walk|nod|agree|accept|choose|realize|want|decided|felt|thought|said|walked|nodded|chose)\b',t,re.I):fs.append(finding('agency-review','minor','Possible player attribution; inspect quotation and context',opening=i))
 legacy=d['review_only'].get('mes_example',''); current='\n'.join(s.get('examples',[]))
 if legacy.strip() and current.strip() and legacy!=current:
  fs.append(finding('example-dialogue-conflict','blocker','Distinct example dialogue sources require explicit editorial reconciliation before transfer'))
 examples=legacy if legacy.strip() else current
 if len(s.get('premise',''))+len(examples)>500:fs.append(finding('context-guidance','minor','Above documented 500-character combined scenario/example recommendation, not a native limit'))
 if not s.get('personality','').strip():fs.append(finding('motives-review','minor','Review motives, behavior and voice in description'))
 return report(fs,semantic_review_required=True,opening_count=len(s['openings']),checks_required=['canon','motives','voice','agency','scene progression','privacy','native context behavior'])

def audit_bundle(req):
 fields(req,('character','lorebooks','selected_opening','visibility'),('persona','memory_box','preset'))
 d=own(req['character'],'character');s=d['sections'];bs=books(req['lorebooks']);index=integer(req['selected_opening'],0,len(s['openings'])-1);visibility=req['visibility']
 if visibility not in ('private','public','unknown'):raise ValueError('Unknown visibility')
 if 'persona' in req:own(req['persona'],'persona')
 if 'preset' in req:own(req['preset'],'preset')
 if 'memory_box' in req:text(req['memory_box'])
 fs=audit_character(d)['findings']+audit_lore(bs)['findings'];fixed={body(s[k]) for k in ('description','personality','premise','instructions') if s.get(k,'').strip()}
 for b in bs:
  if b['enabled'] and visibility!='private' and b['visibility']!='public':fs.append(finding('private-lore-review','blocker','Sharing private or unclassified attachment requires explicit visibility review',book=b['id']))
  if b['enabled']:
   for i,e in enumerate(b['draft']['sections']['entries']):
    if body(e['content']) in fixed:fs.append(finding('core-lore-duplicate','moderate','Exact normalized core/lore duplication',entry=f"{b['id']}:{i}"))
 # Detect exact private text copied into a public field; not a semantic privacy proof.
 private=[req.get('memory_box',''),d['review_only'].get('creator_notes','')]
 if 'persona' in req:private.append(req['persona']['sections']['description'])
 surfaces=[('publication',s.get('publication','')),('character/name',editor_name(s))]+[(f'character/{k}',s.get(k,'')) for k in ('description','personality','premise','instructions')]+[(f"{b['id']}:{i}",e['content']) for b in bs for i,e in enumerate(b['draft']['sections']['entries']) if b['enabled']]
 surfaces.extend((f'character/{k}/{i}',v) for k in ('openings','examples') for i,v in enumerate(s.get(k,[])))
 surfaces.append(('character/mes_example',d['review_only'].get('mes_example','')))
 for t in private:
  if len(body(t))>=8:
   for loc,value in surfaces:
    if body(t) in body(value):fs.append(finding('private-text-in-shared-resource','blocker','Private material appears verbatim outside private chat settings',location=loc))
 return report(fs,semantic_review_required=True,selected_opening=index,enabled_books=[b['id'] for b in bs if b['enabled']])

def plan_editor_bundle(req):
 audit=audit_bundle(req)
 if audit['blocking']:raise ValueError('Blocking findings; run audit-bundle first')
 d=req['character'];s=d['sections'];i=req['selected_opening'];r=d['review_only'];mapped={'name':editor_name(s),'personality':'\n\n'.join(s[k] for k in ('description','personality') if s.get(k)),'scenario':s.get('premise',''),'first_message':s['openings'][i],'example_dialogue':r['mes_example'] if r.get('mes_example','').strip() else '\n'.join(s.get('examples',[])),'public_description':s.get('publication','')}
 private={k:req[k] for k in ('persona','memory_box','preset') if k in req}
 return dict(native_verified=False,format='moescape-manual-editor-plan/v1',character_fields=mapped,visibility=req['visibility'],unselected_openings=[{'index':j,'text':t} for j,t in enumerate(s['openings']) if j!=i],lorebook_settings=req['lorebooks'],private_chat_settings=private,review_only=r,unmapped_sections={k:v for k,v in s.items() if k not in ('title','character_name','description','personality','premise','openings','examples','publication')},source_character=d,findings=audit['findings'],review_required=['Check field mapping and permissions in current editor','Choose whether to use private instructions or preset system prompt; never publish them automatically','Confirm lore and model behavior in fresh chat'])

def group_plan(req):
 fields(req,('characters','main_index'),('messages',));cs=array(req['characters'],3)
 if not cs:raise ValueError('At least one character required')
 ss=[own(d,'character')['sections'] for d in cs];i=integer(req['main_index'],0,len(ss)-1);names=[editor_name(s) for s in ss]
 if len(set(map(norm,names)))!=len(names):raise ValueError('Ambiguous group names')
 mentions=[]
 for m in array(req.get('messages',[]),200):
  t=norm(text(m,100000));matched=[n for n in names if re.search(r'(?<!\w)@'+re.escape(norm(n))+r'(?!\w)',t)];mentions.append({'text':m,'candidates':matched})
 return dict(native_verified=False,main_character=names[i],creation_order=[names[i]]+[n for j,n in enumerate(names) if j!=i],main_openings=ss[i]['openings'],mentions=mentions,assumptions=['Main character speaks first and cannot be removed (documented); mention matching is local, actual response order not simulated.'])

def compare_retrieval(req):
 fields(req,('before','after'));a,b=req['before'],req['after']
 if not isinstance(a,dict) or not isinstance(b,dict) or any(a.get(k)!=b.get(k) for k in ('messages','character_name','user_name')):raise ValueError('Compare identical conversation corpus and actor names')
 x,y=simulate(a),simulate(b);changes=[]
 for old,new in zip(x['turns'],y['turns']):
  added=sorted(set(new['candidates'])-set(old['candidates']));removed=sorted(set(old['candidates'])-set(new['candidates']))
  if added or removed or old['selection']!=new['selection'] or old['oversize_candidates']!=new['oversize_candidates']:changes.append(dict(at=old['at'],added=added,removed=removed,before_selection=old['selection'],after_selection=new['selection'],before_oversize=old['oversize_candidates'],after_oversize=new['oversize_candidates']))
 def indexed(req):return {f"{b['id']}:{i}":e for b in req['lorebooks'] for i,e in enumerate(b['draft']['sections']['entries'])}
 ia,ib=indexed(a),indexed(b);common=ia.keys() & ib.keys()
 return dict(native_verified=False,passed=not changes and x['passed'] is not False and y['passed'] is not False,changes=changes,content_changed=sorted(i for i in common if ia[i]['content']!=ib[i]['content']),name_changed=sorted(i for i in common if ia[i]['name']!=ib[i]['name']),entry_ids_added=sorted(ib.keys()-ia.keys()),entry_ids_removed=sorted(ia.keys()-ib.keys()),before_checks=x['checks'],after_checks=y['checks'],scope='Candidate and full-entry fit regression only; stable book IDs and entry indices required. Does not compare meaning or native ranking.')

def audit_preset(req):
 import math
 fields(req,('preset','parameters','context_tokens'));d=own(req['preset'],'preset');p=req['parameters'];cap=integer(req['context_tokens'],1)
 fields(p,('max_new_tokens','temperature','top_p','top_k','repetition_penalty'),('min_p',));fs=[]
 def number(k,lo,hi=None,strict=False):
  v=p[k];valid=type(v) in (float,int) and math.isfinite(v) and (v>lo if strict else v>=lo) and (hi is None or v<=hi)
  if not valid:fs.append(finding('invalid-parameter','blocker','Outside mathematical/local sanity bounds, not asserted native slider limits',parameter=k))
 for k,minval in [('max_new_tokens',1),('top_k',0)]:
  if type(p[k]) is not int or p[k]<minval:fs.append(finding('invalid-parameter','blocker','Expected integer within local sanity bounds',parameter=k))
 number('temperature',0);number('top_p',0,1);number('repetition_penalty',0,strict=True)
 if 'min_p' in p:number('min_p',0,1);fs.append(finding('min-p-review','minor','Verify model and editor expose this optional parameter'))
 if type(p['max_new_tokens']) is int and p['max_new_tokens']>=cap:fs.append(finding('output-budget','blocker','Output reserve leaves no space for input context'))
 return report(fs,purpose=d['sections']['purpose'],test_cases=d['sections']['test_cases'],parameters=p,semantic_review_required=True,scope='Parameter sanity and output budget; model-specific ranges and generation behavior require native tests.')
