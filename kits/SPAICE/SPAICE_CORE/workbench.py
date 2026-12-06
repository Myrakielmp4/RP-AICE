"""Source-bound editorial profiles, revision register and local release checklist.
No content writes, remote actions, semantic certification or untrusted code execution.
"""
from collections import Counter, defaultdict
from copy import deepcopy
import re
from .maintenance import audit_set, digest, resource_kind, semantic_request
from .native import is_uuid
from . import __version__
from opening_similarity import compare_openings

CHECKS={
 'companion':('canon','character_voice','player_agency','openers','public_presentation','classification','avatar_rights_and_visual_review','actual_editor_preview'),
 'lorebook':('canon','chapter_autonomy','retrieval_relevance','classification','actual_editor_preview'),
 'playbook':('canon','state_ownership','runtime_behavior','rule_cost','chapter_gates','actual_editor_preview'),
 'playbook_definition':('canon','state_ownership','runtime_behavior','rule_cost','chapter_gates','actual_editor_preview'),
 'collection':('resource_membership','public_presentation','classification','actual_editor_preview'),
 'post':('public_presentation','accuracy','actual_editor_preview'),
 'prompt':('intent','instruction_conflicts','player_agency','public_presentation','actual_editor_preview'),
}

def profile(source):
    if not isinstance(source,dict):raise ValueError('Expected source resource object')
    k=resource_kind(source)
    if k not in CHECKS:raise ValueError('Unsupported resource kind')
    audit=audit_set({'resources':{'source':source}})
    if k=='playbook_definition':
        texts=semantic_request({'name':'Definition','definition':source})['fields'];texts.pop('name',None)
    else:texts=semantic_request(source)['fields']
    fields={};groups=defaultdict(list)
    for path,value in texts.items():
        if k=='companion':
            role='runtime' if path in ('card','example_dialogue','advanced_prompt','formatting_instructions') else 'opening' if path.startswith('starting_scenarios[') else 'public'
        elif k=='lorebook':role='knowledge' if path.startswith('content[') else 'public'
        elif k in ('playbook','playbook_definition'):role='runtime' if path.startswith('definition.') else 'public'
        else:role='runtime' if k=='prompt' and path=='prompt' else 'public'
        fields[path]={'role':role,'characters':len(value),'utf8_bytes':len(value.encode('utf-8')),'words':len(re.findall(r'\S+',value)),'lines':len(value.splitlines()),'sha256':digest(value)}
        normalized=value.replace('\r\n','\n').replace('\r','\n').strip()
        if normalized:groups[digest(normalized)].append(path)
    totals={r:{'characters':sum(f['characters'] for f in fields.values() if f['role']==r),'utf8_bytes':sum(f['utf8_bytes'] for f in fields.values() if f['role']==r)} for r in sorted({f['role'] for f in fields.values()})}
    result={'kind':k,'source_sha256':digest(source),'fields':fields,'totals_by_role':totals,'exact_duplicates':[p for p in groups.values() if len(p)>1], 'delivery':'manual_editor' if k in ('collection','post','prompt') else 'native_candidate','structure_ok':audit['structure_ok'],'structural_ready':audit['structure_ok'],'findings':audit['findings'],'manual_reviews':list(CHECKS[k]),'semantic_verified':False,'native_verified':False,'scope':'Authored text metrics, not token counts. Duplicate text is a review cue, not an automatic deletion.'}
    if k=='companion':
        rows=source.get('starting_scenarios');valid=isinstance(rows,list)
        supplied=[]
        if valid:
            for i,row in enumerate(rows):
                if isinstance(row,dict) and isinstance(row.get('message'),str):supplied.append((f'starting_scenarios[{i}].message','scenario',row['message']))
                else:valid=False
        result['opening_matrix']=compare_openings(supplied,complete=valid)
    return result

POLICY='spaice.workbench/v1' 
def _input(request):
    if not isinstance(request,dict):raise ValueError('Expected workbench request')
    resources=request.get('resources');closed=request.get('closed_set',False)
    if not isinstance(resources,dict) or not resources or type(closed) is not bool:raise ValueError('Expected nonempty resources and boolean closed_set')
    if any(not isinstance(k,str) or not k.strip() or not isinstance(v,dict) for k,v in resources.items()):raise ValueError('Expected stable resource keys and objects')
    audit=audit_set({'resources':dict(sorted(resources.items())),'closed_set':closed})
    inventory={k:{'sha256':digest(d),'kind':resource_kind(d),'object_id':d['id'].lower() if is_uuid(d.get('id')) else None} for k,d in sorted(resources.items())}
    # Deterministic even if input key ordering changes. Multiplicity is retained.
    findings=sorted(audit['findings'],key=lambda f:tuple(f.get(x,'') for x in ('resource','rule','location','severity','message')))
    return inventory,closed,audit,findings

def _ledger(raw,expected):
    if raw is None:
        if expected is not None:raise ValueError('Unexpected predecessor hash')
        return [],None
    if not isinstance(raw,dict) or raw.get('schema')!=POLICY or not isinstance(raw.get('revisions'),list) or not raw['revisions']:raise ValueError('Invalid revision ledger')
    prev=None
    for i,r in enumerate(raw['revisions'],1):
        if not isinstance(r,dict) or r.get('number')!=i or r.get('previous_sha256')!=prev or not isinstance(r.get('resources'),dict) or not isinstance(r.get('findings'),list):raise ValueError('Invalid revision chain')
        prev=digest({k:v for k,v in r.items() if k!='sha256'})
        if r.get('sha256')!=prev:raise ValueError('Revision checksum mismatch')
    if expected!=prev:raise ValueError('Stale ledger head; use current revision')
    return deepcopy(raw['revisions']),prev

def _difference(a,b):
    # Compare full finding, including resource identity; no deduplication.
    counts=Counter(digest(f) for f in b);out=[]
    for f in a:
        key=digest(f)
        if counts[key]:counts[key]-=1
        else:out.append(f)
    return out

def snapshot(request):
    inventory,closed,audit,findings=_input(request)
    revisions,prev=_ledger(request.get('ledger'),request.get('previous_sha256'))
    old=revisions[-1]['resources'] if revisions else {};oldfind=revisions[-1]['findings'] if revisions else []
    removed=sorted(old.keys()-inventory.keys());remove=request.get('remove',[])
    if not isinstance(remove,list) or any(not isinstance(k,str) for k in remove) or sorted(remove)!=removed:raise ValueError('Explicit remove list must match absent resource keys')
    shared=old.keys()&inventory.keys()
    historical={key:v for revision in revisions for key,v in revision['resources'].items()}
    for key in historical.keys()&inventory.keys():
        if historical[key]['kind']!=inventory[key]['kind'] or historical[key]['object_id']!=inventory[key]['object_id']:raise ValueError('Resource identity changed: '+key+'; use a new key and explicit removal')
    comparable=not revisions or (revisions[-1].get('audit_version')==__version__ and revisions[-1].get('closed_set')==closed)
    revision={'number':len(revisions)+1,'previous_sha256':prev,'audit_version':__version__,'closed_set':closed,'resources':inventory,'findings':findings,'structure_ok':audit['structure_ok']}
    revision['sha256']=digest(revision);revisions.append(revision)
    return {'ledger':{'schema':POLICY,'revisions':revisions},'head_sha256':revision['sha256'],'added':sorted(inventory.keys()-old.keys()),'removed':removed,'changed':sorted(k for k in shared if inventory[k]['sha256']!=old[k]['sha256']),'unchanged':sorted(k for k in shared if inventory[k]['sha256']==old[k]['sha256']),'comparable_findings':comparable,'new_findings':_difference(findings,oldfind) if comparable else None,'resolved_findings':_difference([f for f in oldfind if f['resource'] in shared],findings) if comparable else None,'removed_resource_findings':[f for f in oldfind if f['resource'] in removed],'structure_ok':audit['structure_ok'],'native_verified':False,'scope':'Append-only local register, hashes are integrity checks, not signatures. No actual deletion or historical source backup. Revisions with changed audit version or closure are not comparable.'}

def release_check(request):
    inventory,closed,audit,findings=_input(request)
    mode=request.get('mode','draft')
    if mode not in ('draft','publish'):raise ValueError('Expected draft or publish mode')
    required={k:list(CHECKS.get(v['kind'],('identify_resource',))) for k,v in inventory.items()}
    review_hash=digest({'policy':POLICY,'audit_version':__version__,'resources':inventory,'closed_set':closed,'findings':findings,'required_reviews':required})
    blockers=[{'resource':f['resource'],'rule':f['rule'],'message':f['message']} for f in findings if f['severity']=='blocking']
    if mode=='publish':
        if not closed:blockers.append({'rule':'OPEN_SET','message':'Declare complete local dependency set; no remote discovery performed'})
        if request.get('review_snapshot_sha256')!=review_hash:blockers.append({'rule':'STALE_REVIEW','message':'Review exact current resource set and findings'})
        approvals=request.get('approvals',{})
        if not isinstance(approvals,dict):raise ValueError('Expected approval object')
        if approvals.keys()-inventory.keys():blockers.append({'rule':'UNKNOWN_APPROVAL','message':'Approval references absent resource'})
        for key,checks in required.items():
            a=approvals.get(key,{});a=a if isinstance(a,dict) else {};c=a.get('checks',{});c=c if isinstance(c,dict) else {}
            if a.get('sha256')!=inventory[key]['sha256'] or any(c.get(x) is not True for x in checks):blockers.append({'resource':key,'rule':'REVIEW_REQUIRED','message':'Explicit revision-bound checklist required'})
    return {'ready':not blockers,'mode':mode,'review_snapshot_sha256':review_hash,'required_reviews':required,'resources':inventory,'findings':findings,'blockers':blockers,'native_verified':False,'semantic_verified':False,'scope':'Local release gate only. Reviewer declarations are not proof of visual review, rights, native import, runtime, moderation or remote readiness. No publication performed.'}
