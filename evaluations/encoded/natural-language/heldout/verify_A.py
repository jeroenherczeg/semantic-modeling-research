"""Verify part_A.jsonl against the frozen natural-language model.
Run from the workspace root:  .venv/bin/python evaluations/encoded/natural-language/heldout/verify_A.py
"""
import json
import os
import sys
import tempfile
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "models", "natural-language"))
from adapter import Model  # noqa: E402

rows = [json.loads(l) for l in open(os.path.join(ROOT, "observations", "_heldout", "sample_A.jsonl"), encoding="utf-8")]
part = os.path.join(HERE, "part_A.jsonl")
units = {}
for l in open(part, encoding="utf-8"):
    u = json.loads(l)
    units[u["id"]] = u

with tempfile.TemporaryDirectory() as wd:
    m = Model(wd, embeddings=False)
    rev = m.load(part)
    print("loaded revision", rev[:12], "units", len(m.unit_ids()))
    bad = []
    for r in rows:
        ids = m.units_for_observation(r["id"])
        if not ids:
            bad.append((r["id"], "no units"))
            continue
        spec = m.render(ids, "spec")
        scen = m.render(ids, "scenarios")
        if not spec.strip() or not scen.strip():
            bad.append((r["id"], "empty render"))
        # preservation: every envelope text appears verbatim in the stored units and in the spec view
        prim = m.get(ids[0] if ids[0].endswith((".a", ".q")) else [i for i in ids if i.endswith((".a", ".q"))][0])
        prim = m.get([i for i in ids if i.endswith((".a", ".q"))][0])
        if prim["text"] != r["claim"]:
            bad.append((r["id"], "claim not verbatim"))
        if (prim["epistemic"], prim["intent"]) != (r["epistemic"], r["intent"]):
            bad.append((r["id"], "epistemic/intent"))
        if [{k: v for k, v in e.items() if k not in ("repo", "sha")} for e in prim["evidence"]] != r["evidence"]:
            bad.append((r["id"], "evidence differs"))
        if prim.get("modeling_note", "") != r.get("hard_to_model", ""):
            bad.append((r["id"], "modeling note"))
        for field, letter in (("uncertainty", "u"), ("conflicts", "c")):
            uid = f"{r['id']}.{letter}"
            if bool(r.get(field)) != (uid in ids) or (r.get(field) and m.get(uid)["text"] != r[field]):
                bad.append((r["id"], field))
        if r["claim"] not in spec:
            bad.append((r["id"], "claim missing from spec view"))
    print("observations with >=1 unit and both renders:", len(rows) - len({b[0] for b in bad}), "/", len(rows))
    print("problems:", bad)
    findings = m.check()
    print("check findings:", len(findings), dict(Counter((f["severity"], f["kind"]) for f in findings)))
    for f in findings:
        if f["severity"] not in ("info",):
            print("  ", f["severity"], f["kind"], f["units"], "-", f["reason"][:300])
    print("stats:", m.stats() if hasattr(m, "stats") else "")
    json.dump({"units": len(units), "kinds": dict(Counter(u["kind"] for u in units.values())),
               "problems": bad, "findings": findings}, open(os.path.join(HERE, "verify_A_results.json"), "w"),
              indent=1, ensure_ascii=False)
    sys.exit(1 if bad or any(f["severity"] == "error" for f in findings) else 0)
