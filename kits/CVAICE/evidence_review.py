"""Evidence-led editorial reviews; no inference of quality from structural checks."""
from copy import deepcopy
from editorial_revision import digest, _fields
from review_metrics import DIMENSIONS, WEIGHTS, ACTIVE, scorecard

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
# Platform-specific review questions; never mandatory platform features.
PLATFORM_CHECKS = {'function.scope': 'Inspect model-facing, public, private and shared fields, ownership and intended knowledge boundaries; retrieval is not access control.', 'function.agency': 'Inspect each opening and sample for unauthorized player decisions, speech, actions or emotions; respect the explicit narrative mode.', 'function.behavior': 'Review identity, voice, goals, reactions to disagreement, changed circumstances, continuity and NPC initiative using concrete examples. Review natural narrative progression and consequences according to the agreed pace, even without configured mechanics.', 'function.speaker': 'Review speaker identity, individual knowledge and macro bindings in single or multi-character scenarios when supported.', 'presentation.voice': 'Review dialogue voice, opening hook, clarity and narrative perspective without penalizing intentional style.', 'maintenance.publication': 'Review intended visibility, redistribution rights, attribution, warnings, tags, portrait and actual public fields; do not assume moderation approval.', 'intent.import': 'Compare original fields, alternate openings, lore, extensions and metadata with the intended destination candidate or observed readback; account for losses and preserve original source.', 'compliance.version': 'Check Basic/Expert mode, editor field limits and episode mappings; no native file schema verified. Distinguish conservative UTF-16 counts from native measurements.', 'function.activation': 'Review Keyword Book Basic aliases, previous character response/current player input/previous widget text, saved order, documented ten-match limit, multilingual aliases and Shortcut commands separately; verify Prompt Watch.', 'function.mechanics': 'Review up to three defined variables, each episode initial values, thresholds, changes, rollback and supported dice conditions; distinguish local transition checks from actual model state.', 'function.episodes': 'Review separate openings, episode-specific secrets, persona guides, variable initial values, linked widgets/dice/Keyword Books and continuity boundaries. Split Player blocks require explicit agency review. Review actual scope and intended features; where an optional resource is absent, establish that the core is sufficient for the brief rather than requiring additional fields, variants or mechanics. Unknown required evidence remains unknown.', 'function.widgets': 'Review state instructions, static HTML display and shared secret/widget budget; distinguish generated widget state from custom variables; test stale display, retries and actual attachment.', 'function.dice': 'Review fair-dice range coverage, condition and interval evidence, priorities, concurrent selection and reroll behavior; local probability checks do not certify native randomness.', 'context.aggregate': 'Review combined character/world text, episode, private guidance, Keyword Book, widget instructions, history and response reserve; widget output belongs to response reserve.'}
SPECIFIC = {'bot': {'function.scope': 'Inspect model-facing, public, private and shared fields, ownership and intended knowledge boundaries; retrieval is not access control.', 'function.agency': 'Inspect each opening and sample for unauthorized player decisions, speech, actions or emotions; respect the explicit narrative mode.', 'function.behavior': 'Review identity, voice, goals, reactions to disagreement, changed circumstances, continuity and NPC initiative using concrete examples. Review natural narrative progression and consequences according to the agreed pace, even without configured mechanics.', 'function.speaker': 'Review speaker identity, individual knowledge and macro bindings in single or multi-character scenarios when supported.', 'presentation.voice': 'Review dialogue voice, opening hook, clarity and narrative perspective without penalizing intentional style.', 'maintenance.publication': 'Review intended visibility, redistribution rights, attribution, warnings, tags, portrait and actual public fields; do not assume moderation approval.', 'intent.import': 'Compare original fields, alternate openings, lore, extensions and metadata with the intended destination candidate or observed readback; account for losses and preserve original source.', 'compliance.version': 'Check Basic/Expert mode, editor field limits and episode mappings; no native file schema verified. Distinguish conservative UTF-16 counts from native measurements.', 'function.activation': 'Review Keyword Book Basic aliases, previous character response/current player input/previous widget text, saved order, documented ten-match limit, multilingual aliases and Shortcut commands separately; verify Prompt Watch.', 'function.mechanics': 'Review up to three defined variables, each episode initial values, thresholds, changes, rollback and supported dice conditions; distinguish local transition checks from actual model state.', 'function.episodes': 'Review separate openings, episode-specific secrets, persona guides, variable initial values, linked widgets/dice/Keyword Books and continuity boundaries. Split Player blocks require explicit agency review. Review actual scope and intended features; where an optional resource is absent, establish that the core is sufficient for the brief rather than requiring additional fields, variants or mechanics. Unknown required evidence remains unknown.', 'function.widgets': 'Review state instructions, static HTML display and shared secret/widget budget; distinguish generated widget state from custom variables; test stale display, retries and actual attachment.', 'function.dice': 'Review fair-dice range coverage, condition and interval evidence, priorities, concurrent selection and reroll behavior; local probability checks do not certify native randomness.', 'context.aggregate': 'Review combined character/world text, episode, private guidance, Keyword Book, widget instructions, history and response reserve; widget output belongs to response reserve.'}, 'resource_set': {'function.scope': 'Inspect model-facing, public, private and shared fields, ownership and intended knowledge boundaries; retrieval is not access control.', 'function.agency': 'Inspect each opening and sample for unauthorized player decisions, speech, actions or emotions; respect the explicit narrative mode.', 'function.behavior': 'Review identity, voice, goals, reactions to disagreement, changed circumstances, continuity and NPC initiative using concrete examples. Review natural narrative progression and consequences according to the agreed pace, even without configured mechanics.', 'function.speaker': 'Review speaker identity, individual knowledge and macro bindings in single or multi-character scenarios when supported.', 'presentation.voice': 'Review dialogue voice, opening hook, clarity and narrative perspective without penalizing intentional style.', 'maintenance.publication': 'Review intended visibility, redistribution rights, attribution, warnings, tags, portrait and actual public fields; do not assume moderation approval.', 'intent.import': 'Compare original fields, alternate openings, lore, extensions and metadata with the intended destination candidate or observed readback; account for losses and preserve original source.', 'compliance.version': 'Check Basic/Expert mode, editor field limits and episode mappings; no native file schema verified. Distinguish conservative UTF-16 counts from native measurements.', 'function.activation': 'Review Keyword Book Basic aliases, previous character response/current player input/previous widget text, saved order, documented ten-match limit, multilingual aliases and Shortcut commands separately; verify Prompt Watch.', 'function.mechanics': 'Review up to three defined variables, each episode initial values, thresholds, changes, rollback and supported dice conditions; distinguish local transition checks from actual model state.', 'function.episodes': 'Review separate openings, episode-specific secrets, persona guides, variable initial values, linked widgets/dice/Keyword Books and continuity boundaries. Split Player blocks require explicit agency review. Review actual scope and intended features; where an optional resource is absent, establish that the core is sufficient for the brief rather than requiring additional fields, variants or mechanics. Unknown required evidence remains unknown.', 'function.widgets': 'Review state instructions, static HTML display and shared secret/widget budget; distinguish generated widget state from custom variables; test stale display, retries and actual attachment.', 'function.dice': 'Review fair-dice range coverage, condition and interval evidence, priorities, concurrent selection and reroll behavior; local probability checks do not certify native randomness.', 'context.aggregate': 'Review combined character/world text, episode, private guidance, Keyword Book, widget instructions, history and response reserve; widget output belongs to response reserve.'}, 'lorebook': {'function.scope': 'Inspect model-facing, public, private and shared fields, ownership and intended knowledge boundaries; retrieval is not access control.', 'function.activation': 'Review Keyword Book Basic aliases, previous character response/current player input/previous widget text, saved order, documented ten-match limit, multilingual aliases and Shortcut commands separately; verify Prompt Watch.', 'context.aggregate': 'Review combined character/world text, episode, private guidance, Keyword Book, widget instructions, history and response reserve; widget output belongs to response reserve.', 'intent.import': 'Compare original fields, alternate openings, lore, extensions and metadata with the intended destination candidate or observed readback; account for losses and preserve original source.', 'compliance.version': 'Check Basic/Expert mode, editor field limits and episode mappings; no native file schema verified. Distinguish conservative UTF-16 counts from native measurements.', 'function.speaker': 'Review speaker identity, individual knowledge and macro bindings in single or multi-character scenarios when supported.', 'maintenance.publication': 'Review intended visibility, redistribution rights, attribution, warnings, tags, portrait and actual public fields; do not assume moderation approval.', 'function.episodes': 'Review separate openings, episode-specific secrets, persona guides, variable initial values, linked widgets/dice/Keyword Books and continuity boundaries. Split Player blocks require explicit agency review. Review actual scope and intended features; where an optional resource is absent, establish that the core is sufficient for the brief rather than requiring additional fields, variants or mechanics. Unknown required evidence remains unknown.', 'function.audience': 'Review facts, beliefs, secrets and intended audience against canon; activation is not access control.'}, 'script': {'function.scope': 'Inspect model-facing, public, private and shared fields, ownership and intended knowledge boundaries; retrieval is not access control.', 'function.mechanics': 'Review up to three defined variables, each episode initial values, thresholds, changes, rollback and supported dice conditions; distinguish local transition checks from actual model state.', 'function.activation': 'Review Keyword Book Basic aliases, previous character response/current player input/previous widget text, saved order, documented ten-match limit, multilingual aliases and Shortcut commands separately; verify Prompt Watch.', 'function.speaker': 'Review speaker identity, individual knowledge and macro bindings in single or multi-character scenarios when supported.', 'context.aggregate': 'Review combined character/world text, episode, private guidance, Keyword Book, widget instructions, history and response reserve; widget output belongs to response reserve.', 'compliance.version': 'Check Basic/Expert mode, editor field limits and episode mappings; no native file schema verified. Distinguish conservative UTF-16 counts from native measurements.', 'function.episodes': 'Review separate openings, episode-specific secrets, persona guides, variable initial values, linked widgets/dice/Keyword Books and continuity boundaries. Split Player blocks require explicit agency review. Review actual scope and intended features; where an optional resource is absent, establish that the core is sufficient for the brief rather than requiring additional fields, variants or mechanics. Unknown required evidence remains unknown.', 'function.widgets': 'Review state instructions, static HTML display and shared secret/widget budget; distinguish generated widget state from custom variables; test stale display, retries and actual attachment.', 'function.dice': 'Review fair-dice range coverage, condition and interval evidence, priorities, concurrent selection and reroll behavior; local probability checks do not certify native randomness.', 'compliance.native_support': 'Verify evidence for the requested mechanism and its target representation; unsupported scripts are not native candidates.', 'function.contract': 'Review actual supported behavior or supplied artifact, inputs, boundaries and failure cases.'}, 'avatar': {'intent.fidelity': 'Review fidelity to approved identity, canon and style.', 'presentation.composition': 'Review composition, legibility, anatomy and visual consistency.', 'presentation.media': 'Review media quality at intended display size.', 'maintenance.publication': 'Review intended visibility, redistribution rights, attribution, warnings, tags, portrait and actual public fields; do not assume moderation approval.'}}
OPTIONAL = ['function.activation', 'function.attachment', 'function.dice', 'function.mechanics', 'function.memory', 'function.presets', 'function.speaker', 'function.widgets', 'intent.import', 'maintenance.links', 'maintenance.publication']
RUBRIC_CHECKLIST = 'CVAICE.evidence-review.1'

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
        if status=='reviewed' and (item.get('basis') not in BASIS or not _text(item.get('evidence'))): raise ValueError('Reviewed checks require evidence and basis')
        if status=='not_applicable' and (not c['optional'] or not _text(item.get('reason'))): raise ValueError('Only optional checks with a reason may be excluded')
        normalized[key]=deepcopy(item)
    for i in issues:
        if not isinstance(i,dict) or i.get('check') not in known or known[i['check']]['dimension']!=i.get('dimension'): raise ValueError('Issue must reference a check in its primary dimension')
        if i.get('status') == 'fixed' and not _text(i.get('resolution_evidence')): raise ValueError('Fixed issues require resolution evidence')
        if i.get('status') in ACTIVE | {'fixed'}:
            if normalized[i['check']]['status']!='reviewed' or not all(_text(i.get(k)) for k in ('evidence','location','correction')): raise ValueError('Confirmed or fixed issues require reviewed check, evidence, location and correction')
        if i.get('status')=='fixed' and not _text(i.get('resolution_evidence')): raise ValueError('Fixed findings require resolution_evidence')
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
            'native_certification':False,'native_verified':False,'evidence_scope':'Reviewer-supplied evidence only; not independent verification. Review removed features against approved intent.'}
