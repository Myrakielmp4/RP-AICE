"""Deterministic arithmetic on LLM-supplied review evidence; no model or native calls."""
from decimal import Decimal, ROUND_HALF_UP

DIMENSIONS = ('compliance','intent','function','context','maintenance','presentation')
WEIGHTS = {
    'companion': (20,20,20,20,10,10), 'playbook': (20,15,25,20,15,5), 'collection': (25,25,15,0,20,15),
    'lorebook': (20,20,15,25,15,5), 'avatar': (25,25,0,0,10,40),
    'resource_set': (15,20,20,25,15,5),
    'post': (15,25,15,0,10,35), 'prompt': (15,20,30,20,10,5),
}
PENALTIES = {'blocker':35,'major':15,'moderate':7,'minor':3}
ACTIVE = {'open','accepted','deferred'}
STATUSES = ACTIVE | {'fixed','unverified'}
RUBRIC = 'SPAICE.scorecard.1'


def _round(n):
    return float(n.quantize(Decimal('0.1'), rounding=ROUND_HALF_UP))


def _mean(dimensions, selected, field='score'):
    weight = sum(dimensions[k]['weight'] for k in selected)
    if not weight:
        return None
    return _round(Decimal(sum(dimensions[k]['weight'] * dimensions[k][field] for k in selected))/weight)


def _unsupported_fixed(issue):
    evidence = issue.get('resolution_evidence')
    return issue.get('status') == 'fixed' and (not isinstance(evidence, str) or not evidence.strip())


def _unresolved(issue):
    return issue.get('status') == 'unverified' or _unsupported_fixed(issue)


def scorecard(kind, coverage, issues, scope=None, previous=None):
    """Score confirmed root causes once. Evidence review is the caller's responsibility.

    coverage maps applicable dimension names to full, partial or unknown.
    Each finding has a stable id, primary dimension, severity and status.
    Other evidence fields supplied by the reviewer are preserved in the result.
    """
    if kind not in WEIGHTS or not isinstance(coverage,dict) or not isinstance(issues,list):
        raise ValueError('Expected a known kind, coverage object and issues array')
    weights = dict(zip(DIMENSIONS, WEIGHTS[kind]))
    if any(k not in weights or not weights[k] or v not in ('full','partial','unknown') for k,v in coverage.items()):
        raise ValueError('Coverage must identify applicable dimensions and valid states')
    if scope is not None and (not isinstance(scope,str) or not scope.strip()):
        raise ValueError('Scope must be a non-empty stable content identity')
    seen = set(); normalized = []
    for issue in issues:
        if not isinstance(issue,dict):raise ValueError('Issue must be an object')
        ident, dim, severity, status = (issue.get(k) for k in ('id','dimension','severity','status'))
        if not isinstance(ident,str) or not ident.strip() or ident in seen:
            raise ValueError('Missing or duplicate stable issue ID')
        if dim not in weights or not weights[dim] or severity not in PENALTIES or status not in STATUSES:
            raise ValueError('Invalid issue dimension, severity or status')
        if status in ACTIVE and coverage.get(dim,'unknown') == 'unknown':
            raise ValueError('Confirmed findings require at least partial review of their dimension')
        seen.add(ident);normalized.append(dict(issue))
    # A finding may not silently vanish from a comparable revision.
    if isinstance(previous,dict) and scope and previous.get('scope')==scope and previous.get('rubric')==RUBRIC and previous.get('kind')==kind:
        current_by_id = {issue['id']: issue for issue in normalized}
        for issue in previous.get('issues',[]):
            if issue.get('status') in ACTIVE:
                replacement = current_by_id.get(issue['id'])
                if replacement is None or replacement['status'] == 'unverified':
                    raise ValueError('Previously confirmed finding omitted or demoted; retain it or explicitly resolve it with evidence: '+issue['id'])
                if any(replacement[k] != issue[k] for k in ('dimension','severity')):
                    evidence = replacement.get('reassessment_evidence')
                    if not isinstance(evidence,str) or not evidence.strip():
                        raise ValueError('Changing a confirmed finding severity or dimension requires reassessment_evidence: '+issue['id'])
                if replacement['status']=='fixed' and (not isinstance(replacement.get('resolution_evidence'),str) or not replacement['resolution_evidence'].strip()):
                    raise ValueError('A previously confirmed finding requires resolution_evidence before it can be marked fixed: '+issue['id'])
    dims={}
    for dim, weight in weights.items():
        state=coverage.get(dim,'unknown') if weight else 'not_applicable'
        active=[x for x in normalized if x['dimension']==dim and x['status'] in ACTIVE]
        score = max(0,100-sum(PENALTIES[x['severity']] for x in active)) if state in ('full','partial') else None
        lenient = max(0,100-sum(PENALTIES[x['severity']] for x in active if x['status']!='accepted' or x['severity']=='blocker')) if score is not None else None
        dims[dim]={'weight':weight,'coverage':state,'score':score,'lenient':lenient}
    reviewed=[k for k,d in dims.items() if d['score'] is not None]
    full=sum(d['weight'] for d in dims.values() if d['coverage']=='full')
    raw=_mean(dims,reviewed); lenient=_mean(dims,reviewed,'lenient')
    blocked=any(x['status'] in ACTIVE and x['severity']=='blocker' for x in normalized)
    strict=min(raw,59) if blocked else raw
    result={'rubric':RUBRIC,'kind':kind,'scope':scope,'dimensions':dims,'issues':normalized,
            'raw_score':raw,'strict_score':strict,'lenient_score':min(lenient,59) if blocked else lenient,
            'reviewed_coverage':sum(weights[k] for k in reviewed),'full_coverage':full,
            'provisional':full<100 or any(_unresolved(x) for x in normalized),
            'status':'blocked' if blocked else 'unscored' if raw is None else 'reviewed_with_findings' if any(x['status'] in ACTIVE for x in normalized) else 'reviewed_no_confirmed_findings',
            'evidence_scope':'Arithmetic on supplied review evidence, not an independent audit or release certification.'}
    result['score_scope'] = 'unscored' if raw is None else 'partial_review' if result['provisional'] else 'complete_declared_review'
    result['global_review_score'] = strict if result['score_scope'] == 'complete_declared_review' else None
    result['unsubstantiated_fixed_ids'] = [x['id'] for x in normalized if _unsupported_fixed(x)]
    if previous is not None:
        result['progress']=_progress(result,previous)
    return result


def _progress(current, previous):
    if not isinstance(previous,dict) or not current['scope'] or any(current[k]!=previous.get(k) for k in ('rubric','kind','scope')):
        return {'comparable':False,'reason':'Matching rubric, kind and explicit scope required'}
    old=previous.get('dimensions',{}); new=current['dimensions']
    # Partial evidence may cover different checks, so compare only full dimensions.
    common=[k for k in DIMENSIONS if new[k]['coverage']=='full' and old.get(k,{}).get('coverage')=='full' and new[k]['weight']==old[k].get('weight')]
    old_issues = {x['id']: x for x in previous.get('issues',[]) if x['status'] in ACTIVE}
    reassessed = [x for x in current['issues'] if x['id'] in old_issues and
                  any(x[k] != old_issues[x['id']][k] for k in ('dimension','severity'))]
    excluded = {dim for x in reassessed for dim in (x['dimension'], old_issues[x['id']]['dimension'])}
    unresolved = {x['dimension'] for x in current['issues'] + previous.get('issues', []) if _unresolved(x)}
    common = [k for k in common if k not in excluded and k not in unresolved]
    changes = {'reassessed_issue_ids': [x['id'] for x in reassessed],
               'excluded_reassessed_dimensions': [k for k in DIMENSIONS if k in excluded],
               'excluded_unresolved_dimensions': [k for k in DIMENSIONS if k in unresolved]}
    if not common:return {'comparable':False,'reason':'No equivalently fully reviewed dimensions without reassessment', **changes}
    a,b=_mean(old,common),_mean(new,common)
    all_equivalent=current['full_coverage']==previous.get('full_coverage')==100 and not reassessed and not unresolved
    return {'comparable':True,**changes,'comparable_dimensions':common,'previous_raw':a,'current_raw':b,
            'raw_delta':_round(Decimal(str(b))-Decimal(str(a))),
            'strict_delta':_round(Decimal(str(current['strict_score']))-Decimal(str(previous['strict_score']))) if all_equivalent else None,
            'note':'Verify the reviewed scope and feature inventory are actually unchanged.'}


FIXED=('companion','persona','overhead','history','reserve','memory','playbook_state')
SCENARIOS=('low','typical','worst')


def _count(value):
    if value is not None and (type(value) is not int or value<0):
        raise ValueError('Token counts must be nonnegative integers or null')
    return value


def context_budget(fixed, resources, budget=None, basis='estimate'):
    """Sum independent injection scenarios without assuming inter-resource deduplication.

    Every unprovided quantity is unknown. Explicit zero means absent or accounted
    for elsewhere. Inputs must not count memory twice.
    """
    if (budget is not None and (type(budget) is not int or budget<=0)) or not isinstance(fixed,dict) or not isinstance(resources,list):
        raise ValueError('Expected positive or unknown budget, fixed object and resources array')
    if basis not in ('estimate','measured','mixed'):raise ValueError('Invalid count basis')
    if set(fixed)-set(FIXED):raise ValueError('Unknown fixed category; account for each memory and state token once')
    fixed={k:_count(fixed.get(k)) for k in FIXED}
    seen=set();rows=[]
    for resource in resources:
        if not isinstance(resource,dict):raise ValueError('Resource must be an object')
        ident=resource.get('id')
        if not isinstance(ident,str) or not ident.strip() or ident in seen:raise ValueError('Resource IDs must be unique nonempty strings')
        seen.add(ident)
        row={'id':ident,**{k:_count(resource.get(k)) for k in SCENARIOS}}
        known=[row[k] for k in SCENARIOS if row[k] is not None]
        if known!=sorted(known):raise ValueError('Expected low <= typical <= worst for '+ident)
        rows.append(row)
    scenarios={}
    for k in SCENARIOS:
        missing=[name for name,v in fixed.items() if v is None]+[r['id']+':'+k for r in rows if r[k] is None]
        known_inj=sum(r[k] for r in rows if r[k] is not None)
        total=sum(v for v in fixed.values() if v is not None)+known_inj
        scenarios[k]={'known_total':total,'injection_tokens':known_inj if all(r[k] is not None for r in rows) else None,
                      'headroom':budget-total if budget is not None and not missing else None,'maximum_possible_headroom':budget-total if budget is not None else None,
                      'overflow':None if budget is None else True if total>budget else None if missing else False,'unknown':missing}
    return {'budget':budget,'basis':basis,'fixed':fixed,'resources':rows,'scenarios':scenarios,
            'complete':budget is not None and all(not s['unknown'] for s in scenarios.values()),
            'assumption':'Concurrent sums, no cross-resource deduplication or trigger exclusion assumed. Supply non-overlapping counts.'}
