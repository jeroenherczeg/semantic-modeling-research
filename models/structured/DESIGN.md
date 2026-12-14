# B2 — structured behavioral model: design, measurements, limits

Status: prototype, all 153 discovery observations encoded, adapter/demo/tests run. This document reports what the
approach does and where it breaks. Numbers are measured on `data/discovery.json` unless marked otherwise;
anything labelled *self-test* was written by the same author as the model and is optimistic by construction.

## 1. Idea in one paragraph

Behavior is stored as small typed records ("units"). There are **6 unit kinds** (`term`, `def`, `rule`,
`constraint`, `example`, `caveat`), **6 effect verbs** inside rules (`respond`, `set`, `create`, `delete`, `emit`,
`none`), **5 constraint forms** (`invariant`, `equivalence`, `absence`, `ordering`, `idempotency`), **5 modalities**
(`must`, `must_not`, `may`, `should`, `not_guaranteed`) and one small expression language **X** for every typed
leaf (conditions, formulas, values, quantities with units). Conditions are parsed expressions, not strings: code
extracts symbols, normalises, proves disjointness of literal comparisons and evaluates formulas. Symbols are free
dotted identifiers; only config/constant/enumerated ones must be declared as `term`s. Free text exists in five
places (`label`, `gloss`, `note`, prose atoms inside X, `caveat.text`) and is counted.

The primitives were derived from the data, not from the suggested list: "actor", "state/transition",
"precondition", "error", "quantity", "temporal constraint" and "configuration parameter" did **not** become kinds.
Actor is a field of a rule; a transition is a rule whose condition tests and whose effect sets the same enum term;
errors are `respond` effects; quantities are X literals with a unit and `term`s; time is an effect attribute
(`timing`, `within`), an event type (`schedule:`, `time:`) or arithmetic on `now`; configuration is a `term` role.
What had to be *added* beyond the list: `absence` (rules by omission), `equivalence` (indistinguishability),
`example` (test fixtures), `caveat` (uncertainty / source conflict / open question), relations between units.

## 2. The representation (normative)

A stored data file is JSON: `{"format": "structured-behavior/1", "observations": [envelope…], "units": [unit…]}`.
`observations` are the evidence envelopes without `claim`, `detail`, `hard_to_model`, `uncertainty`, `conflicts`
(`id, repo, sha, epistemic, intent, researcher, evidence[]`).

### 2.1 Fields common to all units
| field | type | meaning |
|---|---|---|
| `id` | `<OBS-ID>.<local>` | stable unit id; the prefix is the *home* observation |
| `kind` | enum | `term` `def` `rule` `constraint` `example` `caveat` |
| `obs` | list of observation ids | which observations this unit encodes (unit ↔ observation is many-to-many) |
| `ep` | `explicit` `inferred` `unknown` | per unit; defaults to the home observation's class |
| `intent` | `intended` `observed` `unclear` | per unit; same default |
| `ev` | list of int | indexes into the home observation's evidence; absent = all |
| `rel` | list of `{type, to, why?}` | `exception_of` `derived_from` `contrasts` `depends_on` `see`; `to` = unit id or observation id |
| `label` | string ≤ 70 | title only, non-authoritative (free text) |
| `note` | string | residue with no typed field (free text, the escape hatch) |

### 2.2 Kinds
**term** — a declared symbol. `name` (X symbol), `role` ∈ `config constant state input entity predicate`, `type` ∈
`bool int number duration size enum string set record other`; optional `values` (required for enum), `unit`,
`default`, `min`, `max`, `initial`, `terminal`, `scope`, `when` (X: bounds/meaning apply only when), `gloss`.

**def** — a derived value or named predicate. `name` (X symbol, may be indexed: `leftover[m]`), `expr` (X),
`if` (list of X = scope). Several defs of one name with disjoint scopes = piecewise definition / overloaded term.

**rule** — trigger → guarded outcome. `on` (event `<type>:<name>`, type ∈ `http call ui job schedule msg event
change time`), `then` (non-empty list of effects), optional `if` (list of X, conjunction), `actor`, `via` (entry
point), `mod` (modality, default `must`), `group` + `seq` (decision table name and evaluation order: lower `seq`
is checked first), `not_required` (list of X that are explicitly *not* preconditions).

Effect = `{"do": verb, …}`:
`respond` (`status`, `error`, `message`, `body`, `retryable`) · `set` (`target`, `value`: X over the pre-state) ·
`create` / `delete` (`what`, `where`) · `emit` (`what`, `to`) · `none`. Any effect may carry `timing` ∈ `sync async
eventually scheduled`, `within` (X quantity), `if` (X, effect-level condition), `neg` (true = this effect does
**not** happen), `best_effort`, `note`.

**constraint** — a property not tied to one trigger outcome. `form` + `mod` + form fields:
- `invariant`: `holds` (X), `if`, `scope`, `enforced` (list of events where it is checked; absent = standing).
- `equivalence`: `cases` (list of X), `observable` (list: `status message body error timing …`), `rules` (unit ids).
- `absence`: `of` ∈ `guard transition effect limit operation evidence`; `guard` needs `on` + `expr`; `transition`
  needs `target` + `from` (+ `to`); `effect` needs `effect` (+ `on`); others take `on`, `expr`, `searched`.
- `ordering`: `seq` (list of unit ids / event ids / identifiers), `strict`, `key`, `on`.
- `idempotency`: `guarantee` ∈ `idempotent not_idempotent at_most_once exactly_once at_least_once deduplicated
  not_deduplicated`, `on`, `key`, `scope`, `if`.

**example** — concrete values from a test or doc. `of` (unit ids), `given` / `expect` (objects: X symbol → JSON
scalar), `when` (event).

**caveat** — epistemic record. `aspect` ∈ `uncertainty source_conflict open_question`, `text`, `about` (unit ids),
`topic` (symbols/events), `sides` (list of `{src, says, field?, value?, ev?}`), `looked_at`, `auto` (true = text
copied verbatim from the envelope by `build.py`).

### 2.3 X (typed leaves)
Grammar and semantics are in `xl.py` (docstring). Leaves: numbers with optional glued unit (`180s`, `30d`, `12mo`),
strings, `true/false/null`, dotted symbols, calls, index `x[m-1]`, lists. Operators: `implies or and not`,
comparisons, `in / not in`, `+ - * /`. Evaluable functions: `max min abs ceil floor round clamp if pow len`; any
other call is an **opaque function** (parsed, symbols extracted, not evaluated). A string in boolean position is a
**prose atom** (uninterpreted). Time units `ms s min h d` are converted when evaluating; other units are labels.

### 2.4 What is stored where
- `data/src/<repo>.py` — hand-written units (Python helper calls that build the JSON dicts; `_dsl.py`).
- `build.py` — validates, joins the evidence envelopes, generates the auto caveats, writes `data/discovery.json`.
- `adapter.py` — sqlite store: content-addressed unit objects, immutable revisions holding a full tree
  `{unit id → object hash}`, branch refs, a persisted working tree; plus queries, rendering, merge.
- `checks.py` — the consistency checker. `schema.py` — validation and escape-hatch accounting.

## 3. What code actually does with the structure (implemented, tested)

| capability | where | status |
|---|---|---|
| exact queries: rules on an event, units using a symbol / symbol prefix | `rules_on`, `uses` | works |
| "all behaviors guarded by config X", transitively through `def`s | `guarded_by` | works (e.g. `config.trash.days` reaches `IMM-015.1` through `trash.retention`) |
| "all transitions out of state S" | `transitions(target, from)` | works when rules test the state; rules that set the state without testing it are returned as from `*` |
| decision table + completeness over declared enum dimensions | `table`, `table_gaps` | works: abort matrix 4 reasons × 11 states, 10 rows, 5 uncovered cells, 3 multiply covered |
| contradiction between two rules on the same event | `check`: `contradictory_rules`, `unordered_overlap` | only when one condition set contains the other (see §6) |
| conflicting declarations of a constant/config, default outside bounds | `term_conflict`, `term_bounds` | works |
| piecewise definitions that overlap | `def_conflict` | works for literal comparisons |
| indistinguishability really holds across the listed rules | `equivalence_broken` | status / error / message / body only; 5 of 8 equivalence units are checkable |
| rule by omission contradicted by a later rule | `absence_contradicted` | guard / transition / effect; 42 of 69 absence units are checkable |
| formula vs test example | `example_mismatch` | 37 of 55 example→unit pairs evaluate |
| invariant vs defaults / examples | `invariant_violated` | 2 of 39 invariants are evaluable |
| three-way merge, field-level, set-merge for condition lists | `merge` | works |
| conflicting changes on *different* units | `merge` → `semantic:<kind>` | exactly as strong as `check` |
| generated scenarios (Given/When/Then from rules, examples, equivalence outlines, boundary values) | `render(…, "scenarios")`, `boundary_cases` | works; non-rule kinds partly have no scenario form |
| exact historical reconstruction | `fingerprint`, `get(ref=rev)` | works (content-addressed) |

Not implemented: rule chaining / inference (no derivation of emergent behavior), reachability over state machines,
satisfiability beyond literal comparisons, unit arithmetic checking, symbol renaming, dense/semantic retrieval.

## 4. Measurements

| | |
|---|---|
| observations encoded | 153 / 153 (`data/NOT_ENCODED.md` not needed) |
| units | **864** = 722 hand-written + 142 auto caveats (verbatim uncertainty / conflict text) |
| by kind | rule 376 · constraint 153 (absence 69, invariant 39, ordering 24, idempotency 13, equivalence 8) · caveat 153 · term 82 · def 55 · example 45 |
| hand units per observation | mean 4.7, median 4, min 1, max 21 |
| rule modalities | must 360 (111 effects negated with `neg`), may 8, should 7, must_not 1 |
| storage | `discovery.json` 424,768 B (units 295,323 B, evidence envelopes 129,391 B); sqlite store after load 815,104 B |
| authoring volume | 178 KB of hand-written source for 59 KB of claims (+23 KB `detail`): ~3× the claim text |
| load / check / first search | 0.03 s / 0.03 s / 0.07 s |
| vocabulary | 426 distinct symbols, **170 used by exactly one unit**, 126 declared by a term/def; 165 events, 75 used once |
| units whose `ep` differs from their observation's class | 74 (finer epistemic resolution than the envelope) |

### Escape hatch (free text) — characters by class
| class | chars | note |
|---|---|---|
| structure (keywords, numbers, events, X minus prose atoms) | 91,674 | includes identifier names, which carry meaning code cannot read |
| literal product strings (messages) | 2,392 | data |
| `label` | 14,008 | titles; redundant by rule, not verified |
| `gloss` (term definitions) | 2,180 | |
| `note` | 13,271 | 35% of behavioral units carry a note or a prose atom |
| prose atoms in conditions | 1,247 | 26 of 780 condition atoms (3.3%) |
| `caveat.text` | 32,303 | 142 of 153 caveats are verbatim envelope text |

- Share of all stored characters that is free text: **40.1%** (34.3% if labels are ignored).
- Within behavioral units only (note + gloss + prose atoms vs structure + literals): **15.1%**; by repo:
  actual 20.7%, pocketbase 15.8%, immich 12.4%, temporal 11.5%.
- Share of behavioral units carrying a note or prose atom: **250 / 711 = 35.2%**.
- 79 opaque function calls (`sum_over`, `rule_matches`, `any_id`, …): structurally present, semantically prose.
- Uncertainty and source conflict are essentially unstructured: 32 KB of prose. The structured part is `ep`
  per unit, `about` links, and `sides` on 25 of 35 conflict caveats (whose `says` is again prose).

The 15% figure understates the problem in one respect: 24% of the "structure" characters (22,249) are identifiers
inside X expressions, and 15% (13,760) are identifiers that no term or def declares, such as
`update.accepted_same_wft`, `asset.effective_expiry`, `worker.holds_lock.nightly_jobs`, invented during
encoding. They parse, but their meaning is in the name. Only 54 of 153 constraints and 37 of 55 examples are
evaluable against other units; the rest are typed but inert.

### Self-tests (written by the model author)
- Retrieval, 40 answerable questions in user vocabulary (`tests/selftest_retrieval.py`): hit@1 23/40, hit@3 34/40,
  hit@10 36/40. Without evidence quotes in the index: 24/40, 30/40, 36/40. Eight unanswerable questions: 5 correctly
  return nothing, 3 return something (6/8 without quotes).
- Preservation proxies (`tests/selftest_preservation.py`): 115/120 distinct numeric tokens of the claims appear in
  the hand-encoded units (misses: PB-003 "10", PB-026 "3", PB-030 "~3 years", two list enumerators in PB-024);
  47/62 quoted literals appear (the 15 misses are mostly UI labels such as 'Copy until year end', 'Rollover
  overspending', 'Disable current auto hold', replaced by event identifiers — a real loss of user-facing wording).
  These proxies show a token is present, not that the fact around it is right. No independent fact-checklist was run.
- `tests/test_model.py`: 27 tests pass (expression language, schema, mapping, projection tagging and field
  completeness, queries, branch isolation, three-way merge, structural and semantic conflicts, seeded contradictions).

## 5. Evaluation of the approach

**Readability — poor to medium.** A projection is mechanical and complete (a test asserts that every stored leaf
appears in the spec line), but it reads like annotated code:
`WHEN call:coverOverspending IF req.from != 'to-budget' AND available[from] > 0 AND (leftover[to] < 0 or
(req.amount != null and req.amount != 0)) THEN set budget[to] := budget[to] + cover_overspending.moved; …`.
A domain expert cannot review this without learning the symbol vocabulary; the label is the only readable part and
it is not authoritative. One observation spreads over 4.7 units on average (up to 21), so the "what does the
system do here" sentence no longer exists anywhere. Decision tables (PB-024, TMP-013..018) and limits (TMP-023..026,
PB-006, PB-030) read *better* than prose.

**Expressiveness — good for about half the data, bent for the rest.** Clean fits: guarded outcomes, check orders,
decision tables, state transitions, limits with exact operators, config terms with bounds, formulas with test
examples, non-disclosure equivalence on status/message, absent guards and absent transitions. Everything in §6
was bent, flattened to opaque symbols, or put in notes. `data/ENCODING_EFFORT.md` lists the bend per observation.

**Retrieval — exact structural queries are the strength; question answering is mediocre.** Queries by event,
symbol, config dependency, state, table are exact and need no ranking. Free-text search is BM25 over the rendered
statement; it depends on evidence quotes, labels and notes for natural-language vocabulary ("blocked", "wrong
code") that the typed fields do not contain. hit@1 of 23/40 on self-written questions is not good enough for an
agent without a re-ranking step. No embeddings were used.

**Consistency checking — real but narrow.** It catches what is expressed with the *same* event string and symbol
spelling: redeclared constants, opposite outcomes under identical or nested conditions, broken equivalence,
contradicted absences, examples that a formula does not reproduce. A test documents the blind spot: the same
contradiction written with another symbol name, or in a note or caveat, is not found. Because 170 of 426 symbols
occur in a single unit, the chance that an independently encoded change reuses the existing spelling is the real
limiting factor, more than the checker's logic.

**Versioning — strong on mechanics, as weak as the checker on semantics.** Units are small, so diffs are precise
(`default: 5 -> 3`), two branches rarely touch the same field, history is content-addressed and reconstructable.
Cross-unit conflicts are reported only if `check()` finds something new on the merged state. Risks: the `if`
list is merged as a set, so two branches adding different conditions to one rule merge silently into a conjunction
nobody reviewed; `then` is one field, so two branches editing different effects of one rule conflict; a concept
rename touches many units with no refactoring support; one behavioral change usually needs several coordinated
unit edits (a term, a rule, an example, a caveat), and nothing enforces that they travel together.

## 6. Known limits (with counterexamples from the dataset)

1. **Aggregates and quantifiers have no syntax.** "Sum over all expense categories whose previous-month flag is off"
   (ACT-002), "every month from the viewed month to the latest existing one" (ACT-011, ACT-015, ACT-024, ACT-030),
   "if any id in the request is not owned" (IMM-003, IMM-005, IMM-010), "count of remaining stack members"
   (IMM-027) became opaque calls (`sum_over`, `any_id`, `count_where`) or an effect-level `if` over a free index.
   Code cannot evaluate them or even tell that an index is quantified.
2. **Recurrences and state over time are only half captured.** ACT-001 is a `def`, but its base case (ACT-032) is four
   scoped defs that nothing links to the recurrence; hysteresis (ACT-017) needed an invented
   `budget_range.end_previous`; pre/post-state in invariants has no convention (`*_before` symbols in ACT-018,
   ACT-030, ACT-033). "Checked once, not maintained" (ACT-033) fits only as `enforced: [event]`.
3. **Non-guarantees and system properties degrade into invariants over invented booleans.** TMP-003
   (`update.durable`, not guaranteed), TMP-005/006 (`api.semantics == 'get-or-create'`), TMP-020 (at-least-once
   across runs: one long prose atom for the crash/retry interleaving), TMP-036 (locking discipline). 37 of 39
   invariants cannot be evaluated; 0 of 13 idempotency units are used by any check.
4. **Indistinguishability is checkable only on coarse observables.** PB-007 and PB-014 (same status and message)
   are verified by code. PB-002/003/004 pass only because all three bodies are the placeholder `{"otpId":
   "string"}`; *which* id is returned lives in effect notes. Timing equivalence (PB-015) is recorded but
   unverifiable. "Succeeds on the wire, fails internally" (PB-002) is a note.
5. **Rules by omission work only when the missing thing has a symbolic form.** ACT-019 (no overdraft guard),
   IMM-031 (no state guard), IMM-037 (no transition deleted→active) are live constraints. PB-011 (no lock),
   PB-023 (no required pairing), PB-027 (no cap), PB-033 (no revocation operation), ACT-038 / IMM-034 / PB-037
   (no test / no doc) are `absence` units whose content is a prose atom or a `searched` list: 27 of 69 are inert.
6. **Emergent cascades are asserted, not derived.** PB-013 (four hooks → one outcome), IMM-020 ("trash disabled
   means permanent" emerges from client flag + server sweep), ACT-003 (conservation from two formulas), ACT-010,
   ACT-013 are separate units with `derived_from` links. Nothing checks that the chain composes, so changing one
   contributing rule does not flag the derived one.
7. **`if` conflates an enforced guard with a case description.** IMM-007.1 uses `asset.status == 'active'` as the
   from-state of a transition; IMM-031.1 says there is no such guard. The checker flagged this pair until a
   `contrasts` relation was added by hand. State machines and guards need different fields.
8. **Overloaded terms are found only if the encoder kept one name.** ACT-007 `carryover[m]` (three units, one
   name) is listed by `overloaded()`. IMM-008's three meanings of "trashed" were encoded as three differently
   named defs and are therefore *not* detected as one overloaded word.
9. **Open questions, uncertainty and source conflicts stay prose.** All 11 unknown observations (ACT-036..038,
   PB-011/033/037, TMP-039/040, IMM-035..037) are caveat text plus `topic`/`about` links. Uncertainty text was
   copied verbatim (142 units). Conflicts have structured `sides` in 25 of 35 cases but the checker does not read
   them; TMP-015 (who retries, is the error visible) and IMM-028 (ambiguous doc sentence) have no structured form.
10. **Effect vocabulary is too small, and the gaps were filled inconsistently.** No job result (IMM-021/023 use
    `respond(error="JobStatus.Success")`), no boolean return (ACT-008: `body="true"`), no UI availability
    (ACT-010/012: `emit("ui:menu item …")`), no positive "allowed" (PB-018/019: negated 403), no payload on `emit`
    (IMM-022, IMM-038), no response channel/stage (TMP-013..018 squeeze it into `body`), no disjunctive effect
    (TMP-021), no field assignment on `create` (PB-022), no multi-step example (PB-009: nine independent
    examples, order lost). `respond.status` is untyped (`"OK"` in TMP-011). Each addition would be reasonable;
    together they show the primitive set does not close.
11. **Time beyond single bounds.** Racing timers (TMP-011: invented `timer.first`), retention as an interval
    determined by three settings and a lock (IMM-017: invariant over invented `asset.removal_delay`), "evaluated
    at use time against current config, nothing stored" (PB-008, PB-027, IMM-018: a note), "immediately means at
    the next nightly run" (IMM-016: only in the caveat).
12. **Contradiction detection depends on spelling and on nested conditions.** Two rules whose condition sets
    merely overlap (neither contains the other) are never compared. `n > 9` vs `n >= 10` are not recognised as
    equal for integers (PB-004 stores constant 9 with `>`, so the claim's "10" survives only in a gloss, and
    PB-003's "fewer than 10" has no typed counterpart). Expression equivalence is not attempted: ACT-008.5
    restates ACT-008.2 for negative amounts with a simpler formula, the checker saw two different `set` values,
    and the only remedy was to let a `derived_from` link silence the comparison.
13. **Rationale has no place.** Every "because" (TMP-019, TMP-016, PB-012 pre-hijacking, PB-031) is a note.
14. **Duplication without a consistency link.** Temporal state chains exist as rules *and* as `ordering`
    constraints (TMP-009/010); ACT-001 exists as a `def` and as rules on an invented month-boundary event;
    "applies to five endpoints" is five near-identical rules (PB-018).
15. **Encoder variance.** The four repositories were encoded by four parallel instances of the same model with the
    same guide. They diverged on conventions (`error="any"` vs `"unspecified"`, string vs integer `status`, how to
    express "allowed", how to name internal events). A different encoder on held-out repositories will diverge
    more; every divergence silently disables queries and checks.

## 7. Verdict on the hypothesis

Partly supported. Structure pays off where behavior is tabular, quantitative or stateful: exact queries, table
completeness, constant conflicts, equivalence and absence checks, example evaluation and small diffs are real and
cheap. It does not hold as the *sole* authoritative form: a third of behavioral units needed a note, uncertainty and
conflict are prose, most invariants and idempotency records are inert, and meaning moved into 300 undeclared
identifiers. The authoring cost is about three times the claim text and the result is harder to review than the
claim it replaced.

## 8. Not done
- No independent fact-checklist comparison of encodings against claims (only token proxies).
- No dense retrieval; no synonym handling.
- No inference over rules (cascades, reachability), no integer reasoning, no unit checking.
- `sides` of source conflicts are stored but unused by code.
- The encoding was reviewed by spot checks (4 observations rendered and read against the claims), not in full.
