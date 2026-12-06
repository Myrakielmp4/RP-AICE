"""Read-only privacy triage of reachable Git history; output counts, never matches."""
import argparse
from collections import Counter
import hashlib
import io
import json
import re
import subprocess
import zipfile

MAX_MEMBER = 32 * 1024 * 1024
MAX_ARCHIVE = 128 * 1024 * 1024
MAX_DEPTH = 3
PATTERNS = {
    "drive_resource": re.compile(rb'https?://(?:drive|docs)\.google\.com/(?:[A-Za-z0-9_./-]*?(?:folders/|/d/)[A-Za-z0-9_-]{10,}|open\?id=[A-Za-z0-9_-]{10,})', re.I),
    "github_token_shape": re.compile(rb'\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})\b'),
    "api_key_shape": re.compile(rb'\b(?:sk-(?:proj-|svcacct-)?[A-Za-z0-9_-]{30,}|AIza[A-Za-z0-9_-]{35}|AKIA[A-Z0-9]{16})\b'),
    "private_key_header": re.compile(rb'-----BEGIN (?:RSA |EC |OPENSSH |DSA |ENCRYPTED )?PRIVATE KEY-----'),
    "local_user_path": re.compile(rb'(?:[A-Z]:[\\/]+Users[\\/]+|/home/|/Users/)[A-Za-z0-9_.-]+[\\/]', re.I),
}
EXPORT_PATH = re.compile(rb'(?:^|/)(?:personal[-_ ]?exports?|private[-_ ]?exports?|creator[-_ ]?exports?|exports?|personal[-_ ]?sources?)(?:/|$)', re.I)


def inspect_text(data, stats, unique):
    for category, pattern in PATTERNS.items():
        matches = list(pattern.finditer(data))
        if matches:
            stats[category + "_items"] += 1
            stats[category + "_matches"] += len(matches)
            for match in matches:
                unique.setdefault(category, set()).add(hashlib.sha256(match.group()).digest())


def inspect(data, stats, unique, depth=0, budget=None):
    if budget is None:
        budget = [MAX_ARCHIVE]
    stats["items_examined"] += 1
    if not data.startswith((b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08")):
        inspect_text(data, stats, unique)
        return
    stats["zip_containers"] += 1
    if depth >= MAX_DEPTH:
        stats["unexamined"] += 1
        return
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            for entry in archive.infolist():
                if entry.is_dir():
                    continue
                stats["archive_members"] += 1
                name = entry.filename.encode("utf-8", "replace")
                inspect_text(name, stats, unique)
                if EXPORT_PATH.search(name):
                    stats["archive_export_path_candidates"] += 1
                if entry.file_size > MAX_MEMBER or entry.file_size > budget[0]:
                    stats["unexamined"] += 1
                    continue
                budget[0] -= entry.file_size
                try:
                    inspect(archive.read(entry), stats, unique, depth + 1, budget)
                except (RuntimeError, ValueError, OSError, NotImplementedError, zipfile.BadZipFile):
                    stats["unexamined"] += 1
    except (RuntimeError, ValueError, OSError, NotImplementedError, zipfile.BadZipFile):
        stats["unexamined"] += 1


def git(*args):
    return subprocess.check_output(["git", *args])


def audit():
    if git("rev-parse", "--is-shallow-repository").strip() != b"false":
        raise RuntimeError("History audit requires a non-shallow clone")
    current = {row.split(b"\t", 1)[0].split()[2] for row in git("ls-tree", "-r", "-z", "HEAD").split(b"\0") if row}
    objects = {}
    for row in git("rev-list", "--objects", "--all", "HEAD").splitlines():
        oid, _, path = row.partition(b" ")
        objects[oid] = path
    stats = {"current": Counter(), "historical_only": Counter()}
    unique = {"current": {}, "historical_only": {}}
    with subprocess.Popen(["git", "cat-file", "--batch"], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as process:
        for oid, path in objects.items():
            process.stdin.write(oid + b"\n")
            process.stdin.flush()
            header = process.stdout.readline().split()
            if len(header) != 3 or header[0] != oid:
                raise RuntimeError("Git object could not be read")
            kind, size = header[1], int(header[2])
            group = "current" if oid in current else "historical_only"
            counter = stats[group]
            if size > MAX_MEMBER:
                remaining = size
                while remaining:
                    chunk = process.stdout.read(min(remaining, 1024 * 1024))
                    if not chunk:
                        raise RuntimeError("Truncated Git object")
                    remaining -= len(chunk)
                if kind in (b"blob", b"commit"):
                    counter["unexamined"] += 1
            else:
                data = process.stdout.read(size)
                if len(data) != size:
                    raise RuntimeError("Truncated Git object")
                if kind in (b"blob", b"commit"):
                    counter["git_" + kind.decode() + "s"] += 1
                    if EXPORT_PATH.search(path):
                        counter["git_export_path_candidates"] += 1
                    inspect_text(path, counter, unique[group])
                    inspect(data, counter, unique[group])
            if process.stdout.read(1) != b"\n":
                raise RuntimeError("Invalid Git object terminator")
        process.stdin.close()
        if process.wait():
            raise RuntimeError("Git object reader failed")
    for group, categories in unique.items():
        for category, digests in categories.items():
            stats[group][category + "_distinct"] = len(digests)
    return {
        "reachable_commits": int(git("rev-list", "--count", "--all", "HEAD")),
        "reachable_objects": len(objects),
        "current": dict(sorted(stats["current"].items())),
        "historical_only": dict(sorted(stats["historical_only"].items())),
        "limits": "Heuristic byte and ZIP scan; not semantic review, access verification, OCR, or unreachable-object audit.",
    }


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    result = audit()
    print(json.dumps(result, indent=2))
    raise SystemExit(2 if any(result[g].get("unexamined", 0) for g in ("current", "historical_only")) else 0)
