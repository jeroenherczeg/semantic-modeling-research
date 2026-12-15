# Normalizer notes: team A, repo `temporal`, discovery set, no-glossary variant

Rules used as frozen: `FORMAT.md`, `rules/controlled-language.md`, `rules/atomicity.md`, `rules/ambiguity.md`,
`rules/NORMALIZER_GUIDE.md`. Not read: `terminology.md`, `glossary/`, held-out data, evaluations, other teams' or repos' output.

## 1. Counts

| | |
|---|---|
| observations | 40 (TMP-001 .. TMP-040), every one has a record |
| statements | 214 (mean 5.35 per observation, min 1, max 11) |
| concepts in `local_vocabulary.jsonl` | 183 (27 with "possibly the same as ..." in the definition); 763 term occurrences |
| normalizable | full 34, partial 6 (TMP-013, 015, 024, 030, 039, 040), none 0 |
| patterns | event 78, ubiquitous 49, conditional 44, formula 10, open-question 7, ordering 6, non-guarantee 4, source-note 4, table 3, invariant 3, definition 2, unpatterned 2, state 1, transition 1 |
| modalities | MUST 123, MUST NOT 27, OBSERVED 31, OBSERVED NOT 5, CAN 5, SHOULD 3, SHOULD NOT 1, NOT GUARANTEED 4, DEFINITION 2, UNKNOWN 7, NONE 6 |
| status_basis | inherited 184, stated 8, voice 8, uncertainty-default 7, unknown-obs-fact 7 |
| relations | refines 43, depends-on 26, consequence-of 22, alternative-of 11, exception-of 10, conflicts-with 6, part-of 6 |
| flags | 87 assumptions, 73 ambiguities; 10 statements with an ambiguous segment `[[ ]]` |
| residual / dropped | 0 residual, 4 dropped (3 headings, 1 summary sentence) |
| linter | 0 errors, 0 warnings; verbatim coverage mean 98 %, min 97 % (only connectors such as ", and " are uncovered) |

Pilot observations (TMP-001, 003, 008, 012, 015, 020, 026, 040): statements copied from the designer's pilot,
concept ids reused, terms re-tagged with this run's vocabulary. TMP-012 lost the pilot's known wrong term
(`Registry` matched in `registry-cleared`). TMP-040 was corrected (section 4). The other six are unchanged in text.
The remaining 32 observations were written from the observation text, one by one.

How the files were built: every statement text, span, relation, flag and vocabulary line is hand-written in
`/tmp/claude-1000/s/129898598010/scratchpad/norm_A_temporal/content.py` and `vocab.py`. A script (`build.py`) only
numbers sids, computes pattern and modality with the linter's own functions, tags terms by matching the
hand-written vocabulary surfaces in the text (quoted literals masked, longest surface first, case-sensitive) and
adds up the recorded decisions.

## 2. Judgment calls (honest count)

Self-reported `decisions` over the 40 records: **305** (mean 7.6, max 13).
About 194 are visible in the output (160 flag entries, 30 non-inherited statuses, 4 dropped items); about 111 are
split / merge / WHEN-versus-IF / pattern choices that leave a trace only in `notes`.
The 8 pilot records keep the designer's own numbers (TMP-040 recounted).

I think the real number of places where a second careful normalizer would differ is higher, about 10 to 12 per
observation. Not counted: the wording of the repeated leading clause, the subject (`the System` / `the server`),
which span is cited, and which noun phrases count as terms. The term choice alone is several hundred small decisions.

Flags by code. Assumptions: REFERENT 33, IMPLIED 28, LIMITATION 10, SYNONYM 10, MODALITY 4, TIME 2.
Ambiguities: REFERENT 11, QUANTIFIER 10, IMPLIED 8, SYNONYM 8, ELSE 6, MODALITY 6, SCOPE 6, BOUNDARY 5, STATUS 5,
CONFLICT 4, TIME 4. `ACTOR` and `UNIT` were never needed.

## 3. Where the rules were unclear, contradictory or did not fit

Ordered by how much they affect the output.

1. **Descriptive facts under `intent = intended` have no modal keyword.** (TMP-022.n8, TMP-029.n7, also TMP-017.n6,
   TMP-034.n2, TMP-006.n3, TMP-002.n4.) The observation is intended as a whole, but single clauses describe a side
   effect or a mechanism: "a speculative task is lost together with the registry", "the caller observes a delay",
   "simply times out on its own deadline", "payload lives in the UpdateAdmitted event". `MUST` states an obligation
   nobody has ("MUST be lost"); `IS OBSERVED TO` is only allowed with a `LIMITATION:` assumption, and the observation
   does not call these limitations. I used `IS OBSERVED TO` + `LIMITATION` where `MUST` would be plainly false
   (2 statements) and `MUST` elsewhere, flagged where the misfit is strong (TMP-017.n6, TMP-002.n4). Both stretch the rule. `intent` is given per
   observation, the modal is needed per clause; there is no `status_basis` for "descriptive clause of an intended observation".

2. **Does a `SOURCE NOTE:` make the observation `partial`?** `controlled-language.md` §6 says both escapes "make the
   observation at most `partial`". `NORMALIZER_GUIDE.md` step 10 says `full` = every *behavior* is in a patterned
   statement and residual is empty, and a source note is by definition not behavior. The linter enforces the rule only for
   `unpatterned`. I followed §6: TMP-024 and TMP-030 are `partial` solely because of one source note each, although all their
   behavior is patterned. Under the guide's wording the result would be full 36, partial 4.

3. **One surface, one concept, case-insensitive (linter) against "do not merge" (guide step 9.7).**
   - `ADMITTED` (lifecycle stage) and `Admitted` (state): the bare stage value cannot be tagged at all (TMP-011.n2,
     TMP-031.n5 `COMPLETED`); only the longer surfaces `stage ADMITTED`, `stage is ADMITTED` work.
   - `Rejection` (worker message, TMP-022, TMP-038) and `rejection` (the act, TMP-002, TMP-004, TMP-023) are forced into one concept.
   - `accepted event` (TMP-025) and `Accepted event` (TMP-002, short for WorkflowExecutionUpdateAccepted) are forced into one concept.
   - `Update` (entity) and `Update` (short for the API UpdateWorkflowExecution, TMP-032): I wrote the API name out, which changes the observation's word (SYNONYM assumption on TMP-032.n5).
   In the other direction, "do not merge" produces obvious duplicates that I had to keep apart: `history.maxTotalUpdates` /
   `maxTotalUpdates` / `total-Updates limit` / `total limit`; `WorkflowExecutionUpdateAccepted event` / `UpdateAccepted event`;
   `server-side soft timeout` / `server soft timeout`; `caller` / `Update caller` / `UpdateWorkflowExecution caller` /
   `API caller` / `frontend caller` / `client` / `waiter`; `registryClearedErr` / `registry-cleared error` /
   `registry-cleared Unavailable error` / `Unavailable error` / `` `Unavailable` ``. The pilot vocabulary itself merges where
   this rule forbids it (`worker Acceptance message`, `worker Rejection message`, `worker Response message` → one concept;
   `Workflow Task events` → `workflow-task`). I kept the pilot ids as instructed, so the vocabulary is not uniform in its merging policy.

4. **Pointers to other observations in `conflicts`: only `conflicts-with` or `exception-of` are offered (ambiguity.md §5.3).**
   - TMP-004 "Asymmetry with TMP-005/TMP-006" is a contrast, not a contradiction. I wrote `conflicts-with` as the rule says; a contradiction check will count a conflict that is not one.
   - TMP-016 "See TMP-017: the doc ... says ...; that holds for worker-reported failure, not for this path": the observation resolves it itself. I used `see_also` + `source_conflict` (§5.2), not `conflicts-with`. That is a deviation from §5.3 by judgment.
   - TMP-039 "See TMP-015." → `see_also`.
   - TMP-029 and TMP-037 say "Qualifies TMP-001 / TMP-003" → `exception-of`, which fits.
   - TMP-018 says "see TMP-036" where TMP-034 seems to be meant. Recorded as written; the format has no place for "the reference looks wrong".

5. **An exception that the observation does not mark as one (atomicity.md §5: "a general statement without UNLESS that has a known exception is an error").**
   TMP-002.n1 (payload "only in server memory until accepted" versus the last sentence: a WorkflowExecutionUpdateAdmitted event may already hold it),
   TMP-028.n1 ("the server schedules a Workflow Task" versus the pending-task and duplicate-ID cases), TMP-016.n1 ("all Updates are aborted"
   versus "Updates at or past ProvisionallyAccepted are not aborted", in the same sentence). Adding `UNLESS` would be the normalizer's inference
   (forbidden by FORMAT §5); leaving it out makes the statement false when read alone (forbidden by §5 of atomicity). I left it out and flagged
   `IMPLIED` / `QUANTIFIER`, with `[[all Updates]]` in TMP-016. The two rules collide whenever the tension is inside one observation and unmarked.

6. **No construct for an ordered sequence of more than two things.** TMP-030 gives five admission guards "in a fixed order".
   `ordering` is defined for two events. I wrote one statement with a chain of four `BEFORE` (TMP-030.n5); the linter accepts it, the
   grammar does not define it. Pairwise statements would have been 4 to 10 statements with invented guard names.
   Similar: the causal chain in TMP-029 (push fails → timeout → new task → delay → events in history) is written as siblings under one `IF`; the chain order is lost.

7. **`afterwards` → `EVENTUALLY` (ambiguity.md §3)** loses the order. TMP-019.n3 "those Updates are aborted afterwards" means after the
   completion; `EVENTUALLY` only says "not complete when the operation responds". Followed the rule, flagged `TIME`.

8. **A second condition that is not the trigger's predicate.** TMP-029.n8 "still gets a valid response if this happens within its deadline":
   the statement already has a leading `IF`. A second `IF` is an error, `ONLY IF` would turn sufficient into necessary (forbidden §6.7).
   I joined it with `AND` inside the leading `IF` and kept the vague part in `[[ ]]`. The skeleton has no place for a trailing sufficient condition.

9. **Leading clause for a phase or a moment.** "at admission" (TMP-024), "on completion" (TMP-025), "on reconstruction" (TMP-025),
   "After a new Update is admitted" (TMP-028), "After a Workflow Reset (and during history branch reconciliation)" (TMP-037),
   "Once an Update has completed" (TMP-006). None is clearly interface, state, event or predicate. All became `WHEN` or `IF` by judgment; `AT` exists only for schedules.

10. **`WHILE` versus `IF` versus `REPEATED`.** TMP-005 "a second UpdateWorkflowExecution with the same Update ID while the first is in flight":
    `WHEN ... is REPEATED with the same Update ID, IF the first ... is in flight`. `WHILE` (lifecycle state) is as defensible. `REPEATED` requires a
    scope "or a flag"; the scope is in another sentence or another observation (TMP-004, TMP-006, TMP-014: `SCOPE` flag each time, which is noise because TMP-005 answers it).

11. **Table threshold and table verb.** TMP-014 (two state branches + a general sentence) became 4 statements, TMP-016 (three state groups) one
    table. The same kind of rule gets a different shape because of a count. The table form needs a verb before `BY CASE`; the observation has none
    in TMP-034 ("an UpdateInfo with X becomes ...") and TMP-035 ("handled by state"): I supplied `treat` and `handle`. Cells that are verbatim
    carry pronoun-like words ("that request ID") which the standalone rule forbids elsewhere.

12. **`uncertainty` sentences: statement, caveat or source note.** TMP-022 (the unit test does not exercise what its name says) fits
    "about tests → SOURCE NOTE" and "caveat about a behavior → uncertainty_notes" equally. I chose `uncertainty_notes` (keeps the observation `full`, see item 2).
    TMP-038 "the Acceptance/Response-after-close branch is evidenced by code comment only": is that `stated` status? I kept `inherited` + `STATUS` flag.
    TMP-007 / TMP-033 "code-only": read as `intent = observed` (so `IS OBSERVED TO`), could be `unclear`.

13. **Open question inside an explicit observation.** TMP-005.n8, TMP-018.n5, TMP-025.n9 are `UNKNOWN:` statements with `epistemic = unknown`
    in observations that are `explicit`. No `status_basis` is defined for this downgrade; I used `stated`. The guide does not say whether such a
    question makes the observation `partial` ("the core of the observation is an open question" → I kept `full`).

14. **Doc voice inside the claim of an unknown observation (TMP-039).** "The doc says retries happen in ..." became `MUST` by the voice rule
    (n3, n4), a modality decision made by rule, not by the source. "a functional test shows the ResourceExhausted error reaching the caller"
    could be a test-voice `MUST` (as the pilot did in TMP-015.n6) or an `unknown-obs-fact` with `IS OBSERVED TO`; I took the weaker one (n5).

15. **A statement that is not behavior and not a definition.** TMP-002.n4 "A failure outcome is distinct from a rejection." Written with `MUST`, confidence low.
    It is a statement about two terms; a glossary would hold it, the sentence patterns do not.

16. **Heading that carries content.** TMP-025 "Total Updates limit per workflow run:" is the only place where the scope "per workflow run" stands.
    Dropping it as a heading (atomicity.md §6) would lose the scope; I put `PER workflow run` into n1 with an `IMPLIED` assumption.
    TMP-022 "Update resurrection:" needed a `definition` statement whose definiens I had to compose (as PB-004.n6 in the pilot).
    TMP-036 "Concurrency invariant:" was used to justify `MUST ALWAYS`.

17. **Literal with double quotes inside** (TMP-032.n1 `"update "<id>" not found"`): the rule "messages in double quotes" gives nested quotes; the linter's literal masking pairs them wrongly (harmless here).

18. **Pattern by keyword.** TMP-009.n5 and TMP-027.n3 are `ordering` because of `AFTER`; TMP-029.n3 "times out after <constant>" had to use lowercase "after" to stay out of it.
    TMP-031.n9 is the only `state` statement of 214; `WHILE` is almost unused in this repo because states are Update states tested by `IF`.

## 4. Corrections to the pilot statements

- **TMP-040 (pilot n5)**: the span was "Admitted-from-store Updates have request == nil and so produce no outgoing message (they reach the worker as
  UpdateAdmitted events), which may make their sort position irrelevant", the text only "produce no outgoing message". Two facts and one hedge were
  inside a span but not in any text: a silent drop that the coverage figure cannot see (ambiguity.md §6.13). Now n5 (request == nil), n6 (no outgoing
  message, `consequence-of` n5), n7 (reach the worker as UpdateAdmitted events); the hedge is in `uncertainty_notes` of n4.
- **TMP-040 (pilot n6)**: "appear unlikely" was dropped from the text (§6.14). Now n8 keeps it as `[[appear unlikely]]` with a `BOUNDARY` flag.
- **TMP-012.n6**: wrong term removed (see section 1).
- Not a text correction: pilot TMP-015.n1–n3 tagged the state `Accepted` for lowercase "accepted" ("not yet accepted"); with this run's case-sensitive tagging those term entries are gone.

General remark from this: the coverage metric counts span characters. A long span with a short text scores 100 %. I tried to keep spans as short as the
statement, but shared spans (TMP-005, TMP-030) have the same weakness.

## 5. What could not be normalized safely

| obs | what | where it went |
|---|---|---|
| TMP-013 | "which is expected to be retried internally (history handler, history client in frontend, SDK or user client)": an expectation about several actors, two of them external, called "internally" | `UNPATTERNED:` n4, confidence low |
| TMP-015 | code comment "the SDK will retry the API call" (pilot) | `UNPATTERNED:` n7 |
| TMP-039, TMP-040 | the core is an open question | `UNKNOWN:` statements, `partial` |
| TMP-016 | "all Updates are aborted" next to "... are not aborted" | `[[all Updates]]` in the table statement |
| TMP-023 | "appear to keep counting as in-flight until the registry is rebuilt" (researcher's hedge) | `[[ ]]`, whole predicate verbatim; the statement is controlled only in its subject |
| TMP-024 | "'approximate' (IDs + request + serialization context + resolved future values)" | `[[ ]]` inside a formula statement |
| TMP-028 | "(speculative if possible)" | `[[ ]]` |
| TMP-029 | "if this happens within its deadline"; "the task is re-sent" (which task) | `[[ ]]` twice |
| TMP-033 | "Clearing aborts ..." (clearing of the context or of the registry) | `[[Clearing]]` |
| TMP-018 | doc: aborted Updates "remain" (remain what) | `[[remain]]` in a doc-voice statement |
| TMP-032 | "Unlike UpdateWorkflowExecution" (contrast with TMP-031) | inside a span, not expressed |
| TMP-020 (pilot), TMP-016, TMP-021, TMP-027, TMP-036, TMP-038 | failure scenarios and reasons ("to avoid ...", "because ...") | `examples` / `rationale`, verbatim, not statements |
| all | everything that exists only in `detail` (TMP-008 state list, TMP-010 state chains, TMP-013 trigger list, TMP-030 ten-step order, TMP-026 test example, TMP-015 "only when request has no run ID") | not normalized (`detail_normalized: false`) |

Nothing went to `residual`. That is partly a property of the rules: `[[ ]]`, `UNPATTERNED:` and the side fields absorb what would
otherwise be residual, so "residual = 0" does not mean "everything is controlled".

Losses the format does not show: emphasis ("IS written", "NOT carried over"), contrast words ("instead", "whereas", "unlike", "likewise"),
and the causal reading of a chain (TMP-029).

## 6. Effort

No wall-clock time was measured (the normalizer is an automated agent working in one session). Rough shares of the work:
reading the rules a quarter, writing statements half, vocabulary and term tagging a quarter.
The linter passed on the second run (first run: one concept id with parentheses, `registry.clear()`).
Statements were written once; I did not do a second independent pass, so wording errors that the linter cannot see are likely in
a few percent of the statements. The slowest observations were TMP-029, TMP-030, TMP-031 and TMP-035 (lists and chains);
the fastest were the two-rule observations (TMP-007, TMP-006).
