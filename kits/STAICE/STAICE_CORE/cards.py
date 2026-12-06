"""Conservative V2/V3 conversion. No assets are fetched or code executed."""
import copy,re
from .native import inspect
from .worldinfo import _regex
V3_FIELDS=('assets','nickname','creator_notes_multilingual','source','group_only_greetings','creation_date','modification_date')

def card_v3(fields):
    if not isinstance(fields,dict):raise ValueError('Expected fields object')
    from .native import CARD_STRINGS
    d={k:'' for k in CARD_STRINGS};d.update(alternate_greetings=[],tags=[],extensions={},group_only_greetings=[]);d.update(copy.deepcopy(fields))
    obj={'spec':'chara_card_v3','spec_version':'3.0','data':d}
    if not inspect(obj)['valid']:raise ValueError(inspect(obj)['findings'])
    return obj

def convert(obj,target,allow_loss=False):
    report=inspect(obj)
    if not report['valid'] or report['kind'] not in ('card-v2','card-v3') or target not in (2,3):raise ValueError('Expected valid V2/V3 card and target 2 or 3')
    out=copy.deepcopy(obj);d=out['data'];warnings=[]
    if report['kind']==f'card-v{target}':return {'card':out,'warnings':warnings}
    entries=d.get('character_book',{}).get('entries',[])
    if target==3:
        d.setdefault('group_only_greetings',[])
        if 'staice_v3_preserved' in d['extensions']:warnings.append('Prior downgrade metadata is retained but not automatically restored; reconcile with original V3 source.')
        for e in entries:
            if 'use_regex' not in e:
                # Slash patterns can have platform-specific interpretation; do not infer regex semantics.
                if any(_regex(k) for k in e['keys']+e.get('secondary_keys',[])):
                    raise ValueError('Review regex-like V2 keys explicitly before V3 conversion')
                e['use_regex']=False
    else:
        preserved={k:d[k] for k in V3_FIELDS if k in d and d[k] not in ('',[],{},0)}
        special=[];unsafe_indices=set();used={e['id'] for e in entries if type(e.get('id')) is int};next_id=0
        for i,e in enumerate(entries):
            record={}
            if e.get('use_regex') or any(_regex(k) for k in e['keys']+e.get('secondary_keys',[])):
                record.update(use_regex=e['use_regex'],enabled=e['enabled'])
                unsafe_indices.add(i)
            if isinstance(e.get('id'),str):record['id']=e['id']
            if re.search(r'(?m)^\s*@@',e['content']):raise ValueError('V3 decorators need manual semantic adaptation; conversion refused')
            if record:special.append({'index':i,'fields':record})
        if preserved or special:
            if not allow_loss:raise ValueError('V3-specific data/behavior needs explicit --allow-loss or manual adaptation')
            if 'staice_v3_preserved' in d['extensions']:raise ValueError('Preservation namespace collision')
            d['extensions']['staice_v3_preserved']={'fields':preserved,'entries':special}
            warnings.append('V3-only data retained as inert metadata; V2 behavior is not equivalent. Review nickname, greetings, assets, regex/literal slash keys and IDs. Affected trigger entries are disabled.')
        for k in V3_FIELDS:d.pop(k,None)
        for i,e in enumerate(entries):
            e.pop('use_regex',None)
            if i in unsafe_indices:
                # Neither regex nor literal slash keys may change active matching silently.
                e['enabled']=False
            if isinstance(e.get('id'),str):
                while next_id in used:next_id+=1
                e['id']=next_id;used.add(next_id)
    out['spec']=f'chara_card_v{target}';out['spec_version']=f'{target}.0'
    if not inspect(out)['valid']:raise ValueError(inspect(out)['findings'])
    return {'card':out,'warnings':warnings}


def opening_matrix(obj):
    """Review native greetings without flattening group-only scope."""
    from opening_similarity import compare_openings
    report=inspect(obj)
    if not report['valid'] or report['kind'] not in ('card-v1','card-v2','card-v3'):
        raise ValueError('Expected valid native character card')
    d=obj['data'] if report['kind']!='card-v1' else obj
    rows=[('first_mes','ordinary',d['first_mes'])]
    for field,scope in [('alternate_greetings','ordinary')]+([('group_only_greetings','group_only')] if report['kind']=='card-v3' else []):
        values=d.get(field,[])
        if not isinstance(values,list) or any(not isinstance(v,str) for v in values):raise ValueError(f'{field}: expected string array')
        rows.extend((f'{field}[{i}]',scope,value) for i,value in enumerate(values))
    return compare_openings(rows)
