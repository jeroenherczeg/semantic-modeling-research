# NOTES: X1_actual_before (project actual)

Normalizer run `evonorm_n3`. Step 1 (no glossary) was written and linted for both input files before `terminology.md` and the glossary were opened.

## Counts

- observations: 20 (normalizable: full=19, partial=1)
- statements: 123 (mean 6.15 per observation, min 3, max 13)
- patterns: event=52, ubiquitous=39, state=11, formula=9, conditional=6, invariant=3, non-guarantee=1, open-question=1, source-note=1
- modalities: OBSERVED=91, MUST=15, OBSERVED NOT=8, CAN=4, MUST NOT=2, NOT GUARANTEED=1, UNKNOWN=1, NONE=1
- epistemic: explicit=101, inferred=21, unknown=1; intent: observed=103, intended=17, unclear=3; status_basis: inherited=107, uncertainty-default=13, stated=3; confidence: high=100, medium=23
- statements with assumptions: 29; with ambiguities: 22; with an ambiguous segment: 0
- relations: consequence-of=14, refines=8, depends-on=6, alternative-of=5, exception-of=1
- residual items: 0; dropped items: 3; self-reported judgment calls: 119 (mean 6.0 per observation)
- local vocabulary: 111 concepts, 396 term occurrences

## Linter

Command: `.venv/bin/python experiments/controlled-language/rules/lint.py statements.jsonl observations.jsonl <input> --vocab local_vocabulary.jsonl --subset`.

- **Frozen linter: 123 + 34 errors, all of one cause, not fixable by the normalizer.** `SID_RE = ^([A-Z]+-\d+)\.n(\d+)$` and `OBS_RE = ^[A-Z]+-\d+$` do not accept the observation ids of this input (`X1-ACT-01`, `X2-PB-01`: a digit in the first segment and two hyphens). Every statement gets `sid must be <obs_id>.n<k>` (123 errors) and every relation that points to a sibling gets `relation target must be a sid or an observation id` (34 errors). No other error, no warning. Side effect: for these ids the linter's check that sids are numbered n1..nk is silently skipped.
- **Same linter with only those two regexes widened** (wrapper kept in the scratch folder, `lint.py` itself untouched): 0 errors, 0 warnings, verbatim coverage of claim + uncertainty + conflicts mean 98 %, min 97 %.
- Because of the same id format, a relation to another observation (`to: "X1-ACT-07"`) cannot pass the frozen linter. Pointers of the form '(see X1-ACT-07)' were put in `see_also` on the record; none of them was more than 'see'.
- `statements_C.jsonl` cannot be linted with `lint.py` (glossary ids do not match `<repo>/<slug>`). Checked by script instead: every non-`new:` concept exists in the glossary file, every label is one of the six, pattern and modality recomputed from the (possibly changed) text equal the declared ones.

## Step 2: glossary mapping (`statements_C.jsonl`)

Glossary set `discovery-v1`, `glossary_version` = `c62dc8e4de6308993e57af39369bca09287b16828b76a91793c13734c6ff5e80` (sha256 of `actual.json`, checked against the file).

Term occurrences: 396. Labels: exact=135 (34%), alias=63 (16%), subtype=23 (6%), related=40 (10%), ambiguous=9 (2%), unmapped=126 (32%).
Distinct (surface, concept) pairs: exact=30, alias=31, subtype=12, related=24, ambiguous=4, unmapped=55. Proposed new ids: 47.
Statements whose `text` was changed for terminology (original in `text_b`): 1: X1-ACT-07.n9.

How the labels were decided (in addition to section 7 of terminology.md):
- `exact` / `alias` only for a surface that is the name or a listed alias after normalization (case, plural, inflection, hyphenation), or a listed surface of an ambiguous entry where the observation selects a candidate (then the candidate, with what selected it in the note).
- An unlisted paraphrase is `related` even when the observation equates it with a listed identifier (rule problem 7).
- A qualified instance of a term ('target category', 'open budget file', 'mobile UI', 'external API method') is `subtype`.
- The one text change: X1-ACT-07.n9 'Holding' became 'Holding for next month' (R7.3; bare 'holding' belongs to the ambiguous `actual:envelope:Hold`, the observation is about the server action).

### Mappings that need a human (terminology.md section 7, 'must be flagged')

`ambiguous` mappings also carry an `ambiguities` entry on the statement. `related` mappings and mappings to non-approved terms are listed here only.

| surface | mapping | concept | statements | note |
|---|---|---|---|---|
| amount held for next month | related | actual:envelope:ManualHold | ACT-01.n1 (1) | unlisted paraphrase; the observation equates it with `buffered`. Proposal: add alias |
| unit held for next month | related | actual:envelope:ManualHold | ACT-01.n2 (1) | a unit of the amount held for next month; not a term of its own |
| unit budgeted | related | actual:budget:BudgetedAmount | ACT-01.n3 (1) | a unit of the budgeted amount |
| transaction amount | related | actual:budget:Transaction | ACT-02.n2 (1) | the amount of transactions, not the transaction |
| money carried from last month | related | actual:envelope:FromLastMonth | ACT-03.n1 (1) | unlisted paraphrase; the observation equates it with `from-last-month`. Proposal: add alias |
| amount held | related | actual:envelope:ManualHold | ACT-03.n2 (1) | unlisted paraphrase; word order differs from 'held amount'; X1-ACT-03 means the amount in `buffered` |
| negative part | related | actual:envelope:Overspending | ACT-04.n1 (1) | min(0, balance) of one category; the glossary term is the negative balance itself, used as state and amount |
| balance cells | related | actual:envelope:CategoryBalance | ACT-05.n3 (1) | the cell that shows / holds the category balance, not the quantity |
| carryover | ambiguous | actual:budget:Carryover | ACT-05.n3 (1) | 'carryover ... cells': the stored flag (actual:budget:CarryoverFlag), its meaning (actual:envelope:RolloverOverspending) or the carried amount (actual:envelope:CarriedInAmount). |
| artificial 'blank' month | related | actual:budget:BlankPriorMonth | ACT-06.n6 (1) | unlisted paraphrase; glossary aliases are 'blank sheet' and 'month immediately before the first existing budget month'; definition agrees (To Budget 0, hold 0). Proposal: add alias "artificial 'blank' month" |
| server action hold-for-next-month | exact | actual:envelope:HoldForNextMonth | ACT-07.n1, ACT-07.n2, ACT-07.n3, ACT-07.n4 ... (9) | term status is conflicting (docs: set; code: accumulate); X1-ACT-07 itself states the accumulate reading (B), so no CONFLICT flag (R7.2) |
| holding for next month | alias | actual:envelope:HoldForNextMonth | ACT-07.n9 (1) | glossary alias 'holding for next month'; text changed from bare 'Holding' (ambiguous actual:envelope:Hold: 'the action of holding'); X1-ACT-07 selects the server action |
| second hold | ambiguous | actual:envelope:Hold | ACT-07.n9 (1) | Candidates: actual:envelope:ManualHold, actual:envelope:AutomaticHold, actual:envelope:SelectedHold, actual:envelope:HoldForNextMonth (the action). |
| hold | ambiguous | actual:envelope:Hold | ACT-07.n10, ACT-07.n12, ACT-08.n5, ACT-14.n3 ... (6) | Candidates: actual:envelope:ManualHold, actual:envelope:AutomaticHold, actual:envelope:SelectedHold, actual:envelope:HoldForNextMonth (the action). |
| ui paths | related | actual:budget:Client | ACT-07.n13 (1) | a path through the UI (glossary alias of Client: 'UI flow'); 'UI path' is not listed |
| ui path | related | actual:budget:Client | ACT-07.n13 (1) | a path through the UI (glossary alias of Client: 'UI flow'); 'UI path' is not listed |
| `budget/hold-for-next-month` | related | actual:envelope:HoldForNextMonth | ACT-09.n1, ACT-09.n2, ACT-09.n3, ACT-10.n3 (4) | server method name under which the action is registered (X1-ACT-09); spelling not listed. Proposal: add alias |
| `budget/reset-hold` | related | actual:envelope:ResetHold | ACT-09.n1, ACT-09.n2, ACT-09.n4, ACT-10.n5 (4) | server method name under which the action is registered (X1-ACT-09); spelling not listed. Proposal: add alias |
| `hold` | alias | actual:envelope:HoldForNextMonth | ACT-09.n3, ACT-15.n4 (2) | bare `hold` (ambiguous actual:envelope:Hold); the observation selects the operation: the action type is mapped to `budget/hold-for-next-month`. Code literal, text not changed |
| hold-for-next-month | exact | actual:envelope:HoldForNextMonth | ACT-09.n5 (1) | hyphenated form of the name. Term status conflicting; the observation uses the code reading (returns a boolean) |
| refused hold | ambiguous | actual:envelope:Hold | ACT-09.n6 (1) | Candidates: actual:envelope:ManualHold, actual:envelope:AutomaticHold, actual:envelope:SelectedHold, actual:envelope:HoldForNextMonth (the action). |
| `api/budget-hold-for-next-month` | related | actual:api:HoldBudgetForNextMonth | ACT-10.n1, ACT-10.n2, ACT-10.n3, ACT-10.n6 (4) | handler name `api/budget-hold-for-next-month`; not a listed spelling, definition agrees (rejects amount <= 0 with the same message). Proposal: add alias |
| incomeavailable | related | actual:envelope:AvailableFunds | ACT-11.n1 (1) | API field; the glossary notes it 'probably reports this; not stated, so not an alias'. This observation states it: 'incomeAvailable (available-funds)'. Proposal: add alias |
| `reset-buffer` | related | actual:envelope:ResetHold | ACT-12.n5 (1) | name of the menu item that triggers the operation |
| reset item | related | actual:envelope:ResetHold | ACT-12.n5, ACT-13.n5, ACT-13.n6, ACT-15.n6 ... (5) | the menu item that triggers the operation (glossary alias of ResetHold: "Reset next month's buffer" is its label) |
| to budget amount | related | actual:envelope:ToBudget | ACT-13.n1, ACT-15.n1, ACT-15.n2, ACT-20.n6 (4) | the displayed To Budget amount as a clickable UI element, not the quantity |
| overbudgeted amount | related | actual:envelope:OverBudgeted | ACT-17.n2 (1) | the amount by which the month is overbudgeted; the glossary term is the state of the month |
| category-to-category movements | related | actual:envelope:MoneyMovingAction | ACT-18.n1 (1) | movements between categories (transfer and cover); 'category-to-category transfer' is an alias of actual:envelope:TransferCategory, 'movement' is not listed |
| balance cell | related | actual:envelope:CategoryBalance | ACT-19.n7 (1) | the cell that shows / holds the category balance, not the quantity |
| activity | related | actual:budget:Activity | ACT-20.n2 (1) | here the view that lists a category's transactions for the month, not the signed sum |
| holding money for next month | related | actual:envelope:HoldForNextMonth | ACT-20.n6 (1) | unlisted paraphrase; 'holding money for next month' vs alias 'holding for next month' |
| api | related | actual:budget:EntryPoint | ACT-20.n6 (1) | 'the API' as a way to invoke an operation; the glossary term is the notion of entry point |

Subtype narrowings that occur in two or more observations (should probably become terms): 'internal handler' under actual:budget:EntryPoint (2 observations); 'external api method' under actual:budget:EntryPoint (2 observations); 'mobile ui' under actual:budget:Client (2 observations); 'desktop ui' under actual:budget:Client (2 observations).

### Proposals for unmapped mentions (terminology.md section 10)

Kinds setting, constant, state, actor and permission need a human decision by rule.

| proposed id | kind | surfaces | evidence | candidate definition (from the observations only) | nearest terms considered |
|---|---|---|---|---|---|
| new:actual:budget:ExpenseGroupBudget | quantity | expense-group budgets | ACT-01 | Budget of an expense group; total budgeted is minus their sum (X1-ACT-01). | actual:envelope:TotalBudgeted: defined over category budgeted amounts, not group budgets; actual:budget:BudgetedAmount: per category |
| new:actual:budget:SpreadsheetCell | entity | spreadsheet cell | ACT-01, ACT-06 | A spreadsheet cell of a month (X1-ACT-01, -06). | - |
| new:actual:envelope:LeftoverPos | quantity | positive part of the previous balance; `leftover-pos` | ACT-05 | Positive part of the previous balance, `leftover-pos`, 0 when the balance is below 0 (X1-ACT-05). | actual:envelope:CarriedInAmount: the carried amount in both branches; `leftover-pos` is only the floored branch |
| new:actual:envelope:ZeroBudgetMonths | entity | `zero_budget_months`; `zero_budget_months` row | ACT-06, ACT-08 | Table `zero_budget_months` and its rows, one per month (X1-ACT-06, -08). | actual:envelope:ManualHold: the value stored in this table's `buffered` column |
| new:actual:budget:ServerAction | operation | server action | ACT-07, ACT-08, ACT-17 | A server action, as subject of its own effects (X1-ACT-07, -08, -17). | actual:budget:Server: the layer, not one action |
| new:actual:envelope:RequestedAmount | quantity | requested amount | ACT-07 | Amount requested in hold-for-next-month (X1-ACT-07). | - |
| new:actual:envelope:ClampedAmount | quantity | clamped amount | ACT-07, ACT-16 | Requested or transferred amount after clamping (X1-ACT-07, -16). | - |
| new:actual:envelope:HoldingAction | operation | holding actions | ACT-09 | 'Both holding actions' (X1-ACT-09); presumably hold-for-next-month and reset-hold. | actual:envelope:MoneyMovingAction: transfer, cover, hold; whether reset-hold is one is not stated |
| new:actual:budget:ServerMethod | operation | server methods | ACT-09 | Registered server method (X1-ACT-09). | - |
| new:actual:budget:Mutator | entity | mutator | ACT-09 | Mutator wrapper of a server method (X1-ACT-09). | - |
| new:actual:budget:BudgetActionDispatcher | actor (flag) | client's budget-action dispatcher; client dispatcher | ACT-09 | The client's budget-action dispatcher, also 'the client dispatcher' (X1-ACT-09). | actual:budget:Client: the dispatcher is a part of the client, not the client |
| new:actual:api:ValidMonth | state (flag) | valid month | ACT-10 | A valid month, as required by the external API methods; what is checked was not read (X1-ACT-10). | actual:budget:BudgetMonth: an existing month; not known to be the same check |
| new:actual:api:BudgetResetHold | operation | `api/budget-reset-hold` | ACT-10 | External API method `api/budget-reset-hold` (X1-ACT-10). | actual:envelope:ResetHold: the internal action; a second entry point is never merged (terminology.md section 8) |
| new:actual:api:Mutation | operation | mutations | ACT-10 | Mutation: kind of external API method (X1-ACT-10). | - |
| new:actual:api:ApiBudgetMonth | operation | `api/budget-month` | ACT-11 | External API method `api/budget-month` (X1-ACT-11). | actual:api:ForNextMonth: one field of this method's result |
| new:actual:envelope:DesktopPopover | entity | desktop popover | ACT-12 | Desktop popover that shares the To Budget menu (X1-ACT-12). | - |
| new:actual:envelope:ToBudgetMenu | entity | To Budget menu; To Budget menu items | ACT-12, ACT-15 | Menu of actions on To Budget, shared by desktop popover and mobile modal (X1-ACT-12). | - |
| new:actual:envelope:MobileModal | entity | mobile modal | ACT-12 | Mobile modal that shares the To Budget menu (X1-ACT-12). | - |
| new:actual:budget:SheetValue | quantity | sheet values | ACT-12 | Sheet value read by the To Budget menu (X1-ACT-12 uncertainty). | - |
| new:actual:envelope:DesktopBudgetSummary | entity | desktop budget summary | ACT-13 | Desktop budget summary (X1-ACT-13). | - |
| new:actual:envelope:ActionsMenu | entity | actions menu | ACT-13 | Actions menu on which the popover starts (X1-ACT-13). | - |
| new:actual:envelope:ToBudgetPopover | entity | popover | ACT-13 | Popover opened from the To Budget amount in the desktop budget summary (X1-ACT-13); possibly the same as actual/desktop-popover. | - |
| new:actual:envelope:HoldMenu | entity | hold form; desktop hold form (HoldMenu) | ACT-13, ACT-14 | Desktop hold form, HoldMenu (X1-ACT-13, -14). | actual:envelope:HoldForNextMonth: the operation the form submits |
| new:actual:envelope:TransferForm | entity | transfer form | ACT-13 | Transfer form of the desktop popover (X1-ACT-13). | - |
| new:actual:envelope:CoverForm | entity | cover form | ACT-13 | Cover form of the desktop popover (X1-ACT-13). | - |
| new:actual:budget:BudgetAction | operation | budget action | ACT-13, ACT-15 | Budget action dispatched by the client (X1-ACT-13, -15). | actual:budget:BulkBudgetAction: only the bulk ones |
| new:actual:envelope:ActionsStep | state (flag) | actions step | ACT-13 | Actions step to which the popover is reset (X1-ACT-13); possibly the same as actual/actions-menu. | - |
| new:actual:envelope:MobileBudgetSummaryModal | entity | mobile budget summary modal; summary modal; mobile summary modal | ACT-15, ACT-16 | Mobile budget summary modal 'Budget Summary' (X1-ACT-15); 'the mobile summary modal' of X1-ACT-16 is assumed to be the same. | - |
| new:actual:envelope:TotalsList | entity | totals list | ACT-15 | Totals list of the mobile budget summary modal (X1-ACT-15). | - |
| new:actual:envelope:EnvelopeSummaryToBudgetMenuModal | entity | `envelope-summary-to-budget-menu` | ACT-15, ACT-20 | Modal `envelope-summary-to-budget-menu` (X1-ACT-15, -20). | - |
| new:actual:envelope:HoldBufferModal | entity | `hold-buffer`; hold modals | ACT-15 | Modal `hold-buffer`, title 'Hold for next month' (X1-ACT-15); 'hold modals' in the same observation. | actual:envelope:Hold: alias 'buffer' (ambiguous) |
| new:actual:budget:SpreadsheetNamespace | entity | spreadsheet namespace | ACT-15 | Spreadsheet namespace of a month (X1-ACT-15). | - |
| new:actual:envelope:InternalAmountState | quantity | internal amount state | ACT-15 | Internal amount state of the hold modal (X1-ACT-15 uncertainty). | - |
| new:actual:budget:UndoNotification | entity | undo notification | ACT-15, ACT-16, ACT-17 | Undo notification (X1-ACT-15, -16, -17). | actual:budget:Undo: ambiguous operation, not the notification |
| new:actual:envelope:TransferDialog | entity | transfer dialog | ACT-16 | Transfer dialog in the mobile summary modal (X1-ACT-16). | - |
| new:actual:budget:BudgetNotes | entity | budget notes | ACT-17 | The month's budget notes (X1-ACT-17). | actual:envelope:MovementNote: a line appended to these notes |
| new:actual:envelope:CategoryPicker | entity | category picker | ACT-17 | Category picker of an action (X1-ACT-17). | - |
| new:actual:envelope:PseudoCategory | entity | pseudo-category | ACT-18 | Role of To Budget in category-to-category movements (X1-ACT-18). | actual:envelope:ToBudget: alias 'To Budget pool' / special value 'to-budget' |
| new:actual:envelope:SyntheticToBudgetCategory | entity | synthetic group/category | ACT-18 | Synthetic group/category with id `to-budget`, named 'To Budget' (X1-ACT-18). | actual:envelope:ToBudget: 'special value to-budget' |
| new:actual:envelope:Picker | entity | pickers | ACT-18 | Picker of categories (X1-ACT-18). | - |
| new:actual:envelope:ExpenseCategoryBalanceMenu | entity | expense-category balance menu | ACT-19 | Expense-category balance menu, also 'the balance menu' (X1-ACT-19). | - |
| new:actual:envelope:RolloverToggle | entity | rollover toggle | ACT-19 | Rollover toggle item of the balance menu (X1-ACT-19). | actual:envelope:RolloverOverspending: the setting the toggle switches |
| new:actual:envelope:BalanceActionMenu | entity | balance/action menu | ACT-20 | Balance/action menu, which income categories do not have (X1-ACT-20). | - |
| new:actual:envelope:AmountCell | entity | amount cell | ACT-20 | Amount cell of an income category on mobile (X1-ACT-20). | - |
| new:actual:envelope:EnvelopeBalanceMenuModal | entity | `envelope-balance-menu` | ACT-20 | Menu modal `envelope-balance-menu` (expense category) (X1-ACT-20). | - |
| new:actual:envelope:MenuModal | entity | menu modals | ACT-20 | Menu modals defined for envelope budgeting (X1-ACT-20). | - |
| new:actual:envelope:BudgetSummary | entity | budget summary | ACT-20 | The budget summary (X1-ACT-20). | - |

## Rule problems

1. **Observation id format versus linter** (see Linter). FORMAT.md says `sid` is `<obs_id>.n<k>`; the linter additionally assumes `<PREFIX>-<nnn>` with a letters-only prefix.
2. **Messages in double quotes (controlled-language.md principle 5) versus exact substrings.** The observations quote messages in single quotes; the statements use double quotes, the spans keep the original. Double-quoted literals are not searched for terms, which is why a name that the source puts in quotes ("To Budget", 'blank') was either unquoted or left in single quotes.
3. **Concept slug charset.** The linter's `CONCEPT_RE` has no underscore, so the guide's rule 'the slug is the identifier, lowercased' cannot be followed for `zero_budget_months`, `is_income`, `_otps`; '-' was used and the vocabulary definition says so.
4. **Negative findings.** ambiguity.md maps 'I found no X' to a non-guarantee. It gives no guidance for which positive proposition is 'not guaranteed' when X is an entry point rather than a safeguard (X1-ACT-07.n13 'no UI path that sends a negative amount was found'), and no guidance when the claim states the absence as fact while the uncertainty field calls the whole observation a negative finding (X1-ACT-20).
5. **Version-dependent truth** ('at this commit', controlled-language.md section 6 item 10) has no construct; 'IN the observed commit,' was used.
6. **WHILE versus IF for a named setting combined with a request property.** 'In both cases no hooks/events fire' (X2-PB-01) covers one case that is a property of the request (IF) and one that is a setting value (WHILE); the clause rules force two statements where the source has one sentence.
7. **Terminology rule gap: unlisted spelling of a term that clearly denotes the mention.** Section 7 has `alias` only for listed surfaces, and `subtype` / `related` only when 'no term denotes the mention'. A mention that the observation itself equates with a listed identifier ('the amount held for next month (`buffered`)', 'Money carried from last month (`from-last-month`)', 'allowed duration' = `OTP.Duration`) fits none. The sentence 'an unlisted paraphrase is ... `related` or `unmapped` plus a proposal' was followed: such mentions are `related`, which understates what the observation says and inflates the `related` count.
8. **R7.3 versus literals.** R7.3 forbids the bare overloaded word in `text` once a candidate is selected; controlled-language.md principle 5 says identifiers and field names are copied exactly. Where the bare word is a code literal or sits in a verbatim parenthesis (`carryover`, `hold`, `password`, `record`, 'no source budget is reduced') the literal was kept and the term note says so.
9. **R7.3 is costly for words like 'record' and 'password'.** See the count of changed texts above; every change makes the statement differ from its glossary-free version, which a diff between variants will show as a modification although the observation did not change.
10. **Glossary from a later version.** Several approved definitions describe a later state of the product than the observation. Section 7 decides `exact` by surface, status and context, not by comparing the definition, so these are `exact`/`alias` with the difference in the term note. Whether a definition mismatch should block `exact` is not stated in the rules.
11. For this file the definition differences are: `actual:envelope:ToBudget` and `actual:envelope:FromLastMonth` (glossary: 'selected hold'; observation: `buffered`); `actual:envelope:ManualHold` exists in the glossary only in contrast to an automatic hold that the observations of this commit do not know (X1-ACT-20: income categories have no menu); `actual:envelope:CoverOverbudgeted` (glossary: capped by the category's balance; observation: full -To Budget, no check); `actual:envelope:HoldForNextMonth` is `conflicting` in the glossary (docs versus code) while X1-ACT-07 reports only the code reading and is marked intended.
12. 'balance' and 'category balance' are surfaces of two terms (`actual:envelope:CategoryBalance`, `actual:tracking:CategoryBalance`). All uses here were resolved to envelope from the observation (identifier, envelope-only action, or WHILE clause); this is the 'two terms both matched' case that section 7 wants flagged.
13. terminology.md R5.3 excludes UI elements as a kind. About a third of the mentions in this file are UI elements (menus, modals, forms, dialogs, toggles); they are `unmapped` with kind `entity`, and the proposal table is long for that reason.

## Judgment calls

Across the file:
- intent=observed for 18 of 20 observations: `IS OBSERVED TO`; only X1-ACT-07 and X1-ACT-10 use MUST.
- 'In an envelope budget' and 'in envelope budgeting' are written as WHILE clauses (mode), with one concept for both phrases.
- `buffered`, 'held amount', 'amount held for next month', 'held-for-next-month amount', 'buffered amount' are one local concept (`actual/buffered`) because the observations tie each of them to the identifier `buffered`; 'a buffer value' (X1-ACT-08) and 'a hold' are separate concepts.
- 'To Budget amount' (the clickable figure) and 'To Budget' (the quantity) are separate concepts.
- X1-ACT-12: no table, because the observation says the menu conditions are independent.
- X1-ACT-20: absences written as observed facts with a STATUS flag, not as non-guarantees; the 'scope files do not exist' sentence is a SOURCE NOTE, which makes the observation partial.
- X1-ACT-07.n12 (a negative amount would reduce the hold) may contradict n2 (changes anything only if To Budget > 0) when To Budget <= 0; the observation does not address it and no conflicts-with relation was written.
- Uncertainty sentences that state behavior became statements with basis `uncertainty-default` (inferred / observed, or inferred / unclear under an intended observation); method notes ('X.tsx is not in the listed scope files') were dropped with reason.

### Per observation

- X1-ACT-01 (3 statements, full, 4 decisions): Formula kept whole (n1); the two parentheses that qualify sub-terms became WHERE bindings. 'In an envelope budget' written as WHILE (mode) following the guide's ACT-001 precedent; a judgment call against IN. The quotes around "To Budget" were removed in the text because the phrase is a domain term, not a literal.
- X1-ACT-02 (3 statements, full, 5 decisions): The observation does not say 'envelope budget' here, so no WHILE clause was added. The uncertainty sentence holds a behavior claim (only the first is_income group is used) written as n3, and a method caveat kept as uncertainty_notes.
- X1-ACT-03 (4 statements, full, 2 decisions): 'Hence' sentence split into consequences; the negative/overbudgeted part got its own statement (n4) because the uncertainty text gives it a weaker status (inferred).
- X1-ACT-04 (3 statements, full, 3 decisions): The sum with its skip condition is one formula (never split). 'The result (<= 0) is added into To Budget' and its 'i.e.' restatement were kept as two statements; a careful person could merge them. n2 repeats a term of the formula in X1-ACT-01 (not linked: the observation does not name X1-ACT-01).
- X1-ACT-05 (3 statements, full, 5 decisions): General formula plus 'if the flag is off, only the positive part is carried': written as formula with UNLESS (n1) and the exception outcome as n2 (exception-of), not as two IF branches, because the observation does not state the 'flag on' branch as a condition. 'in envelope budgeting' written as WHILE with filler words 'the budget uses'; treated as the same concept as 'envelope budget' (inflected form).
- X1-ACT-06 (6 statements, full, 4 decisions): Storage, mirror and default split (three checks). 'To Budget 0 and buffered 0' of the blank month kept in one statement (two values of one fixture month); could be two. `buffered` names a column, a cell and the quantity; one concept because the observation says the cell mirrors the column.
- X1-ACT-07 (13 statements, full, 14 decisions): intent=intended, so MUST. One trigger with many effects: read, guard, clamp, add, save, return; each a statement. The clamp (upper and lower bound) is one joint effect. 'Only if To Budget > 0 it changes anything' kept as ONLY IF with the vague object 'anything'. The three 'Consequently' claims are separate statements; 'one can never' / 'can never' flagged MODALITY. The uncertainty text gave a hypothetical ('would reduce') and a negative finding ('no UI path ... was found'), written as inferred OBSERVED and as non-guarantee. n12 may be in tension with n2 when To Budget <= 0; the observation does not discuss it.
- X1-ACT-08 (5 statements, full, 6 decisions): '(no check of ...)' is stated as a fact about the code, so IS OBSERVED NOT TO (n2). Update-or-insert is two branches with alternative-of. The uncertainty text ('There is no partial release: the only in-scope way ...') is one statement with CAN ... ONLY; '(see X1-ACT-07)' went to see_also, not a relation.
- X1-ACT-09 (6 statements, full, 4 decisions): Registration and wrapping split; the two dispatcher mappings split (different action types).
- X1-ACT-10 (6 statements, full, 6 decisions): 'requires an open budget file and a valid month' kept as one conjunction per method. 'otherwise' written as 'IF amount is not <= 0' so that the operator is not converted. 'then delegates' not written as an ordering statement; flagged IMPLIED.
- X1-ACT-11 (3 statements, full, 2 decisions): The returned field list is one statement (one response). Only the field names that the observation ties to a cell (incomeAvailable, forNextMonth, toBudget) were given concepts; the other field names are treated as literals.
- X1-ACT-12 (8 statements, full, 5 decisions): Not a table: the observation says the conditions are independent, so the cases are not mutually exclusive. One conditional per offered item. Conditions are comparisons, so IF (not WHILE). 'so e.g. ... shows three items' kept as an example of n6, not as a rule.
- X1-ACT-13 (7 statements, full, 3 decisions): 'Desktop budget summary:' is a heading used as the IN clause of every statement. Dispatch and close on reset split (two effects). 'move' and 'cover' are the observation's short names for menu items; kept as written.
- X1-ACT-14 (5 statements, full, 4 decisions): 'converted to an integer amount' kept inside the submit statement (parameter of the effect). 'the form closes in either case' written with EVEN IF. 'the server clamps (X1-ACT-07)' is a pointer to another observation: kept as uncertainty_notes and see_also, no statement.
- X1-ACT-15 (11 statements, full, 14 decisions): Each modal step is a statement. 'there' resolved to the modal `envelope-summary-to-budget-menu`. The uncertainty text holds a fact (internal state starts at 0), an open question (not read) and an absence (no undo notification); three statements with their own status. '(unlike transfer and cover in the same modal)' is a comparison carried in the span of n11 only.
- X1-ACT-16 (7 statements, full, 5 decisions): The heading ties the UI item 'Move to a category' to server action transfer-available; carried in the span of n1, not written as a statement. Clamp and add are two statements (add depends-on clamp). 'after submit' written as WHEN, not as an ordering statement.
- X1-ACT-17 (8 statements, full, 11 decisions): The budget change is a formula; the parenthesis '(a negative number, so the budget drops ...)' is a derived consequence with an implied condition (n2). The missing guard is stated in the claim as a fact but the uncertainty text says it is inferred: n4 has status stated/inferred. The heading ties the UI item to the server action; carried in span only.
- X1-ACT-18 (8 statements, full, 6 decisions): 'can act' / 'can be prepended' written with CAN (possibility). Cover-from-to-budget: amount (formula), effect, and no-op condition are three statements; the no-op statement needs a wider WHEN than its siblings ('a category', not 'an overspent category'). '(the money returns to To Budget by formula)' written as a statement, could be a rationale.
- X1-ACT-19 (8 statements, full, 9 decisions): 'only when' written as ONLY IF with a MODALITY flag. 'always offered' written with the invariant form (ALWAYS). The two labels are two branches (alternative-of), not a table. 'the flag' written as 'the rollover flag' (assumption).
- X1-ACT-20 (6 statements, partial, 7 decisions): Whole observation is inferred. 'at this commit' (truth depends on version, controlled-language §6 item 10) written as 'IN the observed commit,'; there is no keyword for it. The claim states absences as facts while the uncertainty text calls them a negative finding limited to the scope files: written as IS OBSERVED NOT TO with a STATUS ambiguity rather than as non-guarantee (judgment call). The sentence about scope files that do not exist is a SOURCE NOTE, which makes the observation partial. 'can only be started' written with CAN ... ONLY.
