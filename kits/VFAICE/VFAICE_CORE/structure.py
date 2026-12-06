"""Explicit, offline lorebook layout revision; never executes scripts or changes sources."""
import copy
from .revision import fingerprint, canonical
from .native import audit_native, LORE_FIELDS

SCHEMA='vfaice.lorebook-structure/v1'
KINDS=('write','script')
COMMON=set('title content activation keys probability minMessages priority revealMinCloseness enabled'.split())


def kind(entry):
    if 'contentKind' not in entry and 'scriptSource' not in entry:return 'write'
    if entry.get('contentKind')=='script':return 'script'
    return None


def valid_new(e):
    if not isinstance(e,dict) or not COMMON<=e.keys() or set(e)-LORE_FIELDS or 'position' in e:return False
    k=kind(e)
    if k is None or not isinstance(e['title'],str) or not e['title'].strip() or not isinstance(e['content'],str):return False
    if k=='script':
        if e['content']!='' or not isinstance(e.get('scriptSource'),str) or not e['scriptSource'].strip():return False
        if set(e)-COMMON-{'contentKind','scriptSource'}:return False
    elif not e['content'].strip():return False
    if e['activation'] not in ('auto','constant'):return False
    if not isinstance(e['keys'],list) or any(not isinstance(x,str) or not x.strip() for x in e['keys']):return False
    if type(e['enabled']) is not bool:return False
    for name,lo,hi in [('probability',0,100),('minMessages',0,None),('priority',1,5),('revealMinCloseness',0,None)]:
        v=e[name]
        if type(v) is not int or v<lo or (hi is not None and v>hi):return False
    # Only observed types for optional Write settings. These are local authoring
    # checks, not a claim about all accepted values or retrieval semantics.
    for name in ('caseSensitive','matchWholeWords','useRegex','groupPrioritize','excludeRecursion','preventRecursion'):
        if name in e and type(e[name]) is not bool:return False
    for name in ('maxMessages','scanDepth','groupWeight','delayUntilRecursion','sticky','cooldown','delay','insertionDepth','insertionOrder'):
        if name in e and e[name] is not None and (type(e[name]) is not int or e[name]<0):return False
    for name in ('chapter','inclusionGroup','insertionPosition','insertionRole'):
        if name in e and e[name] is not None and not isinstance(e[name],str):return False
    if 'secondary' in e:
        s=e['secondary']
        if not isinstance(s,dict) or set(s)-{'any','all','none','notAll'}:return False
        if any(not isinstance(v,list) or any(not isinstance(x,str) for x in v) for v in s.values()):return False
    return True


def prepare_structure(source,plan):
    report={'status':'blocked','native_validated':False,'scope':'offline lorebook layout only','source_sha256':None,'candidate_sha256':None,'findings':[],'native_findings':[],'mapping':[],'removed_entries':[],'added':0,'removed':0,'reindexed':[]}
    def fail(code,index=None):
        report['findings'].append({'code':code,'severity':'blocking','layout_index':index});return report,None
    try:report['source_sha256']=fingerprint(source);canonical(plan)
    except (TypeError,ValueError,RecursionError):return fail('invalid_json')
    if not isinstance(plan,dict) or set(plan)!={'schema','source_sha256','layout','remove','reindex'} or plan['schema']!=SCHEMA:return fail('invalid_plan')
    if plan['source_sha256']!=report['source_sha256']:return fail('stale_source')
    if not isinstance(source,dict) or source.get('schema')!='vflip_lorebook_v1':return fail('unsupported_schema')
    if audit_native(source)['status']=='blocked':return fail('source_native_blocked')
    old=source['entries']; kinds=[kind(e) for e in old]
    if None in kinds:return fail('unsupported_source_kind')
    layout,removed,reindex=(plan[k] for k in ('layout','remove','reindex'))
    if not isinstance(layout,list):return fail('invalid_layout')
    def index(i):return type(i) is int and 0<=i<len(old)
    if not isinstance(removed,list) or any(not index(i) for i in removed) or len(set(removed))!=len(removed):return fail('invalid_remove')
    if not isinstance(reindex,list) or any(type(k) is not str or k not in KINDS for k in reindex) or len(set(reindex))!=len(reindex):return fail('invalid_reindex')
    kept=set(); rows=[]; origins=[]; newk=[]; removed_set=set(removed)
    for i,item in enumerate(layout):
        if not isinstance(item,dict) or len(item)!=1:return fail('invalid_layout_item',i)
        if 'keep' in item:
            j=item['keep']
            if not index(j):return fail('invalid_keep',i)
            if j in kept:return fail('duplicate_keep',i)
            if j in removed_set:return fail('retained_and_removed',i)
            kept.add(j);rows.append(copy.deepcopy(old[j]));origins.append(j);newk.append(kinds[j])
        elif 'add' in item:
            if not valid_new(item['add']):return fail('invalid_new_entry',i)
            rows.append(copy.deepcopy(item['add']));origins.append(None);newk.append(kind(item['add']))
        else:return fail('invalid_layout_item',i)
    if kept|removed_set!=set(range(len(old))):return fail('unaccounted_entry')
    # Compare per-kind sequences, not the global mixed entries array.
    changed={k for k in KINDS if [i for i,t in enumerate(kinds) if t==k]!=[j for j,t in zip(origins,newk) if t==k]}
    if set(reindex)!=changed:return fail('reindex_mismatch')
    next_pos=dict.fromkeys(KINDS,0)
    for i,(e,j,k) in enumerate(zip(rows,origins,newk)):
        if k not in changed:continue
        if j is not None and (type(e.get('position')) is not int or e['position']<0):return fail('unsupported_position',i)
        e['position']=next_pos[k];next_pos[k]+=1
    candidate=copy.deepcopy(source);candidate['entries']=rows
    if canonical(candidate)==canonical(source):return fail('unchanged_structure')
    audit=audit_native(candidate)
    if audit['status']=='blocked':return fail('candidate_native_blocked')
    report['native_findings']=[{key:f.get(key) for key in ('code','path','severity')} for f in audit['findings']]
    report['mapping']=[{'source_index':j,'candidate_index':i,'kind':k,'before_sha256':fingerprint(old[j]) if j is not None else None,'after_sha256':fingerprint(e),'before_position':old[j].get('position') if j is not None and type(old[j].get('position')) is int else None,'after_position':e.get('position') if type(e.get('position')) is int else None} for i,(e,j,k) in enumerate(zip(rows,origins,newk))]
    report['removed_entries']=[{'source_index':j,'kind':kinds[j],'sha256':fingerprint(old[j])} for j in sorted(removed_set)]
    if 'script' in kinds or 'script' in newk:report['findings'].append({'code':'script_state_unverified','severity':'warning'})
    if any('id' in e for e in old):report['findings'].append({'code':'entry_identity_unverified','severity':'warning'})
    report.update(status='reviewable',candidate_sha256=fingerprint(candidate),added=origins.count(None),removed=len(removed),reindexed=sorted(changed))
    return report,candidate


def verify_structure(source,plan,candidate):
    report,expected=prepare_structure(source,plan)
    if expected is None:return report
    try:match=canonical(candidate)==canonical(expected)
    except (TypeError,ValueError,RecursionError):match=False
    report['matches_plan']=match
    if not match:
        report['status']='blocked';report['findings'].append({'code':'unapproved_drift','severity':'blocking'})
    return report
