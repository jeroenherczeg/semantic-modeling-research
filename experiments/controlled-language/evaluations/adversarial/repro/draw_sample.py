#!/usr/bin/env python3
"""Draw the seeded random sample for the normalization audit: 30 statements per discovery repo (120 total)
from team A's statements_C.jsonl. Writes cases/sample_sids.json. Deterministic (seed 20261215)."""
import json, random
from pathlib import Path
E = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parents[1]
SEED = 20261215
rng = random.Random(SEED)
sample = {}
for repo in ["actual", "immich", "pocketbase", "temporal"]:
    sids = [json.loads(l)["sid"] for l in open(E / "normalized/discovery/A" / repo / "statements_C.jsonl") if l.strip()]
    sample[repo] = sorted(rng.sample(sids, 30), key=lambda s: (s.split(".")[0], int(s.split(".n")[1])))
(OUT / "cases").mkdir(exist_ok=True)
json.dump({"seed": SEED, "per_repo": 30, "sample": sample}, open(OUT / "cases/sample_sids.json", "w"), indent=1)
print("sampled", sum(len(v) for v in sample.values()), "statements, seed", SEED)
