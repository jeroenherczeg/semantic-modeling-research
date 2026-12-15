#!/usr/bin/env python3
"""Collect the development-set numbers of variant A from runs/ into dev_results.json."""
import glob
import json
import os

import detect as D
import score as S

labels = D.read_jsonl("dev_labels.jsonl")
dev = {l["case_id"] for l in labels}
shapes = {c["case_id"]: c["shape"] for c in D.read_jsonl("cases_public.jsonl")}
res = {"variant": "A", "n_dev_cases": len(labels),
       "dev_composition": {"conflict": sum(l["label"] == "conflict" for l in labels),
                           "compatible": sum(l["label"] == "compatible" for l in labels)},
       "llm_model": "claude-sonnet-5-5 (CLI alias 'sonnet')", "params": D.load_params(), "methods": {}}
n_c = res["dev_composition"]["conflict"]
res["reference_always_conflict"] = S.prf(n_c, len(labels) - n_c, 0, 0)
for m in ("lex", "term", "typed", "retrieval-only", "llm-nocand"):
    s = S.score(D.read_jsonl(f"runs/A_{m}_t1.jsonl"), labels, shapes)
    res["methods"][m] = s
trials = {}
for t in (1, 2, 3):
    rows = D.read_jsonl(f"runs/A_llm_t{t}.jsonl")
    trials[t] = {r["case_id"]: r["verdict"] for r in rows}
    res["methods"][f"llm_trial{t}"] = S.score(rows, labels, shapes)
flips = sorted(c for c in dev if len({trials[t][c] for t in trials}) > 1)
res["llm_stability"] = {"trials": 3, "cases_with_differing_verdicts": len(flips), "case_ids": flips,
                        "pairwise_flips": {f"{a}-{b}": sum(trials[a][c] != trials[b][c] for c in dev)
                                           for a, b in ((1, 2), (1, 3), (2, 3))}}
usd, calls = 0.0, 0
per_dir = {}
for f in glob.glob("cache/A/*/trial*/*.json"):
    d = json.load(open(f))
    usd += d.get("total_cost_usd") or 0
    calls += 1
    k = os.path.relpath(os.path.dirname(f), "cache")
    per_dir[k] = per_dir.get(k, 0) + 1
c = res["methods"]["llm_trial1"]["cost"]
res["cost"] = {"llm_calls_per_case": c["llm_calls"] / len(labels),
               "input_tokens_per_case": round(c["input_tokens"] / len(labels)),
               "output_tokens_per_case": round(c["output_tokens"] / len(labels)),
               "usd_per_case_cli_reported": round(usd / max(1, calls), 4),
               "cached_llm_responses": calls, "cached_by_run": per_dir, "usd_total_cli_reported": round(usd, 2)}
if os.path.exists("tune_baselines_result.json"):
    res["baseline_tuning"] = json.load(open("tune_baselines_result.json"))
json.dump(res, open("dev_results.json", "w"), indent=1)
for k, v in res["methods"].items():
    a = v["all"]
    print(f"{k:15s} TP={a['TP']:2d} FP={a['FP']:2d} TN={a['TN']:2d} FN={a['FN']:2d} P={a['precision']} R={a['recall']} "
          f"F1={a['f1']} | add {v['addition']['TP']}/{v['addition']['FP']}/{v['addition']['TN']}/{v['addition']['FN']}"
          f" two {v['two-branch']['TP']}/{v['two-branch']['FP']}/{v['two-branch']['TN']}/{v['two-branch']['FN']}"
          f" grounded {v['contradicts']['grounded']}/{v['contradicts']['addition_conflicts_with_target']}"
          f" discarded {v['discarded_findings']}")
print(res["llm_stability"], res["cost"])
