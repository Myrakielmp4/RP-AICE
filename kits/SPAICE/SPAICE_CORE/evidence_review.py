"""Evidence-led editorial reviews; no inference of quality from structural checks."""
from copy import deepcopy
from editorial_revision import digest, _fields
from .review_metrics import DIMENSIONS, WEIGHTS, ACTIVE, scorecard

BASIS = {'editorial', 'source_documented', 'native_export', 'local_test', 'simulated', 'native_observed'}
# A required check is a review question, not a required platform feature.
COMMON = {
    'compliance.format': 'Review the target representation and observed field contract; distinguish local and native evidence.',
    'compliance.limits': 'Review applicable limits and unknowns using dated evidence; avoid foreign limits.',
    'intent.canon': 'Check established canon, author intent and intended audience against the artifact.',
    'intent.features': 'Check the agreed feature inventory and distinguish omissions from optional choices.',
    'context.relevance': 'Review information placement, relevance and avoidable duplication.',
    'context.budget': 'Review actual or estimated context cost, distinguishing unknown quantities.',
    'maintenance.integrity': 'Check stable identities, retained data and maintenance burden.',
    'maintenance.links': 'Review external dependencies, optional services and references if used.',
    'presentation.clarity': 'Review clarity, readability and intended tone, without penalizing stylistic preferences.',
}
SPECIFIC = {
    'companion': {
        'function.agency':'Review every opener and example for player agency; distinguish an agreed premise from imposed responses.',
        'function.behavior':'Review conditional traits, voice, plausible knowledge, initiative, relationships and consequences across ordinary and stressful scenes; review natural narrative progression, motivations, stress responses and plausible consequences without requiring mechanics.',
        'function.group':'Review speaker selection, role separation and knowledge boundaries in configured group chats; do not assume Playbook support.',
        'context.prompt_stack':'Review core instructions, scenario variants, attached lore, memory and model-facing versus public fields.',
        'presentation.voice':'Review dialogue and narrative craft across greeting variants and public copy.'},
    'lorebook': {
        'function.retrieval':'Review chapter granularity, semantic cues, eligibility gates and positive/negative retrieval observations separately from lexical proxies.',
        'function.interpretation':'Review whether retrieved facts produce intended behavior without leaking secrets; distinguish model interpretation from retrieval.',
        'function.consistency':'Review chapter scope, contradictory claims, provenance and character knowledge boundaries.',
        'context.chapters':'Review chapter size, irrelevant activation, overlap and injected versus stored content.',
        'maintenance.binding':'Review book/chapter IDs, references and gate targets without inventing existing remote identities.'},
    'playbook': {
        'function.rules':'Review event phases, triggers, conditions, ordered actions, failure handling and chapter-gate polarity against observed contracts.',
        'function.state':'Review variable types, ownership, initialization, bounds, transitions, reset/retry behavior and save/restore assumptions; for stateless designs review absence of state writes and the actual contract, not invented persistence requirements.',
        'function.cost':'Review absence or actual dependency on extra paid LLM rules; free-only delivery must not require them. Where supplied for archival review, check permission, write allowlists and failure fallback; prefer sufficient verified free deterministic rules or Luau.',
        'function.runtime':'Review observed editor/native shapes separately from simulated outcomes and unknown execution; never infer persistent tables or rollback.',
        'function.transitions':'Review boundary cases, competing writes, cancellation, repeat and invalid action behavior.',
        'context.injection':'Review state visibility, chapter selection and injected text independently of stored state.',
        'maintenance.execution':'Review isolated Playbook ownership, local versus native Luau evidence, dependencies and unknown editor syntax.'},
    'resource_set': {
        'function.integration':'Review integration, conflicting rules, duplicate authority and dependencies across selected resources.',
        'function.ownership':'Review single authoritative owner of changing facts; do not assume cross-Playbook reads, writes, calls or ordering.',
        'function.agency':'Review player agency across companion, lore, prompts and Playbook mechanics.',
        'function.progression':'Review configured mechanics only: configured narrative and state mechanics across retries, branches and transitions; exclude only when the agreed inventory and actual content have no such mechanics.',
        'context.aggregate':'Review combined injection scenarios, eligible chapters, memory and state accounting; separate budget estimates from measurements.',
        'maintenance.dependencies':'Review actual resource/chapter references, shared lore, compatible variants and identity preservation.'},
    'avatar': {'intent.fidelity':'Review fidelity to approved identity, canon and style.', 'presentation.composition':'Review composition, legibility, anatomy and visual consistency.', 'presentation.media':'Review image quality and actual delivered format at intended display size.'},
    'collection': {'function.references':'Review intended membership, access, referenced resources and ordering where applicable; distinguish manually entered fields from unverified imports.', 'maintenance.membership':'Review stable links, missing members and avoidable duplication.', 'presentation.navigation':'Review descriptions, discovery, visual hierarchy and intended audience.'},
    'post': {'function.claims':'Review accuracy of claims, linked resources, disclosures and intended reader action.', 'presentation.copy':'Review complete public copy, formatting and audience fit; distinguish preview from actual rendering.'},
    'prompt': {'function.instructions':'Review unambiguous actionable instructions, priority, conflicting constraints and representative expected outcomes.', 'function.agency':'Review whether model-facing instructions preserve the player agency agreed for the scenario.', 'context.instruction_budget':'Review repetition, conditional activation and model-facing context cost.', 'presentation.usability':'Review copy-ready wording and task clarity.'},
}
OPTIONAL = {'maintenance.links', 'function.group', 'function.progression'}
RUBRIC_CHECKLIST = 'SPAICE.evidence-review.1'

def _text(v): return isinstance(v,str) and bool(v.strip())

def checklist(kind):
    if not isinstance(kind,str) or kind not in WEIGHTS: raise ValueError('Unknown review kind')
    applicable={d for d,w in zip(DIMENSIONS,WEIGHTS[kind]) if w}
    return {'checklist':RUBRIC_CHECKLIST,'kind':kind,'checks':[
        {'id':k,'dimension':k.split('.')[0],'question':v,'optional':k in OPTIONAL}
        for k,v in {**COMMON,**SPECIFIC[kind]}.items() if k.split('.')[0] in applicable]}

def _prepare(plan):
    if not isinstance(plan,dict) or set(plan)-{'source_snapshot'}!={'kind','scope','revision','features','checks','issues'}: raise ValueError('Expected evidence review worksheet')
    kind=plan['kind']; catalog=checklist(kind); known={c['id']:c for c in catalog['checks']}
    if not _text(plan['scope']) or not _text(plan['revision']): raise ValueError('Scope and revision required')
    features=plan['features']; checks=plan['checks']; issues=plan['issues']
    if not isinstance(features,list) or not all(_text(x) for x in features) or len(set(features))!=len(features): raise ValueError('Feature inventory must contain unique stable IDs')
    if not isinstance(checks,dict) or set(checks)-set(known) or not isinstance(issues,list): raise ValueError('Unknown check or invalid findings')
    normalized={}
    for key,c in known.items():
        item=checks.get(key,{'status':'unknown'})
        if not isinstance(item,dict) or item.get('status') not in ('reviewed','unknown','not_applicable'): raise ValueError('Invalid check status')
        status=item['status']
        if status=='reviewed' and (not isinstance(item.get('basis'),str) or item.get('basis') not in BASIS or not _text(item.get('evidence'))): raise ValueError('Reviewed checks require evidence and basis')
        if status=='not_applicable' and (not c['optional'] or not _text(item.get('reason'))): raise ValueError('Only optional checks with a reason may be excluded')
        normalized[key]=deepcopy(item)
    for i in issues:
        if not isinstance(i,dict) or not isinstance(i.get('check'),str) or i.get('check') not in known or known[i['check']]['dimension']!=i.get('dimension'): raise ValueError('Issue must reference a check in its primary dimension')
        if not isinstance(i.get('status'),str) or i['status'] not in ACTIVE | {'fixed','unverified'}: raise ValueError('Invalid finding status')
        if not isinstance(i.get('severity'),str): raise ValueError('Invalid finding severity')
        if i.get('status') == 'fixed' and not _text(i.get('resolution_evidence')): raise ValueError('Fixed issues require resolution evidence')
        if i.get('status') in ACTIVE | {'fixed'}:
            if normalized[i['check']]['status']!='reviewed' or not all(_text(i.get(k)) for k in ('evidence','location','correction')): raise ValueError('Confirmed or fixed issues require reviewed check, evidence, location and correction')
    coverage={}
    for d in DIMENSIONS:
        states=[normalized[k]['status'] for k,c in known.items() if c['dimension']==d and normalized[k]['status']!='not_applicable']
        if states: coverage[d]='full' if all(s=='reviewed' for s in states) else 'partial' if 'reviewed' in states else 'unknown'
    return normalized,coverage

def _source_binding(plan):
    """Check exact supplied text witnesses; never infer semantic truth or actual execution."""
    snapshot=plan.get('source_snapshot')
    if 'source_snapshot' not in plan:
        if any('witnesses' in i or 'resolution_witnesses' in i for i in plan['issues']):
            raise ValueError('Text witnesses require a source snapshot')
        return {'mode':'legacy_unbound','sha256':None,'matched_issue_ids':[], 'unbound_issue_ids':[], 'semantic_verified':False}
    if not isinstance(snapshot,dict) or set(snapshot)!={'fields','sha256'}:
        raise ValueError('Expected source snapshot fields and sha256')
    fields=_fields(snapshot['fields'])
    if digest(fields)!=snapshot['sha256']: raise ValueError('Stale source snapshot digest')
    matched=[];unbound=[]
    for i in plan['issues']:
        for name in ('witnesses','resolution_witnesses'):
            if name not in i: continue
            spans=i[name]
            if not isinstance(spans,list) or not 1<=len(spans)<=128: raise ValueError('Expected nonempty text witness list')
            for w in spans:
                if not isinstance(w,dict) or set(w)!={'field','start','end','quote'}: raise ValueError('Invalid source witness')
                f,a,b,q=(w[k] for k in ('field','start','end','quote'))
                if not _text(f) or f not in fields or type(a) is not int or type(b) is not int or not 0<=a<b<=len(fields[f]) or not _text(q) or fields[f][a:b]!=q:
                    raise ValueError('Unmatched source witness: '+i['id'])
        if i['status'] in ACTIVE | {'fixed'}:
            if i.get('resolution_witnesses' if i['status']=='fixed' else 'witnesses'): matched.append(i['id'])
            else: unbound.append(i['id'])
    return {'mode':'supplied_text_snapshot','sha256':snapshot['sha256'],'matched_issue_ids':sorted(matched),'unbound_issue_ids':sorted(unbound),'semantic_verified':False}


def _qualify_binding(plan, previous, score, current, old):
    if current['mode']=='legacy_unbound' and (old is None or old['mode']=='legacy_unbound'): return
    fixed=[i for i in plan['issues'] if i['status']=='fixed']
    prior={i['id']:i for i in previous['issues']} if previous else {}
    unchanged=[];unpaired=[]
    for i in fixed:
        before=prior.get(i['id'])
        # A first review of an already-fixed issue needs its original snapshot too.
        if not before or before['status'] not in ACTIVE or old is None or old['mode']!='supplied_text_snapshot' or i['id'] not in old['matched_issue_ids']:
            unpaired.append(i['id']);continue
        if current['mode']!='supplied_text_snapshot': continue
        a=previous['source_snapshot']['fields'];b=plan['source_snapshot']['fields']
        # An edit that leaves all original quotations in their original fields is not proof of repair.
        # For a dependency-only fix, use a separate reviewed case; no automatic credit.
        if all(w['field'] in b and w['quote'] in b[w['field']] for w in before['witnesses']):
            unchanged.append(i['id'])
    current['unchanged_fix_ids']=sorted(unchanged)
    current['unpaired_fixed_ids']=sorted(unpaired)
    mixed=old is not None and current['mode']!=old['mode']
    unresolved=bool(current['unbound_issue_ids'] or unchanged or unpaired or mixed)
    if unresolved:
        score['global_review_score']=None
        score['provisional']=True
        if score['strict_score'] is not None: score['score_scope']='partial_review'
    if previous is not None and (unresolved or old['unbound_issue_ids']):
        score['progress']={'comparable':False,'reason':'Incomplete or unchanged source witnesses; review actual root cause and final artifact before reporting a delta'}


def evidence_review(plan, previous=None):
    checks,coverage=_prepare(plan)
    binding=_source_binding(plan); old_binding=None
    prior=None; old_checks=None
    if previous is not None:
        old_checks,old_coverage=_prepare(previous)
        old_binding=_source_binding(previous)
        if any(plan[k]!=previous[k] for k in ('scope','kind')) or plan['revision']==previous['revision']: raise ValueError('Compare distinct revisions of the same kind and scope')
        prior=scorecard(previous['kind'],old_coverage,previous['issues'],scope=previous['scope'])
    score=scorecard(plan['kind'],coverage,plan['issues'],scope=plan['scope'],previous=prior)
    removed=[];added=[]
    if previous is not None:
        removed=sorted(set(previous['features'])-set(plan['features']));added=sorted(set(plan['features'])-set(previous['features']))
        changed=[k for k in checks if any(checks[k].get(f)!=old_checks[k].get(f) for f in ('status','basis','reason'))]
        old_active={i['id']:i['check'] for i in previous['issues'] if i['status'] in ACTIVE}
        reassigned=sorted(i['id'] for i in plan['issues'] if i['id'] in old_active and i['check']!=old_active[i['id']])
        if removed or added or changed or reassigned:
            score['progress']={'comparable':False,'reason':'Feature inventory or evidence coverage/basis changed; review equivalent scope before reporting a delta','changed_checks':changed,'reassigned_issue_ids':reassigned}
    _qualify_binding(plan,previous,score,binding,old_binding)
    return {'source_binding':binding,'status':score['status'],'checklist':RUBRIC_CHECKLIST,'revision':plan['revision'],'features':list(plan['features']),
            'checks':checks,'scorecard':score,'removed_features':removed,'added_features':added,
            'unreviewed_checks':[k for k,v in checks.items() if v['status']=='unknown'],
            'native_certification':False,'evidence_scope':'Reviewer-supplied evidence only; not independent verification. Review removed features against approved intent.'}
