"""Compare independent supplied checkpoints to one exact systemic plan; never certify native behavior."""
from advanced_state import digest, fields, integer, seq
from dynamic_migration import _diff
from systemic_state import simulate

def compare(plan,source,destination):
    sha=digest(plan); expected=simulate(plan); last=len(plan['events'])
    def index(o):
        fields(o,'plan_sha256 basis snapshots')
        if o['plan_sha256']!=sha or o['basis'] not in ('local_simulation','declared_native'): raise ValueError('Unbound observation')
        result={}
        for row in seq(o['snapshots'],64):
            fields(row,'prefix snapshot');i=integer(row['prefix'],0,last)
            if i in result or type(row['snapshot']) is not dict: raise ValueError('Invalid checkpoint observation')
            result[i]=row['snapshot']
        return result
    a=index(source);b=index(destination); cases=[]; matched=[]; blocked=False
    for i in sorted(a.keys()|b.keys()):
        s=expected['snapshot'] if i==last else simulate(dict(plan,events=plan['events'][:i]))['snapshot']
        da=_diff(s,a[i]) if i in a else None; db=_diff(s,b[i]) if i in b else None
        blocked=blocked or bool(da) or bool(db)
        if da==[] and db==[] and source['basis']==destination['basis']: matched.append(i)
        cases.append(dict(prefix=i,source_differences=da,destination_differences=db))
    return dict(plan_sha256=sha,source_sha256=digest(source),destination_sha256=digest(destination),cases=cases,matched_prefixes=matched,missing_source=sorted(b.keys()-a.keys()),missing_destination=sorted(a.keys()-b.keys()),status='BLOCKED' if blocked else 'PROVISIONAL',native_verified=False,free_release_certified=False)
