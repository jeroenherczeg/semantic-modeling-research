# Versioning and identity with controlled-language statements: findings

Researcher: versioning and identity. Status: **completed experiment**; everything about what a product should do is a proposal.
All raw counts are in `results.json`; every number below can be regenerated with `.venv/bin/python run_all.py`
(deterministic given `llm_cache/` and `emb_cache.json`; two consecutive runs gave byte-identical `results.json`).

## Answers in short

| Question | Answer | Basis |
|---|---|---|
| Does atomicity improve change tracking? | **Not in this data.** With one author the natural-language claims (A) gave the exact diff (12 and 5 units, 28/28 observations right). The atomic statements (B, C) gave the right pairs but 28–48 visible units, and 3 (LLM) to 10 (signature) of the 11 unchanged observations were reported as changed. The change was confined to a subset of an observation's statements in 4 of 10 modified observations. | Exp. 1, scored against the first study's ground truth |
| Does normalization make identity more stable across versions? | **No.** Two normalizers worded identical claims differently: of 36 statement pairs from byte-identical claims, 11 (B) and 9 (C) had identical text. | Exp. 1 and 4 |
| Does it make identity more stable across independent extractions? | **Partly, and at a price.** Units with an exact 1:1 counterpart: 22 of 49 observations (45%) versus 92 of 157 statements (59%). Units with no counterpart: 1 of 49 versus 19 of 157. Deterministic matching got worse (top-1 hit 46/48 versus 93/138). | Exp. 2, against **my own** alignment |
| Does the glossary make matching by term signature work? | **No.** Linked 1:1 statement pairs had the identical firm term-id set in 28 of 92 cases; as a matcher the signature found the counterpart for 41 of 138 statements, with ties in 84. | Exp. 2 |
| What does the glossary add? | Three things that A and B cannot do: a rename is mechanical (0 semantic diffs versus 8 claims / 18 statements), a definition change produces a computable review list (median 12 statements per case), and old revisions keep their old meaning. | Exp. 4 and 5 |
| What stays unsolved? | Identity still has to be assigned. A diff between two independent extractions is not usable in any variant. | Exp. 3 |

Limits that apply to everything: two upstream changes, 23 and 28 observations, one model family for extraction, normalization and matching.

## Data, units and blinding

- Variant A: the `claim` of an observation. Variants B and C: the statements in `normalized/evolution/<file>/statements.jsonl` and `statements_C.jsonl` (same cuts and sids; C differs in term ids and sometimes in wording).
- Matchers see an opaque unit id, the text, pattern, modality, terms and a derived trigger. Observation ids and sids are used for scoring only. Cross-references inside texts (`ACT-E13`, `PB-E04`) are masked, because in the D1 files those ids are shared between before and after. Unit order is shuffled.
- Matchers (`matchers.py`):
  - `text`: 0.5 token Jaccard + 0.5 `bge-small-en-v1.5` cosine, one-to-one assignment, pair threshold 0.5. Two rules for "unchanged": token-identical (`text/exact`) or similarity ≥ 0.9 (`text/thr`).
  - `sig`: for B the structural signature (pattern, trigger tokens, own concept ids); for C the set of firmly mapped glossary term ids (exact, alias, subtype). "Unchanged" means an identical signature.
  - `sigtext`: mean of the two.
  - `llm`: sonnet through `claude -p`, no tools.
- Thresholds were fixed before any score was looked at; sweeps are in `results.json`.
- LLM calls: 88 cached responses (6 + 16 + 14 + 52) plus one connectivity test.

## Experiment 1: evolution with one author (D1 before → D1 after)

Ground truth: `experiments/versioning/evolution/<repo>/expected_diff.json`. Actual has 11 pairs (4 unchanged, 7 modified) and 5 added; PocketBase has 10 pairs (7 unchanged, 3 modified) and 2 added. Scoring is at observation level; B and C statements are mapped back to their observation.

| Repo | Variant | Matcher | Pairs correct / wrong / missed | Observations fully correct | Observations reported changed (truth) | Units a reviewer sees: modified + added + removed |
|---|---|---|---|---|---|---|
| actual | A | text | 11 / 0 / 0 | 16 / 16 | 12 (12) | 7 + 5 + 0 = 12 |
| actual | A | llm | 11 / 0 / 0 | 16 / 16 | 12 (12) | 7 + 5 + 0 = 12 |
| actual | B | text/exact | 11 / 0 / 0 | 13 / 16 | 15 (12) | 23 + 23 + 0 = 46 |
| actual | B | text/thr | 11 / 0 / 0 | 14 / 16 | 12 (12) | 15 + 23 + 0 = 38 |
| actual | B | sig | 10 / 1 / 1 | 11 / 16 | 15 (12) | 23 + 24 + 1 = 48 |
| actual | B | llm | 11 / 0 / 0 | 16 / 16 | 12 (12) | 10 + 23 + 0 = 33 |
| actual | C | text/thr | 11 / 0 / 0 | 15 / 16 | 13 (12) | 16 + 23 + 0 = 39 |
| actual | C | sig | 10 / 0 / 1 | 12 / 16 | 16 (12) | 9 + 27 + 4 = 40 |
| actual | C | llm | 11 / 0 / 0 | 16 / 16 | 12 (12) | 11 + 23 + 0 = 34 |
| pocketbase | A | text | 10 / 0 / 0 | 12 / 12 | 5 (5) | 3 + 2 + 0 = 5 |
| pocketbase | A | llm | 10 / 0 / 0 | 12 / 12 | 5 (5) | 3 + 2 + 0 = 5 |
| pocketbase | B | text/exact | 10 / 0 / 0 | 8 / 12 | 9 (5) | 15 + 22 + 2 = 39 |
| pocketbase | B | text/thr | 10 / 0 / 0 | 8 / 12 | 9 (5) | 12 + 22 + 2 = 36 |
| pocketbase | B | sig | 9 / 1 / 1 | 3 / 12 | 12 (5) | 15 + 22 + 2 = 39 |
| pocketbase | B | llm | 10 / 0 / 0 | 9 / 12 | 8 (5) | 6 + 21 + 1 = 28 |
| pocketbase | C | text/thr | 10 / 0 / 0 | 8 / 12 | 9 (5) | 12 + 22 + 2 = 36 |
| pocketbase | C | sig | 10 / 0 / 0 | 6 / 12 | 11 (5) | 8 + 22 + 2 = 32 |
| pocketbase | C | llm | 10 / 0 / 0 | 9 / 12 | 8 (5) | 7 + 21 + 1 = 29 |

(`sigtext` and `C text/exact` rows are in `results.json`; they fall between the rows shown.)

What the table says:
- **A is perfect, and that result is circular.** The first study's researcher wrote both sides and copied every unchanged claim byte for byte, so "identical text" equals "unchanged" by construction. A does not earn this in experiment 3.
- **Pairing is not the problem for B and C.** Text and LLM matchers found all 21 observation pairs. The structural and term-id signatures alone lost one pair in three of four runs.
- **Recognizing "unchanged" is the problem.** Before and after were normalized by different normalizers who each saw one side.
  - Of the 11 observations with byte-identical claims, 36 statement pairs resulted. Identical text: 11 (B), 9 (C). Three observations were cut into a different number of statements (36 before, 39 after).
  - The text matchers reported 5 to 9 of these 11 observations as modified, the signature matchers 9 and 10. The LLM reported 0 of 4 (actual) and 3 of 7 (PocketBase).
  - The three PocketBase misses are instructive. PB-E05 and PB-E08 got an extra statement because the "after" normalizer carried a remark from a field other than the claim (the app handle captured before the hook; the removed nil guard). Those are the two code differences the first study had judged "textually different, functionally unchanged". PB-E10 was cut into 4 statements before and 5 after.
- **The reviewer sees more, not less.** 12 functional changes became 33–48 statement-level changes for actual, 5 became 28–41 for PocketBase. Most of that is the 19 and 7 statements of the added observations, which is legitimate. The rest is rewording.

Does an atomic statement localize a change? My own reading of the 10 modified observations (table in `results.json`, `localization_own_reading`):

| Observation | Before statements changed or gone | After statements changed or new | Localized? |
|---|---|---|---|
| ACT-E01 | 1 of 1 | 1 of 1 | no: the formula is one statement, the changed operand is its WHERE clause |
| ACT-E02 | 1 of 2 | 1 of 2 | yes |
| ACT-E04 | 2 of 3 | 3 of 4 | yes: "writes 0" untouched |
| ACT-E05 | 3 of 4 | 4 of 5 | partly; one "before" statement disappears although nothing about it changed |
| ACT-E06 | 1 of 1 | 1 of 1 | no |
| ACT-E09 | 1 of 1 | 2 of 2 | no |
| ACT-E11 | 1 of 1 | 2 of 2 | no |
| PB-E01 | 3 of 4 | 5 of 6 | partly: one narrowed condition is repeated in three statements, so three are modified |
| PB-E02 | 3 of 3 | 4 of 4 | no |
| PB-E09 | 1 of 1 | 8 of 8 | no |

Four of ten observations keep at least one untouched statement. PB-E01 shows the opposite effect: atomic statements repeat their condition, so one changed condition is three modified statements.

## Experiment 2: the same commit described by two extractors

Reference: `reference_alignment_<pair>.jsonl`, written by me from reading every claim and statement, before any matcher ran, and not revised afterwards. Confidence I recorded: 44 of 49 observation rows high; 129 of 157 statement rows high, 26 medium, 2 low.

Share of D1 units by relation to the other extraction:

| Pair | A: 1:1 | A: cut differently | A: none | B/C: 1:1 | B/C: cut differently | B/C: none |
|---|---|---|---|---|---|---|
| actual before (D1 vs X1) | 4 / 11 | 6 | 1 | 18 / 27 | 3 | 6 |
| actual after (D1 vs X2) | 8 / 16 | 8 | 0 | 27 / 50 | 20 | 3 |
| pocketbase before (D1 vs X2) | 5 / 10 | 5 | 0 | 18 / 30 | 9 | 3 |
| pocketbase after (D1 vs X1) | 5 / 12 | 7 | 0 | 29 / 50 | 14 | 7 |
| **Total** | **22 / 49 (45%)** | **26 (53%)** | **1 (2%)** | **92 / 157 (59%)** | **46 (29%)** | **19 (12%)** |

"Cut differently" is 1:n, n:1, n:m or partial. B and C share cuts and sids, so their shares are identical by construction.

- Atomic normalization raised the 1:1 share from 45% to 59%. It did not make cuts agree: only 15 of 49 observations have all their statements 1:1.
- It repairs and it breaks. In the 27 observations that are not 1:1, 44 of 87 statements do have a 1:1 counterpart. In the 22 observations that are 1:1, 20 of 68 statements do not.
- The "none" share grows because atomic statements expose content that one extractor stated and the other did not (a consequence, a negative fact, a remark from another field).
- Coverage differs much more than cut: the X extractors wrote 20 and 19 observations (123–129 statements) per commit, of which 9–14 observations and 22–45 statements have a D1 counterpart.

How well the matchers recover my alignment (D1 unit → X unit; totals over the four pairs):

| Variant | Matcher | Units with a counterpart | Top-1 is a counterpart | Top-3 contains one | One-to-one assignment: correct / wrong / missed |
|---|---|---|---|---|---|
| A | text | 48 | 46 | 48 | 43 / 3 / 2 |
| B | text | 138 | 93 | 117 | 102 / 32 / 4 |
| B | sig (structural) | 138 | 37 | 58 | 37 / 60 / 41 |
| B | sigtext | 138 | 64 | 85 | 61 / 39 / 38 |
| C | text | 138 | 93 | 116 | 102 / 32 / 4 |
| C | sig (term ids) | 138 | 41 | 69 | 33 / 75 / 30 |
| C | sigtext | 138 | 74 | 101 | 75 / 26 / 37 |

| Variant | LLM: at least one right counterpart | LLM: exactly my set | Links right / extra / missed | Units without counterpart: left unmatched / matched anyway |
|---|---|---|---|---|
| A | 48 / 48 | 43 | 58 / 6 / 1 | 1 / 0 |
| B | 134 / 138 | 74 | 143 / 97 / 10 | 6 / 13 |
| C | 137 / 138 | 84 | 148 / 82 / 5 | 6 / 13 |

- Deterministic text matching is clearly worse on atomic statements (96% → 67% top-1). Statements are short and near-duplicates of their siblings: they share the condition and differ in a few outcome words.
- Signatures do not work as a key. Adding the signature to text similarity made matching worse than text alone (64 and 74 versus 93).
- The LLM finds a right counterpart almost always in all variants, but for statements it also lists many that I did not (97 and 82 extra links). Some of those are probably legitimate; I did not adjudicate them, so the "extra" counts are an upper bound on LLM error and partly a measure of my strictness.
- C is slightly better than B with the LLM (84 versus 74 exact sets). With four pairs that difference is not established.

Does the glossary give two independent normalizers the same term ids? For the 92 statement links I marked 1:1:

| Measure | C (glossary ids, firm mappings) | B (each normalizer's own concept ids) |
|---|---|---|
| Identical term set | 28 / 92 | 7 / 92 |
| At least one shared term | 76 / 92 | 73 / 92 |
| Mean Jaccard of the term sets | 0.62 | 0.33 |
| Mean Jaccard of non-linked statement pairs (19,588) | 0.10 | 0.05 |

The glossary roughly doubles term agreement, and term overlap separates linked from non-linked pairs. It is not enough for an identity key, for two reasons visible in the data. Sibling statements share one term set (84 of 138 statements had a tie for the best signature score). And much of the vocabulary is outside the glossary: the X normalizers left 57–138 term occurrences per file unmapped and 40–75 `related`, so 17–38 statements per X file have no firm term at all.

## Experiment 3: evolution across extractors (X before → the other X after)

No shared ids exist. Upstream nothing was removed; actual has 12 functional changes, PocketBase 5. The expected picture per X observation is in `reference_alignment_x_<repo>.jsonl` (20 rows follow from the D1 ground truth through my alignments, 19 are my reading only).

Observation level (for B and C: statements aggregated to observations):

| Repo | Variant | Matcher | Pairs correct / wrong / missed | Reported unchanged / modified | Reported added (new behavior / spurious) | Reported removed (all spurious) |
|---|---|---|---|---|---|---|
| actual | A | text | 14 / 0 / 4 | 0 / 14 | 6 (4 / 2) | 6 |
| actual | A | llm | 13 / 0 / 5 | 4 / 9 | 7 (5 / 2) | 7 |
| actual | B | llm | 11 / 2 / 7 | 0 / 13 | 7 (4 / 3) | 7 |
| actual | C | llm | 14 / 0 / 4 | 0 / 14 | 6 (5 / 1) | 6 |
| pocketbase | A | text | 16 / 0 / 2 | 0 / 16 | 3 (1 / 2) | 3 |
| pocketbase | A | llm | 17 / 0 / 1 | 13 / 4 | 2 (1 / 1) | 2 |
| pocketbase | B | llm | 17 / 0 / 1 | 0 / 17 | 2 (1 / 1) | 2 |
| pocketbase | C | llm | 17 / 0 / 1 | 1 / 16 | 2 (1 / 1) | 2 |

Statement level, what a reviewer of B or C would see (LLM matcher):

| Repo | Variant | Unchanged | Modified | Added | Removed | Removed if n:1 claims are not counted | Visible total | Truth |
|---|---|---|---|---|---|---|---|---|
| actual | A (observations) | 4 | 9 | 7 | 7 | 6 | 23 | 12 |
| actual | B | 52 | 17 | 56 | 54 | 27 | 127 | 12 |
| actual | C | 57 | 8 | 60 | 58 | 43 | 126 | 12 |
| pocketbase | A (observations) | 13 | 4 | 2 | 2 | 1 | 8 | 5 |
| pocketbase | B | 65 | 23 | 41 | 36 | 15 | 100 | 5 |
| pocketbase | C | 83 | 5 | 41 | 36 | 23 | 82 | 5 |

- **Spurious removals per variant** (nothing was removed upstream): A 7 and 2 observations; B 54 and 36 statements; C 58 and 36 statements. Part of the B/C figure is my own harness: the LLM was asked for one-to-one pairs in chunks, and 13–27 pairs per run named an "after" statement that another chunk had already claimed. Without those, 15–43 removed statements remain.
- **Spurious additions**: A 2 and 1 observations. For B and C at least 16–17 added statements per run sit in observations that are neither new nor counterparts of a modified observation.
- The best single result is A with the LLM on PocketBase: 8 visible units against 5 true ones, 11 of 13 unchanged observations recognized. On actual no variant comes close.
- For B and C the observation-level "unchanged" is almost never reached (0 or 1), because my aggregation requires every statement of both observations to pair as unchanged. That rule is strict; the statement-level table is the fairer view of B and C.
- The LLM does recognize unchanged statements across extractors (52–83 pairs), and it reports fewer false modifications with C than with B (2 versus 11–14 modified statements inside observations I expect unchanged). The glossary terms seem to help the model here; two repos are too few to be sure.

Conclusion for the first study's claim: re-extraction still cuts differently after normalization, and a diff of two independent extractions buries the 12 or 5 real changes under extraction differences in every variant.

## Experiment 4: operations on identity in the revision store

`exp4_identity_ops.py` imports `experiments/versioning/vstore.py` unchanged. Nine small tests, all passing; data is real unless marked. "Decisions" counts identities a reviewer must look at (my bookkeeping, not measured effort).

| Operation | Data | A: diff, identity | B/C: diff, identity | Decisions A | Decisions B/C |
|---|---|---|---|---|---|
| Modification | real, PB-E01 | 1 modified | 3 modified + 2 added, 1 untouched; identity kept for 4 | 1 | 5 |
| Addition | real, ACT-E13 and its effect on ACT-E01 | 1 added + 1 modified; partial change set refused | 5 added + 1 modified; reviewer must pick which of the 5 a dependent refers to | 2 | 7 |
| Removal of one rule | synthetic edit of real ACT-E05 | shows as a modification of the observation | 1 tombstone, 3 untouched | 1 | 1 |
| Split of a coarse unit | synthetic composition of real PB-E01 + PB-E02 | 1 superseded, 2 new; dependents must be re-pointed | no split at all: 7 statement identities survive | 3 | 0 |
| Split by normalizer cut | real, PB-E10.n4 → n4 + n5, claim identical | nothing happened | 1 superseded, 2 new, for unchanged behavior | 0 | 3 |
| Merge | real, X1-ACT-07.n4 + n5 → ACT-E03.n5 | not needed | 2 superseded, 1 new | 0 | 2 |
| Supersession | real, PB-E09 | 1 successor | 8 successors | 1 | 1 |
| Equivalent rewrite | real, 11 observations with identical claims | 0 diffs | 25 (B) or 27 (C) of 36 statement pairs show as semantically modified (text projection) | 0 | 25–27 |
| Term renamed | synthetic rename on real D1_actual_after | 8 claims modified | B: 18 statements modified. C with term-id projection: 0 semantic, 18 non-semantic | 8 | B 18, C 1 |
| Term definition changed | synthetic on the same data | store diff empty; 8 of 16 claims contain the words | B: empty. C: 18 statements in 8 observations flagged stale | unknown | B unknown, C 18 |

- **Where atomic statements help:** removing or changing one rule inside an observation, and a coarse unit whose halves evolve differently. The split the first study predicted for a merged PB-002 disappears if statements are the identity-bearing unit.
- **Where they cost:** every modification and addition touches more identities, and dependencies must name a specific statement.
- **A new failure class:** identity churn from the normalizer rather than from the product. The same claim normalized twice gives different wording (25–27 of 36 statement pairs) and sometimes a different cut (3 of 11 observations).
- **Positional sids are not identities.** `<obs>.n<k>` (FORMAT.md) pairs the right statements in 51 of 57 cases where the sid exists on both sides; 6 same-sid pairs are different rules (ACT-E04.n2 is "nothing is held" before and "a manual hold of 0 means use the automatic hold" after). The store refuses to reuse a removed sid, so identities must be minted.
- **Can a term signature absorb rewording?** Projecting statements to their firm term-id set makes 26 of the 36 reworded pairs compare equal (ACT-E03: 6 of 6). The same projection hides 3 of 11 statement changes I read as real (the three PB-E01 conditions) and any change of a number (synthetic test: "more than 9" → "more than 5" files as non-semantic). It can rank candidates; it cannot decide "unchanged".

## Experiment 5: glossary evolution

### 5a. Prototype of terminology.md section 9 (`glossary_versioning.py`)

Run on the real actual glossary and the 200 discovery statements that pin it, with the real case GC-ACT-01 (To Budget):

| Step | Result |
|---|---|
| Editorial edit of the definition | hash changes, `rev` stays 1, 0 of 200 statements stale |
| Definition change (rev 1 → 2, old text kept in `history[]`) | 42 statements in 18 of 38 observations stale; 158 current |
| A statement still pinned to the old hash | resolves to rev 1 and the old definition |
| The whole old revision rendered | contains the old definition, never the new one |
| The same statement re-pinned to the new hash | resolves to rev 2, the new definition, status current |
| Rename of another term (tombstone + `alias_of`) | the 14 statements that reference it follow the alias; no additional stale statement |

Staleness needed only the two glossary revisions and the statements' term ids, as R9.4 claims. Two gaps showed up:
- The pin is spelled three ways in the normalized sets (`{"version","sha256"}`, `label:<sha>`, `label@sha256:<sha>`), and the per-term `rev` is present in some files (903 entries in discovery/temporal) and absent in others (0 in discovery/actual). The prototype parses the hash out of all three.
- A firm-only staleness rule misses terms the glossary itself marks ambiguous: every link to `temporal:update:InFlightUpdate` has mapping `ambiguous` (12 statements, 0 firm). Staleness must count `ambiguous` and `related` links.

### 5b. Which observations does a definition change affect? (16 cases, answers hidden)

Predictions are in `glossary_change_predictions.jsonl` (4 methods × 16 cases). I cannot score them; the lead will. The table shows how many observations each method flags and how many statements a term-id rule would mark stale.

| Case | Observations | keyword | term-id (firm) | term-id + related/ambiguous | llm | Stale statements firm / all, of total |
|---|---|---|---|---|---|---|
| GC-ACT-01 To Budget | 38 | 19 | 18 | 18 | 10 | 42 / 42 of 200 |
| GC-ACT-02 existing month | 38 | 9 | 10 | 10 | 10 | 15 / 15 of 200 |
| GC-PB-01 expired OTP | 37 | 5 | 5 | 6 | 5 | 13 / 15 of 230 |
| GC-PB-02 auth method | 37 | 7 | 5 | 5 | 3 | 13 / 14 of 230 |
| GC-PB-03 verified | 37 | 7 | 2 | 2 | 4 | 9 / 9 of 230 |
| GC-TMP-01 in-flight Update | 40 | 8 | 0 | 6 | 8 | 0 / 12 of 214 |
| GC-TMP-02 rejected Update | 40 | 9 | 4 | 9 | 8 | 11 / 17 of 214 |
| GC-TMP-03 soft timeout | 40 | 3 | 3 | 3 | 3 | 9 / 9 of 214 |
| GC-IMM-01 trashed asset | 38 | 19 | 11 | 17 | 6 | 18 / 31 of 193 |
| GC-IMM-02 permanently deleted | 38 | 7 | 7 | 10 | 17 | 13 / 17 of 193 |
| GH-CAL-01 busy | 15 | 6 | 4 | 4 | 1 | 6 / 6 of 76 |
| GH-OUT-01 deleted | 15 | 13 | 10 | 11 | 7 | 34 / 36 of 109 |
| GH-MED-01 pending | 15 | 4 | 2 | 2 | 3 | 2 / 2 of 95 |
| GH-RED-01 expired | 15 | 15 | 8 | 8 | 2 | 18 / 18 of 91 |
| GH-FA-01 request | 15 | 12 | 5 | 5 | 3 | 10 / 10 of 72 |
| GH-SEN-01 escalating | 15 | 3 | 2 | 2 | 1 | 2 / 2 of 121 |
| **Total** | 473 | 146 | 96 | 118 | 91 | 215 / 255 of 2,682 |

How the methods relate to each other (the LLM is not ground truth):
- Of 118 observations flagged by term id (all mappings), the LLM calls 74 affected and 44 not.
- Of 146 flagged by keyword, the LLM calls 75 affected and 71 not.
- The LLM calls 17 observations affected that term ids do not flag; 9 of them contain neither the word nor the term link. Six of those are in one case (permanently deleted), where the affected observations talk about the consequence without using the term.
- Keyword and term id disagree most where a word is overloaded: "expired" hits all 15 redis observations, the term id 8; "request" hits 12 of 15 fastapi observations, the term id 5.

The keyword phrases and the case-to-term mapping are my choices (tables at the top of `exp5_glossary.py`). I mapped each case to the specific term and, where one exists, the bare-word disambiguation entry. I did not follow glossary relations, so terms defined with the changed term (the in-flight limit, the budget month range) are not flagged. That is a known source of misses for the term-id method.

### 5c. Should a definition change be a functional change set that requires review?

Yes, on this evidence.
- **Without it the change is invisible.** In the store, a changed definition alters no statement: the diff of 50 real statements is empty for A, B and C. For A and B nothing at all is flagged; the statements keep their identity and silently mean something else.
- **The affected set is computable but not exact.** Term ids give a review list mechanically. Measured against the LLM's judgment the list is too long by about a third (44 of 118) and misses about a fifth (17 of 91). So the list needs a human or model pass, and it needs a second pass over statements that depend on the term without naming it.
- **The cost is bounded and uneven.** Statements flagged per case: median 12 (firm) or 14.5 (all mappings), range 0–42. As a share of a repo's statements: 1.7% (escalating, 2 of 121) to 33% (deleted, 36 of 109). A central quantity such as To Budget touches 42 statements in 18 of 38 observations.
- **Proposed shape:** one change set holding the glossary operation and, per stale statement, either a re-pin (meaning unaffected, non-semantic) or a modification, applied atomically like any other functional change. The store already refuses the partial version of such a set when dependencies are declared.

## What stays unsolved

1. **Identity is still assigned, not derived.** No signature (structural or term-id) and no deterministic similarity recovered identity reliably; the LLM proposes pairs well but over-links, and "modify or supersede" remains a judgment.
2. **Normalization is itself non-reproducible.** It adds a second source of churn on top of extraction: different wording for the same claim, different cuts, statements pulled from fields other than the claim. A store of normalized statements needs either incremental normalization (only re-normalize what changed, keep the rest byte-identical) or a matcher in front of every write. Neither was tested here.
3. **Cross-extractor diffs are unusable** in all three variants. Coverage differences dominate.
4. **Changes of numbers and conditions are invisible to term signatures**, and repeated conditions multiply one change into several modified statements.
5. **Glossary coverage is partial.** 5–138 unmapped term occurrences per file; each normalizer invents its own `new:` ids, which cannot match across normalizers.
6. **Definition-change impact beyond direct term links** (terms defined with the changed term, statements that state a consequence) is not handled by term ids.

## Which results depend on my own judgment

| Result | Depends on |
|---|---|
| Exp. 1 pairs, classification, diff sizes | first study's ground truth only (written by one researcher, who also wrote both sides) |
| Exp. 1 localization table | my reading of 10 observations |
| Exp. 2, all of it | my reference alignment; not checked by a second reader |
| Exp. 3 expected picture, "spurious" counts | D1 ground truth mapped through my alignments (20 rows), my reading alone (19 rows) |
| Exp. 4 decision counts | my bookkeeping rule |
| Exp. 5b term-id and keyword predictions | my case-to-term mapping and keyword phrases |
| Exp. 5b agreement figures | the LLM's verdicts, not ground truth |

Circularity to keep in mind:
- The A result in experiment 1 is produced by copy-paste of unchanged claims by the author of the ground truth.
- My alignment was written by the same kind of model that matched against it; agreement between the LLM matcher and my reference may reflect shared reading habits.
- The 1:1 share for statements is measured on cuts I had read while aligning observations; I tried to judge each statement on its own, but the two levels are not independent.
- Small numbers: 2 changes, 49 D1 observations, 157 D1 statements, 4 extraction pairs, 16 glossary cases. Differences of a few units between B and C are not established.

## Failures and deviations recorded

- The structural and term-id signature matchers failed as identity keys; they are reported, not tuned.
- The chunked one-to-one LLM diff dropped 13–27 statement pairs per B/C run in experiment 3 because a second "before" statement claimed an already paired "after" statement. Both the raw and the corrected removal counts are reported.
- The observation-level aggregation rule for B/C makes "unchanged" nearly unreachable across extractors; flagged where used.
- Thresholds were not tuned. The sweeps in `results.json` show pairing is stable for pair thresholds 0.3–0.5 and starts to miss A pairs above that (PocketBase from 0.6, actual from 0.7); for "unchanged" no threshold separates rewording from change (ACT-E01's real operand change scores above 0.9, ACT-E03's rewording below).
- I did not read `private/` or `evaluations/conflicts/`, executed no repository code, and wrote only inside `evaluations/evolution/`.

## Files

| File | Content |
|---|---|
| `run_all.py` | runs everything, writes `results.json` |
| `common.py`, `matchers.py` | loading, blinding, similarity, LLM cache, matchers, scoring |
| `build_reference_alignment.py` → `reference_alignment_*.jsonl` | my alignments (4 same-commit pairs, 2 cross-extractor) |
| `exp1_evolution.py`, `exp2_reextraction.py`, `exp3_cross_extractor.py` | experiments 1–3 |
| `exp4_identity_ops.py` | experiment 4 (imports `vstore.py`) |
| `glossary_versioning.py`, `exp5_glossary.py` | experiment 5 |
| `glossary_change_predictions.jsonl` | 64 prediction rows for the lead |
| `results.json`, `results_parts/` | all raw counts |
| `llm_cache/`, `emb_cache.json`, `llm_calls.log` | caches that make reruns deterministic |
