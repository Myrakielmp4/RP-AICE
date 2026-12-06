"""Offline editorial review and literal probes, not vFlip retrieval emulation."""
from collections import defaultdict, Counter
import hashlib
import re
from .editor import issue
from .native import audit_native
from .structure import kind


def _audit(data):
    if not isinstance(data, dict) or data.get('schema') != 'vflip_lorebook_v1':
        return {'status':'blocked','native_validated':False,'findings':[issue('lorebook_schema','schema','blocking','Expected native vFlip lorebook; foreign conversions belong to Bridge.')]}
    return audit_native(data)


def _identity(row):
    return (row.get('chapter') or '', row['title'])


def _norm(text, row):
    return text if row.get('caseSensitive') is True else text.casefold()


def _content_volume(texts):
    points=units=size=0
    for value in texts:
        points+=len(value);units+=len(value.encode('utf-16-le',errors='surrogatepass'))//2
        if size is not None:
            try:size+=len(value.encode('utf-8'))
            except UnicodeEncodeError:size=None
    return {'code_points':points,'utf16_units':units,'utf8_bytes':size}


def _context_inventory(data):
    # Reuse the maintenance workflow's observed Write/Script classifier.
    groups={'write':[],'script':[],'unknown_kind':[]}
    for row in data['entries']:groups[kind(row) or 'unknown_kind'].append(row)
    result={}
    for name,rows in groups.items():
        enabled={'enabled':[],'disabled':[],'unspecified':[]}
        for row in rows:
            state='enabled' if row.get('enabled') is True else 'disabled' if row.get('enabled') is False else 'unspecified'
            enabled[state].append(row)
        result[name]={'entries':len(rows),'enablement':{k:len(v) for k,v in enabled.items()},
                      'content':_content_volume(r['content'] for r in rows),
                      'content_by_enablement':{k:_content_volume(r['content'] for r in v) for k,v in enabled.items()},
                      'enabled_constant_entries':sum(r.get('activation')=='constant' for r in enabled['enabled']),
                      'unspecified_constant_entries':sum(r.get('activation')=='constant' for r in enabled['unspecified'])}
    result['script'].update(source_utf8_bytes=_content_volume(r['scriptSource'] for r in groups['script'])['utf8_bytes'],
                            output_utf8_bytes=None,state_utf8_bytes=None)
    budget=data.get('token_budget')
    result['token_budget']={'status':'absent' if 'token_budget' not in data else 'null' if budget is None else 'declared','value':budget}
    result['actual_injected_tokens']=None
    result['scope']='Stored source text and explicit metadata only; unknown kind/enablement stays unresolved. Script content, source, return text and state are separate. No runtime budget or activation inferred. UTF-8 bytes null for unencodable strings.'
    return result


def review_lorebook(data):
    result = _audit(data)
    if result['status'] == 'blocked': return result
    rows = data['entries']; f = result['findings']
    def warn(code,path,message): f.append(issue(code,path,'warning',message))
    identities = defaultdict(list); contents = defaultdict(list); keys = defaultdict(set)
    chars = units = 0
    for i, row in enumerate(rows):
        p = f'entries.{i}'; content = row['content']; title = row['title']
        chars += len(content); units += len(content.encode('utf-16-le',errors='surrogatepass'))//2
        identities[_identity(row)].append(i)
        if not title.strip(): warn('empty_title',p+'.title','Review identification of entry.')
        entry_kind=kind(row)
        if entry_kind=='script':
            if content!='':warn('script_content_unexpected',p+'.content','Captured Script entries have empty content; preserve and inspect unexpected text separately.')
        elif entry_kind is None:warn('entry_kind_unverified',p+'.contentKind','Unrecognized entry representation; do not treat as Write or Script without source evidence.')
        elif not content.strip(): warn('empty_content',p+'.content','No lore content; confirm intentional.')
        else: contents[hashlib.sha256(content.encode('utf-8',errors='surrogatepass')).digest()].append(i)
        if entry_kind=='write' and re.search(r'(?im)^\s*```(?:js|javascript|ts|typescript)\b|\bfunction\s+run\s*\(',content):
            warn('write_code_candidate',p+'.content','Check whether this is documentation or code intended for Scripts; Write is not an execution surface.')
        primary = row.get('keys',[])
        if not primary and entry_kind is not None and row.get('activation')!='constant': warn('no_primary_keys',p+'.keys','Check intended retrieval strategy; no assumption about activation mode.')
        sec = row.get('secondary') or {}
        groups = [('keys',primary)]+[(f'secondary.{k}',sec.get(k,[])) for k in ('any','all','none','notAll')]
        for field,items in groups:
            seen=set()
            for j,key in enumerate(items):
                path=f'{p}.{field}.{j}'
                if not key.strip():warn('blank_key',path,'Empty or whitespace-only trigger; verify editor handling.');continue
                norm = key if row.get('useRegex') is True else _norm(key,row)
                if norm in seen:warn('duplicate_key',path,'Repeated trigger within the same group; verify intended match semantics.')
                seen.add(norm)
                if field=='keys' and row.get('enabled') is not False and row.get('useRegex') is not True:keys[key.casefold()].add(i)
        if row.get('useRegex') is True:warn('regex_unverified',p+'.keys','Regex semantics unverified; never execute captured expressions in local probes.')
        else:
            all_keys={_norm(k,row) for k in sec.get('all',[]) if k.strip()}
            none_keys={_norm(k,row) for k in sec.get('none',[]) if k.strip()}
            if all_keys & none_keys:warn('secondary_conflict',p+'.secondary','Same literal in all and none; check intended conditions, not a proven runtime contradiction.')
        lo,hi=row.get('minMessages'),row.get('maxMessages')
        if type(lo) is int and type(hi) is int and lo>hi:warn('message_range',p,'Minimum exceeds maximum; confirm whether bounds are active.')
        if row.get('probability')==0 and row.get('enabled') is not False:warn('zero_probability',p+'.probability','Review intended inactive or probabilistic entry.')
    for group in identities.values():
        if len(group)>1:warn('duplicate_entry_identity',f'entries.{group[0]}',f'{len(group)} entries share exact chapter/title; review before comparison.')
    for group in contents.values():
        if len(group)>1:warn('duplicate_content',f'entries.{group[0]}.content',f'{len(group)} entries have identical nonempty text; may be intentional conditional variants.')
    shared=sorted((sorted(v) for v in keys.values() if len(v)>1),key=lambda v:(-len(v),v))
    for group in shared[:25]:warn('shared_key',f'entries.{group[0]}.keys',f'{len(group)} enabled or unspecified entries share a case-folded primary literal; inspect overlap, not confirmed activation.')
    result['context_inventory']=_context_inventory(data)
    write=result['context_inventory']['write']['content']
    if max(write['code_points'],write['utf16_units'])>1000000:warn('write_counter_candidate','entries','Write content-only count exceeds reported Write counter; live counting method and import limit unverified.')
    result['lorebook_summary']={'entries':len(rows),'script_entries':sum(r.get('contentKind')=='script' for r in rows),'enabled_explicit_false':sum(r.get('enabled') is False for r in rows),'content_code_points':chars,'content_utf16_units':units,'activation_values':dict(Counter(str(r.get('activation')) for r in rows)), 'shared_literal_groups':len(shared),'largest_shared_literal_group':max(map(len,shared),default=0),'shared_group_examples':shared[:25]}
    result['scope']='offline editorial review; no runtime activation, token count or automatic score'
    return result


def compare_lorebook(before, after):
    a,b=review_lorebook(before),review_lorebook(after)
    if any(x['status']=='blocked' for x in (a,b)):
        return {'status':'blocked','native_validated':False,'findings':[issue('invalid_revision','entries','blocking','Both revisions must be structurally reviewable.')],'before':a,'after':b}
    f=[]
    def warn(c,p,m):f.append(issue(c,p,'warning',m))
    def diff(x,y,path):
        if isinstance(x,dict) and isinstance(y,dict):
            for k in sorted(x.keys()-y.keys()):warn('field_removed',path+'.'+k,'Field removed; confirm intentional.')
            for k in sorted(y.keys()-x.keys()):warn('field_added',path+'.'+k,'Field added; inspect scope.')
            for k in sorted(x.keys()&y.keys()):diff(x[k],y[k],path+'.'+k)
        elif isinstance(x,list) and isinstance(y,list):
            if len(x)!=len(y):warn('array_size_changed',path,'Array length changed.')
            for i,(l,r) in enumerate(zip(x,y)):diff(l,r,path+'.'+str(i))
        elif type(x) is not type(y):warn('field_type_changed',path,'Representation changed.')
        elif x!=y:warn('field_changed',path,'Value changed; compare meaning and intended activation.')
    diff({k:v for k,v in before.items() if k!='entries'},{k:v for k,v in after.items() if k!='entries'},'$')
    def index(rows):
        d=defaultdict(list)
        for i,r in enumerate(rows):d[_identity(r)].append(i)
        return d
    x,y=index(before['entries']),index(after['entries'])
    for key in sorted(x.keys()|y.keys()):
        old,new=x.get(key,[]),y.get(key,[])
        if len(old)>1 or len(new)>1:warn('ambiguous_entry_identity','entries','Duplicate chapter/title prevents unambiguous comparison; inspect manually.');continue
        if not old:warn('entry_added',f'after.entries.{new[0]}','New exact chapter/title identity; may be rename.');continue
        if not new:warn('entry_removed',f'before.entries.{old[0]}','Previous identity absent; may be rename.');continue
        i,j=old[0],new[0]
        if i!=j:warn('entry_reordered',f'after.entries.{j}','Index changed; inspect order-sensitive settings.')
        diff(before['entries'][i],after['entries'][j],f'after.entries.{j}')
    return {'status':'reviewable','native_validated':False,'scope':'exact chapter/title pairing; no semantic equivalence or automatic patch','findings':f,'before':a,'after':b}


def probe_lorebook(data, text):
    result=_audit(data)
    if result['status']=='blocked':return result
    if not isinstance(text,str):return {'status':'blocked','native_validated':False,'findings':[issue('probe_text','text','blocking','Expected explicit sample text.')]}
    candidates=[]; skipped=[]
    for i,row in enumerate(data['entries']):
        if row.get('enabled') is False:continue
        if row.get('useRegex') is True:skipped.append(i);continue
        hay=_norm(text,row)
        for key in row.get('keys',[]):
            if not key.strip():continue
            needle=_norm(key,row)
            if row.get('matchWholeWords') is True:
                match=re.search(r'(?<!\w)'+re.escape(needle)+r'(?!\w)',hay) is not None
            else:match=needle in hay
            if match:candidates.append(i);break
    # Keep the legacy literal result intact. The separate contextual view
    # includes declared constants and leaves all potentially enabled Script
    # outputs unresolved, even if no literal key matched.
    context={'write_literal_indices':[],'write_constant_indices':[],'write_not_evaluated_indices':[],
             'script_review_indices':[],'unknown_kind_indices':[],'enablement_unspecified_indices':[]}
    candidate_set=set(candidates);skipped_set=set(skipped)
    for i,row in enumerate(data['entries']):
        if row.get('enabled') is False:continue
        if row.get('enabled') is not True:context['enablement_unspecified_indices'].append(i)
        k=kind(row)
        if k=='script':context['script_review_indices'].append(i)
        elif k is None:context['unknown_kind_indices'].append(i)
        elif row.get('activation')=='constant':context['write_constant_indices'].append(i)
        elif i in skipped_set:context['write_not_evaluated_indices'].append(i)
        elif i in candidate_set:context['write_literal_indices'].append(i)
    write_indices=context['write_constant_indices']+context['write_literal_indices']
    context['write_candidate_content']=_content_volume(data['entries'][i]['content'] for i in write_indices)
    context['actual_injected_tokens']=None
    context['script_output_utf8_bytes']=None
    context['scope']='Declared constant Write entries and literal Write matches, without double counting. Unknown enablement is flagged, not treated as confirmed active. All non-explicitly-disabled Scripts require separate output/state evidence. Other activation modes, semantic matches, filters and budgets remain unverified.'
    return {'status':'reviewable','native_validated':False,'scope':'local literal primary-key probe only; not activation. Ignores secondary keys, probability, activation mode, recursion, timing, groups, history, budget and ranking. Python Unicode boundaries may differ from client.', 'literal_candidates':candidates,'not_evaluated':skipped,'context_candidates':context,'findings':result['findings']}
