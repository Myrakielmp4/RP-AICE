"""Reviewed, source-bound editorial ledger. No extraction model, retrieval or remote writes."""
import re
from copy import deepcopy
from .maintenance import digest

SCHEMA='spaice.memory/v1'
KINDS={'fact','claim','commitment','behavior','anchor','cluster'}
ID=re.compile(r'[A-Za-z0-9_.-]{1,80}\Z')

def key(x):return isinstance(x,str) and bool(ID.fullmatch(x))
def fail(message):raise ValueError(message)
def seq(x,label):
    if not isinstance(x,list):fail('Expected list: '+label)
    return x

def _log(rows):
    index={}
    for m in seq(rows,'log'):
        if not isinstance(m,dict) or not key(m.get('id')) or m['id'] in index or m.get('speaker') not in ('user','companion','ooc') or not isinstance(m.get('text'),str):fail('Invalid or duplicate message')
        index[m['id']]=m
    return index

def _entry(e,prior,retired,clustered,log,stored=False):
    if not isinstance(e,dict) or not key(e.get('id')) or e['id'] in prior:fail('Invalid or duplicate entry ID')
    i=e['id'];k=e.get('kind');t=e.get('text');a=e.get('audience');importance=e.get('importance')
    if not isinstance(k,str) or k not in KINDS or not isinstance(t,str) or not t.strip() or len(t.encode('utf-8'))>8000:fail('Invalid entry kind or text: '+i)
    if not isinstance(a,list) or not a or any(not key(x) for x in a) or len(set(a))!=len(a) or ('public' in a and len(a)!=1):fail('Invalid audience: '+i)
    if type(importance) is not int or not 1<=importance<=5:fail('Invalid importance: '+i)
    evidence=[]
    for ev in seq(e.get('evidence'),'evidence'):
        if not isinstance(ev,dict) or not key(ev.get('message_id')) or not isinstance(ev.get('quote'),str) or not ev['quote'].strip():fail('Invalid evidence: '+i)
        m=log.get(ev['message_id']);q=ev['quote']
        if stored:
            if ev.get('speaker') not in ('user','companion','ooc') or not isinstance(ev.get('message_hash'),str) or not re.fullmatch(r'[0-9a-f]{64}',ev['message_hash']):fail('Invalid archived evidence: '+i)
            if m is not None and (digest(m)!=ev['message_hash'] or q not in m['text'] or ev['speaker']!=m['speaker']):fail('Archived message revision mismatch: '+i)
            evidence.append(deepcopy(ev))
        else:
            if m is None or q not in m['text']:fail('Evidence not found in supplied log: '+i)
            evidence.append({'message_id':m['id'],'quote':q,'speaker':m['speaker'],'message_hash':digest(m)})
    if not evidence:fail('Evidence required: '+i)
    if len({(v['message_id'],v['quote']) for v in evidence})!=len(evidence):fail('Duplicate evidence: '+i)
    supersedes=seq(e.get('supersedes',[]),'supersedes');members=seq(e.get('members',[]),'members')
    for refs in (supersedes,members):
        if any(not key(x) or x not in prior or x in retired or x in clustered for x in refs) or len(set(refs))!=len(refs):fail('Invalid, inactive or duplicate reference: '+i)
        if any(set(prior[x]['audience'])!=set(a) for x in refs):fail('Audience must match linked entries: '+i)
    if k=='cluster':
        if supersedes or len(members)<2 or any(prior[x]['kind']!='behavior' for x in members):fail('Cluster requires at least two active behavior entries, never facts: '+i)
    elif members or any(prior[x]['kind']!=k for x in supersedes):fail('Correction must retain entry layer: '+i)
    # An active cluster is immutable; corrections to its members require an explicit editorial rebuild.
    if k=='cluster' and any(x in clustered for x in members):fail('Already clustered: '+i)
    clean={'id':i,'kind':k,'text':t,'audience':list(a),'importance':importance,'evidence':evidence,'supersedes':list(supersedes),'members':list(members)}
    if stored and e!=clean:fail('Unexpected archived fields: '+i)
    prior[i]=clean;retired.update(supersedes);clustered.update(members)
    return clean

def _ledger(ledger,log):
    if not isinstance(ledger,dict) or ledger.get('schema')!=SCHEMA or set(ledger)!={'schema','entries'}:fail('Invalid ledger schema')
    prior={};retired=set();clustered=set()
    for e in seq(ledger['entries'],'ledger.entries'):_entry(e,prior,retired,clustered,log,True)
    return prior,retired,clustered

def prepare(request):
    try:
        if not isinstance(request,dict):fail('Expected request object')
        log=_log(request.get('log'));ledger=request.get('ledger');prior,retired,clustered=_ledger(ledger,log)
        added=[]
        for e in seq(request.get('entries'),'entries'):added.append(_entry(e,prior,retired,clustered,log))
        if not added:fail('No proposed entries')
        out={'schema':SCHEMA,'entries':list(prior.values())}
        return {'ready':True,'plan_hash':digest({'log':request['log'],'ledger':ledger,'added':added}),'added_ids':[x['id'] for x in added],'candidate':out,'native_verified':False,'scope':'Evidence occurrence and revision checked; semantic truth, audience and interpretation require human/host review.'}
    except (ValueError,TypeError,UnicodeError) as e:return {'ready':False,'error':str(e),'native_verified':False}

def apply(request):
    p=prepare(request)
    if not p['ready']:return p
    if request.get('reviewed') is not True or request.get('plan_hash')!=p['plan_hash']:return {'ready':False,'error':'Explicit review and matching plan hash required','native_verified':False}
    return {'ready':True,'ledger':p['candidate'],'plan_hash':p['plan_hash'],'native_verified':False,'scope':'New local ledger; source unchanged; no native chat state changed.'}

def project(request):
    if not isinstance(request,dict) or not key(request.get('audience')):fail('Expected audience identifier')
    budget=request.get('budget_bytes',2000)
    if type(budget) is not int or not 1<=budget<=100000:fail('Invalid local byte budget')
    prior,retired,clustered=_ledger(request.get('ledger'),{})
    a=request['audience'];visible=[v for k,v in prior.items() if k not in retired|clustered and ('public' in v['audience'] or a in v['audience'])]
    visible.sort(key=lambda v:(v['kind'] not in ('fact','claim','commitment'),-v['importance']))
    selected=[];omitted=[];lines=[];chapters=[]
    for v in visible:
        line=f"[{v['kind'].upper()} {v['id']}] {v['text']}"
        if len('\n\n'.join(lines+[line]).encode('utf-8'))>budget:omitted.append(v['id']);continue
        selected.append(v['id']);lines.append(line);chapters.append({'title':f"Memory — {v['kind']} — {v['id']}",'text':line})
    return {'selected_ids':selected,'omitted_ids':omitted,'text':'\n\n'.join(lines),'bytes':len('\n\n'.join(lines).encode('utf-8')),'lorebook_draft':{'name':'Reviewed continuity — '+a,'content':chapters},'native_verified':False,'scope':'Local audience filter, not security or native retrieval. Omitted entries remain in ledger; attachment to model context can expose any included content. Review each chunk before attaching.'}
