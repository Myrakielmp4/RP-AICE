"""SpicyChat lore analysis and explicit, non-native retrieval model.
No content is executed. All reports use zero-based entry/message indices.
"""
import re
import unicodedata
from collections import defaultdict
from copy import deepcopy
from native import validate_draft

MAX_MESSAGES=200
MAX_TEXT=100_000
MAX_KEYS=20_000
MAX_WITNESSES=100


def _own(d,kind):
    d=validate_draft(d)
    if d['target']!='spicychat' or d['kind']!=kind:
        raise ValueError('Expected SpicyChat '+kind+' worksheet')
    return d['sections']


def _norm(text,case_sensitive=False):
    text=unicodedata.normalize('NFC',text)
    return text if case_sensitive else text.casefold()


def _key(k):
    if k!=k.strip() or len(k)>512:
        raise ValueError('Local model requires trimmed keywords of at most 512 characters')
    if k in ('{{user}}','{{char}}'):
        return 'macro', k
    if '{{' in k or '}}' in k or k.startswith('/'):
        raise ValueError('Unsupported macro or regex-like key')
    if '*' in k:
        if k.count('*')!=1 or len(k)<2 or not (k.startswith('*') or k.endswith('*')):
            raise ValueError('Only single leading or trailing wildcards are modelled')
        base=k.strip('*')
        if not re.fullmatch(r'\w+',base):
            raise ValueError('Local wildcard model requires a single word fragment')
        return ('suffix' if k.startswith('*') else 'prefix'),base
    return 'literal',k


def _compile(k, names, case_sensitive):
    mode,base=_key(k)
    if mode=='macro':
        base=names.get(base)
        if not isinstance(base,str) or not base.strip():raise ValueError('Macro requires a nonempty actor name: '+k)
        mode='literal'
    base=_norm(base,case_sensitive)
    # Explicit model, not an assertion about undocumented native word boundaries.
    left=r'(?<!\w)' if re.match(r'\w',base[0]) else ''
    right=r'(?!\w)' if re.match(r'\w',base[-1]) else ''
    if mode=='prefix':return re.compile(left+re.escape(base)+r'\w*'+right)
    if mode=='suffix':return re.compile(left+r'\w*'+re.escape(base)+right)
    return re.compile(left+re.escape(base)+right)


def _finding(code,severity,detail,**kwargs):
    return dict(code=code,severity=severity,detail=detail,**kwargs)


def _result(findings,**kwargs):
    return dict(native_verified=False,blocking=any(f['severity']=='blocker' for f in findings),findings=findings,**kwargs)


def body_volume(values):
    rows=list(values)
    return {'entries':len(rows),'body_chars':sum(len(v) for v in rows),
            'body_utf8_bytes':sum(len(v.encode('utf-8')) for v in rows),
            'body_utf16_units':sum(len(v.encode('utf-16-le'))//2 for v in rows)}


def audit_lore(d):
    entries=_own(d,'lorebook')['entries'];findings=[]
    by_key=defaultdict(set);by_body=defaultdict(list);by_normalized=defaultdict(list);by_name=defaultdict(list)
    literals={};wildcards={}
    total=sum(len(e['keywords']) for e in entries)
    if total>MAX_KEYS:raise ValueError('Local analysis keyword cap exceeded')
    for i,e in enumerate(entries):
        by_body[e['content']].append(i)
        by_normalized[_norm(' '.join(e['content'].split()))].append(i)
        by_name[_norm(e['name'].strip())].append(i)
        seen=set()
        for k in e['keywords']:
            try:mode,base=_key(k)
            except ValueError as exc:
                findings.append(_finding('unsupported-key','blocker',str(exc),entry=i,keyword=k));continue
            nk=_norm(k)
            if nk in seen:findings.append(_finding('duplicate-key','minor','Equivalent keys under local case-folding',entry=i,keyword=k))
            seen.add(nk);by_key[nk].add(i)
            if mode=='literal':literals.setdefault(_norm(base),set()).add(i)
            if mode in ('prefix','suffix'):wildcards.setdefault(nk,set()).add(i)
            if mode=='macro':findings.append(_finding('macro-review','minor','Actor name frequency may activate entry frequently',entry=i,keyword=k))
    for mapping,code,detail in [(by_body,'duplicate-content','Exact original body text; review intended scope'),(by_name,'duplicate-name','Equivalent entry labels'),(by_key,'shared-key','Shared key activates multiple entries under local matching')]:
        for v,ids in mapping.items():
            if len(ids)>1:findings.append(_finding(code,'moderate' if code=='duplicate-content' else 'minor',detail,entries=sorted(ids),**({'keyword':v} if code=='shared-key' else {})))
    for ids in by_normalized.values():
        if len({entries[i]['content'] for i in ids})>1:
            findings.append(_finding('normalized-content-match','minor','Distinct bodies match after NFC, whitespace and case normalization; review meaning',entries=ids))
    # Bounded deterministic witness scan; no quadratic unbounded wildcard expansion.
    witnesses=0;examined=0;truncated=False
    for k,ids in wildcards.items():
        pattern=_compile(k,{},False)
        for text,lids in literals.items():
            examined+=1
            if examined>100_000 or witnesses>=MAX_WITNESSES:truncated=True;break
            if len(ids|lids)>1 and pattern.search(text):
                findings.append(_finding('overlap-witness','minor','Literal key also activates wildcard in local model',entries=sorted(ids|lids),keyword=k,witness=text));witnesses+=1
        if truncated:break
    return _result(findings,context_inventory={'stored':body_volume(e['content'] for e in entries),'scope':'Original body lengths, not actual prompt costs'},entry_count=len(entries),keyword_count=total,content_utf16=sum(len(e['content'].encode('utf-16-le'))//2 for e in entries),overlap_scan_truncated=truncated,overlap_scope='Literal/wildcard witnesses only; not exhaustive, macros need actor names.',semantic_review_required=True)


def simulate(req):
    allowed={'lorebook','messages','character_name','user_name','case_sensitive','budget_tokens','entry_tokens','expected'}
    if not isinstance(req,dict) or set(req)-allowed:raise ValueError('Unknown simulation request fields')
    entries=_own(req.get('lorebook'),'lorebook')['entries'];messages=req.get('messages')
    if not isinstance(messages,list) or not 1<=len(messages)<=MAX_MESSAGES:raise ValueError('Local model requires 1–200 messages')
    for m in messages:
        if not isinstance(m,dict) or set(m)!={'role','text'} or m['role'] not in ('user','assistant') or not isinstance(m['text'],str) or len(m['text'])>MAX_TEXT:raise ValueError('Expected user/assistant text messages within local limit')
    if sum(len(m['text']) for m in messages)>500_000:raise ValueError('Local simulation text cap exceeded')
    cs=req.get('case_sensitive',False)
    if type(cs) is not bool:raise ValueError('case_sensitive must be boolean')
    names={'{{user}}':req.get('user_name'),'{{char}}':req.get('character_name')}
    for name in names.values():
        if name is not None and (not isinstance(name,str) or not name.strip() or len(name)>512):raise ValueError('Invalid actor name')
    budget=req.get('budget_tokens');tokens=req.get('entry_tokens')
    if budget is not None and (type(budget) is not int or budget<=0):raise ValueError('budget_tokens must be positive integer')
    if tokens is not None and (not isinstance(tokens,list) or len(tokens)!=len(entries) or any(type(t) is not int or t<0 for t in tokens)):raise ValueError('Supply one nonnegative token count per entry')
    if sum(len(e['keywords']) for e in entries)>MAX_KEYS:raise ValueError('Local model keyword cap exceeded')
    patterns=[[(k,_compile(k,names,cs)) for k in e['keywords']] for e in entries]
    # Search each actual message once. No lore-body recursion. Bound matching work.
    if len(messages)*sum(map(len,patterns))>1_000_000 or sum(len(m['text']) for m in messages)*sum(map(len,patterns))>50_000_000:raise ValueError('Local matching work cap exceeded')
    hits=[]
    for m in messages:
        text=_norm(m['text'],cs);hit={}
        for i,ps in enumerate(patterns):
            keys=[k for k,p in ps if p.search(text)]
            if keys:hit[i]=keys
        hits.append(hit)
    turns=[]
    for at in range(len(messages)):
        start=max(0,at-3);evidence=defaultdict(list)
        for j in range(start,at+1):
            for i,keys in hits[j].items():evidence[i].append({'message':j,'keywords':keys})
        candidates=sorted(evidence);total=sum(tokens[i] for i in candidates) if tokens is not None else None
        selected=omitted=None
        if budget is not None and tokens is not None:
            selected=[];omitted=[];remaining=budget
            for i in candidates:
                if tokens[i]<=remaining:selected.append(i);remaining-=tokens[i]
                else:omitted.append(i)
        candidate_ids=set(candidates)
        volume={'candidates':body_volume(entries[i]['content'] for i in candidates),'untriggered':body_volume(e['content'] for i,e in enumerate(entries) if i not in candidate_ids),'selected':None if selected is None else body_volume(entries[i]['content'] for i in selected),'omitted':None if omitted is None else body_volume(entries[i]['content'] for i in omitted)}
        turns.append(dict(context_volume=volume,at=at,window_start=start,candidates=candidates,evidence=dict(evidence),candidate_tokens=total,over_budget=total>budget if total is not None and budget is not None else None,selected_model=selected,omitted_model=omitted,native_verified=False))
    checks=[];expected=req.get('expected',[])
    if not isinstance(expected,list):raise ValueError('Expected checks array')
    for c in expected:
        if not isinstance(c,dict) or set(c)!={'at','candidates'} or type(c['at']) is not int or not 0<=c['at']<len(turns):raise ValueError('Invalid expected check index or fields')
        want=c['candidates']
        if not isinstance(want,list) or any(type(i) is not int or not 0<=i<len(entries) for i in want) or len(set(want))!=len(want):raise ValueError('Invalid expected candidate indices')
        actual=turns[c['at']]['candidates'];checks.append(dict(at=c['at'],expected=sorted(want),actual=actual,passed=sorted(want)==actual))
    return dict(native_verified=False,complete_prompt_budget=False,zero_cost_entries=None if tokens is None else [i for i,t in enumerate(tokens) if t==0],context_inventory={'stored':body_volume(e['content'] for e in entries),'scope':'Original source bodies; no rendered macro or measured prompt claim'},model='spicychat-window-local/v1',assumptions=['NFC and case-folded matching unless case_sensitive=true; word boundaries and exact phrases modelled locally','Four actual messages only; no extra sticky timer inferred from approximate two-turn description','Budget selection uses greedy worksheet order for illustration, not documented native ranking','Token counts are caller-supplied; excludes injection overhead'],turns=turns,checks=checks,passed=all(c['passed'] for c in checks) if checks else None)


def review_character(d):
    s=_own(d,'character');findings=[];openings=s['openings'];seen={};normalized_seen={}
    for i,text in enumerate(openings):
        normalized=_norm(' '.join(text.split()))
        if text in seen:findings.append(_finding('duplicate-opening','moderate','Exact duplicate alternative opening',openings=[seen[text],i]))
        else:
            if normalized in normalized_seen:findings.append(_finding('normalized-opening-match','minor','Distinct alternative opening matches after normalization',openings=[normalized_seen[normalized],i]))
            seen[text]=i
        normalized_seen.setdefault(normalized,i)
        # Heuristic only: quotation, conditional, and second-person narration need human review.
        if re.search(r'(?:\byou|\{\{user\}\})\s+(?:(?:decide|feel|think|say|walk|nod|agree|accept|choose|realize|want)s?|decided|felt|thought|said|walked|nodded|chose|must)\b',text,re.I):
            findings.append(_finding('agency-review','minor','Potential player action/thought attribution; inspect context and quotations',opening=i))
    if not s.get('personality','').strip():findings.append(_finding('personality-review','minor','Check explicit motives, behavior and voice in editor'))
    if not s.get('premise','').strip():findings.append(_finding('scenario-review','minor','Check scene, stakes and player role'))
    return _result(findings,semantic_review_required=True,opening_count=len(openings),checks_required=['canon and contradictions','NPC motives and consistency','player agency','dialogue voice','scene and alternatives','publication versus private data','native context and model behavior'])


def audit_bundle(req):
    if not isinstance(req,dict) or set(req)-{'character','lorebooks','visibility','selected_opening','standalone_notes'}:raise ValueError('Invalid bundle fields')
    char=req.get('character');s=_own(char,'character');books=req.get('lorebooks',[]);visibility=req.get('visibility','unknown');index=req.get('selected_opening')
    if not isinstance(books,list) or visibility not in ('private','public','unlisted','unknown'):raise ValueError('Invalid attachments or visibility')
    findings=review_character(char)['findings'];reports=[audit_lore(b) for b in books]
    standalone='standalone_notes' in req
    if not standalone and len(books)>1:findings.append(_finding('attachment-count','blocker','Documentation supports one attached lorebook'))
    if not standalone and books and visibility!='private':findings.append(_finding('visibility','blocker','Documented lore attachment requires private character; confirm actual editor'))
    if type(index) is not int or not 0<=index<len(s['openings']):findings.append(_finding('opening-index','blocker','Explicit valid opening selection required for editorial transfer'))
    coverage=None;fields=None
    if standalone:
        fields,coverage=_standalone_fields(s,index if type(index) is int and 0<=index<len(s['openings']) else 0,books,req['standalone_notes'])
        if coverage['placed']:findings.append(_finding('standalone-fixed-lore','moderate','Selected bodies become fixed text; conditional activation is not retained',notes=list(coverage['placed'])))
        if coverage['unplaced']:findings.append(_finding('standalone-unplaced-lore','moderate','Source notes remain unplaced; review essentiality before delivery',notes=coverage['unplaced']))
    findings.extend(_editor_field_findings(s,index,fields))
    fixed=[s[k] for k in ('description','personality','premise','instructions') if s.get(k,'').strip()]
    normalized_fixed={_norm(' '.join(v.split())) for v in fixed}
    for j,b in enumerate(books):
        for i,e in enumerate(b['sections']['entries']):
            if e['content'] in fixed:findings.append(_finding('core-lore-duplicate','moderate','Exact original body match between character and lore source; injection not established',book=j,entry=i))
            elif _norm(' '.join(e['content'].split())) in normalized_fixed:findings.append(_finding('core-lore-normalized-match','minor','Distinct normalized core/lore body match; review meaning',book=j,entry=i))
        for f in reports[j]['findings']:
            row=dict(f,book=j)
            if standalone:
                row['source_only']=True
                if row['severity']=='blocker':
                    row['severity']='moderate'
                    row['detail']+='; source-only note is not being attached or simulated'
            findings.append(row)
    return _result(findings,semantic_review_required=True,attachment_count=0 if standalone else len(books),source_book_count=len(books),standalone_note_coverage=coverage,visibility=visibility,selected_opening=index,scope='Editorial bundle review; no native publication or import')


def _editor_fields(s,index):
    return {'name':s.get('character_name',s['title']),
            'title':s['title'],
            'personality':'\n\n'.join(s[k] for k in ('description','personality') if s.get(k,'').strip()),
            'greeting':s['openings'][index], 'scenario':s.get('premise',''),
            'example_dialogue':'\n\n'.join(s.get('examples',[]))}


def _standalone_fields(s,index,books,mapping):
    # Source indices are local positions, not portable native identifiers.
    notes={str(j)+'/'+str(i):e for j,b in enumerate(books) for i,e in enumerate(_own(b,'lorebook')['entries'])}
    if not isinstance(mapping,dict) or any(k not in notes or v not in ('personality','scenario') for k,v in mapping.items()):
        raise ValueError('standalone_notes requires known book/entry indices and personality or scenario')
    fields=_editor_fields(s,index);placed={}
    for k,e in notes.items():
        if k not in mapping:continue
        field=mapping[k];block=e['name']+':\n'+e['content']
        fields[field]='\n\n'.join(v for v in (fields[field],block) if v)
        placed[k]=field
    unplaced=[k for k in notes if k not in placed]
    coverage={'placed':placed,'unplaced':unplaced,'conditional_became_fixed':list(placed),
              'all_source_notes_placed':not unplaced,'native_activation_preserved':False,
              'placed_volume':body_volume(notes[k]['content'] for k in placed),
              'unplaced_volume':body_volume(notes[k]['content'] for k in unplaced)}
    return fields,coverage


def _editor_field_findings(s,index,fields=None):
    # Conservative UTF-16 counts, as for lore entries; native Unicode counting is unverified.
    if fields is None:fields=_editor_fields(s,index if type(index) is int and 0<=index<len(s['openings']) else 0)
    findings=[]
    for key,minimum,maximum in [('name',3,20),('title',3,100),('personality',1,5000)]:
        value=fields[key];count=len(value.encode('utf-16-le'))//2
        if len(value.strip())<minimum or count>maximum:
            findings.append(_finding(key+'-length','blocker',f'Documented {key} range {minimum}–{maximum}; revise without truncation (conservative UTF-16 count)',field=key,count=count))
    if any(not (c.isalpha() or c.isnumeric() or c in ' -_') for c in fields['name']):
        findings.append(_finding('name-characters','blocker','Name guide permits letters, numbers, spaces, dashes and underscores; verify any disputed Unicode character',field='name'))
    for i,opening in enumerate(s['openings']):
        count=len(opening.encode('utf-16-le'))//2
        if count>2000:
            selected=type(index) is int and i==index
            findings.append(_finding('greeting-length' if selected else 'alternate-greeting-length','blocker' if selected else 'moderate','Documented greeting maximum 2000; preserve original and revise before selecting this opening',opening=i,count=count))
    return findings


def plan_editor_bundle(req):
    """Prepare manual field transfer; never claim an import or silently discard data."""
    report=audit_bundle(req)
    standalone='standalone_notes' in req
    books=req.get('lorebooks',[])
    source_books=deepcopy(books) if standalone else []
    if report['blocking']:
        return dict(report,editor_fields=None,standalone_source_books=source_books,scope='Blocked editorial transfer; correct findings first')
    char=req['character'];s=char['sections'];index=req['selected_opening']
    fields=_standalone_fields(s,index,books,req['standalone_notes'])[0] if standalone else _editor_fields(s,index)
    mapped={'title','character_name','description','personality','openings','premise','examples'}
    return dict(report,editor_fields=fields,
                retained_openings=[{'index':i,'text':t} for i,t in enumerate(s['openings']) if i!=index],
                unmapped_sections={k:v for k,v in s.items() if k not in mapped},
                review_only=deepcopy(char['review_only']),lorebook_worksheets=[] if standalone else deepcopy(books),standalone_source_books=source_books,
                review_required=['Verify actual field names, limits, visibility and greeting choice in editor.',
                                 'Review all unmapped sections and review-only metadata; do not paste them automatically.',
                                 'Check dialogue delimiters, title, classification and native lore behavior; publication notes have no verified direct field.',
                                 'Review all standalone placements, unplaced facts and disclosure before delivery; fixed text does not retain keyword activation.'],
                scope='Manual editorial transfer only; no native import, publication or equivalence claim')
