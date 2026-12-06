"""Local lexical diagnostics, never a model of Saucepan's semantic retriever."""
from collections import defaultdict
import re, unicodedata, hashlib
from .native import split_chunks
from .authoring import lint_chapter
from .editor_plan import preview_gates

SCOPE='Local approximate chunk boundaries and lexical overlap only; not native retrieval, confidentiality or tokenizer proof'

def _norm(s):return ' '.join(unicodedata.normalize('NFC',s).casefold().split())
def _tokens(s):return set(re.findall(r'[^\W_]+',_norm(s)))
def _key(x):return isinstance(x,str) and bool(x.strip()) and '/' not in x

def _collect(d):
    if not isinstance(d,dict) or ('books' in d)==('plan' in d):raise ValueError('Supply exactly one of books or plan')
    if 'plan' in d:
        p=d['plan'];g=preview_gates(p,d.get('state',{}))['availability']
        books={b['key']:[(c['key'],c['title'],c.get('text')) for c in b['chapters']] for b in p['lorebooks']}
    else:
        if 'state' in d:raise ValueError('State requires an editor plan')
        raw=d['books'];g=None;books={}
        if not isinstance(raw,dict):raise ValueError('Expected named book mapping')
        for k,b in raw.items():
            if not isinstance(b,dict) or not isinstance(b.get('content'),list):raise ValueError('Expected native-shaped book with content list')
            if any(not isinstance(c,dict) for c in b['content']):raise ValueError('Expected chapter object')
            books[k]=[(c.get('id'),c.get('title'),c.get('text')) for c in b['content']]
    rows=[];findings=[];chapters={};book_inventory={}
    for k,cs in books.items():
        if not _key(k):raise ValueError('Invalid book key')
        seen=set();volume={k:0 for k in ('chapters','source_body_chars','source_body_utf8_bytes','chunks','available_chunks','unavailable_chunks','estimated_bytes','available_proxy_bytes','unavailable_proxy_bytes')}
        book_inventory[k]=volume
        for cid,title,body in cs:
            if not _key(cid) or cid.casefold() in seen or not isinstance(title,str) or not isinstance(body,str):raise ValueError('Invalid or duplicate chapter ID, title or body')
            seen.add(cid.casefold());ref=k+'/'+cid;on=g[ref] if g is not None else True;chapters[ref]=on
            volume['chapters']+=1;volume['source_body_chars']+=len(body);volume['source_body_utf8_bytes']+=len(body.encode('utf-8'))
            body=body.replace('\r\n','\n').replace('\r','\n')
            chunks=split_chunks(body)
            if not chunks:findings.append({'rule':'EMPTY_CHAPTER','chapter':ref,'severity':'warning'})
            for f in lint_chapter(body)['findings']:findings.append(dict(f,chapter=ref))
            for i,chunk in enumerate(chunks,1):
                size=len((title+'\n'+chunk+'\n').encode('utf-8'))
                rows.append(dict(book=k,chapter=cid,ref=ref,chunk=i,title=title,text=chunk,available=on,bytes=size))
                volume['chunks']+=1;volume['estimated_bytes']+=size
                volume['available_chunks' if on else 'unavailable_chunks']+=1
                volume['available_proxy_bytes' if on else 'unavailable_proxy_bytes']+=size
    return rows,findings,chapters,book_inventory

def _availability_basis(d):
    return 'local_editor_plan_gate_preview' if 'plan' in d else 'assumed_all_supplied_chapters'

def inventory(d):
    rows,findings,chapters,books=_collect(d);groups=defaultdict(list)
    for r in rows:groups[_norm(r['text'])].append({'ref':r['ref'],'chunk':r['chunk']})
    duplicates=[{'sha256':hashlib.sha256(t.encode()).hexdigest(),'locations':loc} for t,loc in groups.items() if len(loc)>1]
    metrics={k:sum(b[k] for b in books.values()) for k in ('chapters','source_body_chars','source_body_utf8_bytes','chunks','available_chunks','unavailable_chunks','estimated_bytes','available_proxy_bytes','unavailable_proxy_bytes')}
    metrics['duplicate_groups']=len(duplicates)
    return {'native_verified':False,'scope':SCOPE,'availability_basis':_availability_basis(d),'actual_injected_tokens':None,'metrics':metrics,'book_inventory':books,'findings':findings,'duplicates':duplicates}

def preview(d):
    rows,_,chapters,_=_collect(d);q=d.get('query');budget=d.get('budget_bytes');limit=d.get('max_chunks',20)
    if not isinstance(q,str) or not _tokens(q) or type(budget) is not int or budget<0 or type(limit) is not int or limit<1:raise ValueError('Expected nonblank query, nonnegative byte budget and positive max_chunks')
    terms=_tokens(q);ranked=[]
    for r in rows:
        if not r['available']:continue
        title=_tokens(r['title']);body=_tokens(r['text']);hit=terms&(title|body)
        if hit:ranked.append((len(hit),len(terms&body),len(terms&title),r))
    ranked.sort(key=lambda x:(-x[0],-x[1],-x[2],x[3]['ref'],x[3]['chunk']))
    selected=[];omitted=[];used=0;seen=set()
    for score,b,t,r in ranked:
        item={k:v for k,v in r.items() if k not in ('text','title','available')};item.update(matched_terms=score,body_matches=b,title_matches=t)
        # Title is part of retrieval context: don't collapse identical prose with differing labels.
        fingerprint=(_norm(r['title']),_norm(r['text']))
        reason='duplicate' if fingerprint in seen else 'chunk_limit' if len(selected)>=limit else 'budget' if used+r['bytes']>budget else None
        if reason:omitted.append(dict(item,reason=reason));continue
        selected.append(item);seen.add(fingerprint);used+=r['bytes']
    return {'native_verified':False,'scope':SCOPE,'availability_basis':_availability_basis(d),'actual_injected_tokens':None,'availability':chapters,'selected':selected,'omitted':omitted,'metrics':{'bytes_used':used,'budget_bytes':budget,'unavailable_chunks':sum(not r['available'] for r in rows),'matching_chunks':len(ranked)}}

def run_cases(d):
    if not isinstance(d,dict) or not isinstance(d.get('cases'),list) or not d['cases']:raise ValueError('Expected nonempty cases list')
    base={k:d[k] for k in ('books','plan','state') if k in d};results=[];ids=set()
    if 'state' in base:
        if 'plan' not in base or 'books' in base:raise ValueError('State requires an editor plan')
        preview_gates(base['plan'],base['state']) # Validate the supplied baseline even when a case replaces it.
    # Case state, including {}, replaces the baseline; cases never inherit earlier case updates.
    for c in d['cases']:
        if not isinstance(c,dict) or not _key(c.get('id')) or c['id'] in ids:raise ValueError('Invalid or duplicate case ID')
        ids.add(c['id']);r=preview(dict(base,**{k:c[k] for k in ('query','budget_bytes','max_chunks','state') if k in c}));actual={x['ref'] for x in r['selected']};errors=[]
        for field,values in [('must_select',actual),('must_not_select',set(r['availability'])-actual),('must_be_available',{k for k,v in r['availability'].items() if v}),('must_be_unavailable',{k for k,v in r['availability'].items() if not v})]:
            want=c.get(field,[])
            if not isinstance(want,list) or any(not isinstance(v,str) or v not in r['availability'] for v in want):raise ValueError('Unknown or invalid chapter assertion: '+field)
            errors.extend({'assertion':field,'ref':v} for v in want if v not in values)
        if not any(c.get(k) for k in ('must_select','must_not_select','must_be_available','must_be_unavailable')):raise ValueError('Case must assert at least one chapter')
        results.append({'id':c['id'],'passed':not errors,'errors':errors,'selected':r['selected'],'metrics':r['metrics']})
    n=sum(x['passed'] for x in results)
    return {'ready':n==len(results),'passed':n,'total':len(results),'results':results,'native_verified':False,'scope':SCOPE}
