"""PNG card metadata; V3 precedence, conservative replacement, noncard chunks preserved."""
import base64,struct,zlib,json
from .native import load_json,inspect
SIG=b'\x89PNG\r\n\x1a\n'
def chunks(raw):
    if not raw.startswith(SIG):raise ValueError('Not a PNG')
    pos=8; out=[]
    while pos<len(raw):
        if pos+12>len(raw):raise ValueError('Truncated PNG')
        n=struct.unpack_from('>I',raw,pos)[0];end=pos+12+n
        if end>len(raw):raise ValueError('Truncated chunk')
        k=raw[pos+4:pos+8];d=raw[pos+8:end-4]
        if zlib.crc32(k+d)&0xffffffff!=struct.unpack_from('>I',raw,end-4)[0]:raise ValueError('Bad PNG CRC')
        if k==b'IHDR' and (out or len(d)!=13):raise ValueError('Invalid PNG header')
        out.append((k,d));pos=end
        if k==b'IEND':break
    if pos!=len(raw) or not out or out[0][0]!=b'IHDR' or out[-1]!=(b'IEND',b'') or not any(k==b'IDAT' for k,d in out):raise ValueError('Invalid PNG structure')
    return out

def key(k,d):return d.split(b'\0',1)[0] if k in (b'tEXt',b'zTXt',b'iTXt') else None

def _tagged(data):
    out={}
    for k,d in data:
        name=key(k,d)
        if name is None or name.lower() not in (b'chara',b'ccv3'):continue
        name=name.lower()
        if k!=b'tEXt' or name in out or b'\0' not in d:raise ValueError('Duplicate or unsupported card metadata')
        out[name]=d
    return out

def extract(raw):
    tags=_tagged(chunks(raw)); name=b'ccv3' if b'ccv3' in tags else b'chara'
    if name not in tags:raise ValueError('Missing card metadata')
    obj=load_json(base64.b64decode(tags[name].split(b'\0',1)[1],validate=True).decode('utf-8'))
    expected='card-v3' if name==b'ccv3' else 'card-v2'
    report=inspect(obj)
    if report['kind']!=expected or not report['valid']:raise ValueError('Invalid card metadata')
    return obj

def embed(raw,obj,dual=False):
    from .cards import convert
    report=inspect(obj);kind=report['kind']
    if not report['valid'] or kind not in ('card-v2','card-v3'):raise ValueError('Expected valid V2/V3 card')
    data=chunks(raw);tags=_tagged(data)
    if kind=='card-v2' and b'ccv3' in tags:raise ValueError('Refusing to overwrite existing V3 with V2; use a clean image')
    if dual and kind!='card-v3':raise ValueError('Dual export needs V3 source')
    data=[(k,d) for k,d in data if not (key(k,d) and key(k,d).lower() in (b'chara',b'ccv3'))]
    def add(name,value):data.insert(-1,(b'tEXt',name+b'\0'+base64.b64encode(json.dumps(value,ensure_ascii=False,allow_nan=False).encode())))
    if dual:add(b'chara',convert(obj,2)['card'])
    add(b'ccv3' if kind=='card-v3' else b'chara',obj)
    return SIG+b''.join(struct.pack('>I',len(d))+k+d+struct.pack('>I',zlib.crc32(k+d)&0xffffffff) for k,d in data)
