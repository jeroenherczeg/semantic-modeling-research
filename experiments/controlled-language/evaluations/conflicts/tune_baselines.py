#!/usr/bin/env python3
"""Grid search of the deterministic thresholds on the development cases (variant A). Prints a table;
the chosen values are copied by hand into params.json. Selection rule: highest BALANCED accuracy
(mean of recall on conflicts and on compatibles), ties -> higher F1, then the stricter threshold. F1 alone is not
used because 34 of the 54 development cases are conflicts, so "flag everything" already has F1 0.773."""
import json
import sys

import detect as D
import score as S

variant = sys.argv[1] if len(sys.argv) > 1 else "A"
view = D.View(variant)
labels = D.read_jsonl("dev_labels.jsonl")
shapes = {c: m["shape"] for c, m in view.cases.items()}
ids = sorted(l["case_id"] for l in labels)
grids = {"retrieval-only": ("retrieval_only_threshold", [x / 100 for x in range(70, 96, 1)]),
         "lex": ("lex_sim", [x / 100 for x in range(30, 91, 5)]),
         "term": ("term_min_shared", [1, 2, 3, 4, 5, 6, 8, 10])}
out = {}
for method, (pname, grid) in grids.items():
    best, grid_rows = None, []
    for val in grid:
        p = D.load_params()
        p[pname] = val
        rows = [D.run_case(view, c, method, 1, p) for c in ids]
        s = S.score(rows, labels, shapes)["all"]
        s["balanced_accuracy"] = round((s["TP"] / max(1, s["TP"] + s["FN"]) + s["TN"] / max(1, s["TN"] + s["FP"])) / 2, 3)
        key = (s["balanced_accuracy"], s["f1"], val)
        print(method, pname, val, {k: s[k] for k in ("TP", "FP", "TN", "FN", "f1", "balanced_accuracy")})
        grid_rows.append({"value": val, **s})
        if best is None or key > best[0]:
            best = (key, val, s)
    out[method] = {"param": pname, "chosen": best[1], "score": best[2], "grid": grid_rows}
    print("BEST", method, best[1], best[2])
json.dump(out, open("tune_baselines_result.json", "w"), indent=1)
