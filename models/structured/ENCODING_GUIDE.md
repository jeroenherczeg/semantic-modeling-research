# Encoding guide — structured behavioral model (B2)

You turn an observation (a natural-language claim with evidence) into **units**: small typed JSON records.
Code, not a reader, must be able to use what you write, so the rule is: *every condition, number, operator,
unit, state name, error and modality goes into a typed field; prose is the last resort and is measured.*

Read `DESIGN.md` §2 for the exact schema. This guide is the procedure.

## 0. Tooling

- Write units either as JSON objects (the stored format) or with the Python helpers in `data/src/_dsl.py`
  (they only build the same dicts). One file per repository: `data/src/<repo>.py`.
- Validate: `.venv/bin/python models/structured/build.py <repo>` (schema + expression parsing + reference check).
- Build everything: `.venv/bin/python models/structured/build.py` → `data/discovery.json`.
- Another repository: `.venv/bin/python models/structured/build.py --source observations/<repo>/observations.jsonl
  --out models/structured/data/<repo>.json path/to/<repo>.py` (the unit file may also be a `.json` list of unit
  objects). The output file is what `Model.load()` ingests.
- The evidence envelope (id, repo, sha, epistemic, intent, researcher, evidence) is copied by `build.py`; you never
  retype evidence. `uncertainty` and `conflicts` envelope text is copied verbatim into auto caveat units
  (`<OBS>.unc`, `<OBS>.conf`). You do **not** get the claim copied: whatever you do not encode is lost.
- Before inventing a symbol or event name, look at what exists: `Model.vocabulary()` lists events, symbols and terms.
  Reusing the *identical* event string and symbol spelling is what makes queries and contradiction checks work.

## 1. Procedure for one observation

1. **Split the claim into facts.** One fact = one trigger with one outcome, one definition, one number, one property.
2. **Pick a kind per fact** (table below). Most observations become 2–5 units.
3. **Name the unit** `<OBS-ID>.<local>` (`PB-004.2`, `IMM-015.days`). `obs` defaults to the id prefix; list more
   observation ids when a unit serves several (e.g. a shared `term`).
4. **Write conditions in X** (§3). Reuse symbols. One list entry per conjunct.
5. **Set modality** (`mod`) when it is not plain "does" (`must`): see §4.
6. **Set `ep` / `intent` per unit** when part of an observation is inferred/untested and another part is explicit.
   Defaults are inherited from the observation. Use `ev=[i, j]` (indexes into the observation's evidence list)
   when only some evidence supports this unit; default is all.
7. **Link**: `rel=[rel("exception_of", "TMP-001.1")]` etc. (§5). Targets are unit ids or observation ids.
8. **Residue** that has no field goes to `note` (unit or effect). Rationale ("because …") always ends up there.
9. Validate. Fix every PROBLEM line.

### Which kind?

| The fact is … | kind | key fields |
|---|---|---|
| "When X happens [and conditions], the system does / returns / must not do Y" | `rule` | `on`, `if`, `then`, `actor`, `via`, `mod`, `group`+`seq` |
| one row of a decision table / matrix | `rule` sharing `group` (and `on`) with its sibling rows |
| a state transition | `rule` with `if: ["x.state == 'A'"]` and `then: [set_("x.state", "'B'")]` |
| a derived value, formula, recurrence, named predicate ("expired means …") | `def` | `name`, `expr`, `if` (scope) |
| a config setting, constant, limit number, enumerated state variable, request input, opaque predicate | `term` | `name`, `role`, `type`, `default`, `min`, `max`, `unit`, `values`, `when`, `gloss` |
| "always holds" / conservation / config relation | `constraint` form `invariant` | `holds`, `if`, `enforced` |
| different causes must look the same (non-disclosure, timing) | `constraint` form `equivalence` | `cases`, `observable`, `rules` |
| the rule is that something is missing (no guard, no transition, no cap, no revoke operation, no test) | `constraint` form `absence` | `of`, `on`, `expr` / `target`,`from`,`to` / `effect` |
| order of checks, delivery order, "A before B" | `constraint` form `ordering` | `seq`, `strict`, `key` |
| idempotent / single-use / deduplicated / at-least-once, always with its scope | `constraint` form `idempotency` | `guarantee`, `on`, `key`, `scope`, `if` |
| concrete numbers from a test or doc example | `example` | `of`, `given`, `when`, `expect` |
| open question, doubt, disagreement between sources | `caveat` | `aspect`, `text`, `about`, `topic`, `sides`, `looked_at` |

### Events (`on`)
`<type>:<name>` with type in `http call ui job schedule msg event change time`.
`http:POST /trash/empty` · `call:holdForNextMonth` (function/RPC; add `via="api"|"internal"|"ui"` when entry points
differ) · `ui:<menu item>` · `job:AssetDelete` · `schedule:nightly` · `msg:Acceptance` (protocol message) ·
`event:registry_cleared` (internal/domain event) · `change:transaction` (data change) · `time:<what elapsed>`.
Spell an event identically everywhere.

### Effects (`then`)
| helper | meaning | fields |
|---|---|---|
| `respond(status, error=, message=, body=, retryable=)` | what the caller gets | status = HTTP int; `error` = error type id (`'NotFound'`); `message` verbatim |
| `set_(target, value)` | state/data change; `value` is X over the *pre*-state | transitions, counters, flags |
| `create(what, where=)` / `delete(what, where=)` | entity appears / disappears | `what` is an identifier (`otp`, `mfa_session`, `file:original`) |
| `emit(what, to=)` | job queued, event, email, websocket, log, history event | `job:X`, `event:X`, `email:X`, `ws:X`, `log:warn`, `history:X` |
| `none()` | explicitly nothing happens (no-op) | |

Every effect may carry: `timing` (`sync` default, `async` = after/independent of the response, `eventually` = no bound,
`scheduled`), `within` (X quantity bound, e.g. `"5s"`), `if_` (X: this effect only under an extra condition),
`neg=True` (this effect explicitly does **not** happen: "no email is sent"), `best_effort=True` (failure is only
logged and does not change the outcome), `note`.

## 2. Things that need care

- **Numbers.** Every number is a literal in a typed leaf with its unit glued on: `180s`, `30d`, `12mo`, `20971520B`,
  `0.9`. A limit that is a setting or a constant gets its own `term` (role `config` / `constant`) and rules compare
  against the symbol: `if_="otp.non_expired_count >= const.otp_max_live"`. Keep the operator exactly as the source
  has it (`>` vs `>=`). Time units `ms s min h d` are converted by the evaluator; others (`mo`, `B`, …) are labels.
- **Config dependence.** Reference `config.<path>` in the condition; declare the `term` once with default/min/max.
  If bounds only apply while a flag is on, put the flag in `when`.
- **Decision tables.** One `rule` per cell/row, same `on`, same `group`. Declare each dimension as an enum `term`
  (with `values`) so that completeness can be computed. If rows are checked in order, give `seq`.
- **State machines.** Declare the state variable as an enum `term` (role `state`, `values`, optional `initial`,
  `terminal`). Each transition is a rule: `if x.state == 'A'` / `in ['A','B']`, `then set_("x.state", "'C'")`.
  An *absent* transition is `cons(form="absence", of="transition", target="x.state", from_="deleted", to="active")`.
- **Exception to a general rule.** Encode both as rules; the exception carries `rel("exception_of", general)` and
  its extra condition. Do not weaken the general rule's text.
- **Async / "eventually".** The response is one effect (`respond`), the real work another with `timing="async"` or
  `"eventually"`; chains of jobs are separate rules (`on="job:…"`) linked with `rel("derived_from", …)` on the
  summary, or simply by the `emit` → `on` name match.
- **Non-guarantee** ("may be lost", "not durable", "not deduplicated"): `mod="not_guaranteed"` on a rule or
  constraint, or `mod="may"` on a rule describing the bad outcome that can happen.
- **Obligation on another actor** (client should retry): `rule` with `actor="client"`, `mod="should"`.
- **Rule by omission.** `cons(form="absence", of="guard", on=<event>, expr="<the check that is not made>")`,
  plus the positive rule showing what then happens, if known.
- **Indistinguishability.** Encode each case as its own rule, then
  `cons(form="equivalence", cases=[…], observable=["status","message","body"], rules=[ids])`. The checker verifies
  that the listed rules really have equal `respond` effects on the listed aspects. `timing` as observable cannot be
  verified by code.
- **Formulas.** `defn(name="leftover[m]", expr="budget[m] + … + if(carryover[m-1], leftover[m-1], max(0, leftover[m-1]))")`.
  Index with `[m]`, `[m-1]`. Aggregates have no syntax: use an opaque call (`sum_over(expense_categories, …)`)
  and explain the domain in `note`/`gloss`. Evaluable functions: `max min abs ceil floor round clamp(x,lo,hi)
  if(c,a,b) pow len`.
- **Overloaded term.** Two `def`/`term` units with the same `name` and disjoint `if`/`when` scopes; link them with
  `rel("contrasts", …)`.
- **Emergent behaviour** (follows from several rules, stated nowhere): encode the consequence as its own unit with
  `ep="inferred"` and `rel("derived_from", <each contributing unit>)`.
- **Examples from tests.** `example(of=[unit], given={"to_budget": 9000, "amount": 20000}, expect={"budget": 10000})`.
  Keys are X symbols; `expect` keys are post-state values of `set_` targets or `def` names. They become scenarios
  and are checked against evaluable defs/rules.
- **Source conflict.** The envelope text is auto-copied. Add structure when the dispute is about a concrete value:
  `sides("ACT-011", side("doc", "following 12 months", field="span", value="12mo"), side("code", "until the latest
  existing month", field="span", value="latest_existing_month"))`.
- **Open question (epistemic unknown).** `caveat(aspect="open_question", text=…, topic=[symbols/events],
  looked_at=[…], about=[unit ids])`. Facts that *were* established inside the question still become normal units
  (with their own `ep`).
- **Labels** are short titles (≤ 70 chars) and must not carry facts that are not also in a typed field.
- **Symbols** are lowercase dotted paths, at most 4 segments, each segment a noun-like token
  (`otp.sent_to`, `config.trash.days`, `req.force`, `caller.is_superuser`). Do not smuggle sentences into
  identifiers; if a condition has no honest symbolic form, write a prose atom: a quoted string in boolean position
  (`"'identity is not syntactically an email'"` → `if_="'identity is not syntactically an email'"`).

## 3. X in one minute
`and or not implies` · `== != < <= > >= in not in` · `+ - * /` · calls `f(a, b)` · index `x[m-1]` · lists `['a','b']`
· literals `10`, `0.9`, `180s`, `'text'`, `true false null`. Conditions in `if` are a list = conjunction.

## 4. Modality
| source wording | encode |
|---|---|
| does / returns / shall | `mod="must"` (default) |
| must not / never / does not | `mod="must_not"` on the rule, or `neg=True` on the one effect |
| may / can happen / is possible / is allowed | `mod="may"` |
| should (advice, obligation on a client or UI, not enforced) | `mod="should"` |
| is not guaranteed / best effort / might be lost | `mod="not_guaranteed"`, or `best_effort=True` on the effect |
| at most once / single use / idempotent | `constraint` form `idempotency` |
| eventually / in the background | effect `timing` |
| only if | the condition goes into `if`; add an explicit negative rule if the source states the refusal |

## 5. Relations
`exception_of` (this unit overrides/qualifies the target under extra conditions) · `derived_from` (this unit is a
consequence of the targets) · `contrasts` (siblings that differ; overloaded term) · `depends_on` · `see`.

## 6. Encoding a change
Native change objects passed to `Model.apply`:
```json
{"op": "add",    "unit": { …full unit… }}
{"op": "modify", "id": "PB-009.max", "set": {"default": 3}, "unset": ["note"]}
{"op": "modify", "id": "PB-001.2", "unit": { …full replacement… }}
{"op": "remove", "id": "IMM-016.1"}
{"op": "observe", "observation": {"id": "PB-900", "repo": "pocketbase", "sha": "…", "epistemic": "explicit",
                                   "intent": "intended", "researcher": "…", "evidence": [ … ]}}
```
Procedure for a neutral change ("op, target observation id, new claim"):
1. `units_for_observation(target)`; render them (`render(ids, "spec")`) and compare with the new claim fact by fact.
2. For each fact that differs, change the **smallest field**: a number → the `term`'s `default`/`min`/`max`; an
   operator or condition → the rule's `if` list (give the whole new list); an outcome → the rule's `then` list.
3. New facts → `add` units under the target observation id (pick unused local names) reusing existing events and
   symbols. Facts no longer claimed → `remove` the unit (and any `example` / `caveat` whose `of`/`about` points
   only at it).
4. `op: add` of a whole new observation → an `observe` change with the envelope, then `add` units.
5. `op: remove` of an observation → `remove` every unit returned by `units_for_observation` whose `obs` is only that
   observation; for shared units drop the id from `obs` with a `modify`.
6. Run `check()`; commit.

## 7. Worked examples

### 7.1 Guarded outcomes with an order (PB-001)
Claim: request-otp returns 404 when the collection is missing or not an auth collection, 403 when OTP is disabled;
both checks happen before the body is read.
```python
OTP_REQ = "http:POST /api/collections/{collection}/request-otp"
rule("PB-001.1", on=OTP_REQ, actor="anyone", group="pb.request_otp", seq=1,
     if_="not collection.exists or collection.type != 'auth'", then=[respond(404)])
rule("PB-001.2", on=OTP_REQ, actor="anyone", group="pb.request_otp", seq=2,
     if_="config.otp.enabled == false", then=[respond(403)])
rule("PB-001.3", on=OTP_REQ, actor="anyone", group="pb.request_otp", seq=3,
     if_="'request body unparsable' or req.email == '' or not is_email(req.email) or len(req.email) > 255",
     then=[respond(400)])
cons("PB-001.4", "ordering", seq=["PB-001.1", "PB-001.2", "body_bind", "PB-001.3"], strict=True)
```
(`'request body unparsable'` is a prose atom; `is_email` is an opaque predicate; `body_bind` in the ordering is a
free identifier for a step that has no unit.)
Stored form of the second unit:
```json
{"id":"PB-001.2","kind":"rule","obs":["PB-001"],"on":"http:POST /api/collections/{collection}/request-otp",
 "actor":"anyone","group":"pb.request_otp","seq":2,"if":["config.otp.enabled == false"],
 "then":[{"do":"respond","status":403}],"ep":"explicit","intent":"intended"}
```

### 7.2 Saturating action with test examples (ACT-018)
Claim: transferAvailable adds to the category's budget an amount clamped to between 0 and the current To Budget;
never makes To Budget negative, does nothing when To Budget is not positive, never lowers the budget.
```python
TA = "call:transferAvailable"
rule("ACT-018.1", on=TA, then=[set_("budget[m]", "budget[m] + clamp(req.amount, 0, max(to_budget[m], 0))")],
     label="To Budget -> category, saturating", rel=[rel("contrasts", "ACT-019.1")])
cons("ACT-018.2", "invariant", holds="to_budget[m] >= 0 or to_budget[m] == to_budget_before", scope=TA, enforced=[TA])
rule("ACT-018.3", on=TA, if_=["to_budget[m] <= 0"], then=[none()], rel=[rel("derived_from", "ACT-018.1")])
cons("ACT-018.5", "absence", of="effect", on=TA, effect=respond(error="any"),
     note="silent saturation: the caller gets no signal that less (or nothing) was moved")
example("ACT-018.e1", of="ACT-018.1", given={"to_budget[m]": 9000, "budget[m]": 1000, "req.amount": 3000},
        expect={"budget[m]": 4000})
example("ACT-018.e2", of="ACT-018.1", given={"to_budget[m]": 9000, "budget[m]": 1000, "req.amount": 20000},
        expect={"budget[m]": 10000})
```
`check()` evaluates both examples against the `set_` expression of ACT-018.1. A special case that restates a general
rule (ACT-018.3) carries `derived_from` so that the checker does not treat the pair as competing rules.

### 7.3 Retention: config terms + piecewise def + job rule (IMM-015, IMM-016)
```python
term("IMM-015.days", "config.trash.days", "config", "int", unit="d", default=30, min=0,
     obs=["IMM-015", "IMM-016", "IMM-018", "IMM-036"])
term("IMM-015.enabled", "config.trash.enabled", "config", "bool", default=True, obs=["IMM-015", "IMM-016"])
defn("IMM-015.ret", "trash.retention", "config.trash.days * 1d", if_=["config.trash.enabled == true"])
defn("IMM-016.ret", "trash.retention", "0d", if_=["config.trash.enabled == false"],
     rel=[rel("contrasts", "IMM-015.ret")], note="configured config.trash.days is ignored")
rule("IMM-015.1", on="job:AssetDeleteCheck", if_=["asset.deleted_at <= now - trash.retention"],
     then=[emit("job:AssetDelete", note="deleteOnDisk: true")])
```
`guarded_by("config.trash.days")` finds IMM-015.1 through the def; the two defs have provably disjoint scopes, so
they are a piecewise definition, not a conflict.

### 7.4 A change
Neutral change: *modify PB-009: "at most 3 attempts per 180-second window"*.
`units_for_observation("PB-009")` shows the constant `PB-009.max` (`const.otp_attempts.max`, `default: 5`) and the
rule `PB-009.2` comparing against it. Only the number changed:
```json
{"op": "modify", "id": "PB-009.max", "set": {"default": 3}}
```
Had the claim changed the operator or added an exemption, the rule's `if` list would be replaced instead.

A second change, *add to IMM-009: "restore-all also emits an AssetRestoreAll event"*: the existing unit `IMM-038.2`
says the opposite with a negated effect (`emit("event:AssetRestoreAll", neg=True)` on `http:POST /trash/restore`).
The change is a `modify` of that unit's `then` list (drop `neg`), not a new rule; adding a new rule instead would
leave both in the store, and `check()` would report `contradictory_rules` only if the new rule's `if` list is equal
to or nested in the old one.

## 8. Conventions for things that have no primitive (used in the discovery encoding)
These are bends, not features. Use them so that at least the spelling is shared.
| need | convention |
|---|---|
| pre-state value inside an invariant | symbol suffix `_before` (`to_budget_before`) |
| "the request is allowed / passes the gate" | the refusing response with `neg=True` (`respond(403, neg=True)`), or an `emit("event:<next step>")` |
| "no error of any kind is returned" | `respond(error="any", neg=True)`, or `cons(form="absence", of="effect", effect=respond(error="any"))` |
| error type the source does not name | `respond(error="unspecified")` |
| result of a background job | `respond(error="JobStatus.Failed")` / `respond(error="JobStatus.Success")` on a `job:` rule |
| boolean / value return of a function | `respond(body="true")`, `respond(body="<X expression>")` |
| a UI offers an action | rule on a `ui:` event, or `emit("ui:menu item <name>")` |
| parameters of an emitted job / payload shape | effect `note` |
| aggregate or quantifier | opaque call: `sum_over(domain, value, filter)`, `count_where(set, predicate)`, `any_id(list, predicate)` |
| for-each over a range | effect-level `if_` over a free index (`if_="k >= m and k <= budget_range.end"`) and say so in `note` |
| a status condition that describes the case but is not an enforced guard | keep it in `if` and add `rel("contrasts", <the absence-of-guard unit>)` |
| a rule that restates a special case of another rule | `rel("derived_from", general)`; a rule that overrides it: `rel("exception_of", general)` |
| effect-level condition with the Python helpers | pass `if_="…"` to the effect helper (a string, not a list) |

## 9. Checklist before committing an encoding
- Every number of the claim is a literal in a typed field, with its unit and the source's operator.
- Every config / constant / enumerated state used in a condition has a `term`.
- Rules on the same event with nested condition sets either share a `group` with different `seq`, or are linked
  with `exception_of` / `derived_from`.
- `check()` returns no finding you cannot explain. `stats()` tells you how much ended up in notes and prose atoms.
