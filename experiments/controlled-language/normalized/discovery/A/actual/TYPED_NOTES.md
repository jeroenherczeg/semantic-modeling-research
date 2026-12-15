# Typed assertions (variant D) – repo `actual`

Outputs: `statements_D.jsonl` next to each `statements_C.jsonl` (specification and changes), `typed_registry.json` in this directory.
Every line is the input line plus a `typed` list; nothing else was changed (checked field by field, same sids, same order, 200 and 157 lines).
Statements with identical normalised text ("IS/ARE OBSERVED TO" read as "MUST") received identical assertions, each typed from its own text; only the `status` differs.

## Counts

| | Specification | Changes |
|---|---|---|
| Statements | 200 | 157 |
| With at least one assertion | 144 | 134 |
| Assertions | 177 | 161 |
| `quantity` | 158 | 136 |
| `precondition` | 11 | 10 |
| `postcondition` | 8 | 15 |
| `transition` | 0 | 0 |
| Assertions carrying a `status` (statement not explicit/intended) | 99 | 0 |

Registry: 194 (subject, attr, unit) entries (169 created while typing the specification, 25 added for the changes), 16 action spellings (14 specification, 2 changes), 0 (entity, event) entries.
79 of the 194 entries and 5 of the 16 actions are used by both the specification and the changes.

## Deliberately untyped

| Category | Spec | Changes |
|---|---|---|
| Open question, source note, unpatterned text, empty removal (no behaviour asserted) | 17 | 1 |
| Formula: arithmetic between quantities (sum, min, mean, a + b - c) | 9 | 5 |
| Ordering or mechanism detail (before/after, "only after", change triggers, unawaited writes) | 8 | 2 |
| Restates a sibling statement in vaguer words | 5 | 2 |
| Effect over a set of months or categories, recompute triggers (scope not expressible) | 5 | 0 |
| Relational or scenario property (compares two things, needs several steps) | 3 | 4 |
| Definition or vocabulary note | 3 | 0 |
| Qualitative invariant with undefined terms ("non-existent money", "real funds") | 2 | 5 |
| UI presentation or listing without a fixed checkable value | 2 | 4 |
| Non-guarantee | 2 | 0 |
| Total | 56 | 23 |

## Where the schema could not express a checkable property

- Arithmetic between quantities: ACT-001.n1, ACT-002.n5, ACT-004.n1 (only "last month's overspending <= 0" and "total budgeted stored negated" were typed), ACT-004.n2, ACT-005.n1, ACT-007.n1, ACT-020.n2, ACT-020.n3, ACT-025.n1, ACT-034.n3, K086.a.ACT-N53.n1, K092.b.ACT-025.n1, K066.a.ACT-034.n4.
- Bounds that are other quantities, not constants (clamps): ACT-008.n3, ACT-018.n1, ACT-020.n1, ACT-021.n1, K166.a.ACT-008.n3, K020.b.ACT-008.n2/n3, K154.a.ACT-N52.n1. Typed only as symbolic bound names (`amount_upper_bound = "to_budget"`), which compare as symbols; "at most To Budget" and "at most To Budget + existing hold" are reported as different symbols although one may subsume the other.
- Absence of a precondition: K020.b.ACT-008.n1 ("MAY be performed for ANY To Budget value"), ACT-010.n1 ("no precondition on To Budget"), ACT-009.n7, ACT-029.n8, ACT-020.n9. Typed as a symbolic quantity (`to_budget_restriction = "none"`), which the method never compares with a `precondition`.
- "CAN" outcomes of an action: ACT-019.n5, K020.b.ACT-008.n5. A `postcondition` has no modality, so they are `quantity` with `modality: possible` plus an `action` field. The schema's quantity template does not list `action`; the comparison table ("if both name one, the same action") suggests it is read. If it is ignored, these two compare against every assertion on To Budget / budgeted / balance amounts.
- Disjunctive conditions (IF a OR b): ACT-013.n2, ACT-031.n1, K128.a.ACT-013.n2, K144.a.ACT-027.n2 were split into one assertion per disjunct. "IF a AND b, do nothing" (ACT-020.n4, ACT-021.n5 and their change copies) cannot be a `precondition` (requires NOT(a AND b)); typed as `takes_effect = false` under a `when`.
- Temporal order and "only at the instant": ACT-009.n2, ACT-011.n3, ACT-025.n8 (typed as a boolean), ACT-026.n9, ACT-033.n8, K020.a.ACT-N02.n1, K003.a.ACT-N56.n2.
- Qualitative invariants: ACT-008.n6, ACT-033.n7, K133.a.ACT-X04.n1, K133.a.ACT-X04.n3 (causal: "never be the reason that"), and the change copies of ACT-008.n6.
- Relations between two results: K022.b.ACT-X06.n1, K031.b.ACT-X15.n1 (two lines end with different dates), K058.b.ACT-N01.n2 (sufficiency), ACT-014.n3, K086.a.ACT-N53.n3.
- Dependencies on another statement's behaviour: K143.b.ACT-N04.n1/n2 (panel built from note lines; only `leading_word` typed), K144.b.ACT-N03.n3 (needs archived -> hidden -> counted in totals).
- Quantified scope (each later month of the same year, each category used in an account): ACT-024.n1, n3, n5, ACT-035.n2, n3.
- No statement was a state change of a named entity with from/to states; `transition` was not used. Flags (rollover, auto hold) were typed as `quantity` `state = on|off`.

## Unsure whether two statements share a subject/attr

- `actual:budget:MaxMonthsAfterCurrent.value`: ACT-016.n3 and its change copies ("min(..., N months after the current month)" -> `eq N`) versus "never more than N months after the current month" (K127.a.ACT-N51.n1/n2, K058.b.ACT-N01.n3 -> `le N`). K120.a.ACT-N54.n2 speaks of the last month returned by a call; typed on the same entry because the call is said to return the last existing budget month.
- `actual:budget:SafeAmountBound.value`: K103.a.ACT-X01.n1 says a computed category balance of 9,007,199,254,740,991 is "valid"; typed as bound `ge` that number on the strength of the glossary definition (computed cells within the bound pass). K067.a.ACT-X09.n1/n2 typed as `ge 2251799813685247` (passes at exactly that value; throws only above).
- `actual:envelope:CarriedInAmount.amount = 0` for "balance restarts from zero next month" (ACT-002.n3) and "starts the following month at zero" (K068.a.ACT-X10.n1).
- "IF no option has been switched on for the expense category" (K068.a.ACT-X10, K042.a.ACT-X02): the option is not named, so the `when` uses `actual:budget:ExpenseCategory.option_switched_on = false`, not the rollover flag. Findings against the rollover-flag statements will therefore be weak, not decisive.
- "hold action" (K020.a.ACT-N02) and "underlying/internal action" (ACT-009.n5, n7) typed on `actual:envelope:HoldForNextMonth` (glossary mapping is `related`).
- "left to budget" (K036.b.ACT-X13, K091.b.ACT-X05) typed as `actual:envelope:ToBudget.amount`; "no automatic hold is active" typed as `actual:envelope:AutomaticHold.active = false`, not as `amount = 0` (ACT-012.n2) and not as `actual:envelope:AutoHold.active` (ACT-014).
- "the hold" / "amount set aside" (ACT-033.n2, K133.a.ACT-X04.n2) on `actual:envelope:Hold.lowered_automatically_when_funds_shrink`; ACT-033.n1 uses `actual:envelope:ManualHold.revalidated_on_to_budget_change`.
- `api_month_summary.fields_reconstruct_to_budget`: ACT-014.n4 names the formula; K086.a.ACT-N53.n2 says only "recomputed from the API month fields".
- `actual:envelope:MovementNote.date_source = wall_clock_current_date` for "the day on which the move was actually made" (K022.b.ACT-X06.n2, K031.b.ACT-X15.n2); the two-days scenario was not put into `when`.
- `actual:envelope:HoldForNextMonth.write_mode = set` for both "set the hold to the entered amount" (ACT-008.n7) and "replace the existing manual hold" (K166.a.ACT-008.n4).
- ACT-030.n3/n4 typed on the bare `actual:budget:Transfer`, not on `DeleteCategory`.
- K128.a.ACT-013.n3 (sets the flag for an income category) and K128.b.ACT-X08 (auto hold only in the UI) share no spelling with ACT-013.n3 (`enables_auto_hold`); linking them needs the definition "flag on an income category means auto hold".
- K144.b.ACT-N03.n3 uses `archived_category.counted_in_total_budgeted`, not `actual:budget:HiddenCategory.counted_in_totals`.

## Conventions (applied uniformly)

- "IF c, the System does nothing / writes nothing" with a single condition -> `precondition` requiring the negation of c.
- Negative or null outcomes in a situation ("returns false", "MUST NOT cover", "do nothing" under a conjunction) -> `quantity` with `when`, not `postcondition`, so that a statement pair "requires c" + "returns false when not c" does not trip the precondition/postcondition rule.
- Positive outcomes in a situation -> `postcondition` with `when`.
- Money amounts: attr `amount`, unit `minor_units`. Month counts: unit `months`.
- Glossary concept ids are used wherever the statement's term is mapped to one; subjects without a concept are plain snake_case (`month_picker`, `budget_screen`, `api_month_summary`, ...).
- 2^51 - 1 written out as 2251799813685247.

## Judgment calls: 31

The 13 items under "unsure", plus:

1. ACT-016.n3: cap typed as the constant `MaxMonthsAfterCurrent = 60` without the statement's IF.
2. ACT-016.n2: "at least 12 months" typed as `MinMonthsAfterCurrent ge 12`, not `eq 12`.
3. ACT-016.n1/n3: the "3 months" constants typed without `when`.
4. Clamps typed as symbolic bound names.
5. `quantity` with an `action` field for "CAN" outcomes.
6. `to_budget_restriction = "none"` for stated absence of a precondition.
7. K154.a.ACT-N52.n1: besides the precondition, `checks_amount_against_source_balance = true` (refusing when the amount exceeds the balance is such a check).
8. ACT-022.n1 and change copies: the template was split into `format` (full literal) and `leading_word`; K143.b.ACT-N04.n2 gets only `leading_word` because its placeholder differs (`<date>`).
9. ACT-034.n1 / K066.a.ACT-034.n1-n2: "BY DEFAULT ... UNLESS Rollover overspending is on" typed with `modality: default` and no flag condition; ACT-034.n2 as `always` under flag on.
10. ACT-028.n1 / K100.a.ACT-028.n1: `category_scope` symbol plus, for the specification text, `skips_hidden_categories = false` ("including hidden ones"); the UNLESS clause as `skips_income_categories = true` under envelope.
11. ACT-011.n1: "reset the manual hold" typed as `ManualHold.amount = 0` (glossary: reset writes 0).
12. ACT-011.n4 typed three ways (span start, span end symbol, 12 months constant).
13. UI offers (ACT-010.n4, ACT-012.n2) typed as preconditions of own actions `ui_offer_*`; ACT-010.n5 and ACT-012.n1 left untyped.
14. ACT-001.n3: "floored at zero" additionally typed as `CarriedInAmount ge 0`.
15. ACT-025.n9 / K092.b.ACT-025.n6: "toward the smaller absolute budgeted amount" = `down`, "absolute budget rounded up" = `up` on one attr.
16. ACT-029.n2 and n3 share `other_type_values_applied = false`; ACT-030.n7 and n8 share `transfers_budget = false`.
17. ACT-032.n1 typed on `BlankPriorMonth` with own attrs, not on ToBudget/Hold/CategoryBalance.
18. K132.a.ACT-X03.n1: typed as "window includes the current month" under target month = current; the "two months before" part is untyped.
