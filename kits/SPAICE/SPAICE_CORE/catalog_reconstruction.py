"""Explicit, version-bound provisional group resolutions; no canonical mutation."""
import copy,json
from pathlib import Path
from .catalog_engine import Catalog
from .catalog_modules import select_modules
from .game_save import exact,digest
ROOT=Path(__file__).resolve().parents[1]

def apply_groups(spec,policy):
    base=Catalog(spec);exact(policy,('base_hash','status','entries'))
    if 'module_profile' in spec['source'] or 'group_resolution' in spec['source']:raise ValueError('Resolve groups before module selection; never override compiled gates')
    if policy['base_hash']!=base.hash or policy['status']!='provisional':raise ValueError('Expected matching provisional group policy')
    if not isinstance(policy['entries'],list) or not policy['entries']:raise ValueError('Expected group decisions')
    out=copy.deepcopy(spec);byid={e['id']:e for e in out['items']};seen=set()
    for row in policy['entries']:
        exact(row,('id','groups','rationale'));i=row['id']
        if type(i) is not int or i not in byid or i in seen or not byid[i]['review_required']:raise ValueError('Only unresolved catalog options may be reviewed')
        seen.add(i);e=byid[i]
        if e['groups'] or not isinstance(row['rationale'],str) or not row['rationale'].strip() or not isinstance(row['groups'],list) or not row['groups']:raise ValueError('Missing explicit group evidence')
        assigned=set()
        for g in row['groups']:
            exact(g,('ids','min'));ids=g['ids']
            if not isinstance(ids,list) or not ids or any(type(j) is not int or j==i or j not in byid or byid[j]['sector']!=e['sector'] for j in ids) or len(set(ids))!=len(ids) or assigned.intersection(ids):raise ValueError('Invalid or overlapping same-sector group members')
            if type(g['min']) is not int or not 1<=g['min']<=len(ids):raise ValueError('Invalid threshold')
            assigned.update(ids)
        e['groups']=copy.deepcopy(row['groups']);e['review_required']=False
    out['source']['group_resolution']={'status':'provisional','base_hash':base.hash,'policy_hash':digest(policy)}
    c=Catalog(out)
    if seen.intersection(c.review()['unreachable_ids']):raise ValueError('Provisional resolution does not unlock reviewed options')
    return out
