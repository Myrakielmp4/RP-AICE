"""Assistant-side source-bound context placement review; no runtime or tokenizer."""
import argparse
import hashlib
import json
from pathlib import Path
from collections import defaultdict
from context_ledger import evaluate, SCENARIOS
from bridge_core.inheritance import analyse as audit_inheritance

SCHEMA = 'rp-aice.context-placement/v1'
LAYERS = {'permanent', 'conditional', 'memory', 'script', 'injection', 'public', 'archive', 'history', 'opening', 'example'}
MAX_BYTES = 16 * 1024 * 1024


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('utf-8')).hexdigest()


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def text(value):
    return isinstance(value, str) and bool(value.strip())


def rows(value, limit=2000):
    require(isinstance(value, list) and len(value) <= limit and all(isinstance(x, dict) for x in value), 'Expected bounded object array')
    return value


def ids(value, allowed, *, nonempty=False):
    require(isinstance(value, list) and len(value) <= 2000 and all(text(x) and x in allowed for x in value), 'Invalid reference list')
    require(len(value) == len(set(value)) and (not nonempty or value), 'Duplicate or empty references')
    return set(value)


def audit(request):
    require(isinstance(request, dict) and request.get('schema') == SCHEMA, 'Invalid placement request schema')
    require(len(json.dumps(request, ensure_ascii=False, allow_nan=False).encode('utf-8')) <= MAX_BYTES, 'Request exceeds local bound')
    scope = request.get('scope')
    require(isinstance(scope, dict) and set(scope) == {'world','branch','consumer','model'} and all(text(v) for v in scope.values()), 'Specify exact world, branch, consumer and model')
    resources = {}
    for r in rows(request.get('resources')):
        ident = r.get('id'); body = r.get('text')
        require(text(ident) and ident not in resources and isinstance(body, str) and isinstance(r.get('layer'), str) and r['layer'] in LAYERS, 'Invalid resource ID, text or layer')
        require(r.get('sha256') == hashlib.sha256(body.encode('utf-8')).hexdigest(), 'Stale resource snapshot')
        resources[ident] = r
    cases = request.get('cases')
    require(isinstance(cases, dict) and set(cases) == set(SCENARIOS), 'Supply low, typical and worst cases')
    active, unknown = {}, {}
    findings = []
    def finding(code, case=None, **details):
        findings.append(dict(code=code, case=case, **details))
    for name in SCENARIOS:
        c = cases[name]
        require(isinstance(c, dict) and text(c.get('condition')) and type(c.get('complete')) is bool, 'Invalid case condition or completeness')
        active[name] = ids(c.get('active'), resources)
        unknown[name] = ids(c.get('unknown'), resources)
        require(not active[name] & unknown[name], 'Active and unknown overlap')
        for ident in sorted(active[name]):
            layer = resources[ident]['layer']
            if layer in ('public','script','archive'):
                finding({'public':'public_in_context','script':'script_source_in_context','archive':'archive_in_context'}[layer], name, resource=ident)
        duplicates = defaultdict(list)
        for ident in sorted(active[name]):
            r = resources[ident]
            if r['text'].strip():
                duplicates[r['sha256']].append(ident)
        for group in duplicates.values():
            if len(group) > 1:
                finding('duplicate_active_text', name, resources=group)
        if not c['complete']:
            finding('activation_incomplete', name)
    obligations = {}
    for row in rows(request.get('requirements')):
        ident, resource, start, quote = (row.get(k) for k in ('id','resource','start','quote'))
        require(text(ident) and ident not in obligations and text(resource) and resource in resources and type(start) is int and start >= 0 and text(quote), 'Invalid requirement')
        require(resources[resource]['text'][start:start+len(quote)] == quote, 'Requirement span mismatch')
        selected = ids(row.get('cases'), SCENARIOS, nonempty=True)
        obligations[ident] = row
        for name in SCENARIOS:
            if name in selected and resource not in active[name]:
                finding('required_unknown' if resource in unknown[name] or not cases[name]['complete'] else 'required_absent', name, requirement=ident, resource=resource)
    writers = defaultdict(set)
    seen = set()
    for row in rows(request.get('writers')):
        r, store, key = (row.get(k) for k in ('resource','store','key'))
        require(text(r) and r in resources and text(store) and text(key), 'Invalid writer resource or scoped key')
        for name in ids(row.get('cases'), SCENARIOS, nonempty=True):
            signature = (name, store, key, r)
            require(signature not in seen, 'Duplicate writer declaration')
            seen.add(signature); writers[name,store,key].add(r)
    for (name,store,key), owners in sorted(writers.items()):
        if len(owners)>1:
            finding('multiple_writers', name, store=store, key=key, resources=sorted(owners))
    ledger = request.get('ledger')
    require(isinstance(ledger, dict) and ledger.get('model') == scope['model'], 'Ledger model differs from scope')
    binding = {'scope':scope,'resources':request['resources'],'cases':cases,'ledger':ledger}
    if 'inheritance_plans' in request:
        binding['inheritance_plans']=request['inheritance_plans']
    require(request.get('ledger_sha256') == digest(binding), 'Stale placement-bound context ledger')
    inheritance = []
    if 'inheritance_plans' in request:
        inherited_rules=set()
        for plan in rows(request['inheritance_plans'],128):
            bound=plan.get('rule')
            require(isinstance(bound,dict) and text(bound.get('id')) and bound['id'] in obligations, 'Inheritance rule must be a source-bound requirement')
            ident=bound['id']
            require(ident not in inherited_rules,'Duplicate inheritance rule ID')
            inherited_rules.add(ident)
            report=audit_inheritance(plan)
            inheritance.append(report)
            for item in report['overlap']:
                finding('inheritance_overlap',rule=ident,**item)
            for item in report['leaks']:
                finding('inheritance_excluded_scope',rule=ident,**item)
            for leaf in report['missing']:
                finding('inheritance_missing',rule=ident,leaf=leaf)
            if report['unknown']:
                finding('inheritance_coverage_unknown',rule=ident,leaves=report['unknown'])
            if not report['safe_to_close']:
                finding('inheritance_not_ready',rule=ident,candidates=report['candidate_placements'])
    budget = evaluate(ledger)
    if budget['limit'].get('free_evidence') == 'paid':
        finding('paid_limit')
    for name, result in budget['scenarios'].items():
        status = result['status']
        if status.endswith('_OVERFLOW'):
            finding('context_overflow', name, status=status)
        elif status in ('UNKNOWN_LIMIT','INCOMPLETE'):
            finding('context_unknown', name, status=status)
    report={'schema':'rp-aice.context-placement-report/v1','request_sha256':digest(request),'findings':findings,'budget':budget,'native_verified':False,'free_release_certified':False,'semantic_equivalence_verified':False,'activation_basis':'reviewer declarations only; no proof of actual prompt inclusion or state writes'}
    if 'inheritance_plans' in request:
        report['inheritance']=inheritance
    return report


def _basis(scenario):
    assembled = scenario.get('assembled_input')
    # Compare only the same declared counter or estimate method per category.
    if assembled is not None:
        return ('assembled',assembled['source'])
    if any(not text(row.get('source')) for row in scenario['components'] if row['category'] != 'reserve'):
        return None
    return ('components',frozenset((r['category'],r['basis'],r.get('source')) for r in scenario['components'] if r['category'] != 'reserve'))


def compare(before, after):
    a,b = audit(before),audit(after)
    require(before['scope']==after['scope'], 'Compare the same world, branch, consumer and model')
    require(before['ledger']['limit']==after['ledger']['limit'], 'Compare the same declared context limit and scope')
    def obligations(r):
        return {x['id']:(x['quote'],frozenset(x['cases'])) for x in r['requirements']}
    require(obligations(before)==obligations(after), 'Exact required passages and case coverage must remain; review paraphrases manually')
    def inheritance_inputs(r):
        return {x['rule']['id']:(x['nodes'],x['coverage'],x['personal_tree_complete']) for x in r.get('inheritance_plans',[])}
    require(inheritance_inputs(before)==inheritance_inputs(after),'Keep inheritance evidence, rule IDs and graph identical across a placement comparison; start a new baseline for a changed tree')
    deltas = {}
    for name in SCENARIOS:
        require(before['cases'][name]['condition']==after['cases'][name]['condition'], 'Compare identical declared scenario conditions')
        aa,bb = (x['budget']['scenarios'][name] for x in (a,b))
        x,y = (r['ledger']['scenarios'][name] for r in (before,after))
        def reserve(s):
            return [r for r in s['components'] if r['category']=='reserve']
        basis = _basis(x)
        comparable = (basis is not None and basis==_basis(y) and reserve(x)==reserve(y) and not aa['comparison_unknown'] and not bb['comparison_unknown'])
        deltas[name] = bb['comparison_total']-aa['comparison_total'] if comparable else None
    return {'schema':'rp-aice.context-placement-comparison/v1','before':a,'after':b,'deltas':deltas,'semantic_equivalence_verified':False,'native_verified':False,'free_release_certified':False,'note':'Comparable declared arithmetic only; review requirements, findings and actual behavior before accepting any optimization.'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('request',type=Path);p.add_argument('--before',type=Path);args=p.parse_args()
    def read(path):
        if not path.is_file(): raise ValueError('Expected regular input file')
        with path.open('rb') as f: data=f.read(MAX_BYTES+1)
        require(len(data)<=MAX_BYTES,'Input too large');return json.loads(data.decode('utf-8-sig'))
    try:
        req=read(args.request);result=compare(read(args.before),req) if args.before else audit(req)
    except (ValueError,OSError,TypeError,KeyError,RecursionError) as e:
        p.error(str(e))
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
