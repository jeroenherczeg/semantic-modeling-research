#!/usr/bin/env python3
"""Print one table from the files written by run_all.sh (no computation of its own beyond formatting)."""
import json
import sys
from pathlib import Path

EXP = Path(__file__).resolve().parents[2]
ROOT = EXP.parents[1]
set_ = sys.argv[1] if len(sys.argv) > 1 else "discovery"
R = EXP / "evaluations" / "retrieval"


def frac(x):
    return f"{x[0]}/{x[1]}"


rows = []
for name in ("natural-language", "syntax-only", "ubiquitous-language", "typed-extensions"):
    s = R / f"summary_{set_}_{name}.json"
    if not s.exists():
        continue
    d = json.loads(s.read_text())
    h = R / "harness" / set_ / name / "harness.json"
    if name == "natural-language":
        h = ROOT / "results" / set_ / name / "harness.json"
    core = json.loads(h.read_text())["core"] if h.exists() else {}
    hr = (json.loads(h.read_text()).get("retrieval") or {}).get("summary", {}) if h.exists() else {}
    r = d["retrieval"]
    rows.append((name, d["units"], core.get("data_file_bytes"), core.get("store_bytes"), d["store_bytes_after_embedding"],
                 core.get("load_seconds"), d["first_search_seconds_incl_embedding_all_units"],
                 " ".join(frac(r["ranked_statements_like_harness"]["all"][f"hit@{k}"]) for k in (1, 3, 5, 10)),
                 " ".join(frac(r["distinct_observations"]["all"][f"hit@{k}"]) for k in (1, 3, 5, 10)),
                 " ".join(frac(r["distinct_observations"]["paraphrased"][f"hit@{k}"]) for k in (1, 3, 5, 10)),
                 hr.get("mean_context_chars"), d.get("qa_context", {}).get("mean_chars"),
                 core.get("baseline_check_non_info")))
hdr = ("model", "units", "data bytes", "store bytes", "store+vectors", "load s", "1st search s", "units hit@1/3/5/10",
       "obs hit@1/3/5/10", "obs paraphrased", "ctx top5 units", "ctx top5 obs", "check non-info")
print(" | ".join(hdr))
for r in rows:
    print(" | ".join(str(x) for x in r))
for name in ("ubiquitous-language", "typed-extensions"):
    s = R / f"summary_{set_}_{name}.json"
    if s.exists() and "ablation" in json.loads(s.read_text()):
        for k, v in json.loads(s.read_text())["ablation"].items():
            print(f"  {name} {k}: units " + " ".join(frac(v["ranked_statements_like_harness"]["all"][f"hit@{n}"]) for n in (1, 3, 5, 10))
                  + " | obs " + " ".join(frac(v["distinct_observations"]["all"][f"hit@{n}"]) for n in (1, 3, 5, 10)))
