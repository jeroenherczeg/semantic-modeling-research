# NOTES: X2_actual_after

Input: `evaluations/evolution/extractions/X2_actual_after.jsonl` (project actual). Only this file and the frozen rules were read for step 1; the glossary and `terminology.md` were read after step 1 was written for both files.

## Counts (step 1, without glossary)

| item | value |
|---|---|
| observations | 20 |
| statements | 125 (per observation: 3, 7, 4, 3, 5, 9, 3, 3, 2, 6, 10, 4, 9, 7, 10, 3, 8, 8, 12, 9) |
| normalizable | full 20, partial 0, none 0 |
| patterns | event 55, ubiquitous 45, formula 9, conditional 5, open-question 3, invariant 2, ordering 2, state 1, definition 1, non-guarantee 1, table 1 |
| modalities | OBSERVED 93, MUST 14, OBSERVED NOT 9, UNKNOWN 3, CAN 2, MUST NOT 2, DEFINITION 1, NOT GUARANTEED 1 |
| status_basis | inherited 111, uncertainty-default 10, stated 4 |
| confidence | high 107, medium 18 |
| relations | consequence-of 11, alternative-of 8, depends-on 6, refines 6, part-of 1 |
| assumptions / ambiguities | 13 / 21 (REFERENT 9, MODALITY 9, IMPLIED 5, SYNONYM 3, ELSE 2, BOUNDARY 2, QUANTIFIER 2, STATUS 1, TIME 1) |
| residual / dropped | 0 / 1 |
| local concepts | 93, term occurrences 396 |
| self-reported judgment calls | 90 (mean 4.5 per observation) |

## Linter

Frozen `rules/lint.py --subset --vocab`: **157 errors, 0 warnings**. All 157 errors are of two kinds, both caused by the observation id format (see rule problems): 125 x "sid must be <obs_id>.n<k>" and 32 x "relation target must be a sid or an observation id". No other error and no warning is reported.

As a cross-check only, a scratch copy of the linter with the two id regexes widened (nothing else changed, rules folder untouched) reports **0 errors, 0 warnings**; verbatim coverage of claim + uncertainty + conflicts is 96% or more for every observation. `statements_C.jsonl` was not linted: the linter requires `<repo>/<slug>` concept ids.

## Rule problems

- **Linter id format.** `lint.py` accepts only ids of the form `[A-Z]+-\d+`. The ids of this file (`X2-ACT-01`) do not match, so the frozen linter reports "sid must be <obs_id>.n<k>" for every statement and "relation target must be a sid or an observation id" for every relation. These cannot be fixed without changing the observation ids.
- **Concept id syntax** forbids `_`; `zero_budget_months` had to become `actual/zero-budget-months`, against guide step 9.3 (slug = identifier).
- **No pattern for "X is offered only if C"** other than plain `ONLY IF`; the rules ask for a MODALITY flag each time, which makes eight statements `medium` although the source is clear.
- **UI flows** (X2-ACT-13 to -19) produce many `event` statements with long repeated `IN ..., WHEN ...` prefixes; the default subject `the System` hides whether client or server acts. No ACTOR flag was set because the observations name one component per sentence at most.
- **`uncertainty-default` weakens plain facts.** Sentences such as "The blank month only creates ..." are stated as facts in `uncertainty` but must become `inferred`.
- **Comparisons** ("unlike set-carryover", "unlike the desktop menu", "same menu and conditions as desktop") have no construct; they are only in spans or parentheses.

## Judgment calls (step 1)

1. **Mode clause.** "In envelope budgeting" (X2-ACT-01) became `WHILE the budget uses envelope budgeting`; the other observations name no mode, so no mode clause was added there even where To Budget implies envelope.
2. **Menu conditions are not a table.** The five "only if" offer conditions of X2-ACT-13 are independent, not mutually exclusive, so they are five statements. Each carries a MODALITY ambiguity (necessary only, or also sufficient).
3. **Lookup table.** The four client-action to server-method mappings of X2-ACT-16 are one `table` statement, with an ELSE ambiguity because the observation does not say the list is complete.
4. **"cannot be switched"** (X2-ACT-11.n9): intent is intended, so `MUST NOT` was used with a MODALITY ambiguity; it is a derived inability, not a stated prohibition. `IS OBSERVED NOT TO` would have needed a LIMITATION entry the observation does not support.
5. **Negative search result** (X2-ACT-11.n10): "No API handler ... was found in api.ts by text search" is a non-guarantee scoped `IN api.ts`.
6. **Formula with a skip rule** (X2-ACT-03.n1): "categories whose flag is set are skipped" was folded into the sum; the "because" clause also states a behavior and became its own statement (n2).
7. **Inline if/otherwise inside a formula** (X2-ACT-03.n3, n4): written as two formula statements; "only the previous balance when positive" is kept as an ambiguous segment (value when not positive not stated).
8. **Identifiers decide concepts.** `buffered`, `buffered-selected`, `buffered-auto` were used as concept ids, which merges "manual hold" / "manual buffer" and "amount held for next month" / "effective held amount" / "effective amount held for next month". "effective hold" (no identifier) stayed a separate concept.
9. **One name, two layers.** `reset-hold`, `reset-income-carryover`, `hold-for-next-month` are used for the server action and for the client budget action; the one-surface-one-concept rule forces one local concept each. The server methods `budget/...` and API methods `api/...` are separate concepts.
10. **Conflicts field of X2-ACT-12 and X2-ACT-18** describes a difference between two behaviors that both hold. It is kept in `source_conflict`; no `conflicts-with` relation was written. In X2-ACT-18 the question whether the difference is intended became an open question.
11. **Triggers taken from step names** (X2-ACT-15, -19: `WHEN reset is chosen`, `WHEN cover is chosen`): the observation names the step, not the menu label.
12. **Quoted UI labels** are written in double quotes and are not terms; action names in quotes ("reset-hold") are terms.

Per-observation notes are in `observations.jsonl` (`notes`, `decisions_breakdown`).

## Step 2: mapping to glossary `discovery-v1` (actual.json sha256 `c62dc8e4de6308993e57af39369bca09287b16828b76a91793c13734c6ff5e80`)

| label | term occurrences | distinct (label, target) |
|---|---|---|
| exact | 144 | 27 |
| alias | 38 | 12 |
| subtype | 1 | 1 |
| related | 47 | 17 |
| ambiguous | 28 | 4 |
| unmapped | 138 | 37 |
| total | 396 | 98 |

Texts changed under the terminology rules: none. Ambiguity entries: 21 in `statements.jsonl`, 58 in `statements_C.jsonl` (added for every `ambiguous` mapping and for links to `conflicting` terms where the observation does not state the reading). Each term keeps its step-1 concept in `concept_b`.


- The glossary has no UI terms (terminology R5.3 gives UI elements no kind). 21 of the 37 proposals are UI elements; they account for most `unmapped` occurrences.
- `auto hold` and `hold` are overloaded entries; every bare use is `ambiguous` and adds a SYNONYM ambiguity. I did not select a candidate from context alone (for example "auto hold is toggled ON" is probably the flag).
- `balance` matches aliases of envelope:CategoryBalance and tracking:CategoryBalance; mapped `alias` in X2-ACT-03 (formula given), `ambiguous` in X2-ACT-18 and X2-ACT-20.
- Two linked terms are `conflicting` in the glossary (HoldForNextMonth, SetCarryover). X2-ACT-06 and X2-ACT-10 state reading B themselves; elsewhere a CONFLICT ambiguity was added.
- Policy for unlisted spellings of a term that fits by definition (`reset-income-carryover` for DisableCurrentAutoHold, `buffered-auto` for AutomaticHold, `api/budget-hold-for-next-month` for HoldBudgetForNextMonth, "synthetic blank month" for BlankPriorMonth): `related` plus an alias proposal in the note, because section 7 forbids the normalizer to declare an unlisted paraphrase an alias. This understates how well the glossary covers the file.
- Exception to that policy: name or alias plus a generic kind word ("automatic hold amount") is `alias`; a spelling given together with a listed identifier in the same observation ("effective held amount (`buffered-selected`)") is `alias`.
- No text needed to change under R7.3.

### Rows that need a human (terminology section 7)

**ambiguous**

- `actual:budget:Carryover` <- ""carryover""
- `actual:envelope:AutoHold` <- "auto hold"
- `actual:envelope:CategoryBalance` <- "balance"
- `actual:envelope:Hold` <- "Money held", "current hold", "hold", "holding", "holds"

**related**

- `actual:api:HoldBudgetForNextMonth` <- "api/budget-hold-for-next-month"
- `actual:api:SetBudgetCarryover` <- "api/budget-set-carryover"
- `actual:budget:BlankPriorMonth` <- "blank month", "synthetic blank month"
- `actual:budget:SetCarryover` <- "budget/set-carryover"
- `actual:budget:Transaction` <- "summed transaction amount", "transaction amounts"
- `actual:envelope:AutoHoldFlag` <- "auto hold enabled"
- `actual:envelope:AutomaticHold` <- "buffered-auto"
- `actual:envelope:DisableCurrentAutoHold` <- "budget/reset-income-carryover", "reset-income-carryover", "reset-income-carryover(month)"
- `actual:envelope:EnvelopeBudget` <- "envelope budgeting"
- `actual:envelope:FromLastMonth` <- "amount carried from last month"
- `actual:envelope:HoldForNextMonth` <- ""hold"", "budget/hold-for-next-month", "server hold action"
- `actual:envelope:LastMonthOverspent` <- "last month's overspending"
- `actual:envelope:ManualHold` <- "manual buffer"
- `actual:envelope:OverBudgeted` <- "overbudgeted amount"
- `actual:envelope:ResetHold` <- "budget/reset-hold"
- `actual:envelope:RolloverOverspending` <- "overspending rollover"
- `actual:envelope:SelectedHold` <- "effective held amount", "effective hold"

**subtype**

- `actual:budget:CategoryGroup` <- "income group"

**unmapped with kind setting / constant / state / actor / permission**

- `new:actual:api:PublicApi` (actor)

### Proposals for unmapped mentions

37 proposals, full records in `proposals_C.jsonl` (proposed_id, kind, definition from the observation only, surfaces, evidence, nearest_terms).

- `new:actual:envelope:ExpenseGroupBudget` (quantity): expense-group budgets
- `new:actual:envelope:RequestedAmount` (quantity): requested amount
- `new:actual:budget:ServerAction` (operation): server action
- `new:actual:envelope:ClampedAmount` (quantity): clamped amount, clamped requested amount
- `new:actual:envelope:ZeroBudgetMonthsTable` (entity): zero_budget_months
- `new:actual:budget:BudgetRow` (entity): budget row
- `new:actual:api:ResetBudgetHold` (operation): api/budget-reset-hold
- `new:actual:api:PublicApi` (actor): public API
- `new:actual:api:ApiHandler` (entity): API handler
- `new:actual:envelope:EnvelopeMonthExport` (operation): envelope month export
- `new:actual:api:BudgetMonth` (operation): api/budget-month
- `new:actual:api:MonthSummary` (entity): month summary
- `new:actual:envelope:ToBudgetMenu` (entity): To Budget menu
- `new:actual:envelope:MobileMenuModal` (entity): mobile menu modal
- `new:actual:envelope:ToBudgetPopover` (entity): desktop popover, popover
- `new:actual:envelope:HoldAmountStep` (entity): hold-amount step
- `new:actual:budget:BudgetAction` (operation): budget action, budget actions
- `new:actual:envelope:ResetHoldCallback` (entity): reset-hold callback
- `new:actual:envelope:DesktopBudgetSummary` (entity): desktop budget summary
- `new:actual:envelope:ToBudgetAmount` (entity): To Budget amount
- `new:actual:envelope:ActionsStep` (entity): actions menu, actions step
- `new:actual:envelope:HoldStep` (entity): hold step
- `new:actual:envelope:HoldForm` (entity): hold form
- `new:actual:envelope:TransferStep` (entity): transfer step
- `new:actual:envelope:CoverStep` (entity): cover step
- `new:actual:budget:ServerMethod` (operation): server methods
- `new:actual:budget:UndoableMutation` (operation): undoable mutation
- `new:actual:envelope:DesktopIncomeCategoryMenu` (entity): desktop income category menu
- `new:actual:envelope:IncomeBalanceMenuModal` (entity): income balance menu modal
- `new:actual:envelope:MobileBudgetSummaryModal` (entity): mobile budget summary modal, summary modal
- `new:actual:envelope:TotalsList` (entity): totals list
- `new:actual:envelope:ToBudgetMenuModal` (entity): To Budget menu modal
- `new:actual:envelope:HoldBufferModal` (entity): "hold-buffer" modal
- `new:actual:envelope:UndoNotification` (entity): undo notification
- `new:actual:budget:BudgetNotes` (entity): budget notes
- `new:actual:envelope:ExpenseCategoryBalanceMenu` (entity): expense category balance menu
- `new:actual:envelope:RolloverToggle` (entity): rollover toggle
