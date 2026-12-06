"""Conservative native text maintenance. No execution, structural edits or conversion."""
import copy
import hashlib
import json
from collections import Counter
from .native import audit_native, SECTIONS, PERSONA_CAPS


def canonical(data):
    return json.dumps(data, sort_keys=True, ensure_ascii=True, separators=(',', ':'), allow_nan=False).encode('ascii')


def fingerprint(data):
    """Local canonical JSON digest, not a byte-for-byte file hash."""
    return hashlib.sha256(canonical(data)).hexdigest()


def allowed(kind, path):
    # '*' is an actual nonnegative integer array index, never a wildcard key.
    fields = {
        'vflip_character_v1': [('avatar', k) for k in ('bio','personality','scenario','greeting','greetingSetup','exampleDialogue','systemPrompt','postHistoryInstructions')] +
            [('avatar','definitionSections',k) for k in SECTIONS] + [('avatar','characterNote','text'),('avatar','firstMessages','*'),('avatar','firstMessages','*','text'),('avatar','firstMessages','*','setup'),('avatar','gallery','*','caption'),('avatar','relationshipDirector','bands','*','guidance')],
        'vflip_persona_v1': [('persona',k) for k in (*PERSONA_CAPS,'pronouns') if k!='name'],
        'vflip_world_v1': [('world',k) for k in ('premise','setting','groupScenario','userRole')] + [('world','rooms','*',k) for k in ('description','intro')] + [('world','cast','*',k) for k in ('bio','personality','greeting')] + [('world','chapters','*',k) for k in ('summary','prompt')],
        'vflip_lorebook_v1': [('description',),('entries','*','content'),('entries','*','scriptSource')],
    }
    if kind in ('vflip_character_v1','vflip_world_v1'):
        wrapper='avatar' if kind=='vflip_character_v1' else 'world'
        fields[kind]+=[(wrapper,'storyVisuals','*',k) for k in ('caption','altText')]
    return any(len(pattern)==len(path) and all((type(v) is int and v>=0) if k=='*' else (type(v) is str and v==k) for k,v in zip(pattern,path)) for pattern in fields.get(kind,[]))


def locate(data,path):
    node=data
    for part in path[:-1]:
        if isinstance(node,dict) and type(part) is str:node=node[part]
        elif isinstance(node,list) and type(part) is int and part>=0:node=node[part]
        else:raise KeyError('invalid path')
    part=path[-1]
    if isinstance(node,dict) and type(part) is str or isinstance(node,list) and type(part) is int and part>=0:
        return node,part,node[part]
    raise KeyError('invalid path')


def prepare_revision(source,plan):
    report={'status':'blocked','native_validated':False,'scope':'offline existing native text fields only','findings':[],'changes':[],'new_findings':[],'source_sha256':None,'candidate_sha256':None}
    def fail(code, index=None):
        report['findings'].append({'code':code,'severity':'blocking','edit_index':index});return report,None
    try:report['source_sha256']=fingerprint(source)
    except (TypeError,ValueError,RecursionError):return fail('invalid_source_json')
    if not isinstance(plan,dict) or set(plan)!={'schema','source_sha256','edits'} or plan.get('schema')!='vfaice.native-revision/v1':return fail('invalid_plan')
    if plan['source_sha256']!=report['source_sha256']:return fail('stale_source')
    baseline=audit_native(source)
    if baseline['status']=='blocked':return fail('source_native_blocked')
    edits=plan['edits']
    if not isinstance(edits,list) or not edits:return fail('empty_or_invalid_edits')
    candidate=copy.deepcopy(source);seen=set();changes=[]
    for i,edit in enumerate(edits):
        if not isinstance(edit,dict) or set(edit)!={'path','value'}:return fail('invalid_edit',i)
        path=edit['path'];value=edit['value']
        if not isinstance(path,list) or not allowed(source['schema'],path):return fail('protected_path',i)
        key=tuple(path)
        if key in seen:return fail('duplicate_path',i)
        seen.add(key)
        try:node,last,old=locate(candidate,path)
        except (KeyError,IndexError,TypeError):return fail('missing_path',i)
        if type(old) is not str or type(value) is not str:return fail('text_only',i)
        if old==value:return fail('unchanged_value',i)
        if source['schema']=='vflip_lorebook_v1' and path[0]=='entries':
            is_script=node.get('contentKind')=='script'
            if (last=='scriptSource')!=is_script:return fail('wrong_entry_kind',i)
        node[last]=value
        changes.append({'path':path[:],'before_sha256':fingerprint(old),'after_sha256':fingerprint(value),'before_utf16':len(old.encode('utf-16-le','surrogatepass'))//2,'after_utf16':len(value.encode('utf-16-le','surrogatepass'))//2})
    after=audit_native(candidate)
    if after['status']=='blocked':return fail('candidate_native_blocked')
    # Keep only safe code/path/severity, never echo content or diagnostic messages.
    def signature(f):return (f.get('code'),f.get('path'),f.get('severity'))
    old_counts=Counter(signature(f) for f in baseline['findings'])
    for f in after['findings']:
        sig=signature(f)
        if old_counts[sig]:old_counts[sig]-=1
        else:report['new_findings'].append(dict(zip(('code','path','severity'),sig)))
    report.update(status='reviewable',changes=changes,candidate_sha256=fingerprint(candidate))
    return report,candidate


def verify_revision(source,plan,candidate):
    report,expected=prepare_revision(source,plan)
    if expected is None:return report
    try:match=canonical(candidate)==canonical(expected)
    except (TypeError,ValueError,RecursionError):match=False
    report['matches_plan']=match
    if not match:
        report['status']='blocked';report['findings'].append({'code':'unapproved_drift','severity':'blocking'})
    return report
