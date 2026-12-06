"""Assistant-side conservation audit. No automatic rewriting or semantic/native certification."""
from collections import defaultdict
from editorial_revision import digest

SCHEMA = 'rp-aice.information-retention/v1'
METHODS = {'exact', 'reformulated', 'deduplicated', 'mechanic', 'unresolved'}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def text(v):
    return isinstance(v, str) and bool(v.strip())


def shape(v, keys):
    require(isinstance(v, dict) and set(v) == set(keys.split()), 'Expected exactly: '+keys)


def inventory(bundle):
    """All JSON leaf paths including null, false, zero, empty containers and empty text."""
    shape(bundle, 'complete resources')
    resources = bundle['resources']
    require(type(bundle['complete']) is bool and isinstance(resources, dict) and len(resources) <= 1024, 'Invalid bundle')
    leaves = {}
    def walk(r, p, v, depth):
        require(depth <= 64 and len(leaves) < 40000, 'Local inventory bound exceeded')
        if isinstance(v, dict) and v:
            for k, item in v.items():
                require(isinstance(k, str), 'Expected JSON object key')
                walk(r, p+'/'+k.replace('~','~0').replace('/','~1'), item, depth+1)
        elif isinstance(v, list) and v:
            for i, item in enumerate(v):
                walk(r, p+'/'+str(i), item, depth+1)
        else:
            require(v is None or isinstance(v,(str,bool,int,float,list,dict)), 'Expected JSON value')
            leaves[r,p] = v
    for r, obj in resources.items():
        shape(obj,'scope audience cases payload')
        require(text(r) and text(obj['scope']) and text(obj['audience']), 'Missing stable resource, scope or audience')
        c=obj['cases']
        require(isinstance(c,list) and len(c)<=256 and all(text(x) for x in c) and len(c)==len(set(c)), 'Invalid declared availability cases')
        walk(r,'',obj['payload'],0)
    return leaves


def locate(ref, leaves):
    shape(ref,'resource path start end')
    require(text(ref['resource']) and isinstance(ref['path'],str),'Invalid reference')
    key=ref['resource'],ref['path'];require(key in leaves,'Missing referenced leaf')
    val=leaves[key];a,b=ref['start'],ref['end']
    if a is None and b is None:
        return key, (0,len(val)) if isinstance(val,str) and val else None, val
    require(isinstance(val,str) and type(a) is int and type(b) is int and 0<=a<b<=len(val),'Invalid text span')
    return key,(a,b),val[a:b]


def equal(a,b):
    return type(a) is type(b) and digest(a)==digest(b)


def ancestry(bundle, key):
    """Record parent container kinds and ordered array indices for exact mappings."""
    value=bundle['resources'][key[0]]['payload']; result=[]
    for token in key[1].split('/')[1:]:
        part=token.replace('~1','/').replace('~0','~')
        if isinstance(value,list):
            index=int(part);result.append(('array',index,len(value)));value=value[index]
        else:
            result.append(('object',));value=value[part]
    return result


def audit(request):
    """Check every supplied source leaf/span and declared use-case. Review attestations are not proof."""
    shape(request,'schema source candidate source_sha256 candidate_sha256 mappings')
    require(request['schema']==SCHEMA,'Invalid schema')
    s,t=request['source'],request['candidate']
    require(digest(s)==request['source_sha256'] and digest(t)==request['candidate_sha256'],'Stale bundle digest')
    source,target=inventory(s),inventory(t)
    require(bool(source),'Empty source inventory')
    rows=request['mappings'];require(isinstance(rows,list) and len(rows)<=50000,'Invalid mapping list')
    findings=[]; seen=defaultdict(list); used=defaultdict(list); dispositions=defaultdict(int); moved=0
    target_claims=defaultdict(lambda: defaultdict(list)); ordered=defaultdict(list)
    def flag(code,severity,**detail):findings.append(dict(code=code,severity=severity,**detail))
    for i,r in enumerate(rows):
        shape(r,'source targets method reviewed reason')
        method=r['method'];require(isinstance(method,str) and method in METHODS and type(r['reviewed']) is bool and text(r['reason']),'Invalid disposition or missing review reason')
        sk,span,sv=locate(r['source'],source);seen[sk].append(span);dispositions[method]+=1
        targets=r['targets'];require(isinstance(targets,list) and len(targets)<=256,'Invalid targets')
        if method=='unresolved':
            require(not targets,'Unresolved mapping must not claim destinations')
            flag('unresolved_source','blocked',row=i,source=list(sk));continue
        require(bool(targets),'Missing destination')
        sm=s['resources'][sk[0]];sc=set(sm['cases']);tc=set();distinct=set();row_moved=False;target_cases=[]
        for dest in targets:
            tk,ts,tv=locate(dest,target)
            ident=(tk,ts);require(ident not in distinct,'Duplicate destination reference');distinct.add(ident)
            used[tk].append(ts)
            if method in {'exact','deduplicated'}:
                target_claims[tk][ts].append(method)
                if span is not None and ts is not None and method=='exact':
                    ordered[sk,tk].append((span,ts))
            tm=t['resources'][tk[0]];tc.update(tm['cases']);target_cases.append(set(tm['cases']))
            row_moved |= sk!=tk
            if sm['scope']!=tm['scope'] or sm['audience']!=tm['audience']:
                flag('scope_or_audience_changed','blocked',row=i,target=list(tk))
            if method in {'exact','deduplicated'}:
                if not equal(sv,tv):flag('literal_or_type_changed','blocked',row=i,target=list(tk))
                if [x for x in ancestry(s,sk) if x[0]=='array'] != [x for x in ancestry(t,tk) if x[0]=='array']:
                    flag('ordered_structure_review_pending','provisional',row=i,target=list(tk))
            elif method=='reformulated' and not (isinstance(sv,str) and isinstance(tv,str)):
                flag('nontext_reformulation','blocked',row=i,target=list(tk))
            elif (isinstance(sv,str) and not sv.strip()) or (isinstance(tv,str) and not tv.strip()):
                flag('empty_rewrite','blocked',row=i,target=list(tk))
        if row_moved:moved+=1
        if sc!=tc:flag('availability_changed','blocked',row=i,missing=sorted(sc-tc),extra=sorted(tc-sc))
        if method in {'reformulated','mechanic'}:
            # The pieces of a nonliteral mapping may be complementary rather than interchangeable.
            # Do not credit their union when no declared case has the whole replacement.
            common=set.intersection(*target_cases)
            if sc-common:flag('joint_availability_unproven','blocked',row=i,missing=sorted(sc-common))
            flag('semantic_or_functional_review_required','provisional',row=i)
        if not r['reviewed']:flag('review_pending','provisional',row=i)
    # Distinct exact source claims cannot silently consume the same occurrence.
    # Explicit same-span deduplication remains a declared review, not semantic proof.
    for key,claims in target_claims.items():
        reused=any(methods.count('exact')>1 for methods in claims.values())
        cursor=0
        for a,b in sorted(x for x in claims if x is not None):
            if a<cursor:reused=True
            cursor=max(cursor,b)
        if reused:flag('target_reuse_review_pending','provisional',target=list(key))
    for (sk,tk),pairs in ordered.items():
        # Several copies of one source span do not establish an inversion.
        positions=defaultdict(list)
        for span,ts in pairs:positions[span].append(ts[0])
        last=-1
        for span,starts in sorted(positions.items()):
            if min(starts)<last:
                flag('text_order_review_pending','provisional',source=list(sk),target=list(tk));break
            last=max(last,max(starts))
    def gaps(key,value,spans,source_side):
        if not isinstance(value,str) or not value:
            require(all(x is None for x in spans),'Invalid scalar span')
            if source_side:require(len(spans)<=1,'Duplicate source leaf')
            return [] if spans else [None]
        cursor=0;missing=[]
        for a,b in sorted(spans):
            if source_side:require(a>=cursor,'Overlapping source spans')
            if a>cursor:missing.append([cursor,a])
            cursor=max(cursor,b)
        if cursor<len(value):missing.append([cursor,len(value)])
        return missing
    for k,v in source.items():
        missing=gaps(k,v,seen[k],True)
        if missing:flag('unmapped_source','blocked',source=list(k),unmapped_spans=missing)
    for k,v in target.items():
        missing=gaps(k,v,used[k],False)
        if missing:flag('unmapped_candidate','provisional',target=list(k),unmapped_spans=missing)
    if not s['complete'] or not t['complete']:flag('incomplete_inventory','provisional')
    status='blocked' if any(f['severity']=='blocked' for f in findings) else 'provisional' if findings else 'mapped_reviewed'
    return {'status':status,'source_sha256':request['source_sha256'],'candidate_sha256':request['candidate_sha256'],'source_leaves':len(source),'candidate_leaves':len(target),'mappings':len(rows),'dispositions':dict(dispositions),'relocated_mappings':moved,'findings':findings,'semantic_verified':False,'native_verified':False,'free_release_certified':False,'replacement_allowed':False}


def main():
    """Optional internal CLI; exit 0 only for literal mapping check, never release approval."""
    import argparse,json
    from pathlib import Path
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('request',type=Path);a=p.parse_args()
    def pairs(items):
        d={}
        for k,v in items:
            require(k not in d,'Duplicate JSON key');d[k]=v
        return d
    try:
        require(a.request.stat().st_size<=48*1024*1024,'Local request bound exceeded')
        result=audit(json.loads(a.request.read_text(encoding='utf-8-sig'),object_pairs_hook=pairs))
        print(json.dumps(result,ensure_ascii=True,allow_nan=False,indent=2))
        return {'mapped_reviewed':0,'provisional':2,'blocked':1}[result['status']]
    except (ValueError,TypeError,OSError,RecursionError) as e:
        print(json.dumps({'error':str(e),'replacement_allowed':False}));return 1


if __name__=='__main__':raise SystemExit(main())
