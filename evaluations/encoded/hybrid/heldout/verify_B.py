"""Verification of part_B.json. Run from the workspace root: .venv/bin/python evaluations/encoded/hybrid/heldout/verify_B.py"""
import json, os, sys, tempfile, collections
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "models", "hybrid"))
from adapter import Model  # noqa: E402

PART = os.path.join(HERE, "part_B.json")
OBS = os.path.join(ROOT, "observations", "_heldout", "sample_B.jsonl")
# links that follow an explicit cross-reference (an observation id named in the source observation)
XREF = {("RED-012.1", "RED-009.1"), ("FA-001.1", "FA-007.2"), ("FA-023.1", "FA-009.1"), ("SEN-010.2", "SEN-002.1")}

obs = [json.loads(l) for l in open(OBS) if l.strip()]
data = json.load(open(PART))
m = Model(tempfile.mkdtemp(prefix="hybrid-verify-B-"))
rev = m.load(PART)
print("loaded revision", rev, "units", len(m.unit_ids()))
bad = []
for o in obs:
    units = m.units_for_observation(o["id"])
    if not units:
        bad.append((o["id"], "no units")); continue
    spec = m.render(units, "spec"); scen = m.render(units, "scenarios")
    if not spec.strip() or not scen.strip():
        bad.append((o["id"], "empty render"))
    joined = " ".join(m.get(u)["text"] for u in units)
    if " ".join(joined.split()) != " ".join(o["claim"].split()):
        bad.append((o["id"], "claim not reproduced"))
    rec = next(x for x in data["observations"] if x["id"] == o["id"])
    for k in ("repo", "sha", "researcher", "epistemic", "intent", "uncertainty", "conflicts", "hard_to_model", "evidence"):
        if rec[k] != o[k]:
            bad.append((o["id"], "field differs: " + k))
    if rec["detail"] != (o.get("detail") or {}):
        bad.append((o["id"], "detail differs"))
print("observations:", len(obs), "with >=1 unit and both renders and verbatim claim/envelope:", len(obs) - len({b[0] for b in bad}))
print("problems:", bad)
findings = m.check()
print("check() findings:", len(findings), dict(collections.Counter(f["kind"] for f in findings)))
for f in findings:
    if f["kind"] not in ("recorded-source-conflict",):
        print("  ", f["kind"], f["units"], f["reason"][:160])
S = data["statements"]
links = [(s["id"], l["target"], l["type"]) for s in S for l in s["links"]]
strong = {"defines", "limits", "governed-by", "writes"}
print("statements", len(S), "| entities", len(data["entities"]), "| entity edges", sum(len(s["about"]) for s in S),
      "| links", len(links), "(explicit cross-reference:", sum((a, b) in XREF for a, b, _ in links), ", judgment:",
      sum((a, b) not in XREF for a, b, _ in links), ") | facts", sum(len(s["facts"]) for s in S))
print("per repo statements", dict(collections.Counter(s["repo"] for s in S)), "entities", dict(collections.Counter(e["repo"] for e in data["entities"])))
print("link types", dict(collections.Counter(t for _, _, t in links)), "| inside one observation:", sum(a.rsplit('.', 1)[0] == b.rsplit('.', 1)[0] for a, b, _ in links))
print("kinds", dict(collections.Counter(s["kind"] for s in S)))
print("modalities", dict(collections.Counter(s["modality"] for s in S)))
print("roles", dict(collections.Counter(a["role"] for s in S for a in s["about"])))
keys = collections.Counter((f["subject"], f["attr"], f["qualifier"]) for s in S for f in s["facts"])
print("distinct fact keys", len(keys), "repeated:", [k for k, n in keys.items() if n > 1])
use = collections.Counter(a["entity"] for s in S for a in s["about"])
print("entities used by a single statement:", sum(1 for e in data["entities"] if use[e["id"]] == 1))
print("statements without a strong role:", [s["id"] for s in S if not any(a["role"] in strong for a in s["about"])])
print("statements with conditions / trigger:", sum(bool(s["conditions"]) for s in S), "/", sum(bool(s["trigger"]) for s in S))
print("observations split:", sum(1 for n in collections.Counter(s["obs"] for s in S).values() if n > 1),
      "| statement-level overrides:", sum(1 for s in S for o in obs if o["id"] == s["obs"] and (s["epistemic"], s["intent"]) != (o["epistemic"], o["intent"])))
sys.exit(1 if bad else 0)
