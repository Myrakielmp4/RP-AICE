"""RP-AICE portable checkpoint v1. Host-only standard library; no platform I/O."""
import copy, hashlib, json, re
SCHEMA='rp-aice.game-save/v1'
IDENT=re.compile(r'[a-z][a-z0-9_]{0,47}\Z')
LIMIT=2**31-1

def strict_read(text):
    def pairs(items):
        out={}
        for k,v in items:
            if k in out:raise ValueError('Duplicate JSON key: '+k)
            out[k]=v
        return out
    def bad(_):raise ValueError('Non-finite JSON')
    return json.loads(text,object_pairs_hook=pairs,parse_constant=bad)

def exact(obj,keys):
    if not isinstance(obj,dict) or set(obj)!=set(keys):raise ValueError('Expected keys: '+', '.join(sorted(keys)))

def ident(s):
    if not isinstance(s,str) or not IDENT.fullmatch(s):raise ValueError('Invalid identifier')
    return s

def textcheck(s,n):
    if not isinstance(s,str):raise ValueError('Expected text')
    try:b=s.encode('utf-8')
    except UnicodeError as e:raise ValueError('Invalid Unicode') from e
    if len(b)>n or '\x00' in s:raise ValueError('Text exceeds byte budget or contains NUL')
    return s

def digest(o):return hashlib.sha256(json.dumps(o,sort_keys=True,ensure_ascii=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def validate_profile(p):
    exact(p,('game','ruleset','domains'));ident(p['game']);ident(p['ruleset'])
    if not isinstance(p['domains'],dict) or not 1<=len(p['domains'])<=256:raise ValueError('Expected 1–256 domains (host guard, not platform cap)')
    for d,fields in p['domains'].items():
        ident(d)
        if not isinstance(fields,dict) or not 1<=len(fields)<=128:raise ValueError('Invalid domain field count')
        for k,s in fields.items():
            ident(k)
            if not isinstance(s,dict):raise ValueError('Invalid field spec')
            t=s.get('type')
            if t=='integer':
                exact(s,('type','min','max'))
                if type(s['min']) is not int or type(s['max']) is not int or not -LIMIT<=s['min']<=s['max']<=LIMIT:raise ValueError('Invalid integer bounds')
            elif t=='text':
                exact(s,('type','max_bytes'))
                if type(s['max_bytes']) is not int or not 1<=s['max_bytes']<=200:raise ValueError('Text field requires 1–200 UTF-8 bytes')
            elif t=='boolean':exact(s,('type',))
            else:raise ValueError('Unsupported field type')
    return p

def check_values(fields,values):
    exact(values,fields)
    for k,s in fields.items():
        v=values[k];t=s['type']
        if t=='integer' and (type(v) is not int or not s['min']<=v<=s['max']):raise ValueError('Integer invalid: '+k)
        if t=='boolean' and type(v) is not bool:raise ValueError('Boolean invalid: '+k)
        if t=='text':textcheck(v,s['max_bytes'])
    return values

def check_state(p,state):
    exact(state,p['domains'])
    for d,f in p['domains'].items():check_values(f,state[d])
    return state

def create(r):
    exact(r,('profile','state','slot','checkpoint'));p=validate_profile(r['profile']);ident(r['slot']);textcheck(r['checkpoint'],200)
    out={'schema':SCHEMA,'game':p['game'],'ruleset':p['ruleset'],'profile_sha256':digest(p),'slot':r['slot'],'checkpoint':r['checkpoint'],'state':copy.deepcopy(check_state(p,r['state']))}
    out['sha256']=digest(out);return out

def prefix(p,d):return '[rp-load|'+digest(p)+'|'+d+'|'

def encode(p,d,values):
    validate_profile(p);fields=p['domains'].get(d)
    if fields is None:raise ValueError('Unknown domain')
    check_values(fields,values);tokens=[]
    for k,s in sorted(fields.items()):
        v=values[k];t=s['type'];tokens.append(str(v) if t=='integer' else ('1' if v else '0') if t=='boolean' else v.encode().hex() or '-')
    return prefix(p,d)+'|'.join(tokens)+']'

def decode(p,d,message):
    try:
        validate_profile(p);fields=p['domains'][d];pre=prefix(p,d)
        if not isinstance(message,str) or not message.startswith(pre) or not message.endswith(']'):return None
        tokens=message[len(pre):-1].split('|');out={}
        if len(tokens)!=len(fields):return None
        for (k,s),v in zip(sorted(fields.items()),tokens):
            if s['type']=='integer':
                if not re.fullmatch(r'0|-?[1-9][0-9]{0,9}',v):return None
                out[k]=int(v)
            elif s['type']=='boolean':
                if v not in ('0','1'):return None
                out[k]=v=='1'
            else:
                if v=='-':out[k]='';continue
                if not re.fullmatch(r'(?:[0-9a-f]{2})+',v) or len(v)>2*s['max_bytes']:return None
                out[k]=bytes.fromhex(v).decode('utf-8')
        return check_values(fields,out)
    except (ValueError,KeyError,TypeError):return None

def restore(r):
    exact(r,('profile','save'));p=validate_profile(r['profile']);s=r['save']
    exact(s,('schema','game','ruleset','profile_sha256','slot','checkpoint','state','sha256'))
    if s['schema']!=SCHEMA or s['game']!=p['game'] or s['ruleset']!=p['ruleset'] or s['profile_sha256']!=digest(p):raise ValueError('Incompatible game/ruleset/profile')
    if s['sha256']!=digest({k:v for k,v in s.items() if k!='sha256'}):raise ValueError('Checkpoint checksum mismatch')
    ident(s['slot']);textcheck(s['checkpoint'],200);check_state(p,s['state'])
    return {'ready':True,'native_verified':False,'state':copy.deepcopy(s['state']),'commands':{d:encode(p,d,v) for d,v in sorted(s['state'].items())},'atomic_across_domains':False}
