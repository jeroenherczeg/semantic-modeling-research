#!/usr/bin/env python3
"""Lead's scorer: confusion matrices per case set and slice, against the private labels.
usage: score_all.py <run.jsonl> [more runs: flips are counted across them]"""
import json, sys, collections
from pathlib import Path
HERE = Path(__file__).resolve().parent
L = {}
for l in open(HERE.parent.parent / "private/fixtures/labels_all.jsonl"):
    d = json.loads(l); L[d["case_id"]] = d

def cm(rows):
    c = collections.Counter()
    for lab, v in rows:
        c[("T" if (lab == "conflict") == (v == "conflict") else "F") + ("P" if v == "conflict" else "N")] += 1
    tp, fp, tn, fn = c["TP"], c["FP"], c["TN"], c["FN"]
    p = tp / (tp + fp) if tp + fp else None; r = tp / (tp + fn) if tp + fn else None
    f = 2 * p * r / (p + r) if p and r else None
    return dict(n=len(rows), TP=tp, FP=fp, TN=tn, FN=fn, precision=p and round(p, 3), recall=r is not None and round(r, 3), f1=f and round(f, 3), accuracy=round((tp + tn) / max(1, len(rows)), 3))

def grounded(d, lab):
    want = set(lab.get("contradicts") or [])
    if not want: return None
    named = {u.split(".")[0].rstrip("'") for f in d.get("findings", []) for u in f.get("units", [])}
    return bool(want & named)

def score(path):
    R = {json.loads(l)["case_id"]: json.loads(l) for l in open(path)}
    out = {}
    slices = {"dev": lambda l: l["set"] == "dev", "test-discovery": lambda l: l["set"] == "test-discovery",
              "test-heldout": lambda l: l["set"] == "test-heldout", "test-all": lambda l: l["set"] != "dev"}
    for s in ("test-discovery", "test-heldout", "test-all"):
        base = slices[s]
        slices[s + "|addition"] = lambda l, b=base: b(l) and l["shape"] == "addition"
        slices[s + "|two-branch"] = lambda l, b=base: b(l) and l["shape"] == "two-branch"
        slices[s + "|conflict:different-terminology"] = lambda l, b=base: b(l) and l["label"] == "conflict" and l.get("terminology") == "different"
        slices[s + "|conflict:same-terminology"] = lambda l, b=base: b(l) and l["label"] == "conflict" and l.get("terminology") == "same"
        for t in ("hard-control", "term-collision", "equivalent-rewrite", "cross-context"):
            slices[s + "|tag:" + t] = lambda l, b=base, t=t: b(l) and t in (l.get("tags") or [])
    for name, fn in slices.items():
        rows = [(l["label"], R[c]["verdict"]) for c, l in L.items() if fn(l) and c in R]
        if rows: out[name] = cm(rows)
    g = [grounded(R[c], l) for c, l in L.items() if l["set"] != "dev" and l["label"] == "conflict" and c in R and R[c]["verdict"] == "conflict"]
    g = [x for x in g if x is not None]
    out["test-all|addition conflicts detected: names a truly contradicted observation"] = f"{sum(g)}/{len(g)}"
    cost = [R[c].get("cost", {}) for c in R]
    out["cost"] = dict(llm_calls=sum(x.get("llm_calls", 0) for x in cost), input_tokens=sum(x.get("input_tokens", 0) for x in cost), output_tokens=sum(x.get("output_tokens", 0) for x in cost))
    return out, R

if __name__ == "__main__":
    runs = [score(p) for p in sys.argv[1:]]
    res = {p: r[0] for p, r in zip(sys.argv[1:], runs)}
    if len(runs) > 1:
        ids = set.intersection(*[set(r[1]) for r in runs])
        fl = [c for c in ids if len({r[1][c]["verdict"] for r in runs}) > 1]
        res["flips"] = dict(cases=len(ids), flipping=len(fl), ids=sorted(fl))
        maj = {c: collections.Counter(r[1][c]["verdict"] for r in runs).most_common(1)[0][0] for c in ids}
        res["majority"] = {s: cm([(l["label"], maj[c]) for c, l in L.items() if c in maj and (l["set"] == s or (s == "test-all" and l["set"] != "dev"))]) for s in ("dev", "test-discovery", "test-heldout", "test-all")}
    print(json.dumps(res, indent=1))
