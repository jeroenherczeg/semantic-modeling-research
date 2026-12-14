"""Verify part_B.jsonl against the frozen natural-language model.
Run from the workspace root:  .venv/bin/python evaluations/encoded/natural-language/heldout/verify_B.py
"""
import collections
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "models", "natural-language"))
from adapter import Model  # noqa: E402

PART = os.path.join(HERE, "part_B.jsonl")
SRC = os.path.join(ROOT, "observations", "_heldout", "sample_B.jsonl")


def main():
    rows = [json.loads(l) for l in open(SRC, encoding="utf-8")]
    problems = []
    with tempfile.TemporaryDirectory() as tmp:
        m = Model(tmp, embeddings=False)
        rev = m.load(PART)
        all_ids = m.unit_ids()
        per_obs = {}
        for r in rows:
            ids = m.units_for_observation(r["id"])
            per_obs[r["id"]] = len(ids)
            if not ids:
                problems.append(f"{r['id']}: no units")
                continue
            spec = m.render(ids, "spec")
            scen = m.render(ids, "scenarios")
            if not spec.strip() or not scen.strip():
                problems.append(f"{r['id']}: empty render")
            units = {i: m.get(i) for i in ids}
            prim = [u for u in units.values() if u["kind"] in ("assertion", "question")]
            if len(prim) != 1:
                problems.append(f"{r['id']}: {len(prim)} primary units")
                continue
            p = prim[0]
            # preservation: verbatim claim, classification, evidence, uncertainty, conflicts, hard_to_model
            if p["text"] != r["claim"]:
                problems.append(f"{r['id']}: claim text differs")
            if r["claim"] not in spec:
                problems.append(f"{r['id']}: claim not in spec view")
            if (p["epistemic"], p["intent"]) != (r["epistemic"], r["intent"]):
                problems.append(f"{r['id']}: epistemic/intent differ")
            ev = [{k: v for k, v in e.items() if k not in ("repo", "sha")} for e in p["evidence"]]
            if ev != r["evidence"]:
                problems.append(f"{r['id']}: evidence differs")
            if any(e.get("repo") != r["repo"] or e.get("sha") != r["sha"] for e in p["evidence"]):
                problems.append(f"{r['id']}: evidence repo/sha missing")
            if p.get("modeling_note", "") != r.get("hard_to_model", ""):
                problems.append(f"{r['id']}: hard_to_model differs")
            for field, suffix in (("uncertainty", ".u"), ("conflicts", ".c")):
                uid = r["id"] + suffix
                if r.get(field):
                    if uid not in units or units[uid]["text"] != r[field]:
                        problems.append(f"{r['id']}: {field} not preserved")
                    elif r[field] not in spec:
                        problems.append(f"{r['id']}: {field} not in spec view")
                elif uid in units:
                    problems.append(f"{r['id']}: unexpected {uid}")
            if not m.provenance(p["id"]) and r["evidence"]:
                problems.append(f"{r['id']}: no provenance")
        findings = m.check()
        by = collections.Counter((f["severity"], f["kind"]) for f in findings)
        out = {"revision": rev, "units_loaded": len(all_ids), "observations": len(rows),
               "observations_with_units": sum(1 for v in per_obs.values() if v),
               "kinds": dict(collections.Counter(m.get(i)["kind"] for i in all_ids)),
               "check_findings": len(findings),
               "check_by_severity_kind": {f"{s}/{k}": n for (s, k), n in sorted(by.items())},
               "non_info_findings": [f for f in findings if f["severity"] != "info"],
               "problems": problems}
        print(json.dumps(out, indent=1, ensure_ascii=False))
        with open(os.path.join(HERE, "verify_results_B.json"), "w", encoding="utf-8") as f:
            json.dump({**out, "findings": findings}, f, indent=1, ensure_ascii=False)
    return 1 if problems or any(f["severity"] == "error" for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
