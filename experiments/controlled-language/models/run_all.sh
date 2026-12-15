#!/usr/bin/env bash
# Rebuild and rerun everything for every variant whose input exists.
#   usage: models/run_all.sh <discovery|heldout> [team]        (team only matters for discovery; default A)
# Writes only under experiments/controlled-language/{models/*/data, evaluations/retrieval, evaluations/fidelity}.
set -u
SET="${1:?usage: run_all.sh <discovery|heldout> [team]}"
TEAM="${2:-A}"
HERE="$(cd "$(dirname "$0")" && pwd)"
EXP="$(dirname "$HERE")"
ROOT="$(cd "$EXP/../.." && pwd)"
PY="$ROOT/.venv/bin/python"
export HF_HUB_OFFLINE="${HF_HUB_OFFLINE:-1}" TOKENIZERS_PARALLELISM=false
if [ "$SET" = discovery ]; then
  FIX="$ROOT/evaluations/fixtures"
  NL_DATA="$ROOT/models/natural-language/data/discovery.jsonl"
else
  FIX="$ROOT/evaluations/fixtures_heldout"
  NL_DATA="$ROOT/evaluations/encoded/natural-language/heldout/part_A.jsonl,$ROOT/evaluations/encoded/natural-language/heldout/part_B.jsonl"
fi
LOG="$EXP/evaluations/retrieval/logs"; mkdir -p "$LOG"
quiet() { grep -v -e "Loading weights" -e "Could not reach the Hub" || true; }
BUILT=""; SKIPPED=""
for pair in "B syntax-only" "C ubiquitous-language" "D typed-extensions"; do
  set -- $pair; V=$1; NAME=$2
  DATA="$HERE/$NAME/data/$SET.jsonl"
  echo "=== variant $V ($NAME), set $SET"
  if ! "$PY" "$HERE/common/build.py" --variant "$V" --set "$SET" --team "$TEAM" > "$LOG/build_${SET}_$NAME.json" 2> "$LOG/build_${SET}_$NAME.err"; then
    echo "SKIPPED: build failed"; sed 's/^/    /' "$LOG/build_${SET}_$NAME.err"
    # a stale build must not be mistaken for a current one
    [ -f "$DATA" ] && mv "$DATA" "$DATA.stale"
    SKIPPED="$SKIPPED $V"; continue
  fi
  cat "$LOG/build_${SET}_$NAME.err" >&2
  BUILT="$BUILT $V"
  echo "--- 1. harness2 (scenarios/contradictions need encoded edits and are expected to be null)"
  "$PY" "$EXP/evaluations/harness2.py" --model "$NAME" --models-dir "$HERE" \
      --out-root "$EXP/evaluations/retrieval/harness" --tag "$SET" --data "$DATA" --fixtures "$FIX" \
      > "$LOG/harness_${SET}_$NAME.json" 2> "$LOG/harness_${SET}_$NAME.err" \
      && "$PY" -c "import json,sys; d=json.load(open(sys.argv[1])); print(json.dumps({'core': d['core'], 'retrieval': d['retrieval'], 'scenarios': d['scenarios'], 'contradictions': d['contradictions']}))" "$LOG/harness_${SET}_$NAME.json" \
      || { echo "harness FAILED, see $LOG/harness_${SET}_$NAME.err"; tail -5 "$LOG/harness_${SET}_$NAME.err"; }
  echo "--- 3+4. qa contexts, fidelity renders, retrieval over distinct observations"
  ABL=""; [ "$V" != B ] && ABL="--ablate-expansion"
  "$PY" "$HERE/common/export.py" --model "$NAME" --set "$SET" --data "$DATA" --fixtures "$FIX" $ABL \
      > "$LOG/export_${SET}_$NAME.json" 2> "$LOG/export_${SET}_$NAME.err" \
      || { echo "export FAILED, see $LOG/export_${SET}_$NAME.err"; tail -5 "$LOG/export_${SET}_$NAME.err"; }
done
echo "=== natural-language model measured the same way (read-only)"
"$PY" "$HERE/common/export.py" --model natural-language --set "$SET" --data "$NL_DATA" --fixtures "$FIX" \
    > "$LOG/export_${SET}_natural-language.json" 2> "$LOG/export_${SET}_natural-language.err" \
    || { echo "natural-language export FAILED"; tail -5 "$LOG/export_${SET}_natural-language.err"; }
echo "=== 2. shared-retriever control"
"$PY" "$EXP/evaluations/retrieval/control.py" --set "$SET" --questions "$FIX/questions.jsonl" --nl-data "$NL_DATA" 2>&1 | quiet
echo "=== summary"
"$PY" "$HERE/common/summary.py" "$SET"
echo "built:${BUILT:- none}   skipped (input missing):${SKIPPED:- none}"
