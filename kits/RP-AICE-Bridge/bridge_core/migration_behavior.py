"""Read-only behavior handoff. No conversion, runtime execution or automatic repair."""
from .trace_audit import (compare_long_traces, _hash as fingerprint, _behavior_object,
                          _behavior_text, ROUTES, MAX_COMPARISON_BYTES)
from .migration_ledger import audit as audit_mapping
from context_ledger import evaluate
import json
from pathlib import Path

MAX_REQUEST_BYTES=2*MAX_COMPARISON_BYTES+8*1024*1024
SCHEMA='rp-aice.migration-behavior/v1'

def review_migration(request):
    try:
        if len(json.dumps(request,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf-8'))>MAX_REQUEST_BYTES:
            raise ValueError('Migration behavior request exceeds local byte budget')
    except (TypeError,OverflowError,RecursionError) as exc:raise ValueError('Invalid review JSON') from exc
    _behavior_object(request,('schema','comparison'),('mapping_rows','mapping_review','loss_links','context','revision','revision_context'))
    if request['schema']!=SCHEMA or not isinstance(request['comparison'],dict) or request['comparison'].get('mode')!='migration':
        raise ValueError('Expected migration behavior request and migration comparison')
    c=request['comparison'];report=compare_long_traces(c);tools=report['specialists']
    checkpoints={x['id']:x for x in report['checkpoints']}
    mapping=None;rows=request.get('mapping_rows')
    if 'mapping_rows' in request:
        if not isinstance(rows,list) or len(rows)>400:raise ValueError('Invalid mapping rows')
        # Only supplied textual snapshots; mapping ledger verifies pointer coverage, not native fields.
        m={'source':{r['id']:r['text'] for r in c['before']['resources']},'target':{r['id']:r['text'] for r in c['after']['resources']},'rows':rows}
        if 'mapping_review' in request:m['review']=request['mapping_review']
        mapping=audit_mapping(m)
    elif 'mapping_review' in request:raise ValueError('Mapping review requires mapping rows')
    links=request.get('loss_links',[]);losses=[];seen=set()
    if not isinstance(links,list) or len(links)>2000:raise ValueError('Invalid loss links')
    for link in links:
        _behavior_object(link,('checkpoint','row','kind','reason'))
        cp,i,k=link['checkpoint'],link['row'],link['kind']
        if (not isinstance(cp,str) or cp not in checkpoints or type(i) is not int or mapping is None or i not in mapping['review_rows'] or k not in ('narrative','behavioral','mechanical','context','other') or not _behavior_text(link['reason'],2000)):
            raise ValueError('Loss hypothesis requires a paired checkpoint and non-exact supplied mapping row')
        if (cp,i,k) in seen:raise ValueError('Duplicate loss link')
        seen.add((cp,i,k));losses.append(dict(link,status='reviewer_hypothesis',cause_verified=False,mapping_sha256=mapping['ledger_sha256'],mapping_row=rows[i]))
    def contexts(raw,comparison):
        _behavior_object(raw,(),('before','after'))
        out={'before':None,'after':None}
        for side,item in raw.items():
            _behavior_object(item,('trace_sha256','side_sha256','ledger'))
            s=comparison[side]
            if item['trace_sha256']!=s['trace_sha256'] or item['side_sha256']!=fingerprint(s):raise ValueError('Context ledger transcript or full side SHA-256 mismatch')
            ledger=item['ledger'];model=s['conditions'].get('model')
            if not isinstance(ledger,dict) or (model is not None and ledger.get('model')!=model):raise ValueError('Context ledger model differs from declared trace conditions')
            result=evaluate(ledger);out[side]=dict(result,trace_sha256=item['trace_sha256'],side_sha256=item['side_sha256'],ledger_sha256=fingerprint(ledger),model_condition_matched=model is not None)
        return out
    ctx=contexts(request.get('context',{}),c)
    handoffs=[]
    for cp in report['checkpoints']:
        x,y=cp['before']['status'],cp['after']['status']
        if 'uncertain' in (x,y) or not cp['review_coverage_complete'] or not cp['same_evidence_positions'] or not report['prompt_alignment']['all_exact']:
            label='unresolved'
        elif x==y=='concern':label='concern_also_observed_in_source'
        elif x=='supported' and y=='concern':label='destination_concern_observed'
        elif x=='concern' and y=='supported':label='destination_support_observed'
        else:continue
        review_tools=[tools['before'],tools['after']] if x=='concern' else [tools['after']]
        handoffs.append({'checkpoint':cp['id'],'criterion':cp['criterion'],'classification':label,'tool':tools['after'],'review_tools':review_tools,'source_assessment':cp['before'],'destination_assessment':cp['after'],'source_trace_sha256':c['before']['trace_sha256'],'destination_trace_sha256':c['after']['trace_sha256'],'loss_hypotheses':[l for l in losses if l['checkpoint']==cp['id']], 'attribution_hypotheses':[a for a in report['attributions'] if a['checkpoint']==cp['id']], 'review_required':True,'cause_verified':False})
    revision=None
    if 'revision' in request:
        rev=request['revision']
        if not isinstance(rev,dict) or rev.get('mode')!='revision' or fingerprint(rev.get('before'))!=fingerprint(c['after']):raise ValueError('Revision must reuse the exact destination comparison baseline')
        rr=compare_long_traces(rev);rctx=contexts(request.get('revision_context',{}),rev)
        linked={x['after']['id']:x['id'] for x in report['checkpoints']}
        revision={'comparison':rr,'context':rctx,'linked_checkpoints':[{'migration':linked[x['before']['id']],'revision':x['id']} for x in rr['checkpoints'] if x['before']['id'] in linked],'resolution_verified':False}
    elif 'revision_context' in request:raise ValueError('Revision context requires revision')
    def blocked(side):
        return side is not None and (side['limit']['free_evidence']=='paid' or any(x['status'].endswith('_OVERFLOW') for x in side['scenarios'].values()))
    # Historical source limitations are evidence, not a destination entitlement decision.
    block_reasons=[]
    if mapping is not None and not mapping['exact_checks_ok']:block_reasons.append('mapping_exact_mismatch')
    if blocked(ctx['after']):block_reasons.append('destination_context_overflow_or_paid')
    if revision is not None and blocked(revision['context']['after']):block_reasons.append('revised_destination_context_overflow_or_paid')
    return {'schema':'rp-aice.migration-behavior-report/v1','request_sha256':fingerprint(request),'comparison':report,'mapping':mapping,'loss_links':losses,'context':ctx,'handoffs':handoffs,'revision':revision,'review_status':'BLOCKED' if block_reasons else 'PROVISIONAL','block_reasons':block_reasons,'causality_verified':False,'behavior_equivalence_verified':False,'native_verified':False,'free_release_certified':False,'automatic_grade':False,'interpretation':'Descriptive supplied evidence only. Mapping and attribution links are hypotheses. Review source and destination independently; no native equivalence, automatic edits, score or certification. Context ledgers use their own supplied counters, not cross-model comparable scores.'}

def read_review(path):
    from .native import strict_load
    path=Path(path)
    if not path.is_file():raise ValueError('Review requires a regular file')
    with path.open('rb') as f:raw=f.read(MAX_REQUEST_BYTES+1)
    if len(raw)>MAX_REQUEST_BYTES:raise ValueError('Migration behavior request exceeds local byte budget')
    try:return review_migration(strict_load(raw.decode('utf-8-sig')))
    except RecursionError as exc:raise ValueError('Review JSON nesting too deep') from exc
