"""Version-bound authoring policy. Rates are provisional balance, not source facts."""
from .catalog_engine import Catalog,integer
from .game_save import exact

def validate_balanced(spec,policy):
    c=Catalog(spec);exact(policy,('base_hash','status','classes'))
    if policy['base_hash']!=c.hash or policy['status']!='provisional':raise ValueError('Expected matching provisional catalog policy')
    classes=policy['classes'];rates={};names=set()
    if not isinstance(classes,list) or not classes:raise ValueError('Missing economy classes')
    for group in classes:
        exact(group,('name','ids','income','upkeep','rationale'))
        name,ids=group['name'],group['ids']
        if not isinstance(name,str) or not name or name in names or not isinstance(group['rationale'],str) or not group['rationale'].strip():raise ValueError('Invalid class description')
        names.add(name)
        if not isinstance(ids,list) or not ids or not all(type(i) is int and i in c.items for i in ids):raise ValueError('Invalid class IDs')
        if not all(integer(group[k],0,9999) for k in ('income','upkeep')):raise ValueError('Invalid class rates')
        for i in ids:
            key=str(i)
            if key in rates:raise ValueError('Overlapping economy classes')
            rates[key]={k:group[k] for k in ('income','upkeep')}
    if set(rates)!=set(map(str,c.ids)):raise ValueError('Incomplete economy coverage')
    return {'rates':rates}
