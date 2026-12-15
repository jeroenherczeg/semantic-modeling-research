# Typed assertions expected by `detect.py --method typed` (variant D)

A unit may carry `typed`: a list of assertion objects that restate, formally, the checkable part of the unit's sentence.
Typed assertions are optional. A unit without them is invisible to the `typed` method (it is still judged by `llm`, which prints the assertions next to the text).
The comparison is purely symbolic: two assertions are compared only when their identifying fields are **spelled identically** after normalisation (lower case, every run of non-alphanumeric characters becomes `_`).
Use glossary concept ids for `subject`, `entity`, `action`, `event` wherever one exists, and reuse the `attr` spelling already used elsewhere in the same repository.

## Shared building block: condition

```json
{"subject": "<concept id>", "attr": "<attribute>", "op": "eq|ne|lt|le|gt|ge|between|in", "value": <number|string|bool|[lo,hi]|[v1,v2,...]>, "unit": "<unit, optional>"}
```

- `op` defaults to `eq`. Accepted aliases: `=`, `==`, `!=`, `<`, `<=`, `>`, `>=`, `min` (= `ge`), `max` (= `le`), `at_least`, `at_most`.
- `between` takes `[lo, hi]`, both inclusive. `in` takes a list of symbolic values.
- Numbers are compared as intervals after unit conversion; strings and booleans as symbols. A number is never compared with a symbol.
- Units. Time (converted to seconds): `ms`, `s`, `sec`, `min`, `h`, `d`, `day(s)`, `week(s)`, `month(s)` (30 d), `year(s)` (365 d). Size (to bytes, 1024-based): `b`, `bytes`, `kb`, `mb`, `gb`, `tb`. Dimensionless: omit `unit` or use `count`. Other: `percent`, `chars`, `digits`, `attempts`, `requests`. Any other unit string is its own dimension with no conversion. Two conditions are compared only within one dimension.

## 1. `quantity`: a value, limit, default or enumerated property

```json
{"kind": "quantity", "subject": "otp", "attr": "length", "op": "ge", "value": 4, "unit": "digits",
 "modality": "always", "when": [<condition>, ...]}
```

- `modality` (default `always`): `always` = holds in every case covered by `when`; `default` = initial or default value that configuration may change; `possible` = at least one case exists ("can be configured to ...").
- `when` (optional): the situation in which the assertion holds.
- Also use it for non-numeric facts: `{"kind":"quantity","subject":"rejected_update","attr":"recorded_in_history","value":false}`.

## 2. `transition`: a state change

```json
{"kind": "transition", "entity": "asset", "from": "trashed", "event": "restore", "to": "active",
 "allowed": true, "when": [<condition>, ...]}
```

- `from` may be `"*"` (any state). `allowed: false` states that the event is refused in that state (`to` may be omitted).

## 3. `precondition`: what must hold for an action to take effect

```json
{"kind": "precondition", "action": "hold", "requires": [<condition>, ...], "when": [<condition>, ...]}
```

## 4. `postcondition`: what holds after an action

```json
{"kind": "postcondition", "action": "hold", "when": [<condition>, ...], "ensures": [<condition>, ...]}
```

## What the method reports

Only assertions of changed units that are new relative to the units they replace are tested, against every other unit of the resulting specification.

| Pair | Reported when |
|---|---|
| quantity / postcondition `ensures` on the same `subject` + `attr` + dimension (and, if both name one, the same `action`) | the two constraints cannot hold together (empty interval intersection, different symbols, `eq` vs `ne`). Skipped for `default` vs `possible` and `possible` vs `possible`. |
| transition vs transition, same `entity` + `event`, same `from` (or `*`) | different `to`, or allowed vs not allowed |
| precondition vs postcondition of the same `action` | the postcondition's `when` contains a condition that cannot hold together with a `requires` condition (the action has an outcome in a situation the precondition excludes) |
| precondition vs precondition of the same `action` | `requires` conditions on the same `subject` + `attr` cannot hold together |

Contexts: the `when` lists of the two assertions are compared. Provably disjoint (two conditions on the same `subject` + `attr` that cannot hold together): nothing is reported. Identical: a finding that decides the verdict. Otherwise (general rule versus a conditional case): reported under `weak_findings` only and the verdict is not affected, because that pattern is usually a refinement.

## Known limits (by design, it is a baseline)

- Synonymous spellings (`lifetime` vs `duration`, `otp` vs `one_time_password`) are never matched.
- No reasoning across more than two assertions, no arithmetic between quantities, no temporal logic.
- Broken dependencies (a unit relying on behaviour that another change removes) are not expressible, except as a postcondition situation excluded by a precondition.
- A removal is never one side of a typed finding.

`selftest_typed.py` runs the method on a synthetic view that exercises each rule.
