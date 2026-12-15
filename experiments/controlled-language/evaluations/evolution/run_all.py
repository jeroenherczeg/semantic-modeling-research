#!/usr/bin/env python3
"""Runs every experiment (deterministic given llm_cache/ and emb_cache.json) and merges the parts into results.json."""
import json

import build_reference_alignment, exp1_evolution, exp2_reextraction, exp3_cross_extractor, exp4_identity_ops, exp5_glossary, glossary_versioning
from common import HERE, LLM_CACHE, PARTS, wjson

if __name__ == "__main__":
    build_reference_alignment.main()
    exp1_evolution.main()
    exp2_reextraction.main()
    exp3_cross_extractor.main()
    exp4_identity_ops.main()
    glossary_versioning.demo()
    exp5_glossary.main()
    res = {"experiment_1_one_author": json.load(open(PARTS / "exp1.json")),
           "experiment_2_reextraction": json.load(open(PARTS / "exp2.json")),
           "experiment_3_cross_extractor": json.load(open(PARTS / "exp3.json")),
           "experiment_4_identity_operations": json.load(open(PARTS / "exp4.json")),
           "experiment_5a_glossary_versioning": json.load(open(PARTS / "exp5a.json")),
           "experiment_5b_glossary_change": json.load(open(PARTS / "exp5b.json")),
           "llm": {"model": "sonnet (claude -p, no tools)", "cached_responses": len(list(LLM_CACHE.glob("*.json"))),
                   "by_task": {}}}
    for f in sorted(LLM_CACHE.glob("*.json")):
        k = f.name.split("_")[0]
        res["llm"]["by_task"][k] = res["llm"]["by_task"].get(k, 0) + 1
    wjson(HERE / "results.json", res)
    print("results.json written;", res["llm"])
