#!/usr/bin/env python3
"""Score every run in runs/ against the adversary's labels. Prints confusion matrices per variant x method x trial
(all cases, and without the cases whose label is marked debatable), per-class and per-feature errors, grounding,
trial flips, the retrieval-dilution table, and a per-case table. Writes runs/summary.json."""
import json, glob, os, sys, collections
from pathlib import Path
ADV = Path(__file__).resolve().parents[1]
jl = lambda p: [json.loads(l) for l in open(p) if l.strip()]
L = {l["case_id"]: l for l in jl(ADV / "cases" / "labels.jsonl")}
R = ADV / "runs"

def load(name):
    p = R / name
    return {r["case_id"]: r for r in jl(p)} if p.exists() else None

def cm(rows, ids):
    c = collections.Counter()
    for i in ids:
        if i not in rows: continue
        t, p = L[i]["label"] == "conflict", rows[i]["verdict"] == "conflict"
        c["TP" if t and p else "FP" if p else "FN" if t else "TN"] += 1
    return c

def fmt(c):
    tp, fp, tn, fn = c["TP"], c["FP"], c["TN"], c["FN"]
    rec = tp / (tp + fn) if tp + fn else float("nan"); far = fp / (fp + tn) if fp + tn else float("nan")
    return f"TP {tp:2d} FN {fn:2d} | FP {fp:2d} TN {tn:2d} | recall {rec:.2f} false-alarm {far:.2f}"

def grounded(r):
    tgt = set(L[r["case_id"]]["contradicts"])
    named = {o.rstrip("'") for f in r.get("findings", []) for o in f.get("obs_ids", [])}
    return bool(named & tgt)

ALL = sorted(L)
FIRM = [i for i in ALL if not L[i]["debatable"]]
CD = (ADV / "cases" / "cd_subset.txt").read_text().strip().split(",")
out = {}
print("=" * 100)
print(f"cases {len(ALL)} (conflict {sum(L[i]['label']=='conflict' for i in ALL)}, compatible {sum(L[i]['label']=='compatible' for i in ALL)}); "
      f"debatable {len(ALL)-len(FIRM)}: {[i for i in ALL if L[i]['debatable']]}")
print(f"C/D subset {len(CD)} (conflict {sum(L[i]['label']=='conflict' for i in CD)}, compatible {sum(L[i]['label']=='compatible' for i in CD)})")
runs = [("A", "lex", None), ("A", "term", None), ("A", "retrieval-only", None), ("A", "llm", 1), ("A", "llm", 2),
        ("B", "lex", None), ("B", "term", None), ("B", "retrieval-only", None), ("B", "llm", 1), ("B", "llm", 2),
        ("C", "lex", None), ("C", "term", None), ("C", "retrieval-only", None), ("C", "llm", 1), ("C", "llm", 2),
        ("D", "lex", None), ("D", "term", None), ("D", "retrieval-only", None), ("D", "typed", None), ("D", "llm", 1), ("D", "llm", 2)]
print("\n## Confusion matrices (variant, method, trial)")
data = {}
for v, m, t in runs:
    rows = load(f"{v}_{m}" + (f"_t{t}" if t else "") + ".jsonl")
    if rows is None: continue
    data[(v, m, t)] = rows
    ids = [i for i in ALL if i in rows]
    a, f = cm(rows, ids), cm(rows, [i for i in ids if i in FIRM])
    sub = cm(rows, [i for i in ids if i in CD])
    tps = [i for i in ids if L[i]["label"] == "conflict" and rows[i]["verdict"] == "conflict"]
    g = sum(grounded(rows[i]) for i in tps)
    disc = sum(len(rows[i].get("discarded_findings", [])) for i in ids)
    key = f"{v}/{m}" + (f"/t{t}" if t else "")
    out[key] = dict(n=len(ids), all=dict(a), firm=dict(f), cd_subset=dict(sub), grounded_tp=g, tp=len(tps), discarded=disc,
                    errors={i: ("FP" if L[i]["label"] == "compatible" else "FN") for i in ids
                            if (rows[i]["verdict"] == "conflict") != (L[i]["label"] == "conflict")})
    print(f"{key:22s} n={len(ids):2d}  all: {fmt(a)}   || firm labels only (n={sum(f.values())}): {fmt(f)}")
    if m in ("llm", "typed"):
        print(f"{'':22s} on C/D subset (n={sum(sub.values())}): {fmt(sub)}; TP naming a truly contradicted observation: {g}/{len(tps)}; discarded findings: {disc}")
    print(f"{'':22s} errors: " + ", ".join(f"{i}:{e}" for i, e in out[key]["errors"].items()))

print("\n## Trial flips (llm)")
for v in "ABCD":
    a, b = data.get((v, "llm", 1)), data.get((v, "llm", 2))
    if a and b:
        fl = [i for i in a if i in b and a[i]["verdict"] != b[i]["verdict"]]
        out[f"{v}/llm/flips"] = fl
        print(f"{v}: {len(fl)} of {len(a)} verdicts differ between trial 1 and 2: {fl}")

print("\n## LLM judge by class and by feature (trial 1; errors/cases)")
for v in "AB":
    rows = data.get((v, "llm", 1))
    if not rows: continue
    bc, bf = collections.defaultdict(lambda: [0, 0, []]), collections.defaultdict(lambda: [0, 0, []])
    for i in ALL:
        bad = (rows[i]["verdict"] == "conflict") != (L[i]["label"] == "conflict")
        for key, d in [(L[i]["cls"], bc)] + [(f, bf) for f in L[i]["features"]]:
            d[key][1] += 1; d[key][0] += bad
            if bad: d[key][2].append(i)
    print(f"variant {v}: by class " + "; ".join(f"{k}: {x[0]}/{x[1]}" for k, x in sorted(bc.items())))
    print(f"variant {v}: by feature " + "; ".join(f"{k}: {x[0]}/{x[1]} {x[2] if x[2] else ''}" for k, x in sorted(bf.items())))

print("\n## Retrieval dilution (variant A, llm trial 1, addition-shaped conflict cases)")
DIL = (ADV / "cases" / "dilution_ids.txt").read_text().strip().split(",")
conds = [("own repository (37-40 units)", data.get(("A", "llm", 1))), ("four repositories pooled (153 units)", load("dil_pooled_A_llm_t1.jsonl")),
         ("own repository + 500 distractors", load("dil_distract_A_llm_t1.jsonl"))]
dil = {}
for name, rows in conds:
    if not rows: continue
    hit = right = gr = 0; miss, lost = [], []
    for i in DIL:
        r = rows[i]
        tgt = set(L[i]["contradicts"])
        shown = {k.split(".")[0] for k in r["candidates_shown"]}
        h = bool(shown & tgt); hit += h
        ok = r["verdict"] == "conflict"; right += ok; gr += ok and grounded(r)
        if not h: miss.append(i)
        if not ok: lost.append(i)
    allshown = sum(set(L[i]["contradicts"]) <= {k.split(".")[0] for k in rows[i]["candidates_shown"]} for i in DIL)
    ncand = sum(len(rows[i]["candidates_shown"]) for i in DIL) / len(DIL)
    dil[name] = dict(n=len(DIL), contradicted_in_candidates=hit, all_contradicted_in_candidates=allshown, verdict_right=right,
                     grounded=gr, not_retrieved=miss, wrong=lost)
    print(f"{name:40s} n={len(DIL)}  >=1 contradicted unit among candidates: {hit}  all contradicted units: {allshown}  "
          f"verdict conflict: {right}  grounded: {gr}  mean candidates {ncand:.1f}\n{'':40s} not retrieved: {miss}\n{'':40s} verdict wrong: {lost}")
out["dilution"] = dil

print("\n## Follow-ups on variant B (llm trial 1)")
bp = load("dil_pooled_B_llm_t1.jsonl"); b1 = data.get(("B", "llm", 1))
if bp and b1:
    for name, rows in (("B own repository (201-221 atomic statements)", b1), ("B four repositories pooled (837 statements)", bp)):
        hit = sum(bool({k.split(".")[0] for k in rows[i]["candidates_shown"]} & set(L[i]["contradicts"])) for i in DIL)
        right = [i for i in DIL if rows[i]["verdict"] == "conflict"]
        ncand = sum(len(rows[i]["candidates_shown"]) for i in DIL) / len(DIL)
        nobs = sum(len({k.split(".")[0] for k in rows[i]["candidates_shown"]}) for i in DIL) / len(DIL)
        out.setdefault("dilution_B", {})[name] = dict(n=len(DIL), contradicted_in_candidates=hit, verdict_right=len(right), wrong=[i for i in DIL if i not in right])
        print(f"{name:46s} n={len(DIL)}  >=1 statement of a contradicted observation among candidates: {hit}  verdict conflict: {len(right)}  "
              f"mean candidates {ncand:.1f} (from {nobs:.1f} distinct observations)\n{'':46s} verdict wrong: {[i for i in DIL if i not in right]}")
a1 = data.get(("A", "llm", 1))
if a1 and b1:
    na = sum(len({k.split(".")[0] for k in a1[i]["candidates_shown"]}) for i in DIL) / len(DIL)
    nb = sum(len({k.split(".")[0] for k in b1[i]["candidates_shown"]}) for i in DIL) / len(DIL)
    print(f"distinct existing observations represented among the candidates, same {len(DIL)} cases: variant A {na:.1f}, variant B {nb:.1f}")
    baseB = collections.defaultdict(list)
    for l in open(ADV / "cases/views/B/base_discovery.jsonl"):
        u = json.loads(l); baseB[u["obs_id"]].append(u["uid"])
    cov = []
    for i in DIL:
        tot = [u for o in L[i]["contradicts"] for u in baseB[o]]; sh = [u for u in tot if u in b1[i]["candidates_shown"]]
        cov.append(len(sh) / len(tot))
    print(f"variant B: share of the contradicted observations' atomic statements that the judge is shown: mean {sum(cov)/len(cov):.0%} "
          f"(variant A shows the whole observation or nothing)")
k30 = load("B_llm_k30_misses.jsonl")
if k30:
    print("B misses rerun with --param k=30 (candidates 30-40 instead of 10-15): " + ", ".join(f"{i}: {r['verdict']} ({len(r['candidates_shown'])} shown)" for i, r in k30.items()))
    out["B_k30_misses"] = {i: r["verdict"] for i, r in k30.items()}
nv = load("B_llm_novoice.jsonl")
if nv:
    print("B base without the 26 'voice' statements (views_novoice): " + ", ".join(f"{i} [{L[i]['label']}]: {b1[i]['verdict']} -> {r['verdict']}" for i, r in nv.items()))
    out["B_novoice"] = {i: r["verdict"] for i, r in nv.items()}
calls = sum(1 for _ in (ADV / "cache").rglob("*.json"))
print(f"\nLLM responses in the adversary's cache (= LLM calls made, incl. 2 smoke-test duplicates of cached cases if any): {calls}")

print("\n## Per case (A llm t1/t2, B llm t1/t2, C llm t1/t2, D llm t1/t2, D typed)  x = wrong")
cols = [("A", "llm", 1), ("A", "llm", 2), ("B", "llm", 1), ("B", "llm", 2), ("C", "llm", 1), ("C", "llm", 2), ("D", "llm", 1), ("D", "llm", 2), ("D", "typed", None)]
for i in ALL:
    cells = []
    for c in cols:
        rows = data.get(c)
        if not rows or i not in rows: cells.append(" . "); continue
        p = rows[i]["verdict"] == "conflict"
        cells.append((" C " if p else " - ") if p == (L[i]["label"] == "conflict") else (" Cx" if p else " -x"))
    print(f"{i} cls{L[i]['cls']:<2d} {L[i]['label']:10s}{'?' if L[i]['debatable'] else ' '} |" + "|".join(cells) + f"| {','.join(L[i]['features'])}")
json.dump(out, open(R / "summary.json", "w"), indent=1)
