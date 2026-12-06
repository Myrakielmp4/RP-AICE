"""World authoring diagnostics based on captured client export behavior.
No live validation, unlock evaluation, mutation, or cross-platform conversion.
"""
import re
from collections import defaultdict
from .editor import issue


def draft_room_id(name, index):
    """Observed client draftRoomId; not a server ID. ASCII slug, index fallback."""
    return re.sub(r'[^a-z0-9]+', '_', name.lower()).strip('_') or f'room_{index}'


def _rows(data, key):
    value = data.get(key, [])
    return value if isinstance(value, list) else []


def audit_world_links(world):
    findings = []
    def add(code, path, message, severity='warning'):
        findings.append(issue(code, path, severity, message))
    rooms, cast = _rows(world, 'rooms'), _rows(world, 'cast')
    room_ids, cast_ids = defaultdict(set), defaultdict(set)
    room_aliases, cast_aliases = defaultdict(set), defaultdict(set)
    for i, row in enumerate(rooms):
        if not isinstance(row, dict): continue
        label = row.get('name')
        if not isinstance(label, str): continue
        room_ids[draft_room_id(label, i)].add(i)
        if isinstance(row.get('id'), str) and row['id']:
            room_aliases[row['id']].add(i)
    for i, row in enumerate(cast):
        if not isinstance(row, dict): continue
        cast_ids[f'cast-{i}'].add(i)
        alias = row.get('existingAvatarId') or row.get('id')
        if isinstance(alias, str) and alias: cast_aliases[alias].add(i)
    for key, indexes in room_ids.items():
        if len(indexes)>1:
            for i in sorted(indexes): add('room_id_collision', f'world.rooms.{i}.name', 'Multiple rooms generate the same captured client draft ID; rename deliberately and review references.')
    for kind, ids, aliases in [('room',room_ids,room_aliases),('cast',cast_ids,cast_aliases)]:
        for key, indexes in aliases.items():
            if len(indexes | ids.get(key,set()))>1:
                for i in sorted(indexes):add(kind+'_alias_collision', f'world.{"rooms" if kind=="room" else "cast"}.{i}', 'Alias targets collide with another draft identity.')
    def ref(value, path, kind):
        if not isinstance(value, str) or not value.strip():
            add('reference_type',path,'Expected nonempty string reference.','blocking');return
        ids, aliases = (room_ids,room_aliases) if kind=='room' else (cast_ids,cast_aliases)
        targets = ids.get(value,set()) | aliases.get(value,set())
        if not targets: add('unresolved_'+kind+'_ref',path,'Reference not resolved in supplied world; inspect current editor.')
        elif len(targets)>1: add('ambiguous_'+kind+'_ref',path,'Reference resolves to multiple draft identities.')
        elif value not in ids: add('draft_reference_alias',path,'Captured client may remap supplied draft alias; verify native round trip.')
    def room_refs(row, path):
        if 'roomIds' not in row:return
        values=row['roomIds']
        if not isinstance(values,list):add('reference_type',path+'.roomIds','Expected array.','blocking');return
        seen=set()
        for j,value in enumerate(values):
            q=f'{path}.roomIds.{j}';ref(value,q,'room')
            if isinstance(value,str):
                if value in seen:add('duplicate_room_ref',q,'Duplicate assignment; captured client deduplicates.')
                seen.add(value)
    def walk(root, path):
        # Captured exporter remaps only these exact source/type discriminators.
        stack=[(root,path)]
        while stack:
            item,q=stack.pop()
            if isinstance(item,dict):
                if item.get('source')=='room':
                    # Current export stores target in value; historical client remapping inspected key.
                    k='value' if 'value' in item else 'key'
                    if k in item:ref(item[k],q+'.'+k,'room')
                elif item.get('type') in ('unlock_room','lock_room'):
                    if 'key' in item:ref(item['key'],q+'.key','room')
                elif item.get('source')=='cast_present' or item.get('type') in ('unlock_character','lock_character'):
                    if 'key' in item:ref(item['key'],q+'.key','cast')
                stack.extend((v,q+'.'+k) for k,v in reversed(list(item.items())) if isinstance(v,(dict,list)))
            elif isinstance(item,list):stack.extend((v,q+'.'+str(i)) for i,v in reversed(list(enumerate(item))) if isinstance(v,(dict,list)))
    for i,row in enumerate(cast):
        if isinstance(row,dict):room_refs(row,f'world.cast.{i}')
    gate_ids=set()
    for key in ('storyVisuals','castGates'):
        if key in world and not isinstance(world[key],list):add('type','world.'+key,'Expected array.','blocking')
        for i,row in enumerate(_rows(world,key)):
            q=f'world.{key}.{i}'
            if not isinstance(row,dict):add('type',q,'Expected object.','blocking');continue
            if key=='storyVisuals':room_refs(row,q)
            else:
                if 'id' in row:
                    ref(row['id'],q+'.id','cast')
                    if isinstance(row['id'],str):
                        if row['id'] in gate_ids:add('duplicate_cast_gate',q+'.id','Multiple gates target the same declared cast reference; review condition composition.')
                        gate_ids.add(row['id'])
                walk(row.get('access'),q+'.access')
    walk(world.get('chapters'),'world.chapters')
    return {'findings':findings,'inventory':{'rooms':len(rooms),'cast':len(cast),'draft_room_ids':len(room_ids),'cast_gates':len(_rows(world,'castGates')),'story_visuals':len(_rows(world,'storyVisuals'))}}


def review_world(data):
    from .native import audit_native
    if not isinstance(data,dict) or data.get('schema')!='vflip_world_v1':
        return {'status':'blocked','native_validated':False,'findings':[issue('world_schema','schema','blocking','Expected native world; Bridge owns foreign conversions.')]}
    result=audit_native(data)
    if result['status']=='blocked':return result
    world=data['world'];f=result['findings']
    def warn(code,path,message):f.append(issue(code,path,'warning',message))
    def populated(d,k):return isinstance(d.get(k),str) and bool(d[k].strip())
    for k in ('premise','setting','userRole'):
        if not populated(world,k):warn('world_'+{'premise':'premise','setting':'setting','userRole':'role'}[k]+'_gap','world.'+k,'Review narrative purpose; may be deliberately open, not an automatic penalty.')
    rooms=_rows(world,'rooms');cast=_rows(world,'cast')
    if world.get('navigationMode')!='freeform' and rooms and all(isinstance(r,dict) and r.get('startsOpen') is False for r in rooms):warn('no_initial_open_room','world.rooms','All rooms explicitly start closed; review entry route and unlock progression. Runtime not simulated.')
    shared=defaultdict(set)
    for i,r in enumerate(cast):
        if isinstance(r,dict):
            for ref in _rows(r,'roomIds'):
                if isinstance(ref,str) and ref.strip():shared[ref].add(i)
    if any(len(indexes)>=2 for indexes in shared.values()) and not populated(world,'groupScenario'):
        warn('shared_room_scenario_gap','world.groupScenario','Multiple cast members share a declared room. Review a common opening to avoid conflicting solo scenarios; not a mandatory field.')
    for i,r in enumerate(rooms):
        if not isinstance(r,dict):continue
        if world.get('navigationMode')=='freeform' and r.get('startsOpen') is False:
            warn('freeform_lock_review',f'world.rooms.{i}.startsOpen','Current free-exploration UI opens all rooms; verify intended lock and native navigation mapping.')
        for k in ('description','intro'):
            if not populated(r,k):warn('room_narrative_gap',f'world.rooms.{i}.{k}','Consider room purpose and playable arrival; optional if not needed.')
    for i,r in enumerate(cast):
        if not isinstance(r,dict):continue
        if not r.get('roomIds'):warn('unassigned_cast',f'world.cast.{i}.roomIds','No room assignment declared; inspect intended availability.')
        if not populated(r,'existingAvatarId'):
            for k in ('name','bio','personality','greeting'):
                if not populated(r,k):warn('cast_narrative_gap',f'world.cast.{i}.{k}','Review compact cast fields or verify linked character on its own page.')
    result['scope']='offline world editorial and structural review; no automatic score or runtime simulation'
    return result


def compare_world(before,after):
    a,b=review_world(before),review_world(after)
    if any(x['status']=='blocked' for x in (a,b)):
        return {'status':'blocked','native_validated':False,'findings':[issue('invalid_revision','world','blocking','Both revisions must be structurally reviewable native worlds.')], 'before':a,'after':b}
    old,new=before['world'],after['world'];f=[]
    def warn(c,p,m):f.append(issue(c,p,'warning',m))
    def diff(x,y,path):
        if isinstance(x,dict) and isinstance(y,dict):
            for k in sorted(y.keys()-x.keys()):warn('field_added',path+'.'+k,'Field added; inspect intended scope.')
            for k in sorted(x.keys()-y.keys()):warn('field_removed',path+'.'+k,'Field removed; confirm intentional, including unknown metadata.')
            for k in sorted(x.keys()&y.keys()):diff(x[k],y[k],path+'.'+k)
        elif isinstance(x,list) and isinstance(y,list):
            if len(y)>len(x):warn('array_grown',path,'Array has more elements; inspect references.')
            if len(y)<len(x):warn('array_shrunk',path,'Array has fewer elements; confirm intentional.')
            for i,(l,r) in enumerate(zip(x,y)):diff(l,r,path+'.'+str(i))
        elif type(x) is not type(y):warn('field_type_changed',path,'Field representation changed.')
        elif x!=y:warn('field_changed',path,'Value changed; compare meaning against canon and intended revision.')
    diff(before,after,'$')
    def ids(w):return {draft_room_id(r['name'],i) for i,r in enumerate(_rows(w,'rooms')) if isinstance(r,dict) and isinstance(r.get('name'),str)}
    if ids(old)-ids(new):warn('room_id_removed','world.rooms','Draft room identity removed or renamed; recheck all assignments, conditions and visuals.')
    if old.get('name')!=new.get('name'):warn('world_identity_changed','world.name','World name changed; confirm creative intent.')
    for i,(x,y) in enumerate(zip(_rows(old,'cast'),_rows(new,'cast'))):
        if isinstance(x,dict) and isinstance(y,dict) and x.get('name')!=y.get('name'):warn('cast_index_changed',f'world.cast.{i}','Cast position now has a different name; index-based gates and chapter references may change meaning.')
    return {'status':'reviewable','native_validated':False,'scope':'structural comparison, not semantic equivalence','findings':f,'before':a,'after':b}
