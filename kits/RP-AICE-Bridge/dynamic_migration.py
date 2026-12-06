"""Source-bound expected-state comparison for the four primary simulation plans.
No native transpilation or observation assertions. Exact identifiers, no guesses.
"""
from advanced_state import digest,fields
from dynamic_state import simulate
TARGETS={'JAICE','SPAICE','VFAICE','STAICE'}

def _pointer(x): return str(x).replace('~','~0').replace('/','~1')
def _diff(a,b,path='',out=None):
    if out is None: out=[]
    def add(p,kind):
        if len(out)>=10000: raise ValueError('Difference limit; review smaller plan')
        out.append(dict(path=p,kind=kind))
    if type(a) is not type(b): add(path,'type')
    elif isinstance(a,dict):
        for k in sorted(a.keys()|b.keys()):
            child=path+'/'+_pointer(k)
            if k not in a: add(child,'added')
            elif k not in b: add(child,'removed')
            else: _diff(a[k],b[k],child,out)
    elif isinstance(a,list):
        # Ordered sequences carry execution meaning; review the entire changed list.
        if a!=b: add(path,'ordered_sequence')
    elif a!=b: add(path,'value')
    return out

def review(source,destination,source_tool,destination_tool,acceptance=None):
    if source_tool not in TARGETS or destination_tool not in TARGETS or source_tool==destination_tool: raise ValueError('Use distinct primary tools')
    a=simulate(source); b=simulate(destination)
    if source['scope']!=destination['scope']: raise ValueError('Mismatched world/branch/actor/epoch')
    sha=digest(source); dest_sha=digest(destination); differences=_diff(source,destination)
    paths={d['path'] for d in differences}; accepted={}
    if acceptance is not None:
        fields(acceptance,'source_sha256 destination_sha256 accepted')
        if acceptance['source_sha256']!=sha or acceptance['destination_sha256']!=dest_sha: raise ValueError('Stale acceptance')
        accepted=acceptance['accepted']
        if type(accepted) is not dict or not set(accepted)<=paths or any(type(v) is not str or not v.strip() or len(v)>1000 for v in accepted.values()): raise ValueError('Invalid accepted differences')
    unresolved=sorted(paths-set(accepted))
    expected_match=(a['snapshot']==b['snapshot'] and a['events']==b['events'])
    return dict(schema='rp-aice.dynamic-migration/v1',source_sha256=sha,destination_sha256=dest_sha,source_tool=source_tool,destination_tool=destination_tool,differences=differences,accepted=sorted(accepted),unresolved=unresolved,expected_match=expected_match,status='BLOCKED' if unresolved else 'PROVISIONAL',native_verified=False,semantic_equivalence_certified=False,free_release_certified=False)
