"""Compile explicitly selected optional catalog modules into a standalone profile.

No runtime detection, cross-playbook access or automatic feature activation.
The unchanged original catalog is the authority; all output is a derived copy.
"""
import copy
from .catalog_engine import Catalog
from .game_save import exact, ident, digest


def select_modules(spec, gates, enabled=None):
    base = Catalog(spec)
    exact(gates, ('modules', 'requires'))
    def names(values):
        if not isinstance(values, list) or any(not isinstance(x, str) for x in values):
            raise ValueError('Expected module name list')
        for x in values: ident(x)
        if len(values) != len(set(values)) or len(values)>32:
            raise ValueError('Duplicate or excessive modules')
        return set(values)
    known = names(gates['modules'])
    selected = names([] if enabled is None else enabled)
    if not selected <= known: raise ValueError('Unknown selected module')
    if not isinstance(gates['requires'], dict): raise ValueError('Invalid gate map')
    direct=set(); canonical={}
    for key, required in gates['requires'].items():
        if not isinstance(key,str) or key not in {str(i) for i in base.ids}:
            raise ValueError('Unknown gated option ID')
        required = names(required)
        if not required or not required <= known: raise ValueError('Unknown or empty gate')
        canonical[key]=sorted(required)
        if not required <= selected: direct.add(int(key))
    # Never allow a gate to override a pre-existing review block.
    # Reachability closure respects alternative threshold groups. A dependent option
    # that cannot be activated under this profile is also blocked from reserve.
    reached=set()
    while True:
        new={i for i in base.ids if i not in reached and i not in direct and base.eligible(base.items[i],reached)}
        if not new: break
        reached |= new
    blocked=set(base.ids)-reached
    out=copy.deepcopy(spec)
    out['source']['module_profile']={'base_sha256':base.hash,'manifest_sha256':digest({'modules':sorted(known),'requires':canonical}),'enabled':sorted(selected)}
    for e in out['items']:
        if e['id'] in blocked: e['review_required']=True
    compiled=Catalog(out)
    return {'catalog':out,'catalog_hash':compiled.hash,'enabled':sorted(selected),'direct_blocked_ids':sorted(direct),'blocked_ids':sorted(blocked),'native_verified':False}
