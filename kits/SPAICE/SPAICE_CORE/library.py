"""Packaged text template catalog and exact multiplicity-aware finding delta."""
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parent.parent/'templates'
def templates():
    return [{'id':p.relative_to(ROOT).as_posix(),'bytes':p.stat().st_size,'format':p.suffix[1:]} for p in sorted(ROOT.rglob('*')) if p.is_file() and p.suffix in ('.json','.md','.lua','.luau')]
def read_template(id):
    if id not in {x['id'] for x in templates()}:raise ValueError('Unknown packaged template')
    return {'id':id,'content':(ROOT/id).read_text(encoding='utf-8'),'native_verified':False}
def compare_findings(request):
    if not isinstance(request,dict):raise ValueError('Expected before/after findings')
    a,b=request.get('before'),request.get('after')
    if not isinstance(a,list) or not isinstance(b,list):raise ValueError('Expected before/after lists')
    def key(f):
        if not isinstance(f,dict):raise ValueError('Expected finding object')
        k=tuple(f.get(x,'') for x in ('file','rule','location','severity','message'))
        if any(not isinstance(x,str) for x in k):raise ValueError('Finding identity must be text')
        return k
    def diff(x,y):
        c=Counter(map(key,x))-Counter(map(key,y));out=[]
        for f in x:
            k=key(f)
            if c[k]>0:out.append(f);c[k]-=1
        return out
    return {'new':diff(b,a),'resolved':diff(a,b),'unchanged':len(a)-len(diff(a,b)),'scope':'Exact finding identity including location and multiplicity; relocated findings can appear new/resolved; compare same audit policy'}
