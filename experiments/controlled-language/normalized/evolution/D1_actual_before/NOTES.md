# NOTES — D1_actual_before (project actual, one commit)

Input: `evaluations/evolution/extractions/D1_actual_before.jsonl` (11 observations, ACT-E01 .. ACT-E11).
Files here: `statements.jsonl`, `observations.jsonl`, `local_vocabulary.jsonl` (step 1, no glossary),
`statements_C.jsonl`, `proposals.jsonl` (step 2, glossary `discovery-v1`, actual.json sha256 `c62dc8e4…5e80`).

## Counts

| | |
|---|---|
| observations | 11 (all `full`) |
| statements | 27 (1 to 6 per observation, mean 2.45) |
| patterns | conditional 10, event 8, ubiquitous 5, formula 4 |
| modalities | OBSERVED 24, OBSERVED NOT 3 (every observation has intent = observed, so no MUST) |
| status | explicit 24, inferred 3; all `inherited` |
| relations | refines 6, alternative-of 3, consequence-of 3, depends-on 3 |
| statements with assumptions / ambiguities | 17 / 9 |
| confidence (step 1) | high 12, medium 15 |
| local concepts | 37, term occurrences 87 |
| self-reported judgment calls | 48 (mean 4.4, max 14 on ACT-E03) |
| verbatim coverage | mean 99 %, min 97 % |

## Linter result

- Frozen `rules/lint.py`: **42 errors, 0 warnings**. All 42 are of two kinds and have one cause:
  27 × `sid must be <obs_id>.n<k>` and 15 × `relation target must be a sid or an observation id`.
  The linter's `SID_RE` / `OBS_RE` require `[A-Z]+-\d+`; the ids of this input are `ACT-E01` (a letter after
  the hyphen). The ids come from the input and cannot be changed, and the linter is frozen, so these errors
  cannot be fixed by the normalizer.
- A side effect: because `SID_RE` does not match, the linter silently skips the sid-numbering check and the
  check that relation targets exist.
- With the two id regexes widened in a scratch wrapper (linter otherwise unchanged, not saved in the repo):
  **0 errors, 0 warnings**.

## Step 2 mapping (statements_C.jsonl)

87 term occurrences: **exact 40, alias 21, subtype 3, related 6, ambiguous 3, unmapped 14** (7 new ids).
24 distinct glossary terms used. No statement text had to change (`text_b` absent everywhere).
9 terminology entries were added to `ambiguities` (prefix `SYNONYM: [terminology]`), and confidence went
from high to medium on the statements that got an `ambiguous` or `related` mapping (high 11, medium 16).

Unmapped (proposal records in `proposals.jsonl`):
`new:actual:envelope:RequestedHoldAmount`, `new:actual:envelope:ToBudgetMenu`, `new:actual:envelope:HoldAmountStep`,
`new:actual:envelope:ForNextMonthFigure`, `new:actual:budget:CategoryType`, `new:actual:budget:BudgetSummary`,
`new:actual:api:BudgetMonthSummary`. None is of kind setting / constant / state / actor / permission.

Alias proposals (mapped `related` because the spelling is not listed, although the term clearly denotes the mention):
`budget/reset-hold` -> `actual:envelope:ResetHold`; `budget/set-carryover` -> `actual:budget:SetCarryover`.

Rows that need a human (terminology.md section 7):

| mention | mapping | why |
|---|---|---|
| `amount held for next month` (ACT-E01, ACT-E06), `previously held amount` (ACT-E04) | ambiguous -> `actual:envelope:Hold` | In the glossary the operand of To Budget is `SelectedHold`; ACT-E01 binds it to the manually held amount (`ManualHold`). The two are `distinct_from` each other. Not resolved. |
| `budget/reset-hold`, `budget/set-carryover` | related | unlisted handler identifiers |
| `SetCarryover`, `HoldForNextMonth` | alias / related to a `conflicting` term | the observations describe reading B (code); no CONFLICT entry added (R7.2) |
| `balance` (ACT-E08) | alias -> `actual:envelope:CategoryBalance` | the surface is also an alias of `actual:tracking:CategoryBalance`; envelope chosen because the observation ties the rule to To Budget |

Glossary definitions that do not match what this commit's observations say (mapped by name, R9.6 noted in the term `note`):

- `actual:envelope:ToBudget`: glossary subtracts the *selected hold*; ACT-E01 subtracts the amount held for next month = the *manually held amount*.
- `actual:envelope:FromLastMonth`: glossary adds the previous month's *selected hold*; ACT-E02 adds the previous month's *manually held amount*.
- `actual:envelope:HoldForNextMonth` notes say the UI menu item also clears auto-hold flags; ACT-E05 says choosing it "has no other effect".
- Step 1 kept `last month's overspending` (ACT-E01) and `last month overspent` (ACT-E08) as two concepts with a SYNONYM question; the glossary has one term (`LastMonthOverspent`, name and alias), so both map to it.

## Rule problems

1. **Linter id format** (above): observation ids with a letter prefix in the number are rejected.
2. **WHERE binding versus own statement** (ACT-E01). atomicity §3 says a sub-term without a rule of its own stays a
   `WHERE` binding. Here the binding ("the held amount is the month's manually held amount") is the one operand
   whose meaning is most likely to differ between versions; kept as a binding it makes the whole formula statement
   change when only the binding changes. The rule gives no test for "has a rule of its own".
3. **"afterwards"** (ACT-E04). The mapping table sends "afterwards" to `EVENTUALLY`. Here it is a post-state of a
   synchronous action. Written as `WHEN the hold has been reset`; there is no construct for a postcondition.
4. **"unconditionally"** has no keyword (not ALWAYS over time, not EVEN IF with a condition). Kept lower case.
5. **"only when" / "whenever" / "the same condition as"** (ACT-E05, ACT-E06): ONLY IF, leading IF and an implied
   condition land in three different shapes for what the observation presents as the same kind of menu rule.
6. **Quoted literals are not terms** (guide step 9.8), so menu item names ("Hold for next month", "Reset next
   month's buffer") carry no term, while the glossary lists `Reset next month's buffer` as an alias of `ResetHold`
   and `next month's buffer` as an alias of `ManualHold`. The term detector first also linked the word `category`
   inside the literal "Move to a category" (ACT-E05.n2); that term was removed from `statements.jsonl` after step 2
   had started. The reason is guide step 9.8, not the glossary, but the correction was made late and is reported here.
7. **`detail` and `hard_to_model` are outside the normalized fields.** `detail.depends_on` (cross-observation
   dependencies) and `detail.formula` exist only there; relations to other observations were written only where the
   claim or uncertainty names the observation (ACT-E04 -> ACT-E01).
8. **No mapping label for "the term denotes this mention but the spelling is unlisted"**: terminology.md section 7
   forces `related` (or `unmapped`), which understates the match and triggers a human flag.
9. **Concept id for a handler path**: `actual/budget/set-carryover` uses `/` inside the slug; the linter's
   `CONCEPT_RE` allows it, the guide does not mention it.

## Judgment calls (the ones another normalizer could decide differently)

- ACT-E01: one formula with WHERE, not two statements.
- ACT-E02: "not clamped at zero" as `IS OBSERVED NOT TO` (absence stated as a fact of the code).
- ACT-E03: six statements; leading `IF ... is strictly positive` on n4–n6 rests on an IMPLIED assumption (the claim's
  second sentence does not repeat the condition); clamp kept as one statement; "(floored at 0)" kept verbatim with a
  BOUNDARY question; subject is the action; "then returns true" not made an ordering statement.
- ACT-E04: status kept inferred for all three statements, with a STATUS question on n1 (the uncertainty text
  attributes the inference only to the consequence).
- ACT-E05: the parenthesis about "Move to a category" became a statement (n2, medium confidence).
- ACT-E08: flag-off sentence split in three; "which reduces" treated as `consequence-of`; destination month M+1
  added to n2/n3 as an IMPLIED assumption; "For an expense category" put in the subject, not in `IN`.
- ACT-E09: `IN the desktop envelope budget` (screen) rather than `WHILE` (mode).
- ACT-E10: "reports X as the value of Y" written as a formula.
- ACT-E11: one statement for a figure used in two places.
- Vocabulary: `manually held amount`, `stored manual hold`, `stored manual hold cell` share `actual/buffered`
  (identifier given); `manual hold`, `amount already manually held`, `hold` kept apart ("possibly the same").
- Step 2: `amount already manually held` labelled `alias` (word-order variant); `public API` and `desktop client`
  labelled `subtype`; `desktop To Budget menu` and `To Budget menu` given one new id because ACT-E11 names the desktop client.
