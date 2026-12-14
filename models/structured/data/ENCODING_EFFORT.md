# Encoding effort and bends (discovery set)

All 153 observations are encoded; nothing is listed in a NOT_ENCODED file.

## How the encoding was produced
- The schema, expression language, guide and tooling were written first. The four repositories were then encoded
  by hand by four parallel instances of the same model (one per repository), each following `ENCODING_GUIDE.md`
  and validating with `build.py <repo>`. They did not coordinate; conventions differ between files (see DESIGN §6.15).
- Wall-clock per repository: roughly 4–6 minutes of model time, 185–200k tokens each. No human reviewed the result.
- Mechanical, not hand-encoded: evidence envelopes; 142 caveat units carrying `uncertainty` / `conflicts` text verbatim.
- After the first full build the checker reported 15 findings on the hand encoding: 7 undeclared config symbols
  (2 terms added, 1 expression rewritten), 6 absence constraints flagged against rules that were disjoint only
  through their `if` or `to` (checker refined), 2 overlapping rules that restate each other (checker now honours
  `derived_from`), and 1 genuine modelling clash (IMM-007.1 vs IMM-031.1, resolved with a `contrasts` relation).
  The baseline now checks clean; that is partly the result of tuning the checker on this data.

## Counts
| repo | observations | units | rule | constraint | term | def | example | caveat (hand / auto) |
|---|---|---|---|---|---|---|---|---|
| actual | 38 | 212 | 75 | 40 | 13 | 28 | 15 | 3 / 38 |
| pocketbase | 37 | 249 | 90 | 48 | 44 | 13 | 15 | 3 / 36 |
| temporal | 40 | 229 | 134 | 36 | 15 | 4 | 6 | 2 / 32 |
| immich | 38 | 174 | 77 | 29 | 10 | 10 | 9 | 3 / 36 |

## Where the representation was bent (as reported by each encoder)

### actual
- ACT-001/002/007/027: aggregates over category sets are opaque `sum_over(domain, value, filter)` calls; the domain is in a note.
- ACT-001/002/003: month-boundary behavior forced into rules on an invented event `time:month boundary m-1 -> m`, duplicating the recurrence def.
- ACT-003: "which month's flag is read" bent into `ordering`; the conservation invariant uses an invented opaque predicate `counted_in(...)`.
- ACT-006: "0 is indistinguishable from absent" is an equivalence with a prose atom.
- ACT-007/015: overloaded `carryover` = three terms with one name; the m-1 vs m difference lives in `gloss`.
- ACT-008: boolean return as `respond(body="true"/"false")`; "silently saturating" is a note.
- ACT-009: doc-vs-code argument name and return type only as `sides`; `APIError` assumed for two checks.
- ACT-010/012: "menu item is offered" as `emit("ui:menu item …")`.
- ACT-011/015/024/030: fan-out over existing months is an effect-level `if` over a free index `k`.
- ACT-014: counterfactual "would report" as a `may` rule plus a `not_guaranteed` invariant.
- ACT-016: months encoded as integer indices so the examples evaluate; "latest allocation" defined in a gloss.
- ACT-017: hysteresis as an invariant over an invented `budget_range.end_previous`.
- ACT-018/030/033: invented `*_before` symbols for pre-state.
- ACT-019/020/021: from/to roles as index names; `available[from]` explained in a note.
- ACT-020: `detail.no_op_when` could not be reconciled with the claim wording; the claim was encoded.
- ACT-021: three near-duplicate defs added so the test cases are checkable.
- ACT-022: note text, locale and wall-clock date in an opaque `format(...)` call plus a note.
- ACT-023/028: "row absent vs zero" as opaque `exists(...)`; two event names invented.
- ACT-025: window rule split into four defs; rounding subtlety in a note; example `activity_sum` values back-derived from results.
- ACT-026: coercion via opaque predicates; "throws in whichever formula recomputes first" lost.
- ACT-029: "stored separately per budget type" is one opaque predicate.
- ACT-031: advisory-at-server split into a `should` rule and an absence of guard; the link is implicit.
- ACT-032: base case as four scoped defs, not linked to the recurrence.
- ACT-035: "eventually consistent with the formula" reduced to `emit("recompute:…")`.
- ACT-036/037/038: open questions are prose; ACT-038 is an absence of evidence whose content is `searched` plus a note.

### pocketbase
- PB-002/003/004: equivalence passes only because bodies share the placeholder `{"otpId": "string"}`; which id is returned is in effect notes.
- PB-003: digit alphabet bent into `values` on a string term; "not awaited" as async + a free-string ordering.
- PB-004: "10 or more" stored as constant 9 with `>`; moving window only in a gloss; dev-mode bypass is a disjunct.
- PB-005: "client already got 200 and never learns" is a negated respond plus a note.
- PB-008/018/027: "evaluated at use time against current config" is a note plus an inferred `may` rule.
- PB-009: composite key and fixed window in `scope`/`gloss`; nine-step tested sequence became nine independent examples (order lost).
- PB-010: "consumed regardless of final outcome" as three invariants over opaque `otp.deleted`.
- PB-011/023: absences with a prose-atom `expr`.
- PB-013: cascade as a derived rule with `derived_from`; nothing checks the chain; per-step epistemic status not expressible.
- PB-015: timing equivalence recorded, unverifiable.
- PB-016: ordered fallback search as two defs with opaque functions.
- PB-017: index-collation dependence as one def over invented symbols.
- PB-018/019: tri-state AuthRule reduced to an invented enum; "allowed" as negated `respond(403)`; five near-identical rules for five endpoints.
- PB-022: overloaded 401 and `ErrMFA` in a note; MFA session fields in an effect note.
- PB-025: "step 1 and step 2 can disagree" note-only.
- PB-026: per-user feasibility gap as a `not_guaranteed` invariant with a prose atom.
- PB-028: eviction policy and latency coupling in notes.
- PB-029/033: "revocation is a consequence of key derivation" as def + `set token.valid=false` + absence of operation.
- PB-031: "invalid credential changes the actor" as negated `respond(error="any")` plus `set caller.class`.
- PB-032/034: "superuser does not override here" only implicit in conditions.
- PB-036: label matching as an opaque `rate_limit.exceeded([...])`; contrast with PB-009 written as `sides` although not a source conflict.
- PB-037: caveat text plus one absence of evidence.

### temporal
- TMP-001: "no trace across components" as three negated emits on invented names.
- TMP-002: data location by stage as a pseudo-variable `update.request.location`.
- TMP-003/020: non-guarantee as invariant on invented `update.durable`; the crash/retry interleaving is one prose atom.
- TMP-005/006: "same outcome for both callers", "get-or-create" as a note and a fake invariant.
- TMP-009/010: synthetic events `event:persistence_commit/rollback`, invented flag `update.accepted_same_wft`; chains stored twice (rules and ordering).
- TMP-011: racing timers as invented `timer.first`; `respond(status="OK")`.
- TMP-013..018: response channel squeezed into `body`; five matrix cells left unassigned because the source is silent.
- TMP-014: "same failure on later repeats" needed a duplicated effect.
- TMP-017: "caller sees the absence of a response" as negated respond plus eventual DeadlineExceeded.
- TMP-021: disjunctive obligation as one emit with `"msg:Acceptance | msg:Rejection | msg:Response"`.
- TMP-022/037: limit bypass via `not_required` and `absence of=limit`; SDK version dependence not encoded.
- TMP-023/024/025: "(N)" placeholders literal; "0 disables" as rule condition plus gloss.
- TMP-027: ordering items are prose phrases.
- TMP-028/029: "speculative = not persisted" and "caller only sees a delay" are notes.
- TMP-030/031: unspecified errors as `error="unspecified"`; max ID length has no term (key not in the observation).
- TMP-036: locking discipline as an invariant over invented symbols.
- TMP-039/040: free text.

### immich
- IMM-002: "eventually via an event and two job hops" as an ordering mixing unit ids and event names.
- IMM-003/005/010: bulk quantification via opaque `any_id(req.ids, p)`.
- IMM-004: matrix on an invented event setting an invented `access.granted`.
- IMM-006: invariant over a made-up `endpoint.required_permission`.
- IMM-007: the state machine as a whole is not a unit; removal is `delete("asset")`, not a state value.
- IMM-008/032: truth-table meanings only in example labels; `deletedAt: "set"` placeholder.
- IMM-009/010/012: per-asset and per-request effects in separate rules; invented `restored_rows`.
- IMM-011/014: "200 but nothing happens" as `respond(200)` plus negated sets.
- IMM-013: cross-user drain as absence of guard plus `not_required`.
- IMM-016: "immediately means next nightly run" only in the auto caveat.
- IMM-017: retention interval as invariant over invented `asset.removal_delay`, `queue.latency`.
- IMM-018: retroactivity as a synthetic rule setting a fictional `asset.effective_expiry`.
- IMM-020: emergence only in `derived_from` relations and the conflict caveat.
- IMM-021/023: job result as `respond(error="JobStatus.Failed"/"JobStatus.Success")`.
- IMM-022/025/038: job parameters and payload shape in effect notes.
- IMM-024: "usage lags" only as an absence of effect.
- IMM-027: opaque `count_where`.
- IMM-028: ambiguous doc sentence as prose in `sides`.
- IMM-029/030: invented `album.asset_visible`, `upload.blocked`.
- IMM-031: "idempotent in state, not in the temporal side effect" is a note.
- IMM-034: claim about test coverage as absence of evidence with a prose atom.
- IMM-035/036/037: free text; IMM-037 "UI does not offer undo" bent into a `must_not` rule with `none()`.
