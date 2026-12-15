#!/usr/bin/env python3
"""Run the lead's deterministic typed comparison (detect.typed_pair, unmodified) over every pair of UNCHANGED base
units of variant D. Any 'same-context' hit means the frozen typed check would call the *existing* specification
self-contradictory: either a true contradiction that normalization planted in the base (doc voice vs code voice
both typed as facts) or a typing error. Also reports typed coverage and modality use."""
import json, sys, collections, itertools
from pathlib import Path
HERE = Path(__file__).resolve()
CONF = HERE.parents[2] / "conflicts"
sys.path.insert(0, str(CONF))
import detect
base = collections.defaultdict(list)
for l in open(CONF / "views/D/base_discovery.jsonl"):
    u = json.loads(l); base[u["repo"]].append(u)
tot = typed_units = n_assert = 0
mod = collections.Counter(); kinds = collections.Counter()
hits = []
for repo, us in sorted(base.items()):
    units = [detect.Unit(u["uid"], u["uid"], u["obs_id"], u["text"], u.get("terms"), u.get("typed")) for u in us]
    tot += len(units)
    claims = {}
    for u in units:
        if u.typed:
            typed_units += 1; n_assert += len(u.typed)
            for a in u.typed:
                kinds[a.get("kind")] += 1
                if a.get("kind") == "quantity": mod[a.get("modality", "always(default)")] += 1
        claims[u.key] = detect.typed_claims(u)
    for a, b in itertools.combinations(units, 2):
        for x in claims[a.key]:
            for y in claims[b.key]:
                r = detect.typed_pair(x, y)
                if r:
                    hits.append((repo, r[2], r[0], a, b, x, y, r[1]))
print(f"base units {tot}, with typed {typed_units} ({typed_units/tot:.1%}), assertions {n_assert}")
print("assertion kinds:", dict(kinds)); print("quantity modality:", dict(mod))
same = [h for h in hits if h[1] == "same"]
print(f"base-vs-base typed hits: {len(hits)} (same-context, i.e. verdict-deciding: {len(same)}; weak: {len(hits)-len(same)})")
seen = set()
for repo, ctx, kind, a, b, x, y, why in hits:
    k = (a.key, b.key)
    if k in seen: continue
    seen.add(k)
    print(f"\n[{repo}] {ctx} {kind}: {why}\n  {a.key}: {a.text[:260]}\n     typed: {json.dumps(x['src'], sort_keys=True)[:300]}\n  {b.key}: {b.text[:260]}\n     typed: {json.dumps(y['src'], sort_keys=True)[:300]}")
print(f"\ndistinct unit pairs: {len(seen)}; same-obs pairs: {sum(1 for (a,b) in seen if a.split('.')[0]==b.split('.')[0])}")
