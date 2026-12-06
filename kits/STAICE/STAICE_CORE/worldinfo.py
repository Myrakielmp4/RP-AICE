"""World Info conversion and static diagnostics; never executes regex/macros or scripts."""
from copy import deepcopy
import re
from .native import inspect, card

BASE={'key':'keys','keysecondary':'secondary_keys','comment':'comment','content':'content','constant':'constant','selective':'selective','order':'insertion_order'}
EXT={'position':'position','excludeRecursion':'exclude_recursion','preventRecursion':'prevent_recursion','delayUntilRecursion':'delay_until_recursion','displayIndex':'display_index','probability':'probability','useProbability':'useProbability','depth':'depth','selectiveLogic':'selectiveLogic','outletName':'outlet_name','group':'group','groupOverride':'group_override','groupWeight':'group_weight','scanDepth':'scan_depth','caseSensitive':'case_sensitive','matchWholeWords':'match_whole_words','useGroupScoring':'use_group_scoring','automationId':'automation_id','role':'role','vectorized':'vectorized','sticky':'sticky','cooldown':'cooldown','delay':'delay','matchPersonaDescription':'match_persona_description','matchCharacterDescription':'match_character_description','matchCharacterPersonality':'match_character_personality','matchCharacterDepthPrompt':'match_character_depth_prompt','matchScenario':'match_scenario','matchCreatorNotes':'match_creator_notes','triggers':'triggers','ignoreBudget':'ignore_budget'}
DEFAULT={'position':1,'excludeRecursion':False,'preventRecursion':False,'delayUntilRecursion':False,'probability':100,'useProbability':True,'depth':4,'selectiveLogic':0,'outletName':'','group':'','groupOverride':False,'groupWeight':100,'scanDepth':None,'caseSensitive':None,'matchWholeWords':None,'useGroupScoring':None,'automationId':'','role':0,'vectorized':False,'sticky':None,'cooldown':None,'delay':None,'triggers':[],'ignoreBudget':False}
DEFAULT.update({k:False for k in EXT if k.startswith('match') and k!='matchWholeWords'})
GENERATION={'normal','continue','impersonate','swipe','regenerate','quiet'}

def check_fields(e):
    errors=[]
    for k in ('vectorized','groupOverride','ignoreBudget','matchPersonaDescription','matchCharacterDescription','matchCharacterPersonality','matchCharacterDepthPrompt','matchScenario','matchCreatorNotes'):
        if k in e and type(e[k]) is not bool:errors.append((k,'Expected boolean'))
    for k in ('caseSensitive','matchWholeWords','useGroupScoring'):
        if k in e and e[k] is not None and type(e[k]) is not bool:errors.append((k,'Expected boolean or null'))
    for k in ('sticky','cooldown','delay','scanDepth'):
        if k in e and e[k] is not None and (type(e[k]) is not int or e[k]<0):errors.append((k,'Expected nonnegative integer or null'))
    for k in ('groupWeight','displayIndex'):
        if k in e and (type(e[k]) is not int or e[k]<0):errors.append((k,'Expected nonnegative integer'))
    v=e.get('delayUntilRecursion',False)
    if type(v) not in (int,bool) or v<0:errors.append(('delayUntilRecursion','Expected nonnegative recursion level or legacy boolean'))
    for k in ('outletName','automationId','group','comment'):
        if k in e and not isinstance(e[k],str):errors.append((k,'Expected string'))
    if 'triggers' in e and (not isinstance(e['triggers'],list) or any(not isinstance(x,str) or x not in GENERATION for x in e['triggers'])):errors.append(('triggers','Unknown generation trigger'))
    return errors

def _world(w):
    r=inspect(w)
    if r['kind']!='world-info' or not r['valid']:raise ValueError(r['findings'])
    return w['entries']

def _book(b):
    # Native inspect supports V2 numeric IDs; reject V3 behavior not mapped by this adapter.
    if not isinstance(b,dict):raise ValueError('Expected character_book object')
    card({'name':'Validation','character_book':b})
    return b['entries']

def _regex(k):
    k=k.strip()
    return k.startswith('/') and '/' in k[1:]
def _special(k):return _regex(k) or '{{' in k or not k.strip()
def _match(key,text,case=False,whole=False):
    key=key.strip()
    if not case:key,text=key.lower(),text.lower()
    if whole and len(key.split())==1:return re.search(r'(?<!\w)'+re.escape(key)+r'(?!\w)',text) is not None
    return key in text

def embed_book(w,name,portable=False):
    if not isinstance(name,str) or not name.strip():raise ValueError('Book name required')
    entries=_world(w);out=[];warnings=[]
    if set(w)-{'entries'}:raise ValueError('Additional world-level data requires manual reconciliation (including originalData)')
    for i,e in enumerate(entries.values()):
        unknown=set(e)-set(BASE)-set(EXT)-{'uid','disable','addMemo','extensions'}
        if unknown:raise ValueError(f'UID {e["uid"]}: unmapped fields {sorted(unknown)}')
        if e.get('extensions'):
            ext=e['extensions']
            if not isinstance(ext,dict) or any(v not in EXT.values() for v in ext):raise ValueError('Unmapped native extensions require manual reconciliation')
            for k,v in EXT.items():
                if v in ext and (k not in e or ext[v]!=e[k]):raise ValueError(f'UID {e["uid"]}: conflicting extension {v}')
        b={v:deepcopy(e[k]) for k,v in BASE.items() if k in e};b.update(id=e['uid'],enabled=not e.get('disable',False),extensions={})
        b.setdefault('secondary_keys',[]);b.setdefault('constant',False);b.setdefault('selective',False);b.setdefault('comment','')
        p=e['position'];b['position']='before_char' if p==0 else 'after_char'
        if portable:
            # Native controls without direct V2 equivalent must not disappear silently.
            differences=[k for k in EXT if k!='position' and k in e and e[k]!=DEFAULT.get(k,i if k=='displayIndex' else None)]
            if p not in (0,1) or differences or any(_special(k) for k in b['keys']+b['secondary_keys']):raise ValueError(f'UID {e["uid"]}: ST-specific behavior; use native mapping or adapt manually ({differences})')
            warnings.append(f'UID {e["uid"]}: target application matching/recursion defaults may differ')
        else:
            b['extensions']={v:deepcopy(e[k]) for k,v in EXT.items() if k in e}
        if 'addMemo' in e and e['addMemo']!=bool(b['comment']):warnings.append(f'UID {e["uid"]}: addMemo display flag is derived from comment on import')
        out.append(b)
    book={'name':name,'extensions':{},'entries':out};_book(book)
    return {'book':book,'warnings':warnings}

def extract_book(b):
    entries=_book(b);out={};warnings=[]
    extra=set(b)-{'name','description','extensions','entries','scan_depth','token_budget','recursive_scanning'}
    if extra or b.get('extensions'):raise ValueError('Unmapped book metadata requires manual reconciliation')
    if any(k in b for k in ('scan_depth','token_budget','recursive_scanning')):warnings.append('Book-wide scan/budget/recursion settings require manual application in SillyTavern; native import does not map them')
    if b.get('name') or b.get('description'):warnings.append('Book name/description are not native entry fields; retain original source')
    for i,e in enumerate(entries):
        uid=e.get('id',i)
        if type(uid) is not int or str(uid) in out:raise ValueError('Invalid or colliding numeric embedded ID')
        if set(e)-set(BASE.values())-{'id','enabled','position','extensions','use_regex'}:raise ValueError(f'UID {uid}: unmapped embedded fields')
        if 'use_regex' in e:
            if type(e['use_regex']) is not bool:raise ValueError(f'UID {uid}: expected boolean use_regex')
            if e['use_regex'] or any(_regex(k) for k in e['keys']+e.get('secondary_keys',[])):raise ValueError(f'UID {uid}: V3 regex/literal slash semantics require explicit adaptation')
            if re.search(r'(?m)^\s*@@',e['content']):raise ValueError(f'UID {uid}: V3 decorators require explicit semantic adaptation')
        ext=e['extensions']
        if set(ext)-set(EXT.values()):raise ValueError(f'UID {uid}: unmapped embedded extensions')
        if e.get('position','after_char') not in ('before_char','after_char'):raise ValueError('Unsupported embedded position')
        r={k:deepcopy(v) for k,v in DEFAULT.items()};r.update(uid=uid,displayIndex=i,keysecondary=[],constant=False,selective=False,comment='')
        r.update({k:deepcopy(e[v]) for k,v in BASE.items() if v in e});r['position']=0 if e.get('position')=='before_char' else 1
        r.update({k:deepcopy(ext[v]) for k,v in EXT.items() if v in ext and ext[v] is not None})
        r['disable']=not e['enabled'];r['addMemo']=bool(r['comment']);out[str(uid)]=r
    result={'entries':out};_world(result);return {'world':result,'warnings':warnings}

def audit_world(w):
    entries=[e for e in _world(w).values() if not e.get('disable')];findings=[];edges=[]
    def add(code,ids,message):findings.append({'code':code,'uids':ids,'message':message})
    for e in entries:
        uid=e['uid'];keys=e['key']+e.get('keysecondary',[])
        if any(not k.strip() for k in keys):add('empty-key',[uid],'Empty or whitespace key')
        if e.get('position')==7 and not e.get('outletName','').strip():add('missing-outlet',[uid],'Outlet has no name')
        if e.get('automationId'):add('external-automation',[uid],'Requires matching Quick Reply; no execution verified')
        if e.get('delayUntilRecursion') and e.get('excludeRecursion'):add('recursion-conflict',[uid],'Recursion-only entry also excludes recursion')
        if e.get('ignoreBudget'):add('budget-bypass',[uid],'Entry may bypass normal World Info budget')
        for f in entries:
            if e['uid']<f['uid']:
                if e['content'].strip() and e['content'].strip()==f['content'].strip():add('duplicate-content',[uid,f['uid']],'Identical enabled content; review duplicate injection')
                common={k.lower() for k in e['key'] if not _special(k)} & {k.lower() for k in f['key'] if not _special(k)}
                if common:add('shared-key',[uid,f['uid']],'Shared literal keys: '+', '.join(sorted(common))+'; review, not a proven conflict')
            if uid!=f['uid'] and not e.get('preventRecursion') and not f.get('excludeRecursion') and any(_match(k,e['content'],f.get('caseSensitive') or False,f.get('matchWholeWords') or False) for k in f['key'] if not _special(k)):
                edges.append((uid,f['uid']))
    graph={e['uid']:[] for e in entries}
    for a,b in edges:graph[a].append(b)
    # Reachability identifies potential cycles, not actual runtime activation.
    for a in graph:
        pending=list(graph[a]);seen=set()
        while pending:
            n=pending.pop()
            if n==a:add('recursion-cycle',[a],'Potential literal-key recursion cycle; runtime settings may prevent it');break
            if n not in seen:seen.add(n);pending.extend(graph[n])
    return {'coverage':'static candidates; no semantic contradiction or runtime guarantee','findings':findings,'recursion_edges':edges}

def preview(w,messages,*,scan_depth,case_sensitive=False,whole_words=False):
    if type(scan_depth) is not int or scan_depth<0 or type(case_sensitive) is not bool or type(whole_words) is not bool or not isinstance(messages,list) or any(not isinstance(x,str) for x in messages):raise ValueError('Explicit scan depth and chronological string messages required')
    candidates=[];unknown=[]
    for e in _world(w).values():
        if e.get('disable'):continue
        uid=e['uid'];keys=e['key']+e.get('keysecondary',[])
        # Some community exports carry inert legacy metadata. Only exact False is
        # admitted for literal preview; slash-delimited keys still need runtime review.
        extra=set(e)-set(BASE)-set(EXT)-{'uid','disable','addMemo','extensions'}
        if e.get('useRegex') is False:extra.discard('useRegex')
        unsupported=any(_special(k) for k in keys) or any(e.get(k) for k in ('vectorized','group','sticky','cooldown','delayUntilRecursion','triggers','automationId','characterFilterNames','characterFilterTags','characterFilterExclude','characterFilter','matchPersonaDescription','matchCharacterDescription','matchCharacterPersonality','matchCharacterDepthPrompt','matchScenario','matchCreatorNotes')) or (e.get('useProbability',True) and e.get('probability',100)!=100) or re.search(r'(?m)^\s*@@',e['content']) or bool(extra) or bool(e.get('extensions'))
        if unsupported:unknown.append({'uid':uid,'reason':'Requires runtime settings/state or unsupported trigger syntax'});continue
        if len(messages)<(e.get('delay') or 0):continue
        d=e.get('scanDepth');d=scan_depth if d is None else d
        text='\n'.join(messages[-d:]) if d else ''
        c=e.get('caseSensitive');c=case_sensitive if c is None else c
        m=e.get('matchWholeWords');m=whole_words if m is None else m
        def matches(k):return _match(k,text,c,m)
        if e.get('constant'):candidates.append(uid);continue
        if not any(matches(k) for k in e['key']):continue
        s=[matches(k) for k in e.get('keysecondary',[])]
        if not e.get('selective') or not s or [any(s),not all(s),not any(s),all(s)][e.get('selectiveLogic',0)]:candidates.append(uid)
    return {'coverage':'first-pass literal candidates only; no recursion, budget, name prefixes, prompt assembly or group selection; Python word boundary approximation','candidates':candidates,'undetermined':unknown}

def preview_stack(books,messages,*,scan_depth,case_sensitive=False,whole_words=False):
    """Count original content in independent first-pass previews, never assemble a prompt."""
    if type(books) is not dict or not 1<=len(books)<=128 or any(type(k) is not str or not k.strip() for k in books):
        raise ValueError('Expected 1–128 explicitly named World Info sources (local review bound)')
    categories=('inventory','candidate','undetermined','not_selected','disabled','enabled_constant','constant_candidate')
    def empty():return {k:{'entries':0,'characters':0,'utf8_bytes':0} for k in categories}
    totals=empty();reports=[]
    for name,w in books.items():
        r=preview(w,messages,scan_depth=scan_depth,case_sensitive=case_sensitive,whole_words=whole_words)
        candidates=set(r['candidates']);unknown={x['uid'] for x in r['undetermined']};volume=empty()
        for e in w['entries'].values():
            uid=e['uid'];disabled=e.get('disable',False);content=e['content']
            counts={'entries':1,'characters':len(content),'utf8_bytes':len(content.encode('utf-8'))}
            bucket='disabled' if disabled else 'candidate' if uid in candidates else 'undetermined' if uid in unknown else 'not_selected'
            groups=['inventory',bucket]
            if not disabled and e.get('constant'):
                groups.append('enabled_constant')
                if uid in candidates:groups.append('constant_candidate')
            for k in groups:
                for metric,value in counts.items():volume[k][metric]+=value;totals[k][metric]+=value
        reports.append({'book':name,**r,'volume':volume})
    return {'coverage':'Independent first-pass literal previews; content-only Unicode code points and UTF-8 bytes, not actual prompt size or token counts. Constant categories overlap the main partition. No deduplication, shared budget, ordering, recursion, runtime settings or assembly inferred. Not-selected is local to these explicit inputs.',
            'settings':{'scan_depth':scan_depth,'case_sensitive':case_sensitive,'whole_words':whole_words},
            'books':reports,'totals':totals,'token_count':None,'native_verified':False}
