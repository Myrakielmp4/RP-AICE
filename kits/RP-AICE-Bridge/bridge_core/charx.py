"""Read-only bounded CHARX inventory; no filesystem extraction or external asset fetch."""
import hashlib,io,json,stat,zipfile,zlib
from .native import strict_load
from .reverse import digest
from .card_png import MAX_CARD

MAX_CHARX=128*1024*1024
MAX_TOTAL=512*1024*1024
MAX_ENTRIES=4096

def _read(raw):
    if not isinstance(raw,bytes) or len(raw)>MAX_CHARX or not raw.startswith(b'PK\x03\x04'):raise ValueError('Expected CHARX ZIP within 128 MiB; hybrid files unsupported')
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            entries=z.infolist()
            if not entries or len(entries)>MAX_ENTRIES or sum(x.file_size for x in entries)>MAX_TOTAL:raise ValueError('CHARX resource limits exceeded')
            seen=set();files={};inventory=[]
            for i in entries:
                n=i.orig_filename;path=n[:-1] if i.is_dir() else n
                if not path or '\\' in path or ':' in path or any(ord(c)<32 or ord(c)==127 for c in path) or any(x in ('','.','..') for x in path.split('/')):raise ValueError('Unsafe CHARX entry path')
                if path.casefold() in seen:raise ValueError('Duplicate or case-colliding CHARX entry')
                seen.add(path.casefold())
                mode=stat.S_IFMT(i.external_attr>>16) if i.create_system==3 else 0
                if mode not in (0,stat.S_IFREG,stat.S_IFDIR) or (mode==stat.S_IFDIR and not i.is_dir()) or (mode==stat.S_IFREG and i.is_dir()):raise ValueError('Unsupported nonregular CHARX entry')
                if i.flag_bits&1 or i.compress_type not in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED):raise ValueError('Encrypted or unsupported CHARX compression')
                if not i.is_dir():files[n]=i
                inventory.append({'path':n,'bytes':i.file_size,'compressed_bytes':i.compress_size,'directory':i.is_dir()})
            file_paths={f.casefold() for f in files}
            for entry in inventory:
                parts=entry['path'].rstrip('/').split('/')
                if any('/'.join(parts[:n]).casefold() in file_paths for n in range(1,len(parts))):raise ValueError('CHARX file/directory path conflict')
            if 'card.json' not in files or files['card.json'].file_size>MAX_CARD:raise ValueError('Missing or oversized root card.json')
            with z.open(files['card.json']) as f:payload=f.read(MAX_CARD+1)
            if len(payload)>MAX_CARD:raise ValueError('Oversized card.json')
            card=strict_load(payload.decode('utf-8-sig'))
            json.dumps(card,ensure_ascii=False,allow_nan=False).encode('utf-8')
    except (zipfile.BadZipFile,RuntimeError,NotImplementedError,UnicodeError,RecursionError,EOFError,zlib.error) as e:raise ValueError('Invalid or unsupported CHARX archive') from e
    if not isinstance(card,dict) or card.get('spec')!='chara_card_v3' or card.get('spec_version')!='3.0' or not isinstance(card.get('data'),dict):raise ValueError('Expected Character Card V3 envelope')
    return card,inventory,files

def inspect_charx(raw):
    card,inventory,files=_read(raw)
    assets=card['data'].get('assets',[]);embedded=[];missing=[];external=0;unclassified=0
    if not isinstance(assets,list):raise ValueError('Expected assets array')
    for i,asset in enumerate(assets):
        if not isinstance(asset,dict) or not isinstance(asset.get('uri'),str):raise ValueError('Expected asset URI at index '+str(i))
        uri=asset['uri']
        if uri.startswith('embeded://'):
            path=uri[len('embeded://'):];present=path in files and path!='card.json';embedded.append({'index':i,'path':path,'present':present})
            if not present:missing.append(path)
        elif uri.startswith(('https://','http://')):external+=1
        elif not uri.startswith(('data:','ccdefault:')):unclassified+=1
    return {'schema':'rp-aice-bridge.charx-inspection/v1','archive_sha256':hashlib.sha256(raw).hexdigest(),'card_sha256':digest(card),'entries':inventory,'embedded_assets':embedded,'missing_embedded_assets':missing,'external_asset_count':external,'unclassified_asset_count':unclassified,'asset_crc_verified':False,'native_verified':False}

def extract_charx_card(raw):
    card,_,_=_read(raw)
    return card
