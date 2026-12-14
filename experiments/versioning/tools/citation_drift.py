#!/usr/bin/env python3
"""Measure what happens to evidence citations when code moves (researcher D1).

For every evidence entry (path, lines, quote) in before.jsonl / after.jsonl, look for the same quote in the
same path at a later SHA: before -> after (one commit) and after -> discovery SHA (many months).
Outcome per citation: same_line | moved (quote found on other line(s)) | quote_gone | file_gone.
Run: .venv/bin/python -I experiments/versioning/tools/citation_drift.py
"""
import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from evlib import EVOL, VROOT, git_show, norm, read_jsonl  # noqa: E402

DISCOVERY = {"actual": "20b629eb05a7dcecb9543621228fee1b93347bbf", "pocketbase": "7f2773ec234b62d0b80ca47c508397cb3d0da3ea"}


def fate(repo, sha, e):
    src = git_show(repo, sha, e["path"])
    if src is None:
        return "file_gone"
    q = norm(e["quote"])
    hits = [i + 1 for i, line in enumerate(src) if q in norm(line)]
    if not hits:
        return "quote_gone"
    return "same_line" if int(e["lines"].split("-")[0]) in hits else "moved"


def main():
    out = {}
    for repo, disc in DISCOVERY.items():
        change = json.loads((EVOL / repo / "change.json").read_text())
        for side, target, label in (("before", change["after_sha"], "before->after (1 commit)"),
                                    ("after", disc, "after->discovery sha")):
            c, per_stmt = collections.Counter(), {}
            for o in read_jsonl(EVOL / repo / f"{side}.jsonl"):
                fates = [fate(repo, target, e) for e in o["evidence"]]
                c.update(fates)
                per_stmt[o["id"]] = fates
            lost = sorted(i for i, f in per_stmt.items() if all(x in ("quote_gone", "file_gone") for x in f))
            partly = sorted(i for i, f in per_stmt.items() if any(x in ("quote_gone", "file_gone") for x in f) and i not in lost)
            out[f"{repo} {label}"] = dict(citations=sum(c.values()), **c, statements=len(per_stmt),
                                          statements_all_citations_lost=lost, statements_some_citations_lost=partly)
            print(f"{repo:10s} {label:26s}", dict(c), "| all lost:", lost, "| some lost:", partly)
    (VROOT / "results" / "citation_drift.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
