# Held-out glossary notes: redis, fastapi, sentry

Author: outside glossary author, rules `terminology-rules-v1` (frozen, not changed).
Input: the 15 observations per repo in `observations/_heldout/sample.jsonl` (45 in total), plus a few read-only
greps in `repositories/redis` and `repositories/fastapi` (nothing executed).
Output: `redis.json`, `fastapi.json`, `sentry.json` in this directory. `VERSION.json` not written (lead generates it).

Lint: `glossary_lint.py heldout --observations observations/_heldout/sample.jsonl` gives 0 errors and 0 warnings
for these three files. The only error of the run is the missing `VERSION.json`, which is expected.

## 1. Counts

| | redis | fastapi | sentry |
|---|---|---|---|
| contexts | 1 (`expiry`) | 1 (`dependencies`) | 2 (`issues` 113 terms, `api` 20 terms) |
| terms | 70 | 54 | 133 |
| aliases | 90 | 68 | 148 |
| status approved | 61 | 46 | 113 |
| status ambiguous (overloaded / undetermined) | 7 (6 / 1) | 8 (5 / 3) | 17 (9 / 8) |
| status conflicting | 2 | 0 | 3 |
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

Relations by kind:

| relation | redis | fastapi | sentry |
|---|---|---|---|
| distinct_from | 46 | 36 | 130 |
| related | 40 | 17 | 19 |
| may_mean | 19 | 14 | 33 |
| state_of | 6 | 6 | 30 |
| subtype_of | 4 | 4 | 9 |
| homonym | 0 | 0 | 8 |
| synonym | 0 | 0 | 0 |
| conflicts_with | 0 | 0 | 0 |
| alias_of | 0 | 0 | 0 |

The kind counts include the disambiguation entries, whose kind is arbitrary (gap G3).

Terms whose definition or value rests on the repository clone rather than on an observation (cited in `notes` as
"from repo: ..."): redis `ActiveExpireEffort`, `FastCycleDuration`, `AcceptableStaleThreshold`,
`TimeLimitCheckInterval`; fastapi `DependencyCallable` (one alias). Sentry: none; the sentry clone was not opened.

## 2. Overloaded words (disambiguation entries, R4.3)

- redis (6): `TTL` (relative remaining time / stored expire time / the TTL command), `exists` (logically visible /
  still stored), `now` (command time snapshot / real time in the active cycle), `expire` (EXPIRE command / EXPIRE
  family / stored expire time / the act of deleting), `DEL` (propagated command / `del` keyspace event), `expired`
  (logical state / physical deletion / keyspace event / per-watch flag / statistic).
- fastapi (5): `dependency` (callable / declaration), `request` (HTTP request / scope value / request-derived
  parameter), `cache` (per-request / lifespan), `lifespan` (application lifespan run / scope value), `scope`
  (Depends parameter / computed scope / ASGI scope).
- sentry (9): `resolved`, `ignored`, `unresolved`, `status`, `new`, `regressed` (with alias `regression`),
  `archived forever`, `count`, `window`.
- One stored field with two meanings (R4.4): sentry `has_reappeared` (raw field plus two meaning terms).
- Conflicting terms: redis `StateLogicallyExpired` (strict vs non-strict comparison at now == expire time, RED-002),
  redis `FastCycleMinInterval` (2x in code vs 1x in comment, RED-021); sentry `EscalatingForecast` (daily value in
  code vs "weekly forecast" in UI text), `HourlyEventCount` (clock hour vs "last hour"), 
  `api:RequestStatusResolvedInNextRelease` (choice table maps it to UNRESOLVED, handler resolves).
- Overloaded but NOT given an entry (decided against, see gap G9): fastapi `function` (scope value vs path operation
  function), sentry `escalating`, `pending`, `in_release` / `in release`, `snooze` as verb, `cutoff`; redis `master`
  (server vs master client), `valid`.

## 3. Rule gaps hit, and what I chose

G1. **Case carries meaning, the surface normalization removes it (R4.2).** Redis command names are upper case and
the same letters in lower case are ordinary words or event names: `EXPIRE` / expire, `TTL` / TTL, `DEL` / `del`,
`EXISTS` / exists. Sentry enum values are upper case and the lower-case word is a request value or prose: `RESOLVED` /
resolved, `IGNORED` / ignored, `NEW` / new, `ARCHIVED_FOREVER` / archived-forever. The rules treat these as one surface.
Chosen: follow the rule; make the bare word a disambiguation entry and give candidates qualified names
(`EXPIRE command`, `RESOLVED status`, `NEW substatus`). Cost: an upper-case identifier that an observation uses
unambiguously can no longer be an alias of its term; a normalizer has to use R4.5 every time. This produced about half of the
20 disambiguation entries (redis expire, TTL, DEL, exists; sentry resolved, ignored, unresolved, new, regressed, archived forever). The linter found one of them for me (`archived-forever` vs `ARCHIVED_FOREVER`).

G2. **Underscore/camelCase asymmetry in R4.2.** `in_release` (record type) and "in release" (prose for the operation)
collide; `inRelease` (request key) does not collide with either. Whether two spellings are "the same surface" thus
depends on the identifier style. Chosen: dropped the prose aliases `in release` / `in next release` from the
operations; cross-context link `api:InRelease` -> `issues:ResolutionTypeInRelease` is `distinct_from`, not `homonym`,
because the linter sees no shared surface.

G3. **Kind of a disambiguation entry.** A term must have one kind; the candidates of `expire`, `expired`, `DEL`,
`regressed`, `status`, `count`, `archived forever` have different kinds. Chosen: kind of the most frequent
candidate; noted on the entry. Kind statistics are distorted by this.

G4. **Declaration-time API parameters (fastapi).** `use_cache`, `scope`, `max_concurrency`, `dependency_overrides`
are set by the application developer in application code. They are not "configurable without changing code"
(setting) and not hard-coded in the framework (constant). Chosen: `setting`, with `scope: "one Depends declaration"`.
A second author could reasonably choose `attribute` of the declaration.

G5. **Enumeration values of an input.** Request values such as `status=unresolved`, `status=resolvedInNextRelease`,
`substatus=archived_until_escalating`, and fastapi scope values, are not states of a domain entity. Chosen: `state`
(of the request, of the declaration). For statusDetails keys I used `attribute`.

G6. **Groups and classes of operations.** The operation identity criterion is "the same entry point". The
observations state rules about groups: redis "EXPIRE family", "SETEX/PSETEX", sentry "reopening" (any transition to
UNRESOLVED), "manual resolution" (four variants). Chosen: mint the group as an operation and link members with
`subtype_of`; `ExpiredKeyDeletion` (the common effect of two triggers) likewise. The third clause of the subtype
test (every claim about the group holds for the member) holds only approximately for `Reopening`.

G7. **Literals that are outcomes.** "TTL returns -2", "TTL -1", HTTP 400 / 422 / 503 are numbers with a meaning
(2.2 requires minting) but they are results, and `value` exists only for setting/constant. Chosen: redis TTL replies
as `outcome` with the literal in the definition; fastapi default 422 as a `constant` next to the outcome
`RequestValidationError`; sentry 400 inside the outcome definitions; test-only codes (503, 200) not minted. Inconsistent
across the three repos, deliberately left visible.

G8. **Numbers in tests and version numbers.** 2.2 says "any number with a meaning". Not minted: test fixture values
(500 ms TTL, 2 s polling window, 59 / 60 minutes, retry counts). Minted as constants with unit "FastAPI version":
0.106.0, 0.118.0, 0.121.0 (FA-029), although they are validity boundaries of a rule and not behavior of the running
system. The rules have no notion of a version-scoped definition.

G9. **How far to go with overloaded words.** R4.1 defines overloading by the substitution test, which almost any
common word fails somewhere (`window`, `count`, `function`, `valid`, `pending`). No threshold is given. Chosen: an
entry when the bare word occurs in a position where an observation does not select the meaning, or when an
observation itself says the word has two meanings (RED-001 on "exists", SEN-014 on `has_reappeared`). Others listed
in section 2 as left out.

G10. **Evidence of sameness (2.1(5)) forces splits that look pedantic.** Applied literally: redis `primary` is an
ambiguous term pointing to `Master` (no sampled observation and not redis.conf links the words); fastapi
`route declaration` vs `dependency registration`; sentry `outbound status sync` vs `integration status sync`.
In the other direction I merged on thin evidence: redis `replication link` into `replication stream`, fastapi
`startup cache` and `lifespan state`, sentry `Group` into `issue`, `archived` into `IGNORED status`. The rule does not
say what counts as "the observation uses both for one thing" when the two spellings are in the claim and in a quote.

G11. **Negated and complement states** (already listed in section 12 of the rules). Minted: redis `valid key`,
`non-volatile key`, `physically present`; fastapi `non-yield dependency`; sentry `snooze still valid`. Not minted:
sentry "snooze no longer holds / expired / lifted", redis "absent".

G12. **`conflicting` vs `approved` when one source is vague.** Redis `expired keyspace event`: the doc says
"every time a key expires", the code emits on deletion; the observation calls it a "possible tension". The 6.8 test
needs two sources that each imply a definition. Chosen: `approved` with the code reading and a note. For
`StateLogicallyExpired` the two readings are both code and clearly incompatible, so `conflicting`; but the natural
model is three predicates on three code paths, which a single "A / B" definition flattens.

G13. **State whose truth depends on who asks.** Redis "expired" is false for the master client and true for an
ordinary client at the same instant for the same key (RED-017), and is suppressed in server states (RED-003).
The state criterion is "same entity and same predicate"; a predicate with an evaluator argument is not foreseen.
Chosen: one term, evaluator dependence in `notes`.

G14. **Setting vs derived value when the observation gives only the derived number.** Redis fast-cycle duration
"1000 us at default effort". Chosen: `constant` with `scope: "at default effort"` plus a separate setting
`ActiveExpireEffort` taken from the repo. `value` has no way to express a formula.

G15. **Constants with no numeric value in the observation** (redis acceptable-stale threshold). R5.1 only covers
"number with no unit". Chosen: read value and unit from the repo and cite it.

G16. **Terms known only from `uncertainty`, `detail`, `hard_to_model` or `conflicts` fields.** The rules speak of
"observations" without saying which fields count as evidence or as attestation of an alias. I used all fields, and
said so in `notes` where a term rests only on such a field (fastapi lifespan state names, redis 16-iteration check,
sentry feature flag, AUTO_SET_ONGOING). I treated uncertainty-field statements as weaker and often made the term
`ambiguous`.

G17. **References to observations outside the sample.** Several definitions depend on rules in observations that
are not among the 15 (FA-004/006 for the cache key, FA-020, SEN-001, SEN-016, SEN-027/028). Chosen: term
`ambiguous` / `undetermined` (`CacheKey`, `CommitPendingRelease`) or not minted.

G18. **Second context (sentry).** The layer test passes for request vocabulary vs stored model, and I created
`api`. The same test would also pass for fastapi (declaration time vs request time) and redis (client command vs
replicated form); I did not split those because the bare words do not collide there. As the rules say in section
12, several cuts satisfy R3.1; mine is driven by where homonyms needed a home.

G19. **Alias attestation and inflection.** "Inflections do not need to be listed" but aliases must be attested
literally. `dependency with yield` (singular) is not in the sample, `dependencies with yield` is. I listed only
attested spellings and dropped five natural ones.

## 4. Constructs of these repositories that the rules do not cover

- **Command-to-command rewriting** (redis propagation: EXPIRE becomes PEXPIREAT, GETEX becomes one of four commands
  or nothing). A relation between operations with a condition; no relation type fits (`related` is too weak).
- **Invariants and consistency rules that are stated but not enforced** (sentry status/substatus rule, SEN-002;
  "snooze exists implies IGNORED", SEN-032). Not a permission (failing it refuses nothing), not a state. Not minted.
- **Ordering constraints** (fastapi: setup, path operation, exit code, response, background tasks; LIFO per scope
  stack). The vocabulary can name the points, not the order.
- **Feedback controllers with hidden history** (redis fast-cycle start rule, EWMA estimate) and
  **approximate checks with a soundness bound** (sentry snooze cache counter).
- **Version-dependent behavior** (fastapi FA-029).
- **Programmer-error exceptions at declaration time** (fastapi AssertionError, TypeError): generic language errors,
  not minted as outcomes.
- **Absent guarantees** (fastapi self-deadlock: "the request never completes"; redis: no bound on when an expired key
  is reclaimed). Minted `SelfDeadlock` as an outcome although no caller receives it.
- **Emergent unnamed states** (sentry IGNORED/UNTIL_CONDITION_MET without a snooze row, SEN-010): no word exists in
  the project, so nothing to gloss, yet it is the subject of an observation.
- **Flags of a transient job** (sentry `has_reappeared`, `has_escalated`, `is_regression`): attributes of a
  pipeline job, not of a stored entity.
- **Parallel record vocabularies for one transition** (sentry substatus REGRESSED / GroupHistory REGRESSED /
  activity SET_REGRESSION / signal issue_unresolved): covered by `distinct_from`, but the fact that they are written
  together by one transition has no relation type.
- **Roles of a node that change over time** (redis master/replica) and a connection-level principal (master client).
- **Test artefacts** (DEBUG switches, polling windows, frozen-time minute boundaries).

## 5. Judgment calls

21 are marked as such in term `notes` (redis 8, fastapi 8, sentry 5). Counting also unmarked decisions of the same
nature (whether to mint an enum value or a command, kind choices for scope values and request values, which words
get a disambiguation entry, merges and non-merges under 2.1(5), the sentry context cut, approved vs conflicting),
my estimate is about 55: redis about 17, fastapi about 14, sentry about 24. The estimate is not exact; I did not
keep a running tally while writing.

## 6. Problems and limits to record

- Coverage is the floor of 2.2 plus author's choice; I did not check mechanically that every concept occurring in
  two observations has a term. Likely omissions: redis individual commands (PEXPIRE, EXPIREAT, RESTORE, SCAN,
  EXISTS), fastapi `dependant`, `StreamingResponse`, FastAPI markers other than Depends, sentry `transition_type`,
  the per-project bookkeeping option of auto-resolve, snooze user count.
- Alias attestation was checked by a script as normalized substring match over all fields of the repo's sampled
  observations. That accepts a spelling that occurs only inside a longer word or in a quote with another sense.
- Some term names are mine, not the project's (`physically present`, `expired-key deletion`, `self-deadlock`,
  `archive with a condition`, `ASGI scope`); each is marked in `notes`.
- Sentry definitions rest on the observations alone. Two sentry observations are inferred or unknown (SEN-006,
  SEN-010); terms drawn from them say so, but `approved` status on e.g.
  `SubstatusUntilConditionMet` should be read with that in mind.
- Generator scripts are in `/tmp/claude-1000/s/129898598010/scratchpad/hgloss_redis/` (`gen_redis.py`,
  `gen_fastapi.py`, `gen_sentry.py`, `lib.py`); the JSON files are their output.
