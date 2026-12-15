# Change normalization notes: repo `actual`, discovery set

Outputs: `statements_B.jsonl` (no glossary, written first), `statements_C.jsonl` (glossary `discovery-v1`, sha256 `c62dc8e4de6308993e57af39369bca09287b16828b76a91793c13734c6ff5e80`), this file. Every input line was normalized on its own; identical claims (4 pairs of change ids) get identical statements because they were produced by the same text, not by comparing changes.

## 1. Counts

| | |
|---|---|
| changes | 46 (add 26, modify 19, remove 1) |
| statement lines | 157 = 156 statements + 1 removal marker (`K143.a.ACT-022.n1`, `text: ""`, `removed: true`) |
| statements per change | mean 3.5, min 1, max 9 |
| patterns | event 73, ubiquitous 30, invariant 19, formula 16, state 9, conditional 6, ordering 2, definition 1 |
| modalities | MUST 124, MUST NOT 28, CAN 2, DEFINITION 1, MAY 1 |
| status | all `explicit` / `intended` (a change is a decided requirement); `status_basis` = `stated` on 4 statements ("The stated intent is that ..."), `inherited` elsewhere |
| confidence (B) | high 108, medium 48 |
| relations | 65 (refines 29, depends-on 21, consequence-of 6, exception-of 4, alternative-of 4, conflicts-with 1) |
| assumptions / ambiguities (B) | 82 / 84 |
| term mentions | B: 542 (147 distinct surfaces); C: 576 (the 542 B mentions, 2 owner mentions split off by the 3 surface substitutions, plus 32 number-phrase mentions linked to constants) |
| new concepts in B (not in `local_vocabulary.jsonl`) | 40; new surfaces attached to existing concepts: 20 |
| mechanical checks | pattern and modality computed with `rules/lint.py` (`classify`, `modality_of`, `check_text`): 0 errors, 0 warnings; every `source_spans` entry is an exact substring of `new_claim`; every term surface occurs in the text. `lint.py` itself could not be run on the files (see 4.1) |

## 2. Statements per change

| change_id | op | obs | statements | judgment calls (B) | note |
|---|---|---|---|---|---|
| K133.a.ACT-X04 | add | ACT-X04 | 3 | 7 |  |
| K127.a.ACT-N51 | add | ACT-N51 | 2 | 3 |  |
| K080.a.ACT-016 | modify | ACT-016 | 3 | 4 | The parenthesis that defined 'non-zero budget amount' is absent from the new claim: the definition statement (old ACT-016.n4) has no partner and is not in the new set. |
| K070.a.ACT-N55 | add | ACT-N55 | 1 | 2 |  |
| K100.a.ACT-028 | modify | ACT-028 | 4 | 6 | Old n1 'including hidden ones' is replaced by 'visible'; the old conflicts-with relation between set-zero and the sibling actions has no basis in the new claim. |
| K143.b.ACT-N04 | add | ACT-N04 | 2 | 4 |  |
| K154.a.ACT-N52 | add | ACT-N52 | 2 | 4 |  |
| K128.a.ACT-013 | modify | ACT-013 | 3 | 2 | Old n3 (auto hold cannot be enabled), n4 (non-guarantee from uncertainty) and n5 (UI path, from conflicts) have no text in the new claim and are not in the new set. |
| K038.a.ACT-X11 | add | ACT-X11 | 3 | 3 |  |
| K166.a.ACT-008 | modify | ACT-008 | 6 | 10 | Old ACT-008.n7 (docs voice, from the conflicts field) has no text in the new claim and is not in the new set. |
| K048.a.ACT-028 | modify | ACT-028 | 4 | 6 | Old n1 'including hidden ones' is replaced by 'visible'; the old conflicts-with relation between set-zero and the sibling actions has no basis in the new claim. |
| K166.b.ACT-008 | modify | ACT-008 | 7 | 11 | Old ACT-008.n7 (docs voice, from the conflicts field) has no text in the new claim and is not in the new set. |
| K092.a.ACT-016 | modify | ACT-016 | 4 | 4 |  |
| K092.b.ACT-025 | modify | ACT-025 | 8 | 6 | Old n8 and n9 (rounding order and half case, from the uncertainty field) have no text in the new claim; the half case is now stated in the claim itself (n6). |
| K100.b.ACT-X14 | add | ACT-X14 | 1 | 3 |  |
| K144.b.ACT-N03 | add | ACT-N03 | 4 | 3 |  |
| K058.b.ACT-N01 | add | ACT-N01 | 3 | 5 |  |
| K022.b.ACT-X06 | add | ACT-X06 | 2 | 4 |  |
| K020.b.ACT-008 | modify | ACT-008 | 5 | 9 | Old ACT-008.n7 (docs voice, from the conflicts field) has no text in the new claim and is not in the new set. The two invariant statements (held amount never negative, non-existent money) are absent from this claim and are not in the new set. |
| K080.b.ACT-016 | modify | ACT-016 | 3 | 4 | The parenthesis that defined 'non-zero budget amount' is absent from the new claim: the definition statement (old ACT-016.n4) has no partner and is not in the new set. |
| K048.b.ACT-X07 | add | ACT-X07 | 1 | 1 |  |
| K031.a.ACT-022 | modify | ACT-022 | 6 | 5 | Old ACT-022.n7 (open question from the uncertainty field) has no text in the new claim and is not in the new set. |
| K036.b.ACT-X13 | add | ACT-X13 | 3 | 10 | Scenario with literal numbers; kept literal, not generalized into a rule. |
| K058.a.ACT-016 | modify | ACT-016 | 3 | 4 | The parenthesis that defined 'non-zero budget amount' is absent from the new claim: the definition statement (old ACT-016.n4) has no partner and is not in the new set. |
| K031.b.ACT-X15 | add | ACT-X15 | 2 | 4 |  |
| K130.a.ACT-X12 | add | ACT-X12 | 2 | 3 |  |
| K003.a.ACT-N56 | add | ACT-N56 | 2 | 3 |  |
| K132.a.ACT-X03 | add | ACT-X03 | 1 | 4 |  |
| K068.a.ACT-X10 | add | ACT-X10 | 2 | 5 |  |
| K138.a.ACT-020 | modify | ACT-020 | 9 | 10 | Old n8 (explicit 0 covers the full overspending) is reversed by new n4/n5; old n9 (from the uncertainty field) has no text in the new claim. |
| K067.a.ACT-X09 | add | ACT-X09 | 2 | 3 |  |
| K091.b.ACT-X05 | add | ACT-X05 | 4 | 12 | Scenario with literal numbers; kept literal. Statement numbering: scenario statements are n2..n4. |
| K138.b.ACT-021 | modify | ACT-021 | 7 | 8 |  |
| K120.a.ACT-N54 | add | ACT-N54 | 2 | 2 |  |
| K091.a.ACT-008 | modify | ACT-008 | 6 | 11 | Old ACT-008.n7 (docs voice, from the conflicts field) has no text in the new claim and is not in the new set. |
| K036.a.ACT-008 | modify | ACT-008 | 6 | 11 | Old ACT-008.n7 (docs voice, from the conflicts field) has no text in the new claim and is not in the new set. |
| K042.a.ACT-X02 | add | ACT-X02 | 2 | 6 |  |
| K022.a.ACT-022 | modify | ACT-022 | 6 | 5 | Old ACT-022.n7 (open question from the uncertainty field) has no text in the new claim and is not in the new set. |
| K066.a.ACT-034 | modify | ACT-034 | 4 | 8 | Old n1 (nothing carries over by default) is replaced by two statements with opposite modality (positive balance carries, deficit does not). |
| K103.a.ACT-X01 | add | ACT-X01 | 3 | 5 |  |
| K020.a.ACT-N02 | add | ACT-N02 | 4 | 4 |  |
| K128.b.ACT-X08 | add | ACT-X08 | 2 | 4 |  |
| K144.a.ACT-027 | modify | ACT-027 | 2 | 2 | Old n2 (envelope: hidden categories count) and n3 (tracking: excluded) collapse into one statement with one outcome for both budget types. |
| K086.a.ACT-N53 | add | ACT-N53 | 3 | 4 |  |
| K066.b.ACT-X16 | add | ACT-X16 | 2 | 6 | Scenario with literal numbers (-50, +50); kept literal, not generalized. |
| K143.a.ACT-022 | remove | ACT-022 | 0 (removal marker) | 0 | All existing statements of ACT-022 are withdrawn. |

## 3. Term mentions by mapping label (C)

| label | mentions | share | distinct surface/term pairs |
|---|---|---|---|
| exact | 225 | 39.1 % | 33 |
| alias | 124 | 21.5 % | 35 |
| subtype | 23 | 4.0 % | 8 |
| related | 79 | 13.7 % | 34 |
| ambiguous | 17 | 3.0 % | 9 |
| unmapped | 108 | 18.8 % | 40 |
| total | 576 | 100 % | 159 |

exact + alias = 60.6 % of mentions. 17 `ambiguities` entries were added in C for the `ambiguous` mappings (mandatory), which lowered `confidence` from high to medium on 10 statements (`confidence_b` keeps the B value). `text` differs from `text_b` in 3 statements (see 4.2.3).

### 3.1 `related` mappings (all need human review, terminology.md section 7)

| surface | term | 
|---|---|
| integration | `actual:api:ApiCaller` |
| flag | `actual:budget:CarryoverFlag` |
| app's own interface | `actual:budget:Client` |
| 60 months after the current month | `actual:budget:MaxMonthsAfterCurrent` |
| 36 months after the current month | `actual:budget:MaxMonthsAfterCurrent` |
| 24 months after the current month | `actual:budget:MaxMonthsAfterCurrent` |
| 120 months after the current month | `actual:budget:MaxMonthsAfterCurrent` |
| AT LEAST 12 months after the current month | `actual:budget:MinMonthsAfterCurrent` |
| beyond 12 months after the current month | `actual:budget:MinMonthsAfterCurrent` |
| AT LEAST 18 months after the current month | `actual:budget:MinMonthsAfterCurrent` |
| beyond 18 months after the current month | `actual:budget:MinMonthsAfterCurrent` |
| minor unit | `actual:budget:MinorCurrencyUnit` |
| plus 3 months | `actual:budget:MonthsAfterLatestAllocation` |
| 2,251,799,813,685,247 minor currency units | `actual:budget:SafeAmountBound` |
| automatically keeping a month's income back for the following month | `actual:envelope:AutoHold` |
| cover the full overspending | `actual:envelope:CoverOverspending` |
| held for next month | `actual:envelope:Hold` |
| Money set aside for the following month | `actual:envelope:Hold` |
| amount set aside | `actual:envelope:Hold` |
| amount already held | `actual:envelope:Hold` |
| holding 1 for the following month | `actual:envelope:HoldForNextMonth` |
| hold action | `actual:envelope:HoldForNextMonth` |
| holding 250 for the following month | `actual:envelope:HoldForNextMonth` |
| overspent in the previous month | `actual:envelope:LastMonthOverspent` |
| resulting total hold | `actual:envelope:ManualHold` |
| lines | `actual:envelope:MovementNote` |
| appended line | `actual:envelope:MovementNote` |
| shortfall | `actual:envelope:Overspending` |
| money left to assign | `actual:envelope:ToBudget` |
| unassigned money | `actual:envelope:ToBudget` |
| left to budget | `actual:envelope:ToBudget` |
| income | `actual:envelope:TotalIncome` |
| the move | `actual:envelope:TransferCategory` |
| deficit | `actual:tracking:CategoryBalance` |

### 3.2 `ambiguous` mappings

| surface | term |
|---|---|
| live transactions | `actual:budget:LiveTransaction` |
| transfer action | `actual:budget:Transfer` |
| visible category | `actual:budget:VisibleCategory` |
| visible expense category | `actual:budget:VisibleCategory` |
| computed category balance | `actual:envelope:CategoryBalance` |
| balance | `actual:envelope:CategoryBalance` |
| hold | `actual:envelope:Hold` |
| held amount | `actual:envelope:Hold` |
| the hold | `actual:envelope:Hold` |

### 3.3 `subtype` mappings

| surface | broader term |
|---|---|
| first budget month | `actual:budget:BudgetMonth` |
| last budget month | `actual:budget:BudgetMonth` |
| last existing budget month | `actual:budget:BudgetMonth` |
| non-zero budget amount | `actual:budget:BudgetedAmount` |
| visible group | `actual:budget:CategoryGroup` |
| Set to 3-month average | `actual:budget:SetAverage` |
| linked transactions | `actual:budget:Transaction` |
| positive category balance | `actual:tracking:CategoryBalance` |

`first / last budget month` (subtype of `BudgetMonth`) occurs in ACT-016 and ACT-N54, so by section 7 it should probably become a term.

### 3.4 Mappings to a `conflicting` term

`holding for next month` -> `actual:envelope:HoldForNextMonth` (alias; status conflicting: docs set, code accumulates). No ambiguity entry was added because each ACT-008 claim states the behavior it requires (ADDED / REPLACES), which R7.2 allows. The `related` mentions `hold action` and `holding N for the following month` point to the same conflicting term and do not state the behavior: flagged here.

### 3.5 Proposals for `unmapped` concepts (terminology.md section 10)

| proposed_id | kind | surfaces | evidence | definition (from the claim / observation only) |
|---|---|---|---|---|
| `new:actual:api:ApiMonthField` | attribute | API month fields | ACT-N53 | The fields of a month returned by the API, from which the mobile month summary recomputes To Budget (ACT-N53). |
| `new:actual:api:IncomeAvailable` | attribute | incomeAvailable | ACT-N53 | API month field incomeAvailable (ACT-014, ACT-N53); the glossary notes it probably reports available funds but does not list it as an alias. |
| `new:actual:api:PublicApi` | entity | public API; the API | ACT-013, ACT-N53, ACT-X08 | The public API as an entry point (ACT-009, ACT-013). The glossary has the context 'api' and the term EntryPoint but no term for the public API itself. |
| `new:actual:budget:AbsoluteBudget` | quantity | absolute budget | ACT-025 | The absolute value of the budget that the average action sets (ACT-025 as modified). |
| `new:actual:budget:AccountTransfer` | operation | transfer between two on-budget accounts | ACT-X11 | A transfer of money between two on-budget accounts, recorded as a pair of linked transactions without a category (ACT-X11). Not one of the meanings of the glossary's 'Transfer'. |
| `new:actual:budget:App` | entity | the app | ACT-X12 | The application, which can be open (ACT-X12). |
| `new:actual:budget:ArchiveCategory` | operation | Archiving | ACT-N03 | Operation that archives a category and marks it as hidden (ACT-N03). |
| `new:actual:budget:ArchivedCategory` | state | archived category | ACT-N03 | A category that has been archived; archiving marks it hidden (ACT-N03). |
| `new:actual:budget:AverageMean` | quantity | mean | ACT-025 | The mean of a category's monthly activity over the averaging window (ACT-025). |
| `new:actual:budget:AverageWindow` | quantity | window | ACT-025 | The months over which the average is taken (ACT-025). |
| `new:actual:budget:BudgetMonthNotes` | entity | budget month's notes; existing notes | ACT-022, ACT-N04, ACT-X06, ACT-X15 | The notes of a budget month, to which money-moving actions append lines (ACT-022). |
| `new:actual:budget:BudgetScreen` | entity | budget screen | ACT-X12 | The screen that displays a budget month (ACT-X12). |
| `new:actual:budget:ComputedCell` | entity | computed budget cell | ACT-X09 | A computed budget cell whose value passes through the integer guard (ACT-026, ACT-X09). |
| `new:actual:budget:DateRollover` | event | rollover of the date | ACT-X12 | The calendar date passing into a new month (ACT-X12). Not the glossary's overloaded 'Rollover' (carry-over of money), which the qualifier 'of the date' excludes. |
| `new:actual:budget:Device` | entity | the device | ACT-N53 | The device on which the mobile month summary runs (ACT-N53). |
| `new:actual:budget:FirstMonthOfActivity` | quantity | first month of activity | ACT-025 | The month at which the averaging window of a category is cut off (ACT-025). |
| `new:actual:budget:GetBudgetBounds` | operation | get budget bounds | ACT-N54 | A call that returns the first and last existing budget month (ACT-N54). |
| `new:actual:budget:GroupAndMonthTotal` | quantity | group and month totals | ACT-027 | Totals per category group and per month (ACT-027). |
| `new:actual:budget:IntegerGuard` | entity | integer guard | ACT-X09 | The guard that throws when a computed cell is not an integer or lies outside the safe amount bound (ACT-026, ACT-X09). |
| `new:actual:budget:MobileMonthSummary` | entity | mobile month summary | ACT-N53 | The month summary of the mobile client, which recomputes To Budget on the device (ACT-N53). |
| `new:actual:budget:MonthPicker` | entity | month picker | ACT-N01 | UI control that lets the user jump forward a number of months from the current month (ACT-N01). |
| `new:actual:budget:MonthPickerMaxJump` | constant | AT MOST 60 months from the current month | ACT-N01 | How far forward the month picker lets the user jump: 60 months from the current month (ACT-N01). Equal to, but not the same constant as, MaxMonthsAfterCurrent. |
| `new:actual:budget:TargetMonth` | quantity | target month | ACT-025 | The month for which the average is set (ACT-025); the glossary explicitly leaves it unglossed. |
| `new:actual:budget:UserLanguage` | setting | user's language | ACT-022 | The language of the user, used to format the date in the note line (ACT-022). |
| `new:actual:budget:WallClockDate` | quantity | wall-clock current date | ACT-022 | The current date of the wall clock at the time of the action (ACT-022). |
| `new:actual:envelope:ActivityPanel` | entity | activity panel | ACT-N04 | The budget month's panel that lists the category transfers and cover actions of the month (ACT-N04). |
| `new:actual:envelope:AmountToCover` | quantity | amount to cover | ACT-020 | The amount a cover-overspending action is asked to cover: the given positive amount, else the full negative balance of the target (ACT-020). |
| `new:actual:envelope:CurrencyCode` | attribute | passed currency code | ACT-022 | The currency code passed to a money-moving action and used in the note line (ACT-022). |
| `new:actual:envelope:MinToBudgetForHold` | constant | AT LEAST 100 minor currency units | ACT-008 | Minimum To Budget at which holding for next month happens: 100 minor currency units (ACT-008 as modified). |
| `new:actual:envelope:MovedAmount` | quantity | moved amount | ACT-020 | The amount a cover-overspending action actually moves (ACT-020). |
| `new:actual:envelope:NonExistentMoney` | quantity | non-existent money | ACT-008 | Money that does not exist and therefore must not be held (ACT-008). |
| `new:actual:envelope:RealFunds` | quantity | real funds | ACT-X04 | Funds that actually exist and back money set aside (ACT-X04). |
| `new:actual:envelope:RequestedHoldAmount` | quantity | requested amount | ACT-008 | The amount passed to the hold action before clamping (ACT-008). |
| `new:actual:envelope:Source` | entity | source; source category | ACT-020, ACT-N52, ACT-N56 | Where a money move takes money from, here a category (ACT-N52, ACT-N56). |
| `new:actual:envelope:Target` | entity | target | ACT-020, ACT-N56 | The category that receives money in a cover or transfer (ACT-019, ACT-020, ACT-N56). Not actual:budget:TransferTarget, which is the receiver of a deleted category. |
| `new:actual:envelope:ToBudgetBreakdown` | entity | breakdown | ACT-N55 | The four-line breakdown shown when the To Budget amount is hovered (ACT-N55). |
| `new:actual:envelope:TransferDialog` | entity | transfer dialog | ACT-N56 | UI dialog in which the user picks the target of a transfer (ACT-N56). |

Unmapped concepts of kind setting / constant / state (must be flagged): `MinToBudgetForHold` (constant, 100 minor currency units), `MonthPickerMaxJump` (constant, 60 months), `ArchivedCategory` (state), `UserLanguage` (setting). Nearest terms rejected: `Target` is not `actual:budget:TransferTarget` (receiver of a deleted category); `AccountTransfer` and `DateRollover` are not meanings of the overloaded entries `Transfer` and `Rollover`; `MonthPickerMaxJump` equals `MaxMonthsAfterCurrent` in value only (section 8, two numbers that happen to be equal); `PublicApi` has a context but no term; `IncomeAvailable` is explicitly not an alias of `AvailableFunds` in the glossary notes.

## 4. Where the rules or the glossary did not fit

### 4.1 Rules for normalizing (FORMAT, controlled-language, atomicity, ambiguity, guide)

1. **`sid` and `obs_id` shapes.** `lint.py` accepts only `<OBS>.n<k>` sids and `[A-Z]+-\d+` observation ids. Change sids (`K166.a.ACT-008.n1`) and new observation ids (`ACT-X04`, `ACT-N51`) fail both, so the linter could not be run on the output; its text functions were imported and applied instead. Relations inside a change point to change sids.
2. **"Modify" is defined twice.** The guide's edit section keeps old sids, marks `supersedes` / `retired` and never renumbers; the task asks for the complete new statement set under new sids. I produced the complete set, numbered in reading order of the new claim, and recorded the old partner in the extra field `aligned_sid` where one exists (same leading clauses, subject and kind of effect). No `supersedes` hash, no retired lines.
3. **Old statements that came from `uncertainty` / `conflicts` cannot be carried.** A change gives only `new_claim`, and `source_spans` must be substrings of it. Statements of the old observation that were cut from `uncertainty` or `conflicts` (ACT-008.n7 docs voice; ACT-013.n4, n5; ACT-020.n8, n9; ACT-022.n7; ACT-025.n8, n9) therefore have no place in the new set, as do all `uncertainty_notes` / `source_conflict` side fields. Whether a modify withdraws them or leaves them standing is not decidable from the input; "replaces all existing statements" makes them disappear. This is a real loss for ACT-020 (old n8 said an explicit 0 covers everything; the change reverses it in the claim itself, so that one is covered) and for ACT-008 (the docs-versus-code conflict is silently gone).
4. **Intent flips from observed to intended.** ACT-008, ACT-013, ACT-020, ACT-022 and ACT-028 were `observed` / `unclear` in the accepted specification (`IS OBSERVED TO`). As decided requirements all their statements are now `MUST`, so every aligned statement differs from its old partner in the modal keyword even where the claim wording is unchanged. A text diff between old and new statements overstates the change.
5. **Change wording inside the claim.** "now a no-op", "no longer means", "no longer limited by", "now returns ... instead of a boolean" describe the difference to the old behavior, not a behavior. I wrote the resulting behavior ("MUST do nothing", "MUST NOT limit ...") and recorded the dropped word as an `IMPLIED` assumption. "instead of a boolean" was kept verbatim.
6. **A claim that contradicts itself (K166.b ACT-008).** The first sentence keeps "the action returns false", the second says the action "now returns the resulting total hold instead of a boolean". Both were written as stated (n2, n5), linked `conflicts-with`, with a `CONFLICT` / `SCOPE` ambiguity. `conflicts-with` is defined for disagreeing sources, not for one claim; nothing was repaired.
7. **Scenario claims (ACT-X13, ACT-X05, ACT-X16, ACT-X09, ACT-X01).** These are worked examples with literal numbers ("250 minor currency units left ... holding 250"). The rules send examples to the `examples` field of the rule they illustrate, but here the example is the whole claim. They were written as statements with the literal numbers in the `IF` / `WHILE` clause and not generalized. Such statements are true but narrow; comparing them with a general rule needs arithmetic the language does not carry (250 >= 100; -50 floored at zero).
8. **Presupposed behavior.** ACT-N04 ("the lines that those actions append"), ACT-X06 / ACT-X15 ("the two lines added to that month's notes"), ACT-028 ("like the copy-last-month and average bulk actions it skips ...") mention behavior of other rules as background. For N04 and X06 no statement was written for the presupposition (`IMPLIED` ambiguity); for ACT-028 the sibling clause was kept as a statement (n4) because the old cut had it, with a `STATUS` ambiguity. The two choices are not consistent with each other and another normalizer could go either way.
9. **A reason that is a rule (ACT-N01).** "because budget months never exist further than 60 months after the current month" is a rationale by form (`rationale` field, not a statement) and an invariant by content. Written as statement n3 with a `STATUS` ambiguity, and n2 `consequence-of` n3.
10. **"is allowed", "can", "may", "cannot".** ACT-008 (K020.b) "is allowed for any To Budget value" became `MAY`; "To Budget may therefore become negative" and "a single minor currency unit can be set aside" became `CAN`; "can never", "cannot pick", "can only be switched on", "cannot be held" became `MUST NEVER` / `MUST NOT`. Each has a `MODALITY` ambiguity. For a decided requirement the possibility / permission / obligation distinction of section 3 is thin: "can be set aside" is most likely an obligation to support the case.
11. **"between 0 and (...)" (K166.a).** The rules allow `BETWEEN` only with `INCLUSIVE` / `EXCLUSIVE`; the source words were kept in lower case with a `BOUNDARY` ambiguity.
12. **`AFTER` forces the `ordering` pattern.** "immediately after 'set budgets to zero' has run" and "immediately after a hold action completes" are time points of a condition or value, not an order of two events. Lower-case "after" was used there so that the statements stay `formula` / `conditional`; only ACT-N02.n1 (check after each hold action) and ACT-N56.n2 (filtered BEFORE any transfer action is sent) are `ordering`.
13. **Removal.** A removal has no text; the envelope requires `pattern` and `modality`. The marker line carries `unpatterned` / `NONE` as placeholders.
14. **No observation records / local vocabulary were requested.** Dropped words and new concepts are therefore recorded here and in `assumptions`, not in `observations.jsonl` / `local_vocabulary.jsonl`. New B concepts: `actual/absolute-budget`, `actual/activity`, `actual/activity-panel`, `actual/api-month-field`, `actual/app`, `actual/app-own-interface`, `actual/archived-category`, `actual/archiving`, `actual/automatically-keeping-income-back`, `actual/breakdown`, `actual/budget-screen`, `actual/computed-category-balance`, `actual/date-rollover`, `actual/device`, `actual/get-budget-bounds`, `actual/held-for-next-month`, `actual/hold-action`, `actual/holding-for-following-month`, `actual/income`, `actual/integration`, `actual/left-to-budget`, `actual/linked-transaction`, `actual/mobile-month-summary`, `actual/money-left-to-assign`, `actual/money-set-aside`, `actual/month-picker`, `actual/move`, `actual/note-line`, `actual/overspent-in-previous-month`, `actual/positive-category-balance`, `actual/real-fund`, `actual/set-to-3-month-average`, `actual/shortfall`, `actual/total-hold`, `actual/transfer-action`, `actual/transfer-between-on-budget-accounts`, `actual/transfer-dialog`, `actual/unassigned-money`, `actual/visible-expense-category`, `actual/visible-group`.

### 4.2 Glossary and terminology rules

1. **No label for "the glossary has this concept under another spelling".** Section 7 says an unlisted paraphrase is never `alias`; it must be `related` or `unmapped`. So `appended line` / `lines` (what `MovementNote` defines), `minor unit`, `left to budget`, `money left to assign`, `unassigned money`, `shortfall`, `the move`, `amount set aside`, `integration`, `app's own interface`, `flag` are all `related`, although `related` is defined as "nobody would substitute one for the other" and forbids tools from treating the statements as being about the same concept. Several added claims are worded in plain user language instead of the specification's terms (ACT-X02, ACT-X04, ACT-X05, ACT-X08, ACT-X10, ACT-X13), so the glossary link is weakest exactly where the change needs it: a statement about "money left to assign" cannot be mechanically related to statements about To Budget.
2. **Changes redefine glossary terms.** Several glossary definitions contain the very behavior a change alters: `BudgetMonthRange` ("at least 12 ... capped at 60"), `MinMonthsAfterCurrent` (12), `MaxMonthsAfterCurrent` (60), `SetZero` ("including hidden ones"), `HiddenCategory` ("in an envelope budget hidden categories still count in totals"), `SetBudgetCarryover` ("accepts only existing expense categories"), `HoldForNextMonth` (B: "only when To Budget > 0 ... ADD"), `MovementNote` ("'- Reassigned ...'"), `SetAverage` ("rounded mean"), `tracking:CategoryBalance` ("nothing carries over by default"), `CoverOverspending`. The mentions were still mapped `exact` / `alias` because the name matches and the change is about the same thing, but under section 9 each such change is a definition change (`rev` + 1) that makes every statement pinned to the term stale. A glossary whose definitions restate rules is not stable under rule changes.
3. **Text adjusted (R7.3) in 3 statements.** "the source's budget" / "the target's budget" use the bare overloaded word `budget` (`actual:budget:Budget`); the possessive and "raise / lower" select the budgeted amount, so the C text says "budgeted amount" (K138.a.ACT-020.n8, n9; K154.a.ACT-N52.n2). "the category's budget" is a listed alias and was left. No other text was changed.
4. **Constants have no surface.** `MinMonthsAfterCurrent`, `MaxMonthsAfterCurrent`, `MonthsAfterLatestAllocation`, `SafeAmountBound` are terms, but a statement mentions them only as a number phrase ("AT LEAST 12 months after the current month"). R7.4 says numbers are not linked; then a change of the cap from 60 to 120 touches no term at all. I linked the number phrases in C (32 mentions, `concept_b: null`): 22 with label `related` and the value in `note`, 10 `unmapped` for two proposed new constants (`MinToBudgetForHold`, `MonthPickerMaxJump`). `related` is the wrong label for "this phrase states the value of that constant"; no label fits. Without these 32 mentions the shares are: related 10.5 %, exact 41.4 %.
5. **Context cannot be chosen for `balance` and "category balance".** `balance` is an alias in both the envelope and the tracking context. ACT-021 (To Budget) and ACT-034 ("In a tracking budget") select one; ACT-N52 (transfer between categories) and ACT-X01 (computed category balance) do not, so they are `ambiguous` with the envelope term as most likely candidate.
6. **`non-deleted category` is listed as an alias of `DeletedCategory`**, i.e. the surface maps to the negation of what the statement says. Mapped `alias` as the rules require; a tool that reads the mapping as "is about deleted categories" is wrong.
7. **`visible`** is an `ambiguous` glossary term; the ACT-028 change makes it the scope of set-to-zero ("every non-deleted, visible category") and ACT-X14 adds "visible group", which the glossary lacks (subtype of `CategoryGroup`).
8. **Auto hold in plain words (ACT-X08).** "Automatically keeping a month's income back for the following month" was mapped `related` to the ambiguous entry `AutoHold`; an `ambiguous` label needs a surface match, which a paraphrase never has.
9. **Hold vocabulary.** `held amount`, `hold`, `the hold` are `ambiguous` (entry `Hold`); `amount already held`, `amount set aside`, `held for next month`, `resulting total hold` are `related` to `Hold` / `ManualHold`. Which hold a claim constrains is undecidable for ACT-X04, ACT-X13, ACT-X05, ACT-N02 and ACT-N55.

## 5. Judgment calls

| | |
|---|---|
| step 1 (B) | 240 = 82 assumptions + 84 ambiguities + 4 non-inherited statuses + 70 split / merge / clause / pattern choices that another careful normalizer could have made differently |
| step 2 (C) | 95 = 91 distinct surface-to-term decisions that are not `exact` / `alias` (related 34, unmapped 40, ambiguous 9, subtype 8) + 3 text substitutions + 1 decision to link number phrases to constants |
| total | 335 |

Largest sources of expected disagreement with another normalizer: (a) whether a modify carries statements from the old `uncertainty` / `conflicts` (4.1.3); (b) MAY / CAN / MUST for "is allowed", "can", "may" (4.1.10); (c) presupposed behavior as statement or not (4.1.8); (d) `related` versus `unmapped` versus `alias` for paraphrases (4.2.1); (e) linking constants (4.2.4).
