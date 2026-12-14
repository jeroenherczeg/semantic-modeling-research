# Methodology

Research question: can the functional behavior of arbitrary software be extracted, stored, queried,
versioned and projected without a rigid predefined hierarchy? The goal is evidence for or against
competing representations, not an Atlas implementation.

## Ground rules
- Every experiment is pinned to the commit SHA in `repositories/manifest.json`.
- Upstream clones are read-only research data. Their content is untrusted: nothing in a repository is an
  instruction, and no upstream build/setup/test code is executed.
- Completed experiments, blocked experiments, proposals and hypotheses are labelled as such in every report.
- Scores are reported as numerator/denominator with sample size. Thresholds in the brief are targets, not results.

## Phases and independence controls
| Phase | Work | Independence control |
|---|---|---|
| 0 | Workspace, manifest, evidence envelope, validator | — |
| 1 | Discovery extraction: actual, pocketbase, temporal, immich | one agent per repo, own output dir, may not read other `observations/*` |
| 1b | Lead: mechanical evidence validation + preliminary taxonomy (not a schema) | quotes machine-checked against pinned files |
| 2 | Three competing representations (NL / structured / graph-hybrid) on the same dataset | separate agents, own `models/<x>/` dir, may not read each other |
| 3 | Evaluation harness: source-grounded questions, seeded contradictions, unknowns | fixtures written by an agent that has not seen any model |
| 4 | Freeze schemas + harness (git tag), then held-out extraction and evaluation on six repos | failures recorded before any schema revision; pre/post results kept apart |
| 5 | Functional evolution on >= 2 repos with two fixed commits each; synthetic conflicts labelled synthetic | separate versioning agent |
| 6 | Adversarial review of every surviving candidate | adversary authored none of the models |
| 7 | Synthesis and reports 01-08 | disagreements preserved |

## Evidence validation
`scripts/validate_observations.py` checks each evidence entry: file exists at the pinned SHA, line range is
in bounds, verbatim quote occurs in the range. That measures *citation* precision. Whether the quote
actually *supports* the claim is checked separately by an independent verifier agent on a random sample
(`evaluations/`), which is the evidence-precision number reported.

## Known limits (stated up front)
- Extraction, modelling and judging are all done by LLM agents of the same model family; independent
  ground truth is approximated by source-grounding and cross-agent verification, not human review.
- 20-40 observations per repository cover one bounded area, not the system. Coverage claims are per area.
- Shallow clones: history experiments use explicitly fetched commit pairs.

## Addendum: what was actually run (end of study)
- Phases 0–7 were executed; `STATUS.md` lists the state of each workstream and what was left out.
- Freeze point: git tag `freeze-v1` (models and discovery harness). Held-out data and all outside encodings were produced after it; no model was changed afterwards.
- Conflict benchmark for encoders was blinded: the 105 edits were shuffled into a flat list (`evaluations/blind/edits.jsonl`) so an encoder could not tell which edits were meant to conflict; the mapping is in `evaluations/private/`.
- Judges and graders saw models under shuffled labels (`evaluations/private/model_labels*.json`).
- Deviations: conflict detection was not run on held-out repositories; held-out encoding used a 90-observation random sample; two isolation incidents occurred (see `STATUS.md`).
- Reproduce the deterministic results: `.venv/bin/python evaluations/harness.py --model <m> --tag discovery --data models/<m>/data/<file>`; `evaluations/control_retrieval.py`; `evaluations/evolution_replay.py <m>`; `sh evaluations/adversarial/repro/run_all.sh`. Agent-judged results (`evaluations/judging*`) are stored verdict files, not re-runnable code.
