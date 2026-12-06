"""Read-only inventory of supplied native packages; no identity inference or deletion."""
from collections import defaultdict, Counter, deque
from hashlib import sha256
import json
import unicodedata
from .native import audit_native, SCHEMAS
from .editor import issue
from .structure import kind as lore_kind
from .lorebook_workflow import _context_inventory

SCHEMA='vfaice.collection/v1'
KINDS={s:s.removeprefix('vflip_').removesuffix('_v1') for s in SCHEMAS}

def valid_text(v):return isinstance(v,str) and bool(v.strip())
def digest(v):return sha256(json.dumps(v,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def normalized_name(v):return unicodedata.normalize('NFC',v.strip().casefold())
def audit_collection(plan):
    findings=[]; inventory=[]; links=[]; counts=Counter(); names=defaultdict(list); hashes=defaultdict(list); content=defaultdict(list); ids=defaultdict(list); local={}; external=set(); refs=[]; deps={}
    def add(code,path,severity='warning',message=''):findings.append(issue(code,path,severity,message))
    def finish():
        return {'status':'blocked' if any(f['severity']=='blocking' for f in findings) else 'reviewable','native_validated':False,'scope':'supplied packages and declared identity only; no remote lookup or deletion','counts':{k:counts[k] for k in ('resources','characters','worlds','personas','lorebooks','resolved_links','external_links','unresolved_links','ambiguous_links','compact_cast_without_id','write_entries','script_entries','unknown_lore_entries')},'resources':inventory,'links':links,'findings':findings}
    if not isinstance(plan,dict) or plan.get('schema')!=SCHEMA or not isinstance(plan.get('resources'),list):
        add('collection_schema','$','blocking','Expected internal collection manifest.');return finish()
    ext=plan.get('external',[])
    if not isinstance(ext,list):add('external_type','external','blocking');ext=[]
    for i,e in enumerate(ext):
        p=f'external.{i}'
        if not isinstance(e,dict) or e.get('kind') not in tuple(KINDS.values()) or not valid_text(e.get('platform_id')):
            add('external_type',p,'blocking');continue
        pair=(e['kind'],e['platform_id'])
        if pair in external:add('duplicate_external',p)
        external.add(pair)
    for i,row in enumerate(plan['resources']):
        p=f'resources.{i}'
        if not isinstance(row,dict) or not valid_text(row.get('key')):add('resource_key',p,'blocking');continue
        key=row['key']
        if key in local:add('duplicate_key',p,'blocking');continue
        local[key]=p;counts['resources']+=1
        req=row.get('requires',[])
        if not isinstance(req,list) or any(not valid_text(x) for x in req):add('dependency_type',p+'.requires','blocking');req=[]
        deps[key]=set(req)
        pkg=row.get('package')
        if not isinstance(pkg,dict) or not isinstance(pkg.get('schema'),str) or pkg['schema'] not in KINDS:
            add('unsupported_package',p+'.package','blocking','Native vFlip package required; foreign formats go to Bridge.');continue
        schema=pkg['schema'];kind=KINDS[schema];wrapper=SCHEMAS[schema];body=pkg if wrapper is None else pkg.get(wrapper)
        counts[kind+'s']+=1
        try:
            fp=digest(pkg);result=audit_native(pkg)
        except (ValueError,TypeError,AttributeError,RecursionError,OverflowError,UnicodeError):
            add('native_package_invalid',p+'.package','blocking');continue
        inventory.append({'key':key,'kind':kind,'canonical_sha256':fp,'native_status':result['status'],'native_finding_counts':dict(Counter(f['severity'] for f in result['findings']))})
        if result['status']=='blocked':add('native_package_blocked',p+'.package','blocking','Run audit-native for detailed diagnostics.')
        hashes[fp].append(p)
        if not isinstance(body,dict):continue
        name=body.get('name')
        if valid_text(name):names[(kind,normalized_name(name))].append((p,fp))
        if 'platform_id' in row:
            if not valid_text(row['platform_id']):add('platform_id_type',p+'.platform_id','blocking')
            else:ids[(kind,row['platform_id'])].append((key,p))
        def ref(kind,target,path):
            if target is None or target=='':return
            if not valid_text(target):add('native_reference_type',path,'blocking');return
            refs.append((key,kind,target,path))
        if kind=='character':ref('world',body.get('worldId'),p+'.package.avatar.worldId')
        if kind=='world':
            lore=body.get('lorebookIds');cast=body.get('cast')
            if isinstance(lore,list):
                seen=set()
                for j,v in enumerate(lore):
                    q=p+f'.package.world.lorebookIds.{j}'
                    if valid_text(v):
                        if v in seen:add('duplicate_native_reference',q)
                        seen.add(v)
                    ref('lorebook',v,q)
            if isinstance(cast,list):
                for j,v in enumerate(cast):
                    if not isinstance(v,dict):continue
                    if not v.get('existingAvatarId'):counts['compact_cast_without_id']+=1
                    else:ref('character',v['existingAvatarId'],p+f'.package.world.cast.{j}.existingAvatarId')
        if kind=='lorebook' and isinstance(body.get('entries'),list):
            if result['status']!='blocked':inventory[-1]['context_inventory']=_context_inventory(body)
            for j,e in enumerate(body['entries']):
                if not isinstance(e,dict):continue
                mode=lore_kind(e)
                if mode is None:counts['unknown_lore_entries']+=1;continue
                counts[mode+'_entries']+=1
                value=e.get('scriptSource' if mode=='script' else 'content')
                if valid_text(value):content[(mode,digest(value))].append(p+f'.package.entries.{j}')
    for group in hashes.values():
        for p in group[1:]:add('duplicate_package',p,message='Identical canonical JSON; keep versions and identities until reviewed.')
    for group in names.values():
        if len({fp for _,fp in group})>1:
            for p,_ in group[1:]:add('name_collision',p,message='Same normalized name and kind, different package; not proof of identity.')
    for (mode,_),group in content.items():
        for p in group[1:]:add('reused_script_source' if mode=='script' else 'reused_write_text',p,message='Identical source/text elsewhere; activation, scope and state may differ. Do not merge automatically.')
    for pair,group in ids.items():
        if len(group)>1:
            for _,p in group:add('ambiguous_platform_id',p+'.platform_id','blocking','Choose one active package per declared platform identity; versions may be separate archives.')
        if pair in external:add('external_local_overlap',group[0][1]+'.platform_id',message='Local supplied package takes precedence over declared external reference.')
    for source,kind,target,path in refs:
        pair=(kind,target);hits=ids.get(pair,[]);link={'source':source,'target_kind':kind,'path':path}
        if len(hits)>1:status='ambiguous';add('ambiguous_native_reference',path,'blocking')
        elif hits:status='resolved';link['target']=hits[0][0]
        elif pair in external:status='external'
        else:status='unresolved';add('unresolved_native_reference',path,message='Not supplied or explicitly mapped; not evidence of deletion or broken live link.')
        counts[status+'_links']+=1;links.append({**link,'status':status})
    # Only author-declared local dependencies imply ordering. Native character/world
    # backlinks can legitimately be cyclic and are not an ordering constraint.
    incoming={k:0 for k in local};outgoing=defaultdict(set)
    for key,req in deps.items():
        for target in sorted(req):
            if target==key:add('self_dependency',local[key]+'.requires','blocking');continue
            if target not in local:add('missing_local_dependency',local[key]+'.requires','blocking');continue
            incoming[key]+=1;outgoing[target].add(key)
    queue=deque(sorted(k for k,n in incoming.items() if not n));visited=0
    while queue:
        key=queue.popleft();visited+=1
        for other in sorted(outgoing[key]):
            incoming[other]-=1
            if incoming[other]==0:queue.append(other)
    if visited<len(local):add('local_dependency_cycle','resources','blocking','Explicit local dependency graph contains a cycle; do not infer publication order.')
    return finish()

def load_collection_files(plan,manifest_path,loader):
    """Resolve explicit relative files only, below the manifest folder (including symlinks)."""
    from pathlib import Path
    if not isinstance(plan,dict) or not isinstance(plan.get('resources'),list):return plan
    base=Path(manifest_path).resolve().parent;rows=[]
    for row in plan['resources']:
        if not isinstance(row,dict) or 'file' not in row:rows.append(row);continue
        if 'package' in row or not valid_text(row['file']):raise ValueError('Specify exactly one source')
        relative=Path(row['file'])
        if relative.is_absolute() or '..' in relative.parts:raise ValueError('File outside collection folder')
        path=(base/relative).resolve()
        if not path.is_relative_to(base) or not path.is_file():raise ValueError('File outside collection folder or unavailable')
        rows.append({**{k:v for k,v in row.items() if k!='file'},'package':loader(path)})
    return {**plan,'resources':rows}
