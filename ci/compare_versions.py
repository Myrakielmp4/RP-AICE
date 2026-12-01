"""Read-only, digest-pinned specialist archive comparison and explicit review gate."""
import argparse
from collections import Counter, defaultdict
from contextlib import redirect_stdout
import difflib
from decimal import Decimal, InvalidOperation
import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile
import zipfile

from run_ci import verified_extract

DIGEST = re.compile(r'[0-9a-f]{64}\Z')
TEXT_SUFFIXES = {'.md', '.txt', '.py', '.js', '.lua', '.luau', '.json', '.yaml', '.yml', '.html', '.css', '.xml', '.toml', '.example'}


def strict_json(data):
    def pairs(items):
        result = {}
        for k, v in items:
            if k in result:
                raise ValueError(f'Duplicate JSON key: {k}')
            result[k] = v
        return result
    def constant(value):
        raise ValueError(f'Nonstandard JSON constant: {value}')
    return json.loads(data, object_pairs_hook=pairs, parse_constant=constant, parse_float=Decimal)


def load_review(path):
    return strict_json(path.read_text(encoding='utf-8'))


def categories(path):
    p = Path(path.lower())
    words = p.as_posix()
    result = []
    for label, terms in {
        'template': ('template',), 'scoring': ('scor', 'rubric', 'benchmark'),
        'instructions': ('agent.md', 'project_instructions', 'rules/', 'skills/', 'core.md'),
        'guidelines': ('guideline', 'policy'), 'mechanics': ('mechanic', 'awse', 'simulation', 'dynamic_state', 'advanced_state'),
        'dependencies': ('dependenc', 'requirements', 'pyproject', 'package.json', 'lockfile', 'resource'),
        'validation': ('validat', 'audit', 'lint', 'retention', 'final_package', 'context_ledger'),
        'tests': ('tests/', 'test_'), 'metadata': ('version.txt', 'changelog.md'),
    }.items():
        if any(t in words for t in terms):
            result.append(label)
    if p.suffix in {'.py', '.js', '.lua', '.luau'}:
        result.append('code')
    return result or ['other']


def inventory(archive, digest, destination):
    if not isinstance(digest, str) or not DIGEST.fullmatch(digest):
        raise ValueError('Expected lowercase SHA-256 digest')
    with redirect_stdout(sys.stderr):
        root = verified_extract(archive, destination, digest)
    version_file = root / 'VERSION.txt'
    if not version_file.is_file():
        raise ValueError('Missing VERSION.txt')
    lines = version_file.read_text(encoding='utf-8').splitlines()
    if not lines or not lines[0].startswith('V ') or not lines[0][2:].strip():
        raise ValueError('Invalid VERSION.txt')
    version = lines[0][2:]
    suffix = f' V {version}.zip'
    if not archive.name.endswith(suffix) or not archive.name[:-len(suffix)]:
        raise ValueError('Archive filename does not match VERSION.txt')
    name = archive.name[:-len(suffix)]
    files = {p.relative_to(root).as_posix(): p for p in root.rglob('*') if p.is_file() and p != root / 'MANIFEST.sha256'}
    hashes = {path: hashlib.sha256(p.read_bytes()).hexdigest() for path, p in files.items()}
    # Recheck extracted inventory in case the host filesystem normalized a ZIP path.
    declared = dict((line.split('  ', 1)[1], line.split('  ', 1)[0])
                    for line in (root / 'MANIFEST.sha256').read_text(encoding='utf-8').splitlines())
    if declared != hashes:
        raise ValueError('Extracted inventory differs from verified manifest')
    return {'filename': archive.name, 'sha256': digest, 'kit': name, 'root': root.relative_to(destination).as_posix(), 'version': version, 'files': len(files)}, files, hashes


def json_delta(before, after):
    counts = Counter()
    examples = []
    def record(path, kind):
        counts[kind] += 1
        if len(examples) < 100:
            examples.append({'path': path, 'kind': kind})
    def keypath(path, key):
        return path + '/' + str(key).replace('~', '~0').replace('/', '~1')
    def walk(a, b, path):
        if type(a) is not type(b):
            record(path, 'type_changed')
        elif isinstance(a, dict):
            for k in sorted(a.keys() | b.keys()):
                p = keypath(path, k)
                if k not in a: record(p, 'added')
                elif k not in b: record(p, 'removed')
                else: walk(a[k], b[k], p)
        elif isinstance(a, list):
            for i in range(max(len(a), len(b))):
                p = keypath(path, i)
                if i >= len(a): record(p, 'added')
                elif i >= len(b): record(p, 'removed')
                else: walk(a[i], b[i], p)
        elif a != b:
            record(path, 'value_changed')
    try:
        walk(strict_json(before), strict_json(after), '')
    except (ValueError, UnicodeError, RecursionError, InvalidOperation):
        return {'status': 'unavailable', 'reason': 'Invalid, ambiguous or excessively nested JSON'}
    return {'status': 'compared', 'counts': dict(sorted(counts.items())), 'examples': examples, 'truncated': sum(counts.values()) > len(examples)}


def diagnostics(path, before, after):
    if max(len(before), len(after)) > 262144:
        return {'diagnostic_status': 'size_limit'}
    suffix = Path(path).suffix.lower()
    result = {}
    if suffix == '.json':
        result['json_delta'] = json_delta(before, after)
    if suffix in TEXT_SUFFIXES:
        try:
            a = before.decode('utf-8').splitlines()
            b = after.decode('utf-8').splitlines()
        except UnicodeError:
            return result | {'text_delta': {'status': 'not_utf8'}}
        if max(len(a), len(b)) > 4000:
            return result | {'text_delta': {'status': 'line_limit', 'before_lines': len(a), 'after_lines': len(b)}}
        removed = added = 0
        for tag, i, j, k, l in difflib.SequenceMatcher(None, a, b).get_opcodes():
            if tag != 'equal':
                removed += j-i
                added += l-k
        result['text_delta'] = {'status': 'compared', 'before_lines': len(a), 'after_lines': len(b), 'removed_lines': removed, 'added_lines': added}
    return result


def check_review(review, old, new, changes):
    if review is None:
        return {}
    if not isinstance(review, dict) or set(review) != {'baseline_sha256', 'candidate_sha256', 'changes'}:
        raise ValueError('Invalid review object')
    if review['baseline_sha256'] != old['sha256'] or review['candidate_sha256'] != new['sha256']:
        raise ValueError('Review archive digest mismatch')
    if not isinstance(review['changes'], list):
        raise ValueError('Review changes must be a list')
    indexed = {r['path']: r for r in changes}
    approvals = {}
    for item in review['changes']:
        if not isinstance(item, dict) or set(item) != {'path', 'before_sha256', 'after_sha256', 'reason'}:
            raise ValueError('Invalid approval row')
        p = item['path']
        if not isinstance(p, str) or p not in indexed or p in approvals:
            raise ValueError('Unknown or duplicate approved path')
        if any(item[k] != indexed[p][k] for k in ('before_sha256','after_sha256')):
            raise ValueError(f'Review file digest mismatch: {p}')
        if not isinstance(item['reason'], str) or not item['reason'].strip():
            raise ValueError(f'Missing review reason: {p}')
        approvals[p] = item['reason']
    return approvals


def compare(baseline, baseline_sha256, candidate, candidate_sha256, review=None):
    with tempfile.TemporaryDirectory(prefix='rp-aice-diff-') as tmp:
        work = Path(tmp)
        old, before, h1 = inventory(Path(baseline), baseline_sha256, work / 'baseline')
        new, after, h2 = inventory(Path(candidate), candidate_sha256, work / 'candidate')
        if (old['kit'], old['root']) != (new['kit'], new['root']):
            raise ValueError('Archives do not share the same kit identity and root')
        summary = {k: 0 for k in ('unchanged', 'modified', 'removed', 'added')}
        changes = []
        removed, added = defaultdict(list), defaultdict(list)
        for p in sorted(h1.keys() | h2.keys()):
            a, b = h1.get(p), h2.get(p)
            if a == b:
                summary['unchanged'] += 1
                continue
            kind = 'added' if a is None else 'removed' if b is None else 'modified'
            summary[kind] += 1
            row = {'path': p, 'kind': kind, 'categories': categories(p), 'before_sha256': a, 'after_sha256': b,
                   'before_bytes': before[p].stat().st_size if a is not None else None,
                   'after_bytes': after[p].stat().st_size if b is not None else None}
            if kind == 'removed': removed[a].append(p)
            elif kind == 'added': added[b].append(p)
            else: row.update(diagnostics(p, before[p].read_bytes(), after[p].read_bytes()))
            changes.append(row)
        approvals = check_review(review, old, new, changes)
        for row in changes:
            row['reviewed'] = row['path'] in approvals
            if row['reviewed']:
                row['reason'] = approvals[row['path']]
        # Unambiguous exact-byte moves are hints, never automatic approval.
        hints = [{'from': removed[h][0], 'to': added[h][0]} for h in sorted(removed.keys() & added.keys()) if len(removed[h]) == len(added[h]) == 1]
        pending = len(changes) - len(approvals)
        status = 'unchanged' if not changes else 'review_required' if pending else 'reviewed'
        return {'schema_version': 1, 'baseline': old, 'candidate': new, 'status': status, 'summary': summary,
                'pending_review': pending, 'changes': changes, 'rename_hints': hints,
                'scope': 'Byte inventory and diagnostic hints only; no semantic, runtime or native import certification.'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('baseline', type=Path)
    p.add_argument('candidate', type=Path)
    p.add_argument('--baseline-sha256', required=True)
    p.add_argument('--candidate-sha256', required=True)
    p.add_argument('--review', type=Path)
    args = p.parse_args()
    try:
        report = compare(args.baseline, args.baseline_sha256, args.candidate, args.candidate_sha256, load_review(args.review) if args.review else None)
    except (OSError, ValueError, RuntimeError, zipfile.BadZipFile, RecursionError) as e:
        print(json.dumps({'status':'error','detail':str(e)}, ensure_ascii=True), flush=True)
        return 2
    print(json.dumps(report, indent=2, ensure_ascii=True), flush=True)
    return 1 if report['pending_review'] else 0


if __name__ == '__main__':
    sys.exit(main())
