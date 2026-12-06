"""Opt-in single-owner STscript checkpoint transitions, prepared from confirmed events.
No live calculation, automatic activation, compare-and-swap or native certification.
"""
from advanced_state import integer, digest
from dynamic_state import simulate
from STAICE_CORE.automation import build_qr

def _receipt(cp):
    return 'rpa.v1.'+str(cp['prefix'])+'.'+cp['baseline_sha256']+'.'+cp['journal_sha256']+'.'+cp['snapshot_sha256']

def receipt(plan,prefix):
    integer(prefix,0,len(plan['events']));return _receipt(simulate(plan)['checkpoints'][prefix])

def build(plan,*,public_only=False):
    if public_only is not True:raise ValueError('Explicit review of all public data and manual confirmed actions required')
    if len(plan['events'])>64:raise ValueError('Local limit: 64 journal rows')
    result=simulate(plan); cps=result['checkpoints'];key='rpa_confirmed_'+cps[0]['baseline_sha256'][:24]
    rows=[]; transitions=[]
    for i,(before,after,event) in enumerate(zip(cps,cps[1:],result['events']),1):
        a,b=_receipt(before),_receipt(after);status=event['status']
        cue=f'Confirmed prefix {i} {status} revision {event["revision"]} minute {event["minute"]}'
        script=f'/if left={key} right={a} rule=eq else={{: /echo Stale or missing receipt :}} {{: /setvar key={key} {b} | /echo {cue} :}}'
        rows.append(dict(label=f'Confirmed {i}',message=script,title='Manual confirmed journal transition; inspect owner and branch before execution'))
        transitions.append(dict(prefix=i,before=a,after=b,status=status,revision=event['revision'],snapshot_sha256=after['snapshot_sha256']))
    initial=_receipt(cps[0]);native=build_qr('RP-AICE confirmed '+cps[0]['baseline_sha256'][:12],rows)
    return dict(plan_sha256=digest(plan),key=key,initial_receipt=initial,initialize=f'/setvar key={key} {initial}',inspect=f'/getvar {key} | /echo {{{{pipe}}}}',transitions=transitions,native=native,native_verified=False,auto_commit=False,free_release_certified=False)
