"""Encode observations/_heldout/sample_A.jsonl into the natural-language model's data format.

Mechanical (copied verbatim): claim, uncertainty, conflicts, hard_to_model, evidence (+repo, sha),
                              epistemic, intent, source; `detail` flattened to notes per ENCODING_GUIDE step 4.
By hand (this file)         : titles, modality tags, typed links with reasons, scenarios.
`pin` is NOT written: the guide says the loader computes it.

Run from the workspace root:
  .venv/bin/python evaluations/encoded/natural-language/heldout/build_A.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
SRC = os.path.join(ROOT, "observations", "_heldout", "sample_A.jsonl")
OUT = os.path.join(HERE, "part_A.jsonl")

MODALITY = ("must", "must-not", "may", "only-if", "at-most", "at-least", "at-most-once",
            "eventually", "not-guaranteed", "is-defined-as", "unknown")
RELS = ("exception-of", "refines", "depends-on", "contrasts-with", "together-imply", "same-term",
        "questions", "see-also")

# A[obs] = (title, modality tags, ["rel TARGET-OBS why ..."])
A = {
# ------------------------------------------------------------------ calcom
"CAL-003": ("Slot start alignment interval: first of [60, 30, 20, 15, 10, 5] that divides frequency",
            "is-defined-as only-if", []),
"CAL-009": ("Busy time is removed before slots are generated, so the slot grid re-anchors",
            "must", [
    "depends-on CAL-003 starts on the re-anchored range are still rounded to the alignment interval defined there (04:15 is a multiple of 15)",
    "depends-on CAL-012 which bookings count as a host's busy time is defined there"]),
"CAL-012": ("A host is busy during a booking they own or attend (by email), counted once",
            "is-defined-as at-most-once", []),
"CAL-013": ("Buffers widen busy blocks: booked and requested event types' buffers are summed crosswise",
            "is-defined-as must", [
    "depends-on CAL-012 the bookings whose blocks are widened are the ones counted as busy there",
    "refines CAL-009 the busy blocks subtracted before slot generation are these buffer-widened windows"]),
"CAL-015": ("Seated bookings do not block their own event type while below seatsPerTimeSlot",
            "only-if must-not at-most", [
    "exception-of CAL-012 a seated booking on the queried event type is not busy time for its host while seats remain",
    "depends-on CAL-013 only the booking's buffers are added as busy time; the buffer rule is stated there"]),
"CAL-018": ("Reservation lifetime: MINUTES_TO_BOOK, default 5 minutes; a shipped doc says 10",
            "is-defined-as eventually", [
    "see-also CAL-009 its pipeline lists the 'filter reserved' step that these reservations feed"]),
"CAL-021": ("Multi-host aggregation: intersect fixed hosts; at least one round-robin host per group",
            "must only-if at-least", [
    "depends-on CAL-023 the intersection used here is the strict one defined there (touching ranges give nothing)"]),
"CAL-022": ("Round-robin hosts' ranges are not merged: a slot must fit inside one host's free range",
            "must-not must", [
    "refines CAL-021 says what 'unioned within a group' means: ranges are kept per host, not merged into one continuous range"]),
"CAL-023": ("Range intersection is strict: ranges touching at an endpoint do not intersect",
            "is-defined-as must-not", []),
"CAL-028": ("Date overrides taken from the window widened by one day; out-of-window dates dropped later",
            "must only-if not-guaranteed", [
    "see-also CAL-009 overrides feed the first pipeline step (working hours/overrides -> ranges) listed there"]),
"CAL-029": ("ROLLING future limit: bookable up to end of day, booker's time zone, of now + periodDays",
            "only-if at-most", []),
"CAL-033": ("isOutOfBounds does not enforce the ROLLING_WINDOW future limit at booking time",
            "not-guaranteed", [
    "see-also CAL-029 the other rolling period type (ROLLING) of the same future booking limit, as applied to slot listing"]),
"CAL-034": ("Booking-count limits mark the whole period busy once the limit is reached",
            "at-most must", [
    "depends-on CAL-009 the whole-period blocks act as busy time, which is removed before slots are generated",
    "see-also CAL-036 the booking being rescheduled is excluded from busy time (and, per the modeling note, from the count)"]),
"CAL-036": ("Rescheduling: the booking being moved is not counted as busy, so its time is offered again",
            "only-if must-not must", [
    "exception-of CAL-012 the host owns the booking but it is not counted as busy when its rescheduleUid is supplied",
    "depends-on CAL-013 the released booking would otherwise block its buffer-widened window defined there"]),
"CAL-040": ("Restriction schedules: filtering logic and test exist, but the gate returns false",
            "only-if not-guaranteed", [
    "see-also CAL-028 another slots-service filter evaluated in the booker's time zone"]),
# ------------------------------------------------------------------ outline
"OUT-001": ("Document state is derived from three nullable timestamps; no stored status",
            "is-defined-as may", []),
"OUT-006": ("Publishing a draft drops a parent outside the destination collection; else copies members",
            "must only-if", [
    "depends-on OUT-001 'draft' and 'published' are the publishedAt predicate defined there"]),
"OUT-007": ("Unpublish allowed only for non-guest, non-viewer on an active published document; else 403",
            "only-if must-not", [
    "depends-on OUT-001 'active', 'draft', 'archived' and 'deleted' are the predicates defined there"]),
"OUT-010": ("Unpublishing disables the document's public share links; re-publishing does not restore",
            "must not-guaranteed", [
    "depends-on OUT-007 the unpublish operation whose preconditions are stated there triggers this cascade"]),
"OUT-013": ("An archived document is read-only but not inert: kept and denied abilities",
            "may must-not", [
    "depends-on OUT-001 'archived' is the archivedAt flag defined there"]),
"OUT-014": ("Optional archive/delete reason: trimmed, at most 2000 characters, blank stores null",
            "may at-most must-not", [
    "see-also OUT-018 the delete request that carries the reason",
    "see-also OUT-013 the archived state reached by the archive request that carries the reason"]),
"OUT-015": ("Archived/deleted document's reason is editable only when the body is id + deprecatedReason",
            "may only-if must-not", [
    "exception-of OUT-013 an archived document cannot be updated, except for this reason-only update",
    "depends-on OUT-014 the reason field and its trim / blank -> null normalisation are stated there",
    "depends-on OUT-020 updateDeprecatedReason is defined as being able to unarchive or restore, whose rules are there"]),
"OUT-018": ("Delete is a soft delete; descendants cascade unless archived in a non-archived collection",
            "must only-if", [
    "depends-on OUT-001 deletedAt and the archived flag that selects the cascade branch are defined there",
    "refines OUT-013 states what the 'delete' ability kept by an archived document does (no descendant cascade in a non-archived collection)"]),
"OUT-020": ("Restore and unarchive policies: never guests or viewers; membership, collection or creator",
            "only-if must-not", [
    "depends-on OUT-001 'deleted', 'draft' and 'archived' are the predicates defined there",
    "contrasts-with OUT-007 for unpublish a read_write/admin document membership does not suffice; for restore/unarchive it does",
    "refines OUT-013 gives the exact rule behind the 'unarchive' ability listed there"]),
"OUT-022": ("documents.restore: one endpoint, three behaviours selected by the document's state",
            "only-if must", [
    "depends-on OUT-020 the 'restore' and 'unarchive' abilities checked in modes (b) and (c) are defined there",
    "depends-on OUT-001 the mode is selected by the active / deleted / archived predicates defined there"]),
"OUT-030": ("Permanent delete removes attachments only if no document outside the batch references them",
            "only-if eventually", [
    "see-also OUT-031 the retention task is one path that permanently deletes documents",
    "see-also OUT-032 empty_trash is another path that permanently deletes documents"]),
"OUT-031": ("Trash retention is 30 days: hourly task permanently destroys older trashed documents",
            "eventually at-least must", [
    "depends-on OUT-018 the deletedAt timestamp the 30 days are counted from is set by the soft delete described there"]),
"OUT-032": ("documents.empty_trash: admins only, 10 requests per hour, purges only what the admin may",
            "only-if at-most eventually must-not", [
    "contrasts-with OUT-031 the retention task destroys trashed documents without a policy check; empty_trash filters per document by the caller's policy",
    "depends-on OUT-018 'soft-deleted' / 'rows with deletedAt set' is the state produced by the delete described there"]),
"OUT-035": ("Deleting a document removes its pins; the collection-delete path does so itself",
            "must", [
    "refines OUT-018 a further side effect of the soft delete described there, on the same hook"]),
"OUT-036": ("Open: intended fate of descendants when a trashed parent document is restored",
            "unknown", [
    "questions OUT-022 mode (b) un-deletes only the requested document; whether leaving the children trashed is intended is the question",
    "questions OUT-018 the delete cascade soft-deletes descendants and has no counterpart on restore"]),
# ------------------------------------------------------------------ medusa
"MED-007": ("A cart with no line items cannot be completed (INVALID_DATA, HTTP 400)",
            "must-not", []),
"MED-008": ("Payment validation is skipped when credit_line_total >= 0 and total <= 0",
            "only-if must-not", [
    "see-also MED-010 the provider check concerns processable payment sessions, of which there are none when validation is skipped",
    "exception-of MED-016 no payment session is authorized, so the 'payment authorization last' operation has nothing to authorize"]),
"MED-010": ("At completion every payment session's provider must still be enabled in the cart's region",
            "must only-if", []),
"MED-011": ("Completion does not validate payment amounts; a stale session amount is used as-is",
            "not-guaranteed must-not", [
    "see-also MED-008 the one rule in this set where cart totals do influence payment handling at completion"]),
"MED-013": ("Shipping validation: a method is required and every required shipping profile is covered",
            "only-if must at-least", [
    "see-also MED-007 sibling completion precondition failing with INVALID_DATA / HTTP 400"]),
"MED-015": ("The created order copies the cart snapshot; status 'pending', addresses without ids",
            "must is-defined-as", []),
"MED-016": ("After order creation five operations run in parallel; payment authorization comes last",
            "must only-if", [
    "depends-on MED-015 'the order is created' is the creation from the cart snapshot described there"]),
"MED-017": ("Reservations only for manage_inventory variants: required_quantity x line-item quantity",
            "only-if is-defined-as", [
    "refines MED-016 details the 'reserving inventory' operation of the parallel group"]),
"MED-022": ("Managed-inventory variant must be stocked at the cart's sales channel unless backorder",
            "only-if", [
    "depends-on MED-017 same manage_inventory = true variants and inventory items for which reservations are created",
    "depends-on MED-016 per the caveat this runs after the order is created, inside the sequence stated there"]),
"MED-025": ("Promotion usage registration is serialized: transaction, row locks, lock_timeout = 3s",
            "must only-if at-most", [
    "refines MED-016 details the 'registering promotion usage' operation of the parallel group"]),
"MED-027": ("Deferred payment authorization does not block order creation (order 'pending')",
            "must-not eventually", [
    "depends-on MED-016 the order already exists because payment authorization is the last operation",
    "depends-on MED-028 the store route's success response { type: 'order' } is stated there",
    "see-also MED-035 the provider webhook that later creates the payment is the actor racing there"]),
"MED-028": ("Payment failure answers HTTP 200 with type 'cart'; clients must discriminate on type",
            "must only-if", [
    "contrasts-with MED-007 a validation error of the same route that is rethrown as HTTP 400 instead of being answered with 200"]),
"MED-029": ("Authorize step: MedusaError rethrown unchanged, other errors mapped by session status",
            "only-if", [
    "depends-on MED-028 the two special error types are the ones the store route maps to HTTP 200",
    "see-also MED-027 pending_authorization is among the statuses for which the Payment Module does not throw"]),
"MED-035": ("Storefront completion and payment webhook racing on one cart converge on one order",
            "must at-most-once at-most", [
    "see-also MED-027 the deferred-authorization case in which the webhook is what creates the payment",
    "depends-on MED-016 the completion workflow whose order-then-payment sequence both actors run into"]),
"MED-037": ("Webhook actions that may lead to completion are filtered by the subscriber, not workflow",
            "only-if must-not not-guaranteed", [
    "refines MED-035 states when the webhook workflow's triggered completion is reached at all",
    "see-also MED-027 a pending_authorization webhook is among those dropped before the workflow runs"]),
}

# S = (obs, title, Given/When/Then). Only conditions, numbers and messages that occur in the assertion.
S = [
("CAL-003", "A frequency that no listed interval divides is not rounded",
 "Given an 8-minute event, whose frequency none of [60, 30, 20, 15, 10, 5] divides\n"
 "And the alignment interval is therefore 1 (i.e. no rounding)\n"
 "And showOptimizedSlots is off\n"
 "And a range starting 07:22\n"
 "When slots are generated for that range\n"
 "Then the first slot starts at 07:22 unrounded"),
("CAL-009", "An accepted booking re-anchors the 45-minute slot grid",
 "Given 45-minute slots and availability from 04:00Z\n"
 "And a day with an accepted booking 04:00-04:15\n"
 "When slots are generated for that day\n"
 "Then the day offers 04:15, 05:00, 05:45 ...\n"
 "And a free day offers 04:00, 04:45, 05:30 ..."),
("CAL-013", "A Cal booking blocks with summed buffers; the same block from a calendar blocks less",
 "Given a 120-min event with 120/120 buffers\n"
 "And an accepted booking 04:00-05:59Z\n"
 "When slots are listed\n"
 "Then only 10:30Z is left\n"
 "And 05:30 and 08:30 are lost\n"
 "When the same block comes from a calendar instead\n"
 "Then 08:30Z and 10:30Z remain"),
("CAL-022", "Two round-robin hosts' overlapping ranges are not merged",
 "Given round-robin host A free 11:00-11:20\n"
 "And round-robin host B free 11:15-11:30\n"
 "When availability is aggregated\n"
 "Then 11:00-11:30 is not bookable\n"
 "And 11:00-11:20 is bookable"),
("CAL-023", "Ranges that only touch have an empty intersection",
 "Given a range 09:00-10:00\n"
 "And a range 10:00-11:00\n"
 "When the two ranges are intersected\n"
 "Then the intersection is empty\n"
 "And no zero-length intersection is produced"),
("CAL-029", "ROLLING limit of 2 days seen by a +05:30 booker",
 "Given period type ROLLING with periodDays = 2\n"
 "And the current time is 2024-05-31 07:00 IST\n"
 "When a +05:30 booker requests slots\n"
 "Then the booker gets slots on 06-01 and 06-02\n"
 "And none from 06-03"),
("CAL-034", "PER_DAY 1 with one accepted booking leaves no slots that day",
 "Given a booking limit PER_DAY 1\n"
 "And one accepted booking on a day\n"
 "When slots are listed for that day\n"
 "Then 0 slots are left that day"),
("CAL-034", "PER_DAY 2 with one accepted booking still offers slots",
 "Given a booking limit PER_DAY 2\n"
 "And one booking on a day\n"
 "When slots are listed for that day\n"
 "Then 23 hourly slots are left"),
("OUT-007", "Unpublishing a draft, a deleted or an archived document is rejected",
 "Given a document that is a draft, or is deleted, or is archived\n"
 "When documents.unpublish is called for it\n"
 "Then the attempt is rejected with 403"),
("OUT-010", "Unpublish disables a published share",
 "Given a document with a share that is published and not revoked\n"
 "When the document is unpublished\n"
 "Then the share is set to published = false\n"
 "And shares.info for that share returns 404"),
("OUT-013", "Updating an archived document is refused",
 "Given an archived document\n"
 "And a member with collection write access\n"
 "When documents.update is called with title/text on the archived document\n"
 "Then the response is 403"),
("OUT-014", "A reason longer than 2000 characters is rejected before any state change",
 "Given an active document whose reason is null\n"
 "When an archive or delete request is sent with a reason longer than 2000 characters\n"
 "Then the request is rejected with 400\n"
 "And the document stays active\n"
 "And its reason stays null"),
("OUT-031", "Documents in the trash for 25 days are kept, for 60 days destroyed",
 "Given a document deleted 25 days ago\n"
 "And a document deleted 60 days ago\n"
 "When the hourly background task runs\n"
 "Then the document deleted 25 days ago is kept\n"
 "And the document deleted 60 days ago is permanently destroyed"),
("MED-007", "Completing an empty cart fails with 400",
 "Given a cart with no line items\n"
 "And a payment collection and session exist\n"
 "When the cart is completed through the store route\n"
 "Then the workflow throws INVALID_DATA 'Cannot complete a cart with no items'\n"
 "And the store route answers HTTP 400 with that message"),
("MED-013", "Items requiring shipping without a shipping method",
 "Given a cart with an item that has requires_shipping\n"
 "And the cart has no shipping method\n"
 "When the cart is completed for the first time\n"
 "Then completion fails with INVALID_DATA 'No shipping method selected but the cart contains items that require shipping.'\n"
 "And the HTTP status is 400"),
("MED-017", "Two kit variants sharing one inventory item",
 "Given a '2-pack' and a '3-pack' variant sharing one inventory item with stock 10\n"
 "And both variants have manage_inventory = true\n"
 "When an order is placed through cart completion\n"
 "Then reservations of 2 and 3 are produced\n"
 "And reserved_quantity is 5"),
("MED-027", "Authorization left pending still yields an order",
 "Given a cart whose payment session is left in status pending_authorization when it is authorized\n"
 "When the cart is completed through the store route\n"
 "Then the store route returns type 'order' with order status 'pending'\n"
 "And the order's payment_status is 'awaiting'\n"
 "And its payment collection has zero payments\n"
 "And the single payment session has status pending_authorization"),
("MED-028", "A payment authorization error is answered with HTTP 200 and type 'cart'",
 "Given a cart whose completion workflow fails with an error of type payment_authorization_error or payment_requires_more_error\n"
 "When POST /store/carts/:id/complete is called\n"
 "Then the answer is HTTP 200 with { type: 'cart', cart, error: { message, name, type } }"),
("MED-035", "Completion and a 'captured' webhook run simultaneously",
 "Given a cart on which completeCartWorkflow and processPaymentWorkflow (action 'captured', amount 3000) run simultaneously\n"
 "When both have finished\n"
 "Then there is an order with payment_status 'captured'\n"
 "And authorized_amount 3000 and captured_amount 3000\n"
 "And payment collection status 'completed'"),
]


def flatten(value, label=""):
    """ENCODING_GUIDE step 4: one line per leaf, nested keys joined with '.', underscores -> spaces,
    list of scalars -> 'a; b; c', list of objects -> key[1].sub. Values are not reworded."""
    lab = label.replace("_", " ")
    if isinstance(value, dict):
        out = []
        for k, v in value.items():
            out += flatten(v, f"{label}.{k}" if label else str(k))
        return out
    if isinstance(value, list):
        if all(not isinstance(x, (dict, list)) for x in value):
            return [f"{lab}: " + "; ".join(str(x) for x in value)]
        out = []
        for i, x in enumerate(value, 1):
            out += flatten(x, f"{label}[{i}]")
        return out
    if isinstance(value, bool):
        value = "true" if value else "false"
    return [f"{lab}: {value}"]


def main():
    rows = [json.loads(l) for l in open(SRC, encoding="utf-8")]
    assert len(rows) == 45 and set(A) == {r["id"] for r in rows}
    primary = {r["id"]: r["id"] + (".q" if r["epistemic"] == "unknown" else ".a") for r in rows}
    byobs = {r["id"]: r for r in rows}
    units = []
    for r in rows:
        title, mods, links = A[r["id"]]
        assert len(title) <= 90, (r["id"], len(title))
        mods = mods.split()
        assert all(m in MODALITY for m in mods), (r["id"], mods)
        src = {"repo": r["repo"], "sha": r["sha"], "researcher": r["researcher"]}
        pid = primary[r["id"]]
        ls = []
        for ln in links:
            rel, to, why = ln.split(" ", 2)
            assert rel in RELS and to in primary and to != r["id"], ln
            assert byobs[to]["repo"] == r["repo"], ln
            ls.append({"rel": rel, "to": primary[to], "why": why})
        u = {"id": pid, "kind": "question" if r["epistemic"] == "unknown" else "assertion",
             "title": title, "text": r["claim"], "modality": mods,
             "epistemic": r["epistemic"], "intent": r["intent"], "obs": [r["id"]], "source": src,
             "links": ls, "notes": flatten(r.get("detail") or {}),
             "evidence": [{**e, "repo": r["repo"], "sha": r["sha"]} for e in r["evidence"]]}
        if r.get("hard_to_model"):
            u["modeling_note"] = r["hard_to_model"]
        units.append(u)
        for field, letter, kind in (("uncertainty", "u", "caveat"), ("conflicts", "c", "conflict")):
            if r.get(field):
                # 'involves' links only to observations present in this file (see failures_A.jsonl for the others)
                sl = [{"rel": "about", "to": pid, "why": f"{field} recorded with the observation"}]
                for oid in sorted(primary):
                    if oid != r["id"] and oid in r[field]:
                        sl.append({"rel": "involves", "to": primary[oid], "why": "named in the text"})
                units.append({"id": f"{r['id']}.{letter}", "kind": kind, "title": "", "text": r[field],
                              "obs": [r["id"]], "source": src, "links": sl})
    n = {}
    for obs, title, text in S:
        assert all(l.split(" ", 1)[0] in ("Given", "When", "Then", "And") for l in text.split("\n")), obs
        n[obs] = n.get(obs, 0) + 1
        r = byobs[obs]
        assert r["epistemic"] != "unknown"
        units.append({"id": f"{obs}.s{n[obs]}", "kind": "scenario", "title": title, "text": text, "obs": [obs],
                      "source": {"repo": r["repo"], "sha": r["sha"], "researcher": "encoder-heldout-A",
                                 "origin": "hand-written from the assertion text; not executed"},
                      "links": [{"rel": "verifies", "to": primary[obs], "why": "scenario written from this assertion"}]})
    assert len({u["id"] for u in units}) == len(units)
    with open(OUT, "w", encoding="utf-8") as f:
        for u in units:
            f.write(json.dumps(u, ensure_ascii=False, sort_keys=True) + "\n")
    kinds = {}
    for u in units:
        kinds[u["kind"]] = kinds.get(u["kind"], 0) + 1
    print(f"wrote {len(units)} units {kinds}; links {sum(len(u['links']) for u in units)}; "
          f"notes {sum(len(u.get('notes', [])) for u in units)}; {os.path.getsize(OUT)} bytes -> {OUT}")


if __name__ == "__main__":
    main()
