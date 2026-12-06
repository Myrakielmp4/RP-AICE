"""Source-bound literal canon review; no semantic inference, writes or script execution."""
import re
import unicodedata
from .revision import fingerprint
from .native import SCHEMAS

_ID=re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,79}\Z')

def ident(v):return isinstance(v,str) and bool(_ID.fullmatch(v))
def text(v):return isinstance(v,str) and bool(v.strip())
def norm(v):return unicodedata.normalize('NFC',v.casefold())
def at(obj,path):
    for key in path:
        if isinstance(obj,dict) and isinstance(key,str) and key in obj:obj=obj[key]
        elif isinstance(obj,list) and type(key) is int and 0<=key<len(obj):obj=obj[key]
        else:return None
    return obj

def audit_canon(plan):
    errors=[];checks=[];sources={};resources={};snapshots={};seen=set()
    def fail(path,code):errors.append({'path':path,'code':code})
    def report():
        return {'status':'blocked' if errors else 'reviewable','semantic_verified':False,'native_verified':False,'scope':'Literal candidates on explicitly supplied snapshots; no semantic, knowledge, visibility or runtime certification.','snapshots':snapshots,'checks':[] if errors else checks,'findings':errors}
    if not isinstance(plan,dict) or plan.get('schema')!='vfaice.canon/v1':
        fail('$','invalid_schema');return report()
    for category,dest,field in (('sources',sources,'text'),('resources',resources,'package')):
        rows=plan.get(category)
        if not isinstance(rows,dict) or not rows:fail(category,'missing_snapshots');continue
        snapshots[category]={}
        for i,(key,row) in enumerate(rows.items()):
            p=f'{category}.{i}'
            if not ident(key) or not isinstance(row,dict):fail(p,'invalid_snapshot');continue
            value=row.get(field)
            if category=='sources':valid=text(value)
            else:valid=isinstance(value,dict) and isinstance(value.get('schema'),str) and value['schema'] in SCHEMAS
            if not valid:fail(p,'invalid_source_or_native_package');continue
            try:sha=fingerprint(value)
            except (TypeError,ValueError,RecursionError,OverflowError,UnicodeError):fail(p,'invalid_snapshot');continue
            if row.get('sha256')!=sha:fail(p,'snapshot_mismatch');continue
            dest[key]=value;snapshots[category][key]=sha
    facts=plan.get('facts')
    if not isinstance(facts,list) or not facts:fail('facts','missing_facts');return report()
    for i,fact in enumerate(facts):
        p=f'facts.{i}'
        if not isinstance(fact,dict) or not ident(fact.get('id')) or fact['id'] in seen:fail(p,'invalid_or_duplicate_fact');continue
        fid=fact['id'];seen.add(fid)
        source=fact.get('source');quote=fact.get('quote');expected=fact.get('expected')
        if not ident(source) or source not in sources or not text(quote) or quote not in sources[source]:fail(p,'unverified_source_quote');continue
        if not text(expected) or norm(expected) not in norm(quote):fail(p,'expected_not_in_quote');continue
        targets=fact.get('targets')
        if not isinstance(targets,list) or not targets:fail(p,'missing_targets');continue
        visited=set()
        for j,t in enumerate(targets):
            q=f'{p}.targets.{j}'
            if not isinstance(t,dict):fail(q,'invalid_target');continue
            resource=t.get('resource');path=t.get('path');mode=t.get('mode');phrase=t.get('phrase') if mode=='avoid' else expected
            if not ident(resource) or resource not in resources or not isinstance(path,list) or not path or any(not (text(k) or type(k) is int and k>=0) for k in path) or mode not in ('require','avoid') or not text(phrase):fail(q,'invalid_target');continue
            if mode=='require' and 'phrase' in t:fail(q,'unexpected_override');continue
            signature=(resource,tuple(path),mode,norm(phrase))
            if signature in visited:fail(q,'duplicate_target');continue
            visited.add(signature)
            field=at(resources[resource],path)
            if not isinstance(field,str):result='unknown_target'
            elif mode=='require':result='mentioned' if norm(phrase) in norm(field) else 'not_mentioned'
            else:result='conflict_candidate' if norm(phrase) in norm(field) else 'not_detected'
            checks.append({'fact':fid,'source':source,'resource':resource,'path':path.copy(),'mode':mode,'result':result})
    return report()
