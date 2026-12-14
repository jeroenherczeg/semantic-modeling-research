# Held-out sample B — encoder notes (model "structured", frozen)

Input: `observations/_heldout/sample_B.jsonl` (45 observations: 15 redis, 15 fastapi, 15 sentry).
Encoded: **45 / 45**. No placeholder encodings. Nothing under `models/` was modified; no schema extension was used.

Files (all under `evaluations/encoded/structured/heldout/`):
- `part_B.json` — data file in the designer's format (`structured-behavior/1`), built by the model's own `build.py`.
- `src_B/redis_B.py`, `src_B/fastapi_B.py`, `src_B/sentry_B.py` — hand-written unit sources (the `_dsl.py` helpers).
- `failures_B.jsonl` — 43 records of what the representation or the guide could not express.
- `verify_B.py` — load / lookup / render / check / measurements (`--build` rebuilds `part_B.json` first).

Reproduce: `.venv/bin/python evaluations/encoded/structured/heldout/verify_B.py --build`

## 1. Verification

| check | result |
|---|---|
| fresh `Model` in a temp dir loads `part_B.json` | ok |
| `units_for_observation(id)` returns >= 1 unit | 45 / 45 |
| `render(units, "spec")` and `render(units, "scenarios")` | work for all 45, non-empty |
| `build.py` PROBLEM lines | 0 |
| `check()` findings | **0** |
| seeded fault (flip the expectation of `RED-002.e1`) | detected as `example_mismatch`, so the checker is live on this data |

Zero findings is not evidence of consistency. It is zero because (a) I added the links the guide prescribes
wherever the checker would otherwise have fired, and (b) most of the content is out of the checker's reach.
The findings I pre-empted, all of which would have been false alarms:
- `def_conflict`: `FA-029.v1..v4` (version intervals) and `SEN-022.v_*` (request variants) are piecewise definitions
  whose scopes are opaque calls or a prose atom, so they are not provably disjoint; 12 pairwise `contrasts` links.
- `unordered_overlap`: exceptions to the lazy/active expiry rules (`RED-015.1`, `RED-024.no_nested`, `RED-025.lazy`),
  `FA-016.1` vs `FA-014.1`, `SEN-031.1` vs `SEN-030.resolve` — real exceptions, linked with `exception_of`.
- `absence_contradicted`: `SEN-002.noguard` vs `SEN-002.1` (the rule's `if` restates the absent guard; `contrasts`),
  and `SEN-015.blind` vs `SEN-015.1` (the checker ignores the `if` of an absence-of-transition; `see`).

Reach of the checker here: 9 of 61 example→unit pairs evaluate (RED-002 boundary, FA-007 cache key, SEN-010
zero handling — the three places where a formula was the content); 0 of 15 invariants, 0 of 4 idempotency units and
0 of 12 ordering units are evaluable; the 2 equivalence units have no `rules` list.

## 2. Measurements

| | |
|---|---|
| units | **346** = 298 hand-written + 48 auto caveats (39 uncertainty, 9 source conflict; verbatim envelope text) |
| by kind | rule 115 · example 60 · caveat 49 · constraint 48 · term 41 · def 33 |
| constraint forms | invariant 15 · absence 15 (effect 4, guard 4, evidence 3, operation 3, transition 1) · ordering 12 · idempotency 4 · equivalence 2 |
| units per observation, all (shared terms and auto caveats counted in each observation they serve) | mean 8.87, median 8, min 3, max 16 |
| hand-written units per observation | mean 7.80, median 7, min 3, max 14; redis 7.47, fastapi 6.73, sentry 9.20 |
| modalities (rules + constraints) | must 149 · may 5 · not_guaranteed 5 · should 4 · must_not 0; 40 effects negated with `neg` |
| effect verbs | set 77 · emit 62 · respond 31 · delete 27 · create 21 · none 7 |
| event types (`on`) | call 52 · event 50 · job 22 · schedule 2 · msg 1 · time 1 · change 1 · ui 1 · **http 0** |
| relations | derived_from 20 · contrasts 19 · exception_of 12 · see 10 · depends_on 1 |
| per-unit `ep` differing from the observation | 19 units; `intent` differing: 3 |
| storage | `part_B.json` 169,153 B; hand-written source 85,720 B for 19,755 chars of claims (about 4.3x) |

The designer reports 4.7 hand units per observation on discovery; this sample needed 7.8. Part of that is my choice
to turn evidence tests into `example` units (60) and to lift created-record fields into `set` effects.

### Free text vs structure (characters, `schema.account`)

| class | chars |
|---|---|
| structure | 39,282 |
| literal product strings (messages) | 301 |
| `label` | 8,242 |
| `gloss` | 2,160 |
| `note` | 8,907 |
| prose atoms | 469 (8 of 336 condition atoms) |
| `caveat.text` (incl. `sides.says`) | 11,503 |

- Free text share of all stored unit characters: **44.1%** (36.8% ignoring labels). Designer's discovery figure: 40.1% / 34.3%.
- Behavioral units only (note + gloss + prose atoms vs structure + literals): **22.6%** (discovery: 15.1%).
- Hand-written units only, labels included: 37.5%.
- Behavioral units carrying a note or prose atom: **144 / 297 = 48.5%** (discovery: 35.2%).
- 28 opaque function calls, 17 distinct (`exists_activity`, `count_where`, `any_param`, `version_lt`, `floor_hour`, …):
  parsed, not evaluated — structurally present, semantically prose.

### Invented identifiers

Nothing in the discovery vocabulary applied to these repositories, so almost every name is new:
- 252 distinct symbols (example keys included); **4** already existed in the discovery vocabulary; 58 are declared by
  a term or def; **123 are used by exactly one unit**.
- 55 distinct events / emit targets, 1 shared with discovery, 21 used once.
- 17 opaque function names, 16 create/delete entity ids, 7 decision-table group names.
- Total invented: **342** identifiers for 45 observations (about 7.6 per observation).

## 3. Failures (`failures_B.jsonl`)

43 records: **lossy 2 · awkward 33 · cosmetic 8**.

Most important:
1. **FA-041 (lossy) — non-termination has no outcome.** "The request never completes (self-deadlock)" became
   `respond(status="any", neg)` plus a `not_guaranteed` invariant over an invented boolean; the meaning is in the note.
2. **SEN-006 (lossy) — reachability of a code path / open question.** "Is this input key reachable through the public
   API" is caveat prose; "the code reads key X" has no outcome, so the rule carries an invented placeholder effect.
3. **RED-009 / RED-014 / RED-029 / RED-034 (awkward, 4 observations) — command rewriting into a second output
   channel.** `emit` has no payload and the guide has no channel for a replication stream, so the propagated command
   shape lives in the `what` string (`repl:SET key value PXAT ms`) and in notes. Queries and checks cannot read it.

Recurring groups behind the 33 "awkward" records:
- quantifiers / aggregates / for-each → opaque calls (FA-012, FA-007, RED-025, SEN-031);
- time and history: validity by framework version (FA-029), state over time (RED-021), "until" / convergence
  (RED-015), binding time (FA-016), clock-aligned windows and cache staleness (SEN-015), redefinition of a flag along
  a pipeline (SEN-014);
- concurrency: compare-and-set and "only the winner has side effects" (SEN-026), non-atomic writes (SEN-030);
- modality gaps: "intended but unenforced" (SEN-002), "assumed" (SEN-012), "planned" (SEN-002), per-effect
  epistemic status (SEN-032);
- examples: no units in values, no multi-step, no list values (RED-001, RED-017, FA-023, SEN-031);
- `create` without field assignment and `emit` without payload (SEN-023, SEN-014, RED-014).

## 4. Guide ambiguities

- **Events for non-HTTP systems.** The guide says `call:<name>`; for Redis that gives one event per command and no
  way to state a rule for a command family. I used one event `call:command` with `cmd.name in [...]`. Another encoder
  would likely pick `call:EXPIRE`; every query by event would then differ.
- **Emit prefixes.** The guide lists `job: event: email: ws: log: history:`. I added `repl:`, `exception:`, `query:`,
  `integration:`, `analytics:` and wrote Sentry signals as `event:<signal>`. `emit.what` is an untyped string, so the
  schema accepts anything.
- **`should` vs `not_guaranteed`** for an invariant that is intended but not enforced (SEN-002, SEN-032). I used
  `should`; `not_guaranteed` is equally defensible.
- **Which idempotency guarantee** for "side effects happen once, for whoever wins the write" (SEN-026): `at_most_once`
  chosen over `exactly_once`.
- **`if` on ordering / absence / equivalence constraints.** DESIGN §2.2 lists `if` only for invariant and idempotency;
  `schema.py` accepts it on any constraint. I used it (FA-009, FA-016, SEN-015). The checker ignores it for
  absence-of-transition.
- **Tests that assert an outcome without stated inputs**: the guide's examples always have concrete `given` values.
  I wrote `given={"test": "<name>"}`.
- **Fields of a created record**: §8 says payload shape goes to the effect note; I used sibling `set` effects on
  invented `resolution.*` symbols instead, to keep the values typed. Both readings are possible.
- **Facts stated only in `uncertainty`** (e.g. "the code also requires masterhost or cluster mode"): the guide says
  the text is auto-copied but does not say whether to lift such facts into units. I lifted some, with their own `ep`.
- **Relations to observations outside the file** (FA-020, SEN-027, SEN-028, SEN-001…): `build.py` rejects unknown
  targets, so these cross-references exist only as text in notes, sides and auto caveats.
- **Response of a non-HTTP function / exception raised at declaration time**: used `respond(error="<ExceptionType>")`
  and `respond(body=…)` per §8; `status` stays empty for all of redis and most of fastapi.

## 5. Was anything systematically harder than the guide's examples?

Yes, in three ways that follow the repository rather than the individual observation.

- **redis (key expiry).** The subject is one predicate ("expired") whose truth depends on who asks, on which clock,
  and on server mode, plus a split between logical and physical state. The overloaded-def convention handled the
  predicate well (RED-002, RED-003, RED-017 are evaluable and exact on operators). What did not fit is the second
  output channel: 6 of 15 observations involve what appears in the replication stream / AOF, which is neither a
  response nor a state change. No rule has an HTTP status; replies are `body` strings.
- **fastapi (dependency injection).** The subject is ordering and lifetime of framework-internal steps, not
  request → response. 9 of the 12 ordering units are here; they are inert for the checker and use free strings as
  sequence members. Declaration-time errors, per-request vs per-lifespan scope, binding time and version history
  have no primitives. Decision tables were rare; the guide's strongest tools (status codes, equivalence, config
  bounds) had little to bite on.
- **sentry (issue status lifecycle).** Closest to the guide: state machine over two enum terms, guarded transitions,
  constants with units. It still needed the most units per observation (9.2) because each transition also writes
  side records (activity, history, resolution, link, open period) and sends signals, and because of races and
  scheduler mechanics. Transition queries work (`group.status`, `group.substatus` are declared enums); the side
  records are identifier strings.

Across all three: 39 of 45 observations have uncertainty text and 9 have conflict text, all stored as prose
(8 of the 9 conflicts also got structured `sides`). The share of behavioral units needing a note or prose atom
(48.5%) and the count of single-use identifiers (123 of 252) are both worse than the designer's discovery numbers,
which is the expected direction for a vocabulary that was never shared.

## 6. Limits of this encoding

- One encoder, no second reader: the encoding was checked by the build, the checker, a numeric-token proxy
  (38 / 38 distinct numbers of the claims appear in the hand-written units of their observation) and spot reads of
  rendered observations, not by an independent fact-by-fact comparison with the claims.
- Where the evidence quote showed a condition the claim does not state (e.g. `!server.loading && !server.masterhost`
  in RED-002's command-time check) I encoded the claim, not the quote.
- `SEN-002.status` lists only the three status values that occur in the sampled observations.
