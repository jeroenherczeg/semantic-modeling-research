#!/usr/bin/env python3
"""Two extra view directories for follow-up experiments on variant B (nothing of the lead's is edited):
  cases/views_pooled/B   the four repositories' 837 atomic statements pooled into one specification
  cases/views_novoice/B  the lead's B base WITHOUT the statements whose status_basis is 'voice'
                         (what a doc / test title says, written as MUST); used to test whether those
                         statements cause the false alarms on the voice-trap cases."""
import json
from pathlib import Path
ADV = Path(__file__).resolve().parents[1]; E = ADV.parents[1]
jl = lambda p: [json.loads(l) for l in open(p) if l.strip()]
def wl(p, rows):
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w") as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
base = jl(ADV / "cases/views/B/base_discovery.jsonl"); ch = jl(ADV / "cases/views/B/changes.jsonl")
dil = (ADV / "cases/dilution_ids.txt").read_text().strip().split(",")
wl(ADV / "cases/views_pooled/B/base_pooled.jsonl", [dict(u, repo="pooled") for u in base])
wl(ADV / "cases/views_pooled/B/changes.jsonl", [c for c in ch if c["case_id"] in dil])
voice = set()
for r in ["actual", "immich", "pocketbase", "temporal"]:
    for s in jl(E / "normalized/discovery/A" / r / "statements_C.jsonl"):
        if s.get("status_basis") == "voice": voice.add(s["sid"])
kept = [u for u in base if u["uid"] not in voice]
wl(ADV / "cases/views_novoice/B/base_discovery.jsonl", kept)
wl(ADV / "cases/views_novoice/B/changes.jsonl", ch)
wl(ADV / "cases/views_novoice/cases_public.jsonl", jl(ADV / "cases/views/cases_public.jsonl"))
print(f"pooled B: {len(base)} units; no-voice B: {len(kept)} units ({len(base)-len(kept)} voice statements removed: {sorted(voice & {u['uid'] for u in base})})")
