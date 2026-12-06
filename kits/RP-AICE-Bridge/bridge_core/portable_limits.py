"""Conservative local checks for wave 9 candidates, not native import simulation."""
import json

def units(text):
    return len(text.encode('utf-16-le')) // 2

def check_target(target, card):
    d=card['data']
    if target=='character_agent':
        from .agent_contract import validate_card
        return validate_card(card)
    if target=='airevival':
        if len(d['alternate_greetings'])>10:
            raise ValueError('AI Revival: at most 10 alternate greetings; preserve source and select explicitly; no truncation')
        if any(units(s)>4000 for s in [d['first_mes'],*d['alternate_greetings']]):
            raise ValueError('AI Revival: greeting exceeds 4000 UTF-16 units (conservative local check); no truncation')
        # Actual host prompt compilation, macro expansion and overhead are not known.
        keys=('name','description','personality','scenario','system_prompt','post_history_instructions','mes_example','creator_notes')
        if sum(units(d[k]) for k in keys)>30000:
            raise ValueError('AI Revival: source text exceeds 30000 UTF-16 units (local conservative budget, not native compiled prompt limit)')
    elif target=='chartale':
        if len(json.dumps(card,ensure_ascii=False,indent=2,allow_nan=False).encode('utf-8'))>16000000:
            raise ValueError('CharTale: serialized JSON exceeds 16000000 bytes; no truncation')
    elif target=='errata':
        if units(d['name'])>100:
            raise ValueError('Errata: source character name exceeds 100 UTF-16 units (fragment name budget)')
    return card
