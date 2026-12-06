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


def context_inventory(card):
    """Measure stored portable V2 text, not the converted AICC prompt."""
    d=validate(card)['data']
    permanent={'name','description','personality','scenario','system_prompt','post_history_instructions'}
    metadata={'creator_notes','creator','character_version','tags'}
    def measure(value):
        return {'characters':len(value),'utf8_bytes':len(value.encode('utf-8'))}
    groups={k:{'characters':0,'utf8_bytes':0} for k in ('permanent_candidates','dialogue_examples','opening_variants','metadata')}
    total={'characters':0,'utf8_bytes':0}
    fields={}; exact={}; normalized={}; openings=[]
    for key in (*TEXT,'alternate_greetings','tags'):
        category=('permanent_candidates' if key in permanent else
                  'metadata' if key in metadata else
                  'dialogue_examples' if key=='mes_example' else 'opening_variants')
        raw=d[key]
        for index,value in (enumerate(raw) if isinstance(raw,list) else [(None,raw)]):
            path=key+('['+str(index)+']' if index is not None else '')
            size=measure(value)
            fields[path]={'group':category,**size}
            for unit,count in size.items():
                groups[category][unit]+=count
                total[unit]+=count
            if category=='opening_variants':
                openings.append({'field':path,**size})
            if value.strip():
                exact.setdefault(value,[]).append(path)
                normalized.setdefault(' '.join(value.split()).casefold(),[]).append((value,path))
    return {'scope':'stored bounded V2 text; not converted AICC or assembled prompt',
            'native_verified':False,'native_token_count':None,'native_context_limit':None,
            'selected_opening':None,'stored_text':total,'groups':groups,'fields':fields,
            'opening_variants':openings,
            'exact_duplicates':sorted(sorted(paths) for paths in exact.values() if len(paths)>1),
            'normalized_matches':sorted(sorted(path for _,path in rows) for rows in normalized.values()
                                        if len({value for value,_ in rows})>1)}
