# 01 — Normalization findings

Status: **completed experiments.** Rules in `rules/`, data in `normalized/`, raw counts recomputed in `results/summary.json`.
All content was written and judged by LLM agents; no human validated it (see `methodology.md`).

## 1. What was built

A controlled natural language for behavioral statements, developed on the 153 discovery observations and frozen at tag `cl-rules-v1`:

- **Skeleton.** `[IN <interface>,] [WHILE <mode>,] [WHEN <trigger>,] [IF <condition>,] <subject> <MODAL> <predicate> [, UNLESS <condition>].` Fixed clause order, one modal per statement, no pronouns.
- **Modal words carry status.** `MUST` / `MUST NOT` only for intended behavior. Behavior that was only observed is written `IS OBSERVED TO` / `IS OBSERVED NOT TO`. Others: `MAY`, `CAN`, `SHOULD`, `it is NOT GUARANTEED THAT`, `MEANS`, `UNKNOWN:`.
- **Escapes.** `UNPATTERNED:`, `SOURCE NOTE:`, an unresolved segment kept verbatim in `[[ ]]`, and `residual` / `dropped` on the observation record.
- **Per-statement bookkeeping.** Verbatim source spans, status with its basis, relations to sibling statements, assumptions, ambiguities, confidence.

## 2. Coverage

| | Discovery (153 observations) | Held-out (90 observations, outside normalizers) |
|---|---|---|
| Statements | 837 (5.5 per observation) | 564 (6.3 per observation) |
| Fully / partially / not normalizable | 132 / 19 / 2 | 81 / 9 / 0 |
| Statements in one of the four EARS shapes | 661 (79%) | 459 (81%) |
| …of which a true obligation or prohibition (`MUST`, `MUST NOT`) | 420 of 837 statements overall | 325 of 564 overall |
| Statements written as observed-only (`IS OBSERVED (NOT) TO`) | 317 (38%) | 194 (34%) |
| Observations whose statements carry more than one status | 72 of 153 | 62 of 90 |
| Linter errors after the normalizers' own fixes | 0 | 0 |
| Self-reported judgment calls | 1,158 (7.6 per observation) | 943 (10.5 per observation) |
| Recorded failures on held-out data: lossy / awkward / cosmetic | — | 12 / 86 / 40 |

Reading:
- **Every observation could be written in the language at least in part.** 86–90% were judged fully normalizable by the normalizers themselves.
- **EARS alone is not enough.** About one statement in five needed a construct beyond the four EARS shapes: formulas (48), ordering (29), open questions (28), source notes (16), non-guarantees (12), definitions (11), invariants (11), transitions (7), tables (6).
- **A third of the statements are not requirements at all** in the EARS sense; they record what the software was seen to do. A requirements syntax has to carry that distinction or it turns observation into obligation.
- **The work is judgment-heavy:** 8 to 10 recorded decisions per observation, more on unseen repositories.

## 3. What the language could not express

Collected by held-out normalizers before any workaround (`normalized/heldout/*/failures.jsonl`) and by both discovery teams:

| Gap | Examples |
|---|---|
| Nested boolean conditions, nested quantifiers, set expressions | OUT-018, OUT-020, CAL-021 |
| Fallback and precedence chains | CAL-003, CAL-034 |
| Hedged documentation ("typically expire after 10 minutes") forced into `MUST` | CAL-018 |
| Implemented but unreachable behavior | CAL-040 |
| Obligation or advice addressed to another actor when intent is not established | ACT-010, ACT-033 |
| Predictions ("the SDK will retry", "would then expire") | TMP-015, IMM-036 |
| Pairwise properties ("must not reveal whether an email exists") | PB-002 |
| Contrast between two operations where both statements are true | ACT-009, ACT-019, ACT-023, CAL-009 |
| Relative truth (per viewer, per requester, per edition) | CAL-029, CAL-015, CAL-040 |
| An ability matrix per state; one endpoint with several behaviors | OUT-013, OUT-022 |
| Anything stated only in the observation's `detail` structure (not normalized by rule) | PB-024 table rows, TMP-008's eleven states |

## 4. Meaning preservation

One scripted judge (Opus) checked each rendering against the first study's fact checklists; variant A was re-judged with the same protocol. Its discovery fact count reproduces the first study (290 of 291); its other figures differ from the first study's because the judging protocol is new, so only the fresh A run is used for comparison.

| | A: original | B: controlled syntax | C: + glossary | D: + typed |
|---|---|---|---|---|
| Discovery: facts preserved (of 291) | 290 | 265 | 265 | 266 |
| Discovery: weakened / missing | 1 / 0 | 25 / 1 | 25 / 1 | 24 / 1 |
| Discovery: observations with every fact preserved (of 48) | 47 | 29 | 29 | 30 |
| Held-out: facts preserved (of 251) | 246 | 217 | 221 | 220 |
| Held-out: weakened | 5 | 34 | 30 | 31 |
| Held-out: observations with every fact preserved (of 36) | 31 | 15 | 16 | 16 |
| Status errors reported (discovery / held-out) | 10 / 7 | 48 / 43 | 48 / 42 | 49 / 45 |
| False distractors supported | 0 | 0 | 0 | 0 |
| Readability 1–5 (discovery / held-out) | 3.85 / 3.89 | 3.71 / 3.53 | 3.58 / 3.44 | 3.54 / 3.31 |

- **Normalization weakened 9% of facts on the design repositories and 12–14% on unseen ones.** Fewer than half of the held-out observations came through with every fact intact. No fact was contradicted.
- **The losses are mostly uncertainty, timing and condition facts** (of 26 weakened on discovery: 8 uncertainty, 4 temporal, 4 condition, 3 negative, 3 outcome).
- **Status distortion is the dominant defect** (48 flagged against 10 on discovery, 43 against 7 on held-out). Two rules cause most of it: a sentence taken from the uncertainty field defaults to "inferred" even when it is a plain fact, and a documentation or test-title wording becomes a `MUST` statement "in the voice of" that source.
- **Unsupported additions.** The judge flagged 60 items for A on discovery (49 held-out), 7 for B, 12 for C, 15 for D. Almost all of A's are cross-references to other observations and evidence lines, which a single-observation check cannot confirm. Classified by the independent evaluator, items that assert behavior are 0 (A), 0 (B), 2 (C) and 10 (D) on discovery, and 1, 2, 1 and 7 on held-out. **Eight and four of D's are typed assertions** the judge found unsupported by the source.

## 5. Defect rate in the stored statements (adversarial audit)

A random sample of 120 statements from team A, read against source by the adversarial reviewer:

- **10 defective (8.3%; 13 if three debatable ones count).** Four caused by the rules, six by the normalizer. The normalizer had itself flagged 9 of the 10 in the assumptions or ambiguities field.
- **30 further defects found by hunting**, 19 of them intrinsic to the rules. Examples: ACT-030.n3 lost its category-deletion context and reads "the System MUST NOT delete anything"; PB-009.n3 contradicts its sibling n1; IMM-037.n2 turns "I found no transition" into "NOT GUARANTEED THAT a transition exists".
- **The normalized specification contradicts itself in 37 recorded places**, because each source's version of a disputed behavior becomes its own statement (IMM-014.n4 "MUST remove offline assets" beside n1 "IS OBSERVED NOT TO remove").

## 6. Conclusions for this report

1. A controlled language with about ten constructs beyond EARS can hold these observations, including on unseen repositories. **Coverage is not the problem.**
2. **Normalization is a lossy, judgment-heavy rewrite.** It weakened roughly one fact in ten, raised status errors about fivefold (10 → 48 and 7 → 43), and produced a defect in about one statement in twelve.
3. **It did not reduce invented content in any measurable way**; the baseline had no demonstrated invention to reduce.
4. The useful by-products are the things normalizers wrote *next to* the statement: assumptions, ambiguities and per-statement status. Those are review aids, and they exist only because a second reading of the observation took place.
