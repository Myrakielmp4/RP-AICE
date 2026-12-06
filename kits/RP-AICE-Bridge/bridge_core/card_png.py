"""Bounded PNG character-card container transport; no pixel decoding or runtime validation."""
import base64, hashlib, json, struct, zlib
from .native import strict_load
from .portable_contract import validate
from .reverse import digest
from .card_versions import validate_version, plan_version, opaque_extensions

SIG=b'\x89PNG\r\n\x1a\n'
MAX_PNG=64*1024*1024
MAX_CARD=8*1024*1024
MAX_CHUNKS=10000
TEXT={b'tEXt',b'zTXt',b'iTXt'}
TAGS={b'chara':'v2',b'ccv3':'v3'}

def chunks(raw):
    if not isinstance(raw,bytes) or len(raw)>MAX_PNG or not raw.startswith(SIG):raise ValueError('Expected PNG bytes within 64 MiB')
    out=[];pos=8;idat=False;idat_closed=False;palette=False
    while pos<len(raw):
        if len(out)>=MAX_CHUNKS or pos+12>len(raw):raise ValueError('Too many or truncated PNG chunks')
        n=struct.unpack_from('>I',raw,pos)[0];end=pos+n+12;k=raw[pos+4:pos+8]
        if n>0x7fffffff or end>len(raw) or any(not (65<=x<=90 or 97<=x<=122) for x in k) or k[2]&32:raise ValueError('Invalid PNG chunk')
        d=raw[pos+8:end-4]
        if zlib.crc32(k+d)&0xffffffff!=struct.unpack_from('>I',raw,end-4)[0]:raise ValueError('Bad PNG CRC')
        if not out and k!=b'IHDR':raise ValueError('IHDR must be first')
        if k==b'IHDR':
            if out or n!=13:raise ValueError('Invalid IHDR')
            w,h,depth,color,comp,filt,interlace=struct.unpack('>IIBBBBB',d)
            if not (0<w<=0x7fffffff and 0<h<=0x7fffffff) or depth not in {0:{1,2,4,8,16},2:{8,16},3:{1,2,4,8},4:{8,16},6:{8,16}}.get(color,set()) or comp!=0 or filt!=0 or interlace not in (0,1):raise ValueError('Invalid PNG header fields')
        if k==b'PLTE':
            if palette or idat or not 0<n<=768 or n%3:raise ValueError('Invalid PLTE')
            palette=True
        if k==b'IDAT':
            if idat_closed:raise ValueError('Nonconsecutive IDAT')
            idat=True
        elif idat:idat_closed=True
        if k[0]&32==0 and k not in (b'IHDR',b'PLTE',b'IDAT',b'IEND'):raise ValueError('Unsupported critical PNG chunk')
        out.append((k,d));pos=end
        if k==b'IEND':break
    if pos!=len(raw) or not idat or not out or out[-1]!=(b'IEND',b'') or (color==3 and not palette) or (color in (0,4) and palette):raise ValueError('Invalid PNG structure or trailing data')
    return out

def _key(k,d):
    if k not in TEXT:return None
    key,sep,_=d.partition(b'\0')
    if not sep or not 1<=len(key)<=79:raise ValueError('Malformed PNG text keyword')
    return key

def _card_tags(data):
    tags={}
    for k,d in data:
        key=_key(k,d)
        if key is None or key.lower() not in TAGS:continue
        version=TAGS[key.lower()]
        if version in tags or k!=b'tEXt':raise ValueError('Duplicate or unsupported card metadata')
        tags[version]=d.split(b'\0',1)[1]
    return tags

def _decode(encoded,version):
    if len(encoded)>4*((MAX_CARD+2)//3):raise ValueError('Embedded card exceeds 8 MiB')
    try:
        raw=base64.b64decode(encoded,validate=True)
        if len(raw)>MAX_CARD:raise ValueError('Embedded card exceeds 8 MiB')
        obj=strict_load(raw.decode('utf-8'))
        json.dumps(obj,ensure_ascii=False,allow_nan=False).encode('utf-8')
    except (ValueError,TypeError,UnicodeError,RecursionError) as e:raise ValueError('Invalid embedded card JSON/base64') from e
    if not isinstance(obj,dict) or obj.get('spec')!='chara_card_'+version or obj.get('spec_version')!=version[1:]+'.0' or not isinstance(obj.get('data'),dict):raise ValueError('Card envelope does not match PNG keyword')
    return obj

def inspect_png(raw):
    data=chunks(raw);tags=_card_tags(data);w,h=struct.unpack_from('>II',data[0][1]);versions=sorted(tags)
    cards={v:_decode(tags[v],v) for v in versions}
    metadata=[]
    for k,d in data:
        key=_key(k,d)
        if key is not None and key.lower() not in TAGS:metadata.append({'chunk':k.decode(),'keyword':key.decode('latin-1'),'bytes':len(d)})
        elif k==b'eXIf':metadata.append({'chunk':'eXIf','bytes':len(d)})
    return {'schema':'rp-aice-bridge.png-inspection/v1','portrait_sha256':hashlib.sha256(raw).hexdigest(),'width':w,'height':h,'versions':versions,'preferred_version':versions[-1] if versions else None,'card_sha256':{v:digest(c) for v,c in cards.items()},'metadata':metadata,'ancillary_chunks':sorted({k.decode() for k,d in data if k[0]&32}),'native_verified':False,'pixel_decoding_verified':False}

def extract_card(raw,version=None):
    report=inspect_png(raw);tags=_card_tags(chunks(raw));version=version or report['preferred_version']
    if version not in tags:raise ValueError('Requested card version absent')
    return _decode(tags[version],version)

def _png_cards(card,mode):
    if mode is None:mode='v3' if isinstance(card,dict) and card.get('spec')=='chara_card_v3' else 'v2'
    if mode=='v2':return mode,{'v2':validate(card)}
    if mode not in ('v3','dual'):raise ValueError('Expected v2, v3 or dual PNG mode')
    c=validate_version(card)
    if c['spec']!='chara_card_v3':raise ValueError('V3 card required for this mode')
    d=c['data']
    if opaque_extensions(d):raise ValueError('Opaque extensions require separate asset and privacy review; PNG build unsupported')
    if 'assets' in d and d['assets']!=[{'type':'icon','uri':'ccdefault:','name':'main','ext':'png'}]:raise ValueError('V3 PNG build supports only the implicit or explicit default portrait')
    cards={'v3':c}
    if mode=='dual':
        p=plan_version({'source':c,'target':'v2'})
        if p['losses']:raise ValueError('Dual PNG requires loss-free V2 projection; use V3-only or separate reviewed downgrade')
        fallback=p['candidate'];fallback['data']['creator_notes']='V3 card loaded as V2. Prefer a V3-compatible application.\n\n'+fallback['data']['creator_notes'];cards['v2']=fallback
    return mode,cards

def plan_png(raw,card,mode=None):
    report=inspect_png(raw)
    if report['versions']:raise ValueError('Portrait already has a card; use a clean image')
    if any(x.get('keyword','').lower().startswith('chara-ext-asset_:') for x in report['metadata']):raise ValueError('Portrait contains embedded card assets')
    if any(k in report['ancillary_chunks'] for k in ('acTL','fcTL','fdAT')):raise ValueError('Animated PNG construction not supported')
    mode,cards=_png_cards(card,mode)
    size=len(raw)
    if len(chunks(raw))+len(cards)>MAX_CHUNKS:raise ValueError('Result exceeds local PNG chunk limit')
    for v,c in cards.items():
        n=len(json.dumps(c,ensure_ascii=False,allow_nan=False).encode('utf-8'))
        if n>MAX_CARD:raise ValueError('Card exceeds 8 MiB')
        size+=4*((n+2)//3)+(18 if v=='v2' else 17)
    if size>MAX_PNG:raise ValueError('Result exceeds local 64 MiB bound')
    result=dict(report,schema='rp-aice-bridge.png-plan/v1',card_sha256=digest(card),review_required=['reviewed','classification_reviewed','metadata_reviewed'],status='editorial_review_required',mode=mode)
    if mode=='dual':result['fallback_sha256']=digest(cards['v2'])
    return result

def build_png(raw,request):
    if not isinstance(request,dict):raise ValueError('Expected review request object')
    card=request.get('card');p=plan_png(raw,card,request.get('mode'))
    if any(request.get(k) is not True for k in p['review_required']):raise ValueError('Explicit content, classification and portrait metadata reviews required')
    hashes=['portrait_sha256','card_sha256']+(['fallback_sha256'] if p['mode']=='dual' else [])
    if any(request.get(k)!=p[k] for k in hashes):raise ValueError('Source fingerprint mismatch; replan')
    if p['mode']!='dual' and 'fallback_sha256' in request:raise ValueError('Fallback fingerprint supplied without dual mode')
    _,cards=_png_cards(card,p['mode']);extra=[]
    for v,c in sorted(cards.items()):
        payload=base64.b64encode(json.dumps(c,ensure_ascii=False,allow_nan=False).encode('utf-8'))
        k=b'tEXt';d=(b'chara' if v=='v2' else b'ccv3')+b'\0'+payload
        extra.append(struct.pack('>I',len(d))+k+d+struct.pack('>I',zlib.crc32(k+d)&0xffffffff))
    out=raw[:-12]+b''.join(extra)+raw[-12:]
    for v,c in cards.items():
        if extract_card(out,v)!=c:raise ValueError('PNG card roundtrip mismatch')
    return out
