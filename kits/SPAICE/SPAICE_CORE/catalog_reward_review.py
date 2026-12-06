"""Reviewed reward categories and opt-in provisional field equipment policy."""
from .catalog_engine import Catalog
from .game_save import exact
from .breaker_equipment import policy_for

def validate_rewards(spec,document):
    c=Catalog(spec);exact(document,('base_hash','status','rewards'))
    if document['base_hash']!=c.hash or document['status']!='provisional':raise ValueError('Expected matching reward review')
    result={};seen=set();expected={i for i,e in c.items.items() if e['kind']=='reward'}
    if not isinstance(document['rewards'],list):raise ValueError('Missing reward review')
    for entry in document['rewards']:
        exact(entry,('id','name','class','rationale','equipment'));i=entry['id']
        if type(i) is not int or i not in expected or i in seen or entry['name']!=c.items[i]['name'] or not isinstance(entry['rationale'],str) or not entry['rationale'].strip():raise ValueError('Invalid reward review')
        seen.add(i)
        if entry['class']=='protective':
            p=entry['equipment'];exact(p,('protection','durability','repair_supply'));policy_for(c,{str(i):p});result[str(i)]=dict(p)
        elif entry['class'] not in ('tool','consumable','boon','companion','specialty') or entry['equipment'] is not None:raise ValueError('Invalid deferred reward')
    if seen!=expected:raise ValueError('Incomplete reward review')
    return result
