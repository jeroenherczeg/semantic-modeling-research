import json, os
R = []
def add(obs, what, did, missing, sev):
    R.append({"obs_id": obs, "what_could_not_be_expressed": what, "what_you_did_instead": did, "missing_capability": missing, "severity": sev})

# 1. cross-references to observations outside the encoded set
X = "a link whose target is an observation (not a statement) or a statement that is not in the store; check() reports any such link as dangling-link error"
for o, t, w in [("CAL-009", "CAL-016", "conflicts: 'Contrast with CAL-016: reserved slots are filtered after generation and do not re-anchor the grid' (a contrasts link)"),
                ("CAL-023", "CAL-020", "hard_to_model: boundary semantics 'must match those of the conflict check (CAL-020)' (a depends-on link)"),
                ("OUT-020", "OUT-021", "hard_to_model: 'See OUT-021 for the resulting asymmetry' (a jointly-imply/depends-on link)"),
                ("OUT-031", "OUT-028", "uncertainty: 'Unlike the API path (OUT-028), the task does not create a documents.permanent_delete event' (a contrasts link)"),
                ("OUT-036", "OUT-024", "claim text: 'per OUT-024, an active published parent in the same collection would then be kept' (a depends-on link)"),
                ("MED-035", "MED-001", "uncertainty: exactly one order exists is 'inferred from MED-001' (a jointly-imply link)")]:
    add(o, f"explicit cross-reference to {t}, which is outside the 45-observation sample: {w}", "dropped the typed link; the reference survives only as free text in the verbatim claim / observation record", X, "lossy")

# 2. content that exists only in uncertainty / conflicts / hard_to_model / detail
Y = "statements can only be verbatim spans of the claim; uncertainty/conflicts/hard_to_model/detail are opaque per-observation text: no kind, modality, entities, facts or links, and not in the search index"
for o, w, sev in [
 ("CAL-015", "open question stated only in uncertainty: where (or whether) a slot whose seats are all taken is removed from the slots response; plus 'counter increments once per booking row, not per attendee/seat'", "lossy"),
 ("CAL-029", "unknown stated only in uncertainty: behaviour when the rolling window crosses a DST change in the booker's zone", "lossy"),
 ("CAL-033", "unknown stated only in uncertainty: whether booking creation re-checks availability and so indirectly enforces the rolling window", "lossy"),
 ("CAL-034", "behaviour stated only in hard_to_model/uncertainty: the rescheduled booking is excluded from the count; yearly limits take a different code path", "lossy"),
 ("CAL-036", "uncertainty-only facts: buffers of the original booking are released with it (inferred); no ownership check of rescheduleUid on this path", "lossy"),
 ("OUT-007", "source conflict stated only in conflicts: the model treats unpublish-of-draft as an idempotent no-op while the policy rejects it with 403 - cannot become a `conflict` statement with a `contradicts` link because the dissenting sentence is not in the claim; also 'a direct document membership does not suffice' (uncertainty)", "lossy"),
 ("OUT-022", "behaviour stated only in uncertainty: collectionId with an active document is ignored; a revisionId for an archived/deleted document is silently ignored (inferred)", "lossy"),
 ("OUT-030", "behaviour stated only in uncertainty: a reference from another TRASHED document also keeps the attachment; attachments of a just-restored document could still be scheduled (both inferred)", "lossy"),
 ("OUT-031", "uncertainty/detail-only content: no guaranteed upper bound on purge time; 30 hard-coded independently in server and client; no permanent_delete event from the task; retry attempts 3, exponential backoff 15 min, partitionWindow 15 min (numbers that step 9 forbids as facts because they are not in the statement text)", "lossy"),
 ("OUT-032", "source conflict stated only in conflicts: UI text says 'all the documents in Trash' and 'immediate' vs server deleting a permitted subset asynchronously - no conflict statement / contradicts link possible", "lossy"),
 ("OUT-035", "uncertainty-only behaviour: pins are not restored when the document is restored; archiving does not remove pins", "lossy"),
 ("MED-008", "source conflict stated only in conflicts/uncertainty: doc says 'total is zero and covered by credit lines', code predicate also admits zero-total carts without credit lines and negative totals - no conflict statement / contradicts link / [docs] fact possible", "lossy"),
 ("MED-017", "source conflict stated only in conflicts: doc says one reservation 'for each product variant', code/test create one per (line item, inventory item) pair", "lossy"),
 ("MED-022", "uncertainty-only behaviour: the check runs after the order is created and relies on compensation; backorder-allowed variant with no channel location gets location_id undefined", "lossy"),
 ("MED-025", "unknown stated only in uncertainty: what the caller sees when the 3 s lock timeout fires; detail-only rule: spend budget counts '+ adjustment amount per action'", "lossy"),
 ("MED-016", "detail-only content: the full 8-step sequence (hooks, reservation-item.created event, add order transactions, release lock)", "lossy"),
 ("CAL-013", "detail-only values: allowed buffer values [5,10,15,20,30,45,60,90,120] minutes", "awkward"),
 ("OUT-018", "detail-only value: the root document also gets deletedById = actor (claim only says lastModifiedById)", "awkward"),
]:
    add(o, w, "left in the observation record verbatim (rendered under every statement of the observation); not a statement, no annotations", Y, sev)

# 3. sub-sentence structure
Z = "splitting below sentence level; per-clause kind/modality/epistemic"
for o, w in [
 ("CAL-036", "one sentence holds three independent effects of rescheduleUid (booking not busy; calendar busy removed; lookup window widened)"),
 ("OUT-032", "sentence 0 is both a permission (admins only) and a rate limit (10 requests per hour): one kind and one modality slot for two rules"),
 ("OUT-013", "a 12-cell ability matrix for the archived state (6 allowed, 6 denied) plus a 403 case, and the splitter did not cut before 'documents.update' so both sentences are one unit; allowed (may) and denied (must-not) clauses share one modality"),
 ("MED-013", "sentence 0 holds two distinct failure cases with different messages"),
 ("MED-022", "one sentence holds the rule, two alternative error messages and its 'unless backorder' exception; the exception cannot be a separate statement with an exception-of link"),
 ("MED-029", "sentence 0 holds a four-branch error mapping"),
 ("MED-016", "sentence 0 lists five parallel operations (three link kinds inside the first)"),
 ("OUT-022", "sentence 2 holds mode (a) with three requirements and a non-effect"),
 ("MED-015", "a cart->order field mapping table in one sentence; uncertainty says only some fields are test-asserted, which cannot be attached to those fields"),
 ("CAL-003", "uncertainty applies to one clause of sentence 0 (the env-var fallback is code-only)"),
 ("CAL-009", "one sentence mixes an explicit, test-asserted outcome (the shifted grid) with an inferred explanation (subtract-then-generate); the observation is 'inferred' as a whole"),
]:
    add(o, w, "kept as one statement; put the clauses in conditions with '=>' where possible, or a statement-level `u=` note; inherited status for the whole", Z, "awkward")

# 4. kinds / modalities that do not exist
add("CAL-034", "sentence 3 ('Tests for PER_WEEK duration limits ... are skipped') is a statement about missing test coverage, not about behaviour", "approximated as kind `open`, modality `unknown`, about duration_limits", "a kind for evidence/coverage statements", "awkward")
E = "a kind (or link type) for a worked example / test case, and checking of example values against the rule"
for o in ["CAL-003", "CAL-013", "CAL-022", "CAL-029", "CAL-034", "OUT-031", "MED-008", "MED-017"]:
    add(o, "a sentence that is a concrete tested example of the preceding rule (numbers are illustrative, not limits)", "approximated as kind `rule`, modality `is`, with a `refines` (or `jointly-imply`/`depends-on`) link to the rule; no facts written for the example numbers", E, "awkward")
add("CAL-018", "the documentation's hedge 'typically' (expire after 10 minutes)", "modality `is`; hedge lives in the verbatim text only; fact reservation.lifetime[docs] = 10 minutes reads as unhedged", "hedged / approximate modality or fact", "cosmetic")
add("MED-029", "a POSSIBLE, unresolved conflict ('read literally', 'Possible conflict ... unresolved')", "approximated as kind `conflict` with a `contradicts` link (check() reports it as a recorded conflict like a certain one); hedge copied into statement uncertainty", "confidence / tentativeness on a link or conflict", "awkward")
for o, w in [("OUT-030", "'only if' (condition) and 'scheduled' (asynchronous, eventual)"), ("OUT-032", "'restricted to' (only-if) and 'limited to 10 per hour' (at-most) in sentence 0"), ("MED-027", "'later' (eventually) and an alternative of two actors in sentence 2")]:
    add(o, f"two modal aspects in one statement: {w}", "picked one modality (the guide says 'strongest' without ranking them)", "more than one modality per statement; a strength order of modalities", "cosmetic")

# 5. facts
add("OUT-015", "status code that is one of two alternatives ('403 or 404')", "approximated as fact value string '403 or 404' (a later '= 403' would be reported as a mismatch)", "set-valued / alternative fact values", "awkward")
add("MED-008", "a predicate that is a conjunction of two inequalities over two quantities (credit_line_total >= 0 AND total <= 0)", "approximated as two independent facts payment_validation.skip_when_credit_line_total >= 0 and .skip_when_total <= 0; the AND is only in the text", "compound predicates in facts", "awkward")
add("OUT-020", "nested boolean permission formula (A AND B AND (C OR (D AND E) OR (F AND G)))", "put in free text: conditions are a flat list (implicitly AND); the OR group is one condition string", "structured boolean conditions", "awkward")
add("OUT-007", "five conjunctive preconditions, each of which is separately deniable (detail.denied_when lists 7 cases)", "five condition strings; only the three tested 403 cases became facts", "tables with enforced completeness", "cosmetic")

# 6. structures
add("OUT-001", "state space as the product of three orthogonal flags; combinations such as 'archived and deleted' are reachable", "four state entities (draft/active/archived/deleted) that other statements read as if exclusive; orthogonality is prose in OUT-001.3", "composite / overlapping states", "awkward")
add("OUT-022", "one endpoint, three modes selected by state, each with its own ability and relevant inputs (a mode table); 'restore' has three meanings", "seven statements with conditions; a `term` entity plus two binary `same-term` links from modes (b) and (c) to (a) - the three-way relation is not one object", "mode tables; n-ary relations", "awkward")
add("MED-028", "a tagged-union response contract (200+order | 200+cart+error | rethrown status)", "facts with ad-hoc qualifiers [success]/[payment-error]; the 'other error' cell has no fact", "response schemas / tables", "awkward")
add("MED-016", "a partial order of side effects (order first; five in parallel; payment authorization last)", "prose plus one depends-on link; fact complete_cart.parallel_operations_after_order = 5", "ordering / sequence relations", "awkward")
add("MED-035", "a confluence property over all interleavings of two actors (same final state, exactly once)", "kind `invariant`, rendered as Property; the two actors are entities with role actor", "properties over sets of executions", "awkward")
add("MED-025", "a race-freedom guarantee (no over-spend under any interleaving) with a bounded wait", "kind `rule`, modality `must`, fact row_lock.lock_timeout = 3 s", "properties over schedules", "cosmetic")
add("CAL-021", "quantifier structure: AND over fixed hosts AND for each group EXISTS a round-robin host", "prose; fact host_aggregation.min_rr_hosts_per_group >= 1", "quantification over sets", "cosmetic")
add("MED-037", "a rule that is the composition of two artefacts (subscriber filter + workflow condition) and holds only for callers going through the first", "three statements; the bypass is an `absence` with an exception-of link", "scoping a guarantee to an entry point", "cosmetic")

# 7. entities / status
add("CAL-033", "whether period type ROLLING (CAL-029) and ROLLING_WINDOW (CAL-033) are the same thing or siblings is not determinable from the sample", "two entities (period_limit, rolling_window) and a `contrasts` link whose note states the doubt", "uncertain entity identity ('possibly the same as')", "awkward")
add("OUT-036", "an observation whose behaviour is definite (code) but whose intent is unknown: envelope epistemic 'unknown' covers the question, not the behaviour sentence", "overrode epistemic to `explicit` on OUT-036.2 by my own reading (guide step 6 allows an override only when the observation says which part is which; hard_to_model says 'the implementation has a definite behaviour')", "guide gives no rule for the status of the factual sentence inside an `unknown` observation", "awkward")
add("CAL-040", "sentence 0 contains both the implementation logic and 'a test file asserts this behaviour'; the observation is inferred/unclear as a whole", "inherited inferred/unclear for both statements; sentence 1 made a `conflict` statement although it reports the implementation, not a document", "per-source attribution inside a sentence; guide's `conflict` kind assumes one sentence = one dissenting source", "awkward")
add("*", "guide step 1 (read all claims of the repository before choosing entities and links) and step 2 ('reuse before you create') cannot be followed for a 15-of-N sample of a repository with no existing entity list", "entities chosen from the 15 sampled claims only; 19 of 101 entities are used by one statement", "guide gives no procedure for partial / incremental encoding of a new repository", "awkward")
add("*", "guide step 2 asks for ~1 entity per 2 statements and also for an entity for every setting, endpoint/action, state and actor; on these claims the second rule alone yields 101 entities for 110 statements", "followed the per-kind rule, missed the ratio", "guide rules conflict; no priority given", "cosmetic")
add("*", "evidence entries (3-7 per observation, kinds code/test/doc/comment) cannot be attached to the statement they support", "kept per observation (known limit 9)", "evidence per statement", "awkward")

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "failures_A.jsonl")
with open(out, "w") as f:
    for r in R:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
import collections
print(len(R), dict(collections.Counter(r["severity"] for r in R)))
