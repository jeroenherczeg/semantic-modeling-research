#!/usr/bin/env python3
"""Mechanically validate observation envelopes against the pinned clones.

Checks: required fields, id prefix/uniqueness, sha matches manifest, file exists,
line range in bounds, and the verbatim quote occurs in the cited range (whitespace-normalised;
a +/-TOL line window is reported separately as 'near').
Usage: validate_observations.py <repo-key> [...]   (run with python3 -I)
"""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOL = 5
REQ = ["id", "repo", "sha", "claim", "evidence", "epistemic", "intent", "researcher"]
KINDS = {"doc", "test", "code", "api-schema", "comment", "changelog", "config"}
norm = lambda s: re.sub(r"\s+", " ", s).strip()

def main(keys):
    manifest = {r["key"]: r for r in json.loads((ROOT / "repositories/manifest.json").read_text())["repositories"]}
    summary = {}
    for key in keys:
        m = manifest[key]
        f = ROOT / "observations" / key / "observations.jsonl"
        stats = dict(observations=0, evidence=0, exact=0, near=0, quote_missing=0, bad_file=0, bad_range=0, schema_errors=0)
        problems, seen, cls = [], set(), {}
        for n, line in enumerate(f.read_text().splitlines(), 1):
            if not line.strip():
                continue
            try:
                o = json.loads(line)
            except json.JSONDecodeError as e:
                stats["schema_errors"] += 1; problems.append(f"line {n}: bad json {e}"); continue
            stats["observations"] += 1
            oid = o.get("id", f"line{n}")
            miss = [k for k in REQ if k not in o]
            if miss or oid in seen or not str(oid).startswith(m["prefix"] + "-") or o.get("sha") != m["sha"] \
               or o.get("epistemic") not in ("explicit", "inferred", "unknown"):
                stats["schema_errors"] += 1; problems.append(f"{oid}: envelope error missing={miss} sha_ok={o.get('sha') == m['sha']}")
            seen.add(oid)
            cls[o.get("epistemic")] = cls.get(o.get("epistemic"), 0) + 1
            ev = o.get("evidence") or []
            if not ev and o.get("epistemic") != "unknown":
                stats["schema_errors"] += 1; problems.append(f"{oid}: no evidence but not unknown")
            for e in ev:
                stats["evidence"] += 1
                p = ROOT / "repositories" / key / e.get("path", "")
                if not p.is_file() or ROOT / "repositories" / key not in p.resolve().parents:
                    stats["bad_file"] += 1; problems.append(f"{oid}: no file {e.get('path')}"); continue
                src = p.read_text(errors="replace").splitlines()
                mm = re.fullmatch(r"(\d+)(?:-(\d+))?", str(e.get("lines", "")))
                if not mm:
                    stats["bad_range"] += 1; problems.append(f"{oid}: bad lines {e.get('lines')!r}"); continue
                a, b = int(mm[1]), int(mm[2] or mm[1])
                if a < 1 or b < a or b > len(src):
                    stats["bad_range"] += 1; problems.append(f"{oid}: range {a}-{b} out of bounds ({len(src)}) {e['path']}"); continue
                q = norm(e.get("quote", ""))
                if not q:
                    stats["quote_missing"] += 1; problems.append(f"{oid}: empty quote {e['path']}:{a}-{b}"); continue
                if q in norm("\n".join(src[a - 1:b])):
                    stats["exact"] += 1
                elif q in norm("\n".join(src[max(0, a - 1 - TOL):b + TOL])):
                    stats["near"] += 1; problems.append(f"{oid}: quote only within +/-{TOL} lines {e['path']}:{a}-{b}")
                else:
                    stats["quote_missing"] += 1; problems.append(f"{oid}: QUOTE NOT FOUND {e['path']}:{a}-{b} :: {q[:80]}")
        stats["epistemic"] = cls
        summary[key] = dict(stats=stats, problems=problems)
        print(key, json.dumps(stats))
        for p in problems:
            print("   ", p)
    out = ROOT / "results" / "observation-validation.json"
    prev = json.loads(out.read_text()) if out.exists() else {}
    prev.update(summary)
    out.write_text(json.dumps(prev, indent=1))

if __name__ == "__main__":
    main(sys.argv[1:])
