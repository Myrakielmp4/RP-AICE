"""Read-only coverage audit. Counts exact identities, not narrative equivalence."""

def coverage(source,model):
    chapters=source.get('content')
    if not isinstance(chapters,list):raise ValueError('Expected source chapters')
    expected={f'{model.spec["sectors"][e["sector"]-1]} | {e["name"]}':i for i,e in model.items.items()}
    seen={};context=[]
    for ch in chapters:
        if not isinstance(ch,dict) or not isinstance(ch.get('title'),str) or not isinstance(ch.get('text'),str):raise ValueError('Invalid source chapter')
        title=ch['title']
        if ch['text'].startswith('Type and statistics:\n'):
            if title not in expected or title in seen:raise ValueError('Unknown or duplicate catalog identity: '+title)
            seen[title]=expected[title]
        else:context.append(title)
    if set(seen)!=set(expected):raise ValueError('Incomplete catalog identity coverage')
    blocked=sorted(i for i,e in model.items.items() if e['review_required'])
    return {'source_chapters':len(chapters),'catalog_matches':len(seen),'other_source_chapters':len(context),'eligible_count':len(seen)-len(blocked),'blocked_ids':blocked,'full_canon_restored':False,'native_verified':False,'scope':'Exact identity inventory only. Does not certify narrative coverage, module completeness or gameplay.'}


def chapter_fingerprint(chapter):
    """Bind a review to the exact title and text, not merely a title match."""
    import hashlib,json
    if not isinstance(chapter,dict) or not all(isinstance(chapter.get(k),str) and chapter[k].strip() for k in ('title','text')):
        raise ValueError('Invalid source chapter')
    return hashlib.sha256(json.dumps([chapter['title'],chapter['text']],ensure_ascii=False,separators=(',',':')).encode('utf-8')).hexdigest()


def context_review(source,context,plan):
    """Validate an explicit human/author review ledger; not a semantic classifier."""
    if not isinstance(source,dict) or not isinstance(source.get('content'),list) or not isinstance(plan,dict):
        raise ValueError('Invalid review inputs')
    expected={}
    for ch in source['content']:
        fingerprint=chapter_fingerprint(ch)
        if ch['text'].startswith('Type and statistics:\n'):continue
        if ch['title'] in expected:raise ValueError('Duplicate context title')
        expected[ch['title']]=fingerprint
    if set(plan)!=set(expected):raise ValueError('Context review must cover exact source inventory')
    targets=set()
    for role,rows in [('common',context['common_chapters']),('master',context['master']['chapters']),('breaker',context['breaker']['chapters'])]:
        for ch in rows:
            chapter_fingerprint(ch)
            target=role+':'+ch['title']
            if target in targets:raise ValueError('Duplicate target chapter')
            targets.add(target)
    counts={'covered':0,'partial':0,'pending':0}
    for title,row in plan.items():
        if not isinstance(row,dict) or set(row)!={'sha256','status','targets','reason'} or row['sha256']!=expected[title]:raise ValueError('Stale or malformed review: '+title)
        status=row['status'];refs=row['targets']
        if not isinstance(status,str) or status not in counts or not isinstance(refs,list) or any(not isinstance(x,str) or x not in targets for x in refs) or len(set(refs))!=len(refs) or not isinstance(row['reason'],str) or not row['reason'].strip():raise ValueError('Invalid disposition: '+title)
        if (status=='pending')!= (not refs):raise ValueError('Review disposition/target mismatch: '+title)
        counts[status]+=1
    return {'context_count':len(expected),'counts':counts,'complete':bool(expected) and counts['covered']==len(expected),'native_verified':False,'scope':'Explicit chapter review and reference integrity only; not automatic semantic or gameplay certification.'}


def bind_review_targets(context,plan):
    """Fingerprint the actual review targets, including unreferenced additions.

    Authoring operation only: rebinding is not evidence of a new semantic review.
    """
    from .game_save import digest
    targets={}
    for role,rows in [('common',context['common_chapters']),('master',context['master']['chapters']),('breaker',context['breaker']['chapters'])]:
        for ch in rows:
            fingerprint=chapter_fingerprint(ch);key=role+':'+ch['title']
            if key in targets:raise ValueError('Duplicate target chapter')
            targets[key]=fingerprint
    return {'schema':'spaice.context-target-binding/v1','plan_sha256':digest(plan),'target_sha256':targets}


def verify_bound_review(source,context,plan,binding):
    """Reject stale target text or review dispositions, as well as changed sources."""
    report=context_review(source,context,plan)
    if bind_review_targets(context,plan)!=binding:raise ValueError('Stale target or review binding; explicit re-review required')
    return dict(report,target_hashes_verified=True)


def verify_compiled_context(context,lots):
    """Check reviewed common and role text in actual compiled Lorebook payloads."""
    expected={r:{c['title']:chapter_fingerprint(c) for c in context[r]['chapters']} for r in ('master','breaker')}
    shared={c['title']:chapter_fingerprint(c) for c in context['common_chapters']}
    if shared.keys() & (expected['master'].keys()|expected['breaker'].keys()) or expected['master'].keys() & expected['breaker'].keys():raise ValueError('Ambiguous reviewed role context titles')
    if set(lots)!={'master','breaker'}:raise ValueError('Expected two separate role lots')
    counts={}
    for role,other in [('master','breaker'),('breaker','master')]:
        actual={}
        for ch in lots[role]['lorebook']['content']:
            f=chapter_fingerprint(ch)
            if ch['title'] in actual:raise ValueError('Duplicate compiled chapter: '+ch['title'])
            actual[ch['title']]=f
        want={**shared,**expected[role]}
        if any(actual.get(k)!=v for k,v in want.items()) or actual.keys()&expected[other].keys():raise ValueError('Missing, changed or wrong-role compiled context: '+role)
        counts[role]=len(want)
    return counts
