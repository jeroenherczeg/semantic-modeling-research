

---
## agent result: v2:30d138b3170dc40670bebb709efc6703b992e2943afabaed66c9d90d7dea25e4

Typed assertions are written for both files and validate: valid JSON lines, same sids, order and count as the inputs, with only the `typed` field added.

## Counts

| | statements typed / total | assertions | quantity | postcondition | precondition | transition | carrying `status` |
|---|---|---|---|---|---|---|---|
| specification | 132 / 230 | 166 | 91 | 63 | 4 | 8 | 54 |
| changes | 145 / 186 | 188 | 138 | 41 | 4 | 5 | 2 |

Registry size: 158 (subject, attr, unit) entries (148 from the specification, 10 added by changes), 5 (entity, event) entries and 10 action spellings. All subjects, entities and actions are glossary concept ids; the 5 transition events and the state names are my own spellings because no glossary id exists.

## Untyped categories

| category | spec | changes |
|---|---|---|
| procedure or formula (lookup order, dummy hash, signing-key formula, label matching) | 27 | 11 |
| doubtful or no fixed value (covered by a sibling, vague wording, body shape) | 17 | 12 |
| ordering (BEFORE / AFTER / EVENTUALLY, timing) | 12 | 0 |
| qualitative disclosure / NOT GUARANTEED | 11 | 2 |
| logging, hook invocation, internal errors | 11 | 2 |
| definition or scoping (MEANS, PER x) | 11 | 9 |
| UNKNOWN questions and SOURCE NOTES | 9 | 0 |
| no glossary subject (command-line client, dashboard, generic emails) | 0 | 5 |
| total | 98 | 41 |

## Schema gaps

- **Ordering and temporal claims:** not expressible (PB-001.n3, PB-010.n2/n7, PB-013.n6, PB-015.n2, PB-021.n2, PB-028.n9; K044.b.PB-003.n5 only partly).
- **Equal latency / non-disclosure:** PB-002.n1/n6 and K044.a.PB-N02.n1/n2.
- **Arithmetic between quantities:** K123.b.PB-008.n1 (300 s hard cap versus the OTP duration setting), PB-006.n11, K090.b.PB-034.n8, PB-033.n5.
- **Broken dependencies:** K026.b.PB-N03.n1/n2, K116.a.PB-N53.n1/n2, PB-028.n8.
- **Disjunctions:** `when` is a conjunction, so OR statements were split into one assertion per alternative.
- **Exceptions (UNLESS):** encoded as negative `when` conditions; PB-036.n1/n2/n5 were left untyped.
- **Subtypes:** "EACH token duration" does not match the five specific duration settings, so I expanded it into six quantities.
- **Refusal versus success:** the precondition-vs-postcondition rule cannot tell a 4xx rejection from a successful outcome. It will give false positives on PB-032.n1 vs n2/n3 and PB-034.n1 vs n3 if either side is changed. For that reason "The custom duration MUST be >= 0" is typed as a quantity, and OTP/MFA failure cases use a `failure` attribute.
- **Scope and "alone" qualifiers:** "IN auth-with-otp" (K164.a.PB-X16) and "email alone changes" (PB-029.n7 versions) add extra `when` conditions, so they can only produce weak findings against the general rule.

## Judgment calls: 27

Fourteen are subject/attr identity decisions for paraphrased statements:

- "guard against guessing emailed sign-in codes" is typed on the OTP attempt limiter (K093, K073).
- "emailed sign-in code used up / stay valid" is typed on `OTP.consumption_point` and `OTP.deleted` (K083).
- "password sign-in endpoint / token of another account" is typed on `AuthWithPassword` with caller conditions (K072, K018).
- "user changes password / sign-in address" is typed on `RecordToken.invalidated`, which is never compared with `TokenKey.rotated` (K108.b, K134.b).
- "broken MFA rule" is typed on `Authentication.mfa_skipped` and `Authentication.allowed` (K121.b).
- "keep the mfaId usable" is typed as an MFA session transition (K118.b).
- The other eight are: `AuthToken.previous_revoked`, `RequestOTP.email_send_failed`, "record" as auth record, `new_otp_gets_fresh_budget`, rotate versus regenerate the tokenKey, "stay valid for 30 days / two years" as `AuthTokenDuration`, `expiry_affected_by_duration_change`, and "configured OTP length".

Thirteen are encoding choices:

- Unit `digits` for every OTP length, and unit `s` for the bare MFA default of 600.
- The EACH-token-duration expansion.
- `value`, `response_status` and `response_message` as conventions.
- PB-006.n12 and PB-019.n3 typed as `possible`.
- PB-008.n1 left untyped.
- PB-013.n2 typed without its context.
- PB-025.n6/n7 both as `mfa_skipped = false`; PB-032.n7 and PB-034.n9 as `mfa_skipped = true`.
- Transitions for MFA session effects and for record verification.
- Logging left untyped everywhere.

One caveat on independence: a single text-to-assertion rule table serves both files, so identical wording always gets identical assertions. Its shared spellings and the subtype expansion were fixed with the statement texts of both files visible. Each rule uses only the matched statement's wording and the glossary, and no assertion was adjusted to agree or disagree with another statement.

Files are in `/home/jeroen/code/protoku/atlas/semantic-modeling-research/experiments/controlled-language/normalized/discovery`:
- `A/pocketbase/statements_D.jsonl`
- `changes/pocketbase/statements_D.jsonl`
- `A/pocketbase/typed_registry.json`
- `A/pocketbase/TYPED_NOTES.md`

The generator scripts are in `/tmp/claude-1000/s/129898598010/scratchpad/typed_pocketbase/` (`typed.py`, `final.py`, `cat.py`).

---
## agent result: v2:20491f1f7464df865ebf5036a07fbf6394bff19afba895b8d1d56b6bc5792743

Typing is complete for `immich`: both `statements_D.jsonl` files, the registry and the notes are written, and both outputs validate as JSON lines with the same sids, count and fields as the inputs plus `typed`.

## Counts

| | statements | typed | untyped | assertions |
|---|---|---|---|---|
| specification | 193 | 137 | 56 | 154 |
| changes | 124 | 104 | 20 | 132 |

| kind | specification | changes | total |
|---|---|---|---|
| quantity | 60 | 59 | 119 |
| postcondition | 76 | 73 | 149 |
| precondition | 10 | 0 | 10 |
| transition | 8 | 0 | 8 |

- **Registry:** 137 (subject, attr, unit) entries, 5 (entity, event) entries and 20 action spellings. The changes added 15 quantity entries and 2 actions (`open_trash_view`, `album_delete`); every entry has a meaning and `first_used_in`.
- **Status field:** assertions of statements that are not explicit/intended carry `"status": "<epistemic>/<intent>"`. All of these are in the specification; every change statement is explicit/intended.

## Untyped categories (specification / changes)

| category | spec | changes |
|---|---|---|
| descriptive mechanism or scope statement, or restates a typed sibling | 25 | 4 |
| open question (UNKNOWN) or SOURCE NOTE | 9 | 0 |
| temporal or ordering property | 7 | 3 |
| capability or non-guarantee (CAN, MAY, NOT GUARANTEED) | 6 | 0 |
| ambiguous term, referent or disputed `[[ ]]` segment | 5 | 6 |
| checkable but not expressible in the schema | 4 | 7 |

The notes file lists the sids for each category.

## Schema gaps

- **Arithmetic between quantities:** IMM-017.n7, IMM-020.n3, K051.a.IMM-N55.n2. K069.a.IMM-X09.n1 is typed (`deleted_at_age >= 720 h`) but cannot be related to the `TrashDays` default; K105.a.IMM-X01.n1 (two weeks) is untyped.
- **Temporal or ordering:** IMM-002.n3/n6/n8, IMM-012.n5, IMM-020.n8, IMM-023.n2, IMM-036.n3, K135.a.IMM-017.n5, K010.a.IMM-016.n3, K010.b.IMM-016.n2.
- **Prohibited transition without an event:** IMM-007.n7.
- **Exclusive means or disjunction:** IMM-011.n5, K119.b.IMM-N01.n1, K104.b.IMM-N03.n1.
- **Actor-restricted or causal prohibition:** K104.b.IMM-N03.n2/n3, K112.a.IMM-X12.n1/n2.
- **"ONLY IF" on an effect:** only the contrapositive is expressible, so the positive half is not asserted.
- **Pre-state versus post-state:** the same subject and attr appears in `when` and `ensures` with no distinction.
- **Failure outcomes:** a refusal is an outcome in exactly the situation a precondition excludes, which the method would report as a conflict, so IMM-005.n3 is untyped. Endpoint errors are postconditions on the endpoint action and access rules are preconditions on the semantic operation.
- **Permission sets:** "requires permission X" is not a condition on one value; it is typed as a `required_api_permission` quantity with eq, ne or in.
- **By-case stack rule (IMM-026.n1 and its variants):** case conditions overlap between versions, so only the added `Stack.min_remaining_assets` threshold gives a decisive comparison.

## Unsure whether statements share a subject or attr

There are 16 such cases, all listed in the notes. The ones most likely to affect the experiment:

- **Kept apart:**
  - "all-or-nothing" (IMM-003.n1) and "best-effort" (K136.a.IMM-N51.n1) are separate attrs.
  - `queued_for_removal` and `removed_from_disk` are separate attrs.
  - Bare "trashed" is `Asset.in_trash`, distinct from `status = trashed` and from `IsTrashed.value`.
  - `TrashRestore` (the operation) and the `RestoreAll` / `RestoreAssets` endpoints are different spellings, so permission statements on one are not compared with the other.
- **Merged:**
  - `anything_trashed` is shared by IMM-003.n3 and K136.a.IMM-N51.n3.
  - The restore permission is one subject, `AssetRestoreAccess`, although the mapper proposed a new concept for the change.
  - Upload and re-upload are one action.
  - The three motion-video spellings are one subject.
- **Same attr, different action:** `RetentionWindow.restarts` under `SoftDelete` (IMM-031.n4) and under `DeleteAssets` (K155.a.IMM-X06.n2), so these two are not compared.

## Judgment calls: 28

All 28 are enumerated in the notes. The ones that shape the most assertions:

- "EVEN IF X" becomes two assertions: the general one and the same one with X in `when`.
- Statements whose condition sits in a disputed `[[ ]]` segment are left untyped.
- Ten change statements that repeat a specification statement with only the modality keyword or one synonym changed get the same assertions.
- Subjects with no glossary concept use the mapper's `new:immich:...` ids or an uncontrolled spelling (`get_asset_by_id`, `open_trash_view`, `album_delete`).

Files are in `/home/jeroen/code/protoku/atlas/semantic-modeling-research/experiments/controlled-language/normalized/discovery`:
- `A/immich/statements_D.jsonl`
- `changes/immich/statements_D.jsonl`
- `A/immich/typed_registry.json`
- `A/immich/TYPED_NOTES.md`

The build script is `/tmp/claude-1000/s/129898598010/scratchpad/typed_immich/build.py`.

---
## agent result: v2:49fc6d3e89625d8f71db592a070da9d3a44cda36b02b9adffc0e15ebf697c56a

All three outputs are written and validated: both `statements_D.jsonl` files are valid JSON lines with the same sids, order and count as the inputs (200 and 157), and every field other than `typed` is unchanged.

## Counts

| | Specification | Changes |
|---|---|---|
| Statements typed / total | 144 / 200 | 134 / 157 |
| Assertions | 177 | 161 |
| `quantity` | 158 | 136 |
| `precondition` | 11 | 10 |
| `postcondition` | 8 | 15 |
| `transition` | 0 | 0 |
| Assertions carrying `status` | 99 | 0 |

Registry size: 194 (subject, attr, unit) entries, of which 169 were created on the specification and 25 added for the changes. It also holds 16 action spellings (14 specification, 2 changes) and no (entity, event) entries. 79 entries and 5 actions are used by both the specification and the changes.

## Untyped categories

| Category | Spec | Changes |
|---|---|---|
| Open question, source note, unpatterned, empty removal | 17 | 1 |
| Formula (arithmetic between quantities) | 9 | 5 |
| Ordering or mechanism detail | 8 | 2 |
| Restates a sibling statement more vaguely | 5 | 2 |
| Effect over a set of months/categories, recompute triggers | 5 | 0 |
| Relational or scenario property | 3 | 4 |
| Definition or vocabulary note | 3 | 0 |
| Qualitative invariant ("non-existent money", "real funds") | 2 | 5 |
| UI presentation without a fixed checkable value | 2 | 4 |
| Non-guarantee | 2 | 0 |
| Total | 56 | 23 |

## Schema gaps

Sids for each gap are in `TYPED_NOTES.md`.

- **Arithmetic formulas**: balance, To Budget, available funds, automatic hold, mean and cover amounts cannot be expressed (e.g. ACT-001.n1, ACT-004.n1, ACT-007.n1, K086.a.ACT-N53.n1).
- **Clamps bounded by another quantity**: typed only as symbolic bound names such as `amount_upper_bound = "to_budget"`, so subsumption between bounds is invisible (ACT-008.n3, ACT-018.n1, K166.a.ACT-008.n3, K020.b.ACT-008.n2/n3).
- **Absence of a precondition**: typed as `to_budget_restriction = "none"`, which is never compared with a `precondition` (K020.b.ACT-008.n1, ACT-010.n1).
- **"CAN" outcomes of an action**: a `postcondition` has no modality, so these are `quantity` with `modality: possible` plus an `action` field (ACT-019.n5, K020.b.ACT-008.n5). The quantity template does not list `action`; only the comparison table implies it is read, and I did not check `detect.py`.
- **Disjunctions and conjunctions**: "IF a OR b" was split into one assertion per disjunct; "IF a AND b, do nothing" cannot be a precondition and became `takes_effect = false` under a `when`.
- **Temporal order, causal invariants, relations between two results, cross-statement dependencies, quantified scope**: left untyped (e.g. ACT-009.n2, K133.a.ACT-X04.n3, K022.b.ACT-X06.n1, K143.b.ACT-N04, ACT-024.n1).
- **`transition`**: never applicable; flags were typed as `quantity` with `state = on|off`.

## Judgment calls: 31

Thirteen are cases where I was unsure whether two statements share a subject/attr:

- **Month-range cap**: "min(…, N months after the current month)" is typed `MaxMonthsAfterCurrent eq N`, and "never more than N months" as `le N`. K120.a.ACT-N54.n2 (the month a call returns) is put on the same entry.
- **Safe amount bound**: K103.a.ACT-X01.n1 ("valid" balance of 9,007,199,254,740,991) is typed as `SafeAmountBound ge` that number via the glossary definition.
- **"Restart/start at zero"**: typed as `CarriedInAmount = 0`.
- **"No option has been switched on"** (K068.a, K042.a): kept as its own `when` condition, not the rollover flag, so findings against the rollover statements will be weak rather than decisive.
- **"Hold action", "underlying action", "internal action"**: typed on `HoldForNextMonth`, though the glossary mapping is only `related`.
- **"Left to budget"**: typed as `ToBudget.amount`; "no automatic hold is active" is `AutomaticHold.active`, which differs from `AutomaticHold.amount = 0` and `AutoHold.active` used elsewhere.
- **Hold staleness**: `Hold.lowered_automatically_when_funds_shrink` versus `ManualHold.revalidated_on_to_budget_change`.
- **`api_month_summary.fields_reconstruct_to_budget`**: K086.a.ACT-N53.n2 does not name the formula.
- **Note date**: "the day the move was actually made" is typed as `wall_clock_current_date`, with the two-days scenario left out of `when`.
- **Hold write mode**: "set to the entered amount" and "replace the existing hold" both become `write_mode = set`.
- **ACT-030.n3/n4**: typed on the bare `Transfer`, not `DeleteCategory`.
- **K128.a / K128.b versus ACT-013.n3**: no shared spelling; linking them needs the definition that the flag on an income category means auto hold.
- **K144.b.ACT-N03.n3**: `archived_category` is not linked to `HiddenCategory.counted_in_totals`.

The other 18 are typing conventions:

- the cap constant typed without the statement's IF;
- "at least 12" as `ge`, not `eq`;
- the "3 months" constants typed without `when`;
- symbolic clamps;
- `action` on a quantity;
- `to_budget_restriction = "none"`;
- an extra `checks_amount_against_source_balance = true` on K154.a.ACT-N52.n1;
- the note template split into `format` and `leading_word`;
- "BY DEFAULT … UNLESS" as `modality: default`;
- the `category_scope` symbols for set-to-zero;
- "reset the manual hold" as amount 0;
- ACT-011.n4 typed three ways;
- UI offers as `ui_offer_*` preconditions;
- "floored at zero" also as `ge 0`;
- half-rounding as `up` / `down`;
- two pairs of sibling statements sharing one assertion;
- `BlankPriorMonth` with its own attrs;
- a partial typing of K132.a.ACT-X03.n1.

One convention affects how findings fire: null or negative outcomes ("returns false", "do nothing" under a conjunction) are `quantity` with `when`, not `postcondition`. Otherwise "requires c" plus "returns false when not c" would trip the precondition/postcondition rule within a single statement group.

Statements with identical text (after reading "IS/ARE OBSERVED TO" as "MUST") received identical assertions, differing only in `status`.

Files are in `/home/jeroen/code/protoku/atlas/semantic-modeling-research/experiments/controlled-language/normalized/discovery/`:
- `A/actual/statements_D.jsonl`
- `changes/actual/statements_D.jsonl`
- `A/actual/typed_registry.json`
- `A/actual/TYPED_NOTES.md`

The scripts that produced them (`typeit.py`, `reg.py`) are in `/tmp/claude-1000/s/129898598010/scratchpad/typed_actual/`.

---
## agent result: v2:16a653712dd0fcf817ce34e19153075796a985d03cff9710db1139be5cedf051

All three outputs are written and validated: both `statements_D.jsonl` files are valid JSON lines with the same sids, order and count as their inputs, differing only by the added `typed` list.

**Counts**

| | statements | typed | assertions | quantity | precondition | transition | postcondition |
|---|---|---|---|---|---|---|---|
| specification | 214 | 125 | 200 | 176 | 18 | 4 | 2 |
| changes | 171 | 122 | 190 | 160 | 25 | 3 | 2 |
| total | 385 | 247 | 390 | 336 | 43 | 7 | 4 |

- **Registry size:** 184 (subject, attr, unit) entries, 4 (entity, event) entries and 9 action spellings. 14 of these were first needed for the changes (12 subject/attr, 2 events).
- **Identical texts:** 61 change statements have text identical to a specification statement and got identical assertions (44 typed). The other 110 have their own text (78 typed).
- **Status:** 11 specification statements carry a `status` on their assertions (inferred/unclear 6, inferred/observed 3, explicit/observed 1, explicit/unclear 1). No change statement needed one.

**Untyped categories**

| category | specification (89) | changes (49) |
|---|---|---|
| Procedural behaviour with no fixed value, limit or state | 36 | 15 |
| Ordering, sequencing, eventual or two-phase behaviour | 14 | 6 |
| Open questions, source notes, unpatterned remarks | 13 | 2 |
| Unresolved `[[...]]` placeholder | 9 | 4 |
| Inferred implementation observations too doubtful to formalise | 8 | – |
| Locking and concurrency invariants | 4 | – |
| Definitions and distinctions | 3 | – |
| Checkable but not expressible | 2 | 2 |
| Logging and metrics | – | 3 |
| Text identical to an untyped specification statement | – | 17 |

**Schema gaps**

- **Comparison between two quantities or arithmetic:** conditions only compare with a literal.
  - Affected: TMP-023.n1, TMP-024.n1, TMP-025.n1, TMP-026.n1, TMP-027.n2, K082.b.TMP-X16.n1, K088.b.TMP-X06.n1, K041.a.TMP-N51.n1/n3, K062.b.TMP-025.n1.
  - Workaround: a boolean `reached` on the limit concept plus a symbolic `threshold_comparison` (`ge`/`gt`). The counted quantity itself is not typed.
- **Derived numbers:** the onset counts 1500 and 1800 in K079.a.TMP-X01.n1 and K147.a.TMP-X09.n1 cannot be tied to limit × fraction.
- **Transition without a named event:** TMP-008.n5 is untyped; TMP-018.n2/n3 are typed as `terminal=true` on the state concept instead.
- **Ordering and temporal properties:** TMP-009.*, TMP-010.n1–n3, TMP-027.n3, TMP-030.n1/n5, TMP-019.n3, K085.a.TMP-X03.n2, K039.b.TMP-N03.n1. Delivery order is reduced to a symbolic `order_key`.
- **Disjunction:** `when` and `requires` are conjunctions only (TMP-021.n2, TMP-023.n1, TMP-026.n3, TMP-030.n4).
- **Non-guarantees:** TMP-003.n1, TMP-020.n1 and TMP-027.n4 are approximated as `modality: possible` with value false.
- **Absence of a mechanism:** K113.b.TMP-011.n3, K125.b.TMP-037.n3/n4 and K125.b.TMP-034.n5 are only a boolean `exists`/`written`, so statements relying on the mechanism do not become comparable.
- **Refusals cannot be postconditions:** the method would report a refusal outcome against its own precondition, so refusals are a precondition on the negated condition plus an `error` quantity.
- **Percent versus fraction:** there is no conversion, so "90 percent" in K147.a.TMP-X09.n1 is written as 0.9 without a unit.
- **BY CASE statements:** TMP-016.n1, TMP-034.n1 and TMP-035.n3 need several assertions under one sid and are only partly covered.

**Judgment calls: 33**

Fifteen are decisions on whether two statements share a subject and attribute:

- `history.longPollExpirationInterval` is typed as `temporal:api:ServerSoftTimeout`.`value`, following the term alias.
- "Durable", "not persisted" and "must reach the worker even if the host restarts" all go on `Update`.`durable`; "retain an admitted Update" (K074.a.TMP-N53.n2) is left untyped.
- `temporal:update:Abort` is the subject for what waiters receive, including K028.a.TMP-X11 and K102.a.TMP-X10.n3, which do not use the word abort.
- "Run timeout fires" (K028.a.TMP-X11) is typed as `close_cause=run_timeout`, not as closed-without-new-run, so it is not provably the same situation as TMP-014.n2.
- K023.b.TMP-X07.n2 is typed as `rejected_by_server`, via the glossary definition of UnprocessedUpdateRejection.
- "MUST NOT end the Sent Update" (K165.b.TMP-X14.n1) is typed as both `rejected_by_server=false` and `aborted=false`.
- `counts_rejected_updates` is shared by TMP-025.n3, K062.b.TMP-025.n3 and K062.a.TMP-N02.n2.
- "Three quarters / 90 percent of the Update allowance" is typed as the `SuggestContinueAsNewThreshold` default.
- K125.b.TMP-034.n6 reuses `state_after_registry_construction`.
- "Not final" (K156.a.TMP-X04.n1) reuses `StateAborted`.`terminal`.
- One `completion_blocked_by_in_flight_updates` attribute covers TMP-019, K102.a.TMP-X10 and K052.a.TMP-X02.
- `WorkerRejection`.`recorded_in_history` covers TMP-001.n1, K053.a.TMP-N52.n1 and K129.a.TMP-N55.n2.
- The soft-timeout result (TMP-011.n2), K148.b.TMP-X08.n1 and K113.b.TMP-011.n4 are kept on different subjects, so they are not symbolically comparable.
- `UpdateAdmittedEvent`.`written` uses a `trigger` condition so different occasions are disjoint.
- The attempt guard (TMP-030.n3) and K077.b.TMP-X05 / K015.b.TMP-X13 share the action and `WorkflowTaskAttempt`.`value`.

Eighteen are other typing choices, listed in the notes. The ones most likely to matter:

- The constant `FailUpdateWorkflowTaskAttemptCount = 3` is typed only in the specification; in the "> 3, i.e. from the fourth attempt on" variant its value is unclear and left out.
- "On the third/fifth attempt" is typed as `requires attempt ne N`, with no threshold inferred.
- K041.a.TMP-N51.n3 carries only the default value 10 it states.
- "MUST NOT be configured above 10" is typed as `MaxInFlightUpdates`.`value le 10`.
- `ErrWorkflowClosing` is not equated with ResourceExhausted.
- Error messages are typed only when quoted in full.

Files are in `/home/jeroen/code/protoku/atlas/semantic-modeling-research/experiments/controlled-language/normalized/discovery/`:
- `A/temporal/statements_D.jsonl`
- `changes/temporal/statements_D.jsonl`
- `A/temporal/typed_registry.json`
- `A/temporal/TYPED_NOTES.md`

Build scripts are in `/tmp/claude-1000/s/129898598010/scratchpad/typed_temporal/` (`build.py`, `mean.py`, `notes.py`, `val.py`).