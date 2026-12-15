#!/usr/bin/env bash
# Runs the lead's methods on the adversary's cases. Usage: run_cases.sh [det|llm|dilution|all]
# LLM answers are cached in ../cache; set CONFLICT_CACHE_ONLY=1 to prove a rerun makes no LLM call.
set -euo pipefail
cd "$(dirname "$0")/.."
PY=../../../../.venv/bin/python
V=cases/views
CD=$(cat cases/cd_subset.txt); DIL=$(cat cases/dilution_ids.txt)
what=${1:-all}
mkdir -p runs
if [[ $what == det || $what == all ]]; then
  for m in lex term retrieval-only; do
    for v in A B; do $PY repro/run_detect.py --variant $v --method $m --cases all --views-dir $V --out runs/${v}_${m}.jsonl; done
    for v in C D; do $PY repro/run_detect.py --variant $v --method $m --cases "$CD" --views-dir $V --out runs/${v}_${m}.jsonl; done
  done
  $PY repro/run_detect.py --variant D --method typed --cases "$CD" --views-dir $V --out runs/D_typed.jsonl
fi
if [[ $what == llm || $what == all ]]; then
  for t in 1 2; do
    for v in A B; do $PY repro/run_detect.py --variant $v --method llm --cases all --trial $t --views-dir $V --out runs/${v}_llm_t$t.jsonl; done
    for v in C D; do $PY repro/run_detect.py --variant $v --method llm --cases "$CD" --trial $t --views-dir $V --out runs/${v}_llm_t$t.jsonl; done
  done
fi
if [[ $what == dilution || $what == all ]]; then
  # baseline for the same cases is runs/A_llm_t1.jsonl (own repository, 37-40 units)
  $PY repro/run_detect.py --variant A --method llm --cases "$DIL" --trial 1 --views-dir cases/views_pooled --out runs/dil_pooled_A_llm_t1.jsonl
  $PY repro/run_detect.py --variant A --method llm --cases "$DIL" --trial 1 --views-dir cases/views_distract --out runs/dil_distract_A_llm_t1.jsonl
  $PY repro/run_detect.py --variant A --method retrieval-only --cases "$DIL" --views-dir cases/views_pooled --out runs/dil_pooled_A_retrieval.jsonl
  $PY repro/run_detect.py --variant A --method retrieval-only --cases "$DIL" --views-dir cases/views_distract --out runs/dil_distract_A_retrieval.jsonl
fi
if [[ $what == extra || $what == all ]]; then
  # follow-ups on variant B (see ADVERSARIAL_REPORT.md section 4)
  $PY repro/run_detect.py --variant B --method llm --cases "$DIL" --trial 1 --views-dir cases/views_pooled --out runs/dil_pooled_B_llm_t1.jsonl
  $PY repro/run_detect.py --variant B --method llm --cases I03,I11,P07,T03,T07,T11 --trial 1 --param k=30 --views-dir $V --out runs/B_llm_k30_misses.jsonl
  $PY repro/run_detect.py --variant B --method llm --cases A15,I14,I15,P10,T17,I11 --trial 1 --views-dir cases/views_novoice --out runs/B_llm_novoice.jsonl
fi
