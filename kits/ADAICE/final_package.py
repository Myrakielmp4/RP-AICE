"""Optional final delivery readback. Never a native schema or a release certificate."""
import hashlib, io, json, math, re, stat, zipfile
from pathlib import Path

MAX_BYTES = 64 * 1024 * 1024  # Local readback bound, not a platform limit.
MAX_FILES = 10000

def require(ok, message):
    if not ok: raise ValueError(message)

def path_ok(p):
    require(isinstance(p,str) and p and not any(c in p for c in '\\:\x00') and all(x not in ('','.','..') for x in p.split('/')), 'Unsafe or non-relative package path')
    return p

def inventory(files):
    require(isinstance(files,dict) and len(files)<=MAX_FILES, 'Invalid or oversized local inventory; review manually')
    seen=set();total=0
    for p,b in files.items():
        path_ok(p);require(p.casefold() not in seen,'Case-colliding paths');seen.add(p.casefold())
        require(isinstance(b,bytes),'Read actual bytes, not a filename or summary');total+=len(b)
    require(total<=MAX_BYTES,'Local readback size bound; review in batches')
    for p in files:
        require(not any('/'.join(p.split('/')[:i]).casefold() in seen for i in range(1,len(p.split('/')))),'File/directory collision')
    return files

def read_zip(raw):
    """Read exact ZIP member bytes without extracting or executing them."""
    require(isinstance(raw,bytes),'Expected ZIP bytes')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        rows=z.infolist();require(len(rows)<=MAX_FILES,'Local member count bound')
        require(sum(x.file_size for x in rows)<=MAX_BYTES,'Local readback size bound; review in batches')
        out={};seen=set()
        for row in rows:
            p=path_ok(row.filename.rstrip('/') if row.is_dir() else row.filename)
            require(p.casefold() not in seen,'Duplicate or case-colliding ZIP path');seen.add(p.casefold())
            mode=stat.S_IFMT(row.external_attr>>16)
            require(mode in (0,stat.S_IFREG,stat.S_IFDIR),'Nonregular ZIP member')
            if not row.is_dir():out[p]=z.read(row)
        return inventory(out)

def read_folder(root):
    """Read local delivery directory, no symlinks or special files."""
    root=Path(root);require(root.is_dir() and not root.is_symlink(),'Expected real directory')
    out={};total=0
    for p in root.rglob('*'):
        require(not p.is_symlink(),'Symlink in delivery')
        if p.is_dir():continue
        require(p.is_file(),'Nonregular file in delivery')
        total+=p.stat().st_size
        require(total<=MAX_BYTES and len(out)<MAX_FILES,'Local readback bound; review in batches')
        out[p.relative_to(root).as_posix()]=p.read_bytes()
    return inventory(out)

def strict_json(text):
    def pairs(xs):
        d={}
        for k,v in xs:
            require(k not in d,'Duplicate JSON key');d[k]=v
        return d
    def invalid(x):raise ValueError('Nonfinite JSON constant')
    def floating(x):
        n=float(x);require(math.isfinite(n),'Nonfinite JSON number');return n
    return json.loads(text,object_pairs_hook=pairs,parse_constant=invalid,parse_float=floating)

def tokens(p):
    require(isinstance(p,str) and (p=='' or p.startswith('/')) and not re.search(r'~(?![01])',p),'Invalid JSON pointer')
    return [] if p=='' else [s.replace('~1','/').replace('~0','~') for s in p[1:].split('/')]

def at(obj, parts):
    for k in parts:
        if isinstance(obj,dict) and k in obj:obj=obj[k]
        elif isinstance(obj,list) and re.fullmatch(r'0|[1-9][0-9]*',k) and len(k)<12 and int(k)<len(obj):obj=obj[int(k)]
        else:raise KeyError(k)
    return obj

def typed_equal(a,b):
    if type(a) is not type(b):return False
    if isinstance(a,dict):return a.keys()==b.keys() and all(typed_equal(a[k],b[k]) for k in a)
    if isinstance(a,list):return len(a)==len(b) and all(typed_equal(x,y) for x,y in zip(a,b))
    return a==b

def audit(files, plan):
    """Compare actual bytes to independent expected delivery inventory and reviewed hashes.
    Caller must derive plan from brief, complete source and local native contracts BEFORE
    packaging. A match proves only the supplied plan, never its completeness or semantics.
    """
    inventory(files)
    require(isinstance(plan,dict) and set(plan)=={'complete','files','links','unresolved'} and type(plan['complete']) is bool,'Invalid delivery plan')
    expected=plan['files'];require(isinstance(expected,dict) and expected and len(expected)<=MAX_FILES,'Expected nonempty planned file inventory')
    require(isinstance(plan['links'],list) and isinstance(plan['unresolved'],list) and all(isinstance(s,str) and s.strip() for s in plan['unresolved']),'Invalid link or unresolved list')
    inventory({p:b'' for p in expected})
    findings=[]
    def flag(code,level,path,**extra):findings.append(dict(code=code,level=level,path=path,**extra))
    if not plan['complete']:flag('incomplete_inventory','provisional','')
    for reason in plan['unresolved']:flag('unresolved_external_or_review','provisional','',reason=reason)
    for p in sorted(files.keys()-expected.keys()):flag('unexpected_file','provisional',p)
    for p,row in sorted(expected.items()):
        require(isinstance(row,dict) and set(row) in ({'format','sha256','checks','forbidden'},{'format','sha256','checks','forbidden','allow_empty'}),'Invalid expected file row')
        fmt=row['format'];sha=row['sha256'];checks=row['checks'];forbidden=row['forbidden'];allow_empty=row.get('allow_empty',False)
        require(type(allow_empty) is bool,'Expected boolean allow_empty')
        require(fmt in ('text','json','binary') and (sha is None or isinstance(sha,str) and re.fullmatch('[a-f0-9]{64}',sha)), 'Invalid format or reviewed hash')
        require(isinstance(checks,list) and isinstance(forbidden,list) and all(isinstance(s,str) and s for s in forbidden),'Invalid checks or marker list')
        require(fmt=='json' or not checks,'JSON pointer checks require JSON')
        require(fmt!='binary' or not forbidden,'Text markers require text or JSON')
        for check in checks:
            require(isinstance(check,dict) and check.get('op') in ('present','nonblank','count','equals'),'Invalid field check')
            op=check['op'];require(set(check)==({'pointer','op','value'} if op in ('count','equals') else {'pointer','op'}),'Invalid check keys');tokens(check['pointer'])
            if op=='count':require(type(check['value']) is int and check['value']>=0,'Count must be nonnegative integer')
            if op=='equals':json.dumps(check['value'],allow_nan=False)
        if p not in files:flag('missing_file','blocked',p);continue
        b=files[p]
        if sha is None:flag('unbound_reviewed_bytes','provisional',p)
        elif hashlib.sha256(b).hexdigest()!=sha:flag('byte_mismatch','blocked',p)
        # Empty text or JSON content has a distinct editorial policy; only a required
        # file with zero bytes fails here. Intentional empty fields within JSON are allowed.
        if not b and not allow_empty:flag('empty_file','blocked',p)
        if fmt=='binary':continue
        try:
            text=b.decode('utf-8');obj=strict_json(text) if fmt=='json' else None
        except (ValueError,UnicodeError,RecursionError):flag('invalid_payload','blocked',p);continue
        if fmt=='text' and b and not text.strip() and not allow_empty:flag('empty_file','blocked',p)
        def strings(v):
            if isinstance(v,str):yield v
            elif isinstance(v,dict):
                for k,x in v.items():yield k;yield from strings(x)
            elif isinstance(v,list):
                for x in v:yield from strings(x)
        values=list(strings(obj)) if fmt=='json' and forbidden else []
        for marker in forbidden:
            if marker in text or any(marker in value for value in values):flag('placeholder','blocked',p,marker=marker)
        for check in checks:
            pointer=check['pointer'];op=check['op']
            try:value=at(obj,tokens(pointer))
            except KeyError:flag('missing_field','blocked',p,pointer=pointer);continue
            ok=op=='present' or (op=='nonblank' and isinstance(value,str) and bool(value.strip())) or (op=='count' and isinstance(value,(list,dict)) and len(value)==check['value']) or (op=='equals' and typed_equal(value,check['value']))
            if not ok:flag('field_check_failed','blocked',p,pointer=pointer,op=op)
    for link in plan['links']:
        require(isinstance(link,list) and len(link)==2,'Expected [consumer,dependency]')
        owner,target=map(path_ok,link)
        require(owner in expected,'Dependency consumer not in plan')
        if target not in files:flag('missing_dependency','blocked',owner,dependency=target)
        elif target not in expected:flag('unplanned_dependency','provisional',owner,dependency=target)
    status='blocked' if any(f['level']=='blocked' for f in findings) else 'provisional' if findings else 'matched_declared_package'
    return {'status':status,'expected_count':len(expected),'actual_count':len(files),'findings':findings,'native_verified':False,'release_authorized':False}
