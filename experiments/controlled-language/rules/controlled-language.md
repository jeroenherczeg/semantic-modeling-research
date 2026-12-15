# Controlled language for behavioral statements (normalizer A, stage 1)

Status: designed from the 153 discovery observations, piloted on 32 of them (`normalized/discovery/A/`).
This file defines the sentence syntax. Splitting is in `atomicity.md`, flags and status in `ambiguity.md`,
the procedure in `NORMALIZER_GUIDE.md`. Domain vocabulary is deliberately NOT defined here.

Every example below is a real statement from the pilot (sid given), unless marked *(not piloted)*.

## 1. Principles

1. **Controlled words are UPPERCASE; everything else is the observation's own wording.** Do not rename domain words.
2. **One main clause, one modal keyword** per statement (tables excepted). The linter rejects two.
3. **A statement must be meaningful alone.** No `it, its, they, them, their, this, these, those, former, latter`; repeat the noun.
4. **Pattern and modality are functions of the text.** `lint.py` computes both (`classify`, `modality_of`); the declared
   fields must equal the computed ones. You never "choose" a pattern separately from writing the sentence.
5. **Literals** (error messages, status codes, identifiers, field values) are copied exactly, messages in double quotes,
   code identifiers as written or in backticks. Numbers, operators and units are never changed or converted.
6. If a phrase is ambiguous and the ambiguity changes what the statement requires, keep the phrase verbatim inside
   `[[ ... ]]` (ambiguous segment) and list the readings in `ambiguities`. Do not pick a reading.

## 2. Sentence skeleton

```
[IN <interface>, ] [WHILE <state>, ] [WHEN <event>, ] [IF <condition>, ] <subject> <MODAL> <predicate> [, UNLESS <condition>].
```

Leading clauses are optional, each at most once, **always in this order**.

| clause | meaning | use it for | do not use it for |
|---|---|---|---|
| `IN <interface>,` | where the rule applies: an entry point or component | the UI, the public API, a named code path or job (`IN the duplicate-resolution path,`) | modes and settings (that is WHILE) |
| `WHILE <state>,` | a **named** mode, setting value or lifecycle state that holds independently of the trigger | `WHILE trash is disabled`, `WHILE the budget is an envelope budget`, `WHILE AuthAlert is enabled` | counts, comparisons, properties of the request (that is IF) |
| `WHEN <event>,` | the trigger: a call, a request, a job run, a message arriving, something being cleared or lost | `WHEN request-otp is called` | standing conditions |
| `IF <condition>,` | a predicate evaluated when the trigger happens: data of the request, counts, comparisons, existence, outcome of a check | `IF no record matches the submitted email` | named modes (WHILE) |
| `, UNLESS <condition>` | the rule does not apply under this condition | exceptions (see `atomicity.md` §5) | an exception with its own outcome: that outcome is a separate statement |

Several conditions in one clause are joined with `AND` / `OR` (uppercase). Two `IF` clauses are an error: write `IF a AND b,`.

**Subject.** The component the observation names (`the server`, `the web client`, `the worker`, `the client`, `the handler`,
`the AssetEmptyTrash job`), or the affected thing when the sentence is about its value (`the amount to cover`, `the Workflow history`).
If the observation names no actor, the subject is `the System`. This default needs no assumption entry; see `ambiguity.md` for when the actor must be flagged.

## 3. Modal keywords (exact meaning)

| keyword in text | `modality` | meaning | allowed when |
|---|---|---|---|
| `MUST` | `MUST` | A source (doc, test, spec, stated intent) says the system should do this. | `intent = intended` only |
| `MUST NOT`, `MUST NEVER` | `MUST NOT` | A source says the system should not do this. | `intent = intended` only |
| `IS/ARE OBSERVED TO` | `OBSERVED` | The implementation does this; no claim that it is required. | `intent = observed` or `unclear`; with `intended` only for a **limitation** (see below) |
| `IS/ARE OBSERVED NOT TO`, `IS OBSERVED TO NEVER` | `OBSERVED NOT` | The implementation does not do this; no claim that it is forbidden. | same |
| `MAY` | `MAY` | Permitted or optional: the system is allowed but not required to do it, or an external actor is allowed to do it and the system accepts it. | source says may / optional / is allowed |
| `CAN` | `CAN` | Possible outcome: reachable, not required, not necessarily intended. Not a permission. | source says can / may happen / might / possible |
| `SHOULD`, `SHOULD NOT` | `SHOULD`, `SHOULD NOT` | Recommendation, normally an obligation placed on another actor (client, user, SDK). | only when the source itself says "should"; `intent = intended` |
| `it is NOT GUARANTEED THAT` | `NOT GUARANTEED` | No source and no mechanism found ensures the proposition. It may still hold. | a source says so, or the observation reports a negative finding ("found none") |
| `MEANS` | `DEFINITION` | Defines a term or predicate. | definitions |
| `UNKNOWN:` | `UNKNOWN` | An open question; nothing is asserted. | `epistemic = unknown` |
| (none) | `NONE` | Escape statements (`UNPATTERNED:`, `SOURCE NOTE:`). | see §6 |

Rules that follow from the table:

- **Observed behavior is never written with MUST.** `intent = observed` or `unclear` gives `IS OBSERVED TO`. The linter enforces this.
- **Limitation.** A behavior that is documented and tested but is a shortcoming, not a goal ("admitted Updates are lost") is written with
  `IS OBSERVED TO` even though `intent = intended`, and `assumptions` gets an entry starting `LIMITATION:`. "MUST be lost" would be false.
- `CAN` versus `NOT GUARANTEED`: keep the polarity of the source. "can be delivered twice" is `CAN`; "is not exactly-once", "is not durable", "found no lock" is `NOT GUARANTEED`.
- "could not be established" is neither: it is `UNKNOWN:`.
- Source words `will`, `would`, `cannot`, `never`, `always`, `only` are not modal keywords; see `ambiguity.md` §3 for how each is mapped.

## 4. Patterns

`pattern` is computed from the text with this precedence (first match wins):

`open-question` > `unpatterned` > `source-note` > `definition` > `non-guarantee` > `formula` > `table` > `transition` > `authorization` > `invariant` > `ordering` > `state` > `event` > `conditional` > `ubiquitous`

So the four EARS names describe plain main clauses and are decided by the **first** leading clause (`IN` does not count);
the other names are decided by a keyword in the main clause, whatever the leading clauses are.
"Prohibition" is not a pattern here: it is a modality (`MUST NOT`, `IS OBSERVED NOT TO`) that combines with every pattern.

### 4.1 EARS patterns

| pattern | form | examples |
|---|---|---|
| `ubiquitous` | `<subject> MODAL <predicate>.` | PB-009.n3 `The counter of auth-with-otp attempts MUST be keyed by the auth record.` · TMP-003.n2 `The Update Registry IS OBSERVED TO exist ONLY in memory.` |
| `event` | `WHEN <event>, [IF <c>,] <subject> MODAL <predicate>.` | PB-002.n3 `WHEN request-otp is called, IF no record matches the submitted email, the endpoint MUST NOT create an OTP.` · IMM-002.n2 `WHEN DELETE /assets is called with force: true, the System MUST return 204.` |
| `state` | `WHILE <state>, [WHEN <e>,] [IF <c>,] <subject> MODAL <predicate>.` | PB-009.n8 `WHILE the configurable rate-limit settings are disabled, the hard-coded check IS OBSERVED TO apply to auth-with-otp attempts.` · IMM-020.n7 `WHILE trash is disabled, WHEN an API client calls DELETE /assets with force=false, the System IS OBSERVED TO soft delete the asset.` |
| `conditional` | `IF <condition>, <subject> MODAL <predicate>.` | TMP-001.n3 `IF the Workflow (worker) rejects an Update, the System MUST NOT write an "Update Rejected" event.` · PB-028.n6 `IF the alert fails (including a 15 s send-wait timeout), the System MUST NOT fail the login.` |

### 4.2 Additional patterns (needed by the pilot)

| pattern | form (regex-level) | meaning | examples |
|---|---|---|---|
| `formula` | `<quantity> MUST EQUAL \| IS OBSERVED TO EQUAL <expression>[, WHERE <name> = <text>; ...].` | A derived value. The expression keeps the source's symbols (`+ - * min max ceil \|x\| \|\| !`). Also used for defaults: `The default of <setting> ... EQUAL <value>.` | ACT-020.n1 `WHEN an overspent category is covered from another category or from To Budget, the moved amount IS OBSERVED TO EQUAL min(\|amount to cover\|, source's available).` · TMP-026.n2 `The default of history.maxTotalUpdates.suggestContinueAsNewThreshold MUST EQUAL 0.9.` |
| `table` | `... <subject> MODAL <verb> BY CASE: CASE <c1> => <o1>; CASE <c2> => <o2>[; ...][; OTHERWISE => <o>].` at least 3 branches, or 2 when one is OTHERWISE | One decision with mutually exclusive cases. Cells are verbatim and may hold several outputs. No modal keyword inside cells. | PB-018.n2 `WHEN the shared gate evaluates the collection's AuthRule against the authenticating record, the shared gate MUST decide BY CASE: CASE the AuthRule is nil => disallow authentication altogether; CASE the AuthRule is the empty string => allow any record; OTHERWISE => allow the record only if the record satisfies the filter expression.` · IMM-026.n1 (stack repair, 3 cases) |
| `transition` | `... <subject> MODAL move <thing> FROM <state A> TO <state B>.` | One state transition; negative modality = the transition does not exist. | IMM-007.n5 `WHEN an asset is restored, the System IS OBSERVED TO move the asset status FROM trashed TO active.` · TMP-008.n5 `The System MUST NEVER move an Update FROM Sent TO Admitted.` |
| `definition` | `[IN <scope>, ]<term> MEANS <definiens>.` | Meaning of a term or predicate used by other statements. | ACT-016.n4 `IN the budget month range rule, non-zero budget amount MEANS an amount in the active budget type for a non-deleted category, with negative amounts counted.` · PB-004.n6 |
| `ordering` | any main clause containing `BEFORE <event>` or `AFTER <event>` (also `ONLY AFTER`) | The order of two things is itself the rule, or an effect is only visible after another. | ACT-011.n3 `IN the UI, WHEN auto hold is enabled on an income category, the System MUST reset the manual hold of the viewed month BEFORE the System sets the flag for the income category.` · IMM-002.n6 `WHEN DELETE /assets is called with force: true, the asset MUST stop existing ONLY AFTER the AssetDelete job runs.` |
| `non-guarantee` | `[clauses, ]it is NOT GUARANTEED THAT <proposition>.` | See §3. The proposition is written positively. | TMP-003.n1 `WHILE an Update is in the admitted (not yet accepted) state, it is NOT GUARANTEED THAT the Update is durable.` · PB-011.n2 `IN the auth-with-otp handler, WHEN two simultaneous auth-with-otp requests with the same otpId and correct code arrive, it is NOT GUARANTEED THAT AT MOST one request succeeds.` |
| `invariant` | `<subject> MUST ALWAYS \| MUST NEVER \| IS OBSERVED TO ALWAYS \| IS OBSERVED TO NEVER <predicate>.` | Holds across all operations and times, not as the response to one trigger. | ACT-008.n5 `The held amount MUST NEVER go negative.` · IMM-020.n5 `IN integrity-report deletion, the System IS OBSERVED TO ALWAYS trash regardless of the setting.` |
| `authorization` | `<subject> MODAL allow [ONLY] <actor> TO <action>.` | Who may perform an action. `ONLY` means every other actor is refused. | *(not piloted; written from IMM-004 and PB-034)* `The System IS OBSERVED TO allow ONLY the asset owner TO trash, force-delete or restore an asset.` · `The System MUST allow ONLY requests authenticated as a superuser TO call POST /api/collections/{collection}/impersonate/{id}.` |
| `open-question` | `UNKNOWN: <question>?` | Something the observation could not establish. Leading clauses may follow the colon. | ACT-036.n4 `UNKNOWN: WHEN two devices move money concurrently and then sync, do the concurrent moves merge additively or does one write win?` · IMM-036.n1 |

### 4.3 Controlled words inside clauses

These do not change the pattern (except BEFORE/AFTER, ALWAYS/NEVER as stated above).

| words | meaning | pilot uses |
|---|---|---|
| `AT MOST n`, `AT LEAST n`, `EXACTLY n`, `MORE THAN n`, `LESS THAN n`; or the source's own operator (`>=`, `<= 0`, `> 9`) | quantity with operator. Never translate between the two forms; if the source gives both, keep both (PB-004: `10 or more ... (code condition: running count of non-expired > 9)`). `BETWEEN a AND b` only with `INCLUSIVE`/`EXCLUSIVE` if the source says which; otherwise flag `BOUNDARY`. | 10 |
| `EACH` (every element separately), `ALL` (the set as a whole), `ANY` (at least one), `NO`, `ONLY` | quantifiers. If the source's "all/every/any" could be read both ways, flag `QUANTIFIER`. | 16 |
| `PER <scope>` | the scope of a limit, counter, dedup or idempotency rule (`PER record`, `PER 180-second fixed window`). A limit or a "same request again" rule without a stated scope gets a `SCOPE` flag. | 4 |
| `ONLY IF <condition>` | necessary condition. Not the same as a leading `IF` (sufficient). Do not convert one into the other. | 4 |
| `EVEN IF <condition>` | the outcome is the same when the condition holds; used when the source says "even if / regardless". | 2 |
| `UNLESS <condition>` | see §2. | 6 |
| `EVENTUALLY` (after the modal) | the effect is not complete when the triggering operation responds; no upper bound is stated. | 1 |
| `WITHIN <duration>`, `UNTIL <event>`, `EVERY <period>`, `AT <time or setting>` | time bound, end of validity, recurrence, schedule. | 2 |
| `BEFORE <event>`, `AFTER <event>`, `ONLY AFTER <event>` | order (makes the pattern `ordering`). Lowercase "after" inside a quantity phrase (`12 months after the current month`) is ordinary wording. | 9 |
| `CONCURRENTLY`, `ATOMICALLY` | two triggers overlap in time; the named effects happen all or not at all. *(not piloted: the pilot's concurrency observations were open questions and used the source's words "simultaneous", "concurrently")* | 0 |
| `REPEATED`, `AT MOST ONCE PER <scope>`, `EXACTLY ONCE` | idempotency and deduplication: `WHEN <request> is REPEATED with the same <key> ...`. | 1 |
| `WHERE <name> = <text>; ...` | local bindings inside a formula (sign conventions, sub-terms that have no rule of their own). | 2 |
| `BY DEFAULT` / `The default of <setting>` | default value of a setting; a statement of its own. | 3 |
| `[[ ... ]]` | ambiguous segment, verbatim (§1.6). | 2 |

## 5. How each kind of behavior is expressed

| kind | construct | note from the pilot |
|---|---|---|
| temporal requirement | `WITHIN`, `UNTIL`, `EVERY`, `AT`; interval bounds with comparators | a soft upper bound ("roughly ... plus queue latency", IMM-017) has no keyword: ambiguous segment |
| concurrency | `WHEN two ... CONCURRENTLY`, `ATOMICALLY`, `non-guarantee`, `open-question` | all 3 concurrency cases in the pilot were unknowns or non-guarantees, none a positive rule |
| invariant | `invariant` pattern | only 4; most "always" in the sources is "regardless of X" |
| quantitative limit | comparators + `PER <scope>`; what is counted is a separate statement | PB-009 needed 6 statements for one limit |
| exception | `UNLESS` + `exception-of` | works; repeats the exception in every sibling |
| non-guarantee | `non-guarantee` pattern; intent says whether deliberate | |
| eventual consistency, response before effect | `EVENTUALLY`, `ONLY AFTER`, chain of `WHEN <job runs>` statements linked `part-of` | |
| ordering constraint | `ordering` pattern | |
| idempotency, dedup | `REPEATED`, `AT MOST ONCE PER <scope>`; the scope is mandatory or flagged | only 1 pilot case (TMP-020, as a non-guarantee) |
| state transition | `transition` pattern, one statement per transition | |
| authorization | `authorization` pattern; a rule expression that decides access is a `table` (PB-018) | pattern itself not piloted |
| decision table | `table` pattern | |
| formula | `formula` pattern, or verbatim inside an `IF` condition (TMP-026.n1) | |
| permission | `MAY` | 0 uses in the pilot |
| observed-but-unintended | `IS OBSERVED TO` + `intent = observed/unclear` | 74 of 178 statements |
| unknown | `open-question` | |
| obligation on another actor | subject = that actor, `SHOULD` or `MUST` as the source says | TMP-012 |
| disagreement between sources | one statement per source voice, `source_voice` field, relation `conflicts-with` | see `ambiguity.md` §5 |

## 6. Cannot be expressed: use the escape

Two escape statements exist. Both have modality `NONE` and make the observation at most `partial`
(`none` if nothing else is left).

- `UNPATTERNED: <text as close to verbatim as possible>` for **behavior** that no pattern holds without deciding something the observation does not decide.
- `SOURCE NOTE: <text>` for statements **about the sources** (test coverage, where documentation lives, a misleading test title, an identifier that differs between doc and code). They are not behavior.

Text that is neither goes to the observation record: `residual` (behavioral content not safely expressible) or `dropped` (headings, method notes), each verbatim.

Use the escape, do not force a pattern, for:

1. **Predictions about another actor** in a source's own voice: "the SDK will retry the API call" (TMP-015.n7). No modal keyword fits without choosing between obligation, expectation and description.
2. **Indistinguishability over two executions** (PB-002 "must not reveal whether an email exists"): expressible only as a prohibition that keeps the words but not the pairwise structure. Write the prohibition, and flag `QUANTIFIER` with the channels that the observation does or does not cover. If the observation asserts equivalence of two runs in detail, the detail goes to `residual`.
3. **Causal narratives and failure scenarios** ("history node dies after persisting but before the caller gets the result, so ..."): keep verbatim in the `examples` field of the statement they illustrate. Never generalize an example into a rule.
4. **Comparisons between two rules or two readings** ("'12 months' matches the minimum budget horizon only when ...", ACT-011): `residual`.
5. **Soft or approximate bounds** ("roughly", "about", "appears unlikely"): ambiguous segment `[[...]]`, not a comparator.
6. **Derived predictions** ("the sweep would then expire everything", IMM-036): there is no keyword for "would". Write `IS OBSERVED TO` with `epistemic = inferred` and a `MODALITY` ambiguity; if that misstates the source, use `UNPATTERNED:`.
7. **Rationale** ("because the Registry may have been cleared", "so the user can retry"): not a statement; verbatim in the `rationale` field.
8. **Overloaded terms** (IMM-008 "trashed" = deletedAt set, or status = trashed): the syntax cannot mark which sense a later statement uses. Flag `SYNONYM`; keep two concepts in the local vocabulary.
9. **Rule by omission** ("no check against the source's balance"): write `IS OBSERVED NOT TO <check>` if the observation states the absence as a fact about the code; write `non-guarantee` if it reports a search that found nothing; never write `MUST NOT`.
10. **Truth that depends on version, viewer or observer**: not encountered in the discovery set; expected to need `IN <version/viewer>` or the escape.
