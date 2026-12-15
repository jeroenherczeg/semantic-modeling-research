# D1_actual_after: normalizer notes

Input: `evaluations/evolution/extractions/D1_actual_after.jsonl` (16 observations, repo `actual`, ACT-E01 .. ACT-E17, no ACT-E12).
Only this file and the frozen rules were read for step 1; the glossary and `terminology.md` were opened after
`statements.jsonl`, `observations.jsonl` and `local_vocabulary.jsonl` of both of my inputs were written. Step 1 files were not
changed afterwards.

## Counts

| | |
|---|---|
| observations | 16 (all `full`, no residual, 1 dropped fragment) |
| statements | 50 (mean 3.1 per observation, min 1, max 7) |
| patterns | event 20, ubiquitous 12, conditional 7, formula 6, definition 2, invariant 2, ordering 1 |
| modalities | OBSERVED 41, OBSERVED NOT 5, DEFINITION 2, MUST 1, CAN 1 |
| status basis | inherited 47, uncertainty-default 2, stated 1 |
| confidence (step 1) | high 37, medium 13 |
| relations | depends-on 11, refines 10, alternative-of 5, consequence-of 5, conflicts-with 2 |
| statements with assumptions / ambiguities / `[[ ]]` | 19 / 13 / 2 |
| local concepts | 48 (169 term occurrences) |
| judgment calls (self-reported) | 70 (mean 4.4, max 13 on ACT-E05) |
| verbatim coverage | mean 99 %, min 97 % |

## Linter

Frozen `rules/lint.py`: **83 errors, 0 warnings, and none of them can be fixed in the output.** All 83 are of two kinds:

- 50 x `sid must be <obs_id>.n<k>`: the linter's `SID_RE` is `^([A-Z]+-\d+)\.n(\d+)$`; the observation ids of this
  file are `ACT-E01` etc. and the `E` does not match `\d+`.
- 33 x `relation target must be a sid or an observation id`: same cause (`OBS_RE` = `^[A-Z]+-\d+$`), for relations to
  sibling sids and to observation ids such as `ACT-E13`.

With a scratch copy of the linter in which only these two regular expressions accept an optional `E`
(`/tmp/claude-1000/s/129898598010/scratchpad/evonorm_n2/patched/lint_idfix.py`, two changed lines, nothing else),
the result is **0 errors, 0 warnings**. The rules files were not touched.

`statements_C.jsonl` cannot be linted with `lint.py` (it requires `<repo>/<slug>` concept ids). I checked mechanically
that every C surface occurs in the C text, every non-`new:` concept id exists in `glossary/discovery/actual.json`,
and pattern and modality of the changed text equal those of the step-1 text.

## Step 2 (glossary `discovery-v1`, actual.json sha256 `c62dc8e4...5e80`)

Mapping labels, term occurrences (distinct surface/concept pairs in brackets):

| exact | alias | subtype | related | ambiguous | unmapped |
|---|---|---|---|---|---|
| 94 (23) | 28 (13) | 2 (2) | 5 (5) | 10 (3) | 28 (13) |

28 distinct glossary terms used, 11 new ids. One statement text changed (ACT-E01.n1, original in `text_b`).
9 statements got an extra ambiguity from the mapping and went from confidence high to medium (`confidence_b` keeps the old value).

Text change: ACT-E01.n1. The observation resolves the overloaded "amount held for next month" itself ("the held amount is
the month's selected hold"), so by R7.3 the text now says `- the month's selected hold (cell buffered-selected)` and the
WHERE binding is gone.

### Proposals (terminology.md section 10)

| proposed id | kind | definition (from the observation only) | nearest terms and why rejected |
|---|---|---|---|
| `new:actual:envelope:ToBudgetMenu` | (UI element; no kind) | Desktop menu on To Budget offering "Hold for next month", "Reset next month's buffer", "Disable current auto hold" (ACT-E05, E06, E17, E11) | `budget:EntryPoint`: general notion |
| `new:actual:envelope:DesktopIncomeMenu` | (UI element) | Desktop menu from which auto hold is enabled / disabled on an income category (ACT-E15) | `budget:EntryPoint` |
| `new:actual:envelope:MobileIncomeBalanceMenu` | (UI element) | Mobile menu that sets or clears the flag and never resets the manual hold (ACT-E15) | `budget:EntryPoint` |
| `new:actual:envelope:HoldAmountStep` | (UI element) | Step opened by choosing "Hold for next month" (ACT-E05) | none |
| `new:actual:envelope:BudgetSummary` | (UI element) | Where the desktop client shows the 'for next month' figure (ACT-E11) | none |
| `new:actual:envelope:ForNextMonthFigure` | quantity | The 'for next month' figure shown and used by the desktop client; equals the selected hold (ACT-E11) | `api:ForNextMonth` is the API field (distinct_from SelectedHold); `envelope:SelectedHold` is the value, not the displayed figure |
| `new:actual:envelope:RequestedHoldAmount` | quantity | Amount requested from the hold action before clamping (ACT-E03) | none |
| `new:actual:envelope:ResetIncomeCarryover` | operation | `budget/reset-income-carryover`: clears the carryover (auto-hold) flag of every non-deleted income category for exactly one month; undoable (ACT-E16) | `envelope:DisableCurrentAutoHold` has the same effect but is named after one menu item; ACT-E05 says "Hold for next month" triggers the same handler. Question: alias or separate term (handler versus menu item)? |
| `new:actual:budget:CategoryType` | attribute | Type of a category, not checked by budget/set-carryover (ACT-E07) | `ExpenseCategory` / `IncomeCategory` are the values |
| `new:actual:api:PublicApi` | actor | The public API as reporting component (ACT-E10, E11) | `api:ApiCaller` is the caller. **Kind actor: needs a human decision.** |
| `new:actual:api:BudgetMonthSummary` | entity | The public API's summary of a budget month with field `forNextMonth` (ACT-E10) | none |

Alias proposal: `carryover field` for `actual:budget:CarryoverFlag` (ACT-E14 says the flag is that field); mapped `related` until decided.

### Must be flagged for a human (section 7)

- `ambiguous`: "amount held for next month" / "held amount" -> `envelope:Hold` (ACT-E06, ACT-E17); "auto hold" -> `envelope:AutoHold` (ACT-E04.n4, ACT-E15.n1-n5).
- `related`: "automatic amount" -> AutomaticHold; "carryover field" -> CarryoverFlag; "hold action" -> HoldForNextMonth; "manually held money" -> ManualHold; "undoable mutation" -> Undo (itself ambiguous).
- conflicting terms used: `envelope:HoldForNextMonth` (ACT-E03) and `budget:SetCarryover` (ACT-E07); in both the observation states the code reading (B), so no ambiguity entry was added (R7.2).
- unmapped actor: `new:actual:api:PublicApi`.

## Rule problems

1. **Linter id format.** `lint.py` cannot accept observation ids with a letter after the hyphen (`ACT-E01`). 83 unavoidable errors.
2. **No status basis for a behavior claim in `conflicts`.** ACT-E11: "so UI and API can now show different 'for next month' amounts"
   is a derived behavior claim in the `conflicts` field, not a source voice. `ambiguity.md` section 4 only has `uncertainty-default` for
   the `uncertainty` field; I used it by analogy (inferred / observed).
3. **Version-relative wording.** The observations compare with another commit ("no longer tied to", "still", "now", "again",
   "at the discovery SHA the item again requires To Budget > 0"). The language has no construct; `controlled-language.md` section 6 item 10
   only says "expected to need IN <version>". ACT-E05.n5 uses `IN the desktop To Budget menu at the discovery SHA,` with a SCOPE
   ambiguity; "it is no longer tied to To Budget > 0" is in `dropped` (present-state content carried by n1); "still", "now", "again" are not expressed.
4. **Reference to an observation that is not in the file.** ACT-E05 cites ACT-012; the linter rejects a relation to an id outside the
   source file, so it is only in `see_also`. `detail.corresponds_to` (ids of another study) was not used at all.
5. **Structural fact with intent=intended.** ACT-E14, sentence 2 ("the flag is the same per-month, per-category carryover field that
   means ..."). `MUST` would make an obligation of a data-model fact, `IS OBSERVED TO` needs a `LIMITATION:` entry that the
   observation does not support. Written as a `definition`, which sidesteps the modality rule.
6. **Restating another observation.** "although the hold action itself still does nothing when To Budget is not positive, ACT-E03" and
   "Because a manual hold of 0 means 'use the automatic hold' (ACT-E13)": no relation type means "same rule as"; `depends-on` was used.
7. **Quoted UI labels.** The guide says quoted literals are not terms, so "Hold for next month", "Reset next month's buffer" and
   "Disable current auto hold" are untagged, although all three are surfaces of glossary operations (`HoldForNextMonth`, `ResetHold`,
   `DisableCurrentAutoHold`). The mapping therefore misses the three most direct links of ACT-E05/E06/E17.
8. **Handler identifiers with a namespace prefix.** `budget/reset-hold`, `budget/set-carryover` are not listed aliases; the term names are
   "Reset hold", "Set carryover". Section 7 has no rule for an identifier that equals a name after dropping a prefix.
9. **One surface, one concept (step 1) versus overloaded words.** "carryover flag" is one local concept, while the glossary (R4.4) has three terms
   (raw field, rollover overspending, auto-hold flag). By rule order the name match gives `exact` on the raw field in all 13 occurrences,
   also where the observation is clearly about one meaning (ACT-E08 expense, ACT-E14/E15 income); the meaning is only in `note`.

## Judgment calls (main ones)

- ACT-E01: one formula with a WHERE binding; "amount held for next month" and "selected hold" kept as two local concepts.
- ACT-E03: 6 statements (two branches, several effects each); the clamp (upper and lower bound) kept together; trigger
  "the holdForNextMonth action is called" supplied (IMPLIED); "then returns true" not made an ordering statement.
- ACT-E04: all four statements stay `inferred` (observation status) although the uncertainty text suggests only the composition is derived
  (STATUS ambiguity on n1); the "Because ..." clause became a definition statement so that the consequence has a target.
- ACT-E05: n1 intent set to `unclear` (basis `stated`: "Whether ... was intended is not stated"); "whenever" written as leading IF with
  an ELSE ambiguity; conflict with ACT-E03 as relation + `source_conflict`; the claim about the discovery SHA as its own statement.
- ACT-E06 "only when" -> `ONLY IF` (MODALITY ambiguity); ACT-E17 "when" -> leading `IF`. The two menu conditions are therefore not symmetric.
- ACT-E08: "For an expense category" kept as plain wording in n1 and moved into the IF condition of the branch statements;
  "which reduces M+1's To Budget" as its own consequence statement with a REFERENT ambiguity.
- ACT-E09: "On the desktop envelope budget" as `IN` (screen), not `WHILE` (budget type); the slash between "Enable auto hold" / "Disable auto hold" kept in `[[ ]]`.
- ACT-E11: the parenthesis repeating the selection rule kept verbatim inside the formula (not split into branches); the restated
  ACT-E10 behavior only as `source_conflict` + relation, the derived "can show different amounts" as a CAN statement.
- ACT-E13: "otherwise" written as "is not non-zero" (not "is 0"); "replaces, and is never added to" split.
- ACT-E15: 7 statements; "the same way" kept in `[[ ]]`; no trigger added for the mobile menu; alternative-of n7 -> n1 is a loose fit.
- ACT-E16: action name as subject, no invented trigger.
- Vocabulary: the cells `buffered`, `buffered-selected`, `buffered-auto` give the concept ids of manual, selected and automatic hold;
  "auto-hold flag" and "carryover flag" share one local concept because ACT-E16 writes "carryover (auto-hold) flag";
  "amount already manually held", "automatic amount", "manually held money", "hold action", "'last month overspent'",
  "latest existing month", "UI", "API" were kept apart from their probable synonyms.
- Step 2: "amount already manually held" mapped `alias` (word-order variant of "manually held amount"); `reset-hold` / `set-carryover`
  mapped `exact` ignoring the `budget/` prefix; "balance" mapped to the envelope homonym because the observation speaks of To Budget;
  "API" given the same new id as "public API" (shortened form in the same sentence), although step 1 kept two local concepts.
