import copy
from .game_save import exact,restore

def transfer(r):
    exact(r,('profile','save','source','target'))
    if r['source'] not in ('janitor','saucepan') or r['target'] not in ('janitor','saucepan') or r['source']==r['target']:raise ValueError('Expected distinct supported platforms')
    out=restore({'profile':r['profile'],'save':r['save']})
    if r['target']=='saucepan' and any(len(f)>15 for f in r['profile']['domains'].values()):raise ValueError('Target domain exceeds reported 15-variable Playbook budget; redesign required')
    return {**out,'save':copy.deepcopy(r['save']),'source':r['source'],'target':r['target'],'scope':'Identical logical profile only; no inferred conversion of game rules or engine state. Install matching owner adapters and verify each domain.'}
