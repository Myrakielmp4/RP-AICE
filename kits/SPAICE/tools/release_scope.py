"""Verify reviewed public distribution only. Never crawl a private workspace to package it."""
import hashlib,json,sys,zipfile
from pathlib import Path,PurePosixPath

def verify_members(members,approved):
    """members: relative path -> bytes; approved: explicitly reviewed path -> SHA256."""
    if not isinstance(approved,dict) or not approved:raise ValueError('Missing reviewed release inventory')
    for n in approved:
        p=PurePosixPath(n)
        if p.is_absolute() or '..' in p.parts or '\\' in n or n!=p.as_posix() or n in ('PUBLIC_RELEASE.json','MANIFEST.sha256'):raise ValueError('Unsafe release path')
    if set(members)!=set(approved):raise ValueError('Missing or unreviewed distribution members')
    for n,data in members.items():
        if hashlib.sha256(data).hexdigest()!=approved[n]:raise ValueError('Changed member requires review: '+n)
    return len(approved)

def verify_archive(path):
    with zipfile.ZipFile(path) as z:
        names=z.namelist()
        if len(names)!=len(set(names)) or any(not n.startswith('SPAICE/') for n in names):raise ValueError('Unexpected archive structure')
        doc=json.loads(z.read('SPAICE/PUBLIC_RELEASE.json'))
        if doc.get('scope')!='generic_only':raise ValueError('Wrong distribution scope')
        members={n[len('SPAICE/'):]:z.read(n) for n in names if n not in ('SPAICE/PUBLIC_RELEASE.json','SPAICE/MANIFEST.sha256')}
        return verify_members(members,doc['approved'])
if __name__=='__main__':print('Reviewed public members:',verify_archive(sys.argv[1]))
