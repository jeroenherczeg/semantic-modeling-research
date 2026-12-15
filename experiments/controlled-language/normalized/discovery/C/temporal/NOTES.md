# Normalizer C, repo `temporal`, discovery set (no-glossary variant)

Input: the 40 observations TMP-001 .. TMP-040. Rules followed as frozen (`FORMAT.md`, `controlled-language.md`,
`atomicity.md`, `ambiguity.md`, `NORMALIZER_GUIDE.md`). `terminology.md`, the glossary and other teams' output were not read.
The guide itself contains the pilot's statements for TMP-003 and TMP-015 as worked examples (and single pilot sids for
TMP-001, TMP-008, TMP-026 in the rule files). I could not avoid seeing them; my cut of those five observations is therefore
not fully independent of the rule designer's.

## Counts

| | |
|---|---|
| observations | 40 |
| statements | 222 (mean 5.55 per observation, min 2, max 12) |
| concepts in `local_vocabulary.jsonl` | 208 (816 term occurrences) |
| normalizable | full 36, partial 4 (TMP-013, TMP-015, TMP-039, TMP-040), none 0 |
| patterns | event 71, ubiquitous 57, conditional 45, formula 11, open-question 8, state 6, ordering 5, non-guarantee 5, table 4, source-note 3, invariant 2, definition 2, unpatterned 2, transition 1, authorization 0 |
| modalities | MUST 131, MUST NOT 24, OBSERVED 34, OBSERVED NOT 4, CAN 4, SHOULD 3, SHOULD NOT 1, MAY 1, NOT GUARANTEED 5, DEFINITION 2, UNKNOWN 8, NONE 5 |
| status_basis | inherited 193, stated 8, voice 8, unknown-obs-fact 7, uncertainty-default 6 |
| statements with assumptions / ambiguities / `[[ ]]` | 105 / 79 / 8 |
| residual / dropped items | 1 / 5 |
| linter | 0 errors, 2 warnings |
| verbatim coverage | mean 98 %, min 95 % |

Linter warnings, both accepted: `TMP-014.n5` and `TMP-027.n3` have no terms. Their only nouns are `request`, `messages`,
`events` (generic words, guide step 9.8) or sit inside an ambiguous segment.

## Judgment calls (honest count)

321 self-reported, mean 8.0 per observation, max 19 (TMP-029):

- 215 recorded entries in `assumptions` / `ambiguities`;
- 29 statements whose status is not inherited;
- 6 residual / dropped items;
- 71 split, merge, pattern or WHILE/IF/IN choices that another careful person could have made differently (my own estimate per observation, probably low).

Not in that number: the roughly 208 decisions on concept boundaries in the vocabulary (merge or keep apart), and the
choice of span boundaries.

## Where the rules were unclear, contradictory or did not fit

Ordered by how much they affect the result.

1. **Intended behavior that is not a goal: the `LIMITATION` door is too narrow.** `IS OBSERVED TO` with `intent = intended`
   is allowed only for a "documented shortcoming". Several intended observations state plain facts or consequences where
   `MUST` is false or odd but nobody calls them a limitation: TMP-012.n1 ("the Update was not persisted", the reason for a
   client rule), TMP-029.n7 ("the caller observes a delay"), TMP-022.n9 ("a speculative task is lost together with the
   registry"). I stretched `LIMITATION:` to cover them. Where I did not dare, the result is a strange obligation:
   TMP-017.n6 "the caller MUST time out on the caller's own deadline", TMP-002.n1 "payload MUST be held ONLY in server
   memory", TMP-002.n4 "A failure outcome MUST be distinct from a rejection". The rules need a modal for "this is how the
   design works, by intent, but it is a fact, not a requirement".
2. **Pointers to other observations in `conflicts` force a wrong relation type.** `ambiguity.md` 5.3 says: pointer to another
   observation gives `conflicts-with` (or `exception-of` for "qualifies / exception"). But the field is also used for
   "Asymmetry with TMP-005/TMP-006" (TMP-004), "See TMP-015" (TMP-039), "See TMP-017 ... that holds for worker-reported
   failure, not for this path" (TMP-016), where the two rules can both hold, which contradicts the definition of
   `conflicts-with` in `atomicity.md` 4. I followed 5.3; 5 of my 10 `conflicts-with` relations are not conflicts.
   Related: `atomicity.md` 5 says an exception that lives in another observation gets "a relation to the observation id"
   but names no type, and `exception-of` points the wrong way when the current observation is the *general* rule (TMP-001
   pointing to TMP-029). I used `conflicts-with` there.
3. **Behavior found in `conflicts` that is not a source voice has no status rule.** `uncertainty-default` exists for
   behavior claims in `uncertainty`; nothing for the `conflicts` field. TMP-020 ("dedup scope is a single run, so retries
   that cross a run boundary defeat it") gave two statements with inherited status. Similarly unclear: "evidenced by code
   comment only" (TMP-038) is not in the list of phrases that justify `stated`; is a code comment a source of intent or
   "code-only"? Kept inherited with a `STATUS` ambiguity. And "a functional test shows X" inside an `unknown` observation
   (TMP-039.n6) fits both `voice` (explicit, intended, `MUST`) and `unknown-obs-fact` (inferred, `IS OBSERVED TO`); the two
   give different modal keywords for the same sentence.
4. **Pattern is decided by keywords, so it does not follow what the observation says the rule is.**
   - TMP-036 is labelled "Concurrency invariant" by the observation, but without `ALWAYS/NEVER` it classifies as
     `ubiquitous`; adding `ALWAYS` would add a word.
   - A sequence of five guards (TMP-030) cannot be written with `BEFORE/AFTER` (binary); the order went into a ubiquitous
     statement that the linter does not see as `ordering`.
   - `before` / `after` inside a condition ("deadline expires before the requested stage is reached", TMP-011.n1) or with a
     duration ("times out after <timeout>", TMP-029.n3): uppercase would make the statement `ordering` although the order
     is not the rule. I kept them lowercase. The rules only mention lowercase "after" inside a quantity phrase. There is no
     keyword for "fires after a duration" (`WITHIN` is an upper bound).
   - `afterwards` must become `EVENTUALLY` (TMP-019.n3), which overstates the delay; the source probably means "right
     after, in the same operation".
5. **Concept id rule 3 contradicts the linter.** "The slug is that identifier, lowercased" gives `temporal/busy_workflow`,
   `temporal/request_id`; the linter's concept regex does not allow `_`. I replaced `_` by `-`
   (`temporal/busy-workflow`, `temporal/request-id-field`). Also `Registry.Clear()` had to lose its parentheses.
6. **One surface, one concept (case-insensitive) fights the domain.** In this repo `Admitted / Accepted / Completed` are
   Update *states* and `ADMITTED / ACCEPTED / COMPLETED` are lifecycle *stages* reported to callers; `Rejection` is a
   worker message and `rejection` is the act. Because the linter lower-cases surfaces, I had to write `stage ADMITTED`,
   `Rejection message`, `Acceptance message`, `Response message` in the statement text, i.e. add the words "stage" /
   "message" that the observation does not always have (TMP-008, TMP-011, TMP-012, TMP-022, TMP-031; recorded as
   assumptions where it mattered). In TMP-031.n5 the bare `COMPLETED` is left untagged for the same reason. Verbs that
   equal a term surface ("reset completedCount", TMP-025.n8, TMP-033.n5) had to be excluded by hand.
7. **"Do not merge" produces many near-duplicate concepts.** `caller`, `API caller`, `frontend caller`, `Update caller`,
   `UpdateWorkflowExecution caller`, `client`, `waiter` are seven concepts; `history.maxTotalUpdates`, `maxTotalUpdates`,
   `total limit`, `total-Updates limit` four; `completed count` / `completedCount`; `server-side soft timeout` /
   `server soft timeout`; `WorkflowExecutionUpdateAccepted event` / `UpdateAccepted event`. About 30 of the 208 concepts
   carry "possibly the same as ..." in their definition. The rule is followed; the vocabulary is not usable for finding
   contradictions across observations without a merge pass.
8. **Table versus list of independent pairs.** TMP-031 is a list of `input -> outcome` pairs under one trigger. I judged
   them not to be "mutually exclusive cases of one decision" and wrote 11 statements; a reader could defend one table.
   The rules give no test for "one decision". Conversely, nested cases (TMP-034: acceptance info, and within it "if the
   Workflow is no longer running") have no table form; I pulled the nested case out as separate statements.
   Table cells with several outputs (TMP-035.n3, first case) hide three effects in one statement.
9. **Table verb.** `<subject> MODAL <verb> BY CASE` forces one verb for all cases: TMP-016.n2 reads "MUST abort Updates BY
   CASE ... => the Update is not aborted".
10. **Labels that carry content.** `atomicity.md` 6 sends rule labels to `dropped`. But "Total Updates limit per workflow
    run:" (TMP-025) carries the scope, "Client obligation after a soft-timeout response:" (TMP-012) carries the trigger
    and a modality ("obligation" versus the sentence's "should"), "Concurrency invariant:" (TMP-036) carries the pattern.
    I kept those in spans; only 3 pure headings (TMP-023, TMP-024, TMP-026) and one summary sentence (TMP-011) were dropped. "Update resurrection:" (TMP-022) needed a `definition`
    statement that I had to compose myself from the first sentence, which is close to authoring.
11. **`UNLESS` on siblings when the exception is only implied.** TMP-002: the last sentence (payload already in an Admitted
    event after reset) makes n1 and n2 false as written, but the observation does not call it an exception. "A general
    statement without UNLESS that has a known exception is an error" pushed me to add `UNLESS` to n2 (assumption) and only
    an ambiguity to n1. TMP-001: the exception keeps part of the general rule (no Update event) and overrides another part
    (Workflow Task events), so `UNLESS` on n1 says too much; n7 repairs it.
12. **`[[ ]]` plus a mandatory modal keyword.** `ambiguity.md` 1 says an ambiguity must not be decided in the text, but every
    statement needs exactly one modal keyword, so a `MODALITY` ambiguity can never be left open in the text
    (TMP-037.n6 "may exceed": I kept `MAY`; TMP-004.n2, TMP-018.n2, TMP-022.n6, TMP-036.n3 "cannot": I wrote `MUST NOT` /
    `IS OBSERVED NOT TO` and flagged).
13. **`is NOT preserved` / `is not strictly on`**: non-guarantee or `IS OBSERVED NOT TO`? "keep the polarity of the source"
    does not decide between them (TMP-027.n4, TMP-024.n6). I used non-guarantee.
14. **Open questions outside `unknown` observations** (TMP-005.n8, TMP-018.n5, TMP-025.n10) need `epistemic = unknown`, hence
    a non-inherited basis; I used `stated`. Their `intent` stays `intended` by inheritance, which is meaningless for a question.
15. **`detail`.** Behavior that is only in `detail` is not normalized, by rule. For this repo that drops real content,
    e.g. TMP-015 "retry lands on the new run only when the request has no run ID", TMP-036 "lock must be released before
    the AddWorkflowTask call", TMP-030 (the detail's order list has four more guards than the claim). Each record's
    `notes` lists what was left.
16. **Escape statements and terms.** Not said whether `UNPATTERNED:` / `SOURCE NOTE:` get `terms`. I gave them none
    (automatic matching inside verbatim source text produced wrong hits such as "history" in "history handler").

## What I could not normalize safely

- TMP-013.n4: "expected to be retried internally (history handler, history client in frontend, SDK or user client)":
  prediction about several actors, two of them external. `UNPATTERNED`.
- TMP-015.n7: code comment "the SDK will retry the API call". `UNPATTERNED`.
- TMP-040: "which may make their sort position irrelevant": speculative derivation, `residual`.
- TMP-039, TMP-040: core is an open question; `partial`.
- Low-confidence or lossy renderings that are patterned but that I would not trust without review:
  TMP-002.n4 (conceptual distinction as MUST), TMP-014.n5 (`[[the same failure]]`), TMP-016.n1 (`[[all Updates]]`
  contradicts the third table case), TMP-017.n6 and n7, TMP-019.n3 (EVENTUALLY), TMP-023.n8 (hedged "appear to"),
  TMP-024.n5 (formula for an "approximate" size), TMP-029.n8 and n10 (unresolved "this" and "the task"),
  TMP-033.n4/n5 (`[[Clearing]]`), TMP-035.n3 (four-case table with an undefined "different request ID").
- Rationale and example fields hold facts that are not statements: TMP-002.n5 (an Admitted event already holds the
  payload), TMP-008.n2 (Registry may be cleared and recreated by a retry after send), TMP-016.n1 (retries would exhaust
  and surface as Unavailable), TMP-018.n5 (NewRegistry re-aborts accepted Updates of closed workflows), TMP-020.n2
  (two failure scenarios). A consumer who reads only `text` loses them.

## Method and effort

- Each observation was read and cut by hand; all statement texts, spans, relations, flags and record notes are hand-written
  (scratch: `/tmp/claude-1000/s/129898598010/scratchpad/norm_C_temporal/`, files `p1.py` .. `p4.py`).
- A small script fills only bookkeeping: `pattern` and `modality` are computed with the linter's own `classify` /
  `modality_of` (the rules say both are functions of the text), `decisions` is summed from the recorded entries plus my
  per-observation split count, and `terms` are found by longest-match of the surfaces of the hand-written vocabulary
  (`vocab.py`) against each text, outside double-quoted literals. Consequence: term annotation is consistent but I did
  not confirm each of the 816 occurrences one by one; I checked the untagged remainder of every statement once.
- One pass, no second reviewer. Rough effort: one working session; about 60 % on writing statements, 25 % on the
  vocabulary, 15 % on rules reading and linting. The linter passed on the first run except for nothing structural
  (two "no terms" warnings); three small text / vocabulary fixes followed from my own review.
