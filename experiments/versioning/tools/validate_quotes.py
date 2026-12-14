#!/usr/bin/env python3
"""Validate every evidence quote of the evolution data with `git show <sha>:<path>` (researcher D1).

Checks before.jsonl / after.jsonl (sha from the observation, must equal change.json's before/after sha)
and bugfix.json (sha per evidence entry). Also checks envelope fields and consistency of expected_diff.json
with the two files. Writes evolution/validation.json. Exit code 1 on any failure.
Run: .venv/bin/python -I experiments/versioning/tools/validate_quotes.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from evlib import EVOL, check_evidence, read_jsonl  # noqa: E402

REQ = ["id", "repo", "sha", "claim", "evidence", "epistemic", "intent", "researcher"]


def main():
    report, failed = {}, False
    for d in sorted(p for p in EVOL.iterdir() if p.is_dir()):
        repo = d.name
        change = json.loads((d / "change.json").read_text())
        exp = json.loads((d / "expected_diff.json").read_text())
        stats = dict(evidence=0, exact=0, missing=0, bad_file=0, bad_range=0, schema_errors=0)
        problems = []
        sides = {}
        for side, sha in (("before", change["before_sha"]), ("after", change["after_sha"])):
            rows = read_jsonl(d / f"{side}.jsonl")
            sides[side] = {r["id"]: r for r in rows}
            stats[side] = len(rows)
            for r in rows:
                if [k for k in REQ if k not in r] or r["sha"] != sha or r["repo"] != repo or not r["evidence"]:
                    stats["schema_errors"] += 1
                    problems.append(f"{side} {r.get('id')}: envelope error")
                for e in r["evidence"]:
                    res = check_evidence(repo, sha, e)
                    stats["evidence"] += 1
                    stats[res] += 1
                    if res != "exact":
                        problems.append(f"{side} {r['id']}: {res} {e['path']}:{e['lines']} :: {e['quote'][:70]}")
        bug = json.loads((d / "bugfix.json").read_text())
        stats["bugfix_evidence"] = len(bug["evidence"])
        for e in bug["evidence"]:
            res = check_evidence(repo, e["sha"], e)
            stats["evidence"] += 1
            stats[res] += 1
            if res != "exact":
                problems.append(f"bugfix: {res} {e['sha'][:8]} {e['path']}:{e['lines']} :: {e['quote'][:70]}")
        # expected_diff consistency (mechanical part only)
        b, a = set(sides["before"]), set(sides["after"])
        added = {x["id"] for x in exp["added"]}
        removed = {x["id"] for x in exp["removed"]}
        modified = {x["id"] for x in exp["modified"]}
        same_claim = {i for i in b & a if sides["before"][i]["claim"] == sides["after"][i]["claim"]}
        checks = {
            "added == after - before": added == a - b,
            "removed == before - after": removed == b - a,
            "modified == shared ids whose claim text differs": modified == (b & a) - same_claim,
            "keeps_identity == before & after": set(exp["keeps_identity"]) == b & a,
            "counts match": exp["counts"]["before"] == len(b) and exp["counts"]["after"] == len(a)
                            and exp["counts"]["added"] == len(added) and exp["counts"]["modified"] == len(modified)
                            and exp["counts"]["unchanged"] == len(same_claim),
        }
        for k, v in checks.items():
            if not v:
                problems.append(f"expected_diff inconsistent: {k}")
        ok = not problems
        failed |= not ok
        report[repo] = dict(stats=stats, expected_diff_checks=checks, problems=problems)
        print(repo, json.dumps(stats))
        for p in problems:
            print("   ", p)
    (EVOL / "validation.json").write_text(json.dumps(report, indent=1) + "\n")
    print("RESULT:", "FAIL" if failed else "all quotes exact, expected_diff consistent")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
