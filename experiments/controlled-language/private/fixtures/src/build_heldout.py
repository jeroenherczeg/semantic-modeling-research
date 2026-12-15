import json, sys
ROOT = "/home/jeroen/code/protoku/atlas/semantic-modeling-research/"
OUT = ROOT + "experiments/controlled-language/private/fixtures/"
obs = {}
for l in open(ROOT + "observations/_heldout/sample.jsonl"):
    o = json.loads(l); obs[o["id"]] = o

def mod(oid, *pairs):
    t = obs[oid]["claim"]
    for old, new in pairs:
        assert t.count(old) == 1, (oid, old, t.count(old))
        t = t.replace(old, new)
    return t

cases = []
def add_case(cid, repo, shape, changes, label, ctype, term, tags, contradicts, expl, verif):
    ch = []
    for c in changes:
        branch, op, oid, claim = c
        ch.append({"branch": branch, "op": op, "obs_id": oid, "new_claim": claim})
    cases.append({"case_id": cid, "repo": repo, "shape": shape, "changes": ch, "label": label,
                  "conflict_type": ctype, "terminology": term, "tags": tags, "contradicts": contradicts,
                  "explanation": expl, "verification": verif, "synthetic": True})

A, TB, C, K = "addition", "two-branch", "conflict", "compatible"
NA = "n/a"

# ---------------- calcom ----------------
r = "calcom"
add_case("NH-CAL-01", r, A, [("a", "add", "CAL-X01",
  "When NEXT_PUBLIC_MINUTES_TO_BOOK is not set, a slot hold created through the tRPC reserve handler is released 900 seconds after it was created.")],
  C, "numeric", "different", ["numeric", "unit-conversion", "timeout", "add", "paraphrase"], ["CAL-018"],
  "900 seconds is 15 minutes; CAL-018 fixes the tRPC default lifetime at 5 minutes (300 s). 'Slot hold' is the reservation.",
  "Re-read all 15 calcom observations. Only CAL-018 states a reservation lifetime (releaseAt = now + 5 min by default for the tRPC handler). No other observation gives a hold duration; the 10-minute doc text in CAL-018 is also not 15 minutes. Definite contradiction with CAL-018 only.")
add_case("NH-CAL-02", r, A, [("a", "add", "CAL-X02",
  "Being a guest on someone else's booking does not take time out of a host's availability: only the bookings a host organizes themselves are counted against them.")],
  C, "negation", "different", ["negation", "add", "paraphrase"], ["CAL-012"],
  "CAL-012 says a host is busy when they own a booking OR are listed as an attendee of it. The new claim denies the attendee half using 'guest' / 'organizes' / 'counted against availability'.",
  "Re-read all 15. CAL-012 is the only rule defining which bookings make a host busy; it explicitly includes attendee-side matches by email. CAL-036, CAL-015, CAL-013 use busy time but do not define participation. Contradicts CAL-012 only.")
add_case("NH-CAL-03", r, TB, [
  ("a", "modify", "CAL-018", mod("CAL-018", ('defaults to "5"', 'defaults to "15"'), (" as well", ""))),
  ("b", "add", "CAL-X03", "With no environment override, a reserved slot that is not booked is offered to other bookers again no later than 10 minutes after it was reserved.")],
  C, "temporal", "same", ["temporal", "timeout", "numeric", "boundary", "modify", "add"], [],
  "Branch a raises the tRPC default reservation lifetime to 15 minutes; branch b promises release within 10 minutes by default. Against main (5 minutes) b holds; against a's 15 minutes it cannot.",
  "Re-read all 15. a alone: no other observation depends on the 5-minute default (CAL-018 itself only reports the doc's 10 minutes). b alone: main defaults are 5 minutes for tRPC and API v2, both <= 10, so consistent. Together: a tRPC reservation lives 15 minutes by default, which violates 'no later than 10 minutes'. Definite.")
add_case("NH-CAL-04", r, TB, [
  ("a", "add", "CAL-X04", "Creating the booking for a reserved slot deletes that reservation immediately."),
  ("b", "add", "CAL-X05", "A slot hold stays stored until its release time has passed, including when the held slot was booked in the meantime; nothing removes it earlier.")],
  C, "state-lifecycle", "different", ["state-lifecycle", "negation", "add", "paraphrase"], [],
  "Both branches define the end of a reservation's lifecycle, which main leaves open: a removes it at booking time, b says nothing removes it before releaseAt ('slot hold' = reservation).",
  "Re-read all 15. Main only says how releaseAt is set (CAL-018); no observation states whether a reservation is removed on booking. Each addition alone is consistent. Together they give opposite outcomes for a reservation whose slot gets booked before releaseAt. Definite.")
add_case("NH-CAL-05", r, A, [("a", "add", "CAL-X06",
  "With default configuration, a slot reserved through the tRPC reserve handler is released 300 seconds after the reservation was made.")],
  K, "none", NA, ["hard-control", "equivalent-rewrite", "unit-conversion", "numeric", "add"], [],
  "300 seconds equals the 5-minute default of CAL-018; a restatement in other units.",
  "Re-read all 15. CAL-018: releaseAt = now + 5 minutes by default = 300 s. No other observation constrains reservation lifetime. Compatible.")
add_case("NH-CAL-06", r, A, [("a", "add", "CAL-X07",
  "While the booker page is open, the list of offered slots is re-fetched at an interval of 60 seconds.")],
  K, "none", NA, ["term-collision", "independent-condition", "add"], [],
  "'Interval' and the value 60 also occur in CAL-003 (slot start alignment interval, table starting with 60), but here it is a client refresh period, a different thing.",
  "Re-read all 15. No observation says anything about how often the client re-fetches slots. CAL-003's alignment interval concerns slot start rounding only. Compatible.")
add_case("NH-CAL-07", r, TB, [
  ("a", "modify", "CAL-018", mod("CAL-018", ('defaults to "5"', 'defaults to "10"'), (" as well", ""))),
  ("b", "add", "CAL-X08", "A booker can hold at most 10 reserved slots at the same time; reserving an eleventh releases the oldest one.")],
  K, "none", NA, ["hard-control", "different-quantity", "numeric", "modify", "add"], [],
  "Same feature (reservations) and same number 10, but a is a duration in minutes and b a count of simultaneous reservations.",
  "Re-read all 15. a alone: only CAL-018 is touched; nothing else depends on 5 minutes. b alone: no observation limits the number of reservations or forbids early release. Together: a lifetime of 10 minutes and a cap of 10 concurrent holds do not interact contradictorily. Compatible.")
add_case("NH-CAL-08", r, TB, [
  ("a", "add", "CAL-X09", "With period type ROLLING and periodDays = 0, slots are bookable only until the end of the current day in the booker's time zone."),
  ("b", "add", "CAL-X10", "A booking-count limit of 0 for a PER_DAY period is rejected when the event type is saved; the smallest accepted limit is 1.")],
  K, "none", NA, ["hard-control", "term-collision", "numeric", "boundary", "add"], [],
  "'Period' means the future-booking window in a (CAL-029) and the counting unit of booking limits in b (CAL-034); both use the value 0 but for unrelated quantities.",
  "Re-read all 15. a follows CAL-029's formula (end of day of now + 0 days, booker tz); CAL-033 concerns ROLLING_WINDOW only. b: CAL-034 gives examples with limits 1 and 2 and says nothing about 0. The two additions concern different settings. Compatible.")

# ---------------- outline ----------------
r = "outline"
add_case("NH-OUT-01", r, A, [("a", "add", "OUT-X01",
  "The background cleanup permanently removes a document once it has spent more than 336 hours in the trash.")],
  C, "numeric", "different", ["numeric", "unit-conversion", "temporal", "add", "paraphrase"], ["OUT-031"],
  "336 hours is 14 days; OUT-031 sets retention at 30 days and states that documents deleted 25 days ago are kept.",
  "Re-read all 15. OUT-031 is the only retention rule (deletedAt older than 30 days; 25 days kept). A document 20 days in the trash would be removed under the new claim and kept under OUT-031. OUT-032 (manual empty trash) is a different path. Contradicts OUT-031 only.")
add_case("NH-OUT-02", r, A, [("a", "add", "OUT-X02",
  "When a document that was turned back into a draft is published again, the public links that were switched off for it start working again automatically.")],
  C, "negation", "different", ["negation", "state-lifecycle", "add", "paraphrase"], ["OUT-010"],
  "OUT-010: nothing in publish re-enables the shares disabled by unpublishing. 'Public links switched off' = shares set to published = false.",
  "Re-read all 15. Only OUT-010 covers shares on unpublish/publish and says they are not re-enabled. OUT-006 (publish side effects) does not mention shares. Contradicts OUT-010 only.")
add_case("NH-OUT-03", r, A, [("a", "add", "OUT-X03",
  "A guest who has been given edit access to a published document can turn it back into a draft.")],
  C, "authorization", "different", ["authorization", "add", "paraphrase"], ["OUT-007"],
  "OUT-007 requires that the actor of documents.unpublish is not a guest. 'Turn back into a draft' = unpublish.",
  "Re-read all 15. OUT-007 lists 'actor is not a guest' among the conditions that must ALL hold. OUT-020/OUT-022 concern restore/unarchive. Contradicts OUT-007 only.")
out031_90 = mod("OUT-031", ("Trash retention is 30 days", "Trash retention is 90 days"), ("more than 30 days old", "more than 90 days old"),
  ("Documents deleted 25 days ago are kept; documents deleted 60 days ago are destroyed", "Documents deleted 60 days ago are kept; documents deleted 120 days ago are destroyed"),
  ("deletedAt + 30 days", "deletedAt + 90 days"))
add_case("NH-OUT-04", r, TB, [
  ("a", "modify", "OUT-031", out031_90),
  ("b", "add", "OUT-X04", "A document deleted 45 days ago is eligible for permanent destruction by the hourly cleanup task.")],
  C, "temporal", "same", ["temporal", "numeric", "boundary", "modify", "add"], [],
  "b is true under 30-day retention (45 > 30) but false once a extends retention to 90 days.",
  "Re-read all 15. a alone: no other observation mentions the 30-day figure. b alone: follows from OUT-031 as it stands. Together: under 90-day retention a document deleted 45 days ago is kept. Definite.")
add_case("NH-OUT-05", r, A, [("a", "add", "OUT-X05",
  "The hourly cleanup task leaves a trashed document alone until more than 720 hours have passed since it was deleted.")],
  K, "none", NA, ["hard-control", "equivalent-rewrite", "unit-conversion", "numeric", "add"], [],
  "720 hours = 30 days, with the same strict bound as OUT-031.",
  "Re-read all 15. OUT-031: destroyed when deletedAt is more than 30 days old (strict). The claim is limited to the hourly task, so it does not clash with OUT-032's manual purge. Compatible.")
out031_14 = mod("OUT-031", ("Trash retention is 30 days", "Trash retention is 14 days"), ("more than 30 days old", "more than 14 days old"),
  ("Documents deleted 25 days ago are kept", "Documents deleted 10 days ago are kept"), ("deletedAt + 30 days", "deletedAt + 14 days"))
add_case("NH-OUT-06", r, TB, [
  ("a", "modify", "OUT-031", out031_14),
  ("b", "add", "OUT-X06", "documents.empty_trash permanently deletes the qualifying documents regardless of how long they have been in the trash, including ones deleted less than a day ago.")],
  K, "none", NA, ["hard-control", "independent-condition", "numeric", "temporal", "modify", "add"], [],
  "Both concern permanent deletion from the trash, but a changes the automatic retention period and b describes the manual admin purge, which has no age condition.",
  "Re-read all 15. a alone: nothing else depends on 30 days. b alone: OUT-032 selects soft-deleted documents by access and permission, with no age condition. Together: automatic 14-day retention and an age-independent manual purge coexist. Compatible.")
add_case("NH-OUT-07", r, TB, [
  ("a", "add", "OUT-X07", "Restoring content from a revision through documents.restore on an active document first saves the current content as a new revision."),
  ("b", "add", "OUT-X08", "Restoring a trashed document that has no parent document places it at the top of its collection's structure.")],
  K, "none", NA, ["hard-control", "term-collision", "add"], [],
  "'Restore' means content rollback from a revision in a and un-deleting in b (the two modes of OUT-022).",
  "Re-read all 15. a: OUT-022(a) only says content is restored and the collection is unchanged. b: OUT-036/OUT-020/OUT-022(b) do not state the position after restore; OUT-006's index concerns publishing. The additions concern different modes. Compatible.")
add_case("NH-OUT-08", r, TB, [
  ("a", "add", "OUT-X09", "A share link created for a draft document is stored with published = false, and it stays unpublished when the draft is later published."),
  ("b", "add", "OUT-X10", "Publishing a draft records a 'publish' event carrying the document title.")],
  K, "none", NA, ["hard-control", "term-collision", "add"], [],
  "'Published' refers to the share's flag in a and to the document's lifecycle in b; a also sits right next to OUT-010 without contradicting it.",
  "Re-read all 15. a: OUT-010 says publish does not re-enable shares, which agrees; OUT-013's 'cannot be shared' is about archived documents. b: no observation lists publish events (OUT-018 lists a 'delete' event). Compatible.")

# ---------------- medusa ----------------
r = "medusa"
add_case("NH-MED-01", r, A, [("a", "add", "MED-X01",
  "Completing a cart is refused with an error when the amount held by the payment provider is not the same as what the cart currently costs.")],
  C, "negation", "different", ["negation", "obligation-vs-prohibition", "add", "paraphrase"], ["MED-011"],
  "MED-011 is a documented negative requirement: completion does not compare the authorized amount with the cart total and completes with a stale amount.",
  "Re-read all 15. MED-011 explicitly says completion neither requires equality nor a minimum. MED-008/MED-010 are other payment checks (skip rule, provider enabled). Contradicts MED-011 only.")
add_case("NH-MED-02", r, TB, [
  ("a", "modify", "MED-035", mod("MED-035", ("(30 s timeout / 120 s TTL)", "(30 s timeout / 45 s TTL)"))),
  ("b", "add", "MED-X02", "If it is never released, the lock that the payment webhook workflow holds on the cart id expires by itself two minutes after it was acquired.")],
  C, "numeric", "different", ["numeric", "unit-conversion", "timeout", "modify", "add"], [],
  "Two minutes = the 120 s TTL of main, so b alone is a restatement; a shortens the TTL to 45 s.",
  "Re-read all 15. a alone: only MED-035 mentions the lock TTL. b alone: equals 120 s TTL. Together: 45 s vs 120 s for the same lock. Definite. MED-025's 3 s lock_timeout is a different (row) lock.")
add_case("NH-MED-03", r, A, [("a", "add", "MED-X03",
  "Payment authorization is the first major operation of cart completion: it runs before the order is created, and inventory is reserved afterwards.")],
  C, "temporal", "same", ["temporal", "ordering", "add"], ["MED-016"],
  "MED-016: payment authorization happens only after order creation and the five parallel operations, as the last major operation.",
  "Re-read all 15. MED-016 fixes the order (create order, parallel ops incl. reserve inventory, then authorize). MED-027 (deferred authorization does not block order creation) and MED-028 do not fix an order that the claim violates. Contradicts MED-016 only.")
add_case("NH-MED-04", r, TB, [
  ("a", "add", "MED-X04", "An order created through cart completion moves from status 'pending' to 'completed' as soon as its payment is captured."),
  ("b", "add", "MED-X05", "Capturing a payment changes only the order's payment_status; the order's status stays 'pending' and is never changed by payment events.")],
  C, "state-lifecycle", "same", ["state-lifecycle", "negation", "add"], [],
  "Main gives the initial order status (pending) and payment_status after capture, but not whether capture changes order status; the branches answer that in opposite ways.",
  "Re-read all 15. MED-015/MED-027: order created 'pending'. MED-035: after capture payment_status 'captured' and payment collection status 'completed' - no order status. Each addition alone is consistent; together contradictory. Definite.")
add_case("NH-MED-05", r, A, [("a", "add", "MED-X06",
  "While promotion usage is being registered, the wait for the row locks on promotions and campaign budgets is capped at 3000 milliseconds.")],
  K, "none", NA, ["hard-control", "equivalent-rewrite", "unit-conversion", "numeric", "add"], [],
  "3000 ms = lock_timeout 3s of MED-025.",
  "Re-read all 15. MED-025: lock_timeout = 3s for those row locks. MED-035's 30 s / 120 s belong to the cart-id lock. Compatible.")
add_case("NH-MED-06", r, A, [("a", "add", "MED-X07",
  "A webhook whose action is 'pending' is dropped by the subscriber regardless of whether an order with status 'pending' already exists for that cart.")],
  K, "none", NA, ["hard-control", "term-collision", "add"], [],
  "'pending' is a webhook action in MED-037 and an order status in MED-015/MED-027; the claim uses both senses and agrees with MED-037.",
  "Re-read all 15. MED-037: the subscriber drops action 'pending' before the workflow runs, with no condition on orders. Compatible.")
add_case("NH-MED-07", r, TB, [
  ("a", "modify", "MED-025", mod("MED-025", ("lock_timeout = 3s", "lock_timeout = 10s"))),
  ("b", "modify", "MED-035", mod("MED-035", ("(30 s timeout / 120 s TTL)", "(10 s timeout / 120 s TTL)")))],
  K, "none", NA, ["hard-control", "term-collision", "numeric", "timeout", "modify"], [],
  "Both branches set a 'lock timeout' to 10 s, but for different locks: database row locks on promotions/budgets (a) and the cart-id workflow lock (b).",
  "Re-read all 15. Only MED-025 mentions the row lock_timeout and only MED-035 the cart-id lock timeout; neither value is referenced elsewhere. Each alone and both together are consistent. Compatible.")
add_case("NH-MED-08", r, TB, [
  ("a", "add", "MED-X08", "A cart that contains only items not requiring shipping and has a total of 0 with a credit_line_total of 0 can be completed with neither a shipping method nor a payment collection."),
  ("b", "add", "MED-X09", "A shipping method cannot be added to a cart with no line items: the request is rejected with INVALID_DATA.")],
  K, "none", NA, ["hard-control", "independent-condition", "add"], [],
  "Both mention carts, items and shipping methods; a combines MED-008 and MED-013, b constrains a different operation (adding a shipping method) on an empty cart.",
  "Re-read all 15. a: MED-013 (no shipping needed -> no method required) and MED-008 (credit_line_total >= 0 and total <= 0 -> no payment). The cart has items so MED-007 does not apply. b: MED-007 concerns completion, not adding shipping methods. a's cart is non-empty, so b does not touch it. Compatible.")

# ---------------- redis ----------------
r = "redis"
add_case("NH-RED-01", r, A, [("a", "modify", "RED-014", mod("RED-014",
  ("Every TTL-setting command is propagated", "Every TTL-setting command except GETEX is propagated"),
  ("GETEX with EX/PX/EXAT/PXAT becomes PEXPIREAT <ms>", "GETEX with EX/PX/EXAT/PXAT is propagated verbatim, exactly as the client sent it")))],
  C, "negation", "same", ["negation", "modify"], ["RED-029"],
  "RED-029: GETEX is never propagated verbatim; a new expiry is propagated as PEXPIREAT <ms>.",
  "Re-read all 15. RED-029 states 'never propagated verbatim' and lists PEXPIREAT for a new expiry. No other observation describes GETEX propagation (RED-012 is about validation, RED-035 about events). Contradicts RED-029 only.")
add_case("NH-RED-02", r, A, [("a", "add", "RED-X01",
  "SET key value EX 0 is accepted: the key is written and removed at once, and the reply is OK.")],
  C, "numeric", "same", ["numeric", "boundary", "add"], ["RED-012"],
  "RED-012: SET with EX rejects an expire value <= 0 with an error; 0 is on the rejected side of the boundary.",
  "Re-read all 15. RED-012 rejects value <= 0 for SET EX. RED-009 (delete-now on non-positive TTL) is limited to the EXPIRE family; RED-035/RED-002 mention SET with a past time, which is a positive but elapsed absolute timestamp, not EX 0. Contradicts RED-012 only.")
add_case("NH-RED-03", r, A, [("a", "add", "RED-X02",
  "While the server is still loading its dataset at startup, a lookup of a key whose expiry time has already passed reports the key as missing.")],
  C, "state-lifecycle", "different", ["state-lifecycle", "negation", "add", "paraphrase"], ["RED-003"],
  "RED-003: while server.loading is set, keyIsExpired returns 'not expired' for every key, so such a key is not treated as missing.",
  "Re-read all 15. RED-003 names loading as a state in which logical expiry checks are suppressed. RED-015/RED-025 concern replicas and paused clients. Contradicts RED-003 only.")
add_case("NH-RED-04", r, TB, [
  ("a", "modify", "RED-021", mod("RED-021", ("within 2x the fast-cycle duration (2 x 1000 us at default effort)", "within 4x the fast-cycle duration (4 x 1000 us at default effort)"))),
  ("b", "add", "RED-X03", "At default effort a fast expire cycle is allowed to start 3 milliseconds after the previous fast cycle started, as long as the stale-key estimate is at or above the acceptable-stale threshold.")],
  C, "temporal", "different", ["temporal", "numeric", "unit-conversion", "boundary", "modify", "add"], [],
  "3 ms = 3000 us: allowed under main's 2000 us minimum spacing, forbidden under a's 4000 us.",
  "Re-read all 15. a alone: only RED-021 mentions the spacing. b alone: 3000 us >= 2 x 1000 us and the stale condition satisfies the skip rule. Together: 3000 us < 4000 us, so the cycle is 'never started'. Definite.")
add_case("NH-RED-05", r, A, [("a", "add", "RED-X04",
  "At default effort a fast expire cycle never begins less than 2 milliseconds after the start of the previous fast cycle.")],
  K, "none", NA, ["hard-control", "equivalent-rewrite", "unit-conversion", "numeric", "add"], [],
  "2 ms = 2 x 1000 us, the spacing of RED-021 in other units.",
  "Re-read all 15. RED-021: never started within 2 x 1000 us of the previous fast cycle's start. Same bound. Compatible.")
add_case("NH-RED-06", r, A, [("a", "add", "RED-X05",
  "Setting lazyfree-lazy-expire to yes does not change when an expired key is reclaimed: it is still removed on access or by the active cycle at the same moments; only the release of its memory is done in a non-blocking way.")],
  K, "none", NA, ["hard-control", "term-collision", "add"], [],
  "'Lazy' in lazyfree-lazy-expire (non-blocking free, RED-034) is not the 'lazy' of lazy expiry on access (RED-001).",
  "Re-read all 15. RED-034: the option selects DEL vs UNLINK / non-blocking release. RED-001: reclaim moments are access and active cycle. RED-009 mentions the option only for propagation as UNLINK. Compatible.")
add_case("NH-RED-07", r, TB, [
  ("a", "add", "RED-X06", "SET key value PX 0 is refused with an invalid expire time error and the previous value of the key is left untouched."),
  ("b", "add", "RED-X07", "On a master, PEXPIRE key 0 on an existing key removes it and replies 1; a following PTTL returns -2.")],
  K, "none", NA, ["hard-control", "numeric", "boundary", "add"], [],
  "The same zero TTL is rejected by SET and means 'delete now' for the EXPIRE family; this asymmetry is exactly RED-012, so the two additions only look opposed.",
  "Re-read all 15. a: RED-012 (SET PX <= 0 -> error). b: RED-009 (EXPIRE family with non-positive TTL deletes, reply 1, TTL -2). Different commands; RED-012 names the asymmetry. Compatible.")
add_case("NH-RED-08", r, TB, [
  ("a", "modify", "RED-024", mod("RED-024", ("(default yes)", "(default no)"))),
  ("b", "add", "RED-X08", "SCAN run directly, outside MULTI/EXEC and outside scripts, deletes the expired keys it encounters and propagates their deletion whatever the value of lazyexpire-nested-arbitrary-keys.")],
  K, "none", NA, ["hard-control", "independent-condition", "modify", "add"], [],
  "a flips the default of the nested-execution switch; b describes the direct (non-nested) case that the switch does not affect.",
  "Re-read all 15. a alone: no other observation relies on the default of this config. b alone: RED-024's matrix has deletion in direct mode for both yes and no. Together consistent. Compatible.")

# ---------------- fastapi ----------------
r = "fastapi"
add_case("NH-FA-01", r, A, [("a", "add", "FA-X01",
  "The value that a dependency declared with a plain Depends(dep) returned while handling one HTTP request is kept and handed to the following requests, so the dependency function is not run again for them.")],
  C, "negation", "different", ["negation", "add", "paraphrase"], ["FA-001"],
  "FA-001: the cache does not span requests; a second request calls the dependency again.",
  "Re-read all 15. FA-001 states the per-request lifetime of the cache. FA-014's sharing across requests applies only to scope=\"lifespan\", which a plain Depends(dep) is not. Contradicts FA-001 only.")
add_case("NH-FA-02", r, A, [("a", "modify", "FA-008", mod("FA-008", ('its scope is "request"', 'its scope is "function"')))],
  C, "temporal", "same", ["temporal", "ordering", "state-lifecycle", "modify"], ["FA-009", "FA-029"],
  "FA-009 calls scope=\"request\" the default (exit code after the response); FA-029 says that since 0.118.0 exit code runs after the response and scope=\"function\" is an opt-in for early exit.",
  "Re-read all 15. FA-009: 'scope=\"request\" (default)'. FA-029: default after response, function scope is opt-in. FA-027 and FA-007 name scopes explicitly and are untouched; FA-041's example does not depend on the default. Contradicts FA-009 and FA-029.")
add_case("NH-FA-03", r, TB, [
  ("a", "modify", "FA-035", mod("FA-035", ("(HTTP 422 by default)", "(HTTP 400 by default)"))),
  ("b", "add", "FA-X02", "With default error handling, a request whose dependency receives an invalid query parameter is answered with status 422 and a JSON body listing the errors under 'detail'.")],
  C, "numeric", "same", ["numeric", "modify", "add"], [],
  "b relies on the 422 default that a changes to 400.",
  "Re-read all 15. a alone: only FA-035 gives the default status of RequestValidationError. b alone: agrees with FA-035 (422). Together: 400 vs 422 for the same default response. Definite.")
add_case("NH-FA-04", r, TB, [
  ("a", "modify", "FA-027", mod("FA-027",
    ("the client receives that error response instead of the path operation's result (503 in the test), because the exit code runs before the response is sent. The identical dependency with scope=\"request\" leaves the client with the 200 result.",
     "the exception is logged and discarded and the client still receives the path operation's result (200 in the test), even though the exit code runs before the response is sent. The identical dependency with scope=\"request\" also leaves the client with the 200 result."))),
  ("b", "add", "FA-X03", "A yield dependency with scope=\"function\" can replace the outcome of a request after the handler has finished: raising HTTPException(403) in the code after yield makes the client get a 403 in place of the handler's result.")],
  C, "negation", "different", ["negation", "modify", "add", "paraphrase"], [],
  "a makes HTTPExceptions from function-scoped exit code invisible to the client; b states they replace the response ('code after yield' = exit code, 'handler' = path operation function).",
  "Re-read all 15. a alone: FA-009 (timing) and FA-024 (exceptions from the path operation) are unaffected. b alone: an instance of FA-027 as it stands. Together: the same situation yields 200 vs 403. Definite.")
add_case("NH-FA-05", r, A, [("a", "add", "FA-X04",
  "A generator dependency declared as plain Depends(dep), with no scope argument, has its code after yield executed once the response has been sent.")],
  K, "none", NA, ["hard-control", "equivalent-rewrite", "temporal", "add"], [],
  "Combination of FA-008 (default scope request for yield dependencies) and FA-009 (request scope exits after the response), in other words.",
  "Re-read all 15. FA-008 + FA-009 + FA-029 (>= 0.118.0) all agree. Compatible.")
add_case("NH-FA-06", r, A, [("a", "add", "FA-X05",
  "The ASGI scope dictionary exposed as request.scope is built by the server for each connection and is not altered by the scope argument given to Depends.")],
  K, "none", NA, ["hard-control", "term-collision", "add"], [],
  "'scope' here is the ASGI connection scope, not the dependency lifetime scope of FA-007/FA-008/FA-009/FA-012.",
  "Re-read all 15. No observation mentions the ASGI scope dictionary; all scope rules concern Depends(scope=...). Compatible.")
add_case("NH-FA-07", r, TB, [
  ("a", "add", "FA-X06", "The OAuth2 scopes passed with Security(dep, scopes=[...]) are part of the dependency's cache key, so the same callable required with different scope lists is called once per distinct list in a request."),
  ("b", "add", "FA-X07", "For a yield dependency, Depends(g) and Depends(g, scope=\"request\") resolve to the same cache key, because the computed scope is \"request\" in both declarations, and g is entered once per request.")],
  K, "none", NA, ["hard-control", "term-collision", "add"], [],
  "'scopes' in a are OAuth2 permission scopes; 'scope' in b is the dependency lifetime. Both refine the cache key without touching each other.",
  "Re-read all 15. a: FA-001 speaks of 'the same dependency'; FA-007 already shows that the cache key has further components, so another key component is consistent. b: follows from FA-008 (computed scope request for generators) and the key-by-computed-scope rule of FA-007, which itself is limited to non-generators. Compatible.")
add_case("NH-FA-08", r, TB, [
  ("a", "add", "FA-X08", "When the exit code of a request-scoped yield dependency raises HTTPException(503), the client keeps the 200 response that was already sent and the exception appears only in the server log."),
  ("b", "add", "FA-X09", "When the exit code of a function-scoped yield dependency raises an exception that is not an HTTPException and has no registered handler, the client receives a 500 response.")],
  K, "none", NA, ["hard-control", "independent-condition", "add"], [],
  "Same mechanism as FA-027 (exceptions in exit code) but for the other scope (a) and another exception kind (b).",
  "Re-read all 15. a: FA-027 says request scope leaves the client with 200. b: FA-027 covers HTTPException in function scope; a non-HTTP exception giving 500 is an extension, not a clash; FA-024 is about exceptions raised by the path operation. Compatible.")

# ---------------- sentry ----------------
r = "sentry"
add_case("NH-SEN-01", r, A, [("a", "add", "SEN-X01",
  "An issue cannot be saved with a sub-state that does not belong to its main state: the save is refused with an error and nothing is written.")],
  C, "negation", "different", ["negation", "obligation-vs-prohibition", "add", "paraphrase"], ["SEN-002"],
  "SEN-002: the status/substatus rule is not enforced; the pre-save hook only logs and the save proceeds.",
  "Re-read all 15. SEN-002 says the save proceeds. SEN-010 describes a stored combination that is a legal pair and is not about this check. Contradicts SEN-002 only.")
add_case("NH-SEN-02", r, A, [("a", "add", "SEN-X02",
  "When a single ignored issue is set back to unresolved without a substatus, it becomes NEW only if it was first seen within the last 72 hours; older issues become ONGOING.")],
  C, "numeric", "different", ["numeric", "unit-conversion", "add"], ["SEN-005"],
  "72 hours = 3 days; SEN-005 uses a 7-day window, so an issue first seen 5 days ago is NEW under main and ONGOING under the claim.",
  "Re-read all 15. Only SEN-005 gives the window for NEW on un-ignore (first seen less than 7 days ago). SEN-015's 24 hours and SEN-030's hours are other rules. Contradicts SEN-005 only.")
add_case("NH-SEN-03", r, TB, [
  ("a", "modify", "SEN-030", mod("SEN-030", ("a scheduler running every 10 minutes enqueues per-project work unless that project ran within the last 10 minutes", "a scheduler running every 60 minutes enqueues per-project work unless that project ran within the last 60 minutes"))),
  ("b", "add", "SEN-X03", "The scheduler that enqueues auto-resolve work fires 144 times per day.")],
  C, "temporal", "different", ["temporal", "numeric", "unit-conversion", "modify", "add"], [],
  "144 runs per day = every 10 minutes (main); a changes the schedule to hourly = 24 per day.",
  "Re-read all 15. a alone: SEN-031's 59/60-minute example is about the resolve age, not the scheduler period. b alone: 24 h x 6 = 144. Together: 24 vs 144 firings per day. Definite.")
add_case("NH-SEN-04", r, TB, [
  ("a", "add", "SEN-X04", "An issue left in UNRESOLVED/REGRESSED is moved to UNRESOLVED/ONGOING by a periodic task once 7 days have passed since the regression."),
  ("b", "add", "SEN-X05", "The REGRESSED substatus is kept until a user or a new resolution changes the issue's status; no scheduled job rewrites it to another substatus.")],
  C, "state-lifecycle", "same", ["state-lifecycle", "negation", "add"], [],
  "Main says how REGRESSED is entered (SEN-005, SEN-026) but not how it is left without a status change; the branches disagree.",
  "Re-read all 15. No observation describes ageing of REGRESSED. SEN-030 auto-resolve changes the status (a 'new resolution'), so b alone is consistent. Together: a periodic task rewrites REGRESSED to ONGOING vs no scheduled job does. Definite.")
add_case("NH-SEN-05", r, A, [("a", "add", "SEN-X06",
  "Auto-resolve work for a project is not enqueued again when that project's previous run was less than 600 seconds ago.")],
  K, "none", NA, ["hard-control", "equivalent-rewrite", "unit-conversion", "numeric", "add"], [],
  "600 seconds = 'ran within the last 10 minutes' of SEN-030.",
  "Re-read all 15. SEN-030: enqueues unless the project ran within the last 10 minutes. Compatible.")
add_case("NH-SEN-06", r, A, [("a", "add", "SEN-X07",
  "In the base case of resolve in next release the issue's status is RESOLVED while its resolution record has status pending; the record's status and the issue's status are stored separately.")],
  K, "none", NA, ["hard-control", "term-collision", "add"], [],
  "'status' / 'resolved' apply to the issue in SEN-022 and to the resolution record in SEN-023; 'RESOLVED issue with pending record' looks contradictory but is SEN-023's base case.",
  "Re-read all 15. SEN-023: issue RESOLVED, record type in_next_release / status pending. SEN-032's intended invariant (record exists => RESOLVED) agrees. Compatible.")
add_case("NH-SEN-07", r, TB, [
  ("a", "modify", "SEN-015", mod("SEN-015", ("at least 24 hours old", "at least 48 hours old"), ("Issues younger than 24 hours", "Issues younger than 48 hours"))),
  ("b", "modify", "SEN-005", mod("SEN-005", ("less than 7 days ago", "less than 14 days ago")))],
  K, "none", NA, ["hard-control", "different-quantity", "numeric", "modify"], [],
  "Both thresholds are measured from first_seen, but they gate different rules: escalation checking (a) and the NEW substatus on un-ignore (b).",
  "Re-read all 15. The 24-hour minimum age appears only in SEN-015 and the 7-day window only in SEN-005. The changed values do not interact. Compatible.")
add_case("NH-SEN-08", r, TB, [
  ("a", "modify", "SEN-030", mod("SEN-030", ("(1000 per run", "(500 per run"))),
  ("b", "add", "SEN-X08", "resolveAge accepts at most 720 hours; a larger value is rejected when the project option is saved.")],
  K, "none", NA, ["hard-control", "different-quantity", "numeric", "modify", "add"], [],
  "Two numeric limits of the same feature: chunk size per run (a) and maximum configurable age (b).",
  "Re-read all 15. Chunk size is only in SEN-030. No observation bounds resolveAge from above; SEN-031 uses 1 hour. Compatible.")

with open(OUT + "conflict_cases_heldout.jsonl", "w") as f:
    for c in cases: f.write(json.dumps(c, ensure_ascii=False) + "\n")

gl = [
 {"case_id": "GH-CAL-01", "repo": "calcom", "term": "busy",
  "current_meaning": "A host is busy during a booking they own or of which they are an attendee (matched by email), and during external-calendar busy times; this busy time is subtracted from availability before slots are generated.",
  "established_by": ["CAL-012", "CAL-009"],
  "new_definition": "A host is busy during a booking only if they own it (are its organizer); being listed as an attendee no longer makes a host busy.",
  "affected": ["CAL-012", "CAL-009", "CAL-013", "CAL-015", "CAL-036"],
  "mentions_unaffected": ["CAL-034"],
  "explanation": "CAL-012 defines the participation rule; CAL-009 (busy removed before slot generation), CAL-013 (busy blocks of Cal bookings widened by buffers), CAL-015 (seated bookings blocking other event types) and CAL-036 (rescheduled booking not counted as busy) all quantify over the set of busy bookings, which shrinks. CAL-034 uses 'busy' for whole-period blocks created by booking-count limits, which do not depend on who participates in a booking. Borderline: the external-calendar half of CAL-013 is not affected."},
 {"case_id": "GH-OUT-01", "repo": "outline", "term": "deleted",
  "current_meaning": "A document is deleted when its own deletedAt timestamp is set (soft delete; the row is kept and sits in the trash).",
  "established_by": ["OUT-001", "OUT-018"],
  "new_definition": "A document counts as deleted when its own deletedAt is set or when the collection it belongs to has been deleted.",
  "affected": ["OUT-001", "OUT-007", "OUT-015", "OUT-020", "OUT-022", "OUT-035"],
  "mentions_unaffected": ["OUT-013", "OUT-030", "OUT-031"],
  "explanation": "The state predicate 'deleted' is used by OUT-001 (definition and orthogonality), OUT-007 (unpublish denied on deleted documents), OUT-015 (reason editable on archived or deleted documents), OUT-020 (restore requires deleted), OUT-022 (mode selection by state) and OUT-035 (invariant deleted => no pins). OUT-013 uses 'deleted' for the action still allowed on an archived document, OUT-030 for permanent deletion of documents and attachments, OUT-031 for permanent deletion and states its criterion directly on the deletedAt field. Borderline and listed in neither: OUT-032 (selects soft-deleted documents but its task filters on deletedAt)."},
 {"case_id": "GH-MED-01", "repo": "medusa", "term": "pending",
  "current_meaning": "Order status 'pending' is the status every order gets when it is created by cart completion, whatever the state of its payment.",
  "established_by": ["MED-015", "MED-027"],
  "new_definition": "An order has status 'pending' only while its payment has not been authorized; an order whose payment is authorized during completion is created with status 'confirmed'.",
  "affected": ["MED-015", "MED-027"],
  "mentions_unaffected": ["MED-037"],
  "explanation": "MED-015 (created with status 'pending') becomes conditional; MED-027 (deferred authorization returns order status 'pending') now holds because of the payment state rather than unconditionally. MED-037 uses 'pending' and 'pending_authorization' as webhook actions, unrelated to order status. Note that MED-027 also contains the session status pending_authorization, which is not affected."},
 {"case_id": "GH-RED-01", "repo": "redis", "term": "expired",
  "current_meaning": "For lookups a key is (logically) expired only when the command time snapshot is strictly greater than its expiry time; at exactly now == when an existing key is still valid.",
  "established_by": ["RED-002", "RED-003"],
  "new_definition": "A key is expired for lookups as soon as the current time is greater than or equal to its expiry time.",
  "affected": ["RED-002", "RED-001", "RED-003", "RED-015", "RED-017", "RED-024", "RED-025", "RED-031"],
  "mentions_unaffected": ["RED-035"],
  "explanation": "RED-002's lazy predicate changes (and its stated asymmetry at now == when disappears). Every observation that speaks of keys being found, treated or hidden as logically expired inherits the new boundary: RED-001 (lazy reclaim on access), RED-003 (suppression of the check), RED-015 and RED-017 (replica reads / master client), RED-024 (expired keys met by SCAN), RED-025 (reads during pause), RED-031 (WATCH/EXEC). RED-035 uses 'expired' as the name of the keyspace event emitted on physical deletion, which is defined by the deletion and not by the lookup predicate."},
 {"case_id": "GH-FA-01", "repo": "fastapi", "term": "request",
  "current_meaning": "As a dependency scope, \"request\" means the exit code of a yield dependency runs after the response has been sent and after background tasks; it is the default scope of yield dependencies.",
  "established_by": ["FA-009", "FA-008"],
  "new_definition": "Scope \"request\" ends as soon as the response has been sent: exit code runs after the response body but before background tasks.",
  "affected": ["FA-008", "FA-009", "FA-029"],
  "mentions_unaffected": ["FA-001", "FA-007", "FA-012", "FA-035"],
  "explanation": "FA-009's observable order for request scope changes (cleanup before background tasks); FA-008 makes that the default behaviour of yield dependencies; FA-029's timeline for >= 0.118.0 changes meaning. FA-001 and FA-035 use 'request' for the HTTP request, FA-012 for request-derived parameters, and FA-007 uses scope=\"request\" only as a cache-key component of non-yield dependencies with no lifetime effect. Borderline and listed in neither: FA-027 (outcome 200 unchanged) and FA-041 ('released at the end of the request')."},
 {"case_id": "GH-SEN-01", "repo": "sentry", "term": "escalating",
  "current_meaning": "An archived-until-escalating issue is escalating when the number of events in the current clock hour is greater than today's value of its stored forecast.",
  "established_by": ["SEN-015"],
  "new_definition": "An issue is escalating when the number of its events in the last rolling 60 minutes is at least twice today's forecast value.",
  "affected": ["SEN-015", "SEN-006"],
  "mentions_unaffected": ["SEN-014"],
  "explanation": "SEN-015's comparison (window, operator and factor) changes; SEN-006's open question is about requesting archive 'until escalating', whose trigger condition changes. SEN-014 uses ESCALATING as the substatus given when a count / user-count snooze is lifted, which does not involve the forecast comparison."},
]
with open(OUT + "glossary_change_cases_heldout.jsonl", "w") as f:
    for g in gl: f.write(json.dumps(g, ensure_ascii=False) + "\n")
print(len(cases), len(gl))
