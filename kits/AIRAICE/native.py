"""Bounded text-only Character Card V2 interchange, not a platform runtime contract."""
import json, math
from copy import deepcopy
from portable_limits import check_target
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
    return check_target('airevival',deepcopy(card))
def create(fields):
    if not isinstance(fields,dict) or set(fields)-FIELDS:raise ValueError('Unexpected fields')
    d=dict.fromkeys(TEXT,'');d.update(alternate_greetings=[],tags=[],extensions={});d.update(deepcopy(fields));return validate({'spec':'chara_card_v2','spec_version':'2.0','data':d})


# Published import guide checked 2026-12-06. UTF-16 is a conservative local
# reference, not a claim about the service's character-counting algorithm.
STORAGE_REFERENCE=140000
FREE_PREFIX_REFERENCE=4000
GREETING_REFERENCE=4000
MAX_ALTERNATES=10
COMPILED_SOURCE_FIELDS=('system_prompt','name','description','personality','scenario','mes_example','post_history_instructions')

def _volume(value):
    return {'body_chars':len(value),'body_utf8_bytes':len(value.encode('utf-8')),
            'utf16_units':len(value.encode('utf-16-le'))//2}

def _nonblank(value):
    return type(value) is str and bool(value.strip())

def _reference_prefix(value,limit):
    # Diagnostic only; a split surrogate is omitted rather than emitted.
    return value.encode('utf-16-le')[:limit*2].decode('utf-16-le',errors='ignore')

def plan_persona(source):
    """Review explicitly authored direct editor fields, never compile or truncate a card."""
    required={'name','system_message','greetings','essential_spans'}
    if type(source) is not dict or not required<=set(source)<=required|{'private_markers'}:
        raise ValueError('Expected direct persona fields and explicit essential_spans')
    name=source['name'];message=source['system_message'];greetings=source['greetings'];spans=source['essential_spans']
    if not _nonblank(name) or not _nonblank(message) or type(greetings) is not list or not greetings or not all(_nonblank(v) for v in greetings):
        raise ValueError('Name, full system message and independent greetings required')
    if type(spans) is not dict or not spans or not all(_nonblank(k) and _nonblank(v) for k,v in spans.items()):
        raise ValueError('Provide nonempty named essential literal spans')
    markers=source.get('private_markers',[])
    if type(markers) is not list or not all(_nonblank(v) for v in markers):
        raise ValueError('Expected explicit private marker strings')
    name.encode('utf-8')
    volume=_volume(message);opening_volumes=[_volume(v) for v in greetings]
    prefix=_reference_prefix(message,FREE_PREFIX_REFERENCE)
    status={k:('within_free_prefix' if v in prefix else 'outside_free_prefix' if v in message else 'absent') for k,v in spans.items()}
    storage_fit=volume['utf16_units']<=STORAGE_REFERENCE
    free_fit=volume['utf16_units']<=FREE_PREFIX_REFERENCE
    oversized=[i for i,v in enumerate(opening_volumes) if v['utf16_units']>GREETING_REFERENCE]
    greeting_fit=not oversized and len(greetings)-1<=MAX_ALTERNATES
    blockers=[]
    if not storage_fit:blockers.append('system_message_exceeds_storage_reference')
    if oversized:blockers.append('greeting_exceeds_reference')
    if len(greetings)-1>MAX_ALTERNATES:blockers.append('too_many_alternate_greetings')
    if 'absent' in status.values():blockers.append('essential_span_absent')
    free_blockers=list(blockers)
    if not free_fit:free_blockers.append('system_message_exceeds_free_reference')
    if 'outside_free_prefix' in status.values():free_blockers.append('essential_span_outside_free_prefix')
    surfaces={'name':name,'system_message':message,**{'greetings/'+str(i):v for i,v in enumerate(greetings)}}
    private_fields=[k for k,v in surfaces.items() if any(m.casefold() in v.casefold() for m in markers)]
    return {'editor_fields':{k:deepcopy(source[k]) for k in ('name','system_message','greetings')},
            'system_message_volume':volume,'greeting_inventory':opening_volumes,'oversize_greeting_indices':oversized,
            'storage_reference_fit':storage_fit,'free_reference_fit':free_fit,'greeting_reference_fit':greeting_fit,
            'reference_limits':{'storage':STORAGE_REFERENCE,'free_prefix':FREE_PREFIX_REFERENCE,'greeting':GREETING_REFERENCE,'alternates':MAX_ALTERNATES},
            'span_status':status,'delivery_blockers':blockers,'free_blockers':free_blockers,
            'private_marker_fields':private_fields,'publication_blocked_by_markers':bool(private_fields),
            'native_verified':False,'native_free_fit':None,'complete_prompt_budget':False,
            'scope':'Conservative UTF-16 diagnostic on supplied direct text; not native rendering, token budget or free entitlement. Exact spans do not establish semantic completeness.'}

def audit_import_card(card):
    """Inventory documented source roles without fabricating a compiled preview."""
    d=validate(card)['data'];greetings=[d['first_mes'],*d['alternate_greetings']]
    return {'compiled_source_fields':list(COMPILED_SOURCE_FIELDS),
            'source_compilation_inventory':{k:_volume(d[k]) for k in COMPILED_SOURCE_FIELDS},
            'greeting_inventory':[_volume(v) for v in greetings],
            'original_macro_fields':[k for k in COMPILED_SOURCE_FIELDS if '{{original}}' in d[k]],
            'post_history_relocated':bool(d['post_history_instructions'].strip()),
            'default_system_instruction_expected':not bool(d['system_prompt'].strip()),
            'provenance_fields':['creator','character_version','tags'],
            'creator_notes_require_review':bool(d['creator_notes'].strip()),
            'native_free_fit':None,'native_verified':False,'complete_prompt_budget':False,
            'scope':'Source fields only; actual compiled separators, default instruction, macro expansion, truncation and model allocation require native preview.'}
