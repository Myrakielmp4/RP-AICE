"""Explicit local resource identities, conservative sharing and change impact.
Internal editorial inventory only; never merges books or attaches remote objects.
"""
from collections import defaultdict, deque
from copy import deepcopy
from .reverse import digest, encoded
from .lore_profiles import standard_book, validate_embedded_card, static_lore_source, size, require

KINDS = {'character','lorebook','world','persona','script','scenario','memory','other'}
CARD_FORMATS = {'ccv2-card':'ccv2-embedded','ccv3-card':'ccv3-embedded'}
BOOK_FORMATS = {'ccv2-book':'ccv2-book','ccv3-book':'ccv3-book','lorebook-v3':'ccv3-book','st-world-info':'st-world-info'}
FIELDS = {'id','kind','source','format','universe','branch','scope','depends_on','embedded_book_id','embedded_book_scope'}
MAX_RESOURCES = 512
MAX_LINKS = 8192


def _text(value):
    return type(value) is str and bool(value.strip()) and value == value.strip() and len(value)<=256


def _json(value):
    # Python callers must respect the same JSON object key contract as the CLI.
    size(value)  # bound size/depth and reject cyclic or nonfinite inputs first
    todo=[value]
    while todo:
        v=todo.pop()
        if type(v) is dict:
            require(all(type(k) is str for k in v), '/', 'JSON object keys must be strings')
            todo.extend(v.values())
        elif type(v) is list:todo.extend(v)
        else:require(v is None or type(v) in (str,int,float,bool), '/', 'JSON values only')


def _scan(inventory):
    _json(inventory)
    require(type(inventory) is dict and set(inventory)=={'coverage','resources'}, '/', 'expected coverage and resources')
    require(inventory['coverage'] in ('partial','complete'), '/coverage', 'declare supplied inventory coverage')
    rows=inventory['resources']
    require(type(rows) is list and len(rows)<=MAX_RESOURCES, '/resources', 'bounded resource list required')
    records={}; copies=defaultdict(list); links=set(); scopes={}
    for i,r in enumerate(rows):
        path=f'/resources/{i}'
        require(type(r) is dict and set(r)<=FIELDS and FIELDS-{'embedded_book_id','embedded_book_scope'}<=set(r),path,'invalid resource record')
        require(all(_text(r[k]) for k in ('id','universe','branch','scope','format','kind')),path,'explicit local identity, format and scope required')
        ident=r['id'];kind=r['kind'];fmt=r['format'];scope=(r['universe'],r['branch'],r['scope']);source=r['source']
        require(ident not in records,path+'/id','duplicate resource identity')
        require(kind in KINDS,path+'/kind','unknown resource kind')
        require(type(r['depends_on']) is list and all(_text(x) for x in r['depends_on']) and len(set(r['depends_on']))==len(r['depends_on']),path+'/depends_on','unique explicit dependency IDs required')
        records[ident]=r;scopes[ident]=scope
        for dep in r['depends_on']:links.add((ident,dep))
        embedded_fields={'embedded_book_id','embedded_book_scope'} & r.keys()
        if fmt in CARD_FORMATS:
            require(kind=='character',path,'card must be a character')
            selection=CARD_FORMATS[fmt];data=validate_embedded_card(source,selection)
            if 'character_book' in data:
                require(embedded_fields=={'embedded_book_id','embedded_book_scope'} and all(_text(r[k]) for k in embedded_fields),path,'declare embedded book identity and scope')
                book,prefix=standard_book(source,selection);bid=r['embedded_book_id']
                copies[bid].append({'carrier':ident,'scope':(scope[0],scope[1],r['embedded_book_scope']),'edition':selection.replace('-embedded','-book'),'format':selection,'path':prefix,'sha256':digest(book)})
                links.add((ident,bid))
            else:require(not embedded_fields,path,'declared embedded book is absent')
        elif fmt in BOOK_FORMATS:
            require(kind=='lorebook' and not embedded_fields,path,'invalid standalone book record')
            if fmt=='st-world-info':
                detected,book,prefix,_,_=static_lore_source(source)
                require(detected=='sillytavern_world_info',path,'explicit World Info source expected')
            else:book,prefix=standard_book(source,fmt)
            copies[ident].append({'carrier':ident,'scope':scope,'edition':BOOK_FORMATS[fmt],'format':fmt,'path':prefix,'sha256':digest(book)})
        else:
            require(fmt=='opaque' and not embedded_fields,path,'unsupported format; use opaque only for dependency inventory')
    require(len(links)<=MAX_LINKS,'/resources','too many dependency links')
    books={}; duplicate_groups=defaultdict(list)
    for bid,items in sorted(copies.items()):
        if bid in records:
            require(records[bid]['kind']=='lorebook' and records[bid]['format'] in BOOK_FORMATS,'/resources','embedded book identity collides with nonstandard resource')
        signatures={(c['edition'],c['sha256']) for c in items};bscopes={c['scope'] for c in items}
        status=('scope_conflict' if len(bscopes)!=1 else 'divergent_copies' if len(signatures)!=1 else 'exact_declared_copies' if len(items)>1 else 'single_copy')
        if len(bscopes)==1:scopes[bid]=next(iter(bscopes))
        if status in ('single_copy','exact_declared_copies'):duplicate_groups[(next(iter(bscopes)),next(iter(signatures)))].append(bid)
        books[bid]={'status':status,'carriers':sorted(c['carrier'] for c in items),'copies':sorted(items,key=lambda c:c['carrier']),'dependents':sorted(a for a,b in links if b==bid)}
    nodes=set(records)|set(books);unresolved=[]
    for a,b in sorted(links):
        if b not in nodes:status='not_supplied' if inventory['coverage']=='partial' else 'missing_from_declared_complete_inventory'
        elif a not in scopes or b not in scopes or scopes[a][:2]!=scopes[b][:2]:status='cross_canon_review'
        elif b in books and scopes[b][2]!='world' and scopes[a][2]!=scopes[b][2]:status='cross_scope_review'
        else:continue
        unresolved.append({'from':a,'to':b,'status':status})
    fingerprints={ident:digest(r) for ident,r in records.items()}
    for bid,g in books.items():
        # Do not let unrelated card text change the book revision.
        fingerprints[bid]=digest({'record':fingerprints.get(bid),'copies':g['copies']})
    report={'schema':'rp-aice-bridge.shared-resources/v1','inventory_sha256':digest(inventory),'coverage_complete':inventory['coverage']=='complete' and not unresolved and all(g['status'] not in ('scope_conflict','divergent_copies') for g in books.values()),'books':books,'duplicate_candidates':sorted(sorted(ids) for ids in duplicate_groups.values() if len(ids)>1),'unresolved_links':unresolved,'resource_sha256':fingerprints,'native_verified':False,'semantic_verified':False,'status':'editorial_review_required','scope':'Declared JSON resources and associations only. Exact copies are not semantic, runtime or attachment equivalence. No automatic merging.'}
    return report,records,links


def audit(inventory):
    return _scan(inventory)[0]


def impact(request):
    require(type(request) is dict and set(request)=={'before','after'},'/','before and after inventories required')
    old,_,oldlinks=_scan(request['before']);new,_,newlinks=_scan(request['after'])
    a,b=old['resource_sha256'],new['resource_sha256'];changed={k for k in a.keys()|b.keys() if a.get(k)!=b.get(k)}
    reverse=defaultdict(set)
    for consumer,dependency in oldlinks|newlinks:reverse[dependency].add(consumer)
    affected=set(changed);queue=deque(changed)
    while queue:
        for consumer in reverse[queue.popleft()]:
            if consumer not in affected:affected.add(consumer);queue.append(consumer)
    return {'schema':'rp-aice-bridge.shared-impact/v1','before_sha256':old['inventory_sha256'],'after_sha256':new['inventory_sha256'],'changed':sorted(changed),'added':sorted(b.keys()-a.keys()),'removed':sorted(a.keys()-b.keys()),'affected':sorted(affected),'association_changes':{'added':[list(e) for e in sorted(newlinks-oldlinks)],'removed':[list(e) for e in sorted(oldlinks-newlinks)]},'coverage_complete':old['coverage_complete'] and new['coverage_complete'],'native_verified':False,'semantic_verified':False,'status':'recheck_required','scope':'Reverse closure of declared old/new dependencies, including removed resources. Unknown dependencies may exist; no automatic edits.'}


def plan_shared_lore(request):
    require(type(request) is dict and {'inventory','book_id','carrier_id','target'}<=set(request)<={'inventory','book_id','carrier_id','target','name'},'/','inventory, book_id, carrier_id and target required')
    require(all(_text(request[k]) for k in ('book_id','carrier_id','target')),'/','explicit IDs and target required')
    report,records,_=_scan(request['inventory'])
    return _plan_selected_lore(request,report,records)


def _selection(report,bid,carrier):
    g=report['books'].get(bid)
    require(g is not None and g['status'] in ('single_copy','exact_declared_copies'),'/book_id','missing or divergent book; reconcile source before conversion')
    require(not any(x['to']==bid for x in report['unresolved_links']),'/book_id','unresolved book associations require review')
    copy=next((x for x in g['copies'] if x['carrier']==carrier),None)
    require(copy is not None,'/carrier_id','select an actual source carrier; no inferred authority')
    return g,copy


def _plan_selected_lore(request,report,records):
    bid=request['book_id'];carrier=request['carrier_id'];target=request['target']
    g,copy=_selection(report,bid,carrier)
    source=records[carrier]['source'];fmt=copy['format'];r={'source':source,'source_format':fmt}
    name=request.get('name')
    if 'name' in request:require(_text(name) and target in ('saucepan','vflip','janitor'),'/name','explicit destination name only for static routes')
    if fmt=='st-world-info':
        require(target in ('saucepan','vflip','janitor'),'/target','use existing same-format or explicit World Info profile route; no implicit intermediary')
        fmt=None  # existing static adapter identifies World Info natively
    if target=='sillytavern':
        from .lore_profiles import plan_lore_profile
        plan=plan_lore_profile(dict(r,target_format='st-world-info',target_profile='sillytavern'))
    elif target=='risu':
        from .risu_lore import plan_risu
        plan=plan_risu(r)
    elif target=='agnai':
        from .agnai_memory import plan_agnai
        plan=plan_agnai(r)
    elif target=='saucepan':
        from .conversion import convert
        plan=convert(source,name=name,source_format=fmt)
    elif target=='vflip':
        from .static_targets import plan_vflip_lore
        plan=plan_vflip_lore(source,name=name,source_format=fmt)
    elif target=='janitor':
        from .reverse import plan_janitor_lore
        plan=plan_janitor_lore(source,name=name,source_format=fmt)
    else:raise ValueError('Unsupported shared lore destination')
    return {'schema':'rp-aice-bridge.shared-lore-plan/v1','inventory_sha256':report['inventory_sha256'],'book_id':bid,'carrier_id':carrier,'source_path':copy['path'],'book_sha256':copy['sha256'],'target':target,'plan':plan,'association_review':g['dependents'],'unresolved_links':report['unresolved_links'],'coverage_complete':report['coverage_complete'],'native_verified':False,'semantic_verified':False,'status':'editorial_review_required','scope':'One existing adapter plan, not an attachment or build. Re-audit inventory after any change; review each association and use original source and existing destination build gate.'}


# Assembly is deliberately separate from conversion: one destination payload per
# logical book (or ordered Janitor parts), or one explicit same-edition card copy
# per consumer. Neither operation performs a native attachment.
EXPORT_TARGETS = {'sillytavern','risu','agnai','saucepan','vflip','janitor'}


def plan_shared_export(request):
    _json(request)
    required={'inventory','book_id','carrier_id','target','mode','consumers'}
    require(type(request) is dict and required<=set(request)<=required|{'name'}, '/', 'explicit shared export request required')
    require(all(_text(request[k]) for k in ('book_id','carrier_id','target','mode')), '/', 'explicit local IDs, target and mode required')
    report,records,_=_scan(request['inventory'])
    return _plan_shared_export(request,report,records)


def _plan_shared_export(request,report,records):
    # Stack requests already validated their shared inventory and each selection.
    bid,carrier,target,mode=(request[k] for k in ('book_id','carrier_id','target','mode'))
    g,c=_selection(report,bid,carrier)
    consumers=request['consumers']
    require(type(consumers) is list and consumers and all(_text(x) for x in consumers) and len(set(consumers))==len(consumers), '/consumers', 'select unique explicit consumers')
    require(all(x in g['dependents'] and x in records for x in consumers), '/consumers', 'consumer must be a supplied, declared dependent of this book')
    consumers=sorted(consumers)
    p={'schema':'rp-aice-bridge.shared-export-plan/v1','inventory_sha256':report['inventory_sha256'],'book_id':bid,'carrier_id':carrier,'book_sha256':c['sha256'],'source_path':c['path'],'source_format':c['format'],'target':target,'mode':mode,'consumers':consumers,'unselected_consumers':sorted(set(g['dependents'])-set(consumers)),'coverage_complete':report['coverage_complete'],'unresolved_links':report['unresolved_links'],'conversion':None,'projections':[],'native_verified':False,'semantic_verified':False,'free_release_status':'PROVISIONAL','scope':'Explicit selected associations only; no native attachment, global activation, account entitlement or automatic merging. Review each consumer and preserve external resources.'}
    if mode=='independent':
        require(target in EXPORT_TARGETS,'/target','unsupported independent destination')
        if target=='sillytavern' and c['format']=='st-world-info':
            require('name' not in request,'/name','same-format reuse preserves original source')
            # Exact JSON relay, not a new strict World Info validator.
            p['conversion']={'route':'exact-world-info-reuse','source_sha256':digest(records[carrier]['source']),'candidate_sha256':digest(records[carrier]['source'])}
        else:
            args={k:request[k] for k in ('inventory','book_id','carrier_id','target','name') if k in request}
            p['conversion']=_plan_selected_lore(args,report,records)
    elif mode=='embedded':
        require(target=='tavern-card' and 'name' not in request,'/target','embedding is an explicit Tavern interchange operation; no native target or rename inferred')
        require(c['edition'] in ('ccv2-book','ccv3-book'),'/book_id','same-edition Character Book required; use explicit conversion before embedding World Info or another edition')
        for ident in consumers:
            row=records[ident];fmt=row['format']
            require(row['kind']=='character' and fmt in CARD_FORMATS and CARD_FORMATS[fmt].replace('-embedded','-book')==c['edition'], '/consumers/'+ident,'same-edition full Character Card required')
            data=validate_embedded_card(row['source'],CARD_FORMATS[fmt])
            require('character_book' not in data or row.get('embedded_book_id')==bid, '/consumers/'+ident,'different embedded book; never overwrite or merge implicitly')
            p['projections'].append({'consumer':ident,'card_sha256':digest(row['source']),'action':'retain' if 'character_book' in data else 'embed','target_path':'/data/character_book'})
    else:raise ValueError('Unsupported shared export mode')
    p['plan_sha256']=digest(p)
    size(p)
    return deepcopy(p)


def build_shared_export(request):
    _json(request)
    require(type(request) is dict and set(request)=={'request','plan_sha256','reviewed','classification_reviewed','association_reviews','review'}, '/', 'exact reviewed shared export request required')
    p=plan_shared_export(request['request'])
    require(request['plan_sha256']==p['plan_sha256'],'/plan_sha256','stale plan or changed inventory; replan')
    require(request['reviewed'] is True and request['classification_reviewed'] is True,'/','explicit editorial and classification review required')
    reviews=request['association_reviews'];a=request['review']
    require(type(reviews) is dict and set(reviews)==set(p['consumers']) and all(type(x) is str and x.strip() for x in reviews.values()),'/association_reviews','one nonblank review per selected consumer')
    require(type(a) is dict,'/review','destination review object required')
    records={r['id']:r for r in request['request']['inventory']['resources']}
    source=records[p['carrier_id']]['source'];target=p['target'];bid=p['book_id'];artifacts=[];associations=[]
    def artifact(ident,kind,payload,mapping):
        # No path construction from user IDs. Artifacts are separate JSON values.
        artifacts.append({'id':ident,'kind':kind,'filename':f'artifact-{len(artifacts)+1:03d}.json','payload':payload,'sha256':digest(payload),'bytes':len(encoded(payload)),'mapping':deepcopy(mapping)})
    if p['mode']=='embedded':
        require(not a,'/review','same-edition exact copy cannot be edited in build; replan source')
        book,_=standard_book(source,p['source_format'])
        # Bound total output before constructing all copies, including repeated book bytes.
        book_bytes=len(encoded(book))
        estimate=sum(len(encoded(records[x['consumer']]['source']))+(book_bytes if x['action']=='embed' else 0) for x in p['projections'])
        require(estimate<=8*1024*1024,'/consumers','local aggregate 8 MiB payload limit; select smaller batch')
        for projection in p['projections']:
            ident=projection['consumer'];card=deepcopy(records[ident]['source'])
            if projection['action']=='embed':card['data']['character_book']=deepcopy(book)
            validate_embedded_card(card,CARD_FORMATS[records[ident]['format']])
            artifact(ident,'character_card',card,[{'source':p['source_path'],'target':'/data/character_book'}])
            associations.append({'consumer':ident,'book_id':bid,'artifacts':[ident],'placement':'embedded_snapshot','attached':False})
    else:
        conversion=p['conversion']
        if conversion.get('route')=='exact-world-info-reuse':
            require(not a,'/review','exact source relay does not accept edits')
            payloads=[source];mappings=[[{'source':'','target':''}]];kind='world_info'
        else:
            q=conversion['plan'];base={'source':source,'reviewed':True,'classification_reviewed':True,'source_sha256':q['source_sha256']}
            if 'source_format' in q:base['source_format']=q['source_format']
            if target in ('sillytavern','risu','agnai'):
                require(set(a)=={'accepted_losses'},'/review','exact accepted loss paths required')
                base.update(a,candidate_sha256=q['candidate_sha256'])
                if target=='sillytavern':
                    from .lore_profiles import build_lore_profile as builder
                    base.update(target_format='st-world-info',target_profile='sillytavern')
                elif target=='risu':from .risu_lore import build_risu as builder
                else:from .agnai_memory import build_agnai as builder
            else:
                base['name']=q['draft']['name']
                fields={'reviewed_draft_sha256','resolutions'}
                if target=='saucepan':
                    from .conversion import build as builder
                    fields|={'draft','metadata'}
                elif target=='vflip':
                    from .static_targets import build_vflip_lore as builder
                    fields.add('lorebook')
                else:
                    from .reverse import partition_lore as builder
                    fields|={'entries','max_bytes'}
                    require(type(a.get('max_bytes')) is int and 0<a['max_bytes']<=400000,'/review/max_bytes','explicit positive budget at or below project 400000-byte baseline required')
                require(set(a)==fields,'/review','exact destination draft/metadata review fields required; source overrides forbidden')
                base.update(a)
            result=builder(base)
            require(result.get('ready') is True,'/review','destination builder refused: '+str(result.get('errors',[])))
            payloads=[x['payload'] for x in result['parts']] if target=='janitor' else [result['payload']]
            mappings=[x['mapping'] for x in result['parts']] if target=='janitor' else [q['mapping']]
            kind={'sillytavern':'world_info','risu':'risu_lore','agnai':'agnai_memory','saucepan':'saucepan_lorebook','vflip':'vflip_lorebook','janitor':'janitor_static_part'}[target]
        require(bool(payloads),'/review','empty export; resolve withheld content before delivery')
        for i,(payload,mapping) in enumerate(zip(payloads,mappings),1):artifact(f'{bid}:{i}',kind,deepcopy(payload),mapping)
        ids=[x['id'] for x in artifacts]
        associations=[{'consumer':ident,'book_id':bid,'artifacts':list(ids),'placement':'independent_manual_review','attached':False} for ident in p['consumers']]
    result={'schema':'rp-aice-bridge.shared-export-result/v1','plan_sha256':request['plan_sha256'],**{k:p[k] for k in ('inventory_sha256','book_id','carrier_id','book_sha256','source_path','source_format','target','mode')},'artifacts':artifacts,'associations':associations,'unselected_consumers':p['unselected_consumers'],'unresolved_links':p['unresolved_links'],'coverage_complete':p['coverage_complete'],'native_verified':False,'semantic_verified':False,'free_release_status':'PROVISIONAL','status':'candidate_requires_native_review','scope':'Separate candidate payloads and source correspondence from the reviewed plan (not semantic equivalence); internal report is not an import schema. No remote links. Recheck actual effective context, policy, entitlement, native readback and all bindings before use.'}
    size(result)
    return result


# A stack is a delivery plan, not an execution model. Keep existing adapter
# review and export gates; never combine books merely to simulate a native link.
MAX_STACK_GROUPS = 64
ST_STRATEGIES = {'unknown','sorted_evenly','character_first','global_first'}


def _stack_overlap(rows_by_book, bids):
    groups=defaultdict(list);unmodeled=[]
    for bid in bids:
        for row in rows_by_book[bid]:
            if row['disabled']:continue
            ref={'book_id':bid,'path':row['path']}
            if row['unsafe_keys'] or row['dynamic']:unmodeled.append(ref)
            if row['body'].strip():groups[('identical_body',digest(row['body']))].append(ref)
            if not row['dynamic']:
                for key in sorted({k.casefold() for k in row['keys'] if k.strip()}):
                    groups[('shared_literal_key',key)].append(ref)
            if row['entry'].get('constant') is True:groups[('constant_candidate','')].append(ref)
    overlap=[]
    for (kind,key),entries in sorted(groups.items()):
        if len({r['book_id'] for r in entries})>1:
            overlap.append({'kind':kind,'key':key,'entries':entries})
    return overlap,unmodeled


def _stack_request(request):
    _json(request)
    require(type(request) is dict and set(request)=={'inventory','target','st_strategy','stacks'},'/','inventory, target, st_strategy and stacks required')
    target=request['target'];strategy=request['st_strategy']
    require(_text(target) and target in EXPORT_TARGETS,'/target','supported independent destination required')
    require(_text(strategy) and strategy in ST_STRATEGIES and (target=='sillytavern' or strategy=='unknown'),'/st_strategy','ST strategy only for SillyTavern; unknown otherwise')
    report,records,_=_scan(request['inventory']);stacks=request['stacks']
    require(type(stacks) is list and 0<len(stacks)<=MAX_RESOURCES,'/stacks','select supplied character consumers')
    by_group={};source_selections={};rows_by_book={};out=[];seen=set()
    known=defaultdict(set)
    for bid,g in report['books'].items():
        for consumer in g['dependents']:known[consumer].add(bid)
    for i,stack in enumerate(stacks):
        path=f'/stacks/{i}'
        require(type(stack) is dict and set(stack)=={'consumer','primary','books'},path,'explicit consumer, primary (or null) and ordered books required')
        ident=stack['consumer'];primary=stack['primary'];books=stack['books']
        require(_text(ident) and ident not in seen and ident in records and records[ident]['kind']=='character',path+'/consumer','unique supplied character required')
        seen.add(ident)
        require(primary is None or (_text(primary) and target=='sillytavern'),path+'/primary','only ST can select a primary book in this profile')
        require(type(books) is list and books,path+'/books','nonempty book list required')
        bids=[];placements=[]
        for j,b in enumerate(books):
            bp=path+f'/books/{j}'
            require(type(b) is dict and {'book_id','carrier_id','mode'}<=set(b)<={'book_id','carrier_id','mode','name'},bp,'explicit book/carrier/mode required')
            require(all(_text(b[k]) for k in ('book_id','carrier_id','mode')),bp,'invalid selection')
            bid,carrier,mode=(b[k] for k in ('book_id','carrier_id','mode'))
            require(bid not in bids and bid in known[ident],bp,'unique declared book dependency required')
            require(mode=='independent' or (mode=='embedded' and target=='sillytavern' and primary==bid),bp,'only the selected ST primary may be embedded')
            require('name' not in b or (_text(b['name']) and mode=='independent' and target in ('saucepan','vflip','janitor')),bp+'/name','name only for static routes')
            selection=(carrier,b.get('name'))
            require(bid not in source_selections or source_selections[bid]==selection,bp,'one explicit carrier and name per logical book throughout this delivery')
            if bid not in source_selections:
                source_selections[bid]=selection
                _,copy=_selection(report,bid,carrier)
                fmt=None if copy['format']=='st-world-info' else copy['format']
                *_,rows=static_lore_source(records[carrier]['source'],fmt)
                rows_by_book[bid]=rows
            key=(bid,mode)
            if key not in by_group:
                require(len(by_group)<MAX_STACK_GROUPS,path,'local delivery group limit exceeded; split review into smaller inventories')
                q={'inventory':request['inventory'],'book_id':bid,'carrier_id':carrier,'target':'tavern-card' if mode=='embedded' else target,'mode':mode,'consumers':[]}
                if 'name' in b:q['name']=b['name']
                by_group[key]=q
            by_group[key]['consumers'].append(ident)
            bids.append(bid);placements.append({'book_id':bid,'mode':mode,'binding':'character_primary' if bid==primary else 'character_additional' if target=='sillytavern' else 'independent_review'})
        require(set(bids)==known[ident],path+'/books','include every supplied direct book dependency for this consumer; reconcile inventory before excluding a book')
        require(primary is None or primary in bids,path+'/primary','primary must be a selected book')
        overlaps,unmodeled=_stack_overlap(rows_by_book,bids)
        embedded=records[ident].get('embedded_book_id')
        out.append({'consumer':ident,'primary':primary,'books':bids,'placements':placements,'existing_embedded_independent':embedded if any(x['book_id']==embedded and x['mode']=='independent' for x in placements) else None,'overlaps':overlaps,'unmodeled_entries':unmodeled,'activation_verified':False})
        size(out)
    # Deterministic grouping avoids repeated builds for one book/placement.
    groups=[];requests={}
    for i,(key,q) in enumerate(sorted(by_group.items()),1):
        ident=f'g{i:03d}';requests[ident]=q
        groups.append({'id':ident,'plan':_plan_shared_export(q,report,records)})
        size(groups)
    p={'schema':'rp-aice-bridge.lore-stack-plan/v1','inventory_sha256':report['inventory_sha256'],'target':target,'st_strategy':strategy,'stacks':out,'groups':groups,'coverage_complete':report['coverage_complete'],'unresolved_links':report['unresolved_links'],'native_verified':False,'semantic_verified':False,'free_release_status':'PROVISIONAL','scope':'Declared character book associations only. Order is editorial, strategy is a supplied ST setting, not execution. Overlaps are candidates, not activation or contradiction findings. Global/persona/chat sources must be reviewed separately; no automatic merging or native links.'}
    p['plan_sha256']=digest(p);size(p)
    return p,requests


def plan_lore_stack(request):
    return _stack_request(request)[0]


def build_lore_stack(request):
    from context_ledger import evaluate,SCENARIOS
    _json(request)
    require(type(request) is dict and set(request)=={'request','plan_sha256','reviewed','classification_reviewed','group_reviews','stack_reviews','context_ledgers'},'/','exact reviewed stack request required')
    p,requests=_stack_request(request['request'])
    require(request['plan_sha256']==p['plan_sha256'],'/plan_sha256','stale stack; replan')
    require(request['reviewed'] is True and request['classification_reviewed'] is True,'/','explicit editorial and classification review required')
    ids={s['consumer'] for s in p['stacks']};notes=request['stack_reviews'];ledgers=request['context_ledgers'];reviews=request['group_reviews']
    require(type(notes) is dict and set(notes)==ids and all(type(v) is str and v.strip() for v in notes.values()),'/stack_reviews','separate scope/overlap/placement review for each consumer required')
    require(type(ledgers) is dict and set(ledgers)==ids,'/context_ledgers','one context ledger per consumer required')
    require(type(reviews) is dict and set(reviews)==set(requests),'/group_reviews','one review per export group required')
    context={}
    for s in p['stacks']:
        ident=s['consumer'];ledger=ledgers[ident];path='/context_ledgers/'+ident
        result=evaluate(ledger)
        require(result['limit'].get('free_evidence')!='paid',path,'paid-only context is not a permitted release requirement')
        expected={'book:'+b for b in s['books']}
        for scenario in SCENARIOS:
            components=ledger['scenarios'][scenario]['components']
            rows=[r for r in components if r['id'].startswith('book:')]
            require({r['id'] for r in rows}==expected and all(r['category']=='injections' for r in rows),path+'/'+scenario,'account for every selected book once as injections (0 or unknown allowed); no unselected book rows')
            require(not result['scenarios'][scenario]['status'].endswith('_OVERFLOW'),path+'/'+scenario,'supplied context budget overflows; revise before build')
        context[ident]=result
    artifacts=[];associations=[];placements={(s['consumer'],x['book_id']):x['binding'] for s in p['stacks'] for x in s['placements']}
    for group in p['groups']:
        gid=group['id'];r=reviews[gid]
        require(type(r) is dict and set(r)=={'association_reviews','review'},'/group_reviews/'+gid,'exact association and adapter reviews required')
        built=build_shared_export({'request':requests[gid],'plan_sha256':group['plan']['plan_sha256'],'reviewed':True,'classification_reviewed':True,**r})
        local={}
        for a in built['artifacts']:
            # Local IDs are generated independently from potentially colliding user IDs.
            ident=f'artifact-{len(artifacts)+1:03d}';local[a['id']]=ident
            artifacts.append({**a,'id':ident,'filename':ident+'.json','group_id':gid,'book_id':built['book_id'],'original_artifact_id':a['id']})
        for a in built['associations']:
            associations.append({**a,'artifacts':[local[x] for x in a['artifacts']],'binding':placements[(a['consumer'],a['book_id'])],'group_id':gid})
        size(artifacts)
    result={'schema':'rp-aice-bridge.lore-stack-result/v1','plan_sha256':p['plan_sha256'],'inventory_sha256':p['inventory_sha256'],'target':p['target'],'st_strategy':p['st_strategy'],'stacks':p['stacks'],'context':context,'artifacts':artifacts,'associations':associations,'coverage_complete':p['coverage_complete'],'unresolved_links':p['unresolved_links'],'native_verified':False,'semantic_verified':False,'free_release_status':'PROVISIONAL','status':'candidate_requires_native_review','scope':'Reviewed local candidates; supplied ledger arithmetic is not native measurement, activation or free entitlement. Validate actual destination payloads, current policy, all associations, overlaps and effective prompt after native readback.'}
    size(result)
    return result


def _replay_stack_baseline(request):
    """Replay original reviews, pin only previously generated Saucepan IDs.

    Never recover IDs from the observed destination: only the frozen original
    reviewed build result, bound to its retained digest, is eligible.
    """
    frozen=request.get('baseline');expected=request['baseline_sha256']
    require('baseline' not in request or (type(frozen) is dict and digest(frozen)==expected),'/baseline','frozen original must match retained baseline digest')
    baseline=build_lore_stack(request['build'])
    if digest(baseline)==expected:return baseline
    require(baseline['target']=='saucepan' and frozen is not None,'/baseline_sha256','regenerated reviewed export differs; recover the original build and, for generated Saucepan IDs, its frozen report')
    archived=frozen.get('artifacts');require(type(archived) is list and len(archived)==len(baseline['artifacts']),'/baseline/artifacts','original artifact list required')
    require(all(type(x) is dict and _text(x.get('id')) for x in archived) and len({x['id'] for x in archived})==len(archived),'/baseline/artifacts','unique original artifact IDs required')
    by_id={x['id']:x for x in archived};replay=deepcopy(request['build'])
    for a in baseline['artifacts']:
        old=by_id.get(a['id']);require(old is not None and old.get('group_id')==a['group_id'] and old.get('kind')==a['kind'],'/baseline/artifacts','original group and kind must match')
        meta=replay['group_reviews'][a['group_id']]['review']['metadata'];payload=old.get('payload')
        require(type(payload) is dict,'/baseline/artifacts','original payload required')
        if meta.get('object_id') is None and meta.get('image_id') is None:
            require(_text(payload.get('id')) and payload.get('image_id')==payload['id'],'/baseline/artifacts','original generated object/image ID required')
            meta['object_id']=payload['id']
        if meta.get('chapter_ids') is None:
            content=payload.get('content')
            require(type(content) is list and content and all(type(x) is dict and _text(x.get('id')) for x in content),'/baseline/artifacts','original generated chapter IDs required')
            meta['chapter_ids']=[x['id'] for x in content]
    result=build_lore_stack(replay)
    require(digest(result)==expected,'/baseline_sha256','frozen original differs from replay of reviewed sources, drafts and explicit metadata')
    return result


def audit_stack_readback(request):
    """Rebuild reviewed delivery, compare explicitly mapped observations, never merge.

    Complete coverage is a supplied claim about this delivery, not the native
    account or the source inventory. Readbacks can represent several physical
    copies of one logical export. Associations are observed local descriptions,
    not remote IDs, permissions, attachment or execution verification.
    """
    from tavern_interchange import compare_readback
    from context_ledger import evaluate,SCENARIOS
    _json(request)
    require(type(request) is dict and {'build','baseline_sha256','observation','context_reviews'}<=set(request)<={'build','baseline_sha256','observation','context_reviews','baseline'},'/', 'reviewed stack build, baseline digest, observation and context reviews required')
    baseline=_replay_stack_baseline(request)
    baseline_sha=digest(baseline)
    o=request['observation'];path='/observation'
    require(type(o) is dict and set(o)=={'coverage','target','st_strategy','copies','associations'},path,'explicit target, coverage, strategy, copies and associations required')
    require(o['coverage'] in ('partial','complete') and o['target']==baseline['target'],path,'declare readback coverage and exact destination')
    strategy=o['st_strategy'];require(_text(strategy) and strategy in ST_STRATEGIES and (o['target']=='sillytavern' or strategy=='unknown'),path+'/st_strategy','ST strategy only for SillyTavern; unknown otherwise')
    observation_sha=digest(o)
    artifacts={a['id']:a for a in baseline['artifacts']}
    expected={(a['consumer'],a['book_id']):a for a in baseline['associations']}
    artifact_consumers=defaultdict(set)
    books_by_consumer=defaultdict(set)
    for (consumer,book),a in expected.items():
        books_by_consumer[consumer].add(book)
        for aid in a['artifacts']:artifact_consumers[aid].add(consumer)
    require(type(o['copies']) is list and len(o['copies'])<=MAX_LINKS,path+'/copies','bounded observation list required')
    copies={};copy_hashes={};by_artifact=defaultdict(list);embedded=defaultdict(list);rows=[];row_bytes=0;affected=set();changed_books=set();mismatch=False;incomplete=o['coverage']=='partial'
    for i,c in enumerate(o['copies']):
        p=path+f'/copies/{i}'
        require(type(c) is dict and set(c)=={'id','artifact_id','payload'},p,'explicit physical copy ID, mapping (or null), JSON payload required')
        ident=c['id'];aid=c['artifact_id'];payload=c['payload']
        require(_text(ident) and ident not in copies and (aid is None or _text(aid)) and type(payload) is dict,p,'unique copy ID, explicit artifact ID or null, object payload required')
        copies[ident]=c;sha=digest(payload);copy_hashes[ident]=sha
        a=artifacts.get(aid)
        row={'id':ident,'artifact_id':aid,'observed_sha256':sha,'expected_sha256':a['sha256'] if a else None,'book_id':a['book_id'] if a else None,'changes':[]}
        if a is None:
            row['status']='unmapped';mismatch=True
        else:
            by_artifact[aid].append((ident,sha))
            # Existing comparator is type-sensitive, ignores object member order,
            # preserves array order and reports escaped JSON Pointer paths.
            delta=compare_readback(encoded(a['payload']),encoded(payload))
            row['changes']=delta['changes'];row['status']='exact' if delta['equal_data'] else 'changed'
            if not delta['equal_data']:
                mismatch=True;affected.update(artifact_consumers[aid])
                # A card-only edit does not alter its shared lore. Ancestor
                # replacements (e.g. /data) may conceal a changed book.
                prefix='/data/character_book'
                if a['kind']!='character_card' or any(x['path']==prefix or x['path'].startswith(prefix+'/') or x['path'] in ('','/data') for x in delta['changes']):
                    changed_books.add(a['book_id'])
            if a['kind']=='character_card':
                d=payload.get('data');book=d.get('character_book') if type(d) is dict else None
                if type(book) is dict:embedded[a['book_id']].append((ident,digest(book)))
        row_bytes+=len(encoded(row))+2
        require(row_bytes<=8*1024*1024,p,'local report exceeds 8 MiB; review smaller batches')
        rows.append(row)
    missing=[];duplicates=[];divergent=[];embedded_divergences=[]
    absence='not_supplied' if o['coverage']=='partial' else 'missing_from_declared_complete_readback'
    for aid,a in artifacts.items():
        variants=by_artifact[aid]
        if not variants:
            missing.append({'artifact_id':aid,'book_id':a['book_id'],'status':absence})
            affected.update(artifact_consumers[aid]);changed_books.add(a['book_id'])
            if o['coverage']=='complete':mismatch=True
        elif len(variants)>1:
            finding={'artifact_id':aid,'copies':[{'id':i,'sha256':h} for i,h in variants]}
            (divergent if len({h for _,h in variants})>1 else duplicates).append(finding)
            mismatch=True;affected.update(artifact_consumers[aid]);changed_books.add(a['book_id'])
    # Distinct embedded cards differ by character, but their declared shared
    # same-edition book should still be identical. Never compare split parts as
    # if each were a full book, or compare independent WI vs embedded book.
    for bid,variants in sorted(embedded.items()):
        if len({h for _,h in variants})>1:
            embedded_divergences.append({'book_id':bid,'copies':[{'id':i,'sha256':h} for i,h in variants]});mismatch=True;changed_books.add(bid)
            affected.update(c for c,b in expected if b==bid)
    require(type(o['associations']) is list and len(o['associations'])<=MAX_LINKS,path+'/associations','bounded observed association list required')
    observed={};associations=[];referenced=set();link_count=0
    bindings={'character_primary','character_additional','independent_review','unknown'}
    for i,r in enumerate(o['associations']):
        p=path+f'/associations/{i}'
        require(type(r) is dict and set(r)=={'consumer','book_id','copies','binding'},p,'explicit consumer/book/copy IDs and binding required')
        consumer,bid,ids,binding=(r[k] for k in ('consumer','book_id','copies','binding'))
        require(_text(consumer) and _text(bid) and _text(binding) and binding in bindings,p,'invalid observed identities or binding')
        key=(consumer,bid);require(key not in observed,p,'duplicate consumer/book observation')
        require(type(ids) is list and ids and all(_text(x) and x in copies for x in ids) and len(ids)==len(set(ids)),p+'/copies','reference unique supplied readback copies only')
        link_count+=len(ids);require(link_count<=MAX_LINKS,p,'too many observed copy links')
        observed[key]=r;referenced.update(ids);books_by_consumer[consumer].add(bid)
        original=expected.get(key);mapped=[copies[x]['artifact_id'] for x in ids]
        # Compare as multisets without sorting null and strings; the list is not
        # native activation order. Multiple physical copies are never collapsed.
        artifacts_match=original is not None and len(mapped)==len(original['artifacts']) and set(mapped)==set(original['artifacts'])
        binding_matches=original is not None and binding==original['binding']
        if original is None:status='unexpected_association';mismatch=True
        elif not artifacts_match or (not binding_matches and binding!='unknown'):status='changed';mismatch=True
        elif not binding_matches:status='binding_unknown';incomplete=True
        else:status='exact_declared'
        if status!='exact_declared':affected.add(consumer);changed_books.add(bid)
        # A changed physical copy affects its observed consumer even if it is
        # mapped to an export originally associated with someone else.
        if any(copies[x]['artifact_id'] not in artifacts or copy_hashes[x]!=artifacts[copies[x]['artifact_id']]['sha256'] for x in ids):affected.add(consumer)
        associations.append({'consumer':consumer,'book_id':bid,'status':status,'artifacts_match':artifacts_match,'binding_matches':binding_matches,'expected_artifacts':original['artifacts'] if original else [],'observed_copies':ids,'observed_artifacts':mapped,'expected_binding':original['binding'] if original else None,'observed_binding':binding})
    for (consumer,bid),original in expected.items():
        if (consumer,bid) not in observed:
            associations.append({'consumer':consumer,'book_id':bid,'status':absence,'artifacts_match':False,'binding_matches':False,'expected_artifacts':original['artifacts'],'observed_copies':[],'observed_artifacts':[],'expected_binding':original['binding'],'observed_binding':None})
            affected.add(consumer);changed_books.add(bid)
            if o['coverage']=='complete':mismatch=True
    unassociated=sorted(set(copies)-referenced)
    if unassociated:
        if o['coverage']=='complete':mismatch=True
        else:incomplete=True
        for ident in unassociated:
            aid=copies[ident]['artifact_id']
            if aid in artifacts:affected.update(artifact_consumers[aid]);changed_books.add(artifacts[aid]['book_id'])
    strategy_status='not_applicable'
    if o['target']=='sillytavern':
        if 'unknown' in (strategy,baseline['st_strategy']):strategy_status='unknown';incomplete=True;affected.update(books_by_consumer)
        elif strategy!=baseline['st_strategy']:strategy_status='changed';mismatch=True;affected.update(books_by_consumer)
        else:strategy_status='exact_declared'
    # Fresh context accounting includes every expected or observed logical
    # book; extra/duplicate physical copies must be counted in aggregate.
    reviews=request['context_reviews'];context={}
    require(type(reviews) is dict and set(reviews)<=set(books_by_consumer),'/context_reviews','reviews only for expected or observed consumers')
    for consumer,bids in sorted(books_by_consumer.items()):
        item={'books':sorted(bids),'status':'recount_required','ledger':None}
        if consumer in reviews:
            p='/context_reviews/'+consumer;r=reviews[consumer]
            require(type(r) is dict and set(r)=={'observation_sha256','ledger'} and r['observation_sha256']==observation_sha,p,'fresh ledger must bind exact observed data and associations')
            ledger=r['ledger'];result=evaluate(ledger)
            for scenario in SCENARIOS:
                parts=[x for x in ledger['scenarios'][scenario]['components'] if x['id'].startswith('book:')]
                require({x['id'] for x in parts}=={'book:'+b for b in bids} and all(x['category']=='injections' for x in parts),p+'/'+scenario,'account for all planned and observed books; aggregate physical copies, include external context')
            statuses=[s['status'] for s in result['scenarios'].values()]
            item.update(ledger=result,status='paid_only' if result['limit'].get('free_evidence')=='paid' else 'overflow' if any(s.endswith('_OVERFLOW') for s in statuses) else 'supplied_counts_fit' if all(s.endswith('_FIT') for s in statuses) else 'incomplete_or_unknown')
        context[consumer]=item
    # Downstream review is a conservative closure of the declared dependency
    # graph, not an instruction to apply observed changes to the source canon.
    _,_,links=_scan(request['build']['request']['inventory']);reverse=defaultdict(set)
    for a,b in links:reverse[b].add(a)
    downstream=affected|changed_books;queue=deque(downstream)
    while queue:
        for a in reverse[queue.popleft()]:
            if a not in downstream:downstream.add(a);queue.append(a)
    release_blockers=(['structural_reconciliation'] if mismatch else [])+[f'context:{c}:{v["status"]}' for c,v in context.items() if v['status'] in ('overflow','paid_only')]
    result={'schema':'rp-aice-bridge.stack-readback/v1','baseline_sha256':baseline_sha,'inventory_sha256':baseline['inventory_sha256'],'observation_sha256':observation_sha,'target':o['target'],'declared_readback_coverage':o['coverage'],'source_coverage_complete':baseline['coverage_complete'],'structural_status':'reconciliation_required' if mismatch else 'incomplete_readback' if incomplete else 'exact_supplied_readback','copies':rows,'missing_artifacts':missing,'duplicate_copies':duplicates,'divergent_copies':divergent,'embedded_divergences':embedded_divergences,'unassociated_copies':unassociated,'associations':associations,'strategy_status':strategy_status,'affected_consumers':sorted(affected),'dependent_review':sorted(downstream),'context':context,'native_verified':False,'semantic_verified':False,'release_blockers':release_blockers,'free_release_status':'BLOCKED' if release_blockers else 'PROVISIONAL','status':'review_required','scope':'Compares supplied JSON copies and declared associations to regenerated reviewed destination artifacts, not original cross-format equivalence or observed engine behavior. Missing in a partial readback is not proof of removal. No automatic merge, overwrite, attachment or native certification. Context arithmetic uses fresh supplied counts, not measured activation.'}
    size(result)
    return result
