"""Offline QA runner for pinned RP-AICE distribution archives (Python 3.10+)."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import stat
import subprocess
import sys
import tempfile
import zipfile

QA = ('RP-AICE Production QA V 0.1.0.2026.11.30.zip', '75a7590abd0f3d3fe8dce61c50f517d47473fa6de9c2d9c5c8e689282127e84d')
LOCAL = ('RP-AICE Local Agent V 0.7.1-alpha.2026.12.01.zip', 'f654a51f25c8c1ae180397c8695bcb8b868b50c768b04a28156d3f3404ed28ea')
TOOLS = ('JAICE', 'SPAICE', 'VFAICE', 'STAICE')

def sha(data):
    return hashlib.sha256(data).hexdigest()

def verified_extract(archive, destination, expected_sha):
    if sha(archive.read_bytes()) != expected_sha:
        raise ValueError(f'Archive digest mismatch: {archive.name}')
    with zipfile.ZipFile(archive) as z:
        names = set()
        for entry in z.infolist():
            name = entry.filename
            path = PurePosixPath(name)
            if (not name or path.is_absolute() or '..' in path.parts or '\\' in name
                    or ':' in name or name.rstrip('/') != path.as_posix()
                    or name.rstrip('/').casefold() in names
                    or stat.S_ISLNK(entry.external_attr >> 16)):
                raise ValueError(f'Unsafe or duplicate ZIP path: {name}')
            names.add(name.rstrip('/').casefold())
        files = {e.filename for e in z.infolist() if not e.is_dir()}
        manifests = [n for n in files if PurePosixPath(n).name == 'MANIFEST.sha256']
        if len(manifests) != 1:
            raise ValueError('Expected exactly one member manifest')
        manifest = manifests[0]
        prefix = manifest[:-len('MANIFEST.sha256')]
        expected = {}
        for line in z.read(manifest).decode('utf-8').splitlines():
            digest, name = line.split('  ', 1)
            name = prefix + name
            if name in expected:
                raise ValueError(f'Duplicate manifest row: {name}')
            expected[name] = digest
        if set(expected) != files - {manifest}:
            raise ValueError(f'Incomplete member inventory: {archive.name}')
        for name, digest in expected.items():
            if sha(z.read(name)) != digest:
                raise ValueError(f'Member digest mismatch: {name}')
        z.extractall(destination)
    print(f'Verified {archive.name}: {len(expected)} members', flush=True)
    return destination / prefix

def resolve_pinned_kit(repo, filename, expected_sha):
    """Resolve an exact historical QA input without changing its digest pin."""
    if (not isinstance(filename, str) or not filename.endswith('.zip')
            or PurePosixPath(filename).name != filename
            or any(c in filename for c in ('/', '\\', ':', '\x00'))):
        raise ValueError(f'Unsafe pinned kit filename: {filename!r}')
    for folder in (repo / 'kits', repo / 'archives' / 'kits'):
        candidate = folder / filename
        if candidate.exists() or candidate.is_symlink():
            if candidate.is_symlink() or not candidate.is_file() or sha(candidate.read_bytes()) != expected_sha:
                raise ValueError(f'Pinned kit digest or file mismatch: {candidate}')
            return candidate
    raise ValueError(f'Missing pinned QA kit: {filename}')


def run(repo, local_tests=False):
    with tempfile.TemporaryDirectory(prefix='rp-aice-ci-') as tmp:
        work = Path(tmp)
        qa = verified_extract(repo / 'qa' / QA[0], work / 'qa', QA[1])
        provenance = json.loads((qa / 'KIT_PROVENANCE.json').read_text(encoding='utf-8'))
        if set(provenance) != set(TOOLS):
            raise ValueError('Unexpected QA specialist inventory')
        roots = {}
        for tool in TOOLS:
            row = provenance[tool]
            roots[tool] = verified_extract(resolve_pinned_kit(repo, row['filename'], row['sha256']), work / tool, row['sha256'])
        for tool, root in roots.items():
            subprocess.run([sys.executable, str(qa / 'verify.py'), tool, str(root)], cwd=qa, check=True, timeout=180)
        if local_tests:
            root = verified_extract(repo / 'local' / LOCAL[0], work / 'local', LOCAL[1])
            subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-q'], cwd=root, check=True, timeout=180)
        print('Production QA passed; no native import or live model tested.', flush=True)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--local-tests', action='store_true')
    args = parser.parse_args()
    run(args.repo.resolve(), args.local_tests)
