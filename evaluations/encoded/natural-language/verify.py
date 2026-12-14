"""Mechanical verification of edits.json against the natural-language adapter.
For every edit: fresh Model in a temp dir, load the base data file, branch, apply, commit, diff.
Run from the workspace root:  .venv/bin/python evaluations/encoded/natural-language/verify.py
"""
import json
import os
import shutil
import sys
import tempfile
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
os.environ.setdefault("NL_EMBEDDINGS", "0")
sys.path.insert(0, os.path.join(ROOT, "models", "natural-language"))
from adapter import Model  # noqa: E402

BASE = {"discovery": os.path.join(ROOT, "models", "natural-language", "data", "discovery.jsonl"),
        "evolution-actual": os.path.join(HERE, "evolution", "actual", "before.jsonl"),
        "evolution-pocketbase": os.path.join(HERE, "evolution", "pocketbase", "before.jsonl")}


def key(f):
    return (f["kind"], tuple(f["units"]))


def main():
    edits = [json.loads(l) for l in open(os.path.join(ROOT, "evaluations", "blind", "edits.jsonl"), encoding="utf-8")]
    enc = json.load(open(os.path.join(HERE, "edits.json"), encoding="utf-8"))
    assert set(enc) == {e["eid"] for e in edits}
    results, base_findings = {}, {}
    for e in edits:
        eid = e["eid"]
        tmp = tempfile.mkdtemp(prefix="nl-verify-")
        r = {"op": e["op"], "dataset": e["dataset"], "obs": e["obs_id"]}
        try:
            m = Model(tmp, embeddings=False)
            m.load(BASE[e["dataset"]])
            if e["dataset"] not in base_findings:
                base_findings[e["dataset"]] = {key(f) for f in m.check()}
                r_base_err = [f for f in m.check() if f["severity"] == "error"]
                assert not r_base_err, r_base_err
            m.branch("proposal/" + eid)
            m.checkout("proposal/" + eid)
            affected = []
            for ch in enc[eid]:
                affected += m.apply(ch)
            m.commit(f"{eid}: {e['op']} {e['obs_id']}", {"eid": eid})
            d = m.diff("main", "proposal/" + eid)
            r["diff"] = Counter(x["kind"] for x in d)
            r["ok"] = bool(d)
            if not d:
                r["error"] = "empty diff"
            # content checks (not required for 'pass', reported)
            ids = m.units_for_observation(e["obs_id"])
            if e["op"] == "remove":
                r["claim_verbatim"] = not ids
            else:
                prim = [u for u in ids if m.get(u)["kind"] in ("assertion", "question")]
                r["claim_verbatim"] = len(prim) == 1 and m.get(prim[0])["text"] == e["new_claim"]
            new = [f for f in m.check() if key(f) not in base_findings[e["dataset"]]]
            r["new_findings"] = dict(Counter(f"{f['severity']}:{f['kind']}" for f in new))
            r["new_errors"] = [f for f in new if f["severity"] == "error"]
            r["new_warnings"] = [f["units"] for f in new if f["severity"] == "warning"]
            r["stale"] = sorted({f["units"][0] for f in new if f["kind"] == "stale-link"})
        except Exception as ex:  # noqa: BLE001
            r["ok"] = False
            r["error"] = f"{type(ex).__name__}: {ex}"
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        results[eid] = r
    ok = [k for k, v in results.items() if v["ok"]]
    bad = {k: v.get("error") for k, v in results.items() if not v["ok"]}
    print(f"edits: {len(results)}  pass: {len(ok)}  fail: {len(bad)}")
    for k, v in bad.items():
        print("  FAIL", k, v)
    print("claim not verbatim:", [k for k, v in results.items() if v.get("claim_verbatim") is False])
    print("edits with new check() errors:", {k: [(f["kind"], f["units"]) for f in v["new_errors"]]
                                             for k, v in results.items() if v.get("new_errors")})
    print("edits with new possible-contradiction warnings:", {k: v["new_warnings"] for k, v in results.items() if v.get("new_warnings")})
    print("by op:", dict(Counter((v["op"], v["ok"]) for v in results.values())))
    tot = Counter()
    for v in results.values():
        tot.update(v.get("new_findings") or {})
    print("new findings over all edits:", dict(tot))
    with open(os.path.join(HERE, "verify_results.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=1, default=dict)
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
