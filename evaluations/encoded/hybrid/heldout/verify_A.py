"""Verification of part_A.json against the frozen hybrid model. Run: .venv/bin/python evaluations/encoded/hybrid/heldout/verify_A.py"""
import json, os, sys, tempfile, collections
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "models", "hybrid"))
from adapter import Model

part = os.path.join(HERE, "part_A.json")
obs = [json.loads(l) for l in open(os.path.join(ROOT, "observations", "_heldout", "sample_A.jsonl")) if l.strip()]
data = json.load(open(part))
with tempfile.TemporaryDirectory() as d:
    m = Model(d)
    m.load(part)
    bad = []
    for o in obs:
        units = m.units_for_observation(o["id"])
        if not units:
            bad.append((o["id"], "no units")); continue
        for view in ("spec", "scenarios"):
            out = m.render(units, view)
            if not out or not out.strip():
                bad.append((o["id"], "empty " + view))
        joined = " ".join(m.get(u)["text"] for u in units)
        if " ".join(joined.split()) != " ".join(o["claim"].split()):
            bad.append((o["id"], "claim not reproduced"))
        rec = m.get("obs:" + o["id"])
        for k in ("sha", "researcher", "epistemic", "intent", "uncertainty", "conflicts", "hard_to_model", "evidence"):
            if rec[k] != o[k]:
                bad.append((o["id"], "record field differs: " + k))
        if rec["detail"] != (o.get("detail") or {}):
            bad.append((o["id"], "detail differs"))
    print("observations:", len(obs), "problems:", bad)
    findings = m.check()
    print("check() findings:", len(findings), dict(collections.Counter(f["kind"] for f in findings)))
    for f in findings:
        if f["kind"] not in ("recorded-source-conflict",):
            print("  ", f["kind"], f["units"], f["reason"][:160])
    print("embeddings available:", getattr(m, "embeddings_available", None))

st = data["statements"]
strong = {"defines", "limits", "governed-by", "writes"}
print("statements without a strong role:", [s["id"] for s in st if not any(a["role"] in strong for a in s["about"])])
links = [(s, l) for s in st for l in s["links"]]
inter = [1 for s, l in links if l["target"].rsplit(".", 1)[0] != s["obs"]]
keys = collections.Counter((f["subject"], f["attr"], f["qualifier"]) for s in st for f in s["facts"])
used = collections.Counter(a["entity"] for s in st for a in s["about"])
print("statements", len(st), "| observations split", sum(1 for c in collections.Counter(s["obs"] for s in st).values() if c > 1),
      "| max per obs", max(collections.Counter(s["obs"] for s in st).values()))
print("entities", len(data["entities"]), "| single-use", sum(1 for e in data["entities"] if used[e["id"]] == 1),
      "| by repo", dict(collections.Counter(e["repo"] for e in data["entities"])))
print("entity edges", sum(len(s["about"]) for s in st), dict(collections.Counter(a["role"] for s in st for a in s["about"])))
print("links", len(links), "| between observations", len(inter), "| inside one", len(links) - len(inter),
      dict(collections.Counter(l["type"] for s, l in links)))
print("facts", sum(keys.values()), "| distinct keys", len(keys), "| repeated", [k for k, c in keys.items() if c > 1])
print("kinds", dict(collections.Counter(s["kind"] for s in st)))
print("modalities", dict(collections.Counter(s["modality"] for s in st)))
print("with conditions", sum(1 for s in st if s["conditions"]), "| with trigger", sum(1 for s in st if s["trigger"]),
      "| statement uncertainty", sum(1 for s in st if s["uncertainty"]))
ob = {o["id"]: o for o in obs}
print("epistemic/intent overrides", sum(1 for s in st if s["epistemic"] != ob[s["obs"]]["epistemic"] or s["intent"] != ob[s["obs"]]["intent"]))
print("statements by repo", dict(collections.Counter(s["repo"] for s in st)))
