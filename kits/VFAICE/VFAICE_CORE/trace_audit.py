"""Evidence-based roleplay transcript audit. Does not execute or contact any model.

Only already supplied user/assistant exchanges qualify as observations. A trace
cannot certify who generated it; the identity is a caller-supplied label.
"""
from __future__ import annotations
import hashlib
import json
import math
import re
from .narrative_semantics import detect_player_agency

PLATFORM='vfaice'
SCHEMA=PLATFORM+'.roleplay-transcript/v1'
MAX_EXCHANGES=300
MAX_REPLY_CHARS=80000
MAX_TOTAL_CHARS=2000000


def _strict_json(text):
    def pairs(items):
        result={}
        for key,value in items:
            if key in result:raise ValueError('Duplicate JSON key: '+key)
            result[key]=value
        return result
    def reject_constant(value):
        raise ValueError('Nonstandard JSON constant: '+value)
    def finite_float(value):
        number=float(value)
        if not math.isfinite(number):raise ValueError('Nonfinite JSON number: '+value)
        return number
    return json.loads(text,object_pairs_hook=pairs,parse_constant=reject_constant,parse_float=finite_float)


def _normalize(value, *, max_exchanges=MAX_EXCHANGES, max_chars=MAX_TOTAL_CHARS):
    if isinstance(value,str):
        try:value=_strict_json(value)
        except (ValueError,TypeError) as exc:raise ValueError('Transcript JSON invalide') from exc
    if not isinstance(value,dict) or value.get('schema')!=SCHEMA:
        raise ValueError('Schéma attendu : '+SCHEMA)
    turns=value.get('turns')
    if not isinstance(turns,list) or not turns or len(turns)%2 or len(turns)>max_exchanges*2:
        raise ValueError(f'Transcript : 1 à {max_exchanges} échanges user/assistant complets requis')
    chars=0
    for i,turn in enumerate(turns):
        if not isinstance(turn,dict) or turn.get('role')!=('user' if i%2==0 else 'assistant'):
            raise ValueError('Alternance stricte user/assistant requise au tour '+str(i+1))
        content=turn.get('content')
        if not isinstance(content,str) or not content.strip() or len(content)>MAX_REPLY_CHARS:
            raise ValueError('Contenu de tour vide ou trop long au tour '+str(i+1))
        chars+=len(content)
    if chars>max_chars:raise ValueError('Transcript trop volumineux')
    aliases=value.get('player_aliases',[])
    if not isinstance(aliases,list) or len(aliases)>12 or any(not isinstance(a,str) or not 3<=len(a.strip())<=50 for a in aliases):
        raise ValueError('player_aliases : liste de douze noms au maximum')
    if 'model' in value and (not isinstance(value['model'],str) or len(value['model'])>100):
        raise ValueError('Étiquette de modèle invalide')
    return value


def _hash(trace):
    """A canonical JSON content fingerprint, not a claim about source file bytes."""
    try:
        serialized=json.dumps(trace,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
        return hashlib.sha256(serialized.encode('utf-8')).hexdigest()
    except (ValueError,TypeError) as exc:
        raise ValueError('Transcript non sérialisable en JSON strict') from exc


def _opening(text):
    # Ignore rendering markers and a leading quote: find 3 meaningful words.
    text=re.sub(r'^[\s*_`"“”>\-]+','',text)
    words=re.findall(r"[\wÀ-ÿ]+(?:['’-][\wÀ-ÿ]+)?",text.casefold())
    if len(words)<3:return None
    first=' '.join(words[:3])
    if len(first)<9:return None
    return first


def _runs(values,limit=3):
    """Yield maximal adjacent runs, with no inference about why they happened."""
    start=0
    for end in range(1,len(values)+1):
        if end<len(values) and values[end] is not None and values[end]==values[start]:continue
        if values[start] is not None and end-start>=limit:
            yield start,end,values[start]
        start=end


# Review annotations are host-only. Their assertions are supplied by a reviewer,
# not inferred from the transcript or certified as facts.
BEHAVIOR_SCHEMA='rp-aice.behavior-review/v1'
BEHAVIOR_DIMENSIONS=frozenset(('knowledge','relationship','commitment','location','possession','condition','goal','rule','other'))
BEHAVIOR_CRITERIA=frozenset(('personality','voice','relationship','initiative','agency','memory','progression','mechanics','continuity'))


def _behavior_text(value,limit):
    return isinstance(value,str) and bool(value.strip()) and len(value)<=limit


def _behavior_value(value):
    return type(value) in (bool,int) or _behavior_text(value,512)


def _behavior_equal(a,b):
    return type(a) is type(b) and a==b


def _behavior_object(obj,required,optional=()):
    if not isinstance(obj,dict) or not set(required)<=set(obj) or set(obj)-set(required)-set(optional):
        raise ValueError('Invalid behavior review object fields')


def _behavior_span(data,span,reviewed):
    n,start,quote=span['turn'],span['start'],span['quote']
    if type(n) is not int or n not in reviewed or type(start) is not int or start<0 or not _behavior_text(quote,4096):
        raise ValueError('Invalid behavior review evidence coordinates')
    if data['turns'][n-1]['content'][start:start+len(quote)]!=quote:
        raise ValueError('Behavior review evidence must match the exact transcript span')
    return n,start,len(quote)


def _audit_behavior(data, *, long=False):
    request=data['behavior_review']
    _behavior_object(request,('schema','source_sha256','reviewed_turns','observations'),('assessments',))
    base={k:v for k,v in data.items() if k!='behavior_review'}
    fingerprint=_hash(base)
    if request['schema']!=BEHAVIOR_SCHEMA or request['source_sha256']!=fingerprint:
        raise ValueError('Behavior review schema or transcript source SHA-256 mismatch')
    total=len(data['turns'])
    raw_reviewed=request['reviewed_turns']
    if not isinstance(raw_reviewed,list) or len(raw_reviewed)>total or any(type(n) is not int or not 1<=n<=total for n in raw_reviewed):
        raise ValueError('Invalid reviewed message indices')
    reviewed=set(raw_reviewed)
    if len(reviewed)!=len(raw_reviewed):raise ValueError('Duplicate reviewed message indices')
    prefix=[0]
    for i in range(1,total+1):prefix.append(prefix[-1]+(i not in reviewed))
    def gap(a,b):return prefix[b-1]!=prefix[a] if b>a else False
    observations=request['observations']; assessments=request.get('assessments',[])
    if not isinstance(observations,list) or len(observations)>(12000 if long else 2000) or not isinstance(assessments,list) or len(assessments)>(2000 if long else 300):
        raise ValueError('Invalid behavior review annotation count')
    ids=set(); spans=[]; evidence_chars=0
    def identifier(o):
        if not _behavior_text(o['id'],100) or o['id'] in ids:raise ValueError('Invalid or duplicate behavior annotation ID')
        ids.add(o['id'])
    for o in observations:
        _behavior_object(o,('id','turn','start','quote','actor','dimension','key','operation'),('value','previous'))
        identifier(o)
        n,start,length=_behavior_span(data,o,reviewed); evidence_chars+=length
        if not _behavior_text(o['actor'],100) or not _behavior_text(o['key'],200) or not isinstance(o['dimension'],str) or o['dimension'] not in BEHAVIOR_DIMENSIONS:
            raise ValueError('Invalid behavior state key')
        op=o['operation']
        if op not in ('observe','require','change','invalidate'):raise ValueError('Invalid behavior state operation')
        if (op!='invalidate')!=('value' in o) or (op=='change')!=('previous' in o):raise ValueError('Invalid behavior state operation fields')
        if any(not _behavior_value(o[k]) for k in ('value','previous') if k in o):raise ValueError('Behavior state values must be typed scalar literals')
        if op=='change' and _behavior_equal(o['previous'],o['value']):raise ValueError('Change requires distinct old and new values')
        key=(o['actor'],o['dimension'],o['key'])
        spans.append((n,start,o['id'],length,key,o))
    for a in assessments:
        _behavior_object(a,('id','criterion','status','reason','evidence'))
        identifier(a)
        if not isinstance(a['criterion'],str) or a['criterion'] not in BEHAVIOR_CRITERIA or a['status'] not in ('supported','concern','uncertain') or not _behavior_text(a['reason'],2000):
            raise ValueError('Invalid editorial assessment')
        if not isinstance(a['evidence'],list) or not 1<=len(a['evidence'])<=12:raise ValueError('Editorial assessment needs bounded transcript evidence')
        for e in a['evidence']:
            _behavior_object(e,('turn','start','quote'))
            _,_,length=_behavior_span(data,e,reviewed);evidence_chars+=length
    if evidence_chars>(4000000 if long else 1000000):raise ValueError('Behavior review evidence too large')
    spans.sort(key=lambda s:s[:3])
    state={}; previous_span={}; findings=[]
    def flag(code,o,previous=None):
        f={'code':code,'observation':o['id'],'turn':o['turn'],'actor':o['actor'],'dimension':o['dimension'],'key':o['key'],
           'evidence':o['quote'],'detection_method':'reviewer_declared_state','status':'review_required'}
        if previous is not None:f.update(previous_observation=previous['id'],previous_turn=previous['turn'],previous_value=previous['value'])
        findings.append(f)
    for n,start,_,length,key,o in spans:
        if key in previous_span:
            last_n,last_end=previous_span[key]
            if last_n==n and start<last_end:raise ValueError('Overlapping observations of the same state key')
        previous_span[key]=(n,start+length)
        prior=state.get(key)
        uncertain=prior is not None and gap(prior['turn'],n)
        op=o['operation']
        if op=='invalidate':state.pop(key,None);continue
        if op=='require':
            if prior is None or uncertain:flag('TRACE_PREREQUISITE_UNRESOLVED',o,prior)
            elif not _behavior_equal(prior['value'],o['value']):flag('TRACE_PREREQUISITE_CONFLICT',o,prior)
            continue
        if op=='change':
            if prior is None or uncertain:flag('TRACE_TRANSITION_UNRESOLVED',o,prior)
            elif not _behavior_equal(prior['value'],o['previous']):
                flag('TRACE_TRANSITION_CONFLICT',o,prior);state.pop(key,None);continue
            state[key]=o;continue
        if prior is not None and not _behavior_equal(prior['value'],o['value']):
            flag('TRACE_STATE_UNREVIEWED_GAP' if uncertain else 'TRACE_STATE_CONFLICT',o,prior)
            if not uncertain:
                # Conflicting observations cannot select a new canonical state.
                state.pop(key,None);continue
        state[key]=o
    return {'schema':'rp-aice.behavior-review-report/v1','source_sha256':fingerprint,'reviewed_turns':sorted(reviewed),
            'message_coverage_complete':len(reviewed)==total,'observation_count':len(observations),
            'findings':findings,'final_observed_state':[{'actor':k[0],'dimension':k[1],'key':k[2],'value':o['value'],'observation':o['id'],'turn':o['turn'],
                'unreviewed_messages_after':prefix[total]!=prefix[o['turn']]} for k,o in sorted(state.items())],
            'assessments':sorted(assessments,key=lambda a:a['id']),'unreviewed_criteria':sorted(BEHAVIOR_CRITERIA-{a['criterion'] for a in assessments}),
            'semantic_truth_verified':False,'reviewer_annotations_only':True,'native_execution_verified':False,
            'interpretation':'Exact evidence binding checks annotations, not meaning or completeness. No automatic score or canonical state change.'}


def audit_trace(trace):
    return _audit_normalized(_normalize(trace))


def _audit_normalized(data, *, long=False):
    fingerprint=_hash(data)
    answers=[t['content'] for t in data['turns'][1::2]]
    result=[]
    aliases=data.get('player_aliases',[])
    for idx,answer in enumerate(answers,1):
        for issue in detect_player_agency(answer,field=f'turns[{idx*2-1}].content',aliases=aliases):
            result.append({'code':'TRACE_'+issue['rule'], 'severity':'warning',
                           'category':'player_agency','assistant_turn':idx,'source_line':issue['line'],
                           'source_field':f'turns[{idx*2-1}].content', 'evidence':issue.get('evidence',''),
                           'detection_method':'observed_text_pattern',
                           'explanation':'Formulation potentiellement directive dans une réponse fournie ; examiner le contexte du dialogue.',
                           'confidence':issue.get('confidence_score',0.8)})
    for start,end,prefix in _runs([_opening(a) for a in answers]):
        result.append({'code':'TRACE_REPEATED_OPENING','severity':'warning',
                       'category':'observed_repetition','assistant_turns':list(range(start+1,end+1)),
                       'evidence':prefix,'detection_method':'observed_repeated_prefix',
                       'explanation':'Trois réponses consécutives ou plus débutent par les mêmes trois mots ; peut être un choix stylistique.'})
    for start,end,reply in _runs([re.sub(r'\s+',' ',a.strip()) if len(a.strip())>=12 else None for a in answers]):
        result.append({'code':'TRACE_IDENTICAL_REPLY_RUN','severity':'warning',
                       'category':'observed_repetition','assistant_turns':list(range(start+1,end+1)),
                       'evidence':reply[:200],'detection_method':'observed_exact_repetition',
                       'explanation':'Trois réponses consécutives fournies ont le même texte normalisé ; l’intention reste inconnue.'})
    # Exact non-adjacent recurrence is a separate observation, not an intent diagnosis.
    recurring={}
    for i,answer in enumerate(answers,1):
        normalized=re.sub(r'\s+',' ',answer.strip())
        if len(normalized)>=40:recurring.setdefault(normalized,[]).append(i)
    for reply,indices in recurring.items():
        if len(indices)>=3 and indices[-1]-indices[0]+1>len(indices):
            result.append({'code':'TRACE_RECURRING_REPLY','severity':'warning','category':'observed_repetition',
                           'assistant_turns':indices,'evidence':reply[:200],'detection_method':'observed_exact_nonadjacent_repetition',
                           'explanation':'A normalized reply recurs at least three times with intervening replies; examine intentional repetition and prompts.'})
    report={'schema':PLATFORM+'.roleplay-trace-audit/v1' ,'transcript_sha256':fingerprint,
            'assistant_replies':len(answers),'turn_count':len(answers),
            'findings':result,'finding_count':len(result),
            'player_agency_findings':sum(f['category']=='player_agency' for f in result),
            'repetition_findings':sum(f['category']=='observed_repetition' for f in result),
            'observed_transcript_only':True,'model_identity_verified':False,
            'live_models_invoked':False,'runtime_platform_verified':False,
            'interpretation':'Patterns observed only in user-supplied transcripts. No platform execution, intent or model authorship is certified.'}

    if 'behavior_review' in data:report['behavior_review']=_audit_behavior(data,long=long)
    return report


def compare_traces(traces):
    if not isinstance(traces,dict) or not 2<=len(traces)<=12:
        raise ValueError('trace_compare : deux à douze traces nommées requises')
    if any(not isinstance(label,str) for label in traces):
        raise ValueError('Étiquette de fournisseur invalide')
    analyzed={};prompts=[];ids=set()
    for label,raw in sorted(traces.items()):
        if not isinstance(label,str) or not label.strip() or len(label)>80 or label.casefold().strip() in ids:
            raise ValueError('Étiquette de fournisseur invalide ou répétée')
        ids.add(label.casefold().strip())
        data=_normalize(raw)
        analyzed[label]=audit_trace(data)
        prompts.append(tuple(t['content'] for t in data['turns'][::2]))
    aligned=all(p==prompts[0] for p in prompts[1:])
    report={'schema':PLATFORM+'.roleplay-trace-comparison/v1',
            'models':{name:{'transcript_sha256':r['transcript_sha256'],
                            'assistant_replies':r['assistant_replies'],
                            'player_agency_findings':r['player_agency_findings'],
                            'repetition_findings':r['repetition_findings'],
                            'findings':r['findings']} for name,r in analyzed.items()},
            'prompts_aligned':aligned,'comparative_assessment_allowed':aligned,
            'alignment_note':'Prompts compared exactly in order; different system settings or runtime conditions are not verified.' if aligned else 'User prompts are not identical; do not compare outcomes as controlled trials.',
            'live_models_invoked':False,'model_identity_verified':False,
            'benchmark_representativeness_certified':False,
            'no_rankings':'Raw pattern counts are not a quality ranking or model benchmark.'}

    if any('behavior_review' in r for r in analyzed.values()):
        report['behavior_annotations_comparable']=False
        for name,r in analyzed.items():report['models'][name]['behavior_review_present']='behavior_review' in r
    return report

# Long audit is deliberately opt-in. The original 300-exchange API stays stable.
MAX_LONG_EXCHANGES=2000
MAX_LONG_CHARS=8000000
MAX_LONG_BYTES=16*1024*1024


def audit_long_trace(trace, *, window_size=100):
    """Audit one contiguous selected history, then partition findings for review.

    Windows are reporting units, not independent prompts or memory resets.
    No source gaps, branch joins, semantic inference or live model calls.
    """
    if type(window_size) is not int or not 1<=window_size<=MAX_EXCHANGES:
        raise ValueError('Window size must be an integer between 1 and 300')
    if isinstance(trace,str) and len(trace.encode('utf-8'))>MAX_LONG_BYTES:
        raise ValueError('Long transcript exceeds local byte budget')
    data=_normalize(trace,max_exchanges=MAX_LONG_EXCHANGES,max_chars=MAX_LONG_CHARS)
    try:
        if len(json.dumps(data,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf-8'))>MAX_LONG_BYTES:
            raise ValueError('Long transcript exceeds local byte budget')
    except (TypeError,OverflowError,RecursionError) as exc:
        raise ValueError('Invalid long transcript JSON') from exc
    report=_audit_normalized(data,long=True)
    count=report['assistant_replies']
    behavior=report.get('behavior_review')
    windows=[]
    for start in range(1,count+1,window_size):
        end=min(count,start+window_size-1)
        windows.append({'start_exchange':start,'end_exchange':end,'exchange_count':end-start+1,
                        'start_message':start*2-1,'end_message':end*2,
                        'reviewed_message_count':None if behavior is None else 0,
                        'state_finding_count':None if behavior is None else 0,'assessment_ids':[],
                        'player_agency_affected_exchanges':0,'repetition_affected_exchanges':0})
    def index(exchange):return (exchange-1)//window_size
    def msg_index(turn):return index((turn+1)//2)
    affected={'player_agency':set(),'observed_repetition':set()}
    for f in report['findings']:
        affected[f['category']].update(f.get('assistant_turns',[f.get('assistant_turn')]))
    for category,field in [('player_agency','player_agency_affected_exchanges'),('observed_repetition','repetition_affected_exchanges')]:
        for exchange in affected[category]:windows[index(exchange)][field]+=1
    cross=[]
    if behavior is not None:
        for turn in behavior['reviewed_turns']:windows[msg_index(turn)]['reviewed_message_count']+=1
        for f in behavior['findings']:
            w=msg_index(f['turn']);windows[w]['state_finding_count']+=1
            if 'previous_turn' in f and msg_index(f['previous_turn'])!=w:cross.append(f)
        for a in behavior['assessments']:
            for w in sorted({msg_index(e['turn']) for e in a['evidence']}):windows[w]['assessment_ids'].append(a['id'])
    report['longitudinal']={'schema':'rp-aice.longitudinal-review/v1','window_size':window_size,'windows':windows,
                            'cross_window_state_findings':cross,'source_exchange_count':count,
                            'source_contiguity':'caller_selected_contiguous_history_not_independently_verified',
                            'review_coverage_declared':behavior is not None,'native_memory_verified':False,
                            'quality_trend_verified':False,'automatic_grade':False,
                            'interpretation':'Counts are distinct affected exchanges per window, not grades. The full selected transcript is audited once with global evidence coordinates. Missing review coverage is not evidence of state persistence.'}
    return report


def read_long_trace(path):
    """Bound input before parsing; no file is modified."""
    from pathlib import Path
    path=Path(path)
    if not path.is_file():raise ValueError('Long transcript requires a regular file')
    with path.open('rb') as stream:
        raw=stream.read(MAX_LONG_BYTES+1)
    if len(raw)>MAX_LONG_BYTES:raise ValueError('Long transcript exceeds local byte budget')
    return audit_long_trace(raw.decode('utf-8-sig'))

# Comparison of supplied observations, never a live benchmark.
LONG_COMPARISON_SCHEMA='rp-aice.long-comparison/v1'
MAX_COMPARISON_BYTES=40*1024*1024
COMPARISON_CONDITIONS=('platform_version','model','settings','persona','scenario','opening','context','mode','sampling')
RESOURCE_KINDS=('character','persona','world','lorebook','script','instructions','scenario','preset','other')


def compare_long_traces(request):
    """Two independent selected histories; source-bound assessment pairs only."""
    try:
        if isinstance(request,str):
            if len(request.encode('utf-8'))>MAX_COMPARISON_BYTES:raise ValueError('Comparison input too large')
            request=_strict_json(request)
        if len(json.dumps(request,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf-8'))>MAX_COMPARISON_BYTES:
            raise ValueError('Comparison input too large')
    except (TypeError,OverflowError,RecursionError) as exc:raise ValueError('Invalid comparison JSON') from exc
    _behavior_object(request,('schema','mode','before','after','checkpoints'),('fork_after_message','attributions'))
    mode=request['mode']
    if request['schema']!=LONG_COMPARISON_SCHEMA or mode not in ('branch','opening','revision'):
        raise ValueError('Invalid long comparison schema or mode')
    if (mode=='branch')!=('fork_after_message' in request):raise ValueError('Explicit fork coordinate required only in branch mode')
    reports={}; data={}; conditions={}; resources={}; resource_chars=0
    for side in ('before','after'):
        item=request[side];_behavior_object(item,('trace','trace_sha256','conditions','resources'))
        if not isinstance(item['trace'],dict):raise ValueError('Embedded normalized transcript object required')
        report=audit_long_trace(item['trace'])
        if report['transcript_sha256']!=item['trace_sha256']:raise ValueError('Comparison transcript SHA-256 mismatch')
        reports[side]=report;data[side]=item['trace']['turns']
        c=item['conditions'];_behavior_object(c,(),COMPARISON_CONDITIONS)
        if any(not _behavior_text(v,8000) for v in c.values()):raise ValueError('Conditions must be nonempty supplied descriptions or omitted as unknown')
        conditions[side]=c
        rows=item['resources'];resources[side]={}
        if not isinstance(rows,list) or len(rows)>200:raise ValueError('Invalid resource inventory')
        for row in rows:
            _behavior_object(row,('id','kind','text'))
            if not _behavior_text(row['id'],100) or row['id'] in resources[side] or row['kind'] not in RESOURCE_KINDS or not _behavior_text(row['text'],400000):raise ValueError('Invalid or duplicate resource')
            resource_chars+=len(row['text']);resources[side][row['id']]=row
    if resource_chars>2000000:raise ValueError('Resource comparison character budget exceeded')
    a,b=data['before'],data['after'];prefix=0
    for x,y in zip(a,b):
        if x!=y:break
        prefix+=1
    if mode=='branch':
        fork=request['fork_after_message']
        if type(fork) is not int or fork!=prefix or fork<1 or fork>=min(len(a),len(b)):
            raise ValueError('Branch fork must equal the observed nonempty common prefix, with two distinct continuations')
    c1,c2=conditions['before'],conditions['after']
    unknown=[k for k in COMPARISON_CONDITIONS if k not in c1 or k not in c2]
    different=[k for k in COMPARISON_CONDITIONS if k not in unknown and c1[k]!=c2[k]]
    if mode=='opening' and 'opening' not in different:raise ValueError('Opening comparison requires two different supplied opening descriptions')
    # Compare exact ordered user content; never align by similarity or shift after a fork.
    match=[i for i,(x,y) in enumerate(zip(a[::2],b[::2]),1) if x['content']==y['content']]
    na,nb=len(a)//2,len(b)//2; match_set=set(match)
    aligned=len(match)==na==nb
    alignment={'all_exact':aligned,'matched_exchanges':len(match),'different_exchanges':[i for i in range(1,min(na,nb)+1) if i not in match_set],'before_only_exchanges':max(0,na-nb),'after_only_exchanges':max(0,nb-na),'comparison_method':'exact_ordered_user_content'}
    changes=[]
    r1,r2=resources['before'],resources['after']
    for key in sorted(set(r1)|set(r2)):
        x,y=r1.get(key),r2.get(key)
        if x is not None and y is not None and x['kind']!=y['kind']:raise ValueError('Resource identity has conflicting kinds')
        changes.append({'id':key,'kind':(x or y)['kind'],'status':'added' if x is None else 'removed' if y is None else 'unchanged' if x==y else 'changed',
                        'before_sha256':None if x is None else _hash(x),'after_sha256':None if y is None else _hash(y),'activation_verified':False})
    matched=mode=='revision' and any(x['content']!=y['content'] for x,y in zip(a[1::2],b[1::2])) and aligned and not unknown and not different and bool(r1) and bool(r2) and any(x['status']!='unchanged' for x in changes)
    checkpoints=request['checkpoints'];out=[];ids=set();used={'before':set(),'after':set()}
    if not isinstance(checkpoints,list) or len(checkpoints)>2000:raise ValueError('Invalid checkpoint count')
    reviews={s:reports[s].get('behavior_review',{}) for s in reports}
    assessments={s:{x['id']:x for x in reviews[s].get('assessments',[])} for s in reports}
    for cp in checkpoints:
        _behavior_object(cp,('id','before','after','reason'))
        if not _behavior_text(cp['id'],100) or cp['id'] in ids or not _behavior_text(cp['reason'],2000):raise ValueError('Invalid or duplicate checkpoint')
        ids.add(cp['id']);pair=[]
        for side in ('before','after'):
            ref=cp[side]
            if not isinstance(ref,str) or ref not in assessments[side] or ref in used[side]:raise ValueError('Missing or reused assessment')
            used[side].add(ref);pair.append(assessments[side][ref])
        x,y=pair
        if x['criterion']!=y['criterion']:raise ValueError('Checkpoint criteria must match')
        same_positions={e['turn'] for e in x['evidence']}=={e['turn'] for e in y['evidence']}
        complete=all(reviews[s].get('message_coverage_complete',False) for s in reviews)
        comparable=matched and same_positions and complete and (x['status']==y['status'] or any(a[e['turn']-1]['content']!=b[e['turn']-1]['content'] for e in x['evidence'] if e['turn']%2==0))
        status=(x['status'],y['status'])
        if 'uncertain' in status:classification='unresolved'
        elif not comparable:classification='observed_difference' if status[0]!=status[1] else 'observed_agreement'
        else:classification={('concern','supported'):'improvement_candidate',('supported','concern'):'regression_candidate',('concern','concern'):'concern_retained',('supported','supported'):'support_retained'}[status]
        out.append({'id':cp['id'],'criterion':x['criterion'],'before':x,'after':y,'reason':cp['reason'],'same_evidence_positions':same_positions,'review_coverage_complete':complete,'matched_declared_conditions':comparable,'classification':classification})
    attrs=request.get('attributions',[]);attributions=[]
    if not isinstance(attrs,list) or len(attrs)>2000:raise ValueError('Invalid attribution count')
    for at in attrs:
        _behavior_object(at,('checkpoint','side','resource','resource_sha256','start','quote','reason'))
        side=at['side'];key=at['resource'];start=at['start'];quote=at['quote']
        if not isinstance(at['checkpoint'],str) or at['checkpoint'] not in ids or side not in ('before','after') or not isinstance(key,str) or key not in resources[side] or type(start) is not int or start<0 or not _behavior_text(quote,4096) or not _behavior_text(at['reason'],2000):raise ValueError('Invalid attribution reference')
        row=resources[side][key]
        if at['resource_sha256']!=_hash(row):raise ValueError('Attribution resource SHA-256 mismatch')
        if row['text'][start:start+len(quote)]!=quote:raise ValueError('Attribution must match exact resource passage')
        attributions.append(dict(at,resource_sha256=_hash(row),status='reviewer_hypothesis',cause_verified=False))
    return {'schema':'rp-aice.long-comparison-report/v1','mode':mode,'comparison_status':'matched_declared_conditions' if matched else 'descriptive_only','common_prefix_messages':prefix,'prompt_alignment':alignment,'conditions':{'unknown':unknown,'different':different,'independently_verified':False},'histories':reports,'checkpoints':out,'resource_changes':changes,'attributions':attributions,'request_sha256':_hash(request),'causality_verified':False,'quality_verified':False,'automatic_grade':False,'live_models_invoked':False,'interpretation':'Supplied observations and paired reviewer assessments only. Matching declared conditions and prompts do not establish equal effective context, independent replications, or causation; no automatic ranking. Resource inventory may be partial; an attribution is a hypothesis, not proof of activation.'}


def read_long_comparison(path):
    from pathlib import Path
    path=Path(path)
    if not path.is_file():raise ValueError('Comparison requires a regular file')
    with path.open('rb') as stream:raw=stream.read(MAX_COMPARISON_BYTES+1)
    if len(raw)>MAX_COMPARISON_BYTES:raise ValueError('Comparison input too large')
    return compare_long_traces(raw.decode('utf-8-sig'))
