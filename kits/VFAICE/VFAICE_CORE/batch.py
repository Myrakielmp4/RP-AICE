"""Offline batch of approved native revisions. Publish one ZIP or nothing.
No live transactions, no source changes, no foreign conversion or script execution.
"""
import copy
import json
import os
import re
import tempfile
import zipfile
import zlib
from pathlib import Path
from .revision import fingerprint,prepare_revision
from .structure import prepare_structure
from .collection import audit_collection,load_collection_files

SCHEMA='vfaice.native-batch/v1'
REQUIRED={'key','package','source_sha256','output'}
OPTIONAL={'platform_id','requires','revision','structure'}
RESERVED={'CON','PRN','AUX','NUL',*(f'{p}{i}' for p in ('COM','LPT') for i in range(10))}

def valid_name(s):
    return isinstance(s,str) and bool(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,119}\.json',s)) and s.split('.')[0].upper() not in RESERVED

def prepare_batch(plan):
    r={'status':'blocked','native_validated':False,'scope':'offline all-or-nothing candidate bundle; no live publication','findings':[],'resources':[],'collection':None}
    def fail(code,index=None):
        r['findings'].append({'code':code,'severity':'blocking','resource_index':index});return r,None
    if not isinstance(plan,dict) or set(plan)-{'schema','resources','external'} or plan.get('schema')!=SCHEMA or not isinstance(plan.get('resources'),list) or not plan['resources']:return fail('invalid_batch_plan')
    rows=plan['resources'];outputs=set();candidates={};prepared=[];changed=0
    for i,row in enumerate(rows):
        if not isinstance(row,dict) or not REQUIRED<=set(row) or set(row)-REQUIRED-OPTIONAL:return fail('invalid_batch_resource',i)
        name=row['output']
        if not valid_name(name):return fail('invalid_output_name',i)
        if name.casefold() in outputs:return fail('duplicate_output',i)
        outputs.add(name.casefold())
        source=row['package']
        try:fp=fingerprint(source)
        except (ValueError,TypeError,RecursionError):return fail('invalid_source_json',i)
        if fp!=row['source_sha256']:return fail('stale_source',i)
        ops=[k for k in ('revision','structure') if k in row]
        if len(ops)>1:return fail('multiple_operations',i)
        op=ops[0] if ops else 'retain'
        if ops:
            fn=prepare_revision if op=='revision' else prepare_structure
            try:detail,candidate=fn(source,row[op])
            except (ValueError,TypeError,KeyError,AttributeError,RecursionError,OverflowError,UnicodeError):return fail('operation_invalid',i)
            if candidate is None:
                r['resources'].append({'index':i,'operation':op,'report':detail});return fail('operation_blocked',i)
            changed+=1
        else:detail=None;candidate=copy.deepcopy(source)
        r['resources'].append({'index':i,'output':name,'operation':op,'source_sha256':fp,'candidate_sha256':fingerprint(candidate),'report':detail})
        candidates[name]=candidate
        prepared.append({**{k:row[k] for k in ('key','platform_id','requires') if k in row},'package':candidate})
    if not changed:return fail('no_batch_operations')
    r['collection']=audit_collection({'schema':'vfaice.collection/v1','resources':prepared,'external':plan.get('external',[])})
    if r['collection']['status']=='blocked':return fail('collection_blocked')
    r['status']='reviewable';return r,candidates

def load_batch_files(plan,path,loader):
    # Reuse the confined relative-path loader; strict plan validation follows.
    return load_collection_files(plan,path,loader)

def payload(value):
    return (json.dumps(value,ensure_ascii=True,sort_keys=True,indent=2,allow_nan=False)+'\n').encode('ascii')

def write_batch(candidates,destination):
    """Atomic publication via same-directory hard link, never overwrite.
    Unsupported filesystems fail closed. Temporary file removed on normal/error exit.
    """
    dest=Path(destination)
    if not candidates or any(not valid_name(n) for n in candidates):raise ValueError('invalid candidates')
    if len({n.casefold() for n in candidates})!=len(candidates):raise ValueError('duplicate output')
    fd,tmp=tempfile.mkstemp(prefix='.vfaice-batch-',suffix='.tmp',dir=dest.parent)
    try:
        with os.fdopen(fd,'wb') as f:
            with zipfile.ZipFile(f,'w',zipfile.ZIP_DEFLATED) as z:
                for name,value in sorted(candidates.items()):z.writestr(name,payload(value))
            f.flush();os.fsync(f.fileno())
        with zipfile.ZipFile(tmp) as z:
            if z.testzip() is not None:raise OSError("staged ZIP integrity failure")
        os.link(tmp,dest)
    finally:os.unlink(tmp)

def verify_batch(plan,path):
    r,expected=prepare_batch(plan)
    if expected is None:return r
    try:
        with zipfile.ZipFile(path) as z:
            members=z.infolist()
            match=len(members)==len(expected) and {m.filename for m in members}==set(expected)
            if match:
                for m in members:
                    data=payload(expected[m.filename])
                    if m.file_size!=len(data) or z.read(m)!=data:match=False;break
    except (OSError,ValueError,RuntimeError,zipfile.BadZipFile,NotImplementedError,EOFError,zlib.error):match=False
    r['matches_plan']=match
    if not match:r['status']='blocked';r['findings'].append({'code':'batch_candidate_drift','severity':'blocking'})
    return r
