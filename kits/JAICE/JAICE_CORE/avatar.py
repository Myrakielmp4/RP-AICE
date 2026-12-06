"""Dependency-free avatar placeholder and binary header inspection.

An image header is not a content moderation result. Every user-supplied avatar needs
human/vision review against the image rules before publication.
"""
from pathlib import Path
import hashlib
import struct
import zlib
from .workspace import WorkspaceError

AVATAR_NAME = '07_Avatar.png'
HOME=Path(__file__).resolve().parent.parent
PLACEHOLDER=HOME/'templates'/'assets'/'avatar_placeholder.png'
PNG_MAGIC=b'\x89PNG\r\n\x1a\n'


def placeholder_bytes():
    return PLACEHOLDER.read_bytes()


def image_header(data):
    """Validate enough of PNG, JPEG or WEBP to identify dimensions, not appearance."""
    if not isinstance(data,bytes) or len(data)>8_000_000:
        raise WorkspaceError('Avatar binaire requis, maximum de sécurité local 8 Mo (pas une limite JanitorAI)')
    if data.startswith(PNG_MAGIC) and len(data)>=33:
        chunk_len=struct.unpack('>I',data[8:12])[0]
        if chunk_len!=13 or data[12:16]!=b'IHDR':raise WorkspaceError('Avatar PNG : IHDR manquant')
        width,height=struct.unpack('>II',data[16:24]);fmt='PNG'
        # Validate the complete PNG chunk chain, not just its first 33 bytes.
        offset=8;idat=False;ended=False;chunks=0
        while offset+12<=len(data):
            chunks+=1
            if chunks>10000:raise WorkspaceError('Avatar PNG : trop de chunks')
            length=struct.unpack('>I',data[offset:offset+4])[0]
            end=offset+12+length
            if end>len(data):raise WorkspaceError('Avatar PNG : chunk tronqué')
            kind=data[offset+4:offset+8]
            crc=struct.unpack('>I',data[end-4:end])[0]
            if zlib.crc32(data[offset+4:end-4])&0xffffffff!=crc:
                raise WorkspaceError('Avatar PNG : CRC de chunk invalide')
            if kind==b'IDAT':idat=True
            if kind==b'IEND':
                if length!=0 or end!=len(data):raise WorkspaceError('Avatar PNG : fin IEND invalide')
                ended=True;break
            offset=end
        if not idat or not ended:raise WorkspaceError('Avatar PNG : IDAT ou IEND absent')
    elif data.startswith(b'RIFF') and data[8:12]==b'WEBP':
        if len(data)<30:raise WorkspaceError('WEBP incomplet')
        ck=data[12:16]
        if ck==b'VP8X':
            width=1+int.from_bytes(data[24:27],'little');height=1+int.from_bytes(data[27:30],'little')
        elif ck==b'VP8 ' and data[23:26]==b'\x9d\x01\x2a':
            width=int.from_bytes(data[26:28],'little')&0x3fff;height=int.from_bytes(data[28:30],'little')&0x3fff
        elif ck==b'VP8L' and data[20:21]==b'\x2f' and len(data)>=25:
            b0,b1,b2,b3=data[21:25];width=1+((b1&0x3f)<<8|b0);height=1+((b3&0xf)<<10|b2<<2|(b1>>6))
        else:raise WorkspaceError('WEBP non reconnu ou incomplet')
        fmt='WEBP'
    elif data.startswith(b'\xff\xd8\xff'):
        fmt='JPEG';width=height=0;i=2
        while i+4<len(data):
            if data[i]!=0xff:i+=1;continue
            marker=data[i+1];i+=2
            if marker in (0xd8,0xd9) or 0xd0<=marker<=0xd7:continue
            if i+2>len(data):break
            length=int.from_bytes(data[i:i+2],'big')
            if length<2:break
            if marker in (0xc0,0xc1,0xc2,0xc3,0xc5,0xc6,0xc7,0xc9,0xca,0xcb,0xcd,0xce,0xcf) and i+7<=len(data):
                height=int.from_bytes(data[i+3:i+5],'big');width=int.from_bytes(data[i+5:i+7],'big');break
            i+=length
        if not width:raise WorkspaceError('JPEG incomplet : dimensions introuvables')
    else:raise WorkspaceError('Avatar : en-tête PNG, WEBP ou JPEG invalide')
    if not 0<width<=10000 or not 0<height<=10000:
        raise WorkspaceError('Avatar : dimensions incohérentes')
    return {'format':fmt,'width':width,'height':height,'bytes':len(data),
            'sha256':hashlib.sha256(data).hexdigest()}


def inspect_avatar(ws,bot_path):
    target=ws._safe(bot_path)
    if target.is_file():
        path=bot_path
    else:
        candidates=[bot_path.rstrip('/')+'/'+name for name in ('07_Avatar.webp',AVATAR_NAME,'07_Avatar.jpg','07_Avatar.jpeg')]
        path=next((name for name in candidates if ws._safe(name).is_file()),candidates[1])
    f=ws._safe(path)
    if not f.is_file():return {'status':'missing','file':path,'valid':False,'visually_verified':False,
                              'warning':'Avatar absent ; générer un placeholder ou fournir une image'}
    raw=f.read_bytes()
    try:meta=image_header(raw)
    except WorkspaceError as e:
        return {'status':'invalid','file':path,'valid':False,'visually_verified':False,'error':str(e)}
    status='placeholder' if hashlib.sha256(raw).digest()==hashlib.sha256(placeholder_bytes()).digest() else 'custom_unreviewed'
    return {'status':status,'file':path,'valid':True,**meta,'visually_verified':False,
            'warning':'Image de substitution à remplacer' if status=='placeholder' else
            'Vérification visuelle obligatoire : âge adulte, tenue, violence, contenu sexuel et autres règles d’images'}


def install_avatar(ws,bot_path,source,expected_sha=None,apply=False):
    """Explicit CAS installation of an image already in the project workspace."""
    source_file=ws._safe(source)
    if not source_file.is_file():raise WorkspaceError('Avatar source introuvable')
    raw=source_file.read_bytes();metadata=image_header(raw)
    if metadata['format']!='PNG':
        raise WorkspaceError('Le fichier canonique 07_Avatar.png exige des octets PNG : conversion explicite requise avant remplacement')
    dest=bot_path.rstrip('/')+'/'+AVATAR_NAME
    current=ws._safe(dest)
    before=ws.hash(dest) if current.is_file() else None
    if expected_sha is not None and expected_sha!=before:raise WorkspaceError('Collision SHA-256 : avatar modifié')
    if apply:
        if before and expected_sha is None:raise WorkspaceError('expected_sha requis avant remplacement avatar')
        result=ws.write_binary(dest,raw,expected_sha=expected_sha)
    else:result={'applied':False}
    return {'source':source,'target':dest,'current_sha256':before,'candidate':metadata,
            'status':'custom_unreviewed','visually_verified':False,**result}

def add_placeholder(ws,bot_path,apply=False):
    """Upgrade older numbered bot directories; never overwrite an avatar."""
    root=ws._safe(bot_path)
    if not root.is_dir() or not (root/'01_Options.txt').is_file():
        raise WorkspaceError('Dossier de bot numéroté requis')
    target=bot_path.rstrip('/')+'/'+AVATAR_NAME
    if ws._safe(target).exists():
        raise WorkspaceError('Avatar déjà présent : refus de remplacement implicite')
    result={'target':target,'applied':bool(apply),'status':'placeholder','source_preserved':True}
    if apply:result.update(ws.write_binary(target,placeholder_bytes()))
    return result
