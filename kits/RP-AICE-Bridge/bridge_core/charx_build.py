"""Reviewed local CHARX V3 construction and bounded resource verification.
Assets are opaque bytes, never downloaded, decoded as media, or executed.
"""
import hashlib, io, re, stat, zipfile, zlib
from pathlib import Path
from .card_versions import validate_version, opaque_extensions
from .card_png import MAX_CARD
from .charx import _read, inspect_charx, MAX_CHARX, MAX_ENTRIES
from .reverse import digest, encoded

PREFIX='embeded://'
RESERVED={'CON','PRN','AUX','NUL'}|{f'{p}{i}' for p in ('COM','LPT') for i in range(1,10)}

def sha(raw):return hashlib.sha256(raw).hexdigest()

def _portable_path(path):
    if not isinstance(path,str) or len(path)>512 or not path.startswith('assets/'):
        raise ValueError('Expected portable assets/ path')
    for part in path.split('/'):
        if not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.-]{0,127}',part) or part.endswith('.') or part.split('.')[0].upper() in RESERVED:
            raise ValueError('Unsafe or nonportable asset path: '+path)
    return path

def _manifest(card):
    c=validate_version(card)
    if c['spec']!='chara_card_v3':raise ValueError('CHARX requires V3')
    if opaque_extensions(c['data']):raise ValueError('Opaque extensions require a separate resource review; build unsupported')
    assets=c['data'].get('assets',[{'type':'icon','name':'main','uri':'ccdefault:','ext':'png'}]);paths={};seen=set();warnings=[]
    if not any(a['type']=='icon' for a in assets):warnings.append('No explicit icon; application may choose a default.')
    for a in assets:
        uri=a['uri']
        if uri=='ccdefault:':
            warnings.append('Default asset resolved by destination, not embedded: '+a['type']+'/'+a['name']);continue
        if not uri.startswith(PREFIX):raise ValueError('Only local embedded or default assets supported; external/data/unknown URI refused')
        path=_portable_path(uri[len(PREFIX):])
        if a['ext']!='unknown' and Path(path).suffix.lower()!='.'+a['ext']:raise ValueError('Asset extension mismatch: '+path)
        if path.casefold() in seen and path not in paths:raise ValueError('Case-colliding asset path')
        if path in paths and paths[path]!=a['ext']:raise ValueError('Conflicting asset extensions')
        paths[path]=a['ext'];seen.add(path.casefold())
    if len(paths)+1>MAX_ENTRIES:raise ValueError('Too many CHARX resources')
    for path in paths:
        parts=path.split('/')
        if any('/'.join(parts[:i]).casefold() in seen for i in range(1,len(parts))):raise ValueError('Asset path conflict')
    return c,paths,warnings

def load_assets(card,root):
    """Explicit directory of referenced local files only. No recursive search or network."""
    _,paths,_=_manifest(card);root=Path(root)
    if root.is_symlink() or not root.is_dir():raise ValueError('Expected regular asset directory')
    # Reject symlinks at each component under the trusted user-selected root.
    result={};total=0
    for path in sorted(paths):
        f=root
        for part in path.split('/'):
            f=f/part
            if f.is_symlink():raise ValueError('Symlink asset path refused: '+path)
        if not f.is_file():raise ValueError('Missing regular asset: '+path)
        size=f.stat().st_size
        if size<=0 or size>MAX_CHARX-total:raise ValueError('Empty or oversized asset: '+path)
        with f.open('rb') as stream:raw=stream.read(MAX_CHARX-total+1)
        if len(raw)!=size or len(raw)>MAX_CHARX-total:raise ValueError('Asset changed or size exceeds limit')
        result[path]=raw;total+=len(raw)
    return result

def verify_charx(raw):
    """Full CRC read and byte digests, including unreferenced files. No extraction to disk."""
    _,inventory,files=_read(raw);report=inspect_charx(raw);hashes={}
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            for i in z.infolist():
                h=hashlib.sha256();count=0
                with z.open(i) as stream:
                    while True:
                        part=stream.read(1024*1024)
                        if not part:break
                        count+=len(part)
                        if count>i.file_size:raise ValueError('CHARX expanded size mismatch')
                        h.update(part)
                if count!=i.file_size:raise ValueError('CHARX size mismatch')
                if not i.is_dir():hashes[i.filename]={'sha256':h.hexdigest(),'bytes':count}
    except (zipfile.BadZipFile,RuntimeError,NotImplementedError,EOFError,zlib.error) as e:raise ValueError('CHARX resource CRC/read failure') from e
    referenced={x['path'] for x in report['embedded_assets'] if x['present']}
    return {**report,'schema':'rp-aice-bridge.charx-verification/v1','files':hashes,'asset_crc_verified':True,'unreferenced_files':sorted(set(files)-referenced-{'card.json'}),'references_complete':not report['missing_embedded_assets'],'media_validated':False}

def extract_asset(raw,path):
    """Return one explicitly selected verified referenced asset, never a derived filesystem path."""
    report=verify_charx(raw)
    if not report['references_complete'] or path not in {a['path'] for a in report['embedded_assets'] if a['present']} or path=='card.json':raise ValueError('Expected a referenced asset in a complete CHARX')
    if report['files'][path]['bytes']>MAX_CHARX:raise ValueError('Asset exceeds local extraction limit')
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            with z.open(path) as f:payload=f.read(MAX_CHARX+1)
    except (zipfile.BadZipFile,RuntimeError,EOFError,zlib.error) as e:raise ValueError('Invalid CHARX resource') from e
    if len(payload)>MAX_CHARX or sha(payload)!=report['files'][path]['sha256']:raise ValueError('Resource fingerprint mismatch')
    return payload

def _prepare(card,assets):
    c,paths,warnings=_manifest(card)
    if not isinstance(assets,dict) or set(assets)!=set(paths):raise ValueError('Provide exactly the referenced embedded assets')
    if any(type(x) is not bytes or not x for x in assets.values()):raise ValueError('Expected nonempty asset bytes')
    blob=encoded(c)
    if len(blob)>MAX_CARD:raise ValueError('Card exceeds local bound')
    # ZIP_STORED: exact predictable archive bound, no recompression variability.
    total=len(blob)+sum(map(len,assets.values()))+22+sum(76+2*len(p) for p in ['card.json',*paths])
    if total>MAX_CHARX:raise ValueError('CHARX exceeds local 128 MiB bound')
    b=io.BytesIO()
    with zipfile.ZipFile(b,'w',compression=zipfile.ZIP_STORED,allowZip64=False) as z:
        for path,raw in [('card.json',blob),*sorted(assets.items())]:
            i=zipfile.ZipInfo(path,date_time=(1980,1,1,0,0,0));i.create_system=3;i.external_attr=(stat.S_IFREG|0o644)<<16
            z.writestr(i,raw)
    out=b.getvalue()
    if len(out)!=total:raise ValueError('Unexpected CHARX archive size')
    report=verify_charx(out)
    if not report['references_complete'] or report['unreferenced_files'] or report['card_sha256']!=digest(c) or any(report['files'][p]['sha256']!=sha(raw) for p,raw in assets.items()):raise ValueError('CHARX round-trip verification failed')
    plan={'schema':'rp-aice-bridge.charx-plan/v1','card_sha256':digest(c),'assets':{p:report['files'][p] for p in sorted(paths)},'archive_sha256':sha(out),'archive_bytes':len(out),'warnings':warnings+['Asset bytes are opaque: review rights, privacy, safety, and destination support. No media decoding or script execution.'],'native_verified':False}
    plan['plan_sha256']=digest(plan)
    return plan,out

def plan_charx(card,assets):return _prepare(card,assets)[0]

def build_charx(request,assets):
    if not isinstance(request,dict) or any(request.get(k) is not True for k in ('reviewed','classification_reviewed','assets_reviewed')):raise ValueError('Explicit content, classification and asset review required')
    p,out=_prepare(request.get('card'),assets)
    if request.get('plan_sha256')!=p['plan_sha256']:raise ValueError('Card or assets changed; replan and review')
    return out
