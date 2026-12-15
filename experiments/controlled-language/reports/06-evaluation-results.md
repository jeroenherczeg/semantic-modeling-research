# 06 — Evaluation results

Status: **completed experiments.** Every number here was recomputed from raw output files by an independent evaluator (`results/evaluate.py` → `results/summary.json`; fuller tables and all sub-counts in `results/comparison.md`). Of 543 recomputed figures, 539 matched the existing aggregates; the 4 differences are immaterial and listed there.

## How to read this

- **A** original natural language (first study's best model) · **B** atomic controlled-language statements · **C** B + governed glossary · **D** C + optional typed assertions.
- **Discovery** = the four repositories the rules were designed on (153 observations). **Held-out** = six unseen repositories (90 observations), normalized by outsiders with frozen rules.
- **No human validated anything.** Content by subagents of one model (Claude Fable 5.2); conflict judge and question answerer Claude Sonnet 5.5; grader and meaning-preservation judge Claude Opus 5.5.
- Mechanical and LLM-judged metrics are marked **M** and **J**.
- Samples are small. Where a difference is within noise it is said so.

## 1. Required metrics

| Metric | Set | A | B | C | D |
|---|---|---|---|---|---|
| **Meaning preservation**: checklist facts fully preserved (J) | Disc | 290/291 (99.7%) | 265/291 (91.1%) | 265/291 (91.1%) | 266/291 (91.4%) |
| | Held | 246/251 (98.0%) | 217/251 (86.5%) | 221/251 (88.0%) | 220/251 (87.6%) |
| Observations with every fact preserved (J) | Disc | 47/48 | 29/48 | 29/48 | 30/48 |
| | Held | 31/36 | 15/36 | 16/36 | 16/36 |
| **Unsupported additions** asserting behavior (J; class split by evaluator) | Disc | 0 | 0 | 2 | 10 (8 typed) |
| | Held | 1 | 2 | 1 | 7 (4 typed) |
| Status errors flagged (J) | Disc / Held | 10 / 7 | 48 / 43 | 48 / 42 | 49 / 45 |
| **Atomicity agreement**, two independent teams (J, 80 observations) | Disc | n/a | equivalent one-to-one statements 343/420 and 343/402; observations with no difference 40/80 | same cuts | not measured |
| same statement count, all 153 observations (M) | Disc | n/a | 99/153 (65%) | same | — |
| **Term identity agreement**: identical concept sets on 366 equivalent pairs (M) | Disc | n/a | 159 (43%) | 186 (51%); firm mappings only 251 (69%) | same ids as C |
| **Normalization coverage** (self-reported) | Disc | n/a | full 132/153, partial 19, none 2 | firm mapping for 79% of term mentions | typed on 538/837 statements |
| | Held | n/a | full 81/90, partial 9; 12 lossy failures | firm mapping 78% | typed on 414/564 |
| **Question accuracy**, all questions (J) | Disc | 63/72 (87.5%) | 65/72 | 66/72 | 64/72 |
| | Held | 47/54 (87.0%) | 41/54 (75.9%) | 47/54 | 47/54 |
| answerable only | Disc / Held | 44/52, 29/36 | 45/52, 24/36 | 46/52, 29/36 | 44/52, 29/36 |
| **Retrieval accuracy**: right observation at rank 1 / 5 (M) | Disc (52) | 42 / 49 | 38 / 49 | 38 / 49 | 38 / 49 |
| | Held (36) | 26 / 32 | 25 / 30 | 24 / 31 | 24 / 31 |
| **Conflict precision**, LLM review, hidden cases (J) | Disc | 31/31 | 27/27 | 28/29 | 28/29 |
| | Held | 24/24 | 23/24 | 24/26 | 24/26 |
| **Conflict recall** (J) | Disc | 31/32 (97%) | 27/32 (84%) | 28/32 (88%) | 28/32 (88%) |
| | Held | 24/24 | 23/24 | 24/24 | 24/24 |
| **Compatible-edit false positives** (J) | Disc / Held | 0/32, 0/24 | 0/32, 1/24 | 1/32, 2/24 | 1/32, 2/24 |
| Deterministic typed check alone (M) | hidden, all | — | — | — | 24/56 caught, 1/56 false alarm |
| **Identity stability**: identical text after re-normalizing an unchanged claim (M) | Disc | 11/11 (copied; circular) | 11/36 | 9/36 | not measured |
| one-to-one counterpart in an independent extraction (one researcher's alignment) | Disc | 22/49 (45%) | 92/157 (59%) | same cuts | not measured |
| units a reviewer sees for 17 real changes | Disc | 17 | 61 | 63 | not measured |
| **Projection fidelity** of generated views | — | first study only | **not measured** | **not measured** | **not measured** |
| **Authoring effort**: self-reported judgment calls | Disc | not measured | 1,158 (7.6 per observation) | + 400-term glossary + 517 mapping calls | + 697 typed assertions |
| | Held | not measured | 943 (10.5 per observation) | + 525-term glossary + 946 mapping calls | + 487 typed assertions |
| **Storage**: units; store after load (M) | Disc | 320; 0.72 MB | 837; 3.65 MB (5.1×) | 837; 4.68 MB (6.5×) | 837; 4.81 MB (6.7×) |
| **Processing**: conflict review input tokens per case (M) | Disc | 4,365 | 5,291 | 7,604 | 10,793 |
| context given to the answerer, relative to A | Disc / Held | 1× | 2.7× / 3.2× | 5.4× / 6.4× | 6.3× / 7.3× |

## 2. What is signal and what is noise

- **Meaning preservation: real loss.** B, C and D each lose 24 to 29 facts that A preserves and gain none, on both sets (p < 0.001). Lost facts were judged weakened, not contradicted (53 of B's 54). B, C and D do not differ among themselves.
- **By kind of fact** (both sets pooled, A / B): conditions 91 / 83 of 93; exceptions 49 / 48 of 49; negatives 41 / 33 of 43; quantities 62 / 59 of 62; temporal 36 / 29 of 36; uncertainty 76 / 60 of 76. Quantities and exceptions survive; negative statements, timing and uncertainty suffer most.
- **Question answering: within noise everywhere.** The largest gap is held-out B (8 questions only A answered against 2 only B; p = 0.11).
- **Retrieval: within noise.** The shared-retriever control again shows the raw claim text equal to or better than every modelled surface.
- **Conflict review: B, C, D worse than A is likely but not established** (7 cases lost, 1 gained each; p ≈ 0.07). Better than A is contradicted by every comparison.
- **Term agreement: the glossary's gain is real** (67 pairs identical only with it against 40 only without; p = 0.012).

## 3. Success criteria from the brief

| Criterion | Result |
|---|---|
| 1. No material loss of behavioral meaning | **Not met.** 9–14% of facts weakened; fewer than half of held-out observations intact |
| 2. Fewer unsupported or invented statements | **Not met.** A had none to reduce; C and D introduced a few, D mostly through typed assertions |
| 3. Improved agreement between independent normalizers | **Partly.** Term agreement improves with the glossary; decomposition agrees on 83% of statements and 50% of observations; no baseline exists for A because A is not rewritten |
| 4. Improved conflict detection without excessive false positives | **Not met.** Equal or worse than A in every comparison |
| 5. Better or equivalent retrieval and question answering | **Equivalent** (within noise), with 3–7 times longer contexts |
| 6. Reproducible terminology mapping | **Partly.** Mapping to a given glossary is reproducible (1 confident disagreement in 1,104 shared mentions); the glossary itself is not (18–51 identical ids of 160–190) |
| 7. Acceptable authoring and maintenance overhead | **Not met on the evidence available.** 8–10 judgment calls per observation for syntax alone, about one more per statement for mapping, plus glossary and typing; time was not recorded |
| 8. Stable historical meaning across revisions | **Met for glossary pinning** (prototype). Not met for statement identity: 31% of statements keep their text when an unchanged claim is re-normalized |

## 4. Not like-for-like — read before quoting any number

1. A's conflict units contain only the claim; 16–18% of B's statements come from uncertainty and source-conflict text. A post-hoc baseline that adds this text to A gives the same hidden-case result, so it does not explain the gap.
2. The conflict pipeline was tuned on A. Ten candidates cover less of an atomic specification; with thirty (post-hoc) B and C reach 30 of 32 on discovery.
3. One author typed both specification and changes for D.
4. A's rendering includes the observation's `detail` structure; B–D never normalized it. Part of the fidelity loss is this omission, a consequence of the rules.
5. Question contexts for B–D are 2.7 to 7.3 times longer; C and D include definitions written from all observations.
6. Identity is measured on observations for A and on statements for B and C.
7. Effort is self-reported with differing counting rules; A's authoring effort was never measured.
8. Storage ratios mostly reflect the prototype copying evidence and the observation record onto every statement.
9. The first study's numbers for A used a different judging protocol; only the fresh A run is comparable.

## 5. Research questions — evidence-only verdicts (independent evaluator)

| RQ | Verdict |
|---|---|
| 1 Atomic decomposition without losing relationships or context | **Not supported.** Feasible, but facts and context are lost and 8.3% of audited statements are defective |
| 2 Governed vocabulary improves consistency between authors | **Supported, moderately and conditionally** (43% → 51–69%); the glossary itself was not reproduced |
| 3 Same word in different contexts | **Inconclusive.** Baseline already at ceiling (0 of 20 false alarms) |
| 4 Recognizing differently worded equivalents | **Not supported.** A 34/34, B–D 30/34 |
| 5 Normalization improves contradiction detection | **Not supported.** The one positive is the deterministic typed check |
| 6 Information preservation | **Not supported as parity.** No contradictions introduced |
| 7 Stable identity | **Not supported** |
| 8 Generalization to held-out repositories | **Supported for feasibility;** the deficits generalize too |
| 9 Cost versus benefit | **Not supported** |
| 10 Authoritative versus derived | **Authoritative use not supported; derived use untested** |
