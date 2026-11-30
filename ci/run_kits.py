"""Run pinned specialist regression suites independently; no paid services."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from run_ci import verified_extract


def git_digest(data):
    return hashlib.sha256(b'blob ' + str(len(data)).encode('ascii') + b'\0' + data).hexdigest()


def check_inventory(folder, pins):
    actual = {p.name for p in folder.glob('*.zip') if p.is_file()}
    if actual != set(pins):
        raise ValueError(f'Kit inventory mismatch: missing={sorted(set(pins)-actual)} extra={sorted(actual-set(pins))}')


def classify(code, output):
    counts = re.findall(r'^Ran (\d+) tests? in [0-9.]+s\s*$', output, re.M)
    count = int(counts[-1]) if counts else 0
    if code != 0:
        return 'failed', count
    if not count or not re.search(r'^OK\s*$', output, re.M):
        return 'incomplete', count
    return 'passed', count


def run_one(folder, name, pin, timeout, logs, integrity_only):
    row = {'archive': name, 'status': 'error', 'tests': 0, 'members': 0}
    log = logs / (name + '.log')
    try:
        data = (folder / name).read_bytes()
        if git_digest(data) != pin:
            raise ValueError('Pinned Git blob SHA-256 mismatch')
        with tempfile.TemporaryDirectory(prefix='rp-aice-kit-') as d:
            root = verified_extract(folder / name, Path(d), hashlib.sha256(data).hexdigest())
            row['members'] = sum(p.is_file() for p in root.rglob('*')) - 1
            test_dir = 'tools/tests' if name.split(' ')[0] in ('JAICE', 'SPAICE') else 'tests'
            if not (root / test_dir).is_dir():
                raise ValueError('Missing test directory')
            expected_version = name.removesuffix('.zip').split(' V ', 1)[1]
            if (root / 'VERSION.txt').read_text(encoding='utf-8').splitlines()[0] != 'V ' + expected_version:
                raise ValueError('Archive version differs from VERSION.txt')
            if integrity_only:
                row['status'] = 'verified'
                return row
            try:
                p = subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', test_dir, '-q'], cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding='utf-8', errors='replace', timeout=timeout)
                log.write_text(p.stdout, encoding='utf-8')
                row['status'], row['tests'] = classify(p.returncode, p.stdout)
            except subprocess.TimeoutExpired as e:
                raw = e.stdout or b''
                log.write_text(raw.decode('utf-8', 'replace') if isinstance(raw, bytes) else raw, encoding='utf-8')
                row['status'] = 'timeout'
    except (OSError, ValueError, RuntimeError) as e:
        row['detail'] = str(e)
    return row


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--kits', type=Path, default=Path(__file__).resolve().parents[1] / 'kits')
    p.add_argument('--report', type=Path, default=Path('kit-report'))
    p.add_argument('--workers', type=int, default=2, choices=range(1, 5))
    p.add_argument('--timeout', type=int, default=180)
    p.add_argument('--integrity-only', action='store_true')
    p.add_argument('--only', action='append', help='Exact kit prefix; may be repeated')
    args = p.parse_args()
    if args.timeout <= 0:
        p.error('--timeout must be positive')
    pins = json.loads(Path(__file__).with_name('KIT_PINS.json').read_text(encoding='utf-8'))
    check_inventory(args.kits, pins)
    selected = {n: h for n, h in pins.items() if not args.only or n.split(' ')[0] in args.only}
    if args.only and set(args.only) != {n.split(' ')[0] for n in selected}:
        p.error('Unknown kit prefix')
    args.report.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(run_one, args.kits, n, h, args.timeout, args.report, args.integrity_only) for n,h in sorted(selected.items())]
        results = []
        for f in futures:
            row = f.result()
            results.append(row)
            print(row, flush=True)
    (args.report / 'results.json').write_text(json.dumps(results, indent=2)+'\n', encoding='utf-8')
    expected = 'verified' if args.integrity_only else 'passed'
    return 0 if all(r['status'] == expected for r in results) else 1


if __name__ == '__main__':
    sys.exit(main())
