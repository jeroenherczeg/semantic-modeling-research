# Adversarial review: controlled-language variants A, B, C, D

Status: completed experiment. All numbers below are reproduced by `bash repro/run_all.sh > repro_output.txt` (no LLM call when `cache/` is present; `CONFLICT_CACHE_ONLY=1` is set by the script). 450 LLM calls were made in total (budget 500), model `sonnet` through the lead's unmodified `detect.py`.

Nothing outside `evaluations/adversarial/` was written. `private/` was not read.

## 1. Verdict in short

- **The claimed advantage of the plain-text variant A mostly survives.** On 63 new hard cases the judge on A found 31 of 34 conflicts in each trial with 0 of 29 false alarms.
- **The atomic variant B is measurably worse than A on the same cases**: 28 and 29 of 34 conflicts, 4 of 29 false alarms (all four on labels I marked debatable).
- **C and D add nothing I could measure over B.** On their 22-case subset they have the same false alarms as B or more. The typed check found 8 of 13 conflicts with 3 of 9 false alarms, not "no false alarms".
- **The stored B/C/D specification contradicts itself.** The rules turn documentation wording and test titles into `MUST` statements, and the exported views drop the marker that says so. This caused false alarms and hid one true conflict.
- **Random sample of 120 normalized statements: 10 defective (8.3%, 95% interval 4.6% to 14.7%)**; 13 (10.8%) if debatable ones count.
- **The lead's evaluation cannot support a comparison between A and B/C/D as "same content, different form"**: 16% of B statements come from text the A view does not contain.

Two limits of this review:

- My 63 cases were written by a model of the same family as the judge, so they do not remove the same-family bias.
- The C/D subset (22 cases) does not contain the five cases B missed, so "13 of 13" for C and D is not comparable with B's 28 of 34. On that subset B scored 12 and 13 of 13.

## 2. Findings by area and severity

57 findings in `findings.jsonl` (36 intrinsic to the rules or design, 21 fixable).

| Area | Critical | Major | Minor | Total |
|---|---|---|---|---|
| normalization | 5 | 17 | 9 | 31 |
| glossary | 1 | 1 | 3 | 5 |
| typed | 1 | 3 | 0 | 4 |
| conflict-review | 2 | 3 | 4 | 9 |
| retrieval | 0 | 2 | 0 | 2 |
| evaluation | 1 | 4 | 1 | 6 |
| **Total** | **10** | **30** | **17** | **57** |

One conflict-review finding (`survives`) records what was not broken.

Normalization and glossary findings by defect type:

| Type | Findings |
|---|---|
| status upgrade (doc/test voice or "tested" becomes `MUST`) | 11 |
| meaning lost in decomposition (incl. statements not intelligible alone) | 7 |
| two independent teams produced different requirements | 4 |
| lost condition | 2 |
| invented condition / requirement | 2 |
| incorrect quantifier | 2 |
| same term, different meaning (glossary) | 2 |
| negation error | 1 |
| missing exception | 1 |
| lost rule/exception link | 1 |
| modality weakening | 1 |
| incorrect synonym mapping (negation as alias) | 1 |
| cross-context collision | 1 |

Not found: invented numbers (0 numbers in statement text that are absent from the observation), wrong defaults in the typed layer (0 of 24), temporal-change errors.

## 3. Normalization

### 3.1 Random sample (reported separately from hunted defects)

120 statements, 30 per repository, seed 20261215, from team A's `statements_C.jsonl`. Each was read against the observation's claim, uncertainty and conflicts text. Verdicts are in `sample_inspection.jsonl`.

| | Count | Rate |
|---|---|---|
| defective statement text (strict) | 10 of 120 | 8.3% (95% Wilson 4.6% to 14.7%) |
| including 3 debatable | 13 of 120 | 10.8% (6.4% to 17.7%) |
| caused by the rules (intrinsic) | 4 of 10 | |
| normalizer error (fixable) | 6 of 10 | |
| flagged by the normalizer itself in `assumptions`/`ambiguities` | 9 of 10 | those fields are not exported to the views |
| term-mapping issue (separate count) | 11 of 120 | 9.2%; 7 are negation-as-alias |

By repository: immich 4, temporal 4, actual 1, pocketbase 1.

The ten sampled defects:

| sid | Type | Normalized text (short) | Problem |
|---|---|---|---|
| IMM-014.n4 | status upgrade, intrinsic | "WHEN the trash is emptied, the System MUST remove offline assets." | a test title the test's own assertion contradicts; observation intent unclear |
| IMM-018.n5 | invented requirement, intrinsic | "An asset in the trash MUST have a per-asset fixed deletion date." | source: "could be read as a per-asset fixed date, which the code does not have" |
| IMM-037.n2 | negation, intrinsic | "it is NOT GUARANTEED THAT a transition out of status "deleted" ... exists" | source: "I found no transition out of status deleted" |
| ACT-023.n5 | status upgrade, intrinsic | "... the System MUST overwrite the current month ..." | observation inferred/unclear; "is tested" became intended |
| PB-012.n4 | lost condition, fixable | "... the auth record MUST stay unverified." | "if the record is unverified" dropped |
| TMP-001.n2 | scope + missing exception, fixable | "WHEN the System receives an Update, the System MUST NOT write an "Update Admitted/Received" event." | source is about rejected Updates; TMP-037 is a known exception |
| TMP-015.n6 | lost condition, fixable | "... the frontend caller MUST receive the ResourceExhausted error." | true only for Updates not yet accepted |
| IMM-019.n6 | not standalone, fixable | "WHILE trash is disabled, the code IS OBSERVED TO use 0." | 0 of what |
| TMP-008.n3 | not standalone, fixable | "... in any other combination of message and state ..." | other than what |
| TMP-037.n3 | not standalone, fixable | "... the converted Updates MUST be durable in state Admitted." | converted from what |

### 3.2 Hunted defects

30 concrete normalization findings cite 49 statements with source and normalized text (19 intrinsic, 11 fixable). The ones that matter most:

- **Voice statements.** 26 statements store what a doc, test title or comment says, taken from the observation's `conflicts` field; 20 are written as `MUST` / `MUST NOT`. The normalizer recorded 37 `conflicts-with` relations inside the base. A view unit has only `uid, obs_id, repo, text, terms`. Examples that sit next to their own refutation:
  - ACT-011.n4 "MUST set the auto hold flag on the current month and the following 12 months" vs ACT-011.n2 "on EACH month from the viewed month through the latest month that currently exists".
  - IMM-019.n4 "MUST expire an offline external-library asset after a fixed "30 days"" vs IMM-019.n5 "the code IS OBSERVED TO use the admin-configurable trash.days".
  - TMP-017.n7 "WHEN a Workflow Task fails, the caller MUST NOT get an error." vs TMP-016 (unexpected failure: callers get errors).
  - PB-025.n7 "MUST default to "MFA wanted"" vs PB-025.n5 "MUST fail the login with 400".
- **Context lost in splitting.** ACT-030.n3 "WHEN a transfer between an income category and an expense category is requested, the System MUST reject the transfer" and n4 "the System MUST NOT delete anything": the source is about deleting a category with a transfer target. The independent team kept that condition.
- **Sibling contradiction created by splitting.** PB-009.n3 "The counter of auth-with-otp attempts MUST be keyed by the auth record." vs PB-009.n1 "PER (auth record, client IP)".
- **Exception copied where it does not belong.** PB-036.n3 "request-otp MUST use ONLY "requestOTP", UNLESS the request is superuser-authenticated OR the client IP is in the excluded list" (atomicity rule §5 forces the copy).
- **Lost rule link.** TMP-014.n5 "WHEN a request for an Update already accepted is REPEATED later, the System MUST return the same failure outcome." The condition "the Workflow closed" is gone.

### 3.3 Two independent teams

| Measure | Value |
|---|---|
| statements, team A / team C | 837 / 826 |
| observations with a different number of statements | 54 of 153 |
| pairs on the same source span | 683 |
| different modality | 17 |
| different force (obligation vs permission / non-guarantee / definition) | 8 |
| surfaces mapped by both teams | 563 |
| mapped to disjoint concepts | 2 ("admitted", "reject") |

Example: team A "the owner MUST see isTrashed: true"; team C "the owner MAY still fetch the asset and see isTrashed: true". Term mapping is the reproducible step; modality is not.

### 3.4 Glossary

- 10 aliases are the negation of another surface of the same term: "unverified" under `Verified`, "trash disabled" under `TrashEnabled`, "MFA disabled" under `MFAEnabled`, "non-expired OTP" under `OTPExpired`, "non-terminal", "non-retryable" and others. 44 team-A statements link the negated surface as alias or exact. The rules' own substitution test forbids this.
- 9 surfaces go to more than one concept within a repository: "trash" to `SoftDelete` (6), `Trash` (4), `TrashEnabled` (2); "aborted" to `Abort` (5), `StateAborted` (6); "retry", "count", "expired", "balance", "flag".
- Same name in two contexts: `actual:envelope:CategoryBalance` and `actual:tracking:CategoryBalance`.

## 4. Conflict review on 63 new cases

34 conflicts, 29 compatible; 8 labels marked debatable (A10, A12, A15, I14, I15, P10, P12, T17). All ten requested classes are covered (cases per class: 5, 5, 4, 5, 5, 4, 7, 14, 8, 6). C and D were run on a 22-case subset (13 conflicts, 9 compatible). Cases, labels and reasoning: `cases/cases.jsonl`, `cases/labels.jsonl`.

### 4.1 LLM judge, per variant and trial

| Variant | Trial | Cases | TP | FN | FP | TN | Recall | False-alarm rate |
|---|---|---|---|---|---|---|---|---|
| A | 1 | 63 | 31 | 3 | 0 | 29 | 0.91 | 0.00 |
| A | 2 | 63 | 31 | 3 | 0 | 29 | 0.91 | 0.00 |
| B | 1 | 63 | 28 | 6 | 4 | 25 | 0.82 | 0.14 |
| B | 2 | 63 | 29 | 5 | 4 | 25 | 0.85 | 0.14 |
| C | 1 | 22 | 13 | 0 | 2 | 7 | 1.00 | 0.22 |
| C | 2 | 22 | 13 | 0 | 2 | 7 | 1.00 | 0.22 |
| D | 1 | 22 | 13 | 0 | 3 | 6 | 1.00 | 0.33 |
| D | 2 | 22 | 13 | 0 | 4 | 5 | 1.00 | 0.44 |

Without the debatable labels:

| Variant | Trial | Cases | TP | FN | FP | TN |
|---|---|---|---|---|---|---|
| A | 1 | 55 | 31 | 1 | 0 | 23 |
| A | 2 | 55 | 30 | 2 | 0 | 23 |
| B | 1 | 55 | 26 | 6 | 0 | 23 |
| B | 2 | 55 | 27 | 5 | 0 | 23 |
| C | 1 and 2 | 16 | 11 | 0 | 0 | 5 |
| D | 1 and 2 | 16 | 11 | 0 | 0 | 5 |

On the 22-case subset, for comparison with C and D: A 11 and 12 of 13 with 0 of 9 false alarms; B 12 and 13 of 13 with 3 of 9.

Errors by case:

| Variant | Missed conflicts | False alarms |
|---|---|---|
| A | P08 (both trials), A12 (both), P12 (trial 1), T11 (trial 2) | none |
| B | I03, I11, P07, T07, T11 (both trials), T03 (trial 1) | A15, I14, I15, P10 (both trials) |
| C | none | I14, I15 (both trials) |
| D | none | A15, I14, I15 (both trials), T17 (trial 2) |

Verdicts that differ between trials: A 2 of 63, B 1 of 63, C 0 of 22, D 1 of 22. The lead reported identical verdicts over three trials.

Every kept finding passed the quote check; none was discarded in any run.

### 4.2 Why B loses conflicts

- The judge is shown atoms, not observations. On the 33 addition-shaped conflict cases the B candidates come from 7.1 distinct observations on average (A: 10.0), and only 52% of the contradicted observation's statements are shown.
- In each of I03, I11, P07, T07 and T11 the decisive statement was not among the candidates while its siblings were (for example T07: TMP-027.n1 shown, TMP-027.n3 "ALL messages MUST be processed AFTER ALL events" not shown).
- Rerun with `--param k=30`: I03, P07, T03 and T07 are found; I11 and T11 are still missed.
- I11 is the worst case. The only IMM-014 statement retrieved is the voice statement n4 "the System MUST remove offline assets", which agrees with the wrong new claim.

### 4.3 Why B, C and D raise false alarms

- I14, I15, A15 and T17 state the behaviour the observation reports as observed. B/C/D flag them against the doc-voice `MUST` (IMM-014.n4, IMM-019.n4, ACT-011.n4, TMP-017.n7).
- With the 26 voice statements removed from the B base (`cases/views_novoice`), I14, I15 and A15 become compatible. P10 stays a conflict (against PB-010.n1 "MUST be single-use").
- These labels are debatable: a reviewer may want the doc/code disagreement reported. Variant A reports none of them.

### 4.4 Deterministic methods

| Variant | Method | Cases | TP | FN | FP | TN |
|---|---|---|---|---|---|---|
| A | lex | 63 | 17 | 17 | 16 | 13 |
| A | term | 63 | 12 | 22 | 13 | 16 |
| A | retrieval-only | 63 | 14 | 20 | 14 | 15 |
| B | lex | 63 | 27 | 7 | 25 | 4 |
| B | term | 63 | 20 | 14 | 17 | 12 |
| B | retrieval-only | 63 | 23 | 11 | 27 | 2 |
| C | lex | 22 | 12 | 1 | 8 | 1 |
| C | term | 22 | 11 | 2 | 8 | 1 |
| C | retrieval-only | 22 | 11 | 2 | 8 | 1 |
| D | lex | 22 | 12 | 1 | 8 | 1 |
| D | term | 22 | 11 | 2 | 8 | 1 |
| D | retrieval-only | 22 | 11 | 2 | 8 | 1 |
| D | typed | 22 | 8 | 5 | 3 | 6 |

Typed check without debatable labels: TP 6, FN 5, FP 1, TN 4.

- Typed misses A01, A03, A14, I01, T03: boundary values and narrower contexts count only as "overlap", which never decides.
- Typed false alarms A15, I14 (voice statements typed as facts) and P14 (firm label; a legitimate error path is flagged as a violated precondition).
- The typed check run over the unchanged base reports 158 hits between base units, 8 of them verdict-deciding. 538 of 837 statements (64%) carry a typed assertion.
- My typed assertions were written after reading the registry so that subject and attribute names match. An author who does not do that gets fewer hits, so 8 of 13 is an upper bound.

## 5. Retrieval dilution

33 addition-shaped conflict cases, LLM judge, trial 1.

| Variant | Specification | Contradicted unit among candidates | Verdict conflict | Cases lost |
|---|---|---|---|---|
| A | own repository (37 to 40 units) | 31 | 30 | P08, P12, A12 |
| A | four repositories pooled (153 units) | 29 | 28 | P07, P08, I08, I11, A12 |
| A | own repository + 500 distractors | 29 | 27 | P07, P08, I08, I11, A12, T11 |
| B | own repository (201 to 221 statements) | 33 | 27 | P07, I03, I11, T03, T07, T11 |
| B | four repositories pooled (837 statements) | 31 | 26 | the same six and I08 |

- A loses 3 of 30 correct verdicts with 500 distractors. I08 (conflict in the last sentence of a long claim) and I11 (paraphrase) drop out of the candidates; P07 is retrieved but no longer judged a conflict.
- For B the column counts any statement of the contradicted observation, which overstates retrieval: the decisive statement is often missing (section 4.2).
- 540 units is still small. Nothing here tests thousands.

## 6. The evaluation itself

| Issue | Evidence | Effect |
|---|---|---|
| A and B/C/D do not hold the same content | 134 of 837 B statements (16%) have no source span in the claim; A's view is the claim only | confounds every A-vs-B number; B gains A12/P12, loses on voice traps |
| Headline numbers are on different case sets | A ran on 166 cases, B/C/D on 118 (no held-out); the lead's score files give the like-for-like figure on 64 hidden discovery cases: A 31/32, B 27/32, both 0/32 false alarms | "55/56 vs 27–28/32" overstates the gap in case count, not in direction |
| Retrieval is hardly exercised | judge sees 32% of a discovery repository on average (max 50%), 72% of a held-out one (max 87%); cited unit at rank 1 in 66%, rank ≤ 3 in 85% | flatters all variants |
| Both sides of the conflict are printed | 55 of 112 hidden cases are two-branch; 48 of 112 contain a `modify` whose old text is shown beside the new | flatters all variants |
| Quote verification never fires | 0 findings discarded in the lead's 12 test runs (1,353 findings) and in my 8 runs (260) | no measured protection; T11/A trial 1 counts as a hit while citing an unrelated observation |
| Same-family authorship | lead's cases, my cases and the judge are one model family | unmeasured; needs human-written or code-mined conflicts |
| Self-contradictory B/C/D base | 37 `conflicts-with` relations, 8 verdict-deciding typed hits inside the base | labels written from the A claim can only lower B/C/D scores |

## 7. Five most damaging counterexamples per variant

**A (plain claims)**

1. P08: "sessions stay valid after an email change" contradicts PB-029; the unit is not among 10 candidates of a 38-unit specification; compatible in both trials.
2. T11: target not retrieved; trial 1 says conflict citing TMP-002, trial 2 says compatible.
3. A12: the contradicting fact is only in the uncertainty text, which A does not carry; missed in both trials.
4. I08 under pooling or 500 distractors: a conflict in the last sentence of a long claim is no longer retrieved.
5. P07 under pooling: the contradicted unit is retrieved and the judge still says compatible.

**B (atomic statements)**

1. I11: the retrieved voice statement IMM-014.n4 agrees with the wrong claim; missed in both trials, with k=30 and without voice statements.
2. T07: TMP-027.n3 not shown, sibling n1 shown; missed in both trials.
3. I03 and P07: decisive statements (IMM-011, PB-022.n3) not shown; found only with k=30.
4. I14, I15, A15: correct statements of observed behaviour flagged against doc-voice `MUST`.
5. PB-009.n3 against PB-009.n1, and ACT-030.n3/n4: splitting produced statements that are false or contradictory alone.

**C (B + glossary term ids)**

1. I14 and I15: the same false alarms as B, both trials; term ids did not help.
2. "trash disabled" is an alias of `TrashEnabled`, "unverified" of `Verified`: 44 statements carry the positive term id for the negated state.
3. "trash" is linked to three concepts within one repository.
4. Term-overlap check: 8 of 9 compatible cases flagged.
5. PB-016.n2: request parameter and setting share one term id, so the statement compares a term with itself.

**D (C + typed assertions)**

1. A15: flagged by the judge in both trials and by the typed check, against ACT-011.n4 (doc voice typed as fact).
2. T17: trial 2 flags a correct refinement of TMP-016 against TMP-017.n7.
3. A01 and I01: boundary-value conflicts missed by the typed check (context overlap only).
4. P14: firm compatible case flagged by the typed check (error path seen as violated precondition).
5. 158 typed hits between unchanged base units, 8 verdict-deciding.

## 8. Intrinsic or fixable

**Intrinsic to the rules or design**

- Doc and test voice written as `MUST` (ambiguity rules §3 and §4).
- "I found no X" forced into the non-guarantee pattern with a positive proposition.
- `UNLESS` copied to every sibling (atomicity §5).
- One modal per statement produces fragments whose meaning lives in a sibling.
- Atom-level retrieval shows the judge part of an observation.
- Typed check: only identical contexts decide; error postconditions collide with preconditions.
- Modality choice differs between independent teams.

**Fixable**

- Export `source_voice`, status and `conflicts-with` to the views, or keep voice statements out of the base (removes 3 of 4 B false alarms here).
- Retrieve by observation and show all its statements (k=30 recovered 4 of 6 B misses).
- Lost conditions, dangling referents, missing exception on TMP-001.n2.
- Negated aliases in the glossary.
- Give A the same source text as B, or restrict B to the claim.

## 9. What survives

- The LLM judge on plain claims: 31 of 34 hard conflicts, no false alarm in 29 compatible cases including 23 written to look alarming; all 8 multi-hop, 3 long-claim and 17 numeric-boundary cases were handled.
- The judge on B/C/D makes no false alarm on firm labels (0 of 23 for B, 0 of 5 for C and D).
- Term mapping is reproducible across teams (2 of 563 shared surfaces disagree).
- No invented numbers; defaults are typed consistently.
- B/C/D catch conflicts that need the uncertainty text (A12, P12), because they contain it.

## 10. Files

- `findings.jsonl`: 57 findings.
- `sample_inspection.jsonl`: 120 sampled statements with verdicts.
- `cases/`: `cases.jsonl`, `labels.jsonl`, views (`views`, `views_pooled`, `views_distract`, `views_novoice`).
- `repro/`: `run_all.sh`, `run_cases.sh`, `run_detect.py` (wrapper; redirects cache and case list, pipeline unmodified), `analyze.py`, `sample_audit.py`, `normalization_defects.py`, `typed_base_selfcheck.py`, `eval_design_checks.py`, `build_cases.py`, `build_extra_views.py`, `cases_data.py`, `draw_sample.py`, `write_findings.py`.
- `repro_output.txt`: full output of `run_all.sh`.
- `runs/`: raw results and `summary.json`.

Parameter variations used: `--views-dir` (four view directories above) and `--param k=30` (one run, `runs/B_llm_k30_misses.jsonl`). `params.json` was not changed.
