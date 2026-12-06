"""Optional local avatar inspection; no content classification or image changes."""
from pathlib import Path, PurePosixPath
import hashlib
import io
import warnings

MAX_BYTES=20_000_000
MAX_PIXELS=25_000_000
FORMATS={'PNG':{'.png'},'WEBP':{'.webp'},'JPEG':{'.jpeg','.jpg'}}

def inspect_avatar(root, request):
    if not isinstance(request,dict):raise ValueError('Expected avatar inspection request')
    name=request.get('file');width=request.get('preferred_width',1200);ratio=request.get('preferred_ratio',[3,4])
    if width is not None and (type(width) is not int or width<=0):raise ValueError('Invalid preferred width')
    if ratio is not None and (not isinstance(ratio,list) or len(ratio)!=2 or any(type(x) is not int or x<=0 for x in ratio)):raise ValueError('Invalid preferred aspect ratio')
    if not isinstance(name,str) or not name or '\\' in name or ':' in name or any(x in ('','.','..') for x in name.split('/')):raise ValueError('Use explicit relative POSIX image path')
    target=Path(root).resolve(strict=True)
    for part in PurePosixPath(name).parts:
        target=target/part
        if target.is_symlink():raise ValueError('Symlinks not accepted')
    if not target.is_file():raise ValueError('Missing or nonregular avatar')
    with target.open('rb') as f:raw=f.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:raise ValueError('Avatar exceeds local inspection byte guard (not platform limit)')
    result={'file':name,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'valid':False,'visually_verified':False,'native_verified':False,'warnings':[],'scope':'Local decoding and editorial preferences only; no visual, rights, moderation or upload approval.'}
    try:from PIL import Image
    except ImportError:return {**result,'status':'unavailable','error':'Optional Pillow decoder unavailable; inspect image manually'}
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('error',Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(raw),formats=list(FORMATS)) as im:
                fmt=im.format;w,h=im.size
                if w<=0 or h<=0 or w*h>MAX_PIXELS:raise ValueError('Image exceeds local pixel guard')
                if getattr(im,'n_frames',1)!=1:raise ValueError('Only static avatars inspected')
                im.verify()
            with Image.open(io.BytesIO(raw),formats=list(FORMATS)) as im:im.load()
    except (OSError,ValueError,SyntaxError,Image.DecompressionBombError,Image.DecompressionBombWarning) as e:return {**result,'status':'invalid','error':str(e)}
    issues=[]
    if target.suffix.lower() not in FORMATS[fmt]:issues.append('EXTENSION_MISMATCH')
    if fmt!='WEBP':issues.append('PREFERRED_WEBP')
    if width is not None and w!=width:issues.append('PREFERRED_WIDTH')
    if ratio is not None and w*ratio[1]!=h*ratio[0]:issues.append('PREFERRED_RATIO')
    return {**result,'status':'decoded','valid':True,'format':fmt,'width':w,'height':h,'warnings':issues}
