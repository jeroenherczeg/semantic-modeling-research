#!/usr/bin/env python3
"""Label-free checks of the lead's evaluation design. Reads only public files (cases_public.jsonl, views/, runs/);
never private/. No LLM call."""
import json, collections, statistics as st
from pathlib import Path
ADV = Path(__file__).resolve().parents[1]; CONF = ADV.parent / "conflicts"
jl = lambda p: [json.loads(l) for l in open(p) if l.strip()]
cases = {c["case_id"]: c for c in jl(CONF / "cases_public.jsonl")}
dev = {l["case_id"] for l in jl(CONF / "dev_labels.jsonl")}
test = {i: c for i, c in cases.items() if i not in dev}
print("1. CASE SETS PER VARIANT")
print("   hidden test cases:", len(test), dict(collections.Counter((c["dataset"], c["shape"]) for c in test.values())))
for v in "ABCD":
    p = CONF / "runs/test" / f"{v}_llm_t1.jsonl"
    if p.exists():
        rows = jl(p); ds = collections.Counter(cases[r["case_id"]]["dataset"] for r in rows)
        print(f"   variant {v} llm trial 1 ran on {len(rows)} cases: {dict(ds)}; verdict conflict on {sum(r['verdict']=='conflict' for r in rows)}")
    b = sorted(x.name for x in (CONF / "views" / v).glob("base_*.jsonl"))
    print(f"      base files in views/{v}: {b}")
print("\n2. SAME CASES, VARIANT A vs B/C/D (label-free cross-tab of trial-1 verdicts on the hidden discovery cases)")
ra = {r["case_id"]: r for r in jl(CONF / "runs/test/A_llm_t1.jsonl")}
for v in "BCD":
    p = CONF / "runs/test" / f"{v}_llm_t1.jsonl"
    if not p.exists(): continue
    rv = {r["case_id"]: r for r in jl(p)}
    ct = collections.Counter((ra[i]["verdict"], rv[i]["verdict"]) for i in rv if i in ra)
    print(f"   A vs {v} on {sum(ct.values())} shared cases: " + ", ".join(f"A={a}/{v}={b}: {n}" for (a, b), n in sorted(ct.items())))
    print(f"      mean candidates shown: A {st.mean(len(ra[i]['candidates_shown']) for i in rv):.1f}, {v} {st.mean(len(rv[i]['candidates_shown']) for i in rv):.1f}; "
          f"cases at the max_candidates cap (40) in {v}: {sum(len(rv[i]['candidates_shown']) >= 40 for i in rv)}")
print("\n3. HOW MUCH OF THE SPECIFICATION THE JUDGE SEES (variant A, lead's hidden cases)")
base = collections.Counter(u["repo"] for f in (CONF / "views/A").glob("base_*.jsonl") for u in jl(f))
for ds in ("discovery", "heldout"):
    fr = [len(r["candidates_shown"]) / base[cases[i]["repo"]] for i, r in ra.items() if cases[i]["dataset"] == ds]
    print(f"   {ds:9s}: units per repository {sorted(set(base[c['repo']] for c in test.values() if c['dataset']==ds))}; "
          f"candidates shown = {st.mean(fr):.0%} of the repository on average (max {max(fr):.0%})")
print("\n4. WHERE THE CONTRADICTED UNIT SITS IN THE CANDIDATE LIST (rank of the first base unit cited in a kept finding; addition-shaped cases)")
def ranks(rows, shape_of):
    out = []
    for r in rows:
        if shape_of(r["case_id"]) != "addition" or r["verdict"] != "conflict": continue
        cited = [k for f in r["findings"] for k in f["unit_keys"] if k in r["candidates_shown"]]
        if cited: out.append(min(r["candidates_shown"].index(k) for k in cited) + 1)
    return out
lead = ranks(ra.values(), lambda i: cases[i]["shape"])
mine_rows = jl(ADV / "runs/A_llm_t1.jsonl"); mine_shape = {c["case_id"]: c["shape"] for c in jl(ADV / "cases/cases.jsonl")}
mine = ranks(mine_rows, lambda i: mine_shape[i])
for name, x in (("lead's hidden cases", lead), ("adversary's cases", mine)):
    if x: print(f"   {name:22s} n={len(x):2d}  rank 1: {sum(v==1 for v in x)/len(x):.0%}  rank<=3: {sum(v<=3 for v in x)/len(x):.0%}  rank>=6: {sum(v>=6 for v in x)/len(x):.0%}  mean {st.mean(x):.1f}")
print("\n5. LEXICAL CLOSENESS OF A NEW CLAIM TO ITS NEAREST EXISTING UNIT (top bge cosine from the retrieval-only control)")
lt = [r["top_similarity"] for r in jl(CONF / "runs/test/A_retrieval-only.jsonl") if cases[r["case_id"]]["shape"] == "addition"]
mt = [r["top_similarity"] for r in jl(ADV / "runs/A_retrieval-only.jsonl") if mine_shape[r["case_id"]] == "addition"]
q = lambda x: f"n={len(x)} mean {st.mean(x):.3f} median {st.median(x):.3f} min {min(x):.3f}"
print(f"   lead's hidden addition cases: {q(lt)}\n   adversary's addition cases:   {q(mt)}")
print("\n6. CASES IN WHICH BOTH SIDES OF THE POSSIBLE CONFLICT ARE ALWAYS PRINTED (retrieval not exercised) AND OLD TEXT IS SHOWN")
tb = [c for c in test.values() if c["shape"] == "two-branch"]
mod = [c for c in test.values() if any(ch["op"] == "modify" for ch in c["changes"])]
print(f"   two-branch: {len(tb)} of {len(test)} hidden cases; cases with at least one 'modify' (judge is shown the replaced text, i.e. the diff): {len(mod)} of {len(test)}")
print("\n7. VERIFICATION BY QUOTE")
for v in "ABCD":
    for t in (1, 2, 3):
        p = CONF / "runs/test" / f"{v}_llm_t{t}.jsonl"
        if p.exists():
            rows = jl(p); d = [x for r in rows for x in r.get("discarded_findings", [])]
            flip = sum(1 for r in rows if r.get("llm_verdict") == "conflict" and r["verdict"] == "compatible")
            print(f"   lead {v} t{t}: findings kept {sum(len(r['findings']) for r in rows)}, discarded {len(d)} {dict(collections.Counter(x['reason'] for x in d))}; model said conflict but verification left none: {flip}")
for f in sorted((ADV / "runs").glob("*_llm_t*.jsonl")):
    rows = jl(f); d = [x for r in rows for x in r.get("discarded_findings", [])]
    flip = [r["case_id"] for r in rows if r.get("llm_verdict") == "conflict" and r["verdict"] == "compatible"]
    print(f"   adversary {f.name}: findings kept {sum(len(r['findings']) for r in rows)}, discarded {len(d)} {dict(collections.Counter(x['reason'] for x in d))}; model said conflict but verification left none: {flip}")
