"""Read-only assistant-side checker of explicit state lifecycle test vectors.
Not a native runtime, interpreter, execution proof or free-tier validator.
"""
import argparse
import hashlib
import json
from pathlib import Path

SCHEMA = 'rp-aice.mechanics-lifecycle/v1'
MAX_BYTES = 16 * 1024 * 1024
OPERATIONS = frozenset(('commit','replay','blocked','render','save','reset','restore','branch_freeze','failure'))
NO_WRITE = frozenset(('replay','blocked','render','save','branch_freeze','failure'))
KINDS = frozenset(('normal','negative','boundary','replay','branch','recovery','failure','integration'))


def _encoded(value):
    try:
        raw = json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(',', ':')).encode('utf-8')
    except (ValueError, TypeError, UnicodeError, RecursionError) as exc:
        raise ValueError('Invalid JSON value') from exc
    if len(raw) > MAX_BYTES:
        raise ValueError('Input exceeds local byte guard')
    return raw


def digest(value):
    return hashlib.sha256(_encoded(value)).hexdigest()


def _need(condition, reason):
    if not condition:
        raise ValueError(reason)


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _rows(value, name, limit=2000):
    _need(isinstance(value,list) and len(value)<=limit, 'Invalid '+name)
    result = {}
    for row in value:
        _need(isinstance(row,dict) and _text(row.get('id')), 'Invalid '+name+' row')
        key = row['id']
        _need(key not in result, 'Duplicate '+name+' ID: '+key)
        result[key] = row
    return result


def _value(spec, value):
    kind = spec['kind']
    if kind == 'int':
        return type(value) is int and spec['min'] <= value <= spec['max']
    if kind == 'bool':
        return type(value) is bool
    if kind == 'enum':
        return isinstance(value,str) and value in spec['values']
    if kind == 'text':
        return isinstance(value,str) and len(value.encode('utf-8')) <= spec['max_bytes']
    return False


def _equal(a,b):
    return type(a) is type(b) and a == b


def _state(specs, value):
    return isinstance(value,dict) and set(value)==set(specs) and all(_value(specs[k],v) for k,v in value.items())


def audit(plan, observation=None):
    fingerprint = digest(plan)
    _need(isinstance(plan,dict) and plan.get('schema')==SCHEMA,'Unknown plan schema')
    scope=plan.get('scope')
    _need(isinstance(scope,dict) and all(_text(scope.get(k)) for k in ('world','branch','consumer')), 'Explicit scope required')
    artifacts=_rows(plan.get('artifacts'),'artifacts')
    _need(bool(artifacts),'At least one exact artifact required')
    for a in artifacts.values():
        _need(isinstance(a.get('text'),str) and a.get('sha256')==hashlib.sha256(a['text'].encode('utf-8')).hexdigest(),'Artifact digest mismatch')
    states=_rows(plan.get('states'),'states',256)
    _need(bool(states),'At least one state required')
    for s in states.values():
        _need('owner' in s and (s['owner'] is None or (_text(s['owner']) and s['owner'] in artifacts)),'Unknown state owner')
        kind=s.get('kind')
        _need(kind in ('int','bool','enum','text'),'Unknown state kind')
        if kind=='int':
            _need(type(s.get('min')) is int and type(s.get('max')) is int and s['min']<=s['max'],'Invalid bounds')
        elif kind=='enum':
            vs=s.get('values'); _need(isinstance(vs,list) and 0<len(vs)<=2000 and all(_text(v) for v in vs) and len(set(vs))==len(vs),'Invalid enum')
        elif kind=='text':
            _need(type(s.get('max_bytes')) is int and 0<=s['max_bytes']<=MAX_BYTES,'Invalid text bound')
        _need('initial' in s and _value(s,s['initial']),'Invalid initial value')
    initial={k:s['initial'] for k,s in states.items()}
    cases=_rows(plan.get('cases'),'cases')
    _need(bool(cases),'No cases')
    expected={}; planned_ops=set(); total=0
    for cid,c in cases.items():
        _need(isinstance(c.get('kind'),str) and c['kind'] in KINDS,'Unknown case kind')
        steps=_rows(c.get('steps'),'steps'); _need(bool(steps),'Empty case')
        total+=len(steps); _need(total<=4000,'Too many steps')
        prior=initial; receipts=set(); saved={}; frozen=False
        for sid,s in steps.items():
            op=s.get('operation'); actor=s.get('actor'); after=s.get('expected'); event=s.get('event'); cp=s.get('checkpoint')
            _need(isinstance(op,str) and op in OPERATIONS,'Unknown operation')
            _need(_text(actor) and actor in artifacts,'Unknown step actor')
            _need(_text(s.get('input')),'Explicit step input required')
            _need(_state(states,after),'Invalid or incomplete expected state: '+sid)
            changed={k for k in states if not _equal(prior[k],after[k])}
            _need(all(states[k]['owner']==actor for k in changed),'Non-owner or immutable state write: '+sid)
            _need(not frozen or not changed,'Branch frozen: use an independent reconciled case')
            if op in NO_WRITE: _need(not changed,'Read-only or rejected step changes state: '+sid)
            if op in ('commit','replay','blocked'):
                _need(_text(event),'Explicit event identity required')
            if op=='commit':
                _need(not frozen and event not in receipts,'Repeated or frozen commit'); receipts.add(event)
            elif op=='replay': _need(event in receipts,'Replay event not established in current receipt epoch')
            elif op=='save':
                _need(_text(cp) and cp not in saved,'Invalid or duplicate checkpoint'); saved[cp]=dict(prior)
            elif op=='reset':
                _need(after==initial,'Reset must restore declared initial state'); receipts.clear()
            elif op=='restore':
                _need(_text(cp) and cp in saved and after==saved[cp],'Restore differs from declared saved snapshot'); receipts.clear()
            elif op=='branch_freeze': frozen=True
            prior=after; planned_ops.add(op)
        expected[cid]=steps
    matched=0; transitions=0; mismatches=[]; missing=[]; tested=set()
    supplied={}; basis=None
    if observation is not None:
        _encoded(observation)
        _need(isinstance(observation,dict) and observation.get('plan_sha256')==fingerprint,'Stale observation binding')
        basis=observation.get('basis'); _need(basis in ('synthetic','local_capture','native_capture','manual_review'),'Unknown observation basis')
        supplied=_rows(observation.get('cases'),'observed cases'); _need(set(supplied)<=set(cases),'Unexpected case')
    for cid,steps in expected.items():
        row=supplied.get(cid,{})
        actual=_rows(row.get('steps',[]),'observed steps'); _need(set(actual)<=set(steps),'Unexpected step')
        _need(list(actual)==[k for k in steps if k in actual],'Observed steps out of order')
        # Initial readback is separate from step outcomes; an omitted readback is unknown.
        start=row.get('initial')
        preceding_match=_state(states,start) and all(_equal(initial[k],start[k]) for k in states)
        observed_receipts=set(); observed_saves=set()
        if start is None: missing.append({'case':cid,'step':'initial'})
        elif not isinstance(start,dict) or not set(start)<=set(states): mismatches.append({'case':cid,'step':'initial','reason':'invalid_state'})
        elif any(not _value(states[k],v) or not _equal(initial[k],v) for k,v in start.items()): mismatches.append({'case':cid,'step':'initial','reason':'state_difference'})
        elif set(start)!=set(states): missing.append({'case':cid,'step':'initial'})
        for sid,s in steps.items():
            op=s['operation']
            if op in ('reset','restore'): observed_receipts.clear()
            if sid not in actual or actual[sid].get('state') is None:
                missing.append({'case':cid,'step':sid}); preceding_match=False; continue
            value=actual[sid]['state']; exp=s['expected']
            if not isinstance(value,dict) or not set(value)<=set(states):
                mismatches.append({'case':cid,'step':sid,'reason':'invalid_state'}); preceding_match=False; continue
            differences=sorted(k for k,v in value.items() if not _value(states[k],v) or not _equal(exp[k],v))
            if differences: mismatches.append({'case':cid,'step':sid,'reason':'state_difference','fields':differences})
            elif set(value)!=set(states): missing.append({'case':cid,'step':sid})
            else:
                matched+=1
                dependencies_match = (op!='restore' or s['checkpoint'] in observed_saves) and (op!='replay' or s['event'] in observed_receipts)
                if preceding_match and dependencies_match:
                    transitions+=1; tested.add(op)
                    if op=='save': observed_saves.add(s['checkpoint'])
                    if op=='commit': observed_receipts.add(s['event'])
            preceding_match=not differences and set(value)==set(states)
    return {'status':'MISMATCH' if mismatches else 'INCOMPLETE' if missing else 'MATCHED_SUPPLIED', 'plan_sha256':fingerprint,'basis':basis,'planned_steps':total,'matched_steps':matched,'matched_transitions':transitions,'missing':missing,'mismatches':mismatches,'planned_operations':sorted(planned_ops),'untested_operations':sorted(OPERATIONS-tested),'native_verified':False,'free_release_certified':False,'semantic_equivalence_certified':False}


def _load(path):
    p=Path(path); _need(p.is_file() and p.stat().st_size<=MAX_BYTES,'Invalid input file or local byte guard exceeded')
    def strict(pairs):
        result={}
        for k,v in pairs:
            _need(k not in result,'Duplicate JSON key: '+k); result[k]=v
        return result
    return json.loads(p.read_text(encoding='utf-8'),object_pairs_hook=strict)


def main():
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument('plan'); parser.add_argument('--observations'); args=parser.parse_args()
    try: result=audit(_load(args.plan),_load(args.observations) if args.observations else None)
    except (ValueError,OSError) as exc: parser.error(str(exc))
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__': main()
