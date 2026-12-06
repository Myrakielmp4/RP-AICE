"""Local resource-set audit, guarded backup edits and source-bound semantic review.
No remote writes, imports, code execution or automatic classification changes.
"""
import hashlib,json
from copy import deepcopy
from .native import finite_number,audit,kind,is_uuid
from .authoring import lint_chapter
from .publication import render_publication
from .review_metrics import DIMENSIONS,WEIGHTS,PENALTIES

def digest(source):
    return hashlib.sha256(json.dumps(source,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode('utf-8')).hexdigest()

def resource_kind(d):
    if isinstance(d,dict) and d.get('kind') in ('collection','post','prompt'):return d['kind']
    return kind(d)

def audit_set(request):
    if not isinstance(request,dict) or not isinstance(request.get('resources'),dict) or not request['resources']:raise ValueError('Expected nonempty named resources object')
    closed=request.get('closed_set',False)
    if type(closed) is not bool:raise ValueError('closed_set must be boolean')
    reports={};findings=[];objects={};books={};pending=[];resolved=0;missing=0
    def add(code,resource,location,message,severity='blocking'):
        findings.append(dict(rule=code,resource=resource,location=location,message=message,severity=severity))
    for name,d in request['resources'].items():
        if not isinstance(name,str) or not name.strip():raise ValueError('Resource keys must be nonblank strings')
        k=resource_kind(d)
        try:
            if isinstance(d,dict) and d.get('kind') in ('collection','post','prompt'):
                render_publication(d);r={'kind':k,'structure_ok':True,'findings':[],'native_verified':False,'delivery':'manual_editor'}
            else:r=audit(d)
        except (ValueError,TypeError,KeyError,AttributeError,RecursionError) as e:
            r={'kind':k,'structure_ok':False,'findings':[{'rule':'RESOURCE_INVALID','location':'$','message':str(e),'severity':'blocking'}],'native_verified':False}
        reports[name]={'sha256':digest(d),**r}
        for f in r['findings']:add(f.get('rule','RESOURCE_FINDING'),name,f.get('location','$'),f.get('message','Review required'),f.get('severity','warning'))
        if not isinstance(d,dict):continue
        ident=d.get('id')
        if is_uuid(ident) and k in ('companion','lorebook','playbook'):
            ident=ident.lower()
            if ident in objects:add('DUPLICATE_OBJECT_ID',name,'id','Also used by '+objects[ident])
            else:objects[ident]=name
            if k=='lorebook' and isinstance(d.get('content'),list):
                books.setdefault(ident,{x['id'].lower():x.get('title') for x in d['content'] if isinstance(x,dict) and is_uuid(x.get('id'))})
        if k=='lorebook' and isinstance(d.get('content'),list):
            for i,c in enumerate(d['content']):
                if isinstance(c,dict) and isinstance(c.get('text'),str):
                    for f in lint_chapter(c['text'])['findings']:add(f['rule'],name,f'content[{i}].text chunk {f["chunk"]}',f['message'],'warning')
        if k in ('playbook','playbook_definition'):
            root=d.get('definition',d)
            if not isinstance(root,dict):continue
            context=root.get('starting_context')
            context=context.get('lorebooks',[]) if isinstance(context,dict) else []
            refs={}
            if isinstance(context,list):
                for e in context:
                    if not isinstance(e,dict) or not is_uuid(e.get('lorebook_id')):continue
                    bid=e['lorebook_id'].lower();cs=e.get('chapters',[])
                    refs.setdefault(bid,set()).update(x['chapter_id'].lower() for x in cs if isinstance(x,dict) and is_uuid(x.get('chapter_id'))) if isinstance(cs,list) else None
            for e in d.get('lorebook_ids',[]) if isinstance(d.get('lorebook_ids'),list) else []:
                if is_uuid(e):refs.setdefault(e.lower(),set())
            for e in d.get('lorebooks',[]) if isinstance(d.get('lorebooks'),list) else []:
                if not isinstance(e,dict) or not is_uuid(e.get('id')):continue
                cs=e.get('chapters',[]);bid=e['id'].lower();refs.setdefault(bid,set())
                if isinstance(cs,list):refs[bid].update(x['id'].lower() for x in cs if isinstance(x,dict) and is_uuid(x.get('id')))
            pending.extend((name,bid,cs) for bid,cs in refs.items())
    for name,bid,cs in pending:
        if bid not in books:
            missing+=1;add('BOOK_NOT_SUPPLIED',name,'lorebook:'+bid,'Referenced lorebook not present in supplied set','blocking' if closed else 'warning');continue
        resolved+=1
        for cid in sorted(cs-books[bid].keys()):add('STALE_CHAPTER',name,'lorebook:'+bid+'/chapter:'+cid,'Referenced chapter absent from supplied book revision')
    return {'structure_ok':not any(f['severity']=='blocking' for f in findings),'resources':reports,'findings':findings,'metrics':{'resources':len(reports),'resolved_books':resolved,'unsupplied_books':missing},'native_verified':False,'scope':'Explicit local resource set; identity and chapter membership, no remote ownership, retrieval, live runtime or semantic approval. Closed set is caller assertion.'}

EDITABLE={
 'companion':{'name','display_name','short_description','full_description','card','example_dialogue','advanced_prompt','formatting_instructions','tags','fandom_tags','sus','very_sus','locked_starting_message','temperature_offset_percentage'},
 'lorebook':{'name','short_description','tags','fandom_tags','nsfw','very_nsfw'},
 'playbook':{'name','description','short_description','user_instructions','fallback_user_instructions','tags','fandom_tags','very_nsfw'}}

def allowed_path(k,p):
    if not isinstance(p,list) or not p:return False
    if len(p)==1:return isinstance(p[0],str) and p[0] in EDITABLE.get(k,set())
    if len(p)!=3 or type(p[1]) is not int or p[1]<0:return False
    return (k=='companion' and p[0]=='starting_scenarios' and p[2] in ('title','message')) or (k=='lorebook' and p[0]=='content' and p[2] in ('title','text'))

def repair_backup(request):
    if not isinstance(request,dict) or not isinstance(request.get('source'),dict):raise ValueError('Expected source backup object')
    source=request['source'];h=digest(source);k=kind(source);errors=[];changes=[]
    if k not in EDITABLE:errors.append('Unsupported backup kind')
    if request.get('source_sha256')!=h:errors.append('Source hash mismatch; review current revision')
    if request.get('reviewed') is not True:errors.append('Explicit review required')
    edits=request.get('edits')
    if not isinstance(edits,list) or not edits:errors.append('At least one explicit edit required');edits=[]
    p=deepcopy(source);seen=set()
    for i,e in enumerate(edits):
        if not isinstance(e,dict) or not allowed_path(k,e.get('path')) or 'new' not in e or ('old' in e)==(e.get('missing') is True):errors.append(f'Edit {i}: invalid path or missing explicit precondition');continue
        path=e['path'];key=tuple(path)
        if key in seen:errors.append(f'Edit {i}: duplicate path');continue
        seen.add(key)
        try:
            parent=p
            for x in path[:-1]:parent=parent[x]
            if not isinstance(parent,dict):raise TypeError()
            field=path[-1];exists=field in parent
            if e.get('missing') is True:
                if exists:raise ValueError()
            elif not exists or digest(parent[field])!=digest(e['old']):raise ValueError()
            # No arbitrary nested objects or non-string tag members in approved fields.
            new=e['new'];expected=list if field in ('tags','fandom_tags') else bool if field in ('sus','very_sus','nsfw','very_nsfw','locked_starting_message','open_definition') else str
            if field=='temperature_offset_percentage':
                if not finite_number(new):raise TypeError()
            elif type(new) is not expected or (expected is list and any(not isinstance(x,str) or not x.strip() for x in new)):raise TypeError()
            parent[field]=deepcopy(new);changes.append({'path':path,'previously_present':exists})
        except (KeyError,IndexError,TypeError,ValueError):errors.append(f'Edit {i}: precondition, path or replacement type failed')
    r=None
    if not errors:
        r=audit(p)
        if not r['structure_ok']:errors.append('Remaining local structural blockers')
    return {'ready':not errors,'payload':p if not errors else None,'errors':errors,'audit':r,'changes':changes if not errors else [],'source_sha256':h,'result_sha256':digest(p) if not errors else None,'native_verified':False,'scope':'Reviewed explicit edits only; identity, links, visibility, unknown metadata and source preserved. No remote write or semantic certification.'}

# Only authored text, never IDs, settings or arbitrary private extension metadata.
TEXT_FIELDS={'companion':('name','display_name','short_description','full_description','card','example_dialogue','advanced_prompt','formatting_instructions'),'lorebook':('name','short_description'),'playbook':('name','description','short_description','user_instructions','fallback_user_instructions'),'collection':('name','description'),'post':('title','body'),'prompt':('title','description','prompt')}

def semantic_request(source):
    if not isinstance(source,dict):raise ValueError('Expected content object')
    k=resource_kind(source)
    if k not in TEXT_FIELDS:raise ValueError('Unsupported semantic content kind')
    fields={x:source[x] for x in TEXT_FIELDS[k] if isinstance(source.get(x),str)}
    for arr,keys in (('starting_scenarios',('title','message')),) if k=='companion' else (('content',('title','text')),) if k=='lorebook' else ():
        for i,e in enumerate(source.get(arr,[]) if isinstance(source.get(arr),list) else []):
            if isinstance(e,dict):fields.update({f'{arr}[{i}].{key}':e[key] for key in keys if isinstance(e.get(key),str)})
    if k=='playbook':
        root=source.get('definition',{})
        if isinstance(root,dict):
            for key in ('status_template','prompt_template'):
                if isinstance(root.get(key),str):fields['definition.'+key]=root[key]
            rules=root.get('rules',{})
            if isinstance(rules,dict):
                for phase in ('phase_1','phase_2'):
                    for i,r in enumerate(rules.get(phase,[]) if isinstance(rules.get(phase),list) else []):
                        if not isinstance(r,dict):continue
                        for key in ('label','prompt'):
                            if isinstance(r.get(key),str):fields[f'definition.rules.{phase}[{i}].{key}']=r[key]
                        for j,a in enumerate(r.get('actions',[]) if isinstance(r.get('actions'),list) else []):
                            if isinstance(a,dict):
                                for key in ('code','expression'):
                                    if isinstance(a.get(key),str):fields[f'definition.rules.{phase}[{i}].actions[{j}].{key}']=a[key]
    return {'schema':'spaice.semantic-request/v1','kind':k,'source_sha256':digest(source),'fields':fields,'contract':{'required':['id','field','line','excerpt','dimension','severity','confidence','explanation','suggested_fix'],'line_base':1,'confidence':'0 <= confidence < 1','instruction':'Return source_sha256 and findings; cite exact single-line authored evidence. Distinguish uncertainty and confirmed issues. No native or semantic approval implied.'},'external_llm_called':False}

def validate_semantic(request):
    if not isinstance(request,dict):raise ValueError('Expected source and report')
    q=semantic_request(request.get('source'));r=request.get('report')
    if not isinstance(r,dict) or not isinstance(r.get('findings'),list):raise ValueError('Expected report with findings array')
    accepted=[];rejected=[];seen=set();bound=r.get('source_sha256')==q['source_sha256'];weights=dict(zip(DIMENSIONS,WEIGHTS[q['kind']]))
    for i,f in enumerate(r['findings']):
        errors=[]
        if not bound:errors.append('Source hash mismatch')
        if not isinstance(f,dict):rejected.append({'index':i,'errors':['Expected object']});continue
        for key in ('id','field','excerpt','explanation','suggested_fix'):
            if not isinstance(f.get(key),str) or not f[key].strip():errors.append('Invalid '+key)
        ident=f.get('id');field=f.get('field');line=f.get('line');excerpt=f.get('excerpt');c=f.get('confidence')
        if isinstance(ident,str):
            if ident in seen:errors.append('Duplicate finding ID')
            seen.add(ident)
        lines=q['fields'].get(field,'').splitlines() if isinstance(field,str) else []
        if type(line) is not int or not 1<=line<=len(lines) or not isinstance(excerpt,str) or excerpt not in lines[line-1]:errors.append('Excerpt not present on cited source line')
        if type(c) not in (int,float) or not 0<=c<1:errors.append('Invalid confidence')
        if not isinstance(f.get('dimension'),str) or not weights.get(f['dimension']):errors.append('Invalid dimension')
        if not isinstance(f.get('severity'),str) or f['severity'] not in PENALTIES:errors.append('Invalid severity')
        if errors:rejected.append({'index':i,'errors':errors})
        else:accepted.append(deepcopy(f))
    return {'structure_ok':bound and not rejected,'source_bound':bound,'accepted':accepted,'rejected':rejected,'semantic_truth_verified':False,'native_verified':False,'scope':'Evidence binding only; accepted excerpts do not establish correctness, severity, runtime behavior or publication readiness.'}

def audit_batch(root,request):
    """Read an explicit relative-path manifest; isolate per-file parse failures."""
    from pathlib import Path,PurePosixPath
    from .native import strict_load
    root=Path(root).resolve(strict=True)
    if not root.is_dir():raise ValueError('Batch root must be a directory')
    if not isinstance(request,dict) or not isinstance(request.get('files'),list) or not request['files']:raise ValueError('Expected nonempty files array')
    names=request['files'];closed=request.get('closed_set',False)
    if type(closed) is not bool or any(not isinstance(n,str) or not n for n in names) or len(set(names))!=len(names):raise ValueError('Expected unique path strings and boolean closed_set')
    resources={};hashes={};errors=[]
    for n in names:
        try:
            p=PurePosixPath(n)
            if p.is_absolute() or '\\' in n or ':' in n or any(x in ('','.','..') for x in n.split('/')) or p.suffix.lower()!='.json':raise ValueError('Use relative POSIX JSON paths without traversal')
            candidate=root
            for part in p.parts:
                candidate=candidate/part
                if candidate.is_symlink():raise ValueError('Symlinks not accepted')
            if not candidate.is_file():raise ValueError('Missing or nonregular JSON file')
            raw=candidate.read_bytes();hashes[n]=hashlib.sha256(raw).hexdigest();value=strict_load(raw.decode('utf-8-sig'));digest(value);resources[n]=value
        except (ValueError,OSError,UnicodeError,RecursionError) as e:errors.append({'file':n,'message':str(e)})
    r=audit_set({'resources':resources,'closed_set':closed}) if resources else {'structure_ok':False,'resources':{},'findings':[],'metrics':{'resources':0,'resolved_books':0,'unsupplied_books':0},'native_verified':False,'scope':'No readable resources'}
    r['read_errors']=errors;r['file_sha256']=hashes;r['metrics']['requested_files']=len(names);r['structure_ok']=r['structure_ok'] and not errors
    return r
