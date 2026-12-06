"""Optional assistant-side context arithmetic. Never certifies free access."""
import argparse
import json
from pathlib import Path

CATEGORIES = ('character', 'persona', 'world', 'scenario', 'opening', 'examples', 'injections', 'memory', 'history', 'overhead', 'reserve')
SCENARIOS = ('low', 'typical', 'worst')


def count(value):
    if value is not None and (type(value) is not int or value < 0):
        raise ValueError('Token count must be a nonnegative integer or null')
    return value


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def evaluate(request):
    if not isinstance(request, dict) or not nonempty(request.get('model')):
        raise ValueError('Identify the target model (or explicitly unknown)')
    limit = request.get('limit')
    if not isinstance(limit, dict) or limit.get('scope') not in ('total_context', 'input_only'):
        raise ValueError('Specify whether the limit covers input only or total context')
    cap = count(limit.get('tokens'))
    if cap is not None and (cap == 0 or not nonempty(limit.get('source'))):
        raise ValueError('A positive limit needs a source; otherwise use null')
    evidence = limit.get('free_evidence', 'unverified')
    if evidence not in ('verified', 'partial', 'unverified', 'paid'):
        raise ValueError('Invalid free-evidence status')
    scenarios = request.get('scenarios')
    if not isinstance(scenarios, dict) or set(scenarios) != set(SCENARIOS):
        raise ValueError('Supply exactly low, typical and worst scenarios')
    results = {}
    for name in SCENARIOS:
        scenario = scenarios[name]
        if not isinstance(scenario, dict) or not isinstance(scenario.get('components'), list):
            raise ValueError('Scenario components must be an array')
        seen, covered, missing, bases = set(), set(), [], set()
        totals = {'input': 0, 'reserve': 0}
        for row in scenario['components']:
            if not isinstance(row, dict):
                raise ValueError('Component must be an object')
            ident, category, basis = row.get('id'), row.get('category'), row.get('basis')
            if not nonempty(ident) or ident in seen or category not in CATEGORIES:
                raise ValueError('Unique component IDs and recognized categories required')
            seen.add(ident); covered.add(category)
            n = count(row.get('tokens'))
            if basis not in ('estimate', 'measured', 'unknown') or (n is None) != (basis == 'unknown'):
                raise ValueError('Unknown counts must be null; other counts require a basis')
            if basis == 'measured' and not nonempty(row.get('source')):
                raise ValueError('Measured count needs counter provenance')
            if n is None:
                missing.append((category, ident))
            else:
                bases.add(basis)
                totals['reserve' if category == 'reserve' else 'input'] += n
        missing.extend((category, 'missing:' + category) for category in CATEGORIES if category not in covered)
        reserve_included = limit['scope'] == 'total_context'
        planning_total = totals['input'] + (totals['reserve'] if reserve_included else 0)
        assembled = scenario.get('assembled_input')
        if assembled is not None:
            if not isinstance(assembled, dict) or not nonempty(assembled.get('source')) or count(assembled.get('tokens')) is None:
                raise ValueError('Assembled input requires a measured token count and source')
            comparison = assembled['tokens'] + (totals['reserve'] if reserve_included else 0)
            relevant_missing = [ident for category, ident in missing if category == 'reserve' and reserve_included]
            prefix = 'MEASURED'
        else:
            comparison = planning_total
            relevant_missing = [ident for category, ident in missing if reserve_included or category != 'reserve']
            prefix = 'ESTIMATED'  # Tokenization of separate parts is not necessarily additive.
        if cap is None:
            status = 'UNKNOWN_LIMIT'
        elif comparison > cap:
            status = prefix + '_OVERFLOW'
        elif relevant_missing:
            status = 'INCOMPLETE'
        else:
            status = prefix + '_FIT'
        results[name] = {'planning_total': planning_total, 'comparison_total': comparison,
                         'status': status, 'headroom': cap-comparison if cap is not None and not relevant_missing else None,
                         'unknown_components': [ident for _, ident in missing], 'comparison_unknown': relevant_missing,
                         'component_bases': sorted(bases), 'assembled_input_used': assembled is not None}
    return {'model': request['model'], 'limit': dict(limit), 'scenarios': results,
            'free_release_certified': False,
            'note': 'Arithmetic on supplied counts only. MEASURED refers to supplied assembled input plus planned reserve, not independently verified evidence. No native or free-plan certification.'}


def compare_mechanics(baseline, candidate, allowance=0):
    """Review a mechanics-only change, protecting narrative context and reserve.

    Counts are caller supplied. This is not a semantic comparison or a runtime
    gate; keep the actual source and compare it separately. The allowance is
    an explicit project planning choice, never a native platform limit.
    """
    if count(allowance) is None:
        raise ValueError('Specify an explicit nonnegative allowance')
    before, after = evaluate(baseline), evaluate(candidate)
    if before['model'] != after['model'] or before['limit'] != after['limit']:
        raise ValueError('Use the same model and limit evidence for both plans')
    results = {}
    for name in SCENARIOS:
        a, b = baseline['scenarios'][name], candidate['scenarios'][name]
        x, y = before['scenarios'][name], after['scenarios'][name]
        for row in a['components'] + b['components']:
            if 'mechanics' in row and (type(row['mechanics']) is not bool or row['category'] != 'injections'):
                raise ValueError('Mechanics marker is a boolean on injection rows only')
        def is_mechanic(row):
            return row['category'] == 'injections' and row.get('mechanics') is True
        protected = lambda s: {row['id']: row for row in s['components'] if not is_mechanic(row)}
        pa, pb = protected(a), protected(b)
        changed = sorted(k for k in set(pa) | set(pb) if pa.get(k) != pb.get(k))
        # A controlled comparison must not pay for mechanics by changing any
        # other context component. Separate editorial optimizations are allowed.
        reasons = []
        if changed:
            reasons.append('PROTECTED_COMPONENT_CHANGED')
        if y['status'].endswith('_OVERFLOW'):
            reasons.append('CANDIDATE_OVERFLOW')
        if after['limit'].get('free_evidence') == 'paid':
            reasons.append('PAID_LIMIT')
        ia = [r for r in a['components'] if is_mechanic(r)]
        ib = [r for r in b['components'] if is_mechanic(r)]
        def basis(rows):
            for row in rows:
                if row.get('source') is not None and not isinstance(row['source'], str):
                    raise ValueError('Counter source must be text or null')
            return {(r['basis'], r.get('source')) for r in rows}
        comparable = (not x['unknown_components'] and not y['unknown_components']
                      and x['assembled_input_used'] == y['assembled_input_used']
                      and basis(ia) == basis(ib))
        if x['assembled_input_used'] and y['assembled_input_used']:
            comparable = comparable and a['assembled_input']['source'] == b['assembled_input']['source']
        delta = y['comparison_total'] - x['comparison_total'] if comparable else None
        injection_delta = sum(r['tokens'] for r in ib) - sum(r['tokens'] for r in ia) if comparable else None
        if comparable and max(delta, injection_delta) > allowance:
            reasons.append('MECHANICS_ALLOWANCE_EXCEEDED')
        if reasons:
            status = 'REVISE'
        elif not comparable or not y['status'].endswith('_FIT') or not x['status'].endswith('_FIT'):
            status = 'PROVISIONAL'
        else:
            status = 'WITHIN_PLANNING_BUDGET'
        results[name] = {'status': status, 'reasons': reasons, 'changed_protected_components': changed,
                         'delta': delta, 'injection_delta': injection_delta, 'allowance': allowance,
                         'baseline_headroom': x['headroom'], 'candidate_headroom': y['headroom'],
                         'basis': ('assembled_input' if x['assembled_input_used'] else 'planning_estimate') if comparable else None}
    statuses = {r['status'] for r in results.values()}
    return {'status': 'REVISE' if 'REVISE' in statuses else 'PROVISIONAL' if 'PROVISIONAL' in statuses else 'WITHIN_PLANNING_BUDGET',
            'scenarios': results, 'free_release_certified': False, 'native_verified': False,
            'note': 'Arithmetic only; equal component rows do not prove equal narrative content or actual history retention. Review exact content, activation and native/free evidence separately.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('request', type=Path)
    args = parser.parse_args()
    try:
        result = evaluate(json.loads(args.request.read_text(encoding='utf-8')))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
