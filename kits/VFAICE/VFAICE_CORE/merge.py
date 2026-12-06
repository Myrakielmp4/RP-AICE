"""Conservative same-platform lorebook fusion. No script execution or live ID migration."""
import copy
from collections import defaultdict
from pathlib import Path
from .revision import canonical,fingerprint
from .native import audit_native
from .structure import kind,KINDS
from .collection import normalized_name,valid_text

SCHEMA='vfaice.lorebook-merge/v1'
IDENTITY_FIELDS={'id','lorebookId','user_id','userId','creatorId','characterIds','worldIds','attachments','avatarIds','assignedAvatars'}


def valid_plan(p):
    return (isinstance(p,dict) and set(p)=={'schema','sources','name','description','reindex'}
        and p['schema']==SCHEMA and valid_text(p['name']) and isinstance(p['description'],str)
        and isinstance(p['sources'],list) and len(p['sources'])>=2
        and all(isinstance(s,dict) and set(s)=={'file','sha256'} and valid_text(s['file'])
                and isinstance(s['sha256'],str) and len(s['sha256'])==64
                and all(c in '0123456789abcdef' for c in s['sha256']) for s in p['sources'])
        and len({s['file'] for s in p['sources']})==len(p['sources'])
        and isinstance(p['reindex'],list) and all(type(k) is str and k in KINDS for k in p['reindex'])
        and len(set(p['reindex']))==len(p['reindex']))


def load_merge_files(plan,plan_path,loader):
    """Explicit files only, relative to plan directory; reject escapes and aliases."""
    if not valid_plan(plan):raise ValueError('Invalid merge plan')
    base=Path(plan_path).resolve().parent; seen=set();books=[]
    for s in plan['sources']:
        rel=Path(s['file']);path=(base/rel).resolve()
        if rel.is_absolute() or '..' in rel.parts or not path.is_relative_to(base) or not path.is_file() or path in seen:
            raise ValueError('Invalid or repeated merge source path')
        seen.add(path);books.append(loader(path))
    return books


def prepare_merge(books,plan):
    r={'status':'blocked','native_validated':False,'scope':'offline same-platform lorebook fusion; no link migration or runtime verification','source_sha256':[],'candidate_sha256':None,'findings':[],'native_findings':[],'mapping':[],'counts':dict.fromkeys(KINDS,0)}
    def fail(code,source=None,index=None):
        r['findings'].append({'code':code,'severity':'blocking','source_index':source,'entry_index':index});return r,None
    def warn(code):r['findings'].append({'code':code,'severity':'warning'})
    try:
        canonical(plan);canonical(books)
        if not valid_plan(plan) or not isinstance(books,list) or len(books)!=len(plan['sources']):return fail('invalid_plan')
        r['source_sha256']=[fingerprint(b) for b in books]
    except (ValueError,TypeError,RecursionError):return fail('invalid_json')
    if r['source_sha256']!=[s['sha256'] for s in plan['sources']]:return fail('stale_source')
    if len(set(r['source_sha256']))!=len(books):return fail('duplicate_source')
    def root(b):return {k:v for k,v in b.items() if k not in ('name','description','entries')}
    baseline=None;rows=[];groups={};ids=set();keys=defaultdict(set);content=defaultdict(set);regex=False;has_id=False
    for si,b in enumerate(books):
        try:
            if not isinstance(b,dict) or b.get('schema')!='vflip_lorebook_v1' or audit_native(b)['status']=='blocked':return fail('source_native_blocked',si)
        except (ValueError,TypeError,AttributeError,RecursionError,OverflowError,UnicodeError):return fail('source_native_blocked',si)
        if IDENTITY_FIELDS.intersection(b):return fail('root_identity_or_attachment',si)
        settings=canonical(root(b))
        if baseline is None:baseline=settings
        elif settings!=baseline:return fail('root_conflict',si)
        last=dict.fromkeys(KINDS,-1)
        for ei,e in enumerate(b['entries']):
            k=kind(e)
            if k is None:return fail('unsupported_entry_kind',si,ei)
            pos=e.get('position')
            if type(pos) is not int or pos<0:return fail('unsupported_position',si,ei)
            if pos<=last[k]:return fail('ambiguous_source_order',si,ei)
            last[k]=pos
            group=e.get('inclusionGroup')
            if group is not None and not isinstance(group,str):return fail('unsupported_group',si,ei)
            if valid_text(group):
                g=normalized_name(group)
                if g in groups and groups[g]!=si:return fail('cross_source_group',si,ei)
                groups[g]=si
            if 'id' in e:
                has_id=True;identity=e['id']
                if not valid_text(identity):return fail('unsupported_entry_id',si,ei)
                if identity in ids:return fail('entry_id_collision',si,ei)
                ids.add(identity)
            regex=regex or e.get('useRegex') is True
            for key in e.get('keys',[]):
                if valid_text(key):keys[normalized_name(key)].add(si)
            val=e.get('scriptSource' if k=='script' else 'content')
            if valid_text(val):content[(k,fingerprint(val))].add(si)
            rows.append((si,ei,k,e));r['counts'][k]+=1
    if not rows:return fail('empty_merge')
    if set(plan['reindex'])!={k for k,n in r['counts'].items() if n}:return fail('reindex_mismatch')
    candidate=copy.deepcopy(books[0]);candidate.update(name=plan['name'],description=plan['description'],entries=[])
    positions=dict.fromkeys(KINDS,0)
    for si,ei,k,e in rows:
        out=copy.deepcopy(e);out['position']=positions[k];positions[k]+=1
        r['mapping'].append({'source_index':si,'entry_index':ei,'candidate_index':len(candidate['entries']),'kind':k,'before_sha256':fingerprint(e),'after_sha256':fingerprint(out),'before_position':e['position'],'after_position':out['position']})
        candidate['entries'].append(out)
    result=audit_native(candidate)
    if result['status']=='blocked':return fail('candidate_native_blocked')
    r['native_findings']=[{key:f.get(key) for key in ('code','path','severity')} for f in result['findings']]
    if any(len(s)>1 for s in keys.values()):warn('cross_source_key_overlap')
    if any(len(s)>1 for s in content.values()):warn('cross_source_content_reuse')
    if regex:warn('regex_overlap_unverified')
    if has_id:warn('entry_identity_unverified')
    if r['counts']['script']:warn('script_state_unverified')
    warn('retrieval_budget_and_recursion_unverified');warn('attachment_migration_required')
    r.update(status='reviewable',candidate_sha256=fingerprint(candidate))
    return r,candidate


def verify_merge(books,plan,candidate):
    r,expected=prepare_merge(books,plan)
    if expected is None:return r
    try:match=canonical(candidate)==canonical(expected)
    except (TypeError,ValueError,RecursionError):match=False
    r['matches_plan']=match
    if not match:r['status']='blocked';r['findings'].append({'code':'unapproved_drift','severity':'blocking'})
    return r
