# Pilot log, normalizer A, stage 1

Pilot of the rules in `experiments/controlled-language/rules/` on 32 discovery observations (8 per repository).
Files: `pilot_statements.jsonl` (178 statements), `pilot_observations.jsonl` (32 records), `pilot_local_vocabulary.jsonl` (156 concepts).
Linter result: 0 errors, 0 warnings (`lint.py ... --vocab ... --subset`).

## 0. What this pilot does and does not show

- **One normalizer, who is also the rule designer.** Nothing here measures agreement between independent normalizers. The numbers below describe fit, not consistency.
- **The sample is deliberately hard**, not representative: ACT-001/004/008/011/016/020/036/038, PB-002/004/009/011/018/019/024/028, TMP-001/003/008/012/015/020/026/040, IMM-002/007/008/014/017/020/026/036. It contains 5 of the 11 `unknown` observations and 10 with a non-empty `conflicts` field (35 of 153 have one). Shares below must not be read as estimates for all 153.
- **`pattern` and `modality` were not chosen by hand.** They are computed from the text by `lint.classify` / `lint.modality_of`. The linter check "declared pattern = computed pattern" is therefore trivially true for this pilot.
- **Terms were assigned by a script**: longest match of the surfaces in a hand-written vocabulary against each statement text. This guarantees "one surface, one concept" but produced wrong matches that had to be repaired by hand (§5).
- **`detail` was not normalized.** Behavior that occurs only in `detail` is lost: PB-024 (two more table rows: "mfa not found" with record n/a, and the success row), TMP-008 (the list of 11 states), IMM-007 (a sixth transition, nightly expiry), ACT-016 (three worked examples). Every record has `detail_normalized: false`.
- **`decisions` is self-reported.** The "recorded" part is counted mechanically (assumptions + ambiguities + non-inherited statuses + residual + dropped); the "split / merge / pattern" part is my own count after the fact and is probably low.
- **The 98% verbatim coverage** says that almost every character of claim, uncertainty and conflicts is cited by some span or side field. It does not say the statement means the same as the span.

## 1. Size

| | |
|---|---|
| statements | 178 from 32 observations: mean 5.6, median 5, min 1 (IMM-026, one table), max 11 (PB-009) |
| per repository | actual 38, pocketbase 51, temporal 41, immich 48 |
| distribution (statements: observations) | 1:1, 2:2, 3:2, 4:7, 5:5, 6:5, 7:2, 8:5, 9:1, 10:1, 11:1 |
| normalizable | full 25 (78%), partial 6 (19%), none 1 (3%) |
| statements whose status differs from the observation's | 42 of 178; 16 of 32 observations contain statements with more than one status combination |
| statements with at least one ambiguity / assumption | 46 / 27 |
| confidence | high 152, medium 23, low 3 |
| relations | 98: refines 26, consequence-of 22, depends-on 21, part-of 11, conflicts-with 10, alternative-of 5, exception-of 3 |
| side fields | `uncertainty_notes` on 38 statements, `source_conflict` 14, `rationale` 5, `examples` 3, `source_voice` 9 |
| residual / dropped | 1 residual item (ACT-011), 7 dropped (6 headings, 1 method note) |

## 2. Constructs needed beyond EARS

EARS patterns (plain main clause): 120 of 178 statements (67%): event 59, ubiquitous 29, conditional 22, state 10.
Of these 120, 51 use `IS OBSERVED (NOT) TO` and 6 use `CAN`, so only 63 are EARS "shall" sentences in the strict sense (obligation, prohibition, recommendation).

Other patterns: 58 statements (33%).

| construct | count | observations | verdict |
|---|---|---|---|
| `formula` (`EQUAL`) | 16 | 9 | needed; includes 3 defaults, which is a stretch of the name |
| `ordering` (`BEFORE` / `AFTER`) | 9 | 6 | needed; but 5 of 9 are "only after" or "still true after", not an order between two actions |
| `transition` (`move FROM .. TO`) | 7 | 2 | needed |
| `open-question` (`UNKNOWN:`) | 7 | 4 | needed |
| `non-guarantee` | 5 | 5 | needed |
| `invariant` (`ALWAYS` / `NEVER`) | 4 | 3 | weak: 2 of 4 are "regardless of X" / "never automatically", classified as invariant only because of the keyword |
| `source-note` | 4 | 2 | needed as a second escape |
| `table` (`BY CASE`) | 3 | 3 | needed |
| `definition` (`MEANS`) | 2 | 2 | needed rarely; 1 of 2 was created only to anchor a label |
| `unpatterned` | 1 | 1 | escape |
| `authorization` | 0 | 0 | **not piloted**; no pilot observation was a who-may-do-what rule |

Modalities: MUST 58, MUST NOT 17, OBSERVED 67, OBSERVED NOT 7, CAN 6, NOT GUARANTEED 5, SHOULD 3, SHOULD NOT 1, DEFINITION 2, UNKNOWN 7, NONE 5. **`MAY` was never used.**

Controlled words inside clauses (statements containing them): `ONLY` 12, `UNLESS` 6, `AT MOST` 4, `EACH` 4, `PER` 4, `ONLY IF` 4, `AT LEAST` 3, `EXACTLY` 3, `ONLY AFTER` 3, `EVEN IF` 2, `WHERE` 2, `[[ ]]` 2, `UNTIL` 1, `EVERY` 1, `EVENTUALLY` 1.
Defined but unused in the pilot: `WITHIN`, `CONCURRENTLY`, `ATOMICALLY`, `REPEATED`, `AT MOST ONCE`, `ALL`, `ANY`, `MORE THAN`, `LESS THAN`, `BETWEEN`, `MAY`; flag codes `ACTOR`, `TIME`, `UNIT`.
These are untested design, kept because the non-pilot observations (read, not normalized) contain the corresponding wording.

Constructs that are not EARS and not sentence patterns, but were needed in most observations:

- `status_basis` and per-statement status (42 statements);
- `source_voice` + `conflicts-with` for what another source says (9 statements in 6 observations);
- verbatim side fields for caveats, rationale and examples (60 statement-field uses).

## 3. What could not be normalized safely

| observation | what | where it went |
|---|---|---|
| TMP-015 | Code comment "the SDK will retry the API call": a prediction about an external actor; MUST, SHOULD and IS OBSERVED TO would each decide something. | `UNPATTERNED:` n7 |
| ACT-011 | Uncertainty sentence comparing the docs' "12 months" with the code's span ("matches the minimum budget horizon only when ...; otherwise ... up to 60 months ahead, or fewer"). A comparison of two rules with three conditions. | `residual` |
| ACT-038 | Whole observation is about missing tests. | 3 `SOURCE NOTE:` statements, `none` |
| ACT-036, PB-011, TMP-040, IMM-036 | Core content is an open question; the language holds the question as text only. Nothing about a question is "controlled" beyond the `UNKNOWN:` prefix. | `open-question`, `partial` |
| PB-002 | "must not reveal whether an email belongs to an existing auth record" is a property of two executions. Written as a plain prohibition; the pairwise structure is not expressed, only flagged (`QUANTIFIER`). Counted `full`, which is generous. | n1 |
| IMM-017 | "between trash.days and roughly trash.days + 1 day after trashing (plus queue latency)". | ambiguous segment `[[ ]]` |
| ACT-016 | "(or the current month if there are no transactions)": two readings with different results. | ambiguous segment `[[ ]]` |
| IMM-036 | "the sweep would then expire everything", "clients would still soft-delete": derived predictions. Written with `IS OBSERVED TO` + `MODALITY` ambiguity, which overstates them: nobody observed anything. | n3 to n5, confidence medium |
| IMM-008 | "trashed" has two meanings. The syntax cannot say which meaning a statement uses. | `SYNONYM` flag, two concepts |
| TMP-020, PB-018, ACT-038 | Failure scenarios, an example, a test fixture. | `examples`, verbatim |
| TMP-003, TMP-012 | Tested limitations with intent = intended. | `IS OBSERVED TO` + `LIMITATION` (rule added, §6) |
| IMM-014 | intent = unclear forces `IS OBSERVED TO` for the behavior the test asserts, while the contradicting test *title* becomes the only `MUST`. Faithful to the rules, misleading to a reader. | n1 to n4 |

Losses that the format does not show: rhetorical contrast ("Unlike OTP failures ...", "By contrast ..."), emphasis (capitals such as "NOT carried over"), and the headings that name a rule.

## 4. Where assumptions and flags were needed

81 entries in total (29 in `assumptions`, 52 in `ambiguities`), by code:
`SYNONYM` 16, `IMPLIED` 15, `MODALITY` 10, `REFERENT` 9, `CONFLICT` 8, `QUANTIFIER` 7, `LIMITATION` 5, `BOUNDARY` 3, `SCOPE` 3, `ELSE` 3, `STATUS` 2.

Typical cases:

- `SYNONYM`: two phrases in one observation that probably name one thing (`the amount already held` / `the existing manual hold`; `MFA session` / `MFA record`; `the retention sweep` / `AssetDeleteCheck`; `ErrWorkflowClosing` / the ResourceExhausted error; `budget` / `the counter`). I did not merge them. This is the largest group and it is exactly the glossary question that this variant must not answer.
- `IMPLIED`: making a standalone sentence needed a condition or a link that the observation leaves implicit (the clamp in ACT-008 applies "when To Budget is positive"; DELETE with force emits the AssetDeleteAll event; "asynchronous" = `EVENTUALLY`; "found none" = non-guarantee).
- `REFERENT`: replacing "it", "that", "the same amount", "beyond that", "as for ADMITTED".
- `MODALITY`: "can", "would", "will", "should" in a test title, "only if".
- The `ACTOR` code was never needed: where several components act (IMM-020) the observation names each one.

## 5. Failures during the pilot, and what was changed

1. **Observed-behavior keyword.** The first design used `DOES` / `DOES NOT`. "The default DOES be 180" and "DOES ALWAYS" were unusable with copulas. Changed to `IS/ARE OBSERVED TO` before the pilot statements were written.
2. **Limitation written as obligation (TMP-003, TMP-012).** The rule "intent = intended ⇒ MUST" produced "The Update Registry MUST exist ONLY in memory" and "admitted Updates MUST be lost". Added the `LIMITATION` rule: `IS OBSERVED TO` with intent = intended plus a mandatory assumption entry. Linter enforces it. 5 statements.
3. **Unknown written as non-guarantee (TMP-040).** "could not be established as deterministic" was first written `it is NOT GUARANTEED THAT ... is deterministic`. That asserts more than the observation. Rule added to `ambiguity.md` §6.4.
4. **Two IF clauses (TMP-001.n5).** A rejected Update *and* a converted task needed two conditions; the linter rejected the repeated clause; rewritten with `AND`. Rule made explicit.
5. **Facts inside an unknown observation.** The linter rejected `inferred` statements taken from the uncertainty text of an `unknown` observation (TMP-040.n5, n6) as a status upgrade. The basis `unknown-obs-fact` now covers facts from claim *and* uncertainty of an unknown observation. This is the one place where the rules let a statement be stronger than its observation; it is a rule decision, not something the observation says (12 statements).
6. **`STATUS` flag on every such fact** was first required, then dropped: `status_basis` already says it, and the flag was applied inconsistently by me (5 of 12).
7. **Vocabulary: I broke my own "do not merge" rule.** The first vocabulary had 138 concepts. Checking it against the convention found about 18 groups where I had merged phrases that no observation equates (`client` / `caller` / `API caller` / `frontend caller`; `actual removal` / `real deletion`; `auth record` / `authenticating record`; `force deleted` / `force flag`; state `Accepted` / stage `ACCEPTED`; ...). After splitting: 156 concepts, 15 of them with "possibly the same as" in the definition. Merging happens without noticing; an independent normalizer will merge differently.
8. **Id convention extended** after that check: drop trailing "from / for" phrases, keep qualifiers that name a distinct thing, shortened forms count only within one observation.
9. **One surface, one concept breaks on overloaded words.** `trashed` (status versus isTrashed), `ADMITTED` (stage) versus `Admitted` (state), `budget` (the file versus a category's budget) each needed a longer surface (`reported as trashed`, `stage is ADMITTED`, `target's budget`) to get the right concept. The linter rule is case-insensitive and per repository; it cannot represent a word with two meanings.
10. **Quoted literals matched as terms** (`"Update Admitted/Received"` matched the state Admitted). The script now masks quoted literals. One known leftover: `registry-cleared` in TMP-012.n6 is tagged with the concept `registry`.
11. **Linter**: `n_statements` now counts live statements (needed for the edit procedure, which keeps retired lines).
12. **Exception folding (PB-004).** Folding "skipped in dev mode" into every sibling as `UNLESS` repeats one span four times and made "the cap" a dangling label; a `definition` statement (n6) was added to anchor it. I am not convinced n6 should exist.

## 6. Awkwardness that I did not fix

- **Repetition.** Shared leading clauses are copied 3 to 9 times per observation. ACT-020: the 13-word trigger appears in all 9 statements.
- **WHILE versus IF** was a judgment call in at least 7 observations ("In an envelope budget", "when the app runs in dev mode", "superuser-authenticated", "trash.days = 0"). The rule "named mode or setting = WHILE" helps but does not decide "the caller is superuser-authenticated".
- **Split depth.** PB-009 became 11 statements, PB-028 10. Whether "is only logged and does not fail the login" is one rule or two, and whether "skip the check with a warning" is one effect, was decided case by case.
- **Uncertainty sentences**: behavior claim or caveat? I made about 30 of them statements, and 38 statements carry caveats; the line between the two is soft.
- **`consequence-of` statements** (22) restate what follows from siblings. They double content, and a contradiction check will see them as agreeing with their own premises.
- **Pattern names by keyword** misclassify: `IS OBSERVED TO ALWAYS trash regardless of the setting` is an `invariant`; `returns an error AFTER writing the 200` is an `ordering`.
- **Doc-voice statements** get `MUST` from a doc's "will be" or a test title's "should" (IMM-020.n6, IMM-014.n4). That is a modality decision made by rule.
- **The table threshold** (3 branches) put TMP-008's guard table (2 rows + else) into 4 statements and PB-018's 3 cases into 1.

## 7. Judgment calls per observation (honest estimate)

Self-reported `decisions`: mean 6.5, median 6, range 1 to 14 per observation; about 1.2 per statement.
Of the 6.5, 4.1 are recorded in the output (flags, non-inherited statuses, residual, dropped) and 2.4 are split / merge / WHILE-IF / pattern choices that leave no trace except in `notes`.
I believe the true number of points where a second careful normalizer could differ is higher, roughly 8 to 12 per observation of this difficulty, because each of these also varies:
the wording of the repeated context clause, the choice of subject, which span is cited, and whether a consequence gets its own statement.

Expected disagreement between independent normalizers, most likely first:
(1) number of statements per observation (split depth, uncertainty sentences, consequences);
(2) concept ids, despite the convention (qualifiers and merging);
(3) WHILE versus IF;
(4) which relation type (`refines` versus `depends-on` versus `part-of`);
(5) modality for "can / would / will";
(6) the modal keyword itself should agree well, because it follows from `intent` by rule.

## 8. Open design doubts

1. Does putting intent into the sentence (`MUST` versus `IS OBSERVED TO`) help consistency, or does it only duplicate the `intent` field and make two otherwise identical statements from two sources look different?
2. Is one statement per effect too fine? It maximizes comparability of single rules and multiplies repetition and relation choices.
3. Should consequences ("so", "hence") be statements or a side field?
4. The rule for facts inside `unknown` observations (basis `unknown-obs-fact`, epistemic `inferred`) is my decision; the hard rule "normalizing never upgrades status" can be read as forbidding it.
5. Keyword-driven pattern names are deterministic but semantically shallow; a reviewer may prefer fewer patterns (EARS + formula + table + transition + question) and treat the rest as controlled words only.
6. `detail` must be handled in stage 2; rule proposal: normalize detail-only behavior into statements with spans from `detail` and `epistemic` not above `inferred`.
7. `authorization`, `MAY`, concurrency and idempotency keywords are untested.
