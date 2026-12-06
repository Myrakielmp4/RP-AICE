"""Documented AI Dungeon Story Card JSON; conservative authoring subset."""
from copy import deepcopy
MAX_STORY_CARDS=5000
FIELDS={'keys','value','type','title','description','useForCharacterCreation'}
def validate_cards(cards):
    if not isinstance(cards,list) or not cards:raise ValueError('Nonempty Story Card array required; empty import would erase collection')
    if len(cards)>MAX_STORY_CARDS:raise ValueError(f'Story Card collection exceeds {MAX_STORY_CARDS}; preserve source and revise complete collection')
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
