"""Bounded text-only Character Card V2 interchange, not a platform runtime contract."""
import json, math
from copy import deepcopy
TEXT=('name','description','personality','scenario','first_mes','mes_example','creator_notes','system_prompt','post_history_instructions','creator','character_version')
FIELDS=set(TEXT)|{'alternate_greetings','tags','extensions'}
def strict_load(raw):
    def pairs(xs):
        d={}
        for k,v in xs:
            if k in d:raise ValueError('Duplicate key: '+k)
            d[k]=v
        return d
    def invalid(x):raise ValueError('Nonfinite JSON: '+x)
    def num(x):
        v=float(x)
        if not math.isfinite(v):raise ValueError('Nonfinite JSON number')
        return v
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=invalid,parse_float=num)
def validate(card):
    if not isinstance(card,dict) or set(card)!={'spec','spec_version','data'} or card['spec']!='chara_card_v2' or card['spec_version']!='2.0':raise ValueError('Expected exact V2 text-only envelope')
    d=card['data']
    if not isinstance(d,dict) or set(d)!=FIELDS:raise ValueError('Unsupported or missing V2 fields; embedded books and foreign metadata require separate review')
    for k in TEXT:
        if not isinstance(d[k],str):raise ValueError('Expected text: '+k)
        d[k].encode('utf-8')
    if not d['name'].strip() or not d['first_mes'].strip() or not (d['description'].strip() or d['personality'].strip()):raise ValueError('Name, first message and character core required by authoring profile')
    for k in ('alternate_greetings','tags'):
        if not isinstance(d[k],list) or any(not isinstance(x,str) or not x.strip() for x in d[k]):raise ValueError('Expected nonblank string array: '+k)
        for x in d[k]:x.encode('utf-8')
    if d['extensions']!={}:raise ValueError('Extensions not supported by this bounded profile')
    return deepcopy(card)
def create(fields):
    if not isinstance(fields,dict) or set(fields)-FIELDS:raise ValueError('Unexpected fields')
    d=dict.fromkeys(TEXT,'');d.update(alternate_greetings=[],tags=[],extensions={});d.update(deepcopy(fields));return validate({'spec':'chara_card_v2','spec_version':'2.0','data':d})


# Standalone import subset of ChatterUI's lorebookImportSchema, not embedded CCv2.
BOOK_DEFAULTS={'name':'New Lorebook','description':'','scan_depth':1,'token_budget':1024,'recursive_scanning':False}
ENTRY_DEFAULTS={'enabled':True,'insertion_order':100,'case_sensitive':True,'name':'New Entry','priority':100,'selective':False,'constant':False,'comment':'','secondary_keys':[]}
BOOK_FIELDS=set(BOOK_DEFAULTS)|{'entries'}
ENTRY_FIELDS=set(ENTRY_DEFAULTS)|{'keys','content'}

def _book_object(value,allowed,required,label):
    if not isinstance(value,dict) or not set(required)<=set(value)<=set(allowed):
        raise ValueError('Unsupported or missing '+label+' fields; preserve source and review conversion')

def _book_text(value,label,nonblank=False):
    if not isinstance(value,str) or (nonblank and not value.strip()):
        raise ValueError('Invalid text: '+label)
    value.encode('utf-8')

def _book_integer(value,label,nonnegative=False):
    if type(value) is not int or abs(value)>9007199254740991 or (nonnegative and value<0):
        raise ValueError('Invalid integer: '+label)

def build_lorebook(source):
    """Build a bounded standalone import candidate; no automatic enable/activation guarantee."""
    _book_object(source,BOOK_FIELDS,{'entries'},'lorebook')
    out=deepcopy(BOOK_DEFAULTS);out.update(deepcopy(source))
    _book_text(out['name'],'name',True);_book_text(out['description'],'description')
    for k in ('scan_depth','token_budget'):_book_integer(out[k],k,True)
    if type(out['recursive_scanning']) is not bool:raise ValueError('Invalid recursive_scanning')
    if not isinstance(out['entries'],list) or not out['entries']:raise ValueError('Expected nonempty ordered entries list')
    rows=[]
    for i,raw in enumerate(out['entries']):
        _book_object(raw,ENTRY_FIELDS,{'keys','content'},'entry '+str(i))
        e=deepcopy(ENTRY_DEFAULTS);e.update(raw)
        for k in ('enabled','case_sensitive','selective','constant'):
            if type(e[k]) is not bool:raise ValueError('Invalid boolean: '+k)
        for k in ('insertion_order','priority'):_book_integer(e[k],k)
        for k in ('name','content','comment'):_book_text(e[k],k,k!='comment')
        for k in ('keys','secondary_keys'):
            if not isinstance(e[k],list):raise ValueError('Expected key list: '+k)
            for key in e[k]:_book_text(key,k,True)
        if not e['constant'] and (not e['keys'] or (e['selective'] and not e['secondary_keys'])):
            raise ValueError('Conditional entry requires primary and, when selective, secondary keys')
        rows.append(e)
    out['entries']=rows
    return out

def _body_volume(rows):
    bodies=[e['content'] for e in rows]
    return {'entries':len(bodies),'body_chars':sum(len(v) for v in bodies),'body_utf8_bytes':sum(len(v.encode('utf-8')) for v in bodies)}

def audit_lorebook(source):
    b=build_lorebook(source);rows=b['entries']
    disabled=[i for i,e in enumerate(rows) if not e['enabled']]
    exact={};normalized={}
    for i,e in enumerate(rows):
        exact.setdefault(e['content'],[]).append(i)
        normalized.setdefault(' '.join(e['content'].split()).casefold(),[]).append(i)
    return {'valid':True,'native_verified':False,'import_activates_book':True,'disabled_import_review':disabled,
            'requires_post_import_review':True,'import_blockers':['disabled_entry_state_requires_manual_correction'] if disabled else [],
            'duplicate_body_groups':[v for v in exact.values() if len(v)>1],
            'normalized_body_groups':[v for v in normalized.values() if len({rows[i]['content'] for i in v})>1],
            'context_inventory':{'stored':_body_volume(rows),'disabled':_body_volume(e for e in rows if not e['enabled']),
              'enabled_constant':_body_volume(e for e in rows if e['enabled'] and e['constant']),
              'enabled_conditional':_body_volume(e for e in rows if e['enabled'] and not e['constant'])},
            'scope':'Declared source bodies, not native activation or measured tokens. Import schema enabled differs from database enable; manually check flags, active scope and native readback before chat.'}

def reconcile_lorebook(request):
    """Compare a candidate with a supplied complete database-shaped export; no native execution."""
    _book_object(request,{'expected','observed','expected_active'},{'expected','observed','expected_active'},'reconciliation')
    expected=build_lorebook(request['expected']);observed=deepcopy(request['observed'])
    _book_object(observed,BOOK_FIELDS|{'id','active'},BOOK_FIELDS|{'active'},'observed book')
    active=observed.pop('active')
    if type(active) is not bool or type(request['expected_active']) is not bool:raise ValueError('Explicit active booleans required')
    book_id=observed.pop('id',None)
    if book_id is not None:_book_integer(book_id,'book id',True)
    if not isinstance(observed['entries'],list):raise ValueError('Expected complete ordered entry list')
    fields=(ENTRY_FIELDS-{'enabled'})|{'enable'}
    seen=set()
    for e in observed['entries']:
        _book_object(e,fields|{'id','lorebook_id'},fields,'observed entry')
        if 'id' in e:
            uid=e.pop('id');_book_integer(uid,'entry id',True)
            if uid in seen:raise ValueError('Duplicate storage id')
            seen.add(uid)
        if 'lorebook_id' in e:
            owner=e.pop('lorebook_id');_book_integer(owner,'lorebook id',True)
            if book_id is not None and owner!=book_id:raise ValueError('Entry belongs to a different book')
        e['enabled']=e.pop('enable')
    # An empty observed list is evidence of missing entries, not a valid new authoring book.
    if observed['entries']:
        observed=build_lorebook(observed)
    else:
        checked=build_lorebook(dict(observed,entries=expected['entries']));checked['entries']=[];observed=checked
    a,b=expected['entries'],observed['entries']
    changes={str(i):sorted(k for k in ENTRY_FIELDS if x[k]!=y[k]) for i,(x,y) in enumerate(zip(a,b)) if x!=y}
    book_changes=sorted(k for k in BOOK_DEFAULTS if expected[k]!=observed[k])
    missing=list(range(len(b),len(a)));extra=list(range(len(a),len(b)))
    active_changed=active!=request['expected_active']
    return {'same':not (changes or book_changes or missing or extra or active_changed),'native_verified':False,
            'changed_entries':changes,'book_fields_changed':book_changes,'missing_positions':missing,'extra_positions':extra,
            'active_changed':active_changed,'observed_active':active,'scope':'Positional comparison of supplied complete records; database IDs are not portable identities. Check semantic equivalence, actual entry order, flags and context separately.'}
