"""Writes ../failures_A.jsonl. Severity: lossy = the typed part says less than / something different from the source
(the fact survives at best in a note); awkward = preserved, but only as prose, an opaque call or an invented symbol
that code cannot use; cosmetic = spelling / convention only."""
import json, os
F = []
def f(obs, what, did, missing, sev):
    F.append({"obs_id": obs, "what_could_not_be_expressed": what, "what_you_did_instead": did,
              "missing_capability": missing, "severity": sev})

f("CAL-003", "interval = FIRST entry of the ordered list [60,30,20,15,10,5] that DIVIDES frequency",
  "approximated as opaque calls first_dividing(...) / any_dividing(...) / multiple_of(...); list order put in a term gloss",
  "no modulo/divisibility operator and no 'first element satisfying a predicate' over an ordered list; a term's values are an unordered set", "awkward")
f("CAL-003", "'Number(env) || 1': an unset, zero or non-numeric env var falls back to 1",
  "approximated as if(x != null and x != 0, x, 1); 'non-numeric' put in the term gloss",
  "no truthiness/NaN notion; a config term cannot say 'no default, absent means fallback elsewhere'", "cosmetic")
f("CAL-003", "times of day / instants in examples (07:22, 04:00Z, 2024-05-31T07:00+05:30) - same problem in CAL-009, CAL-013, CAL-022, CAL-023, CAL-029",
  "put in example values as strings (not comparable); for CAL-023 re-expressed as hour numbers 9/10/11 so the def evaluates",
  "no timestamp, time-of-day, date or time-zone literal in X; only durations", "awkward")
f("CAL-009", "emergent effect of step order: the slot grid re-anchors after every busy block, other slots of the day move",
  "approximated as ordering over six invented step identifiers + def of an invented symbol slot.grid_anchor + note + two examples; nothing derives the shift",
  "no derivation of consequences from an ordering; no generator/sequence construct ('slots every 45 min from range start')", "awkward")
f("CAL-009", "open-ended example lists ('04:00, 04:45, 05:30 ...')",
  "encoded the three listed values as slot.start[0..2]; the continuation was dropped",
  "example values are scalars; no list/sequence/'and so on' value", "cosmetic")
f("CAL-009", "the envelope's `conflicts` text is a CONTRAST with CAL-016 (an observation outside this file), not a source conflict",
  "left to build.py: verbatim auto caveat typed aspect=source_conflict; no rel to CAL-016 (build rejects unknown observation ids)",
  "caveat aspect for 'contrast / related observation'; relations to observations that are not in the same data file (also OUT-020->OUT-021, OUT-031->OUT-028, OUT-036->OUT-024, MED-035->MED-001, CAL-023->CAL-020)", "lossy")
f("CAL-013", "test outcome 'leaves ONLY 10:30Z' (exhaustive result set) and its link to the buffer formula",
  "three boolean example entries slot.available['..'] + note 'only slot left'; examples are not evaluable against the defs",
  "set-valued / exhaustive expectations in examples; examples can only be checked against a def of the same name", "awkward")
f("CAL-015", "a booking is 'blocking' vs 'non-blocking, buffers only' for the availability computation",
  "approximated as create('busy_time:booking_interval', neg) / create('busy_time:buffer_intervals') with invented `what` identifiers",
  "no effect verb for contributing an interval to a computed set (busy time is derived, not created)", "awkward")
f("CAL-015", "count of bookings 'at that exact start/end' with seat references on the same event type",
  "opaque count_where(...) with an invented seated_booking reference; 'once per booking row, not per seat' in a note",
  "aggregates/quantifiers (documented limit 1)", "awkward")
f("CAL-018", "the doc's hedge 'typically 10 minutes' and 'a deployment may set the env var to 10'",
  "sides() with value '10min' vs '5min'; the hedge stays in the prose `says` and in the auto caveat",
  "modality/hedge on one side of a source conflict; checker does not read sides", "cosmetic")
f("CAL-021", "FOR ALL fixed hosts AND FOR EACH host group EXISTS a round-robin host (union within group, intersection across groups)",
  "nested opaque calls intersect_all / union_all + note; the special case as a third def linked exception_of",
  "quantifiers and set algebra over dynamic sets (documented limit 1)", "awkward")
f("CAL-022", "invariant 'every offered slot fits inside ONE host's free range' and the negative requirement 'must not merge'",
  "invariant with opaque exists_host(...contains(...)); absence/operation with opaque merge_overlapping(...)",
  "existential quantifier; absence.of has no value for 'a transformation that is deliberately not applied'", "awkward")
f("CAL-029", "'bookable only up to the END OF DAY in the booker's time zone of now + N calendar|business days'",
  "opaque end_of_day / add_days / add_business_days / today_in; invariant written with <= (the source gives no operator for the last instant)",
  "calendar arithmetic (day boundaries, business days, time zones) in X", "awkward")
f("CAL-029", "event_type.period_type is an enum of which the observations name only ROLLING and ROLLING_WINDOW (same for payment_session.status, webhook.action, event_type.scheduling_type incl. null)",
  "declared the enum term with the known values and wrote 'enumeration may be larger' in the gloss",
  "enum term requires `values` but cannot be marked open/partial, nor include null; table completeness would be wrong", "awkward")
f("CAL-033", "an admitted gap: the comment says the check 'absolutely' must happen for API bookings, the code never does it; enforced on the read path only",
  "absence/guard (what the code does) + a rule mod=should via='api' (what the comment demands) + hand caveat with three sides",
  "no modality or relation for 'required by the source but knowingly not implemented'; `should` means advice, not unmet obligation", "awkward")
f("CAL-033", "'temporary workaround' status of the skip flag",
  "term gloss", "no lifecycle/provisional marker on a unit", "cosmetic")
f("CAL-034", "counting over calendar periods (day/week/month/year) in a time zone chosen by precedence; '23 hourly slots'",
  "rule over invented period.booking_count / booking_limit.value; opaque coalesce(...) for the precedence; examples over invented day.slot_count",
  "aggregation over calendar periods; precedence/fallback chain as a first-class form", "awkward")
f("CAL-034", "three named tests exist but are SKIPPED, so their scenarios are unverified",
  "absence/evidence with a prose atom + searched list", "evidence status 'test present but skipped' (documented limit 5: inert)", "awkward")
f("CAL-036", "the code comment questions its own rationale ('Why?')",
  "note on the rule", "rationale and doubt about rationale have no field (documented limit 13)", "cosmetic")
f("CAL-040", "a branch that exists and is tested but cannot execute because its gate is a constant false (edition-dependent)",
  "def feature.restriction_schedule := false + the intended rule + a derived negated rule + sides(test vs code)",
  "reachability / dead-branch notion; 'which artefact is authoritative' beyond per-unit intent", "awkward")
f("OUT-001", "'there is NO stored lifecycle status'",
  "approximated as absence/effect with an invented set target document.lifecycle_status",
  "absence.of has no value for a missing field/attribute", "awkward")
f("OUT-001", "three orthogonal flags whose combinations are all REACHABLE (deleted draft, archived+deleted, archived in archived collection)",
  "three invariants with mod=may (meaning 'this conjunction can hold')",
  "reachability / product-state-space statements; invariant+may is a bend", "awkward")
f("OUT-006", "memberships are COPIED from the parent to the new document",
  "create('user_membership') / create('group_membership') with the source in an effect note",
  "create has no field assignment / copy-from (documented limit 10)", "awkward")
f("OUT-007", "'a direct document membership does NOT SUFFICE' (a non-sufficient condition)",
  "note on the policy def", "`not_required` expresses not-necessary; there is no field for not-sufficient", "awkward")
f("OUT-013", "ability matrix: an ability is granted / denied in a state",
  "respond(body='true'|'false') on an invented event call:policy.document with req.ability in [...] (guide convention for boolean results)",
  "no 'permitted / denied' effect or authorization unit kind", "cosmetic")
f("OUT-014", "undefined (key absent) vs null vs empty string have three different outcomes",
  "opaque has_field(req, 'reason') for absence; null and '' in X",
  "X has only null; no 'absent/undefined' value", "awkward")
f("OUT-015", "the request MUST fail, with status 403 OR 404 (test accepts either)",
  "two rules with mod=may (403, 404), linked `contrasts`, each also carrying the negated set; 'fails in any case' only in the note",
  "disjunctive effect / set-valued status (documented limit 10); two must-rules would be flagged contradictory", "lossy")
f("OUT-015", "authorization depends on the SHAPE of the request (body keys subset of {id, deprecatedReason})",
  "def with opaque has_field / subset / keys", "no request-shape predicates", "awkward")
f("OUT-018", "for each descendant, deepest first; different attribution rule for root and descendants",
  "set effects on invented descendant.* symbols with 'for each' notes + ordering whose seq is two prose strings",
  "for-each / recursion over a tree; ordering over a computed key", "awkward")
f("OUT-020", "a dead clause in the policy (isDraft && creator can never be true under !isDraft)",
  "only in the verbatim auto caveat", "no way to state 'this condition is unreachable'", "cosmetic")
f("OUT-022", "inputs irrelevant to the selected mode are IGNORED rather than rejected; order of the checks inside a mode is unknown",
  "not_required=[req.revision_id != null] + a negated set for collectionId; same seq for checks whose order is unknown",
  "'ignored input' is not the same as 'not a precondition'; seq cannot say 'order unknown'", "awkward")
f("OUT-022", "authorization failures whose status/error type the observation does not state",
  "respond(error='unspecified') (guide convention)", "none - convention exists; the HTTP status is simply absent", "cosmetic")
f("OUT-030", "reference-counted garbage collection: 'no OTHER team document outside the batch references the id' via a text-search heuristic",
  "def with opaque count_where / matches + note about the missing deletedAt filter",
  "aggregates over a set with exclusion (documented limit 1)", "awkward")
f("OUT-031", "'up to a per-run limit' with no number; lower bound 30 d but explicitly no upper bound",
  "term without default + invented counter in an effect-level if; invariant (lower bound) + not_guaranteed invariant (bound by interval) over invented document.destroyed_at",
  "unknown-valued limits; time bounds 'at least / no upper bound' as a typed form (documented limit 11)", "awkward")
f("OUT-031", "the same number 30 is hard-coded twice (server, client) and the two can drift; UI text with a computed placeholder '<N days>'",
  "two constant terms with identical defaults + glosses; respond(message=...) on a ui: event",
  "no 'must stay equal' link between two constants other than a prose gloss / invariant; no UI display effect", "awkward")
f("OUT-032", "'rate-limited to 10 requests per hour' (what happens above the limit is not stated)",
  "constant term with unit label 'requests/h' + invariant over invented endpoint.accepted_per_hour",
  "rate quantities; a limit whose violation outcome is unknown", "awkward")
f("OUT-032", "'returns success' without a status; scope = per-item policy filter evaluated for the caller; audit event does not say what was deleted",
  "respond(error='any', neg=True) + note; opaque filter(filter(...)); emit with payload in notes",
  "positive 'success' response without status; filtered sets; emit payload (documented limit 10)", "awkward")
f("OUT-036", "an open question whose embedded facts are definite code behaviour but of undeterminable intent",
  "caveat(open_question) with prose text + four inferred/unclear units; absence/evidence with a prose atom",
  "as designed (documented limit 9): the question itself is prose", "cosmetic")
f("MED-010", "error message built from a variable list of provider ids and the region id; 'any processable session whose provider is not enabled'",
  "message stored as a template with <...> placeholders; opaque any_session(...)",
  "message templates with interpolation; quantifier", "cosmetic")
f("MED-013", "coverage relation between two derived sets: profiles(items requiring shipping) is a SUBSET of profiles(options of the methods)",
  "two defs with opaque profiles_of/options_of/filter + rule condition not subset(...)",
  "set relations (subset, membership of derived sets)", "awkward")
f("MED-015", "a field-by-field projection cart -> order, including per-item and per-shipping-method mappings",
  "20 set effects in four rules; per-element mappings over invented order_item.* / cart_item.* with 'for each' notes",
  "mapping/projection between aggregates; field assignment on create; for-each (documented limit 10)", "awkward")
f("MED-016", "five operations run IN PARALLEL (no order among them) between two ordered steps; siblings must be compensated when one fails",
  "one rule holding the five effects + ordering mod=not_guaranteed over five invented step names + a strict ordering around them; compensation not encoded (it is only in hard_to_model)",
  "partial orders / parallel groups in `ordering`; compensation/rollback of sibling effects", "awkward")
f("MED-016", "event priority CRITICAL on order.placed", "effect note", "emit has no payload/attribute fields (documented limit 10)", "cosmetic")
f("MED-017", "cardinality: one reservation per (line item, inventory item) pair",
  "create('reservation_item') with the cardinality in the effect note and in sides()",
  "cardinality / for-each on create", "awkward")
f("MED-025", "serialization guarantee: inside a DB transaction, SELECT ... FOR UPDATE on two row sets in stable id order, re-read under the lock; no over-count under any interleaving",
  "set effects on invented *.row_lock symbols, an ordering whose seq is four prose strings, an invariant over invented lock.wait, the guarantee itself in a note",
  "transactions, locks, lock ordering and race-freedom properties (documented limit 3)", "lossy")
f("MED-025", "what the caller sees when the 3 s lock timeout fires is unknown",
  "rule with respond(error='unspecified'), ep=inferred + note", "an outcome that is known to exist but is unknown", "cosmetic")
f("MED-028", "the failure outcome is a tagged union inside a 200 response; clients must discriminate on body.type",
  "body as nested JSON with symbol names as strings; equivalence on `status` between success and payment failure; client rule whose only effect is none(note=...)",
  "response body schema / discriminator; an obligation on a client that is a decision procedure, not an effect", "awkward")
f("MED-028", "errors[0].type (field access after an index)",
  "invented symbol workflow.first_error.type + note", "X grammar: no member access after an index", "cosmetic")
f("MED-029", "the outcome depends on the CLASS of the exception raised two layers down; the consequence is hedged ('read literally', not confirmed)",
  "invented predicate module.error.is_medusa_error; derived rule with ep=inferred + note + sides",
  "epistemic hedge on a derived consequence beyond ep=inferred; exception class as a typed notion", "awkward")
f("MED-035", "confluence: any interleaving of two actors reaches the same final state exactly once",
  "equivalence over two invented cases with free-string observables (not checkable) + examples + idempotency(exactly_once, ep=inferred)",
  "properties over interleavings/schedules; equivalence is only checked on respond fields of listed rules", "awkward")
f("MED-035", "lock with 30 s timeout / 120 s TTL taken around some steps and released before another",
  "two constant terms + ordering over invented step names + an inferred timeout rule",
  "lock scope / TTL semantics", "awkward")
f("MED-037", "the effective rule is the composition of a subscriber filter and a workflow condition; it disappears for callers bypassing the subscriber",
  "two subscriber rules + def + absence/guard + a may-rule with via='direct'",
  "composition across layers is asserted with derived_from, not derived (documented limit 6)", "cosmetic")
f("*", "`detail` and `hard_to_model` of the envelope (pipelines, allowed buffer values, retry policy, state_after tables, rationale)",
  "encoded detail facts that added numbers or structure (CAL-013 values, OUT-031 retry/partition terms, MED-016 sequence); hard_to_model rationale mostly dropped",
  "guide gives no rule whether `detail` must be encoded; build.py copies neither field", "lossy")
out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "failures_A.jsonl")
with open(out, "w") as fh:
    for r in F:
        fh.write(json.dumps(r, ensure_ascii=False) + "\n")
import collections
print(len(F), dict(collections.Counter(r["severity"] for r in F)))
