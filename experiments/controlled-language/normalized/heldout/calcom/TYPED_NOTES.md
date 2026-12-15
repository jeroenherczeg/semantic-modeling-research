# Typed assertions (variant D): calcom

Schema: `evaluations/conflicts/TYPED_SCHEMA.md` (frozen). Text of every statement is unchanged; `typed` was added to each line.
Subjects, entities and actions are full glossary concept ids (`calcom:slots:<Name>`); mapper-coined local ids are used where the glossary has none (`Guest`, `BookerPage`, `CompensatingFilter`, `RestrictionLogic`, `RestrictionBranch`, `CommonAvailability`, `AttendeeSideMatch`, `SeatedBookingCounter`).

## Counts

| | statements | typed | assertions | quantity | transition | precondition | postcondition |
|---|---|---|---|---|---|---|---|
| specification | 76 | 45 | 47 | 47 | 0 | 0 | 0 |
| changes | 22 | 18 | 18 | 16 | 2 | 0 | 0 |

Registry: 72 (subject, attr, unit) entries, 1 (entity, event), 0 actions.

## Untyped statements

Specification (31):

| category | n | sids |
|---|---|---|
| formula over other attributes (no literal value) | 4 | CAL-013.n3, CAL-013.n4, CAL-018.n1, CAL-029.n1 |
| value given only as bracketed unresolved text | 1 | CAL-003.n2 |
| procedural / algorithmic behaviour without a checkable value | 13 | CAL-003.n3, CAL-009.n2, CAL-015.n2, CAL-015.n4, CAL-022.n1, CAL-022.n3, CAL-022.n4, CAL-028.n3, CAL-036.n3, CAL-036.n4, CAL-036.n5, CAL-040.n1, CAL-040.n5 |
| ordering | 1 | CAL-009.n1 |
| vague or implementation remark | 5 | CAL-009.n3, CAL-028.n2, CAL-029.n4, CAL-034.n6, CAL-040.n9 |
| open question | 3 | CAL-015.n7, CAL-029.n5, CAL-033.n6 |
| source note / unpatterned commentary | 3 | CAL-033.n4, CAL-034.n5, CAL-040.n8 |
| non-guarantee | 1 | CAL-036.n6 |

Changes (4):

| category | n | sids |
|---|---|---|
| formula over other attributes | 2 | K019.a.CAL-018.n1, K131.a.CAL-018.n1 |
| doubtful attribute ("count against the host": busy time or limit counting?) | 1 | K149.a.CAL-X02.n2 |
| ordinal trigger with effect on "the oldest" member of a set | 1 | K131.b.CAL-X08.n2 |

## Schema gaps

- Arithmetic formulas between attributes cannot be stated: CAL-013.n3, CAL-013.n4, CAL-018.n1 (`releaseAt = now + MINUTES_TO_BOOK`), CAL-029.n1, and the two change copies of CAL-018.n1. Because of this the link between `MinutesToBook.value` and `Reservation.lifetime` is invisible to the symbolic method.
- A condition cannot compare an attribute with another attribute (count below `seatsPerTimeSlot`, count reaches the limit); encoded as boolean conditions `SeatsPerTimeSlot.reached`, `BookingLimit.reached` (CAL-015.n1, CAL-034.n2, CAL-034.n3).
- `when` is a conjunction only. Disjunctions were split into one assertion per branch (CAL-012.n1, CAL-021.n1).
- "First element of an ordered table that divides X" is only approximated by `in [...]` under a boolean condition (CAL-003.n1).
- Ordered fallback lists are a single symbol (CAL-034.n4).
- Ordering, non-guarantees and open questions have no kind (CAL-009.n1, CAL-036.n6, CAL-015.n7, CAL-029.n5, CAL-033.n6).
- Ordinal / set-member effects ("the eleventh", "the oldest") are not expressible (K131.b.CAL-X08.n2).
- Hedges ("typically") have no modality of their own (CAL-018.n4 and its copies).

## Doubts about shared subject / attr

- `Reservation.lifetime` is used for CAL-018.n4 ("expire after 10 minutes"), K153.a.CAL-X06.n1 and K007.a.CAL-X01.n1 ("released N seconds after made/created") and K019.b.CAL-X03.n1 ("offered to other bookers again within 10 minutes after it was reserved"). The last one is the weakest: it speaks of the slot being offered again, which I read as the hold ending, from the glossary definitions of slot reservation and reserved slot.
- `MinutesToBook.value` (the setting) and `Reservation.lifetime` (the behaviour) are kept apart, because no single statement equates them with a number. Statements about the env default and statements about the observed release delay therefore never meet symbolically.
- `ApiV2ReservationDuration.value` is a third, separate spelling for the API v2 default.
- `Host.busy_during_booking`: used for CAL-012.n1 ("consider the host busy during the booking") and K149.a.CAL-X02.n1 ("the booking MUST NOT take time out of the host's availability"). Same attribute by the glossary definition of busy time. The role in `when` is spelled from each statement's own term: `Organizer`, `Attendee` (specification) and the local `Guest` (change); whether guest and attendee denote the same role is not decided here, so the contexts are symbolically disjoint.
- Transition event `booking_created` on `Reservation` is shared by K047.a.CAL-X04.n1 ("the booking for a reserved slot is created") and K047.b.CAL-X05.n1 ("the held slot was booked in the meantime"); both name creation of the booking for the held slot. State names `stored` / `deleted` are mine; there is no reservation state model in the specification.
- `BookingLimit.value` (change K057.b) has no counterpart attr in the specification, which only speaks of the limit being reached.

## Judgment calls

- "WHILE the configuration is the default" / "WHILE NEXT_PUBLIC_MINUTES_TO_BOOK is not set" / "WHILE there is no environment override" are encoded as `modality: default` and not as a `when` condition, since that is the schema's definition of `default`. The qualifier "through the tRPC reserve handler" is kept as a `when` condition (`Reservation.created_through`).
- `'typically' expire after 10 minutes` (bracketed, hedged) is typed as `lifetime = 10 min` with `modality: default`.
- `MINUTES_TO_BOOK` default `"5"` is typed as the number 5 with unit `min`, the unit coming from the concept (minutes to book).
- API v2 "default reservation duration" is typed with `modality: default` although the glossary calls it a constant.
- "WITHIN 10 minutes" is `op: le`; "smallest accepted limit = 1" is `value ge 1`; "AT MOST 10" is `le 10`.
- Statements with status other than explicit/intended carry `status` on each assertion (for example `explicit/observed`, `inferred/unclear`).
- Fixed-value facts that are not numeric were typed as boolean or symbolic quantities when the sentence states one clear property (for example `EventBuffer.applied_to`, `RangeIntersection.strict`, `PeriodDays.counted_in`); behaviour that needs more than one property to state was left untyped.
- K057.a.CAL-X09.n1 is typed as a symbolic `Slot.bookable_until` under `PeriodDays.value = 0`; the general rule CAL-029.n1 is a formula and stays untyped, so the two do not meet.
- No change statement was compared with another change or with the specification; identical sentences get identical assertions because the same rules were applied to each text.
