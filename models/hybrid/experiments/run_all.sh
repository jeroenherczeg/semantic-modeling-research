#!/bin/sh
# Run from the workspace root: sh models/hybrid/experiments/run_all.sh
set -e
PY=.venv/bin/python
D=models/hybrid/experiments
for s in ablation_retrieval related_behavior conflict_detection authority_embeddings cost encoder_agreement; do
  echo "== $s"; $PY -W ignore $D/$s.py > $D/$s.log 2>&1 || { echo "FAILED $s"; tail -5 $D/$s.log; exit 1; }
done
echo "results in $D/results.json"
