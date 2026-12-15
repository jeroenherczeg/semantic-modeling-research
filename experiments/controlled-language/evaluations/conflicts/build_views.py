#!/usr/bin/env python3
"""Lead's script: build conflict-review views for variants B, C, D from the normalized statements.
Base = team A's statements (discovery) / the outside normalizer's statements (held-out). No relation links are exported.
usage: build_views.py <variant B|C|D> <dataset discovery|heldout>"""
import json, sys, os
from pathlib import Path
E = Path(__file__).resolve().parents[2]
V, ds = sys.argv[1], sys.argv[2]
repos = dict(discovery=["actual", "pocketbase", "temporal", "immich"], heldout=["calcom", "outline", "medusa", "redis", "fastapi", "sentry"])[ds]
fn = dict(B="statements.jsonl", C="statements_C.jsonl", D="statements_D.jsonl")[V]
cfn = dict(B="statements_B.jsonl", C="statements_C.jsonl", D="statements_D.jsonl")[V]
jl = lambda p: [json.loads(l) for l in open(p) if l.strip()]
def unit(s, uid):
    u = dict(uid=uid, obs_id=s["obs_id"], repo=s.get("repo"), text=s["text"],
             terms=sorted({t["concept"] for t in s.get("terms", []) if t.get("concept") and t.get("mapping") != "ambiguous"}))
    if V == "D" and s.get("typed"): u["typed"] = s["typed"]
    return u
out = E / "evaluations/conflicts/views" / V; out.mkdir(parents=True, exist_ok=True)
base, changes, defs = [], [], {}
for r in repos:
    d = E / "normalized" / ds / (f"A/{r}" if ds == "discovery" else r)
    base += [unit(s, s["sid"]) for s in jl(d / fn) if s.get("text")]
    by = {}
    for s in jl(E / "normalized" / ds / "changes" / r / cfn):
        by.setdefault(s["change_id"], []).append(s)
    for cid, ss in by.items():
        s0 = ss[0]
        changes.append(dict(case_id=s0["case_id"], branch=s0["branch"], op=s0["op"], obs_id=s0["obs_id"],
                            units=[dict(unit(s, s["sid"]), repo=r) for s in ss if s.get("text")]))
    inp = {c["change_id"] for c in jl(E / "normalized" / ds / "changes" / r / "input_changes.jsonl")}
    assert inp == set(by), (r, sorted(inp ^ set(by))[:5])
    if V in "CD":
        g = json.load(open(E / "glossary" / ds / f"{r}.json"))
        defs.update({t["id"]: t["definition"] for t in g["terms"]})
for u in base: u["repo"] = u["repo"] or u["obs_id"]
(out / f"base_{ds}.jsonl").write_text("".join(json.dumps(u) + "\n" for u in base))
(out / f"changes_{ds}.jsonl").write_text("".join(json.dumps(c) + "\n" for c in changes))
if V in "CD": (out / f"defs_{ds}.json").write_text(json.dumps(defs))
# merged changes file expected by detect.py
allc = []
for d2 in ("discovery", "heldout"):
    p = out / f"changes_{d2}.jsonl"
    if p.exists(): allc += p.read_text().splitlines()
(out / "changes.jsonl").write_text("\n".join(allc) + "\n")
print(V, ds, "base units", len(base), "changes", len(changes), "change units", sum(len(c["units"]) for c in changes), "defs", len(defs))
