# Mapping notes: actual, team A, glossary discovery-v1

Mapper pass over `statements.jsonl` (200 statements, 609 term mentions tagged by the normalizer). Output `statements_C.jsonl`
has 676 mentions: 67 were added by the mapper (`note` starts with `added-by-mapper`). Each entry keeps the normalizer's
local concept in `concept_b`; where the surface changed because the text was rewritten, the old surface is in `surface_b`.
Method: one decision per local concept of the normalizer (175), checked against the glossary definition, then per-statement
overrides wherever the word is overloaded or the context differs. A script only computed `exact` vs `alias` from the
surface once the target term was decided, and refused to run on any surface that matched neither unless a label and a
note were given by hand.

## Counts

| label | mentions |
|---|---|
| exact | 302 |
| alias | 175 |
| subtype | 9 |
| related | 48 (of which unlisted-surface: see table) |
| ambiguous | 51 |
| unmapped | 91 (47 proposed concepts) |

17 statements rewritten (R7.3). 58 judgment calls.

## Where the glossary did not fit

- **Overloaded words without a disambiguation entry.** `flag` (11 mentions: carryover flag / rollover flag / auto hold flag),
  `balance` (alias in both envelope and tracking), `current month` (wall-clock month vs the month an action is applied to;
  the glossary's own CopyLastMonth definition uses the second sense), `cover` / `covered` (two cover operations),
  `target` (move target vs transfer target), `Copy last month's budget` (label of two `distinct_from` operations).
- **Disambiguation entries whose listed meanings have no candidate.** AutoHold (c) "the feature": 8 mentions
  ("auto hold is enabled / active") stay ambiguous, although ACT-012 shows that "flag set" and "amount non-zero" differ
  and ACT-014 depends on which is meant. Carryover (d), Rollover (d), Budget (d).
- **Aliases that are a different thing than the term.** `non-deleted category` on DeletedCategory (negation);
  `on-budget transaction` and `on/off-budget status` on the account state OnBudgetAccount; `delete handler` on the actor
  Server; `horizon` on the span BudgetMonthRange while ACT-015 means its last month; `copyGroupUntilYearEnd` (the group
  function) on the per-category CopyUntilYearEnd.
- **Too narrow.** CopyLastMonth / SetAverage / SetZero lack the UI labels the observations use (18 mentions mapped related).
  `rollover flag` is an alias only of the envelope term; ACT-029 needs it across budget types. No term for the public API,
  the API month summary, budget row, source/target of a move, totals, per-category write, budget action in general.
- **Cells.** The glossary lists some cell names as aliases of quantities (`sum-amount`, `buffered-selected`) but not the
  phrase "X cell". "manual hold cell (`buffered`)" was mapped alias because the identifier is given; "activity cell"
  was mapped related. This is inconsistent by construction, not by choice.
- **Context selection for `balance`, `rollover flag`, `Rollover overspending`.** Only ACT-001, ACT-027, ACT-034 name the
  budget type. Elsewhere I selected the envelope context because To Budget or an envelope-only operation is in the same
  statement. That is an inference from the glossary's context description, not from the observation text.

## Rewrites (R7.3), 17 statements

- `flag` -> `auto hold flag` (ACT-007.n1, ACT-011.n2-n4, ACT-013.n5), -> `rollover/auto-hold flag` (ACT-015.n5).
  For ACT-013.n5 the observation says "the same flag" (the raw field); choosing the meaning term over CarryoverFlag is
  debatable and is flagged in the statement.
- `` `carryover` field `` -> `carryover flag` (ACT-007.n2-n4); `'auto hold'` -> `'auto hold flag'` inside a quoted label (ACT-007.n4).
- `auto hold` -> `automatic hold` (ACT-012.n5, selected by "CAN be 0").
- `target's / source's / source budget` -> `... budgeted amount` (ACT-019.n1, n5, ACT-020.n6, n7, ACT-030.n1);
  `smaller absolute budget` -> `... budgeted amount` (ACT-025.n9).
- `the transfer` / `a transfer between two categories` -> `category-to-category transfer` (ACT-019.n5, n6).

Not rewritten although a bare overloaded word is present: all 51 `ambiguous` mentions (no candidate selected);
ACT-007.n2 `flag` as definiendum (rewriting gives a tautology).

## Flagged for human clarification

Every `ambiguous` mapping and every mapping to a conflicting term has an entry in the statement's `ambiguities`
(prefix `TERM`). `related` mappings are listed below. `unmapped` with kind setting: `user's language` (ACT-022.n2).
Subtype narrowings that occur in two or more observations: non-zero budgeted amount (ACT-016, ACT-031);
first / last budget month (ACT-016, ACT-032; mapped exact to BudgetMonth with the ordinal kept).
Two terms matching the same words: `negative To Budget` (OverBudgeted alias) vs `To Budget`; `negative balance`
(Overspending alias) vs `balance`; `balance` in two contexts; `Rollover overspending` in two contexts.

## Not linked on purpose

Verbs `roll into` (ACT-001.n4), `hold` (ACT-008.n6), `holding` in "after holding" (ACT-033.n2/n3), `cover` in the list
"(transfer, cover, hold)" (no disambiguation entry); cell identifiers in parentheses next to an already tagged phrase;
"the budget" in the pattern scaffolding "WHILE the budget is ..."; all numbers (rule gap 5).

## All `related` mappings (flag list required by rules section 7)

| surface | term | n | kind of related | sids |
|---|---|---|---|---|
| money left over | envelope:CategoryBalance | 1 | true related | ACT-001.n4 |
| last month's overspending | envelope:LastMonthOverspent | 1 | unlisted surface of the term | ACT-004.n1 |
| flag | budget:CarryoverFlag | 1 | true related | ACT-007.n2 |
| underlying action | envelope:HoldForNextMonth | 2 | true related | ACT-009.n5, ACT-009.n6 |
| internal action | envelope:HoldForNextMonth | 1 | unlisted surface of the term | ACT-009.n7 |
| internal handler | budget:SetCarryover | 1 | true related | ACT-013.n5 |
| incomeAvailable | envelope:AvailableFunds | 1 | true related | ACT-014.n4 |
| covered | envelope:CoverOverspending | 9 | unlisted surface of the term | ACT-020.n1, ACT-020.n2, ACT-020.n3, ACT-020.n4 ... |
| covered from a category | envelope:CoverOverbudgeted | 6 | unlisted surface of the term | ACT-021.n1, ACT-021.n2, ACT-021.n3, ACT-021.n4 ... |
| appended line | envelope:MovementNote | 3 | unlisted surface of the term | ACT-022.n2, ACT-022.n3, ACT-022.n5 |
| Copy last month's budget | budget:CopyLastMonth | 7 | unlisted surface of the term | ACT-023.n1, ACT-023.n2, ACT-023.n3, ACT-023.n4 ... |
| Set to N-month average | budget:SetAverage | 9 | unlisted surface of the term | ACT-025.n1, ACT-025.n2, ACT-025.n3, ACT-025.n4 ... |
| set budgets to zero | budget:SetZero | 2 | unlisted surface of the term | ACT-028.n1, ACT-028.n2 |
| active type | budget:BudgetType | 1 | unlisted surface of the term | ACT-029.n2 |
| budget transfer | budget:DeleteCategory | 1 | true related | ACT-030.n7 |
| month/category activity cell | budget:Activity | 1 | true related | ACT-035.n2 |
| activity cells | budget:Activity | 1 | true related | ACT-035.n3 |

## Unmapped concepts (proposals, rules section 10)

| proposed id | surfaces | n |
|---|---|---|
| new:actual:api:MonthSummary | API month summary | 1 |
| new:actual:api:PublicApi | public API; the API | 6 |
| new:actual:budget:ActedOnMonth | current month | 1 |
| new:actual:budget:ActivityMean | mean | 4 |
| new:actual:budget:AverageWindow | window | 3 |
| new:actual:budget:BudgetAction | budget actions | 3 |
| new:actual:budget:BudgetArithmetic | budget arithmetic | 1 |
| new:actual:budget:BudgetChange | Budget changes | 1 |
| new:actual:budget:BudgetRow | previous-month row; stored budget row | 3 |
| new:actual:budget:CellInput | Cell inputs; cell input | 3 |
| new:actual:budget:ComputedBudget | computed budget | 1 |
| new:actual:budget:ComputedBudgetCell | computed budget cells | 2 |
| new:actual:budget:ComputedCell | Computed cells; computed cell | 2 |
| new:actual:budget:ComputedSheet | computed sheet | 1 |
| new:actual:budget:FirstMonthOfActivity | first month of activity | 1 |
| new:actual:budget:Goal | goals | 1 |
| new:actual:budget:GroupAndMonthTotal | group and month totals | 1 |
| new:actual:budget:IntegerGuard | guard | 3 |
| new:actual:budget:Load | next load | 1 |
| new:actual:budget:NumericString | numeric string; numeric strings | 2 |
| new:actual:budget:PerCategoryWrite | per-category writes | 3 |
| new:actual:budget:SelectedMonth | selected month | 2 |
| new:actual:budget:Session | session | 1 |
| new:actual:budget:Sheet | the sheet | 1 |
| new:actual:budget:SignedSpendingSum | signed spending sum | 1 |
| new:actual:budget:TargetMonth | target month | 2 |
| new:actual:budget:Total | totals | 2 |
| new:actual:budget:UserLanguage | user's language | 1 |
| new:actual:budget:WallClockDate | wall-clock current date | 1 |
| new:actual:budget:WriteBatch | one batch | 1 |
| new:actual:envelope:AmountToCover | amount to cover | 3 |
| new:actual:envelope:BudgetMonthNotes | budget month's notes; existing notes | 3 |
| new:actual:envelope:CurrencyCode | passed currency code | 1 |
| new:actual:envelope:CustomAmountToHold | custom amount to hold | 1 |
| new:actual:envelope:HoldClamp | The clamp | 1 |
| new:actual:envelope:MoveSource | source | 7 |
| new:actual:envelope:MoveTarget | target | 5 |
| new:actual:envelope:MovedAmount | moved amount | 2 |
| new:actual:envelope:NonExistentMoney | non-existent money | 2 |
| new:actual:envelope:NotesRow | notes row | 1 |
| new:actual:envelope:RequestedHoldAmount | requested amount | 2 |
| new:actual:envelope:Surplus | surplus | 1 |
| new:actual:envelope:ToBudgetMenu | To Budget menu | 2 |
| new:actual:envelope:TransferMenu | TransferMenu | 1 |
| new:actual:envelope:UnbudgetedIncome | Unbudgeted income | 1 |
| new:actual:tracking:Deficit | deficit | 1 |
| new:actual:tracking:Surplus | surplus | 1 |

Candidate definitions are in the `note` of each `unmapped` entry; fuller proposal records for the ones that meet rule 2.2 are in `mapping_report.json` under `proposals`.

## Rule gaps (terminology-rules-v1) met while mapping

1. **No label for "same concept, unlisted surface".** Rule 7(2) forbids declaring an unlisted paraphrase an alias and sends it to `related` or `unmapped`. But `related` is defined as "no term denotes the mention" and "never licenses substitution". Mentions that clearly denote a term (UI labels, anaphors, definitional paraphrases) therefore get the same label as mentions that are only loosely connected. In this file such mappings carry a note starting with `unlisted-surface:`; they should be counted apart from true `related`.
2. **Exact / alias is decided by the surface, R7.1 by the meaning; the order of section 7 does not say which wins.** Where a listed surface matched but the definition did not fit the mention, I let R7.1 win (`related` or `unmapped` with a note starting `R7.1:` or saying "NOT <term>"), except where the glossary lists the surface on purpose (negations "listed for lookup", `delete handler`, `horizon`, `superuser token`): those stay `alias` with a warning note and a glossary problem. A second mapper may draw this line elsewhere.
3. **R7.3 is under-specified.** (a) "bare overloaded word" is only defined for words that have a disambiguation entry; words that are just as overloaded but have none (see glossary problems) are not covered. (b) It does not say what to do when the bare word sits in a quoted label, a response-body literal, a coordination ("missing, malformed, expired or wrongly-signed token") or is a noun whose candidates are states ("expiry"): rewriting "only that noun phrase" is then impossible. (c) It does not say whether a possessive ("the target's budget", "the record's password") or an anaphor in the same statement ("the transfer target ... the target") counts as bare. My choices are in the notes of the entries.
4. **Negations listed as aliases** ("non-deleted category", "non-expired OTP", "unverified") get label `alias`, i.e. "same term", for a mention that means the opposite. Section 12 names the problem; the labels have no way to carry polarity.
5. **R7.4 vs constants and status codes.** Constants are glossary terms, but R7.4 says numbers are not linked. Numbers in the statements (3 / 12 / 60 months, 2^51 - 1, 10 OTPs, 5 per 180 s, 71 characters, 15 s, 5 origins) were NOT linked to their constant terms. Status codes were linked only where the glossary has a term for the code.
6. **Verbs.** Operations and overloaded words also occur as verbs ("roll into", "hold", "cover", "revoke", "consume"). Section 7 speaks of "a word in a statement" but all examples are noun phrases. I linked verb forms only where they are the passive or gerund of a listed surface, and noted the rest here.
7. **Conflicting terms.** R7.2 asks for an ambiguity unless the observation states the reading. The mapper can often tell which reading a statement expresses (docs vs code); there is no field for it, so it is in the note ("reading A/B").
8. **"The budget" / "a record" inside the normalizer's own scaffolding** ("WHILE the budget is an envelope budget"): the bare word is produced by the controlled-language pattern, not by the observation. R4.5 speaks of bare words "in an observation".
9. **Ambiguous mapping when the selected meaning has no candidate.** Several disambiguation entries list meanings in their definition that have no `may_mean` target; a mention with that meaning is settled by the observation and still has to be mapped `ambiguous`.
