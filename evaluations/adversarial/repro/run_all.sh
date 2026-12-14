#!/bin/sh
# run from the workspace root: sh evaluations/adversarial/repro/run_all.sh > evaluations/adversarial/repro_output.txt 2>&1
for s in natural_language hybrid structured cross_cutting; do
  echo "===================== $s.py"
  .venv/bin/python evaluations/adversarial/repro/$s.py
done
