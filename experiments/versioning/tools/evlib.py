"""Shared helpers for the Phase 5 evolution data (researcher D1).

Reads file contents ONLY through `git show <sha>:<path>` on the researcher's own blobless
clones under experiments/versioning/repos/. No upstream code is executed.
"""
import functools
import json
import re
import subprocess
from pathlib import Path

VROOT = Path(__file__).resolve().parent.parent          # experiments/versioning
REPOS = VROOT / "repos"
EVOL = VROOT / "evolution"

norm = lambda s: re.sub(r"\s+", " ", s).strip()


@functools.lru_cache(maxsize=None)
def git_show(repo: str, sha: str, path: str):
    """Return the file's lines at <sha>, or None if it does not exist there."""
    r = subprocess.run(
        ["git", "-c", "core.hooksPath=/dev/null", "-C", str(REPOS / repo), "show", f"{sha}:{path}"],
        capture_output=True,
    )
    if r.returncode != 0:
        return None
    return r.stdout.decode("utf-8", errors="replace").splitlines()


def locate(repo, sha, path, quote, near=None):
    """Find the 1-based line of a single-line verbatim quote. `near` picks the closest occurrence."""
    src = git_show(repo, sha, path)
    if src is None:
        raise SystemExit(f"no file {repo}@{sha[:8]}:{path}")
    q = norm(quote)
    hits = [i + 1 for i, line in enumerate(src) if q in norm(line)]
    if not hits:
        raise SystemExit(f"QUOTE NOT FOUND {repo}@{sha[:8]}:{path} :: {quote}")
    if near is None:
        if len(hits) > 1:
            raise SystemExit(f"ambiguous quote ({hits}) {repo}@{sha[:8]}:{path} :: {quote}")
        return hits[0]
    return min(hits, key=lambda h: abs(h - near))


def check_evidence(repo, sha, e):
    """Independent re-check used by validate_quotes.py: 'exact' | 'missing' | 'bad_file' | 'bad_range'."""
    src = git_show(repo, sha, e["path"])
    if src is None:
        return "bad_file"
    m = re.fullmatch(r"(\d+)(?:-(\d+))?", str(e.get("lines", "")))
    if not m:
        return "bad_range"
    a, b = int(m[1]), int(m[2] or m[1])
    if a < 1 or b < a or b > len(src):
        return "bad_range"
    q = norm(e.get("quote", ""))
    if not q or len(e["quote"]) > 200:
        return "missing"
    return "exact" if q in norm("\n".join(src[a - 1:b])) else "missing"


def read_jsonl(p):
    return [json.loads(l) for l in Path(p).read_text().splitlines() if l.strip()]


def write_jsonl(p, rows):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
