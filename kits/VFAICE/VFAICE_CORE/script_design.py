"""Read-only author architecture worksheet audit, not a vFlip runtime or native format."""
from .editor import issue

SCHEMA='vfaice.script-design/v1'
SIZE_KEYS=('source_bytes','state_bytes','text_bytes')
BUDGET_KEYS=('source_bytes_per_entry','state_bytes_per_entry','text_bytes_total')
RETENTION={'fixed','bounded','unbounded','unknown'}
REPLAY={'idempotent','stable_event','unresolved','not_applicable'}
NATIVE={'character_rule','world_chapter','world_ending','world_room','world_cast','story_visual','lorebook_write','creator_controls'}

def _id(x):
    if not isinstance(x,str) or not x.strip() or len(x)>120 or x.strip()!=x:
        raise ValueError('Expected nonempty local identifier (120 character local guard).')
    return x

def _ids(v):
    if not isinstance(v,list) or len(v)>500:raise ValueError('Expected identifier list (500 local guard).')
    return [_id(x) for x in v]

def _sizes(v, keys):
    if not isinstance(v,dict) or any(k not in keys or type(n) is not int or n<0 or n>10**12 for k,n in v.items()):
        raise ValueError('Expected nonnegative integer byte estimates/budgets (local numeric guard).')
    return v

def audit_script_design(data):
    if not isinstance(data,dict) or data.get('schema')!=SCHEMA:raise ValueError('Expected '+SCHEMA)
    findings=[]
    def add(code,path,msg,severity='warning'):findings.append(issue(code,path,severity,msg))
    def index(field):
        rows=data.get(field)
        if not isinstance(rows,list) or len(rows)>500:raise ValueError('Expected '+field+' list (500 local guard).')
        out={}
        for i,row in enumerate(rows):
            if not isinstance(row,dict):raise ValueError('Expected object in '+field)
            ident=_id(row.get('id'));path=f'{field}.{i}'
            if ident in out:add('duplicate_id',path,'Duplicate logical identifier; resolve before review.','blocking')
            else:out[ident]=(row,path)
        return out
    entries=index('entries');mechanics=index('mechanics');states=index('states')
    budgets=_sizes(data.get('budgets',{}),BUDGET_KEYS)
    if not entries:add('empty_entries','entries','No planned script entry; native-only design may suffice.','info')
    estimates={k:[] for k in SIZE_KEYS};used_entries=set();used_states=set()
    for ident,(row,path) in entries.items():
        e=_sizes(row.get('estimates',{}),SIZE_KEYS)
        for k in SIZE_KEYS:estimates[k].append(e.get(k))
        for key in ('source','state'):
            measure=key+'_bytes';budget=measure+'_per_entry'
            if measure in e and budget in budgets and e[measure]>budgets[budget]:add('local_'+key+'_budget',path+'.estimates.'+measure,'Exceeds author-selected per-entry byte estimate budget, not a native cap.')
    for ident,(row,path) in mechanics.items():
        entry=_id(row.get('entry'));_id(row.get('domain'));used_entries.add(entry)
        if entry not in entries:add('unknown_entry',path+'.entry','Mechanic refers to an undeclared script entry.','blocking')
        reads=_ids(row.get('reads'));writes=_ids(row.get('writes'))
        for mode,refs in (('reads',reads),('writes',writes)):
            if len(set(refs))!=len(refs):add('duplicate_reference',path+'.'+mode,'Repeated state reference.')
            for i,ref in enumerate(refs):
                rp=f'{path}.{mode}.{i}';used_states.add(ref)
                if ref not in states:add('unknown_state',rp,'State resource is not declared.','blocking');continue
                s=states[ref][0];owner=mechanics.get(s.get('owner')) if isinstance(s.get('owner'),str) else None
                if owner is None:continue
                if owner[0].get('entry')!=entry:
                    add('cross_entry_state',rp,'Direct access to another entry state is not documented; group coupled mechanics or redesign exchange.','blocking')
                elif mode=='writes' and s['owner']!=ident:
                    add('nonowner_write',rp,'Only the declared owner should mutate this resource; centralize transition or revise ownership.','blocking')
        replay=row.get('replay')
        if not isinstance(replay,str) or replay not in REPLAY:raise ValueError('Unknown replay policy.')
        if writes and replay in ('unresolved','not_applicable'):
            add('replay_unresolved',path+'.replay','State-changing mechanic needs explicit replay/regeneration reasoning.')
        if replay=='stable_event':
            evidence=row.get('event_evidence')
            if not isinstance(evidence,str) or not evidence.strip():add('event_evidence_missing',path+'.event_evidence','Provide stable event identity evidence; message count alone is insufficient.')
            else:add('event_identity_review',path+'.event_evidence','Check event identity and replay evidence manually; declaration is not validation.','info')
        candidate=row.get('native_candidate')
        if candidate is not None:
            if not isinstance(candidate,str) or candidate not in NATIVE:raise ValueError('Unknown native candidate category.')
            add('native_alternative_review',path+'.native_candidate','Check native option first; preserve script if required semantics are not equivalent.','info')
    for ident,(row,path) in states.items():
        owner=_id(row.get('owner'));ret=row.get('retention')
        if not isinstance(ret,str) or ret not in RETENTION:raise ValueError('Unknown state retention policy.')
        if owner not in mechanics:add('unknown_owner',path+'.owner','Declared owner does not exist.','blocking')
        elif ident not in mechanics[owner][0]['writes']:add('owner_not_writing',path+'.owner','Owner declares no write to this state; check initialization or ownership.')
        if ret in ('unbounded','unknown'):add('unbounded_state',path+'.retention','No finite retention established; define compact bounded records or fixed state.')
        if ret=='bounded' and (type(row.get('max_records')) is not int or row['max_records']<=0):add('missing_state_bound',path+'.max_records','Supply positive record bound; also measure serialized bytes.')
        if ident not in used_states:add('unused_state',path,'No declared read or write; review necessity.','info')
    # The native template describes entry-local state, but hosted coexistence is not proven.
    stateful_entries=set()
    for ident,(row,_) in states.items():
        owner=mechanics.get(row['owner'])
        if owner and ident in owner[0]['writes'] and owner[0]['entry'] in entries:
            stateful_entries.add(owner[0]['entry'])
    if len(stateful_entries)>1:
        add('state_scope_review','entries','Multiple independent state-writing entries: the native template describes entry-local state, but verify actual coexistence, persistence and isolation before relying on it. Do not merge unrelated mechanics or assume shared-state access.')
    for ident,(_,path) in entries.items():
        if ident not in used_entries:add('unused_entry',path,'No declared mechanics for entry.','info')
    totals={k:sum(v) if all(x is not None for x in v) else None for k,v in estimates.items()}
    coverage={k:sum(x is not None for x in v) for k,v in estimates.items()}
    for k,v in totals.items():
        if v is None:add('incomplete_estimate','entries','Some '+k+' estimates missing; total unknown.','info')
    known_text=sum(x for x in estimates['text_bytes'] if x is not None)
    if 'text_bytes_total' in budgets and known_text>budgets['text_bytes_total']:
        add('local_text_budget','budgets.text_bytes_total','Known estimated text sum exceeds author-selected simultaneous-output budget; host injection not simulated.')
    return {'schema':'vfaice.script-design-audit/v1','status':'blocked' if any(x['severity']=='blocking' for x in findings) else 'reviewable','counts':{'entries':len(entries),'mechanics':len(mechanics),'states':len(states)},'totals':totals,'estimate_coverage':coverage,'findings':findings,'runtime_verified':False,'platform_limits_verified':False,'interpretation':'Declared logical ownership and author estimates only. No source parsing, scheduling, tokenization, replay proof or native import.'}
