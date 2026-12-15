# Experiment 2 — Controlled functional language and semantic normalization

Continuation of the first study (reports `reports/01`–`08` at the repository root, commit `33a5378`, models frozen at tag `freeze-v1`).
Nothing from the first study is modified; everything new lives under this directory.

**Hypothesis under test (not assumed):** software behavior is represented more consistently when natural-language
observations are normalized into atomic statements in a controlled syntax with a shared, context-aware domain vocabulary.

## Variants compared

| | Variant | Content |
|---|---|---|
| A | Original natural language | the first study's natural-language model, unchanged (`models/natural-language`) |
| B | Controlled syntax only | atomic statements in controlled sentence patterns, the observation's own words, no glossary |
| C | Controlled syntax + governed vocabulary | B with terms mapped to a versioned, context-aware glossary |
| D | C + optional typed assertions | quantities, transitions, pre/post-conditions, temporal relations, tables, invariants where they apply |

B, C and D run on the **same storage, retrieval and merge engine as A** (the first study's natural-language adapter), so that differences come from the content and not from engineering.

## What is reused from the first study

| Asset | Path | Use |
|---|---|---|
| 153 discovery observations, 90 sampled held-out observations | `observations/_combined/discovery.jsonl`, `observations/_heldout/sample.jsonl` | input to normalization; unchanged |
| Fact checklists, questions | `evaluations/fixtures/`, `evaluations/fixtures_heldout/` | meaning preservation, retrieval, question answering |
| 30 two-branch scenarios, 24 seeded contradictions, 105 blind edits | `evaluations/fixtures/`, `evaluations/blind/edits.jsonl` | conflict detection (development set) |
| Adversarial cases | `evaluations/adversarial/` | link-free conflict tests |
| Real changes (Actual #4778, PocketBase OTP) | `experiments/versioning/evolution/` | identity and evolution |
| Harness, shared-retriever control | `evaluations/harness.py`, `evaluations/control_retrieval.py` | copied to `evaluations/harness2.py` with a mandatory separate output directory |
| Natural-language model | `models/natural-language/` | variant A and the engine of B–D |

New fixtures written for this experiment (authors never saw a candidate): 64 + 48 conflict cases with hidden labels and 16 glossary-change cases, in `private/fixtures/`.

## Layout

`FORMAT.md` data envelope · `rules/` controlled language, atomicity, terminology, ambiguity · `glossary/` · `normalized/` ·
`models/` · `evaluations/` · `results/` · `reports/` · `private/` hidden labels (not readable by evaluated agents) ·
`methodology.md` what was actually run, by which agent, with which prompt and model.

Start with `reports/08-executive-summary.md`, then `reports/07-recommendation.md` and `results/comparison.md`.

## Outcome in one line

The original natural language was equal or better than every normalized variant on every downstream measure; the recommendation is to keep it authoritative and add an LLM-assisted conflict reviewer, a minimal glossary and optional typed values (Option B, narrowly).

## Reproduce

- Deterministic: `bash models/run_all.sh discovery|heldout`; `evaluations/conflicts/detect.py --method lex|term|typed|retrieval-only`; `results/evaluate.py`.
- LLM-based (cached responses are in the repository; a cache hit makes no call): `evaluations/llm_eval.py`, `evaluations/conflicts/detect.py --method llm`, `evaluations/adversarial/repro/run_all.sh`.
- Hidden labels: `private/fixtures/`.
