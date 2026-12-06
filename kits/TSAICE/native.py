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
    return check_target('tavernstudio',deepcopy(card))
def create(fields):
    if not isinstance(fields,dict) or set(fields)-FIELDS:raise ValueError('Unexpected fields')
    d=dict.fromkeys(TEXT,'');d.update(alternate_greetings=[],tags=[],extensions={});d.update(deepcopy(fields));return validate({'spec':'chara_card_v2','spec_version':'2.0','data':d})
