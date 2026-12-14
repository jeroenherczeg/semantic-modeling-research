# Held-out encoding A — structured model (frozen), 45 observations (calcom 15, outline 15, medusa 15)

Files: `part_A.json` (loadable by `Model.load`), `failures_A.jsonl`, `verify_A.py`, sources in `src_A/`
(`calcom_A.py`, `outline_A.py`, `medusa_A.py` use the designer's `_dsl.py` unchanged; `failures_A.py` writes the
failure log). Build: `.venv/bin/python models/structured/build.py --source observations/_heldout/sample_A.jsonl
--out <dir>/part_A.json <dir>/src_A/calcom_A.py <dir>/src_A/outline_A.py <dir>/src_A/medusa_A.py`.
Nothing under `models/` was changed; no schema element was added.

## Verification (`.venv/bin/python evaluations/encoded/structured/heldout/verify_A.py`)
- Fresh `Model` in a temp dir loads `part_A.json` without error.
- 45 / 45 observation ids return >= 1 unit from `units_for_observation` (min 2, max 18).
- `render(units, "spec")` and `render(units, "scenarios")` return non-empty text for all 45.
- `check()`: **0 findings** in the delivered file. The first run had **2**:
  - `absence_contradicted` CAL-012.2 vs CAL-015.1 — *real, useful*: CAL-012 says bookings of all event types block
    alike (no event-type guard), CAL-015 says seated bookings on the queried event type do not. The two observations
    do qualify each other; resolved with `exception_of` (the documented remedy), not by weakening either unit.
  - `def_conflict` CAL-021.1 vs CAL-021.4 — *false alarm*: scopes `type == null or type == 'COLLECTIVE'` and
    `type == 'ROUND_ROBIN'` are disjoint, but the prover does not look inside `or`. Silenced with `contrasts`.
- What `check()` could actually evaluate here is small: 1 equivalence (MED-028.4, on status), the absence/guard and
  absence/effect units against same-event rules, 1 evaluable example (CAL-023.e1). The other 25 examples, 15 of 16
  invariants, 6 idempotency units and 9 orderings are typed but inert (free identifiers, opaque calls).

## Measurements
| | |
|---|---|
| observations encoded | 45 / 45 |
| units | 324 = 280 hand-written + 44 auto caveats (36 uncertainty, 8 source_conflict; plus 2 hand-written caveats: CAL-033.conf, OUT-036.q) |
| units per observation (all, via `units_for_observation`) | mean 7.3, median 7, min 2, max 18 |
| hand units per observation | mean 6.2, median 6, min 2, max 17 (designer's discovery set: mean 4.7) |
| by kind | rule 119, constraint 53, caveat 46, def 44, term 36, example 26 |
| constraint forms | absence 20, invariant 16, ordering 9, idempotency 6, equivalence 2 |
| modalities (rules + constraints) | must 158, may 9, not_guaranteed 4, should 1, must_not 0 (negation done with `neg`: 37 effects) |
| effect verbs | set 66, respond 58, create 23, emit 19, delete 16, none 2 |
| relations used | derived_from 43, contrasts 16, exception_of 4 (see, depends_on: 0) |
| units whose ep/intent differs from the observation's class | 52 |
| authoring volume | 81.7 KB source for 21.2 KB of claims (+7.8 KB detail): ~3.9x the claim text |

Stored characters (`schema.account`, bookkeeping fields excluded):
| class | chars |
|---|---|
| structure | 39,952 |
| literal messages | 637 |
| label | 8,618 |
| gloss | 1,491 |
| note | 6,734 |
| prose atoms | 366 (6 of 297 condition atoms) |
| caveat text | 11,210 (verbatim envelope text) |

- Free text share of all stored characters: **41.2%** (32.8% without labels) — designer's set: 40.1% / 34.3%.
- Behavioural units only (note + gloss + prose atoms vs structure + literals): **17.5%** (designer: 15.1%).
- Behavioural units carrying a note or prose atom: 95 / 278 = 34.2%.
- Identifiers invented: **338 distinct symbols**, of which 72 are declared by a term/def and **266 undeclared**;
  168 occur in exactly one unit. **46 events** (18 used once), **36 opaque function names** (84 calls), 5 groups.
  Total distinct invented names: 338 + 46 + 36 = 420. None could be reused from the designer's vocabulary (other
  repositories); within the sample, reuse works inside a repository (e.g. `document.is_deleted`, `call:getBusyTimes`,
  `http:POST /store/carts/{id}/complete`) and not at all across repositories.
- The 17.5% understates prose-like content in the same way the design document admits: the opaque calls
  (`intersect_all`, `subset`, `count_where`, `end_of_day`, `can`, ...) and the undeclared symbols carry their meaning
  in their names.

## Failures (`failures_A.jsonl`): 53 entries
| severity | count |
|---|---|
| lossy | 4 |
| awkward | 35 |
| cosmetic | 14 |

Lossy: (1) OUT-015 "must fail with 403 or 404" became two `may` rules — the typed part no longer says the request
must fail; (2) MED-025 serialization / row-lock / race-freedom guarantee exists only as a note plus invented
`*.row_lock` symbols; (3) cross-references to observations outside the file (CAL-016, CAL-020, OUT-021, OUT-024,
OUT-028, MED-001) cannot be relations, and a `conflicts` field that is really a contrast (CAL-009) is auto-typed
`source_conflict`; (4) envelope `detail` / `hard_to_model` are not copied and only partly encoded.

Most frequent missing capabilities (awkward): quantifiers / aggregates / set relations (CAL-015, CAL-021, CAL-022,
OUT-030, MED-010, MED-013); calendar and time-zone values and arithmetic (CAL-003, CAL-009, CAL-013, CAL-029,
CAL-034); for-each / projection / copy on `create` (OUT-006, OUT-018, MED-015, MED-017); partial order, parallelism,
locks, interleavings (MED-016, MED-025, MED-035); "exists but unreachable / knowingly not enforced" (CAL-033,
CAL-040, OUT-020); absent vs null (OUT-014); open enums (CAL-029, MED-027, MED-037).

## Guide ambiguities (no answer found in ENCODING_GUIDE.md / DESIGN.md)
1. Whether envelope `detail` must be encoded. I encoded detail facts that add numbers or structure (allowed buffer
   values, retry/backoff/partition terms, the MED-016 step sequence) and skipped the rest.
2. References to observations that are not in the data file: `rel` targets must exist, so they stay prose.
3. Criterion for per-unit `intent`: I set `observed` on units the uncertainty text calls "code-only" inside an
   `intended` observation, and `intended` on test-backed units inside an `observed` one. Another encoder may not.
4. Derived computations with no state change (availability, busy time, offered ranges): `def`, or `rule` with
   `create`/`delete` of an invented entity? I used `def` when the claim gives a formula and `rule` when it describes
   inclusion/exclusion; both occur for the same pipeline (CAL-013 vs CAL-015).
5. A policy with "ALL of these must hold": one `def` with a conjunction (chosen), or a decision table of refusing
   rules? The `def` keeps the claim together but `table_gaps` cannot use it.
6. HTTP event names when the observation gives only an RPC-style name (`documents.unpublish`) or no route: I wrote
   `http:POST /api/documents.unpublish` (Outline convention, method assumed) and `call:` for everything else.
7. A success response with no status in the source ("returns success"): used `respond(error="any", neg=True)`.
8. Unknown order of checks inside a group: same `seq` for all of them (not documented as meaning "unordered").
9. Symbol rule "lowercase dotted, noun-like, <= 4 segments" vs product identifiers (camelCase abilities, enum values,
   function names in events): kept product spelling in events and string literals, snake_case in symbols.
10. Whether an enum term may list only the values the observation happens to mention.
11. `sides[].value`: free scalar or X? I wrote X where the dispute is a predicate (MED-008), scalars otherwise.
12. `ev` on `sides`: DESIGN lists it; I used a single int index.

## Was anything systematically harder than the guide's examples?
- **calcom (hardest).** The behaviour is a pure computation over sets of time intervals (subtract, intersect,
  union, generate on a grid) seen through time zones. The guide's examples are request -> guarded response and
  scalar formulas. Result: 20 of the 36 opaque function names come from calcom (outline 10, medusa 9); interval/set algebra, quantifiers
  over hosts and calendar arithmetic all became opaque calls; every example is a string table that nothing checks
  (only CAL-023 evaluates). There is no natural "event" either: a handful of `call:` events stand in for pipeline stages.
- **outline.** Fits best where it is a policy/ability matrix and guarded HTTP outcomes (OUT-007, -013, -014, -020,
  -022, -032). Systematic friction: state is three orthogonal nullable timestamps rather than one enum, so the
  guide's state-machine recipe (enum `term` + `transitions()` + `absence of transition`) does not apply to any of
  the 15 observations; undefined vs null; tree cascades (for-each, deepest first); disjunctive status.
- **medusa.** A workflow orchestration: step order, parallel groups, compensation, locks, lock timeouts, races
  between two actors, error translation across layers. Guarded errors with verbatim messages fit well (MED-007,
  -010, -013, -022, -028). Concurrency and ordering properties (MED-016, -025, -035) are typed only nominally —
  `ordering` over invented step names, `idempotency`/`equivalence` that no check reads.
- Across all three: units per observation is higher than in the designer's set (6.2 vs 4.7 hand units) and the
  share of undeclared, single-use symbols is higher (168 of 338 used once), i.e. the "meaning in identifiers"
  problem the design document names is worse on unseen domains. The free-text share stays about the same (41% /
  17.5%) only because prose moved into opaque call names rather than notes.
- What transferred without bending: config/constant terms with units and defaults, exact comparison operators
  (`>= 0`, `<= 0`, `< 30 d`, `> 2000`), verbatim error messages, negated effects, `absence of guard`,
  `not_guaranteed` invariants (MED-011 fits exactly), source-conflict `sides`, per-unit epistemic class.
