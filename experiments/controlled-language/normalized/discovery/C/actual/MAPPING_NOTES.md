# MAPPING_NOTES — team C, repo `actual`, glossary discovery-v1

Statements: 193; term mentions: 658; by mapping: exact 297, alias 174, subtype 16, related 30, ambiguous 48, unmapped 93; rewritten statements: 17; unmapped concepts (distinct `new:` ids): 54; decisions: 142 (distinct surface/concept/label choices that needed a note).

## How the mapping was made

- Every (normalizer concept, surface) pair was decided by reading the statements that use it and the glossary
  definition; statement-specific overrides were made where the same word means different things in different
  statements. A script only applied the decision tables, checked that ids exist, compared `exact`/`alias` surfaces
  with the listed names/aliases, and produced the counts. No mapping was chosen by string similarity.
- `text_b` is the normalizer's sentence; `text` differs only where a noun phrase was rewritten (see below).
  Each term entry keeps the normalizer's concept id in `concept_b` and, when the surface changed, the old surface
  in `surface_b`. Entries added by me carry `added_by_mapper: true` and `added-by-mapper` in `note`.
- `glossary_version` is `{"version": "discovery-v1", "sha256": "c62dc8e4de6308993e57af39369bca09287b16828b76a91793c13734c6ff5e80"}` (hash recomputed from the file and equal
  to VERSION.json).
- Mandatory flags (section 7): every `ambiguous` mapping and every mapping to a `conflicting` term has an entry in
  the statement's `ambiguities` (prefix `TERM:` / `CONFLICTING TERM:`, or an existing `CONFLICT:` entry of the
  normalizer); every `related`, `subtype` and flagged `unmapped` mapping is listed in `mapping_report.json`
  under `flagged_for_human` and in the tables at the end of this file.

## Rule gaps met in both repos (terminology-rules-v1)

1. **Elliptical / anaphoric mentions have no label.** "the flag", "the target", "the configured length", "the check"
   denote a glossary term through an antecedent, but the surface is not a listed alias, and rule 2 forbids
   treating an unlisted paraphrase as an alias. The six labels are defined by surface form, not by reference.
   What I did: (a) if the head word is overloaded in the repo by R4.1 (two meanings that fail substitution), I
   treated it like a declared overloaded word: candidate selected by the observation -> noun phrase rewritten to
   the name/alias, mapping `exact`/`alias`; not selected -> `ambiguous` with the candidates in `note`
   (rule 3b by analogy, because there is no disambiguation entry to point at); (b) if the head word is not
   overloaded and the full form is in the same observation, `alias` with the note "anaphoric short form" and no
   rewrite; (c) otherwise `related` plus an alias proposal. Another mapper can defensibly choose differently in
   all three cases; expect inter-team disagreement exactly here.
2. **"Unlisted paraphrase" produces `related` for mentions that DO denote the term.** Rule 5 defines `related` as
   "no term denotes the mention", but rule 2 sends unlisted paraphrases there. So `related` now mixes "same thing,
   spelling not listed" with "different thing, needs the term to be understood", and R7's "never licenses
   substitution" throws away the first kind. A seventh label (`paraphrase`, pending alias) would separate them.
3. **Grammatical variants are underdefined.** "the hold is reset" (alias "resetting the hold"), "a category is
   deleted" (alias "deleting a category"), "X is enabled" (name "X enabled"), "nil AuthRule" (name "AuthRule nil"),
   "OTP expiry" (name "OTP expired") were accepted as `exact`/`alias` (voice, word order, nominalisation).
   Rule 1 lists only case, plural, inflection, hyphenation.
4. **R7.4 vs constant terms.** Numbers are "not linked", yet constants are terms whose only natural mention is the
   number ("12 months", "5 ... per 180-second"). I did not add entries for bare numbers; I mapped only number
   phrases the normalizer had tagged as noun phrases, as `related` (they name the constant by its value, which is
   not a listed surface). Constants therefore have almost no links from the statements that state their value.
5. **Verbs.** "held", "budgeted", "rolls", "transfer(red)", "refreshing" use overloaded stems. I linked a verb only
   when it is a (variant of a) listed surface; otherwise not at all. R4.5 speaks of "the bare word" without
   saying whether verb forms count.
6. **Negation aliases.** Glossary aliases such as "non-deleted category", "non-expired OTP", "unverified" make the
   negation an alias of the term. Mapping them `alias` follows the rule but makes the concept link say the
   opposite of the mention; a consumer that groups statements by concept cannot see the polarity.
7. **R7.3 and quoted literals.** UI labels, JSON member names and quoted meanings ("auto hold", `{token, record,
   meta?}`) contain overloaded words but cannot be rewritten without falsifying the quote. I never rewrote inside
   quotes or tuples; the link carries the disambiguation.
8. **R7.3 when the candidate is not substitutable.** A `may_mean` candidate of another kind (an operation for the
   noun "transfer", an actor for the status "401") cannot replace the word in the sentence. The rule assumes
   candidates are drop-in names.
9. **Mentions that are a part / step / value / performer of a term** ("AuthRule check", "the handler of X",
   "activity cell", "filter expression") all end as `related`; this was by far the most frequent non-exact case
   and the label says nothing about which relation holds.
10. **Implementation identifiers tagged by the normalizer** (Math.round, checkRateLimit, batchMessages ...) had to
    get a `new:` id because every term entry needs a concept; R7.4 would rather not link them. Their notes say
    "proposal: reject". They inflate the unmapped count.

## Repo-specific decisions (actual)

- **`flag`** (9 mentions): rewritten to "rollover flag" (ACT-003.n3), "auto hold flag" (ACT-007.n1/n2, ACT-011.n2-n4,
  ACT-012.n5) or "rollover/auto-hold flag" (ACT-015.n2) where the observation fixes it; left `ambiguous` in ACT-013.n4
  (raw carryover flag vs its auto-hold meaning). ACT-003.n3 is the least certain: the glossary alias "rollover flag"
  answers the normalizer's SYNONYM question, the observation alone does not.
- **`` `carryover` field ``** (ACT-007): bare `carryover` is a disambiguation entry; "per-month, per-category ... field"
  selects `budget:CarryoverFlag`; rewritten to "carryover flag". A code identifier in backticks was replaced by the
  term name; this is the rewrite I am least comfortable with, because the observation's point is precisely the name
  of the stored field.
- **`budget` as an amount**: "the category's budget" is a listed alias of BudgetedAmount and was kept; "the target's
  budget", "the source's budget", "the source budget" were rewritten to "... budgeted amount" (5 statements).
- **`target`** in ACT-030 rewritten to "transfer target"; in ACT-019/020 it is the target of a money move and
  `unmapped`.
- **`hold`**: "WHEN the hold is reset" is mapped as the operation ResetHold (passive of an alias), not as a bare hold;
  ACT-033.n2 "the hold stays" rewritten to "the manual hold" (same sentence as "A manual hold is ..."); every other
  bare hold stays `ambiguous`.
- **`auto hold`**: all 10 tagged mentions plus two added ones stay `ambiguous`; I did not rewrite "auto hold is
  enabled" to the flag, because ACT-011 treats enabling as the cause of the flag writes.
- **`balance`**: mapped to the envelope term where the statement says envelope budget, To Budget or an
  envelope-only action; ACT-034.n3 ("An income category's balance = budgeted minus received", no context repeated)
  is `ambiguous` with the tracking term as most likely candidate.
- **`current month`** in ACT-023.n6 is `ambiguous` although the surface equals an approved name (the month the copy
  writes to need not be the wall-clock month). The rules have no label for "surface matches an approved term but the
  context does not fit and there is no second term"; I used `ambiguous` with the unglossed alternative in the note.
- **Names vs ids**: the glossary `name` often differs from the id (`LastMonthOverspent` = "Last month's
  overspending", `SetZero` = "Set budgets to zero"). "last month's overspending" (addend in ACT-004) is therefore
  `exact` to LastMonthOverspent although no source says the addend is the cell; the name itself asserts it.
- **Operations mentioned by a clause**: "an overspent category is covered from ..." (ACT-020, 8 statements) and "an
  over-budgeted month is covered from a category" (ACT-021, 5 statements) were added as `related` to
  CoverOverspending / CoverOverbudgeted; "a category is deleted" was added as `alias` of DeleteCategory (passive of
  the listed alias). The different labels follow from which aliases happen to be listed, not from a difference in
  the statements.
- **Not linked**: bare "the budget" in "the budget is an envelope/tracking budget"; verbs (held, budgeted, moved);
  numbers that are values of constants (3, 12, 60 months, 2^51 - 1).

## Glossary problems (also in mapping_report.json)

- `actual:budget:DeletedCategory`: alias 'non-deleted category' is the negation of the term; an `alias` link from 'EACH non-deleted category' to DeletedCategory inverts the meaning for any consumer that groups by concept (sids: ACT-016.n4, ACT-028.n1)
- `actual:budget:OnBudgetAccount`: alias 'on-budget transaction' denotes a transaction, the term is a state of an account (kind and entity differ, 2.1(2)); 'first on-budget transaction' (ACT-025) had to be mapped to an account state (sids: ACT-025.n4)
- `actual:budget:Server`: alias 'delete handler' makes one handler an alias of the actor Server; ACT-031 contrasts 'the delete handler accepts a missing transferId' with 'not enforced by the server', which the alias turns into a statement about the same thing (sids: ACT-031.n3)
- `actual:budget:CopyUntilYearEnd`: too broad: the definition folds the group variant in and lists its function `copyGroupUntilYearEnd` as alias, although ACT-024 distinguishes them (the group function does not skip income categories; section 8 'sibling operations'); 'group variant' could only be mapped as subtype (sids: ACT-024.n4, ACT-024.n5)
- `actual:budget:Transfer`: may_mean candidate for the sense 're-homing a deleted category' is the whole operation DeleteCategory; the transfer is one step of it (ACT-030: 'the budget transfer is skipped for income categories' while the category is still deleted), so the candidate cannot replace the word; a term for the deletion transfer is missing (sids: ACT-030.n3, ACT-030.n4, ACT-030.n7)
- `actual:budget:Budget`: no candidate for the most frequent use, 'the budget' as the thing that has a type ('WHILE the budget is an envelope budget') and no candidate for sense (d) a month's plan; I did not link bare 'the budget' inside 'the budget is an envelope/tracking budget' (covered by the EnvelopeBudget/TrackingBudget mention); strictly R4.5 would make each of them an `ambiguous` link (sids: ACT-023.n8)
- `actual:budget:Carryover`: sense (d) 'carryover arithmetic as a whole' has no candidate term, so ACT-038 can only be `ambiguous` (sids: ACT-038.n1, ACT-038.n2, ACT-038.n3)
- `actual:budget:Rollover`: sense (d) 'rollover chains' has no candidate term; verb surfaces 'rolls over / roll over' are listed on the disambiguation entry but 'roll into' (ACT-001) is not (sids: ACT-001.n4, ACT-015.n4, ACT-032.n2, ACT-038.n1)
- `actual:envelope:AutoHold`: sense (c) 'the feature' (what is 'enabled on an income category', what 'is active') has no candidate; 10 of the bare mentions are of that kind and stay `ambiguous`; ACT-011 distinguishes enabling auto hold from the flag writes it causes (sids: ACT-007.n4, ACT-010.n3, ACT-011.n1, ACT-011.n2, ACT-011.n3, ACT-011.n4, ACT-012.n4, ACT-013.n3, ACT-014.n2, ACT-014.n3, ACT-014.n4, ACT-038.n1)
- `actual:envelope:Hold`: the disambiguation entry carries the qualified-looking surfaces 'held amount', 'hold amount', 'hold-for-next-month amount', 'buffer'; a mention that uses them is forced to `ambiguous` even where ACT-026 ('hold amount (setBuffer)') all but names the manual hold cell (sids: ACT-008.n4, ACT-008.n6, ACT-008.n8, ACT-010.n5, ACT-010.n6, ACT-026.n7, ACT-026.n8, ACT-029.n5, ACT-032.n1, ACT-036.n2, ACT-036.n3, ACT-038.n1)
- `actual:envelope:Available`: a disambiguation entry whose own definition already gives the rule (To Budget if the source is To Budget, otherwise the source category's balance); 'source's available' is a determinate derived quantity and deserves an approved term instead of `ambiguous` (sids: ACT-020.n1, ACT-020.n4)
- `actual:budget:CurrentMonth`: defined as the wall-clock month, but the definitions of CopyLastMonth / CopyLastMonthForGroup and ACT-023 use 'the current month' for the month the action writes to; no term for that month ('selected month', 'target month' are deliberately unglossed) (sids: ACT-023.n6)
- `actual:budget:CopyLastMonth`: its name "Copy last month's budget" is the user-facing label that the sibling CopyLastMonthForGroup shares (its name only adds '(group)'); a bare label therefore maps `exact` to the whole-month term even when the sentence may cover both (ACT-023.n8), and inside 'the per-group variant of "Copy last month's budget"' the label had to be mapped `related` (sids: ACT-023.n1, ACT-023.n2, ACT-023.n3, ACT-023.n4, ACT-023.n5, ACT-023.n6, ACT-023.n7, ACT-023.n8)
- `(missing) flag`: the bare word 'flag' is overloaded (CarryoverFlag / RolloverOverspending 'rollover flag' / AutoHoldFlag) in ACT-003, 007, 011, 012, 013, 015 but has no disambiguation entry (R4.3) (sids: ACT-003.n3, ACT-007.n1, ACT-007.n2, ACT-011.n2, ACT-011.n3, ACT-011.n4, ACT-012.n5, ACT-013.n4, ACT-015.n2)
- `(missing) source / target of a money move`: ACT-019 and ACT-020 are written around 'source' and 'target' (a category or To Budget); no term; 'target' also collides with budget:TransferTarget (ACT-030) (sids: ACT-019.n1, ACT-019.n2, ACT-019.n3, ACT-019.n4, ACT-020.n1, ACT-020.n3, ACT-020.n4, ACT-020.n5, ACT-020.n6, ACT-020.n8)
- `(missing) public API`: 'the public API' occurs in ACT-009 and ACT-013 as the scope of 8 statements; the glossary has a context `api` but no term, so it was mapped as subtype of budget:EntryPoint in two observations (must become a term by the section 7 flag rule) (sids: ACT-009.n1, ACT-009.n2, ACT-009.n4, ACT-009.n6, ACT-009.n8, ACT-013.n1, ACT-013.n2, ACT-013.n3)
- `actual:envelope:RolloverOverspending`: alias 'rollover flag' exists only on the envelope term; ACT-029 uses 'rollover flags' for what is stored per budget type (both types), where the envelope term does not fit (sids: ACT-029.n1)
- `actual:budget:Activity`: the cell name `sum-amount` is an alias but 'activity cell' (ACT-035) is not; quantity and the cell that stores it are one term here while section 8 keeps stored field and derived value apart elsewhere (sids: ACT-035.n2, ACT-035.n3)
- `actual:envelope:AutoHoldDocumentedSpan`: a constant whose only mention is the phrase 'the current month and the following 12 months'; it has no surface a statement could use, so ACT-011.n4 carries no link to it (rule gap 4) (sids: ACT-011.n4)

## Rewritten statements

- ACT-003.n3
  - before: The flag that governs the transition from month M to M+1 IS OBSERVED TO be the flag stored on month M (the previous month), for both the category balance and the last-month-overspent aggregate.
  - after: The rollover flag that governs the transition from month M to M+1 IS OBSERVED TO be the flag stored on month M (the previous month), for both the category balance and the last-month-overspent aggregate.
- ACT-007.n1
  - before: The automatic hold for a month MUST EQUAL the sum of the month's received amounts of EACH income category whose flag for the same month is set.
  - after: The automatic hold for a month MUST EQUAL the sum of the month's received amounts of EACH income category whose auto hold flag for the same month is set.
- ACT-007.n2
  - before: The flag that decides the automatic hold MUST be the same per-month, per-category `carryover` field that is used on expense categories.
  - after: The auto hold flag that decides the automatic hold MUST be the same per-month, per-category carryover flag that is used on expense categories.
- ACT-007.n3
  - before: IN expense categories, the `carryover` field MEANS "rollover overspending".
  - after: IN expense categories, the carryover flag MEANS "rollover overspending".
- ACT-007.n4
  - before: IN income categories, the `carryover` field MEANS "auto hold".
  - after: IN income categories, the carryover flag MEANS "auto hold".
- ACT-011.n2
  - before: IN the UI, WHEN auto hold is enabled on an income category, the System MUST set the flag for the income category on EACH month from the viewed month through the latest month that currently exists in the budget.
  - after: IN the UI, WHEN auto hold is enabled on an income category, the System MUST set the auto hold flag for the income category on EACH month from the viewed month through the latest month that currently exists in the budget.
- ACT-011.n3
  - before: IN the UI, WHEN auto hold is enabled on an income category, the System MUST reset the manual hold of the viewed month BEFORE the System sets the flag for the income category.
  - after: IN the UI, WHEN auto hold is enabled on an income category, the System MUST reset the manual hold of the viewed month BEFORE the System sets the auto hold flag for the income category.
- ACT-011.n4
  - before: WHEN auto hold is enabled on an income category, the System MUST set the flag for the current month and the following 12 months.
  - after: WHEN auto hold is enabled on an income category, the System MUST set the auto hold flag for the current month and the following 12 months.
- ACT-012.n5
  - before: The automatic hold CAN be 0 while flags are set.
  - after: The automatic hold CAN be 0 while auto hold flags are set.
- ACT-015.n2
  - before: A month created later than the setting of the rollover/auto-hold flag IS OBSERVED TO have no stored flag.
  - after: A month created later than the setting of the rollover/auto-hold flag IS OBSERVED TO have no stored rollover/auto-hold flag.
- ACT-019.n1
  - before: WHEN money is moved between two categories (transferCategory), the System IS OBSERVED TO subtract the amount from the source category's budget and add the amount to the target's budget, UNLESS the target is To Budget.
  - after: WHEN money is moved between two categories (transferCategory), the System IS OBSERVED TO subtract the amount from the source category's budget and add the amount to the target's budgeted amount, UNLESS the target is To Budget.
- ACT-019.n4
  - before: WHEN money is moved between two categories (transferCategory), the source budget and balance CAN be driven negative.
  - after: WHEN money is moved between two categories (transferCategory), the source budgeted amount and balance CAN be driven negative.
- ACT-020.n5
  - before: WHEN an overspent category is covered from another category or from To Budget, IF the source is To Budget, the System IS OBSERVED TO raise ONLY the target's budget.
  - after: WHEN an overspent category is covered from another category or from To Budget, IF the source is To Budget, the System IS OBSERVED TO raise ONLY the target's budgeted amount.
- ACT-020.n6
  - before: WHEN an overspent category is covered from another category or from To Budget, IF the source is not To Budget, the System IS OBSERVED TO lower the source's budget by the moved amount.
  - after: WHEN an overspent category is covered from another category or from To Budget, IF the source is not To Budget, the System IS OBSERVED TO lower the source's budgeted amount by the moved amount.
- ACT-030.n1
  - before: WHEN an expense category with a transfer target is deleted, the System MUST add the deleted category's budgeted amount to the target's budget in EACH existing month.
  - after: WHEN an expense category with a transfer target is deleted, the System MUST add the deleted category's budgeted amount to the transfer target's budgeted amount in EACH existing month.
- ACT-030.n2
  - before: WHEN an expense category with a transfer target is deleted, the System MUST re-point the deleted category's transactions to the target.
  - after: WHEN an expense category with a transfer target is deleted, the System MUST re-point the deleted category's transactions to the transfer target.
- ACT-033.n2
  - before: IF income is removed or more is budgeted after holding, the hold IS OBSERVED TO stay.
  - after: IF income is removed or more is budgeted after holding, the manual hold IS OBSERVED TO stay.

## Proposals for unmapped concepts (section 10)

| proposed_id | surfaces | sids | candidate definition / nearest terms |
|---|---|---|---|
| `new:actual:api:MonthSummary` | API month summary | ACT-014.n1, ACT-014.n2 | kind: entity; the month summary the API reports, with fields forNextMonth, toBudget, incomeAvailable, lastMonthOverspent, totalBudgeted (ACT-014) |
| `new:actual:budget:AveragingWindow` | window | ACT-025.n2, ACT-025.n3, ACT-025.n4 | kind: quantity; the months over which the N-month average is taken (ACT-025) |
| `new:actual:budget:BatchMessages` | batchMessages | ACT-036.n6 | kind: none (implementation identifier, not a domain concept, R7.4); kept only because the normalizer tagged it; proposal: reject. batchMessages, which suggests writes are sent as one batch (ACT-036) |
| `new:actual:budget:BudgetAction` | budget actions | ACT-037.n2, ACT-037.n3, ACT-037.n4 | kind: operation; any budget action registered as mutator(undoable(...)) (ACT-037); broader than budget:BulkBudgetAction and envelope:MoneyMovingAction, so neither fits |
| `new:actual:budget:BudgetArithmetic` | budget arithmetic | ACT-026.n1 | kind: none clear (R5.3 has no kind for a computation as a whole); all arithmetic on budget values, done on integers (ACT-026) |
| `new:actual:budget:BudgetChange` | Budget changes | ACT-035.n1 | kind: event; a change that must reach the computed sheet through change triggers (ACT-035) |
| `new:actual:budget:CellInput` | Cell inputs, cell inputs | ACT-026.n5, ACT-026.n6 | kind: entity; an input of a cell; non-numbers are read as 0, numeric strings are parsed (ACT-026) |
| `new:actual:budget:ComputedBudget` | computed budget | ACT-029.n2 | kind: entity; the computed budget to which only the active type's values are applied (ACT-029) |
| `new:actual:budget:ComputedBudgetCell` | computed budget cells | ACT-029.n6, ACT-029.n7 | kind: entity; the computed budget cells deleted and rebuilt when the budget type is switched (ACT-029); possibly the same as new:actual:budget:ComputedCell, no source links them |
| `new:actual:budget:ComputedCell` | Computed cells | ACT-026.n2 | kind: entity; a computed cell, which passes through the integer guard (ACT-026) |
| `new:actual:budget:ComputedSheet` | computed sheet | ACT-035.n1 | kind: entity; the computed sheet that budget changes reach through change triggers (ACT-035) |
| `new:actual:budget:DbUpdateNotes` | `db.update('notes', ...)` | ACT-022.n6 | kind: none (implementation identifier, not a domain concept, R7.4); kept only because the normalizer tagged it; proposal: reject. the call db.update('notes', ...) (ACT-022) |
| `new:actual:budget:Device` | device, devices | ACT-036.n1, ACT-036.n4, ACT-036.n5 | kind: actor; a device that moves money and then syncs (ACT-036) |
| `new:actual:budget:FirstMonthOfActivity` | first month of activity | ACT-025.n4 | kind: quantity; the month of a category's first stored budget row or first on-budget transaction (ACT-025); not budget:Activity |
| `new:actual:budget:Goal` | goals | ACT-029.n1 | kind: entity; goals, stored separately per budget type (ACT-029) |
| `new:actual:budget:GroupAndMonthTotal` | group and month totals | ACT-027.n2 | kind: quantity; group and month totals, in which hidden categories count in an envelope budget (ACT-027) |
| `new:actual:budget:IntegerGuard` | guard | ACT-026.n2, ACT-026.n7 | kind: none clear (a check; closest kind permission does not fit); the check that throws if a computed value is not an integer or lies outside the bound (ACT-026); budget:SafeAmountBound is its bound, not the guard |
| `new:actual:budget:MathRound` | Math.round | ACT-025.n5 | kind: none (implementation identifier, not a domain concept, R7.4); kept only because the normalizer tagged it; proposal: reject. Math.round, used to round the mean to an integer (ACT-025) |
| `new:actual:budget:MeanMonthlyActivity` | mean | ACT-025.n1, ACT-025.n5, ACT-025.n6, ACT-025.n9 | kind: quantity; the mean of the monthly activity of a category over the averaging window (ACT-025) |
| `new:actual:budget:MonthNotes` | notes | ACT-022.n1, ACT-022.n3 | kind: attribute; the notes of a budget month, to which a line is appended (ACT-022); envelope:MovementNote is the appended line, not the notes |
| `new:actual:budget:MutatorUndoable` | `mutator(undoable(...))` | ACT-037.n2 | kind: none (implementation identifier, not a domain concept, R7.4); kept only because the normalizer tagged it; proposal: reject. the registration wrapper mutator(undoable(...)) (ACT-037) |
| `new:actual:budget:NotesRow` | notes row | ACT-022.n6 | kind: entity; the stored notes row for a month (ACT-022) |
| `new:actual:budget:NumericString` | Numeric strings | ACT-026.n6 | kind: none (data-type word, not a domain concept, R7.4); kept only because the normalizer tagged it; proposal: reject. a numeric string given as cell input (ACT-026) |
| `new:actual:budget:PerCategoryWrite` | per-category writes | ACT-036.n3, ACT-037.n3 | kind: event; a write of a value for one category issued by a budget action (ACT-036, ACT-037) |
| `new:actual:budget:PreviousMonthRow` | previous-month row | ACT-023.n4 | kind: entity; a category's row in the previous month's budget (ACT-023); possibly the same as new:actual:budget:StoredBudgetRow (the normalizer could not decide) |
| `new:actual:budget:PreviousMonthValue` | previous-month value | ACT-023.n5 | kind: quantity; a category's previous-month value read from the sheet, 0 if none (ACT-023) |
| `new:actual:budget:SelectedMonth` | selected month | ACT-024.n1, ACT-024.n2 | kind: quantity; the month whose budgeted amount 'Copy until year end' copies (ACT-024); the glossary notes say it is deliberately not glossed |
| `new:actual:budget:Session` | session | ACT-017.n2 | kind: entity; the time a budget file stays open (ACT-017) |
| `new:actual:budget:Sheet` | sheet | ACT-023.n5 | kind: entity; the sheet from which the per-group copy reads previous-month values (ACT-023); possibly the same as new:actual:budget:ComputedSheet, no source links them |
| `new:actual:budget:StoredBudgetRow` | stored budget row | ACT-023.n1, ACT-025.n4 | kind: entity; a stored budget row of a category in a month (ACT-023, ACT-025); occurs in two observations and in the CopyLastMonth definition, so it probably should be a term |
| `new:actual:budget:TargetMonth` | target month | ACT-025.n1, ACT-025.n3 | kind: quantity; the month for which an N-month average is set (ACT-025); the glossary notes say it is deliberately not glossed |
| `new:actual:budget:Total` | totals | ACT-027.n3, ACT-030.n9 | kind: quantity; 'totals' from which amounts are excluded or dropped (ACT-027, ACT-030); whether they are the 'group and month totals' is not stated |
| `new:actual:budget:Write` | writes | ACT-037.n4 | kind: event; a write issued by a budget action (ACT-037); possibly the same as new:actual:budget:PerCategoryWrite |
| `new:actual:envelope:AmountToCover` | amount to cover | ACT-020.n1, ACT-020.n2, ACT-020.n3 | kind: quantity; the given positive amount if one is passed, otherwise the target's full negative balance (ACT-020) |
| `new:actual:envelope:ClampedRequestedHoldAmount` | clamped requested amount | ACT-008.n5 | kind: quantity; the requested amount after clamping to at most the current To Budget and at least minus the amount already held (ACT-008) |
| `new:actual:envelope:CurrencyCode` | currency code | ACT-022.n2 | kind: attribute; the currency code passed to a money-moving action and used in the note line (ACT-022) |
| `new:actual:envelope:Deficit` | deficit | ACT-005.n3 | kind: quantity; the negative To Budget that an over-budgeted month carries into the next month's available funds (ACT-005); the glossary has the state OverBudgeted (alias 'negative To Budget') but no term for the amount |
| `new:actual:envelope:ExplicitCoverAmount` | explicit amount | ACT-020.n7, ACT-020.n8 | kind: quantity; an amount explicitly passed to the cover action; 0 is treated as "cover the full overspending" (ACT-020 uncertainty); possibly the same as new:actual:envelope:GivenCoverAmount |
| `new:actual:envelope:GivenCoverAmount` | given positive amount | ACT-020.n2, ACT-020.n3 | kind: quantity; a positive amount passed to the cover-overspending action (ACT-020 claim) |
| `new:actual:envelope:GivenCoverOverbudgetedAmount` | given amount | ACT-021.n1 | kind: quantity; the amount given when an over-budgeted month is covered from a category (ACT-021) |
| `new:actual:envelope:Income` | income | ACT-033.n2, ACT-033.n3 | kind: quantity; income that can be removed after holding (ACT-033); envelope:TotalIncome is the month's total and is not said to be the same |
| `new:actual:envelope:MoveSource` | source, source category | ACT-019.n1, ACT-019.n2, ACT-019.n3, ACT-019.n4, ACT-020.n1, ACT-020.n4, ACT-020.n5, ACT-020.n6 | kind: entity (role); the place money is taken from in a transfer or cover action: a category or To Budget (ACT-019, ACT-020); here restricted to a category |
| `new:actual:envelope:MoveTarget` | target | ACT-019.n1, ACT-019.n3, ACT-020.n3, ACT-020.n4, ACT-020.n5, ACT-020.n8 | kind: entity (role); the place money goes to in a transfer or cover action: a category or To Budget (ACT-019, ACT-020); not budget:TransferTarget, which is the receiver on category deletion |
| `new:actual:envelope:MovedAmount` | moved amount | ACT-020.n1, ACT-020.n6 | kind: quantity; the amount a cover action moves: min(/amount to cover/, source's available) (ACT-020) |
| `new:actual:envelope:NonExistentMoney` | non-existent money | ACT-008.n7, ACT-033.n5 | kind: quantity; money that does not exist and must not be held or pulled (ACT-008, ACT-033) |
| `new:actual:envelope:RequestedHoldAmount` | requested amount | ACT-008.n4 | kind: quantity; the amount requested to be held for next month (ACT-008) |
| `new:actual:envelope:SetBuffer` | setBuffer | ACT-026.n7 | kind: none (implementation identifier, not a domain concept, R7.4); kept only because the normalizer tagged it; proposal: reject. setBuffer, named with the hold amount that is written without the guard (ACT-026) |
| `new:actual:envelope:Surplus` | surplus | ACT-005.n4 | kind: quantity; what unbudgeted income carries into the next month's available funds (ACT-005) |
| `new:actual:envelope:ToBudgetMenu` | To Budget menu | ACT-012.n1, ACT-012.n2 | kind: none (UI element, R5.3); the menu in which "Hold for next month" is offered (ACT-012) |
| `new:actual:envelope:UnbudgetedIncome` | Unbudgeted income | ACT-005.n4 | kind: quantity; income that was not budgeted and carries into the next month (ACT-005) |
| `new:actual:envelope:UserLanguage` | user's language | ACT-022.n2 | kind: setting; the user's language, in which the date of the note line is formatted (ACT-022) |
| `new:actual:envelope:WallClockCurrentDate` | wall-clock current date | ACT-022.n2 | kind: quantity; the wall-clock current date used in the note line (ACT-022); budget:CurrentMonth is the month of that date, not the date |
| `new:actual:tracking:Deficit` | deficit | ACT-034.n1 | kind: quantity; a negative amount that a tracking budget does not carry between months by default (ACT-034); not shown to be the same as the envelope deficit of ACT-005 |
| `new:actual:tracking:Surplus` | surplus | ACT-034.n1 | kind: quantity; a positive amount that a tracking budget does not carry between months by default (ACT-034); not shown to be the same as the envelope surplus of ACT-005 |

## Flag table: `related` mappings (each needs a human look)

| surface | concept | sids | note |
|---|---|---|---|
| `money left over` | `actual:envelope:CategoryBalance` | ACT-001.n4 | 'money left over' is not a listed surface ('leftover' is); whether it is the balance or only a positive balance is not stated |
| `underlying action` | `actual:envelope:HoldForNextMonth` | ACT-009.n5, ACT-009.n6, ACT-009.n8 | 'underlying action' (the action under the API method) is not a listed surface; ACT-009 does not say it is the same as 'the internal action'; proposal: add alias if confirmed |
| `handler` | `actual:api:HoldBudgetForNextMonth` | ACT-009.n6 | the handler that implements the API method; the glossary definition itself separates the documented method from 'the handler' |
| `internal action` | `actual:envelope:HoldForNextMonth` | ACT-009.n7 | 'internal action' is not a listed surface; the glossary relation note of this term uses the words ('internal action accepts negatives (ACT-009)'); proposal: add alias |
| `incomeAvailable` | `actual:envelope:AvailableFunds` | ACT-014.n4 | API field `incomeAvailable`; the glossary note says it 'probably reports' available funds but that no source states it, so not an alias |
| `overspent category is covered` | `actual:envelope:CoverOverspending` | ACT-020.n1, ACT-020.n2, ACT-020.n3, ACT-020.n4, ACT-020.n5, ACT-020.n6, ACT-020.n7, ACT-020.n8 | verbal paraphrase of the operation ('... is covered from ...'); not a listed surface (aliases are the identifiers); proposal: add alias |
| `over-budgeted month (negative To Budget) is covered` | `actual:envelope:CoverOverbudgeted` | ACT-021.n1, ACT-021.n2, ACT-021.n3, ACT-021.n4, ACT-021.n5 | verbal paraphrase of the operation ('... is covered from ...'); not a listed surface (aliases are the identifiers); proposal: add alias |
| `note` | `actual:envelope:MovementNote` | ACT-022.n5 | 'a note of the kind that ... actions append' describes the movement note without using a listed surface |
| `Copy last month's budget` | `actual:budget:CopyLastMonth` | ACT-023.n5, ACT-023.n6, ACT-023.n7 | the label is the name of the whole-month term; here it only names the family in 'the per-group variant of ...'; the operation the statement is about is actual:budget:CopyLastMonthForGroup (distinct_from), see the entry 'per-group variant' |
| `active type` | `actual:budget:BudgetType` | ACT-029.n2 | 'active type' is an unlisted short form of the alias 'active budget type' (R7 rule 2 forbids deciding it is an alias); same sentence speaks of 'PER budget type'; proposal: add alias |
| `transfer` | `actual:budget:DeleteCategory` | ACT-030.n3, ACT-030.n4 | bare 'transfer' (disambiguation entry budget:Transfer), sense (c) selected by 'WHEN a category is deleted'; the glossary's candidate for sense (c) is the whole operation DeleteCategory (its may_mean note quotes this very sentence), of which the transfer is one step, so the candidate cannot replace the word (R7.3 not applicable) |
| `budget transfer` | `actual:budget:DeleteCategory` | ACT-030.n7 | bare 'transfer' (disambiguation entry budget:Transfer), sense (c) selected by 'deleted'; the glossary's only candidate for sense (c) is the whole operation DeleteCategory, of which this transfer is one step, so the candidate cannot replace the word (R7.3 not applicable) |
| `activity cell` | `actual:budget:Activity` | ACT-035.n2 | the computed cell that stores a category's activity for a month; the glossary lists the cell name `sum-amount` as alias but not 'activity cell'; proposal: add alias or mint a cell term |
| `activity cells` | `actual:budget:Activity` | ACT-035.n3 | the computed cell that stores a category's activity for a month; the glossary lists the cell name `sum-amount` as alias but not 'activity cell'; proposal: add alias or mint a cell term |

## Flag table: `subtype` mappings

| surface | concept | sids | note |
|---|---|---|---|
| `public API` | `actual:budget:EntryPoint` | ACT-009.n1, ACT-009.n2, ACT-009.n4, ACT-009.n6, ACT-009.n8, ACT-013.n1, ACT-013.n2, ACT-013.n3 | narrowing: 'the public API', the entry point that consists of the public API methods; the glossary has a context 'api' but no term for the public API itself |
| `internal handler` | `actual:budget:EntryPoint` | ACT-013.n4 | narrowing: 'the internal handler', the UI/internal entry point as opposed to the public API method |
| `UI path` | `actual:budget:EntryPoint` | ACT-013.n4 | narrowing: 'UI path', the UI entry point; not mapped to budget:Client because the statement is about which entry point validates, not about the actor |
| `non-zero budget amount` | `actual:budget:BudgetedAmount` | ACT-016.n3, ACT-016.n4 | narrowing: 'non-zero budget amount', a non-zero amount in the active budget type, for a non-deleted category, with negative amounts counted |
| `extra months` | `actual:budget:BudgetMonth` | ACT-017.n2 | narrowing: 'the extra months', budget months that exist because an allocation extended the budget month range |
| `group variant` | `actual:budget:CopyUntilYearEnd` | ACT-024.n4 | narrowing: 'the group variant', which applies Copy until year end to each visible category of the group; the glossary folds the group variant into the same term |
| `budgeted income` | `actual:budget:BudgetedAmount` | ACT-030.n8 | narrowing: 'budgeted income of the deleted income category', i.e. the budgeted amount of an income category |
| `concurrent moves` | `actual:envelope:MoneyMovingAction` | ACT-036.n4 | narrowing: 'concurrent moves', money moves made on two devices concurrently (ACT-036 itself glosses money-moving action as transfer, cover, hold) |

## Flag table: `ambiguous` mappings

| surface | concept | sids | note |
|---|---|---|---|
| `roll into` | `actual:budget:Rollover` | ACT-001.n4 | verb 'roll into' taken as a variant of the listed surface 'roll over' of the disambiguation entry; sense (a), leftover category money moving to next month, whose candidate envelope:CarriedInAmount is likely but 'money left over' is itself undetermined |
| `auto hold` | `actual:envelope:AutoHold` | ACT-007.n4 | quoted meaning of the field on income categories; R4.4 makes this meaning the term envelope:AutoHoldFlag, but the quoted label is the bare phrase and was not rewritten; candidates envelope:AutoHoldFlag, envelope:AutomaticHold |
| `amount already held` | `actual:envelope:Hold` | ACT-008.n4 | 'amount already held' is a variant of the surface 'held amount' of the disambiguation entry; candidates envelope:ManualHold (the next clause says 'existing manual hold') and envelope:SelectedHold; ACT-008 does not equate them |
| `held amount` | `actual:envelope:Hold` | ACT-008.n6 | 'held amount' is a surface of the disambiguation entry; candidates envelope:ManualHold, envelope:SelectedHold, envelope:AutomaticHold; ACT-008 does not select |
| `hold` | `actual:envelope:Hold` | ACT-008.n8 | bare 'hold' in the docs reading ('setting the hold'); the code reading names the manual hold, the docs do not; candidates envelope:ManualHold, envelope:SelectedHold |
| `auto hold` | `actual:envelope:AutoHold` | ACT-010.n3, ACT-011.n1, ACT-011.n2, ACT-011.n3, ACT-011.n4, ACT-012.n4, ACT-013.n3, ACT-014.n2, ACT-014.n3, ACT-014.n4 | bare 'auto hold'; candidates envelope:AutoHoldFlag, envelope:AutomaticHold, or the feature (no candidate term); the observation does not select one |
| `hold` | `actual:envelope:Hold` | ACT-010.n5 | bare 'hold' in 'IF the hold is automatic'; probably 'the selected hold is the automatic hold'; candidates envelope:SelectedHold, envelope:AutomaticHold; ACT-010 does not say |
| `Holds` | `actual:envelope:Hold` | ACT-010.n6 | bare 'holds' in an unpatterned statement; candidates envelope:ManualHold, envelope:AutomaticHold, envelope:SelectedHold |
| `flag` | `actual:budget:CarryoverFlag` | ACT-013.n4 | 'flag' overloaded, no disambiguation entry; candidates budget:CarryoverFlag (the stored field that setBudgetCarryover sets), envelope:AutoHoldFlag (its meaning on income categories); ACT-013 says 'auto hold is the same flag on an income category' and does not choose |
| `visible month` | `actual:budget:VisibleMonth` | ACT-015.n1 | term status is ambiguous (undetermined): the quoted 'every visible month' is equated with existing months only by this juxtaposition |
| `rollover` | `actual:budget:Rollover` | ACT-015.n4 | bare 'rollover'; candidates envelope:CarriedInAmount, envelope:FromLastMonth, envelope:RolloverOverspending, tracking:RolloverOverspending; ACT-015 says it of a flag that is also the auto-hold flag |
| `available` | `actual:envelope:Available` | ACT-020.n1, ACT-020.n4 | 'source's available' is the surface of the disambiguation entry; which quantity it is depends on the source (To Budget vs a category's balance) and ACT-020 does not spell it out |
| `visible category` | `actual:budget:VisibleCategory` | ACT-023.n5, ACT-024.n4 | term status is ambiguous (undetermined): presumably 'not hidden and not in a hidden group', but no observation states it |
| `current month` | `actual:budget:CurrentMonth` | ACT-023.n6 | the surface equals the term name, but here it is the month the copy writes to, which need not be the wall-clock month the term defines; candidates: actual:budget:CurrentMonth, or an unglossed 'month the action runs for' (cf. new:actual:budget:TargetMonth); the CopyLastMonth definition itself says 'to the current month' in this second sense |
| `budget` | `actual:budget:Budget` | ACT-023.n8 | bare 'budget' in 'the same budget as last month' (docs wording); candidates actual:budget:BudgetedAmount (per category), or a month's plan (sense d, no candidate term) |
| `hold amount` | `actual:envelope:Hold` | ACT-026.n7 | 'hold amount' is a surface of the disambiguation entry; setBuffer probably writes the manual hold (alias `buffered`), but ACT-026 does not say so and spelling similarity is not evidence (2.1(5)) |
| `hold` | `actual:envelope:Hold` | ACT-026.n8, ACT-032.n1 | bare 'hold'; candidates envelope:ManualHold, envelope:AutomaticHold, envelope:SelectedHold, envelope:HoldForNextMonth; the observation does not select one |
| `live transactions` | `actual:budget:LiveTransaction` | ACT-027.n1 | term status is ambiguous (undetermined): what makes a transaction 'live' is not stated |
| `rollover flags` | `actual:budget:CarryoverFlag` | ACT-029.n1 | 'rollover flag' is an alias of envelope:RolloverOverspending only, but the statement is about storage PER budget type (envelope vs tracking), so the envelope context does not fit; candidates: actual:budget:CarryoverFlag (the stored field), actual:envelope:RolloverOverspending, actual:tracking:RolloverOverspending |
| `hold-for-next-month amounts` | `actual:envelope:Hold` | ACT-029.n5 | 'hold-for-next-month amount' is a surface of the disambiguation entry; candidates envelope:ManualHold, envelope:SelectedHold; ACT-029 does not say which stored amounts are loaded |
| `live transaction` | `actual:budget:LiveTransaction` | ACT-031.n1 | term status is ambiguous (undetermined): what makes a transaction 'live' is not stated |
| `rollover chains` | `actual:budget:Rollover` | ACT-032.n2 | 'rollover chains' is sense (d) of the disambiguation entry, for which the glossary offers no candidate term; candidates listed: envelope:CarriedInAmount, envelope:FromLastMonth |
| `balance` | `actual:tracking:CategoryBalance` | ACT-034.n3 | surface 'balance' belongs to envelope:CategoryBalance and tracking:CategoryBalance; ACT-034 is about tracking budgets and the envelope definition gives income categories no balance, but the sentence does not repeat the context; candidates: actual:tracking:CategoryBalance, actual:envelope:CategoryBalance |
| `transfer` | `actual:budget:Transfer` | ACT-036.n2, ACT-036.n3 | bare 'transfer' in the gloss '(transfer, cover, hold)'; candidates actual:envelope:TransferCategory, actual:envelope:TransferAvailable |
| `hold` | `actual:envelope:Hold` | ACT-036.n2, ACT-036.n3 | bare 'hold' in the gloss '(transfer, cover, hold)'; the action sense, candidate envelope:HoldForNextMonth, is likely but not stated |
| `transfer` | `actual:budget:Transfer` | ACT-036.n5 | bare 'transfer' ('the two writes of one transfer'); candidates actual:envelope:TransferCategory, actual:envelope:TransferAvailable |
| `undone` | `actual:budget:Undo` | ACT-037.n1 | term status is ambiguous (undetermined); this statement IS the open question about its unit |
| `undo system` | `actual:budget:Undo` | ACT-037.n5 | term status is ambiguous (undetermined): what unit undo groups by is not established; 'undo system' contains the term's surface |
| `carryover` | `actual:budget:Carryover` | ACT-038.n1, ACT-038.n2, ACT-038.n3 | bare 'carryover' in 'carryover arithmetic', sense (d) of the disambiguation entry, for which no candidate term exists |
| `rollover` | `actual:budget:Rollover` | ACT-038.n1 | bare 'positive rollover'; candidates envelope:CarriedInAmount, envelope:FromLastMonth |
| `hold` | `actual:envelope:Hold` | ACT-038.n1 | bare 'hold' in 'hold/auto-hold precedence'; probably manual hold vs automatic hold (envelope:SelectedHold rule), not stated |
| `auto-hold` | `actual:envelope:AutoHold` | ACT-038.n1 | bare 'auto-hold' in 'hold/auto-hold precedence'; candidates envelope:AutomaticHold, envelope:AutoHoldFlag |

## Flag table: mappings to `conflicting` terms

| surface | concept | sids | note |
|---|---|---|---|
| `holding for next month` | `actual:envelope:HoldForNextMonth` | ACT-008.n1, ACT-008.n2, ACT-008.n3, ACT-008.n4, ACT-008.n5, ACT-008.n8 | ACT-008 is the observation that states the conflict; statements with IS OBSERVED TO carry reading B (code), the MUST statement n8 carries reading A (docs) |
| `Hold for next month` | `actual:envelope:HoldForNextMonth` | ACT-012.n1, ACT-012.n2 | the UI menu item; the docs-vs-code conflict of the term (set vs accumulate) is not addressed by ACT-012 |
| `rollover/auto-hold flag is set` | `actual:budget:SetCarryover` | ACT-015.n1 | passive form of the listed alias 'setting the rollover/auto-hold flag'; conflicting term: this MUST statement carries reading B (test/code: through the latest existing month) |
| `rollover/auto-hold flag is set` | `actual:budget:SetCarryover` | ACT-015.n6 | passive form of the listed alias 'setting the rollover/auto-hold flag'; conflicting term: this statement carries reading A (docs: for all future months) |
| `holdForNextMonth` | `actual:envelope:HoldForNextMonth` | ACT-029.n8, ACT-029.n9 | the code identifier, so reading B (code) of the conflicting term |
| `set rollover across months` | `actual:budget:SetCarryover` | ACT-037.n1 | conflicting term (span of months, docs vs code); the question asked here (undo grouping) does not depend on the reading |

## Flag table: `unmapped` mentions of kind setting / constant / state / actor / permission

| surface | concept | sids | note |
|---|---|---|---|
| `user's language` | `new:actual:envelope:UserLanguage` | ACT-022.n2 | kind: setting; the user's language, in which the date of the note line is formatted (ACT-022) |
| `devices` | `new:actual:budget:Device` | ACT-036.n1, ACT-036.n4 | kind: actor; a device that moves money and then syncs (ACT-036) |
| `device` | `new:actual:budget:Device` | ACT-036.n5 | kind: actor; a device that moves money and then syncs (ACT-036) |
