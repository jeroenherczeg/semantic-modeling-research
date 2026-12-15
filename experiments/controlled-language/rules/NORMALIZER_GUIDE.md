# Normalizer guide (variant without glossary)

You turn one observation into atomic statements in the controlled language. You need only:
`FORMAT.md` (envelope and hard rules), `controlled-language.md` (syntax), `atomicity.md` (splitting, relations),
`ambiguity.md` (flags, status, forbidden transformations), and this guide. You do not need to know the product.

Golden rule: **the observation is the only source of meaning.** You change form. If you are unsure whether you are changing meaning, record it (`assumptions`, `ambiguities`) or do not normalize it (`residual`, `UNPATTERNED:`).

## Outputs

| file | content |
|---|---|
| `statements.jsonl` | one statement per line, FORMAT.md §1, plus the extra fields below |
| `observations.jsonl` | one record per observation, FORMAT.md §2 |
| `local_vocabulary.jsonl` | one line per concept: `{"concept", "repo", "kind", "definition", "surfaces": [...]}` |

Extra statement fields used by these rules (all optional except `status_basis`):

| field | content |
|---|---|
| `status_basis` | `inherited` / `stated` / `uncertainty-default` / `voice` / `unknown-obs-fact` (`ambiguity.md` §4) |
| `source_voice` | which source says it, when `status_basis = voice` (`docs`, `test`, `test title`, `code comment`, ...) |
| `uncertainty_notes` | verbatim sentences of the observation's `uncertainty` that qualify this statement |
| `source_conflict` | verbatim text of `conflicts` that concerns this statement |
| `rationale` | verbatim "because / so that" text |
| `examples` | verbatim examples, fixtures, scenarios |

Extra record fields: `see_also` (observation ids mentioned without a relation), `decisions_breakdown`.

Check your work with:

```
.venv/bin/python experiments/controlled-language/rules/lint.py statements.jsonl observations.jsonl \
    observations/_combined/discovery.jsonl --vocab local_vocabulary.jsonl [--subset]
```

Zero errors is required. Read every warning.

## Procedure for one observation

**Step 1. Read `claim`, `uncertainty`, `conflicts`, `epistemic`, `intent`.** Do not read the evidence quotes as a source of behavior. `detail` may be used to supply a `source_spans` string or to understand the claim; behavior that appears only in `detail` is not normalized in this stage (set `detail_normalized: false` and mention what was left in `notes`).

**Step 2. Mark the sentences.** Go through the three text fields sentence by sentence and give each part one destination:

| the part is | destination |
|---|---|
| a behavior (something the system or an actor does, a value, a limit, a state change) | statement |
| a definition of a word used by a behavior | `definition` statement |
| an open question | `UNKNOWN:` statement |
| what a named source says, differing from the claim | statement with `source_voice` |
| about tests, docs, naming, coverage | `SOURCE NOTE:` statement |
| a reason | `rationale` of the statement it explains |
| an example or scenario | `examples` of the statement it illustrates |
| a caveat about a behavior | `uncertainty_notes` of that statement |
| a heading that names the rule, or a note on what the researcher read | `dropped` with a reason |
| behavior that you cannot write without deciding something | `UNPATTERNED:` statement, or `residual` |

**Step 3. Split** behaviors with the test of `atomicity.md` §1 and the always / never lists (§2, §3). Count the splits and merges that were not obvious; you report them later.

**Step 4. Write each statement.**
1. Find the shared context: interface (`IN`), named mode or setting (`WHILE`), trigger (`WHEN`), predicate (`IF`). Write it once and copy it to every sibling.
2. Choose the subject: the component the observation names, else `the System`.
3. Choose the modal keyword from the statement's `intent` and the source wording (`controlled-language.md` §3, `ambiguity.md` §3).
4. Write the predicate in the observation's words. Replace every pronoun by its noun. Copy literals, numbers and operators exactly.
5. Use a special main-clause form if the content is a formula, table, transition, definition, order, authorization, non-guarantee or invariant (`controlled-language.md` §4.2).
6. Add `UNLESS` for exceptions (`atomicity.md` §5).
7. If a phrase cannot be made unambiguous, keep it in `[[ ]]`.

**Step 5. `source_spans`.** Copy, for each statement, the shortest exact substring(s) of the observation that carry it, including the words that justify a status or a relation ("so", "inferred", "untested"). Several statements may share a span.

**Step 6. Status.** Start with the observation's `epistemic` and `intent`; change them only through a `status_basis` of `ambiguity.md` §4. Then check the modal keyword again (MUST needs `intended`).

**Step 7. Relations** (`atomicity.md` §4): alternative branches, consequences, exceptions, dependencies on a sibling's quantity, parts of a chain, conflicts. Cross-observation ids only when the observation names the other observation.

**Step 8. Flags.** Walk the code list of `ambiguity.md` §1 once per statement. Set `confidence`.

**Step 9. Terms.** For each domain noun phrase in the statement text (actor, entity, state, setting, event, quantity) add `{"surface", "concept"}`:

1. `surface` = the words exactly as they stand in the statement.
2. Concept id = `<repo>/<slug>`.
3. If the observation gives a code identifier for exactly this thing (setting key, field, job, event, hook, error name), the slug is that identifier, lowercased: `immich/trash.days`, `immich/assetdeletecheck`, `temporal/maxtotalupdates`.
4. A value of a state or status field: `<field>=<value>`, lowercased; if the field has no name in the observation use `state`: `immich/status=trashed`, `temporal/state=sent`.
5. Otherwise: the noun phrase as written, minus articles, quantifiers, instance qualifiers (`this, previous, next, last, current, first, new, existing, full, another`) and possessive owners (`the record's`, `this month's`); head noun in the singular; lowercase; words joined with `-`. `the existing manual hold` → `manual-hold`; `OTPs` → `otp`; `the amount to cover` → `amount-to-cover`. Also drop a trailing prepositional phrase that only says from where or for when (`the amount carried in from the previous month` → `amount-carried-in`; `the selected hold for next month` → `selected-hold`). Keep a qualifier, owner or tail when what remains is not a noun phrase (`amount coming from last month` → `amount-coming-from-last-month`), or when the observation uses the qualified phrase as the name of a distinct thing (`last month's overspending` → `last-month-overspending`; `negative balance` → `negative-balance`; `superuser token` → `superuser-token`).
6. Same concept, same id, everywhere in your output for that repo. One surface maps to one concept per repo (linter-enforced).
7. **Do not merge.** Two different phrases get the same concept only if the observation equates them, or one is the plural / inflected form of the other, or one is a shortened form used for the same thing **in the same observation** (`the hard-coded check` / `the check`). A different qualifier is a different concept until someone says otherwise (`auth record` / `authenticating record`; `client` / `caller` / `API caller`). Otherwise give two ids, and say in the vocabulary definition "possibly the same as ...". Flag `SYNONYM` on the statement where it matters.
8. Not terms: `the System`, quoted literals, numbers, HTTP codes, endpoint paths, and generic words without a domain qualifier (`request`, `response`, `error`, `value`, `amount`, `list`).
9. `local_vocabulary.jsonl`: definition in one sentence, using only what the observations say, naming the observation it came from; `kind` is one of actor / entity / state / setting / event / quantity.

**Step 10. Observation record.**
- `normalizable`: `full` = every behavior is in a patterned statement and `residual` is empty; `partial` = some content is in `residual`, in an `UNPATTERNED:` statement, or the core of the observation is an open question; `none` = no patterned behavioral statement (only source notes, questions or residual).
- `residual`, `dropped` (`{"text", "reason"}`): verbatim.
- `decisions`: the number of judgment calls: every entry in `assumptions` and `ambiguities`, every status that is not `inherited`, every `residual` / `dropped` item, plus every split, merge or WHILE-versus-IF choice that another careful person could have made differently.
- `notes`: what was awkward, what you were unsure of. Disagreement with the rules is data: write it down.

**Step 11. Lint.** Fix errors. For each warning decide and note.

## Worked examples

All four are taken unchanged from the pilot output.

### Example 1: a formula with a two-branch sub-definition (ACT-001)

Observation (fields used):

```json
{
 "id": "ACT-001",
 "repo": "actual",
 "epistemic": "explicit",
 "intent": "intended",
 "claim": "In an envelope budget, an expense category's balance for a month (cell `leftover-<cat>`) is budgeted + spent + the amount carried in from the previous month, where 'spent' is the signed sum of the category's transactions (spending is negative). The carried-in amount is the previous month's full balance if the previous month's rollover flag for that category is set, otherwise only the previous month's balance floored at zero. Money left over in a category therefore rolls into the same category next month.",
 "uncertainty": "",
 "conflicts": ""
}
```

How it was cut:
- Sentence 1 is one formula. It is not split; `'spent' is ...` is a `WHERE` binding because the observation gives no separate rule for it (n1).
- Sentence 2 defines the carried-in amount with if / otherwise: two branches, so two `formula` statements with `alternative-of` (n2, n3). n1 `depends-on` both.
- Sentence 3 starts with "therefore": a consequence, its own statement with `consequence-of` (n4).
- "In an envelope budget" is a named mode, so `WHILE`, copied to all four statements.
- "that category" (pronoun-like) is replaced by "an expense category". "the carried-in amount" and "the amount carried in from the previous month" are equated by the observation itself: an assumption, one concept.
- "floored at zero" is not rewritten as `max(0, ...)`; the reading is recorded as a `BOUNDARY` ambiguity.
- intent = intended, so `MUST EQUAL`.

Statements (`statements.jsonl`, one object per line):

```json
{"sid": "ACT-001.n1", "obs_id": "ACT-001", "repo": "actual", "text": "WHILE the budget is an envelope budget, an expense category's balance for a month (cell `leftover-<cat>`) MUST EQUAL budgeted + spent + the amount carried in from the previous month, WHERE spent = the signed sum of the category's transactions (spending is negative).", "pattern": "formula", "modality": "MUST", "source_spans": ["In an envelope budget, an expense category's balance for a month (cell `leftover-<cat>`) is budgeted + spent + the amount carried in from the previous month, where 'spent' is the signed sum of the category's transactions (spending is negative)."], "epistemic": "explicit", "intent": "intended", "status_basis": "inherited", "relations": [{"type": "depends-on", "to": "ACT-001.n2", "note": "carried-in amount"}, {"type": "depends-on", "to": "ACT-001.n3", "note": "carried-in amount"}], "terms": [{"surface": "amount carried in from the previous month", "concept": "actual/amount-carried-in"}, {"surface": "expense category", "concept": "actual/expense-category"}, {"surface": "envelope budget", "concept": "actual/envelope-budget"}, {"surface": "transactions", "concept": "actual/transaction"}, {"surface": "category", "concept": "actual/category"}, {"surface": "budgeted", "concept": "actual/budgeted"}, {"surface": "balance", "concept": "actual/balance"}, {"surface": "spent", "concept": "actual/spent"}], "assumptions": [], "ambiguities": [], "confidence": "high"}
{"sid": "ACT-001.n2", "obs_id": "ACT-001", "repo": "actual", "text": "WHILE the budget is an envelope budget, IF the previous month's rollover flag for an expense category is set, the amount carried in from the previous month MUST EQUAL the previous month's full balance.", "pattern": "formula", "modality": "MUST", "source_spans": ["The carried-in amount is the previous month's full balance if the previous month's rollover flag for that category is set"], "epistemic": "explicit", "intent": "intended", "status_basis": "inherited", "relations": [], "terms": [{"surface": "amount carried in from the previous month", "concept": "actual/amount-carried-in"}, {"surface": "expense category", "concept": "actual/expense-category"}, {"surface": "envelope budget", "concept": "actual/envelope-budget"}, {"surface": "rollover flag", "concept": "actual/rollover-flag"}, {"surface": "full balance", "concept": "actual/balance"}], "assumptions": ["SYNONYM: 'the carried-in amount' is the same quantity as 'the amount carried in from the previous month' (the observation uses both in consecutive sentences)"], "ambiguities": [], "confidence": "high"}
{"sid": "ACT-001.n3", "obs_id": "ACT-001", "repo": "actual", "text": "WHILE the budget is an envelope budget, IF the previous month's rollover flag for an expense category is not set, the amount carried in from the previous month MUST EQUAL the previous month's balance floored at zero.", "pattern": "formula", "modality": "MUST", "source_spans": ["otherwise only the previous month's balance floored at zero"], "epistemic": "explicit", "intent": "intended", "status_basis": "inherited", "relations": [{"type": "alternative-of", "to": "ACT-001.n2", "note": "flag set / not set"}], "terms": [{"surface": "amount carried in from the previous month", "concept": "actual/amount-carried-in"}, {"surface": "expense category", "concept": "actual/expense-category"}, {"surface": "envelope budget", "concept": "actual/envelope-budget"}, {"surface": "rollover flag", "concept": "actual/rollover-flag"}, {"surface": "balance", "concept": "actual/balance"}], "assumptions": ["SYNONYM: 'the carried-in amount' is the same quantity as 'the amount carried in from the previous month'"], "ambiguities": ["BOUNDARY: 'floored at zero' is read as max(0, balance); the observation does not write the expression"], "confidence": "medium"}
{"sid": "ACT-001.n4", "obs_id": "ACT-001", "repo": "actual", "text": "WHILE the budget is an envelope budget, money left over in an expense category MUST roll into the same category next month.", "pattern": "state", "modality": "MUST", "source_spans": ["Money left over in a category therefore rolls into the same category next month."], "epistemic": "explicit", "intent": "intended", "status_basis": "inherited", "relations": [{"type": "consequence-of", "to": "ACT-001.n2", "note": "therefore"}, {"type": "consequence-of", "to": "ACT-001.n3", "note": "therefore"}], "terms": [{"surface": "expense category", "concept": "actual/expense-category"}, {"surface": "envelope budget", "concept": "actual/envelope-budget"}, {"surface": "money left over", "concept": "actual/money-left-over"}, {"surface": "category", "concept": "actual/category"}], "assumptions": [], "ambiguities": ["SYNONYM: is 'money left over' the positive part of the balance, or the balance?"], "confidence": "medium"}
```

Record (`observations.jsonl`):

```json
{"obs_id": "ACT-001", "n_statements": 4, "normalizable": "full", "residual": [], "dropped": [], "decisions": 6, "decisions_breakdown": {"recorded": 4, "split_merge_or_pattern": 2}, "notes": "Formula kept whole (n1); the two-branch definition of the carried-in amount split into two formula statements linked alternative-of. 'In an envelope budget' written as WHILE (mode), a judgment call against IN.", "detail_normalized": false}
```

Vocabulary lines created for these statements (`local_vocabulary.jsonl`):

```json
{"concept": "actual/envelope-budget", "repo": "actual", "kind": "state", "definition": "Budget type in which category balances carry into the next month (ACT-001).", "surfaces": ["envelope budget"]}
{"concept": "actual/expense-category", "repo": "actual", "kind": "entity", "definition": "Category whose balance is budgeted + spent + carried-in amount (ACT-001).", "surfaces": ["expense category"]}
{"concept": "actual/category", "repo": "actual", "kind": "entity", "definition": "Budget category, when the observation does not say expense or income.", "surfaces": ["category", "another category"]}
{"concept": "actual/balance", "repo": "actual", "kind": "quantity", "definition": "A category's balance for a month, cell `leftover-<cat>` (ACT-001).", "surfaces": ["balance", "full balance"]}
{"concept": "actual/budgeted", "repo": "actual", "kind": "quantity", "definition": "Amount budgeted for a category in a month (ACT-001).", "surfaces": ["budgeted"]}
{"concept": "actual/spent", "repo": "actual", "kind": "quantity", "definition": "Signed sum of the category's transactions; spending is negative (ACT-001).", "surfaces": ["spent"]}
{"concept": "actual/amount-carried-in", "repo": "actual", "kind": "quantity", "definition": "Amount a category receives from the previous month (ACT-001).", "surfaces": ["amount carried in from the previous month"]}
{"concept": "actual/rollover-flag", "repo": "actual", "kind": "setting", "definition": "Per-month, per-category flag that decides whether the full previous balance is carried in (ACT-001).", "surfaces": ["rollover flag"]}
{"concept": "actual/money-left-over", "repo": "actual", "kind": "quantity", "definition": "Money left over in a category (ACT-001); relation to balance not stated.", "surfaces": ["money left over"]}
{"concept": "actual/transaction", "repo": "actual", "kind": "entity", "definition": "Transaction; its signed amounts sum to spent (ACT-001).", "surfaces": ["transactions", "transaction"]}
```

### Example 2: a three-way decision, an example and an inferred consequence (PB-018)

Observation (fields used):

```json
{
 "id": "PB-018",
 "repo": "pocketbase",
 "epistemic": "explicit",
 "intent": "intended",
 "claim": "Every successful credential check (password, OTP, OAuth2) and also auth-refresh and impersonate pass through one shared gate that evaluates the collection's AuthRule against the authenticating record: nil AuthRule disallows authentication altogether, empty string allows any record, otherwise the record must satisfy the filter expression; failure is 403 'The request doesn't satisfy the collection requirements to authenticate.'. Example: unverified record on a collection whose rule requires verified -> 403 even with correct password, and also on refresh of a still-valid token.",
 "uncertainty": "A 403 here is distinguishable from the 400 for bad credentials, so it reveals that the credentials were correct; no source says whether that is intended.",
 "conflicts": ""
}
```

How it was cut:
- "Every successful credential check ... and also auth-refresh and impersonate pass through one shared gate": a list of triggers with one outcome, kept as one statement (n1).
- "nil ... , empty string ... , otherwise ...": three mutually exclusive cases of one decision, so one `table` statement (n2), `part-of` n1.
- "failure is 403 '...'": a separate effect (n3); the message is copied exactly in double quotes.
- "Example: ..." goes verbatim to `examples` of n3. It is not turned into a rule about unverified records.
- The `uncertainty` field contains a behavior claim ("it reveals that the credentials were correct") and its status ("no source says whether that is intended"): own statement n4 with `status_basis = stated`, intent `unclear`, therefore `IS OBSERVED TO`, not `MUST`.

Statements (`statements.jsonl`, one object per line):

```json
{"sid": "PB-018.n1", "obs_id": "PB-018", "repo": "pocketbase", "text": "WHEN a credential check (password, OTP, OAuth2) succeeds OR auth-refresh is called OR impersonate is called, the System MUST evaluate the collection's AuthRule against the authenticating record through one shared gate.", "pattern": "event", "modality": "MUST", "source_spans": ["Every successful credential check (password, OTP, OAuth2) and also auth-refresh and impersonate pass through one shared gate that evaluates the collection's AuthRule against the authenticating record"], "epistemic": "explicit", "intent": "intended", "status_basis": "inherited", "relations": [], "terms": [{"surface": "authenticating record", "concept": "pocketbase/authenticating-record"}, {"surface": "credential check", "concept": "pocketbase/credential-check"}, {"surface": "auth-refresh", "concept": "pocketbase/auth-refresh"}, {"surface": "shared gate", "concept": "pocketbase/shared-gate"}, {"surface": "impersonate", "concept": "pocketbase/impersonate"}, {"surface": "AuthRule", "concept": "pocketbase/authrule"}, {"surface": "OTP", "concept": "pocketbase/otp"}], "assumptions": [], "ambiguities": [], "confidence": "high"}
{"sid": "PB-018.n2", "obs_id": "PB-018", "repo": "pocketbase", "text": "WHEN the shared gate evaluates the collection's AuthRule against the authenticating record, the shared gate MUST decide BY CASE: CASE the AuthRule is nil => disallow authentication altogether; CASE the AuthRule is the empty string => allow any record; OTHERWISE => allow the record only if the record satisfies the filter expression.", "pattern": "table", "modality": "MUST", "source_spans": ["nil AuthRule disallows authentication altogether, empty string allows any record, otherwise the record must satisfy the filter expression"], "epistemic": "explicit", "intent": "intended", "status_basis": "inherited", "relations": [{"type": "part-of", "to": "PB-018.n1", "note": ""}], "terms": [{"surface": "authenticating record", "concept": "pocketbase/authenticating-record"}, {"surface": "shared gate", "concept": "pocketbase/shared-gate"}, {"surface": "AuthRule", "concept": "pocketbase/authrule"}, {"surface": "record", "concept": "pocketbase/record"}], "assumptions": [], "ambiguities": [], "confidence": "high"}
{"sid": "PB-018.n3", "obs_id": "PB-018", "repo": "pocketbase", "text": "IF the authenticating record fails the AuthRule check, the System MUST respond 403 \"The request doesn't satisfy the collection requirements to authenticate.\".", "pattern": "conditional", "modality": "MUST", "source_spans": ["failure is 403 'The request doesn't satisfy the collection requirements to authenticate.'"], "epistemic": "explicit", "intent": "intended", "status_basis": "inherited", "relations": [{"type": "depends-on", "to": "PB-018.n2", "note": ""}], "terms": [{"surface": "authenticating record", "concept": "pocketbase/authenticating-record"}, {"surface": "AuthRule", "concept": "pocketbase/authrule"}], "assumptions": [], "ambiguities": [], "confidence": "high", "examples": ["Example: unverified record on a collection whose rule requires verified -> 403 even with correct password, and also on refresh of a still-valid token."]}
{"sid": "PB-018.n4", "obs_id": "PB-018", "repo": "pocketbase", "text": "IF the authenticating record fails the AuthRule check, the 403 response IS OBSERVED TO reveal that the credentials were correct.", "pattern": "conditional", "modality": "OBSERVED", "source_spans": ["A 403 here is distinguishable from the 400 for bad credentials, so it reveals that the credentials were correct; no source says whether that is intended."], "epistemic": "inferred", "intent": "unclear", "status_basis": "stated", "relations": [{"type": "consequence-of", "to": "PB-018.n3", "note": "so"}], "terms": [{"surface": "authenticating record", "concept": "pocketbase/authenticating-record"}, {"surface": "AuthRule", "concept": "pocketbase/authrule"}], "assumptions": [], "ambiguities": [], "confidence": "high"}
```

Record (`observations.jsonl`):

```json
{"obs_id": "PB-018", "n_statements": 4, "normalizable": "full", "residual": [], "dropped": [], "decisions": 3, "decisions_breakdown": {"recorded": 1, "split_merge_or_pattern": 2}, "notes": "Three-way rule kept as one table statement (3 mutually exclusive cases of one decision). The example is kept verbatim in `examples`, not generalized.", "detail_normalized": false}
```

### Example 3: a non-guarantee and a tested limitation (TMP-003)

Observation (fields used):

```json
{
 "id": "TMP-003",
 "repo": "temporal",
 "epistemic": "explicit",
 "intent": "intended",
 "claim": "Updates in the admitted (not yet accepted) state are not durable: the Update Registry exists only in memory, so when it is cleared or lost (Workflow context cleared, cache eviction, shard movement) admitted Updates are lost. After such a loss with no caller retry, no Workflow Task carrying the Update is created and the Workflow history shows no Update events.",
 "uncertainty": "'Intended' in the sense of an acknowledged, tested limitation; the doc marks durable admission as a TODO.",
 "conflicts": ""
}
```

How it was cut:
- "are not durable" is a non-guarantee (n1). The proposition is written positively ("the Update is durable").
- The observation is explicit / intended, but its uncertainty text says "'Intended' in the sense of an acknowledged, tested limitation". Writing "The Update Registry MUST exist ONLY in memory" or "admitted Updates MUST be lost" would state an obligation nobody has. So n2 to n5 use `IS OBSERVED TO` with a `LIMITATION:` assumption; `intent` stays `intended` (status is never changed by the normalizer).
- "so when it is cleared or lost (...) admitted Updates are lost": a consequence (n3). The parenthesis is an inseparable list of ways the trigger happens; not split.
- The last sentence has two effects under one trigger and condition: n4 and n5, each repeating `WHEN ..., IF ...`.
- "such a loss" and "it" are replaced by their nouns.

Statements (`statements.jsonl`, one object per line):

```json
{"sid": "TMP-003.n1", "obs_id": "TMP-003", "repo": "temporal", "text": "WHILE an Update is in the admitted (not yet accepted) state, it is NOT GUARANTEED THAT the Update is durable.", "pattern": "non-guarantee", "modality": "NOT GUARANTEED", "source_spans": ["Updates in the admitted (not yet accepted) state are not durable"], "epistemic": "explicit", "intent": "intended", "status_basis": "inherited", "relations": [{"type": "consequence-of", "to": "TMP-003.n2", "note": "so"}], "terms": [{"surface": "admitted (not yet accepted) state", "concept": "temporal/state=admitted"}, {"surface": "Update", "concept": "temporal/update"}], "assumptions": [], "ambiguities": [], "confidence": "high", "uncertainty_notes": ["'Intended' in the sense of an acknowledged, tested limitation; the doc marks durable admission as a TODO."]}
{"sid": "TMP-003.n2", "obs_id": "TMP-003", "repo": "temporal", "text": "The Update Registry IS OBSERVED TO exist ONLY in memory.", "pattern": "ubiquitous", "modality": "OBSERVED", "source_spans": ["the Update Registry exists only in memory"], "epistemic": "explicit", "intent": "intended", "status_basis": "inherited", "relations": [], "terms": [{"surface": "Update Registry", "concept": "temporal/update-registry"}], "assumptions": ["LIMITATION: the observation calls this an acknowledged, tested limitation; written as observed behavior, not as an obligation"], "ambiguities": [], "confidence": "high"}
{"sid": "TMP-003.n3", "obs_id": "TMP-003", "repo": "temporal", "text": "WHEN the Update Registry is cleared or lost (Workflow context cleared, cache eviction, shard movement), admitted Updates ARE OBSERVED TO be lost.", "pattern": "event", "modality": "OBSERVED", "source_spans": ["so when it is cleared or lost (Workflow context cleared, cache eviction, shard movement) admitted Updates are lost"], "epistemic": "explicit", "intent": "intended", "status_basis": "inherited", "relations": [{"type": "consequence-of", "to": "TMP-003.n2", "note": "so"}], "terms": [{"surface": "admitted Updates", "concept": "temporal/state=admitted"}, {"surface": "Update Registry", "concept": "temporal/update-registry"}, {"surface": "Workflow", "concept": "temporal/workflow"}], "assumptions": ["LIMITATION: the observation calls this an acknowledged, tested limitation; written as observed behavior, not as an obligation"], "ambiguities": [], "confidence": "high"}
{"sid": "TMP-003.n4", "obs_id": "TMP-003", "repo": "temporal", "text": "WHEN admitted Updates are lost, IF the caller does not retry, the System IS OBSERVED TO create no Workflow Task carrying the Update.", "pattern": "event", "modality": "OBSERVED", "source_spans": ["After such a loss with no caller retry, no Workflow Task carrying the Update is created"], "epistemic": "explicit", "intent": "intended", "status_basis": "inherited", "relations": [{"type": "depends-on", "to": "TMP-003.n3", "note": ""}], "terms": [{"surface": "admitted Updates", "concept": "temporal/state=admitted"}, {"surface": "Workflow Task", "concept": "temporal/workflow-task"}, {"surface": "Update", "concept": "temporal/update"}, {"surface": "caller", "concept": "temporal/caller"}], "assumptions": ["LIMITATION: the observation calls this an acknowledged, tested limitation; written as observed behavior, not as an obligation"], "ambiguities": [], "confidence": "high"}
{"sid": "TMP-003.n5", "obs_id": "TMP-003", "repo": "temporal", "text": "WHEN admitted Updates are lost, IF the caller does not retry, the Workflow history IS OBSERVED TO show no Update events.", "pattern": "event", "modality": "OBSERVED", "source_spans": ["After such a loss with no caller retry, no Workflow Task carrying the Update is created and the Workflow history shows no Update events."], "epistemic": "explicit", "intent": "intended", "status_basis": "inherited", "relations": [{"type": "depends-on", "to": "TMP-003.n3", "note": ""}], "terms": [{"surface": "Workflow history", "concept": "temporal/workflow-history"}, {"surface": "admitted Updates", "concept": "temporal/state=admitted"}, {"surface": "Update", "concept": "temporal/update"}, {"surface": "caller", "concept": "temporal/caller"}], "assumptions": ["LIMITATION: the observation calls this an acknowledged, tested limitation; written as observed behavior, not as an obligation"], "ambiguities": [], "confidence": "high"}
```

Record (`observations.jsonl`):

```json
{"obs_id": "TMP-003", "n_statements": 5, "normalizable": "full", "residual": [], "dropped": [], "decisions": 6, "decisions_breakdown": {"recorded": 4, "split_merge_or_pattern": 2}, "notes": "PILOT FAILURE that changed the rules: the first draft wrote 'The Update Registry MUST exist ONLY in memory' and 'admitted Updates MUST be lost' because intent=intended. A tested limitation is not an obligation. Rule added: IS OBSERVED TO may be used with intent=intended when a LIMITATION assumption is recorded.", "detail_normalized": false}
```

### Example 4 (hard): four sources that disagree (TMP-015)

Observation (fields used):

```json
{
 "id": "TMP-015",
 "repo": "temporal",
 "epistemic": "explicit",
 "intent": "intended",
 "claim": "When the Workflow closes by creating a new run (continue-as-new, retry, cron), Updates not yet accepted are aborted with a retryable ResourceExhausted error (cause BUSY_WORKFLOW, 'workflow operation can not be applied because workflow is closing') so that a retry lands on the new run; Updates already accepted are NOT carried over and get the same 'Workflow completed before the Update completed' failure outcome as for a final close.",
 "uncertainty": "",
 "conflicts": "Doc says `ErrWorkflowClosing` 'will not be returned to the API caller but will be retried internally' (workflow-update.md:294-295) and that callers 'will not notice'; the functional test TestContinueAsNew_UpdateIsNotCarriedOver asserts the frontend caller does receive this ResourceExhausted error, and the code comment at respondworkflowtaskcompleted/api.go:800 says 'the SDK will retry the API call'. A second test (TestContinueAsNewAfterUpdateAdmitted) describes 'server internally retries'. Who retries, and whether the error is visible, is inconsistent across sources."
}
```

How it was cut:
- The claim gives three rules under one trigger (n1 to n3). The error's type, cause and message are parameters of one effect and stay together; "so that a retry lands on the new run" is `rationale`.
- "the same ... failure outcome as for a final close" refers to another observation's rule: relation `refines` to TMP-014.
- The `conflicts` field reports what four sources say about who retries and whether the caller sees the error. Each source voice becomes a statement with `status_basis = voice` and `source_voice`:
  doc (n4, n5), functional test (n6), code comment (n7). n4 `conflicts-with` n6; n7 `conflicts-with` n5.
- n7 cannot be written with a modal keyword: "the SDK will retry" is a prediction about an external actor in a comment. Obligation (`MUST`), recommendation (`SHOULD`) and description (`IS OBSERVED TO`) would each decide something the observation does not. It is an `UNPATTERNED:` statement, and the observation is `partial`.
- The normalizer does not decide which source is right: every voice statement has a `CONFLICT` ambiguity, and the summarizing sentence of the observation is kept in `source_conflict`.
- The doc's error name `ErrWorkflowClosing` and the claim's "ResourceExhausted error" are not merged: two concepts, `SYNONYM` ambiguity.

Statements (`statements.jsonl`, one object per line):

```json
{"sid": "TMP-015.n1", "obs_id": "TMP-015", "repo": "temporal", "text": "WHEN the Workflow closes by creating a new run (continue-as-new, retry, cron), the System MUST abort EACH Update not yet accepted with a retryable ResourceExhausted error (cause BUSY_WORKFLOW, \"workflow operation can not be applied because workflow is closing\").", "pattern": "event", "modality": "MUST", "source_spans": ["When the Workflow closes by creating a new run (continue-as-new, retry, cron), Updates not yet accepted are aborted with a retryable ResourceExhausted error (cause BUSY_WORKFLOW, 'workflow operation can not be applied because workflow is closing')"], "epistemic": "explicit", "intent": "intended", "status_basis": "inherited", "relations": [], "terms": [{"surface": "ResourceExhausted error", "concept": "temporal/resourceexhausted-error"}, {"surface": "continue-as-new", "concept": "temporal/continue-as-new"}, {"surface": "Workflow", "concept": "temporal/workflow"}, {"surface": "Accepted", "concept": "temporal/state=accepted"}, {"surface": "new run", "concept": "temporal/new-run"}, {"surface": "Update", "concept": "temporal/update"}], "assumptions": [], "ambiguities": [], "confidence": "high", "rationale": ["so that a retry lands on the new run"]}
{"sid": "TMP-015.n2", "obs_id": "TMP-015", "repo": "temporal", "text": "WHEN the Workflow closes by creating a new run (continue-as-new, retry, cron), the System MUST NOT carry over Updates already accepted.", "pattern": "event", "modality": "MUST NOT", "source_spans": ["Updates already accepted are NOT carried over"], "epistemic": "explicit", "intent": "intended", "status_basis": "inherited", "relations": [], "terms": [{"surface": "continue-as-new", "concept": "temporal/continue-as-new"}, {"surface": "Workflow", "concept": "temporal/workflow"}, {"surface": "Accepted", "concept": "temporal/state=accepted"}, {"surface": "Updates", "concept": "temporal/update"}, {"surface": "new run", "concept": "temporal/new-run"}], "assumptions": [], "ambiguities": [], "confidence": "high"}
{"sid": "TMP-015.n3", "obs_id": "TMP-015", "repo": "temporal", "text": "WHEN the Workflow closes by creating a new run (continue-as-new, retry, cron), EACH Update already accepted MUST get the \"Workflow completed before the Update completed\" failure outcome.", "pattern": "event", "modality": "MUST", "source_spans": ["get the same 'Workflow completed before the Update completed' failure outcome as for a final close"], "epistemic": "explicit", "intent": "intended", "status_basis": "inherited", "relations": [{"type": "refines", "to": "TMP-014", "note": "same failure outcome as for a final close"}], "terms": [{"surface": "continue-as-new", "concept": "temporal/continue-as-new"}, {"surface": "Workflow", "concept": "temporal/workflow"}, {"surface": "Accepted", "concept": "temporal/state=accepted"}, {"surface": "new run", "concept": "temporal/new-run"}, {"surface": "Update", "concept": "temporal/update"}], "assumptions": [], "ambiguities": [], "confidence": "high"}
{"sid": "TMP-015.n4", "obs_id": "TMP-015", "repo": "temporal", "text": "The System MUST NOT return `ErrWorkflowClosing` to the API caller.", "pattern": "ubiquitous", "modality": "MUST NOT", "source_spans": ["Doc says `ErrWorkflowClosing` 'will not be returned to the API caller but will be retried internally' (workflow-update.md:294-295) and that callers 'will not notice'"], "epistemic": "explicit", "intent": "intended", "status_basis": "voice", "relations": [{"type": "conflicts-with", "to": "TMP-015.n6", "note": "doc: not returned; test: caller receives the error"}], "terms": [{"surface": "`ErrWorkflowClosing`", "concept": "temporal/errworkflowclosing"}, {"surface": "API caller", "concept": "temporal/api-caller"}], "assumptions": [], "ambiguities": ["SYNONYM: is `ErrWorkflowClosing` (doc) the same error as the retryable ResourceExhausted error of n1? The observation treats them as the same without saying so", "CONFLICT: doc versus functional test; not resolved by the observation"], "confidence": "medium", "source_conflict": ["Who retries, and whether the error is visible, is inconsistent across sources."], "source_voice": "doc"}
{"sid": "TMP-015.n5", "obs_id": "TMP-015", "repo": "temporal", "text": "The System MUST retry `ErrWorkflowClosing` internally.", "pattern": "ubiquitous", "modality": "MUST", "source_spans": ["will be retried internally", "A second test (TestContinueAsNewAfterUpdateAdmitted) describes 'server internally retries'."], "epistemic": "explicit", "intent": "intended", "status_basis": "voice", "relations": [], "terms": [{"surface": "`ErrWorkflowClosing`", "concept": "temporal/errworkflowclosing"}], "assumptions": [], "ambiguities": ["CONFLICT: who retries (server or SDK) is inconsistent across sources"], "confidence": "medium", "source_conflict": ["Who retries, and whether the error is visible, is inconsistent across sources."], "source_voice": "doc; test description"}
{"sid": "TMP-015.n6", "obs_id": "TMP-015", "repo": "temporal", "text": "WHEN the Workflow closes by creating a new run (continue-as-new, retry, cron), the frontend caller MUST receive the ResourceExhausted error.", "pattern": "event", "modality": "MUST", "source_spans": ["the functional test TestContinueAsNew_UpdateIsNotCarriedOver asserts the frontend caller does receive this ResourceExhausted error"], "epistemic": "explicit", "intent": "intended", "status_basis": "voice", "relations": [], "terms": [{"surface": "ResourceExhausted error", "concept": "temporal/resourceexhausted-error"}, {"surface": "frontend caller", "concept": "temporal/frontend-caller"}, {"surface": "continue-as-new", "concept": "temporal/continue-as-new"}, {"surface": "Workflow", "concept": "temporal/workflow"}, {"surface": "new run", "concept": "temporal/new-run"}], "assumptions": [], "ambiguities": ["CONFLICT: doc versus functional test; not resolved by the observation"], "confidence": "medium", "source_conflict": ["Who retries, and whether the error is visible, is inconsistent across sources."], "source_voice": "test"}
{"sid": "TMP-015.n7", "obs_id": "TMP-015", "repo": "temporal", "text": "UNPATTERNED: code comment at respondworkflowtaskcompleted/api.go:800 says 'the SDK will retry the API call'.", "pattern": "unpatterned", "modality": "NONE", "source_spans": ["the code comment at respondworkflowtaskcompleted/api.go:800 says 'the SDK will retry the API call'"], "epistemic": "explicit", "intent": "intended", "status_basis": "voice", "relations": [{"type": "conflicts-with", "to": "TMP-015.n5", "note": "SDK retries versus server retries internally"}], "terms": [], "assumptions": [], "ambiguities": ["MODALITY: 'will retry' about another actor (the SDK): expectation, obligation or description? No modal keyword fits without deciding"], "confidence": "low", "source_conflict": ["Who retries, and whether the error is visible, is inconsistent across sources."], "source_voice": "code comment"}
```

Record (`observations.jsonl`):

```json
{"obs_id": "TMP-015", "n_statements": 7, "normalizable": "partial", "residual": [], "dropped": [], "decisions": 13, "decisions_breakdown": {"recorded": 9, "split_merge_or_pattern": 4}, "notes": "Four sources disagree. Each voice became a statement; three fit a pattern, the code comment does not (prediction about an external actor) and uses the escape. The claim itself (n1-n3) is unaffected by the conflict except for who sees the error.", "detail_normalized": false}
```


## Normalizing a single claim that is an edit

Sometimes you do not get a full observation but a change: a **modified** claim for an existing observation, or an **added** claim.

Input: `{"obs_id", "op": "modify" | "add", "claim", "uncertainty", "conflicts", "epistemic", "intent"}` and the existing statements of that observation (for `modify`).

**Add** (new observation id): follow the procedure above. Reuse concept ids from the existing `local_vocabulary.jsonl` when the surface is already listed there or is its plural / inflection; otherwise create a new id by the convention. Do not look for "similar" existing statements to copy wording from, except to copy a shared `WHEN` / `WHILE` clause verbatim when the new claim uses the same words.

**Modify:**

1. Normalize the new claim text **as if it were new**, without looking at the old statements. This prevents the old cut from shaping the new one.
2. Align new statements with old ones. Two statements are *the same rule* if they have the same leading clauses and subject and the same kind of effect (same verb or same quantity on the left of `EQUAL`).
3. For each pair of aligned statements:
   - text identical → keep the old line unchanged (same `sid`);
   - text differs → keep the `sid`, replace the content, and add `"supersedes": "<sha256 of the old text>"` and `"change": "modified"`.
4. A new statement with no old partner gets the next free number `n<k+1>` and `"change": "added"`. **Never renumber** existing sids; reading order is therefore no longer guaranteed after an edit (record `"order_broken": true` in the observation record).
5. An old statement with no new partner is not deleted: keep its line with `"change": "retired"` and remove relations that point to it from live statements (note each in the record).
6. Re-check every relation, `UNLESS` clause and repeated context clause of the *unchanged* siblings: an edit to a trigger or an exception usually touches all siblings (see `atomicity.md` §6). If the modified claim changes a shared clause, every sibling is `modified`.
7. If the edit changes only `epistemic` / `intent`, re-run step 6 of the procedure for every statement with `status_basis = inherited`; a changed intent can change the modal keyword (`MUST` ↔ `IS OBSERVED TO`) and therefore the text.
8. Update the record (`n_statements` counts live statements; `decisions` is recounted; `notes` says what changed).

If a one-sentence edit forces more than half of the observation's statements to change, say so in `notes`: that is a measurement the experiment wants.
