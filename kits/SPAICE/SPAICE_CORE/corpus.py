"""Read-only ZIP corpus audit and explicit repair proposals for Saucepan.
No extraction, execution, native import or silent classification changes.
"""
from collections import Counter, defaultdict
from contextlib import ExitStack
from copy import deepcopy
from pathlib import Path, PurePosixPath
import hashlib, stat, zipfile
from .native import audit, strict_load, kind, finite_number
from .maintenance import digest
from .tag_inventory import COMPANION_TAGS

TAGS=frozenset(COMPANION_TAGS)
MAX_JSON_BYTES=16*1024*1024

def safe_path(n, suffix):
    return (isinstance(n,str) and bool(n) and '\\' not in n and ':' not in n
            and not PurePosixPath(n).is_absolute() and not any(p in ('','.','..') for p in n.split('/'))
            and PurePosixPath(n).suffix.lower()==suffix)

def plan_candidate(source,policy):
    """Propose only reviewed-policy edits; never apply or write them."""
    if not isinstance(source,dict) or not isinstance(policy,dict):raise ValueError('Expected source and policy objects')
    if set(policy)-{'locked_starting_message','tag_map','temperature_offset_percentage'}:raise ValueError('Unknown repair policy')
    if 'locked_starting_message' in policy and type(policy['locked_starting_message']) is not bool:raise ValueError('Lock policy must be boolean')
    if 'temperature_offset_percentage' in policy and not finite_number(policy['temperature_offset_percentage']):raise ValueError('Temperature offset policy must be a finite number')
    mapping=policy.get('tag_map',{})
    if not isinstance(mapping,dict) or any(not isinstance(k,str) or not k or not isinstance(v,str) or v not in TAGS for k,v in mapping.items()):raise ValueError('Explicit tag replacements must target supplied enum')
    edits=[]; unresolved=[]
    if kind(source)=='companion':
        if 'temperature_offset_percentage' in policy and 'temperature_offset_percentage' not in source:
            edits.append({'path':['temperature_offset_percentage'],'missing':True,'new':policy['temperature_offset_percentage']})
        lock=source.get('locked_starting_message'); starts=source.get('starting_scenarios')
        if ('locked_starting_message' in policy and isinstance(lock,str) and lock and isinstance(starts,list) and starts and isinstance(starts[0],dict) and lock==starts[0].get('message')):
            edits.append({'path':['locked_starting_message'],'old':lock,'new':policy['locked_starting_message']})
        tags=source.get('tags')
        if isinstance(tags,list) and all(isinstance(t,str) and t.strip() for t in tags):
            new=[mapping.get(t,t) if t not in TAGS else t for t in tags]
            if new!=tags:edits.append({'path':['tags'],'old':deepcopy(tags),'new':new})
            unresolved=list(dict.fromkeys(t for t in new if t not in TAGS))
    return {'source_sha256':digest(source),'edits':edits,'unresolved_tags':unresolved,'reviewed':False,'native_verified':False}

def audit_archives(root,request):
    """Explicit ZIP member manifest, independent per-file audit, no extraction."""
    if not isinstance(request,dict):raise ValueError('Expected manifest object')
    root=Path(root).resolve(strict=True)
    archives=request.get('archives');members=request.get('members');policy=request.get('repair_policy')
    for values,suffix in ((archives,'.zip'),(members,'.json')):
        if not isinstance(values,list) or not values or not all(safe_path(n,suffix) for n in values) or len(set(values))!=len(values):raise ValueError('Expected unique safe relative '+suffix+' paths')
    if policy is not None:plan_candidate({},policy)
    index=defaultdict(list); records=[]; errors=[];archive_info=[];counts=Counter();blockers=Counter();warnings=Counter();repair_counts=Counter()
    with ExitStack() as stack:
        for name in archives:
            p=root
            try:
                for part in PurePosixPath(name).parts:
                    p=p/part
                    if p.is_symlink():raise ValueError('Archive symlink not accepted')
                if not p.is_file():raise ValueError('Archive missing or not regular')
                with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest() if hasattr(hashlib,'file_digest') else hashlib.sha256(f.read()).hexdigest()
                z=stack.enter_context(zipfile.ZipFile(p));archive_info.append({'archive':name,'sha256':h,'size':p.stat().st_size})
                for info in z.infolist():index[info.filename].append((name,z,info))
            except (OSError,ValueError,zipfile.BadZipFile) as exc:errors.append({'archive':name,'error':str(exc)})
        for member in members:
            r={'member':member};matches=index.get(member,[])
            if len(matches)!=1:r['status']='missing' if not matches else 'ambiguous'
            else:
                name,z,info=matches[0];r['archive']=name
                try:
                    if info.is_dir() or stat.S_ISLNK(info.external_attr>>16) or info.file_size>MAX_JSON_BYTES:raise ValueError('Member not regular JSON or exceeds 16 MiB audit budget')
                    with z.open(info) as f:raw=f.read(MAX_JSON_BYTES+1)
                    if len(raw)>MAX_JSON_BYTES:raise ValueError('Member exceeds audit budget')
                    r['sha256']=hashlib.sha256(raw).hexdigest();d=strict_load(raw.decode('utf-8-sig'));a=audit(d)
                    r.update(kind=a['kind'],status='pass' if a['structure_ok'] else 'blocked',metrics=a['metrics'])
                    r['findings']=[{'rule':f['rule'],'location':f['location'],'severity':f['severity']} for f in a['findings']]
                    for f in a['findings']:(blockers if f['severity']=='blocking' else warnings)[f['rule']]+=1
                    if policy is not None and isinstance(d,dict):
                        plan=plan_candidate(d,policy);r['proposed_paths']=[e['path'] for e in plan['edits']];r['unresolved_tags']=plan['unresolved_tags']
                        if plan['edits']:
                            # Simulate proposed changes on a copy even when remaining blockers exist.
                            candidate=deepcopy(d)
                            for e in plan['edits']:candidate[e['path'][0]]=deepcopy(e['new'])
                            after=audit(candidate);r['simulation_status']='pass' if after['structure_ok'] else 'blocked'
                            r['remaining_blockers']=sum(f['severity']=='blocking' for f in after['findings']);repair_counts['proposed']+=1
                            if not a['structure_ok'] and after['structure_ok']:repair_counts['new_pass']+=1
                except (OSError,ValueError,TypeError,KeyError,AttributeError,RuntimeError,RecursionError,zipfile.BadZipFile) as exc:r.update(status='error',error=type(exc).__name__+': '+str(exc))
            records.append(r);counts[r['status']]+=1
    return {'structure_ok':not errors and counts['pass']==len(members),'native_verified':False,'archives':archive_info,'archive_errors':errors,'records':records,'counts':dict(counts),'blocking_counts':dict(blockers),'warning_counts':dict(warnings),'repair_simulation':dict(repair_counts),'scope':'Explicit members only; independent observed-shape audits, no cross-resource link certification, no edits or native imports. Repair simulation is not approval.'}
