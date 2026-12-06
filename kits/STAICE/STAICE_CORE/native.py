"""Conservative native format builder/audit; no execution or network."""
import copy, json, re, math
CARD_STRINGS = ('name','description','personality','scenario','first_mes','mes_example','creator_notes','system_prompt','post_history_instructions','creator','character_version')
BASE = CARD_STRINGS[:6]

def load_json(text):
    def pairs(items):
        out = {}
        for k,v in items:
            if k in out: raise ValueError(f'Duplicate JSON key: {k}')
            out[k]=v
        return out
    def invalid(x): raise ValueError(f'Invalid JSON constant: {x}')
    def finite_float(value):
        result = float(value)
        if not math.isfinite(result): raise ValueError("JSON number exceeds finite float range")
        return result
    return json.loads(text, object_pairs_hook=pairs, parse_constant=invalid, parse_float=finite_float)

def card(fields):
    if not isinstance(fields,dict): raise ValueError('Card fields must be an object')
    d={k:'' for k in CARD_STRINGS}; d.update(alternate_greetings=[],tags=[],extensions={})
    d.update(copy.deepcopy(fields)); result={'spec':'chara_card_v2','spec_version':'2.0','data':d}
    errors=[x for x in inspect(result)['findings'] if x['level']=='error']
    if errors: raise ValueError(errors)
    return result

def world(entries):
    if not isinstance(entries,list): raise ValueError('World entries must be an array')
    result={'entries':{}}
    for i,source in enumerate(entries):
        if not isinstance(source,dict): raise ValueError('World entry must be an object')
        e=dict(uid=i,key=[],keysecondary=[],comment='',content='',constant=False,selective=False,selectiveLogic=0,order=100,position=0,disable=False,addMemo=True,probability=100,useProbability=True,excludeRecursion=True,preventRecursion=True)
        e.update(copy.deepcopy(source)); uid=e['uid']
        if type(uid) is not int or uid<0 or str(uid) in result['entries']: raise ValueError('Invalid or duplicate UID')
        result['entries'][str(uid)]=e
    errors=[x for x in inspect(result)['findings'] if x['level']=='error']
    if errors: raise ValueError(errors)
    return result

def inspect(obj):
    findings=[]
    def add(level,path,message): findings.append(dict(level=level,path=path,message=message))
    def typ(d,k,t,p,required=True):
        if k not in d and not required: return False
        if k not in d or type(d[k]) is not t:
            add('error',p+'.'+k,f'Expected {t.__name__}');return False
        return True
    def strs(d,k,p,required=True):
        if typ(d,k,list,p,required) and any(not isinstance(x,str) for x in d[k]): add('error',p+'.'+k,'Expected string array')
    def integer(d,k,p,lo=None,hi=None,required=False):
        if typ(d,k,int,p,required):
            if (lo is not None and d[k]<lo) or (hi is not None and d[k]>hi): add('error',p+'.'+k,'Integer out of range')
    def entry(e,p,embedded=False,v3=False):
        if not isinstance(e,dict): add('error',p,'Expected object');return
        keys='keys' if embedded else 'key'; secondary='secondary_keys' if embedded else 'keysecondary'
        strs(e,keys,p);strs(e,secondary,p,False);typ(e,'content',str,p)
        for k in (('enabled','constant','selective') if embedded else ('disable','constant','selective','useProbability','excludeRecursion','preventRecursion')): typ(e,k,bool,p,k=='enabled' if embedded else False)
        integer(e,'insertion_order' if embedded else 'order',p,required=True)
        if embedded:
            typ(e,'extensions',dict,p)
            if v3: typ(e,'use_regex',bool,p)
            if 'position' in e and e['position'] not in ('before_char','after_char'): add('warning',p+'.position','Nonportable embedded position; verify extension mapping')
        else:
            from .worldinfo import check_fields
            for k,msg in check_fields(e):add('error',p+'.'+k,msg)
            integer(e,'uid',p,0,required=True);integer(e,'position',p,0,7,True);integer(e,'selectiveLogic',p,0,3);integer(e,'probability',p,0,100);integer(e,'depth',p,0);integer(e,'role',p,0,2)
            if e.get('position')==7 and not e.get('outletName'): add('warning',p,'Outlet needs a matching outlet name and prompt macro')
        active=e.get('enabled',True) if embedded else not e.get('disable',False)
        if active and not e.get('constant') and not e.get('vectorized') and not e.get(keys): add('warning',p,'No primary activation key; verify alternative activation')
        if active and e.get('selective') and not e.get(secondary): add('warning',p,'Selective activation has no secondary keys')
        if active and isinstance(e.get('content'),str) and not e['content'].strip(): add('warning',p,'Enabled empty content')
    def embedded_book(b,p,v3=False):
        if not isinstance(b,dict): add('error',p,'Expected object');return
        typ(b,'extensions',dict,p)
        for k in ('scan_depth','token_budget'):integer(b,k,p,0)
        typ(b,'recursive_scanning',bool,p,False)
        if typ(b,'entries',list,p):
            ids=set()
            for i,e in enumerate(b['entries']):
                path=f'{p}.entries[{i}]';entry(e,path,True,v3)
                if isinstance(e,dict) and 'id' in e:
                    if v3 and isinstance(e['id'],str):
                        if not e['id']: add('error',path+'.id','Empty ID')
                    else: integer(e,'id',path,0,required=True)
                    if type(e['id']) in (int,str):
                        if e['id'] in ids:add('error',path,'Duplicate embedded ID')
                        ids.add(e['id'])
    # Explicit specifications take precedence; unmarked overlapping signatures are ambiguous.
    def signatures(d):
        return sum(('findRegex' in d, 'qrList' in d, 'entries' in d,
                    'prompt_order' in d or 'openai_max_context' in d or 'openai_max_tokens' in d,
                    all(k in d for k in BASE)))
    kind='unknown'
    if not isinstance(obj,dict): add('error','$','Expected JSON object')
    elif obj.get('spec') in ('chara_card_v2','chara_card_v3'):
        v3=obj['spec']=='chara_card_v3'; kind='card-v3' if v3 else 'card-v2'
        version='3.0' if v3 else '2.0'
        if obj.get('spec_version')!=version: add('error','$.spec_version','Expected '+version)
        if typ(obj,'data',dict,'$'):
            d=obj['data'];p='$.data'
            for k in CARD_STRINGS:typ(d,k,str,p)
            for k in ('alternate_greetings','tags'):strs(d,k,p)
            typ(d,'extensions',dict,p)
            if 'character_book' in d:embedded_book(d['character_book'],p+'.character_book',v3)
            if v3:
                strs(d,'group_only_greetings',p);strs(d,'source',p,False)
                typ(d,'nickname',str,p,False)
                for k in ('creation_date','modification_date'):integer(d,k,p,0)
                if typ(d,'creator_notes_multilingual',dict,p,False):
                    for k,v in d['creator_notes_multilingual'].items():
                        if not re.fullmatch('[a-z]{2}',k) or not isinstance(v,str):add('error',p+'.creator_notes_multilingual','Expected two-letter language keys and string values')
                if typ(d,'assets',list,p,False):
                    for i,a in enumerate(d['assets']):
                        ap=f'{p}.assets[{i}]'
                        if not isinstance(a,dict):add('error',ap,'Expected asset object');continue
                        for k in ('type','uri','name','ext'):typ(a,k,str,ap)
                        if isinstance(a.get('uri'),str) and not a['uri'].startswith(('https://','http://','data:','embeded://','ccdefault:','__asset:')):add('warning',ap+'.uri','Nonstandard URI; not fetched')
            if isinstance(d.get('name'),str) and not d['name'].strip():add('error',p+'.name','Empty name')
            for k in BASE[1:]:
                if isinstance(d.get(k),str) and not d[k].strip():add('info',p+'.'+k,'Empty field; evaluate intent, not automatically a defect')
    elif 'spec' in obj or 'spec_version' in obj:
        add('error','$','Unsupported explicit specification; do not infer a legacy native format')
    elif signatures(obj)>1:
        add('error','$','Ambiguous native signatures; use a single native artifact')
    elif 'prompt_order' in obj or 'openai_max_context' in obj or 'openai_max_tokens' in obj:
        from .prompts import audit_preset
        kind='chat-preset'
        report=audit_preset(obj)
        for level,items in (('error',report['errors']),('warning',report['warnings'])):
            for f in items:
                findings.append(dict(level=level,path=f['path'],message=f['code'],code=f['code']))
    elif 'findRegex' in obj:
        from .regex_tools import audit_regex
        kind='regex'
        for f in audit_regex(obj)['findings']:
            add('error' if f['severity']=='blocking' else 'info' if f['severity']=='info' else 'warning', '$', f['message'])
    elif 'qrList' in obj:
        from .automation import audit_qr
        kind='quick-reply-v2'
        for f in audit_qr(obj)['findings']:
            add('error' if f['severity']=='blocking' else 'warning', '$', f['message'])
    elif 'entries' in obj:
        kind='world-info'
        if typ(obj,'entries',dict,'$'):
            for k,e in obj['entries'].items():
                p='$.entries.'+k;entry(e,p)
                if isinstance(e,dict) and type(e.get('uid')) is int and str(e['uid'])!=k:add('error',p,'Entry key differs from UID')
    elif all(k in obj for k in BASE):
        kind='card-v1'
        for k in BASE:typ(obj,k,str,'$')
        add('warning','$','Legacy card; explicit migration only')
    else:add('error','$','Unsupported or unrecognized shape')
    return dict(kind=kind,valid=not any(f['level']=='error' for f in findings),coverage='static subset; not runtime or semantic certification',findings=findings)

def migrate_v1(obj):
    if inspect(obj)['kind']!='card-v1' or not inspect(obj)['valid']:raise ValueError('Expected valid V1')
    # Preserve unrecognized source fields; do not silently flatten or discard.
    fields={k:copy.deepcopy(v) for k,v in obj.items() if k in CARD_STRINGS+('alternate_greetings','tags','extensions','character_book')}
    extra={k:copy.deepcopy(v) for k,v in obj.items() if k not in fields}
    if extra:
        ext=fields.setdefault('extensions',{})
        if not isinstance(ext,dict) or 'staice_v1_source_extra' in ext:raise ValueError('Extension collision')
        ext['staice_v1_source_extra']=extra
    return card(fields)
