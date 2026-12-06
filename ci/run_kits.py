"""Validate unpacked RP-AICE kits and optionally run their own regression tests."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = 'MANIFEST.sha256'

def sha(data):
    return hashlib.sha256(data).hexdigest()

def read_manifest(root):
    root = Path(root)
    if root.is_symlink() or not root.is_dir():
        raise ValueError(f'Invalid kit root: {root}')
    manifest = root / MANIFEST
    if manifest.is_symlink() or not manifest.is_file():
        raise ValueError(f'Missing regular manifest: {root}')
    listed, folded = {}, set()
    for line in manifest.read_text(encoding='utf-8').splitlines():
        match = re.fullmatch(r'([0-9a-f]{64})  (.+)', line)
        if not match:
            raise ValueError(f'Invalid manifest row: {line!r}')
        digest, name = match.groups()
        p = PurePosixPath(name)
        if (p.is_absolute() or p.as_posix() != name or '..' in p.parts or
                '\\' in name or ':' in name or name == MANIFEST or
                name.casefold() in folded or p.suffix.lower() == '.zip'):
            raise ValueError(f'Unsafe or duplicate path: {name}')
        listed[name] = digest
        folded.add(name.casefold())
    actual = set()
    for path in root.rglob('*'):
        if path.is_symlink():
            raise ValueError(f'Symlink rejected: {path}')
        if path.is_file():
            actual.add(path.relative_to(root).as_posix())
        elif not path.is_dir():
            raise ValueError(f'Non-regular member: {path}')
    if actual != set(listed) | {MANIFEST}:
        raise ValueError(f'Inventory mismatch: missing={sorted(set(listed)-actual)}, extra={sorted(actual-set(listed)-{MANIFEST})}')
    for name, digest in listed.items():
        if sha((root / name).read_bytes()) != digest:
            raise ValueError(f'Member digest mismatch: {name}')
    return listed

def verify_kit(root, pin):
    listed = read_manifest(root)
    if sha((root / MANIFEST).read_bytes()) != pin['manifest_sha256']:
        raise ValueError('Pinned manifest digest mismatch')
    if len(listed) + 1 != pin['members']:
        raise ValueError('Pinned member count mismatch')
    if (root / 'VERSION.txt').read_text(encoding='utf-8').splitlines()[0] != pin['version']:
        raise ValueError('Pinned version mismatch')
    for name in ('AGENT.md', 'PROJECT_INSTRUCTIONS.txt', 'README.md'):
        if name not in listed:
            raise ValueError(f'Missing entry point: {name}')
    return listed

def check_inventory(folder, pins):
    actual = {p.name for p in folder.iterdir()}
    if actual != set(pins) or any(p.is_symlink() or not p.is_dir() for p in folder.iterdir()):
        raise ValueError(f'Kit inventory mismatch: missing={sorted(set(pins)-actual)} extra={sorted(actual-set(pins))}')

def compare_manifests(before, after):
    return [{'path': name, 'before_sha256': before.get(name), 'after_sha256': after.get(name)}
            for name in sorted(set(before) | set(after)) if before.get(name) != after.get(name)]

def shared_module_inventory(manifests):
    """Group same-path Python files by exact hash, not by presumed compatibility."""
    paths = {}
    for kit, manifest in sorted(manifests.items()):
        for path, digest in manifest.items():
            if PurePosixPath(path).suffix == '.py':
                paths.setdefault(path, {}).setdefault(digest, []).append(kit)
    results = []
    for path, variants in sorted(paths.items()):
        present = {kit for kits in variants.values() for kit in kits}
        if len(present) < 2:
            continue
        results.append({'path': path,
                        'variants': [{'sha256': digest, 'kits': kits} for digest, kits in sorted(variants.items())],
                        'absent_from': sorted(set(manifests) - present)})
    return results


def shared_module_report(folder, pins):
    check_inventory(folder, pins)
    manifests = {name: verify_kit(folder / name, pin) for name, pin in sorted(pins.items())}
    return {'kits': sorted(manifests), 'shared_paths': shared_module_inventory(manifests),
            'note': 'Same relative Python path and exact bytes only. No semantic equivalence, dependency or runtime certification.'}


def classify(code, output):
    counts = re.findall(r'^Ran (\d+) tests? in [0-9.]+s\s*$', output, re.M)
    count = int(counts[-1]) if counts else 0
    final = output.strip().splitlines()[-1] if output.strip() else ''
    summary = re.fullmatch(r'(OK|FAILED)(?: \(([^()]+)\))?', final)
    details = summary.group(2) or '' if summary else ''
    skipped_match = re.search(r'(?:^|, )skipped=(\d+)(?:, |$)', details)
    skipped = int(skipped_match.group(1)) if skipped_match else 0
    if code:
        return 'failed', count, skipped
    if summary and summary.group(1) == 'OK' and count > skipped and (not details or re.fullmatch(r'skipped=\d+', details)):
        return 'passed', count, skipped
    return 'incomplete', count, skipped

def run_one(folder, name, pin, timeout, logs, integrity_only):
    row = {'kit': name, 'version': pin['version'], 'status': 'error', 'tests': 0, 'skipped': 0, 'members': 0}
    log = logs / (name + '.log')
    try:
        root = folder / name
        row['members'] = len(verify_kit(root, pin)) + 1
        test_dir = 'tools/tests' if name in ('JAICE', 'SPAICE') else 'tests'
        if not (root / test_dir).is_dir():
            raise ValueError('Missing test directory')
        if integrity_only:
            row['status'] = 'verified'
            return row
        # Execute tests in a disposable copy so caches/generated files cannot corrupt the kit.
        with tempfile.TemporaryDirectory(prefix='rp-aice-kit-') as d:
            work = Path(d) / name
            shutil.copytree(root, work)
            result = subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', test_dir, '-v'], cwd=work, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding='utf-8', errors='replace', timeout=timeout)
            log.write_text(result.stdout, encoding='utf-8')
            row['status'], row['tests'], row['skipped'] = classify(result.returncode, result.stdout)
            if row['skipped']:
                row['skip_details'] = [line for line in result.stdout.splitlines() if re.search(r" \.\.\. skipped ", line)]
    except subprocess.TimeoutExpired as e:
        raw = e.stdout or b''
        log.write_text(raw.decode('utf-8', 'replace') if isinstance(raw, bytes) else raw, encoding='utf-8')
        row['status'] = 'timeout'
    except (OSError, ValueError, RuntimeError) as e:
        row['detail'] = str(e)
    return row

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--kits', type=Path, default=ROOT / 'kits')
    p.add_argument('--report', type=Path, default=Path('kit-report'))
    p.add_argument('--workers', type=int, default=2, choices=range(1, 5))
    p.add_argument('--timeout', type=int, default=180)
    p.add_argument('--integrity-only', action='store_true')
    p.add_argument('--only', action='append', help='Exact kit directory name; may be repeated')
    p.add_argument('--compare', type=Path, nargs=2, metavar=('BEFORE', 'AFTER'), help='Verify and compare two kit directories without executing them')
    p.add_argument('--shared-modules', action='store_true', help='Inventory same-path Python files across all verified kits without executing them')
    args = p.parse_args()
    if args.shared_modules and (args.compare or args.integrity_only or args.only):
        p.error('--shared-modules requires the complete inventory and cannot be combined with --compare, --integrity-only or --only')
    if args.compare:
        before, after = args.compare
        changes = compare_manifests(read_manifest(before), read_manifest(after))
        print(json.dumps({'before_manifest_sha256': sha((before/MANIFEST).read_bytes()), 'after_manifest_sha256': sha((after/MANIFEST).read_bytes()), 'changes': changes}, indent=2))
        return 1 if changes else 0
    if args.timeout <= 0:
        p.error('--timeout must be positive')
    pins = json.loads(Path(__file__).with_name('KIT_PINS.json').read_text(encoding='utf-8'))
    if args.shared_modules:
        print(json.dumps(shared_module_report(args.kits, pins), indent=2))
        return 0
    check_inventory(args.kits, pins)
    if args.only and not set(args.only) <= set(pins):
        p.error('Unknown kit directory')
    selected = {n: h for n,h in pins.items() if not args.only or n in args.only}
    args.report.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        jobs = [pool.submit(run_one, args.kits, n, h, args.timeout, args.report, args.integrity_only) for n,h in sorted(selected.items())]
        results = []
        for job in jobs:
            row = job.result()
            results.append(row)
            print(row, flush=True)
    (args.report / 'results.json').write_text(json.dumps(results, indent=2)+'\n', encoding='utf-8')
    expected = 'verified' if args.integrity_only else 'passed'
    return 0 if all(r['status'] == expected for r in results) else 1

if __name__ == '__main__':
    sys.exit(main())
