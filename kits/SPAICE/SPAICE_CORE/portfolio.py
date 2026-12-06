"""Audit explicitly independent Saucepan editor plans. No cross-playbook runtime."""
from .dependencies import analyze_plan


def audit_portfolio(request):
    if not isinstance(request,dict) or set(request)!={'playbooks'} or not isinstance(request['playbooks'],list) or not 1<=len(request['playbooks'])<=100:
        raise ValueError('Expected 1–100 specialized Playbook plans (local guard)')
    findings=[];books=[];ids=set();owners={}
    def add(code,book,message,severity='blocking'):
        findings.append(dict(code=code,playbook=book,message=message,severity=severity))
    for row in request['playbooks']:
        if not isinstance(row,dict) or set(row)!={'id','purpose','state_ownership','requires_playbooks','plan'}:
            raise ValueError('Expected id, purpose, state_ownership, requires_playbooks and plan')
        key=row['id'];purpose=row['purpose'];ownership=row['state_ownership'];deps=row['requires_playbooks']
        if not isinstance(key,str) or not key.strip() or not isinstance(purpose,str) or not purpose.strip():raise ValueError('Nonblank id and purpose required')
        if key in ids:add('DUPLICATE_PLAYBOOK',key,'Duplicate local Playbook identity')
        ids.add(key)
        if not isinstance(deps,list) or any(not isinstance(d,str) or not d.strip() for d in deps):raise ValueError('Invalid requires_playbooks')
        if deps:add('CROSS_PLAYBOOK_DEPENDENCY',key,'Direct dependencies are not supported: '+', '.join(deps))
        if not isinstance(ownership,dict) or any(not isinstance(v,str) or not v.strip() or v!=v.strip() for v in ownership.values()):raise ValueError('Expected variable-to-semantic-fact mapping')
        a=analyze_plan(row['plan']);books.append({'id':key,'purpose':purpose,'state_ownership':ownership,'audit':a})
        if not a['ready']:
            add('INVALID_LOCAL_PLAN',key,'Local editor plan does not pass its own audit');continue
        if set(ownership)!=set(a['variables']):add('OWNERSHIP_COVERAGE',key,'Declare a semantic fact for every local variable, and no external variables')
        for var,fact in ownership.items():
            if fact in owners:add('DUPLICATE_FACT_OWNER',key,f'{fact} already owned by {owners[fact]}')
            else:owners[fact]=key+'/'+var
        for f in a.get('code_findings',[]):
            if f['code']=='UNKNOWN_STATE':add('UNRESOLVED_CODE_STATE',key,f['message'],'warning')
    return {'schema':'spaice.playbook-portfolio/v1','ready':not any(f['severity']=='blocking' for f in findings),'native_verified':False,'playbooks':books,'findings':findings,'scope':'Independent local editor plans; declared fact ownership and dependencies only. No shared state, function calls, synchronization, scheduling or co-execution verified. Review implicit semantic coupling and native behavior.'}
