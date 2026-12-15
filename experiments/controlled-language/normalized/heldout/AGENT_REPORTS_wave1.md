

---
## agent result: v2:17745f731b8cb3242c67f1c456158227d81dcf98a032ffa31fa9908a556b968a

The three glossaries and the notes file are written; lint reports 0 errors and 0 warnings in these files. The only lint error is the missing `VERSION.json`, which the lead generates.

## Counts

| | calcom | outline | medusa |
|---|---|---|---|
| contexts | 1 (`slots`) | 1 (`documents`) | 1 (`checkout`) |
| terms | 76 | 94 | 98 |
| actor | 7 | 9 | 8 |
| permission | 0 | 17 | 0 |
| entity | 17 | 13 | 26 |
| attribute | 7 | 7 | 8 |
| state | 8 | 10 | 14 |
| setting | 15 | 0 | 3 |
| constant | 6 | 9 | 5 |
| quantity | 7 | 1 | 6 |
| operation | 9 | 19 | 11 |
| event | 0 | 4 | 10 |
| outcome | 0 | 5 | 7 |
| approved | 62 | 83 | 82 |
| ambiguous (overloaded / undetermined) | 12 (5 / 7) | 10 (7 / 3) | 14 (6 / 8) |
| conflicting | 2 | 1 | 2 |
| aliases | 40 | 41 | 42 |
| `distinct_from` | 29 | 31 | 34 |
| `may_mean` | 14 | 21 | 14 |
| `related` | 17 | 9 | 1 |
| `state_of` | 11 | 15 | 15 |
| `subtype_of` | 9 | 3 | 6 |
| `conflicts_with` | 0 | 1 | 0 |
| `synonym` / `homonym` / `alias_of` | 0 | 0 | 0 |

- **Coverage:** all 45 observations are cited by at least one term; 148 of the 268 terms have exactly one evidence id.
- **Judgment calls:** about 41 (context cuts 3, kind 11, merge/split 10, status 9, granularity 5, naming 3).
- **Repo lookups:** four read-only greps, nothing executed.

## Overloaded words (18 disambiguation entries)

- **calcom:** `interval`, `rolling window`, `limit`, `period`, `time zone`.
- **outline:** `published`, `deleted`/`delete`, `member`, `update`, `restore`, `unarchive`, `documents.empty_trash`.
- **medusa:** `pending`, `captured`, `pending_authorization`, `requires_more`, `completed`, `lock timeout`.

## Rule gaps and what I chose

1. **R4.2 normalization collapses a code identifier onto a prose phrase.** calcom `ROLLING_WINDOW` (enum value) and "the rolling window" (said of period type ROLLING) become one surface; same for medusa `lock_timeout` and "lock timeout". The disambiguation entry owns both spellings, so the candidate cannot carry its own identifier as an alias.
2. **Enum values of a setting or field have no kind.** I treated them three ways: `state` of the event type (calcom scheduling and period types), `event` (medusa webhook actions), and not minted (calcom limit units).
3. **Collective words** ("buffers", "campaign budget", "intermediate events"). I used an approved umbrella term with `subtype_of` members, or one term with both spellings as aliases; a disambiguation entry would force a false `ambiguous` mapping.
4. **Roles of entities relative to a query or relationship** (requested vs booked event type, parent, descendant). Modeled as `entity` with `subtype_of`.
5. **Feature gate** (calcom `checkRestrictionScheduleEnabled`). Modeled as a `constant` with status `conflicting`.
6. **One word for an operation, its ability and an event** (outline). Section 8 does not list operation vs permission. I made disambiguation entries where both terms exist; other abilities got a qualified name and the bare verb is left unowned. The 2.2 floor produced 15 ability terms from one observation.
7. **Outcomes known only by a status code.** Named `403 rejection` and similar; the "same class of causes" criterion is not strictly met.
8. **Conflicts about a value or behaviour, not a definition** (CAL-018, CAL-040, OUT-032, MED-008). I attached each to the term containing the disputed value; for MED-008 I had to invent the name `payment not required`.
9. **Comment-vs-code conflict with no term to carry it** (CAL-033, MED-029). Recorded in notes or as `ambiguous/undetermined`.
10. **`may_mean` on an `undetermined` term.** 2.1(5) prescribes it, the linter requires it only for `overloaded`; used once (medusa `shopper`).
11. **Term evidenced only by a reference to an unsampled observation** (calcom "reserved slot" via CAL-016). Minted with the citing observation as evidence.
12. **Complementary state** (outline "published document", defined only as not-draft). Minted.
13. **Alias attestation scope is unspecified.** I accepted any observation field, so some aliases are observer shorthand from `detail` or `hard_to_model`, not project wording.
14. **Setting or constant with a unit but no value.** R5.1 does not say whether it may be `approved`; I kept it approved.
15. **Actor vs event** (medusa provider webhook). R5.4 gives no preference; I chose actor.
16. **`homonym` and `synonym` are unusable under the one-context default.** Every same-word pair went through R4.3.

## Constructs the rules do not cover

- Derived state from several independent timestamps, with product states that have no term.
- Policies defined as formulas over other policies, and state-by-ability matrices.
- One endpoint with modes selected by state or by request shape.
- Pipelines: step order, parallel groups, hooks, compensation.
- Lookup tables and precedence lists as values.
- Rules that hold on only one path (read vs write, subscriber vs direct call).
- Parameters crossed between two entities (buffers of booked and requested event type).
- Tagged-union responses where an error arrives as HTTP 200.
- Locks, lock TTLs, transaction preconditions, event priority.
- A documented absence of an invariant, and open questions.
- Test fixture numbers.
- Edition-dependent behaviour (stubbed gate in the open-source snapshot).

Files are in `/home/jeroen/code/protoku/atlas/semantic-modeling-research/experiments/controlled-language/glossary/heldout`:
- calcom.json
- outline.json
- medusa.json
- NOTES_calcom.md

Generator scripts are in `/tmp/claude-1000/s/129898598010/scratchpad/hgloss_calcom/`.

---
## agent result: v2:1f56610ca67ad76050bdf3d5d097f508c7ec0d4ad2db42b66ae945c1160cbdc9

The three glossaries and the notes file are written; the linter reports 0 errors and 0 warnings for them. Its only error is the missing `VERSION.json`, which I did not write, as instructed.

## Counts

| | redis | fastapi | sentry |
|---|---|---|---|
| contexts | 1 (`expiry`) | 1 (`dependencies`) | 2 (`issues` 113 terms, `api` 20 terms) |
| terms | 70 | 54 | 133 |
| aliases | 90 | 68 | 148 |
| approved | 61 | 46 | 113 |
| ambiguous (overloaded / undetermined) | 7 (6 / 1) | 8 (5 / 3) | 17 (9 / 8) |
| conflicting | 2 | 0 | 3 |
| relations total | 115 | 77 | 229 |

Terms by kind:

| kind | redis | fastapi | sentry |
|---|---|---|---|
| actor | 5 | 3 | 6 |
| permission | 0 | 0 | 0 |
| entity | 4 | 20 | 13 |
| attribute | 6 | 0 | 27 |
| state | 10 | 6 | 28 |
| setting | 4 | 5 | 2 |
| constant | 7 | 4 | 9 |
| quantity | 7 | 2 | 9 |
| operation | 21 | 9 | 25 |
| event | 2 | 0 | 12 |
| outcome | 4 | 5 | 2 |

Relations by kind (no `synonym`, `conflicts_with` or `alias_of` in any file):

| relation | redis | fastapi | sentry |
|---|---|---|---|
| distinct_from | 46 | 36 | 130 |
| related | 40 | 17 | 19 |
| may_mean | 19 | 14 | 33 |
| state_of | 6 | 6 | 30 |
| subtype_of | 4 | 4 | 9 |
| homonym | 0 | 0 | 8 |

## Overloaded words (disambiguation entries)

- **redis (6):** TTL, exists, now, expire, DEL, expired.
- **fastapi (5):** dependency, request, cache, lifespan, scope.
- **sentry (9):** resolved, ignored, unresolved, status, new, regressed, archived forever, count, window.
- **One field with two meanings (R4.4):** sentry `has_reappeared`, as a raw field plus two meaning terms.
- **Conflicting terms:**
  - redis `StateLogicallyExpired` — strict vs non-strict comparison at now == expire time.
  - redis `FastCycleMinInterval` — 2x in code vs 1x in the comment.
  - sentry `EscalatingForecast` — daily value in code vs "weekly forecast" in UI text.
  - sentry `HourlyEventCount` — clock hour vs "last hour".
  - sentry `api:RequestStatusResolvedInNextRelease` — the choice table maps it to UNRESOLVED, the handler resolves.

## Rule gaps hit and what I chose

1. **Case carries meaning but R4.2 lower-cases surfaces** (`EXPIRE`/expire, `DEL`/`del`, `RESOLVED`/resolved, `ARCHIVED_FOREVER`/archived-forever). I followed the rule: the bare word became a disambiguation entry and candidates got qualified names. This accounts for about half of the 20 entries, and an unambiguous upper-case identifier can no longer be an alias.
2. **Underscore vs camelCase asymmetry in R4.2.** `in_release` collides with the prose "in release", but `inRelease` does not. I dropped the prose aliases and used `distinct_from` instead of `homonym` across contexts.
3. **Kind of a disambiguation entry whose candidates differ in kind.** I used the kind of the most frequent candidate, which distorts the kind counts.
4. **Declaration-time API parameters** (fastapi `use_cache`, `scope`, `max_concurrency`, `dependency_overrides`) are neither setting nor constant. I chose `setting`.
5. **Enumeration values of an input** (request status values, scope values) have no kind. I chose `state`, and `attribute` for statusDetails keys.
6. **Groups of operations** (EXPIRE family, reopening, manual resolution) do not fit the "same entry point" criterion. I minted the group as an operation with `subtype_of` members.
7. **Literals that are outcomes** (TTL -2/-1, HTTP 400/422) have no `value` field. I handled them inconsistently across the three repos and left that visible.
8. **Test numbers and version numbers.** Test fixture values are not minted; the FastAPI versions 0.106.0, 0.118.0 and 0.121.0 are constants with unit "FastAPI version". The rules have no version-scoped definition.
9. **No threshold for when a common word counts as overloaded.** I made an entry only where an observation leaves the meaning open or itself says the word has two meanings. Left out: `function`, `escalating`, `pending`, `cutoff`, `valid`.
10. **Evidence of sameness (2.1(5)).**
    - Applied literally, it forces splits: redis `primary` as an ambiguous term pointing to `Master`, fastapi `route declaration` vs `dependency registration`, sentry `outbound status sync` vs `integration status sync`.
    - I merged on thin evidence elsewhere: `replication link`, `startup cache`/`lifespan state`, `Group`/`issue`, `archived`/`IGNORED status`.
    - The rule does not say whether a claim-plus-quote pairing counts as sameness.
11. **Negated and complement states.** Some are minted (`valid key`, `non-volatile key`, `non-yield dependency`, `snooze still valid`) and some are not.
12. **`conflicting` vs `approved` when one source is vague.** The redis `expired` keyspace event is approved with the code reading; a second author could choose conflicting.
13. **A state whose truth depends on the evaluator.** Redis "expired" differs for the master client and an ordinary client; I kept one term with a note.
14. **Setting vs derived value when only the derived number is observed** (fast-cycle duration). I used a constant with `scope: "at default effort"` plus a setting taken from the repo; `value` cannot hold a formula.
15. **Constant with no number in the observation** (acceptable-stale threshold). Value and unit are read from the repo and cited.
16. **Which observation fields count as evidence or alias attestation.** I used all of them (`uncertainty`, `detail`, `hard_to_model`, `conflicts`) and flagged terms that rest only on those.
17. **References to observations outside the sample** (FA-004/006/020, SEN-001/016/027/028). The affected terms are `ambiguous`/undetermined or not minted.
18. **Context cut.** The layer test gave sentry a second context; it would also pass for fastapi and redis, where I did not split.
19. **Inflection vs literal attestation of aliases.** I dropped five natural but unattested spellings.

## Constructs the rules do not cover

- Command-to-command rewriting in redis propagation.
- Stated but unenforced invariants (sentry status/substatus rule); not minted.
- Ordering constraints (fastapi exit code vs response vs background tasks).
- Stateful feedback rules and approximate checks with a soundness bound.
- Version-dependent behaviour.
- Programmer-error exceptions at declaration time.
- Absent guarantees (self-deadlock, unbounded reclamation delay).
- Emergent states with no name in the project (sentry IGNORED/UNTIL_CONDITION_MET without a snooze row).
- Flags on a transient pipeline job.
- Parallel record vocabularies written by one transition (substatus, GroupHistory, activity, signal).
- Node roles that change over time.
- Test artefacts.

## Judgment calls

21 are marked in term notes (redis 8, fastapi 8, sentry 5). Including unmarked decisions of the same nature, my estimate is about 55 (redis about 17, fastapi about 14, sentry about 24); I did not keep a running tally.

## Limits

- Coverage of "every concept in two or more observations" was not checked mechanically. Likely omissions are listed in the notes file.
- Alias attestation was a normalized substring match over all observation fields, which can accept a spelling that only occurs inside a longer word.
- Five term names are mine rather than the project's; each is marked in its notes.
- The sentry clone was not opened, so sentry definitions rest on the observations alone.
- Five terms rest partly on the repo clone (four redis, one fastapi alias), each cited in notes as "from repo: ...".

Files are in `/home/jeroen/code/protoku/atlas/semantic-modeling-research/experiments/controlled-language/glossary/heldout/`:
- `redis.json`
- `fastapi.json`
- `sentry.json`
- `NOTES_redis.md`

Generator scripts are in `/tmp/claude-1000/s/129898598010/scratchpad/hgloss_redis/`.

---
## agent result: v2:03ab3ff71a519a10186ac81a420aeef53ea416a084c75fce5a086fed5b74f248

Both repos are normalized and lint clean (0 errors); outputs are in `/home/jeroen/code/protoku/atlas/semantic-modeling-research/experiments/controlled-language/normalized/heldout/calcom/` and `.../outline/`, each with `statements.jsonl`, `observations.jsonl`, `local_vocabulary.jsonl`, `failures.jsonl` and `NOTES.md`.

## Per repo

| | calcom | outline |
|---|---|---|
| observations | 15 | 15 |
| statements | 76 (mean 5.1, min 3, max 9) | 109 (mean 7.3, min 3, max 14) |
| concepts | 104 | 104 |
| linter | 0 errors, 0 warnings | 0 errors, 1 warning |
| normalizable full / partial / none | 13 / 2 / 0 | 13 / 2 / 0 |
| partial observations | CAL-009, CAL-033 | OUT-001, OUT-036 |
| judgment calls (self-reported) | 155 (mean 10.3, max 22) | 183 (mean 12.2, max 24) |
| failures lossy / awkward / cosmetic | 4 / 15 / 2 | 0 / 19 / 7 |
| verbatim coverage | mean 98%, min 96% | mean 98%, min 97% |

The one warning is `OUT-001.n6: no terms`: the statement is `[[The three]] MUST be orthogonal.`, whose only noun phrase is the ambiguous segment.

Why the four are partial:
- **CAL-009:** the "Contrast with CAL-016" sentence went to `residual`.
- **CAL-033:** one `UNPATTERNED:` statement for a comment's justification.
- **OUT-001:** one `UNPATTERNED:` statement for "A document has no stored lifecycle status".
- **OUT-036:** the core is an open question.

## Judgment calls another normalizer could make differently

- **SOURCE NOTE versus `normalizable`:** `controlled-language.md` §6 says a SOURCE NOTE makes an observation at most partial; guide step 10 and the linter do not. I followed the guide and linter, so CAL-034, CAL-040 and OUT-020 are full; under §6 they would be partial.
- **Open question that is not the core:** CAL-015 and CAL-029 stay full.
- **OUT-001.n1:** I used the escape; a normalizer who writes MUST NOT gets full.
- **Status from uncertainty text:** phrases like "code-only", "inferred from …", "unit-tested" were taken as `stated` status (23 statements). Other behaviour sentences in `uncertainty` got `uncertainty-default` (14), which lowers some plain-fact sentences to inferred.
- **Code-comment voice:** ambiguity.md §4 lists only doc/test/spec. I wrote a descriptive comment as observed (CAL-015.n8), a comment stating a need as MUST (CAL-033.n5), and a should-comment as SHOULD (OUT-007.n4).
- **WHILE versus IF:** settings are WHILE; CAL-015's "while the count … is below seatsPerTimeSlot" is IF, against the source's own word.
- **Authorization with conditions:** written `MUST allow an actor TO … ONLY IF <conjunction>` (OUT-007, OUT-020), which stretches the pattern; conjunctions are not split, and nested AND/OR uses parentheses the rules do not define.
- **Rewritten modality:**
  - OUT-032.n3 "does not purge the whole team trash" is a non-guarantee, because a prohibition would be false when everything qualifies.
  - "asynchronous" became `MUST EVENTUALLY`.
  - "can be edited" and "accept an optional" became MAY.
  - "cannot" about abilities became `MUST NOT allow`.
- **Examples with a derivation word:** CAL-003's "therefore starts at 07:22" is kept in `examples`, not as a consequence statement.
- **Concepts not merged (guide step 9.7 applied literally):** ROLLING / ROLLING_WINDOW, deleted / trashed / soft-deleted / destroyed, descendant / child, reason / deprecatedReason and similar are separate ids with "possibly the same as"; this inflates the counts.
- **Term tagging:** surfaces were tagged from a hand-written list. "deleted" is tagged as a state only where used as one, and not in the trigger "WHEN a document is deleted" or inside quoted literals.

## Constructs the language could not express or forced awkwardness on

**Lossy (calcom, 4):**
- **CAL-009:** the re-anchoring effect is carried only by paired example series, so the checkable content sits in `examples`.
- **CAL-018:** a hedged doc voice ("typically expire after 10 minutes") is forced into MUST with an ambiguous segment.
- **CAL-033:** a comment's rationale that is a prediction about another actor becomes UNPATTERNED.
- **CAL-040:** implemented but unreachable behaviour has no modality; "contain logic to" statements describe code, not behaviour.

**Awkward (34):**
- **Missing modal or modality:**
  - structural absence in an intended observation (OUT-001);
  - unreachability, "cannot execute" (CAL-040);
  - "must" as a condition on a result (CAL-021) or as practical necessity (OUT-036);
  - "does not do X entirely" (OUT-032);
  - an admitted gap between a comment and the code beside it (CAL-033).
- **Structure the syntax lacks:**
  - nested quantifiers and set expressions (CAL-021);
  - nested boolean conditions (OUT-018, OUT-020);
  - fallback or precedence chains (CAL-003, CAL-034);
  - a set-relative quantifier over a batch (OUT-030);
  - an ability matrix per state (OUT-013);
  - one endpoint with several behaviours and a missing cell (OUT-022);
  - per-conjunct status inside an unsplittable conjunction (OUT-007).
- **Relative truth:**
  - viewer-relative bound (CAL-029);
  - requester-relative truth (CAL-015);
  - snapshot or edition-relative truth (CAL-040);
  - entry-point-dependent conflict and reachability (OUT-007);
  - a mode selected by request shape with no name, giving a 23-word prefix repeated in four siblings (OUT-015).
- **Time and order:**
  - a lower-bounded time trigger with only a best-effort upper bound (OUT-031);
  - a race window derived from an order (OUT-030);
  - "while <count comparison>" (CAL-015).
- **Composition:**
  - over-approximation plus compensating filter (CAL-028);
  - an invariant maintained by two code paths (OUT-035);
  - a non-reversible effect reachable only as a scoped observed-not (OUT-010);
  - "without X" manner phrases (OUT-031).
- **Sources and cross-references:**
  - UI text as a voice (OUT-032);
  - a rule given by analogy with a telegraphic list (OUT-020);
  - a worked example introduced by "therefore" (CAL-003);
  - a negative search result on an unnamed path (CAL-036);
  - a "Contrast with" relation to another observation (CAL-009).

**Cosmetic (9):**
- concept ids cannot contain `_` although guide 9.3 says to use the lowercased identifier (CAL-018);
- the SOURCE NOTE rule conflict (CAL-034);
- cross-references to OUT-024 and OUT-028, which are not in the held-out sample, so the linter rejects the relation; the ids went to `see_also`. The same held for CAL-016, recorded under CAL-009's awkward failure;
- "deepest first" (OUT-018) and "must first" (OUT-022) do not fit the ordering pattern;
- alternative status codes "403 or 404" (OUT-015);
- a two-way value mapping with an unstated third case (OUT-014);
- a dead clause in code, expressible only as SOURCE NOTE (OUT-020).

`detail` was not normalized (`detail_normalized: false`). Properties named only in `hard_to_model` (hidden invariants, compositions) were not written because they are not in the claim.

The generator scripts are in `/tmp/claude-1000/s/129898598010/scratchpad/hnorm_calcom/` (`lib.py`, `calcom.py`, `outline.py`). They number sids, check that every span is verbatim, compute pattern and modality with the linter's own functions, and tag terms; the statement texts were written by hand from each observation. No file outside the two output folders and the scratch folder was modified, and no `.md` write was refused.

---
## agent result: v2:19d75c3d7cd449b5f0b8d22fe045df2001e0a237595fb3474a8dd0c4df800942

Both repos are normalized and lint clean (0 errors, 0 warnings).

| | fastapi | sentry |
|---|---|---|
| Observations | 15 | 15 |
| Statements | 72 (mean 4.8, max 8) | 121 (mean 8.1, max 17) |
| Concepts (local vocabulary) | 87 | 152 |
| Linter | 0 errors, 0 warnings | 0 errors, 0 warnings |
| Verbatim coverage | mean 98%, min 97% | mean 98%, min 96% |
| Normalizable full / partial / none | 13 / 2 / 0 | 13 / 2 / 0 |
| Judgment calls (self-reported) | mean 7.7, max 15 | mean 12.6, max 33 |
| Failures lossy / awkward / cosmetic | 3 / 12 / 10 (25) | 4 / 22 / 6 (32) |

Partial observations:
- **FA-023:** the remark that scope rule FA-011 keeps two orders consistent went to residual.
- **FA-029:** "changed three times" went to residual.
- **SEN-002:** the TODO stating an intent to raise ValueError later is an `UNPATTERNED:` statement.
- **SEN-006:** the core is an open question, and the researcher's "I assume ..." is `UNPATTERNED:`.

## Constructs the language could not express

Lossy (content only in residual, an escape statement, or a side field):
- **Planned future behavior:** a TODO's intent has no modality; MUST would assert a present obligation (SEN-002).
- **Researcher's unverified assumption with a hypothetical consequence** (SEN-006).
- **History of a rule over versions:** "changed three times", "reverted", "added in 0.121.0", and "very similar to pre-0.106" (FA-029).
- **Rule about the interplay of other rules:** "FA-011 keeps this consistent" (FA-023).
- **Evaluative property with a motive:** "deliberately over-long" survives only as rationale (SEN-012).
- **Boundary given only by a test example:** the 59/60-minute case stays in `examples` because examples may not be generalized (SEN-031).

Awkward (expressed, but strained):
- **Orders beyond two events:** three-element orders were cut into adjacent pairs (FA-009); reverse/LIFO order over a set cannot use the ordering pattern at all (FA-014, FA-023).
- **Version-dependent truth:** `IN versions ...` with MUST reads as a present obligation for superseded versions, and open-ended bounds needed `[[ ]]` (FA-029).
- **Qualifications found only in `uncertainty`:** they had to be folded into an explicit statement as UNLESS or IN, mixing two statuses (FA-001, FA-023).
- **"This holds for X":** a sentence about the scope of earlier statements forced duplicating them (FA-027).
- **Hypotheticals:** "would be called", "would behave like", "would be stripped under -O" became IS OBSERVED TO plus a MODALITY flag, though nothing was observed (FA-007, FA-037, SEN-010).
- **Intermediate strengths:** "may only" (FA-012), "approximate by design" (SEN-012), "best-effort" (SEN-032), and a liveness hazard where the request never completes (FA-041).
- **Aspirational invariant:** stated and monitored but not enforced (SEN-002).
- **Unverified outside knowledge:** "general Django behavior, not verified in this repo" fits none of explicit / inferred / unknown (SEN-002).
- **Emergent behavior from composing rules**, and a blind spot where two rules each defer to the other (SEN-010, SEN-015).
- **Exactly-once side effects tied to winning a compare-and-set race**, an approximate "~5 s" window, and an acknowledged non-atomic race (SEN-026, SEN-030).
- **Verbless effect lists:** "on success: X, Y, Z" became seven "the outcome MUST include ..." statements (SEN-030).
- **Bounded batch loop** with a continuation condition, kept as one parenthesis (SEN-030).
- **Variant enumeration** where one variant has no stated selector, so no table (SEN-022).
- **Store-then-immediately-convert** short-circuits, and dependencies on a feature flag or a time-varying predicate without values (SEN-023).
- **One intent with several encodings** at different layers (SEN-006).
- **Voice fragments and trailing quantifiers:** a UI-text fragment had to become a standalone voice statement (SEN-015); a trailing quantifier has unclear scope (SEN-032).
- **"Contrast with" another observation:** no relation type fits (FA-016).
- **One surface, several quantities:** "count" means three different things across SEN-012/014/015 but must map to one concept.

Cosmetic:
- **Keyword collisions:** source capitals such as "AFTER" collide with controlled keywords (FA-016); "always" under a trigger would flip the pattern to invariant (FA-024).
- **Headings that carry scope or timing** (FA-009, FA-037).
- **Phrases with no clean mapping:** "regardless of <noun>" versus EVEN IF (SEN-005), "even though" (FA-035), "only once" versus AT MOST / EXACTLY ONCE (FA-001), "scheduled asynchronously" versus EVENTUALLY (SEN-015).
- **Nested if/else inside a table cell** (SEN-005).
- **UNLESS repeated on seven siblings** (SEN-014).
- **Term-id collisions:** the class `Request` collides with the generic word (FA-012); request value `status=unresolved` and stored UNRESOLVED get the same id (SEN-005).
- **Relation targets outside the sample** are rejected by the linter, so they are `see_also` only: FA-004/006/011/020 and SEN-001/004/007/016/027/028/034.

## Main judgment calls

- **Declaration-time properties** are written as IF; a scope value is WHILE in FA-009 but sits in the IF clause or subject elsewhere, following each observation's sentence.
- **State changes** ("becomes UNRESOLVED/...", "reopened as ...") are plain event statements, not the transition pattern, because the from-state is only loosely named.
- **Tables** are used twice: SEN-005, and SEN-023 where "base case" is written as OTHERWISE (an assumption).
- **Behavior claims in `uncertainty`** became their own statements: 31 across both repos, with status `stated` or `uncertainty-default`.
- **Source voices** are separate statements: UI text, code, a code comment and a TODO (SEN-015, SEN-022, SEN-030, SEN-002).
- **LIMITATION** is used for FA-041 (documented hazard) and SEN-012.n1 ("approximate by design"); the latter is a stretch.
- **Confidence** is medium whenever any assumption or ambiguity is recorded (52 of 72 fastapi, 79 of 121 sentry), which is stricter than the rule requires.
- **`detail` was never normalized** (`detail_normalized: false`); several details hold content the claim lacks.
- **Bookkeeping was scripted:** texts, spans, relations and flags were written by hand per observation; pattern, modality, term tagging and decision counts were computed by a scratch build script that uses the linter's own `classify` / `modality_of`.

Files are in `/home/jeroen/code/protoku/atlas/semantic-modeling-research/experiments/controlled-language/normalized/heldout/`, with the same five files under `fastapi/` and `sentry/`:
- statements.jsonl
- observations.jsonl
- local_vocabulary.jsonl
- failures.jsonl
- NOTES.md

The build scripts are in `/tmp/claude-1000/s/129898598010/scratchpad/hnorm_fastapi/` (`lib.py`, `fa.py`, `sen.py`).

---
## agent result: v2:291bbc02800cd867a904be337012ded660e0f994b12d1d89077e90fa676a975c

Both repos are normalized and pass the linter with zero errors; all five output files per repo were written, including `NOTES.md`.

| | medusa | redis |
|---|---|---|
| Observations | 15 | 15 |
| Statements | 95 (mean 6.3, range 3–11) | 91 (mean 6.1, range 3–9) |
| Local concepts | 152 | 113 |
| Linter | 0 errors, 0 warnings | 0 errors, 1 warning |
| Normalizable full / partial / none | 14 / 1 / 0 | 15 / 0 / 0 |
| Judgment calls (self-reported) | 167 (mean 11.1, max 22) | 134 (mean 8.9, max 24) |
| Failures lossy / awkward / cosmetic | 1 / 11 / 9 | 0 / 7 / 6 |
| Residual / dropped | 0 / 1 heading | 0 / 2 headings |
| Verbatim coverage | mean 98%, min 96% | mean 98%, min 97% |

- **Redis warning:** RED-015.n1 keeps the idiom "on its own", which contains a pronoun; I accepted the warning and logged it as a failure.
- **Partial observation:** MED-029, because its core is a hedged derivation ("read literally, means") plus two open questions.
- **Escapes:** no `UNPATTERNED:` or `SOURCE NOTE:` statements were written.
- **`detail`:** behaviour that appears only in `detail` was not normalized (guide step 1); what was left is listed per record in `detail_left`.

## How the files were made
I wrote every text, span, flag, status and vocabulary line by hand from `claim`, `uncertainty` and `conflicts`. A scratch script did the bookkeeping: sid numbering, `pattern` and `modality` computed with the linter's own functions, span verification, and term tagging from my hand-written surfaces. I reviewed the tags on short surfaces and removed the wrong ones (verbs and literals such as "lock", "read", `CLIENT PAUSE`).

## Judgment calls another normalizer could make differently
- **Code-only clauses in intended observations:** these became separate `IS OBSERVED TO` statements with `status_basis = stated` (MED-008, 010, 013, 016, 028; RED-009, 014, 017, 024, 029). Where the clause could not be separated, the MUST statement carries a `STATUS` ambiguity.
- **MED-011 (documented negative requirement):** the absent checks are `IS OBSERVED NOT TO` with `LIMITATION`; the documented positive mechanics stay `MUST`.
- **Lists kept whole:** the MED-015 copied-field list and the MED-016 parallel group are one statement each, and test-asserted members were not upgraded to MUST.
- **Tables:** three only (MED-028 responses, RED-014 rewriting, RED-029 GETEX propagation). RED-002 (three code paths) and RED-031 (cases a–d) were written as separate statements instead.
- **Node role:** "On a master / on the replica" is written `IN a master,` rather than `WHILE the server is a master`; the choice changes the computed pattern.
- **RED-001:** the two test scenarios are statements with their fixture values, not `examples`, because the "stay counted in DBSIZE until a read" behaviour appears nowhere else.
- **Coverage caveats:** all test-coverage sentences went to `uncertainty_notes`.
- **Cross-references:** MED-035 cites MED-001, which is not in the sample, so it is in `see_also` only. RED-012 has a relation to RED-009.
- **Confidence:** `high` only when a statement has no ambiguity and only clear REFERENT / SYNONYM / LIMITATION assumptions.

## Constructs the language could not express
**Lossy (1)**
- MED-008: a predicate whose parts have different status. The documented condition is narrower than the code-only inequality, and one MUST statement overstates the wider part.

**Awkward (18)**
- An exception with weaker status than its rule: `UNLESS` cannot carry its own status (MED-010).
- A documented absence of a check or invariant has no modal (MED-011).
- A field mapping between two aggregates with per-member status (MED-015).
- A partial order with a parallel group: `CONCURRENTLY` does not fit (MED-016).
- Reliance on compensation after a mid-workflow failure (MED-022).
- Source "must" while intent is observed (MED-025).
- Properties over all interleavings, "serialized" and "converge on one order" (MED-025, MED-035).
- An eventual effect that depends on an external event, with no deadline or guarantee (MED-027).
- A hedged derivation (MED-029).
- A rule that is the composition of two layers and holds for one entry path only (MED-037).
- Behaviour given only as a test scenario with fixture values (RED-001).
- Rules that differ per code path and clock, with an inconsistency that is not a source conflict: no relation type fits (RED-002).
- "I found no stated rule" yields a non-guarantee about the sources, not behaviour (RED-015).
- Stateful history-dependent rules and a recurrence formula (RED-021).
- A config × nesting × flag matrix against the one-dimensional `BY CASE` (RED-024).
- A necessary "only if" inside a table case (RED-029).
- Passage of time as a modification relative to a remembered state: no trigger for `WHEN` (RED-031).

**Cosmetic (15)**
- Free-choice "any" versus `ANY` = at least one (MED-022, MED-037).
- "Regardless of how many" does not fit `EVEN IF` (MED-025).
- Precedence of overlapping conditions (MED-029).
- "The same state" pointing at a sibling statement (MED-035).
- Nested quantifiers for a subset relation (MED-013).
- Node role as scope (RED-009).
- A comparison between two rules as the framing (RED-012).
- Truth that depends on the caller (RED-017).
- A trigger after the end of a state is forced into `ordering` by `AFTER` (RED-025).
- Timing tied to an unbounded internal moment (RED-035).
- The pronoun idiom (RED-015).
- Three rule or linter glitches:
  - The concept-id pattern rejects `errors[0]`.
  - One concept per surface blocks the two senses of `requires_more`.
  - The rule files disagree on SOURCE NOTE versus `uncertainty_notes`, and on whether a SOURCE NOTE makes an observation partial.

Files are in `/home/jeroen/code/protoku/atlas/semantic-modeling-research/experiments/controlled-language/normalized/heldout/medusa/` and `/home/jeroen/code/protoku/atlas/semantic-modeling-research/experiments/controlled-language/normalized/heldout/redis/`:
- `statements.jsonl`
- `observations.jsonl`
- `local_vocabulary.jsonl`
- `failures.jsonl`
- `NOTES.md`

The scratch builders are in `/tmp/claude-1000/s/129898598010/scratchpad/hnorm_medusa/` (`lib.py`, `build_medusa.py`, `build_redis.py`).