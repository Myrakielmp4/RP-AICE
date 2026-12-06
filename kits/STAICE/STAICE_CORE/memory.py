"""Offline solo-chat evidence and review checkpoints; not a native restore API."""
import hashlib,json,copy,re
from .native import load_json

FORMAT='staice_checkpoint_v1'
HEX=re.compile(r'[0-9a-f]{64}\Z')
def _digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def parse_chat(raw):
    if not isinstance(raw,str): raise ValueError('Expected JSONL text')
    rows=[]
    for i,line in enumerate(raw.removeprefix('\ufeff').split('\n'),1):
        if not line.strip(): continue
        try: row=load_json(line)
        except ValueError: raise ValueError(f'Invalid JSON at line {i}') from None
        if not isinstance(row,dict): raise ValueError(f'Expected object at line {i}')
        rows.append(row)
    if not rows or 'mes' in rows[0] or not isinstance(rows[0].get('chat_metadata'),dict) or not all(isinstance(rows[0].get(k),str) for k in ('user_name','character_name')):
        raise ValueError('Expected supported solo chat JSONL header; other layouts not supported')
    return rows[0],rows[1:]

def _inspect(raw):
    header,rows=parse_chat(raw); findings=[]; hashes=[]
    for i,row in enumerate(rows):
        def err(reason): findings.append({'index':i,'reason':reason})
        if not isinstance(row.get('name'),str) or not isinstance(row.get('mes'),str) or type(row.get('is_user')) is not bool or type(row.get('is_system',False)) is not bool:
            err('invalid_message_shape');continue
        idx=row.get('swipe_id'); swipes=row.get('swipes')
        if 'swipes' in row or 'swipe_id' in row:
            if not isinstance(swipes,list) or not swipes or not all(isinstance(s,str) for s in swipes) or type(idx) is not int or not 0<=idx<len(swipes) or swipes[idx]!=row['mes']:
                err('ambiguous_selected_swipe');continue
        hashes.append(_digest([row['name'],row['is_user'],row.get('is_system',False),row['mes'],idx]))
    return {'valid':not findings,'messages':len(rows),'findings':findings},hashes,_digest([header['user_name'],header['character_name']])

def audit_chat(raw):
    """Report shape without returning raw text, names, or native metadata."""
    return _inspect(raw)[0]

def _identity(game,branch):
    if not all(isinstance(x,str) and x.strip() for x in (game,branch)): raise ValueError('Explicit nonempty game and branch identifiers required')

def _state(state):
    if not isinstance(state,dict): raise ValueError('State must be a JSON object')
    # Reject Python-only objects and non-string keys instead of silently coercing.
    def visit(x):
        if isinstance(x,dict):
            if not all(type(k) is str for k in x): raise ValueError('State object keys must be strings')
            for v in x.values(): visit(v)
        elif isinstance(x,list):
            for v in x: visit(v)
        elif type(x) not in (str,int,float,bool,type(None)): raise ValueError('State must contain JSON values only')
    visit(state); _digest(state)

def make_checkpoint(raw,*,game,branch,revision,state):
    _identity(game,branch);_state(state)
    if type(revision) is not int or revision<0: raise ValueError('Revision must be a nonnegative integer')
    report,hashes,actors=_inspect(raw)
    if not report['valid']: raise ValueError('Ambiguous or invalid chat messages; review audit-chat first')
    cp={'format':FORMAT,'game':game,'branch':branch,'revision':revision,'header_digest':actors,'message_digests':hashes,'state':copy.deepcopy(state)}
    cp['integrity']=_digest(cp);return cp

def check_checkpoint(cp,raw,*,game,branch):
    _identity(game,branch)
    fields={'format','game','branch','revision','header_digest','message_digests','state','integrity'}
    if not isinstance(cp,dict) or set(cp)!=fields or cp['format']!=FORMAT: raise ValueError('Unsupported checkpoint format')
    _identity(cp['game'],cp['branch']);_state(cp['state'])
    if type(cp['revision']) is not int or cp['revision']<0: raise ValueError('Invalid checkpoint revision')
    old=cp['message_digests']
    if not isinstance(old,list) or not all(isinstance(h,str) and HEX.fullmatch(h) for h in old+[cp['header_digest'],cp['integrity']]): raise ValueError('Invalid checkpoint digest')
    if _digest({k:v for k,v in cp.items() if k!='integrity'})!=cp['integrity']: raise ValueError('Checkpoint integrity mismatch')
    report,new,actors=_inspect(raw)
    if not report['valid']: raise ValueError('Ambiguous or invalid chat messages; review audit-chat first')
    common=0
    for a,b in zip(old,new):
        if a!=b:break
        common+=1
    if (game,branch,actors)!=(cp['game'],cp['branch'],cp['header_digest']): status='identity_mismatch'
    elif common<min(len(old),len(new)): status='diverged'
    elif len(old)>len(new): status='truncated'
    elif len(old)<len(new): status='extended'
    else: status='exact'
    return {'status':status,'common_messages':common,'saved_messages':len(old),'current_messages':len(new),'ready_for_review':status=='exact','native_restore':False,'native_metadata_checked':False}
