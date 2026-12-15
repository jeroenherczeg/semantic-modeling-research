# 04 — Conflict detection

Status: **completed experiments.** Pipeline `evaluations/conflicts/` (frozen at tag `cl-conflict-pipeline-v1`), runs in `evaluations/conflicts/runs/`, numbers recomputed in `results/summary.json`.

The first study ended with no representation able to detect a contradiction between two statements unless their author had linked them. This experiment asked whether normalization closes that gap. **It does not; an LLM reviewer over plain natural-language statements does, and normalization makes that reviewer slightly worse.**

## 1. Setup

- **No relation link is given to any detector.** This is the first study's adversarial condition made the default.
- **Cases.** 166 in one shuffled, label-free file:
  - 54 development cases (the first study's 30 two-branch scenarios and 24 seeded contradictions), used for tuning, with variant A only;
  - 112 hidden cases written for this experiment by authors who never saw a candidate: 64 on the design repositories, 48 on unseen ones, half compatible. They include 22 conflict/compatible twin pairs on the same feature, 34 conflicts worded differently from the statement they contradict, 49 "hard controls" (closely related but compatible), 20 term collisions, 14 equivalent rewordings.
- **A case is a conflict** when, after applying its changes, the specification contains a contradiction involving a changed statement. Related, refining or equivalent statements are not conflicts.
- **Variants.** A: one unit per observation, the claim text. B: atomic controlled-language statements. C: B with glossary term ids and definitions. D: C with typed assertions. Changes were normalized into each form by agents who saw only a shuffled list.
- **Methods.**
  - `lex`: similarity plus opposite polarity or different quantity (deterministic);
  - `term`: shared content words or shared glossary ids, plus mismatch (deterministic);
  - `retrieval-only`: "the nearest statement is very similar" (control for "related");
  - `typed`: symbolic comparison of typed assertions, variant D only (deterministic);
  - `llm`: retrieve 10 candidates per changed unit (keyword + embeddings + shared terms), one call to Claude Sonnet per case, which must cite unit ids and exact quotes; code verifies the citations. Three trials.

## 2. Main result — hidden cases, majority of three trials

| | A: original | B: controlled syntax | C: + glossary | D: + typed |
|---|---|---|---|---|
| **Design repositories:** conflicts caught (of 32) | 31 | 27 | 28 | 28 |
| false alarms (of 32) | 0 | 0 | 1 | 1 |
| **Unseen repositories:** conflicts caught (of 24) | 24 | 23 | 24 | 24 |
| false alarms (of 24) | 0 | 1 | 2 | 2 |
| **All hidden:** recall | 55/56 (98%) | 50/56 (89%) | 52/56 (93%) | 52/56 (93%) |
| precision | 55/55 (100%) | 50/51 (98%) | 52/55 (95%) | 52/55 (95%) |
| compatible edits wrongly flagged | 0/56 | 1/56 | 3/56 | 3/56 |
| Cases whose verdict changed between trials (of 166) | 0 | 2 | 5 | 2 |
| Input tokens per case | 4,400 | 5,200 | 7,600 | 10,500 |

- **Every normalized variant is equal or worse than A on every row.** Each loses 7 hidden cases that A gets and gains 1 (p ≈ 0.07 per variant: likely, not established). "Better than A" is contradicted by every comparison.
- **Explanation correctness (proxy):** in every addition conflict A detected, a cited statement belonged to an observation the fixture author listed as contradicted (29 of 29).
- **Without the fixture authors' least-certain labels** (83 cases left): A 39 caught / 0 false alarms / 0 missed; B 35 / 1 / 4; C and D 36 / 3 / 3.

## 3. By kind of case (hidden cases, A versus B)

| Slice | A | B | C | D |
|---|---|---|---|---|
| Conflicts in different terminology (34) | 34 | 30 | 30 | 30 |
| Conflicts in the same terminology (22) | 21 | 20 | 22 | 22 |
| Hard compatible controls flagged (49) | 0 | 1 | 3 | 3 |
| Term-collision controls flagged (20) | 0 | 0 | 1 | 1 |
| Equivalent rewordings flagged (14) | 0 | 0 | 0 | 1 |
| Cross-context conflicts caught (2) / controls flagged (6) | 2 / 0 | 2 / 0 | 2 / 0 | 2 / 0 |

The hypothesis predicted the largest gain on differently worded conflicts. That is exactly where normalization lost: the LLM reviewer resolves wording differences from prose without help, and atomization removes context it uses.

## 4. Why the atomic variants lose

- **The decisive statement is not shown.** Ten candidates out of about 200 statements cover less of a specification than ten out of 38 observations. In four of B's five misses on the design repositories, some statement of the contradicted observation was retrieved, but not the one that contradicts. With 30 candidates (post-hoc, one trial) B and C reach 30 of 32, at two to three times A's input tokens.
- **A statement shown without its siblings can mislead.** In the adversary's case I11, the only retrieved statement of the contradicted observation was a "voice of the documentation" `MUST` that agrees with the wrong claim; B missed it in both trials and at k = 30.
- **False alarms come from the normalized base contradicting itself** (37 recorded internal conflicts) and from glossary definitions and typed lines giving the reviewer more surface to object to.
- **The information difference does not explain it.** A post-hoc baseline with the uncertainty and source-conflict text added to A's units ("A+") gives the same hidden-case result as A.

## 5. Deterministic detectors

Hidden cases, 56 conflicts and 56 compatible.

| Method | Variant | Conflicts caught | False alarms |
|---|---|---|---|
| Similarity + polarity/quantity mismatch | A | 29 | 34 |
| | B | 46 | 42 |
| | C | 46 | 41 |
| Shared terms + mismatch | A (content words) | 22 | 27 |
| | B (content words) | 31 | 31 |
| | C (glossary ids) | 49 | 41 |
| "Nearest statement is very similar" | A | 20 | 21 |
| **Typed assertions** | **D** | **24** | **1** |

- **Term identity alone does not detect conflicts.** With glossary ids the term method catches 49 of 56 and flags 41 of 56 compatible cases: it has become "these statements are about the same thing", which is what links were in the first study.
- **Typed assertions are the only deterministic method with precision:** 24 of 25 flags correct, 43% recall, on both design and unseen repositories (15/32 with 0 false alarms; 9/24 with 1). On the development cases: 19 of 34 with 0 of 20.
- Caveats on the typed result: the same author typed a repository's specification and its change statements with a shared spelling registry; on the adversary's 22 cases the check caught 8 of 13 with 3 false alarms of 9 (1 on firm labels); it misses boundary and subsumed-context conflicts because only identical contexts decide; 64–73% of statements carry an assertion; the fidelity judge found 12 typed assertions unsupported by their source.
- **Typed assertions add nothing to the LLM reviewer's result** (D equals C).

## 6. Adversarial review (63 new hard cases)

Classes: same term different meaning, different terms same meaning, overlapping concepts, conditional prohibitions, nested exceptions, temporal ordering, concurrency and idempotency, quantified obligations, partial failure and recovery, multiple contexts; including multi-hop conflicts, conflicts buried in long claims, numeric boundaries, and alarming-looking compatible cases.

| Variant | Conflicts caught (of 34) | False alarms (of 29) | Verdicts changing between two trials |
|---|---|---|---|
| A | 31 | 0 | 2 of 63 |
| B | 28–29 | 4 (all on labels the adversary marked debatable) | 1 of 63 |

C and D were run on a 22-case subset that does not contain the cases B missed, so they are not comparable.

A's failures, reproduced:
- a lexically distant paraphrase whose contradicted unit was not among 10 candidates of a 38-unit specification (retrieval miss);
- one case scored as detected although the cited observation was the wrong one;
- two cases where the contradicting fact exists only in the observation's uncertainty text, which A's view did not carry (the atomic variants caught these).

**Retrieval dilution** (33 addition conflicts, A): contradicted unit among the candidates in 31 with the repository's own 37–40 units, 29 with all four repositories pooled (153 units), 29 with 500 distractor units added; verdict right in 30, 28, 27. Nothing above about 540 units was tested.

## 7. What can and cannot be claimed

**Supported by these experiments**
- An LLM reviewer over retrieved natural-language statements, with mandatory verified citations, detected 55 of 56 hidden conflicts and raised no false alarm on 56 compatible changes, at about 4,400 input tokens per change, with stable verdicts. This is the result the first study lacked.
- Controlled syntax, glossary and typed assertions did not improve it.
- Typed assertions give a deterministic check with high precision and partial recall.

**Not supported / limits**
- All cases were written by one model family and judged by another model of the same family. Real disagreements between people may be less clearly worded.
- Specifications had 15–40 observations per repository. At thousands of statements the candidate retrieval step is the open risk; the dilution test already shows a small decline.
- 48% of hidden cases show the reviewer the old text of a modified observation, which makes the change easier to spot.
- The reviewer is a model: its verdict is evidence for a human reviewer, not a proof. One hit cited the wrong observation.
- The pipeline was tuned on A. B–D used the same parameters; a larger candidate budget narrows the gap but costs more.
