"""Bounded CharacterVault V2 card and standalone book candidates, not a runtime contract."""
import json, math
from copy import deepcopy
from tavern_interchange import inspect_json, compare_readback, BOOK, ENTRY
TEXT=('name','description','personality','scenario','first_mes','mes_example','creator_notes','system_prompt','post_history_instructions','creator','character_version')
FIELDS=set(TEXT)|{'alternate_greetings','tags','extensions'}
OPTIONAL={'physical_description','character_book'}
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
    if not isinstance(d,dict) or not FIELDS<=set(d)<=FIELDS|OPTIONAL:raise ValueError('Unsupported or missing V2 fields; foreign metadata require separate review')
    for k in TEXT:
        if not isinstance(d[k],str):raise ValueError('Expected text: '+k)
        d[k].encode('utf-8')
    if not d['name'].strip() or not d['first_mes'].strip() or not (d['description'].strip() or d['personality'].strip()):raise ValueError('Name, first message and character core required by authoring profile')
    for k in ('alternate_greetings','tags'):
        if not isinstance(d[k],list) or any(not isinstance(x,str) or not x.strip() for x in d[k]):raise ValueError('Expected nonblank string array: '+k)
        for x in d[k]:x.encode('utf-8')
    if d['extensions']!={}:raise ValueError('Extensions not supported by this bounded card profile')
    if 'physical_description' in d:
        if not isinstance(d['physical_description'],str):raise ValueError('Expected physical_description text')
        d['physical_description'].encode('utf-8')
    if 'character_book' in d:build_lorebook(d['character_book'])
    return deepcopy(card)
def create(fields):
    if not isinstance(fields,dict) or set(fields)-(FIELDS|OPTIONAL):raise ValueError('Unexpected fields')
    d=dict.fromkeys(TEXT,'');d.update(alternate_greetings=[],tags=[],extensions={});d.update(deepcopy(fields));return validate({'spec':'chara_card_v2','spec_version':'2.0','data':d})


def _bytes(value):
    return json.dumps(value,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode('utf-8')

def build_lorebook(source):
    """Preserve a bare V2 book as documented for vault import; no conversion or runtime promise."""
    if not isinstance(source,dict) or set(source)-BOOK or not isinstance(source.get('entries'),list) or not source['entries']:
        raise ValueError('Expected nonempty bare V2 Character Book; review other formats separately')
    # Reuse the existing preflight; opaque extension payloads are data, not executable instructions.
    report=inspect_json(_bytes(source))
    if report['format']!='character-book-unspecified' or report['errors']:
        raise ValueError('Invalid bare Character Book: '+str(report['errors']))
    for k in ('scan_depth','token_budget'):
        if k in source and (type(source[k]) is not int or source[k]<0):
            raise ValueError('Expected nonnegative integer '+k)
    for row in source['entries']:
        if set(row)-ENTRY:
            raise ValueError('Unsupported entry field; retain source and review')
        if 'id' in row and type(row['id']) is not int:raise ValueError('Expected integer V2 entry id')
        if type(row['insertion_order']) is not int:raise ValueError('Expected integer insertion_order')
        for k in ('case_sensitive','selective','constant','use_regex'):
            if k in row and type(row[k]) is not bool:raise ValueError('Expected boolean '+k)
        if 'priority' in row and type(row['priority']) is not int:raise ValueError('Expected integer priority')
        for k in ('name','comment','position'):
            if k in row and not isinstance(row[k],str):raise ValueError('Expected text '+k)
    return deepcopy(source)

def book_inventory(book):
    b=build_lorebook(book);rows=b['entries']
    def volume(seq):
        bodies=[e['content'] for e in seq]
        return {'entries':len(bodies),'body_chars':sum(map(len,bodies)),'body_utf8_bytes':sum(len(v.encode('utf-8')) for v in bodies)}
    return {'entries':len(rows),'disabled':sum(not e['enabled'] for e in rows),
            'stored':volume(rows),'enabled_constant':volume(e for e in rows if e['enabled'] and e.get('constant',False)),
            'enabled_conditional':volume(e for e in rows if e['enabled'] and not e.get('constant',False)),
            'disabled_volume':volume(e for e in rows if not e['enabled']),
            'native_verified':False,'scope':'Original entry body sizes, not prompt tokens or runtime activation'}

def review_link(request):
    """Review supplied same-format snapshots, without changing either resource."""
    if not isinstance(request,dict) or set(request)!={'library_book','card'}:
        raise ValueError('Expected library_book and card')
    library=build_lorebook(request['library_book']);card=validate(request['card'])
    local=card['data'].get('character_book')
    changes=compare_readback(_bytes(library),_bytes(local))['changes'] if local is not None else [{'path':'','kind':'removed'}]
    same=local is not None and not changes
    return {'same_book':same,'review_required':not same,'library_book':library,'card_book':local,
            'changes':changes,'native_verified':False,'link_exported':False,
            'scope':'Exact supplied V2 book data comparison; no native link or semantic proof.',
            'review_actions':['Snapshot both resources before copying or replacing.',
                              'Review all divergent entries and settings, including other linked characters.',
                              'Choose retain, detach, merge or replace explicitly in the actual vault.',
                              'Verify exported embedded content; the link itself is not portable.']}
