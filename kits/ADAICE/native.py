"""Documented AI Dungeon Story Card JSON; conservative authoring subset."""
from copy import deepcopy
MAX_STORY_CARDS=5000
FIELDS={'keys','value','type','title','description','useForCharacterCreation'}
def validate_cards(cards):
    if not isinstance(cards,list) or not cards:raise ValueError('Nonempty Story Card array required; empty import would erase collection')
    if len(cards)>MAX_STORY_CARDS:raise ValueError(f'Story Card limit: {MAX_STORY_CARDS} per Adventure/Scenario; got {len(cards)}. Preserve the source and review the complete collection before replacement.')
    seen=set()
    for i,c in enumerate(cards):
        if not isinstance(c,dict) or not {'keys','value'}<=c.keys() or set(c)-FIELDS:raise ValueError(f'Card {i}: unknown or missing field')
        for k,v in c.items():
            if k=='useForCharacterCreation':
                if type(v) is not bool:raise ValueError(f'Card {i}: expected Boolean')
            else:
                if not isinstance(v,str):raise ValueError(f'Card {i}: expected text: {k}')
                v.encode('utf-8')
        if not all(x.strip() for x in c['keys'].split(',')) or not c['value'].strip():raise ValueError(f'Card {i}: nonempty triggers and entry required')
        signature=(c['keys'],c['value'])
        if signature in seen:raise ValueError(f'Card {i}: duplicate would be purged on import')
        seen.add(signature)
    return deepcopy(cards)

import json, math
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

SCENARIO_FIELDS={'title','public_description','opening','ai_instructions','plot_essentials','authors_note','story_cards'}
def validate_scenario(d):
    if not isinstance(d,dict) or set(d)!=SCENARIO_FIELDS:raise ValueError('Expected exact local scenario authoring form')
    for k in SCENARIO_FIELDS-{'story_cards'}:
        if not isinstance(d[k],str):raise ValueError('Expected text: '+k)
        d[k].encode('utf-8')
    if not d['title'].strip() or not d['opening'].strip():raise ValueError('Title and opening required')
    if d['story_cards']!=[]:validate_cards(d['story_cards'])
    return deepcopy(d)
