# Atomicity: when to split an observation, and how the pieces stay connected

Rule: **one independently verifiable behavioral rule per statement.** Atomicity is semantic, not grammatical.

## 1. The split test

Two parts of an observation become two statements when **both** answers are yes:

1. Could a tester write a pass/fail check for one part without checking the other?
2. Could one part change (in a later version) while the other stays true?

If either answer is no, the parts stay in one statement.

The linter gives a mechanical floor: a statement has exactly one modal keyword. Two effects that each need a modal are two statements.

## 2. Always split

| what | example (before → after) |
|---|---|
| **Different effects of the same trigger** (response, each side effect, each thing that is *not* done, log entry) | PB-002: "the endpoint still answers 200 with a freshly generated random otpId, creates no OTP and sends no email" → PB-002.n2 `... the endpoint MUST answer 200 with a freshly generated random otpId.` · n3 `... the endpoint MUST NOT create an OTP.` · n4 `... the endpoint MUST NOT send an email.` |
| **If / otherwise with two branches** | ACT-001: "the previous month's full balance if the previous month's rollover flag for that category is set, otherwise only the previous month's balance floored at zero" → n2 (`IF ... is set, ... MUST EQUAL the previous month's full balance.`) and n3 (`IF ... is not set, ... MUST EQUAL the previous month's balance floored at zero.`), linked `alternative-of` |
| **A rule and a consequence the observation derives from it** ("therefore", "hence", "so", "consequently") | PB-009: "The counter is keyed by the auth record, so attempts against different OTPs of the same record share it" → n3 and n4, n4 `consequence-of` n3 |
| **Clauses with different status** (explicit core, inferred or code-only clause; observed mechanics, stated intent) | ACT-008: mechanics (n1–n4, observed) and "The stated intent is that the held amount never goes negative" (n5, intended) |
| **A general property and the concrete means** | PB-002.n1 (must not reveal) and n2–n4 (what the endpoint does), linked `refines` |
| **An explicit order** ("first ... then", "before", "precedes", "only after") | ACT-011: n1 (reset), n2 (set flag), n3 (`... MUST reset ... BEFORE the System sets ...`) |
| **Each transition of a state machine** | IMM-007: "active->trashed (soft delete); active->deleted and trashed->deleted (force delete; ...); trashed->active (restore)" → n2..n6, one `transition` each, plus n1 for the set of values and n7 for the absent transition |
| **A default value** of a setting mentioned in passing | TMP-026: "(threshold default 0.9)" → n2 |
| **A different source voice** in `conflicts` (docs say X, code does Y) | ACT-011.n4 (docs: 12 months) versus n2 (code: until the latest existing month), linked `conflicts-with` |
| **An open question and the facts found while looking** | ACT-036: n1, n4, n5 (questions), n2, n3 (facts) |
| **A behavior claim hidden in `uncertainty`** | PB-004: "With exactly 9 non-expired existing OTPs the code creates a 10th" → n5 |

## 3. Never split

| what | why | example |
|---|---|---|
| **A formula** | The terms are not rules; splitting loses the arithmetic. Sign conventions and unnamed sub-terms stay as `WHERE` bindings. A sub-quantity gets its own `formula` statement only if the observation defines it separately (then link `depends-on`). | ACT-004.n1 keeps `available funds + last month's overspending + total budgeted - the selected hold for next month` whole; `Available funds` has its own formula n2. |
| **A decision table**: 3 or more mutually exclusive cases of one decision (same trigger, same kind of outcome) | Which cases exist, that they exclude each other, and which cells are empty is information that separate statements lose. | PB-024.n1 (three MFA failure cases, each with a message and an effect on the MFA record) · IMM-026.n1 |
| **A rule and its inseparable condition** (conjunction of conditions, a guard, an operator with its number and unit, a limit with its window and key) | None of the parts is verifiable alone. | PB-028.n2 `... MUST send an alert email ONLY IF the fingerprint is new for the record AND the record already has AT LEAST one stored origin AND the record has an email.` |
| **An effect and its parameters** (status code with body, an error with its type, cause and message, a state change with the fields that express it) | One observable. | TMP-015.n1 `... a retryable ResourceExhausted error (cause BUSY_WORKFLOW, "workflow operation can not be applied because workflow is closing")` · IMM-002.n1 `status "deleted" (deletedAt = now)` |
| **A list of triggers or subjects with one identical outcome** | It is one rule quantified over the list. Split only if status or outcome differs for a member. | PB-018.n1 `WHEN a credential check (password, OTP, OAuth2) succeeds OR auth-refresh is called OR impersonate is called, ...` |
| **A joint effect whose point is that the parts happen together** (debit and credit of a transfer, clamp to a lower and an upper bound) | The rule is the conjunction. | ACT-008.n3 clamp `AT MOST ... and AT LEAST ...` |
| **An example, a rationale, a method note** | Not rules. They go to `examples`, `rationale`, `uncertainty_notes` or `dropped`. | PB-018.n3 `examples` |

Two branches only (if / otherwise) are **not** a table: write two statements with `alternative-of`.
A state machine is **not** kept as one statement: transitions have different triggers, each is verifiable alone, and each usually
re-states a rule that another observation also gives (which is where contradictions can be found).
If the observation claims the list is complete, add one statement for that claim; if it does not (IMM-007 "Observed transitions"), add none.

## 4. Relations between statements

A small closed set. Write the relation on the **later / more specific / dependent** statement, pointing to the earlier / general / base one.
`to` is a sid, or an observation id when the observation itself refers to another observation (`see TMP-029`).

| type | meaning | test | pilot count |
|---|---|---|---|
| `exception-of` | Under its condition this statement overrides the target. | The target has `UNLESS <the same condition>`, or would be false without this statement. | 3 |
| `refines` | Narrows the target or gives its concrete means, value, boundary case or mechanism. Both are true together. | Removing this statement leaves the target true but less precise. | 26 |
| `depends-on` | Uses a quantity, term, state or step that the target defines. | This statement cannot be evaluated without the target. | 21 |
| `alternative-of` | Mutually exclusive branch of the same decision (symmetric; written once, on the later statement). | Exactly one of the two applies in any situation covered. | 5 |
| `part-of` | A step or element of a whole stated by the target (a cascade, a chain of jobs, a set of states). | The target names the whole. | 11 |
| `consequence-of` | The observation derives this statement from the target ("so", "hence", "therefore"). | A derivation word is in the source span. | 22 |
| `conflicts-with` | The two statements cannot both hold as written, or the observation says the sources disagree (symmetric; written once). | Comes from the `conflicts` field or an explicit "contradicts / but / versus". | 10 |

Not relation types: "see also" (goes to `see_also` on the observation record), temporal order (that is an `ordering` statement), "same as" (a vocabulary question; flag `SYNONYM`).
If none of the seven fits, write no relation and say so in the record's `notes`.

## 5. Exceptions

- The exception only switches the rule off ("the cap is skipped in dev mode"): append `, UNLESS <condition>` to **every** sibling the exception covers. No separate statement.
  PB-004.n1 `..., request-otp MUST NOT create a new OTP, UNLESS the app runs in dev mode.`
- The exception has its own outcome: the general statement still gets `UNLESS <condition>`, and the outcome is a separate statement with `exception-of`.
  TMP-001.n4 `... MUST discard the speculative Workflow Task that carried the rejected Update, UNLESS the speculative Workflow Task was converted to a normal one.`
  and n5 `IF the Workflow (worker) rejects an Update AND the speculative Workflow Task was converted to a normal one, the Workflow Task events MUST remain in history.` (`exception-of` n1, n4).
- The exception lives in another observation ("Exception: see TMP-029"): write the `UNLESS` with the condition as far as this observation states it, and a relation to the observation id.
- A general statement without `UNLESS` that has a known exception is an error: read alone, it is false.

## 6. Shared context

Each statement is read alone, so siblings **repeat** what they share:

1. the `IN`, `WHILE`, `WHEN` and `IF` clauses, in identical words (copy them; do not rephrase between siblings);
2. the subject, as a noun, never a pronoun;
3. the `UNLESS` clause;
4. the name of a quantity or thing introduced by a sibling (`the moved amount`, `the clamped requested amount`), plus `depends-on`.

A label that the observation gives to the rule ("Per-record OTP issuance cap:") is a heading: it goes to `dropped`, unless a later clause
uses the label as a noun ("the cap is skipped"); then either replace the label by the condition it stands for, or add one `definition` statement.

Cost seen in the pilot: the shared prefix is typically 8 to 20 words and is repeated 3 to 9 times per observation.
This is accepted; it is what makes each statement checkable and comparable alone.

## 7. Order and numbering

`sid` numbers follow reading order of the `claim`; statements derived from `uncertainty` follow, then those derived from `conflicts`.
A definition or default that the observation gives in a parenthesis is numbered where the parenthesis stands.
