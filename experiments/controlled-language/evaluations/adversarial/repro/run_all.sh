#!/usr/bin/env bash
# Reproduces every number in ADVERSARIAL_REPORT.md. No LLM call is made when the cache is present
# (CONFLICT_CACHE_ONLY=1 makes the lead's detect.py fail instead of calling the model on a cache miss).
# Usage: bash repro/run_all.sh > repro_output.txt 2>&1
set -euo pipefail
cd "$(dirname "$0")/.."
PY=../../../../.venv/bin/python
export CONFLICT_CACHE_ONLY=${CONFLICT_CACHE_ONLY:-1}
f() { grep -v -E "^Loading|Batches|it/s\]" || true; }
echo "##### 1. random sample (seed 20261215): draw + manual verdicts joined with data"
$PY repro/draw_sample.py 2>&1 | f
$PY repro/sample_audit.py
echo; echo "##### 2. hunted normalization / glossary defects and cross-team comparison"
$PY repro/normalization_defects.py
echo; echo "##### 3. typed layer: the lead's typed_pair run over the existing base (base vs base)"
$PY repro/typed_base_selfcheck.py 2>&1 | f
echo; echo "##### 4. build the adversary's cases and views (lint of B units included)"
$PY repro/build_cases.py 2>&1 | f
$PY repro/build_extra_views.py
echo; echo "##### 5. run the lead's methods on the adversary's cases (cached LLM answers)"
bash repro/run_cases.sh all 2>&1 | f
echo; echo "##### 6. scores"
$PY repro/analyze.py
echo; echo "##### 6b. findings.jsonl"
$PY repro/write_findings.py
echo; echo "##### 7. label-free checks of the lead's evaluation design"
$PY repro/eval_design_checks.py
