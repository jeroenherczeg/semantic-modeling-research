# Mapping notes: calcom (held-out, variant C)

Mapper: term mapper, rules `terminology-rules-v1` and glossary `heldout-v1` taken as frozen. Input: the 76 no-glossary
statements of `statements.jsonl`. Output: `statements_C.jsonl` (same sids, count, order), `mapping_report.json`, this file.
Every non-exact mapping was decided by reading the statement, the observation and the term definition; a script only
applied the decisions, checked that every surface occurs in the text, checked name/alias matches and counted.

## How the rules were applied (decisions another mapper could make differently)

1. **Label follows the surface, not the identity.** exact = surface equals the name, alias = a listed alias, both up to case,
   plural, possessive, hyphen/underscore. A mention that clearly denotes a term through a wording that is not listed
   (ellipsis such as "booker's zone", "restriction schedule's zone", bare "intersection"; a value instead of a name such as
   the literal list `[60, 30, 20, 15, 10, 5]`; a phrase equal to the definition such as "booking has seat references") was
   mapped `related` with an alias proposal in the note, because section 7(2) forbids the normalizer to decide that an unlisted
   paraphrase is an alias. This loses substitutability for mentions whose identity is not in doubt; it is the largest source
   of `related` here.
2. **Word-order and apposition variants** that contain every word of the name ("intersection of the two ranges",
   "booking-time bounds check isOutOfBounds") were labelled exact, with a note. The rules do not list word order under
   "ignoring".
3. **Surfaces were narrowed to the head** when the modifier is part of the definition and does not restrict ("existing Cal
   booking" -> "Cal booking", "candidate slots" -> "slots", "continuous range" -> "range").
4. **Compound mentions with a real restriction** became `subtype` with the narrowing in the note
   (bookedEventType.beforeEventBuffer, offered ranges, counted bookings, whole-period busy blocks, booking being rescheduled,
   original booking, open seated booking, ROLLING_WINDOW future limit). None occurs in two observations.
5. **Terms with status ambiguous/undetermined** (frequency, showOptimizedSlots, full, duration limit) were mapped `ambiguous`
   by rule 7(3a) even where the statement is clear; each has a `TERM:` entry in `ambiguities`.
6. **Overloaded words.** A candidate was selected only where the observation itself decides:
   - `period` -> limit period in CAL-034.n2-n4 (qualifier "(day/week/month/year)", subject booking-count limits); text rewritten.
   - `limit` -> booking-count limit in CAL-034.n2/n3 (subject of the same sentence); -> future limit in CAL-033.n3 and n5
     (same sentence / qualifier ROLLING_WINDOW); text rewritten.
   - `rolling window` in CAL-029.n5 -> the ROLLING reading (heading "period type ROLLING"); rewritten to "the window of period
     type ROLLING" and mapped `related`, because the candidate is a state and the mention is a window.
   - not selected (mapped `ambiguous`, text unchanged): `ROLLING_WINDOW` in CAL-033 (4 statements), `time zone` in CAL-028.n3/n4,
     `Yearly limits` in CAL-034.n6, `interval` in CAL-036.n3 (clear meaning, but no candidate).
7. **Conflicting terms.** `restriction schedule gate` is mapped alias in CAL-040.n6, n8, n9; the observation says which reading
   each sentence uses (implementation as read), so no extra ambiguity entry was added; the statements already carry CONFLICT
   entries. `reservation lifetime` is linked `related` on CAL-018.n4 (doc voice) with a `TERM-CONFLICT:` entry.
8. **Added entries** (`added-by-mapper`): glossary concepts used in the text that the normalizer had not tagged, including the
   concepts hidden inside compound surfaces (bookedEventType, requestedEventType, restriction schedule).
9. **Unmapped mentions** keep the normalizer's concept identity; the note is the normalizer's local definition, which was
   written from the observation only. `decisions` counts hand-set labels/surfaces, added entries and rewrites.
10. The original `ambiguities` of the statements were kept unchanged, also where the glossary now answers them (for example
    SYNONYM questions); only `TERM:` / `TERM-CONFLICT:` entries were appended.
11. **Check with `rules/lint.py`** (the variant A/B linter, run on `statements_C.jsonl`): no pattern, modality, span or
    surface error after the rewrites; the only errors are its concept-id format check (255, one per term entry), which is a
    variant-B rule and does not apply to glossary ids.

## Counts (generated)

- statements: 76; term mentions: 255; glossary_version: `heldout-v1:71baee296037a755eed79c69984ab9d7a31594429a1d6951621e757ff0d3f643`
- by mapping: exact 124, alias 50, subtype 17, related 20, ambiguous 13, unmapped 31
- rewritten statements: 6; unmapped concepts: 24; added-by-mapper entries: 23; decisions: 56 distinct (78 instances)
- statements with at least one `ambiguous` mapping: 13
- flags: related 20, subtype 17, conflicting-term 4, unmapped-permission 1

## Rewritten statements (generated)

| sid | original | rewritten |
|---|---|---|
| CAL-029.n5 | UNKNOWN: WHILE the period type is ROLLING, what is the behaviour when the rolling window crosses a DST change in the booker's zone? | UNKNOWN: WHILE the period type is ROLLING, what is the behaviour when the window of period type ROLLING crosses a DST change in the booker's zone? |
| CAL-033.n3 | WHEN calculatePeriodLimits is called with _skipRollingWindowCheck = true, calculatePeriodLimits IS OBSERVED TO return no limit for ROLLING_WINDOW. | WHEN calculatePeriodLimits is called with _skipRollingWindowCheck = true, calculatePeriodLimits IS OBSERVED TO return no future limit for ROLLING_WINDOW. |
| CAL-033.n5 | The System MUST check the ROLLING_WINDOW limit for bookings made through the API. | The System MUST check the ROLLING_WINDOW future limit for bookings made through the API. |
| CAL-034.n2 | IN slot listing, IF the number of counted bookings in a period (day/week/month/year) reaches the limit, the System MUST mark the entire period busy. | IN slot listing, IF the number of counted bookings in a limit period (day/week/month/year) reaches the booking-count limit, the System MUST mark the entire limit period busy. |
| CAL-034.n3 | IN slot listing, IF the number of counted bookings in a period (day/week/month/year) reaches the limit, the entire period MUST yield no slots. | IN slot listing, IF the number of counted bookings in a limit period (day/week/month/year) reaches the booking-count limit, the entire limit period MUST yield no slots. |
| CAL-034.n4 | The System MUST compute period boundaries in the event schedule's time zone, falling back to the first host's time zone, then UTC. | The System MUST compute limit period boundaries in the event schedule's time zone, falling back to the first host's time zone, then UTC. |

## Glossary problems

| term | problem | sids |
|---|---|---|
| `calcom:slots:Interval` | Disambiguation entry cites CAL-036 ('its interval' = time span of a booking) in its definition but lists no may_mean candidate for that meaning; the mention can only be mapped `ambiguous` although its meaning is clear. | CAL-036.n3 |
| `calcom:slots:RollingWindow` | Candidates are two enum-value states, but 'the rolling window' in CAL-029 denotes a time window (a quantity); no candidate denotes the mention, so the selected reading could only be mapped `related`. The candidate PeriodTypeRollingWindow is itself ambiguous/undetermined, so the identifier ROLLING_WINDOW can never be mapped exact/alias: 4 statements carry an `ambiguous` mapping for an identifier the code spells out. | CAL-029.n5, CAL-033.n1, CAL-033.n3, CAL-033.n5, CAL-033.n6 |
| `calcom:slots:StateFull` | Defined as a state of a seated slot; the only statement that uses the word says it of seated bookings ('shown even if they are full'). Status is ambiguous/undetermined, so the mapping is `ambiguous`. | CAL-015.n7, CAL-015.n8 |
| `calcom:slots:HostTimeZone` | Alias 'first host timeZone' is narrower than the term (time zone of a host): an alias that is really a subtype. | CAL-034.n4 |
| `calcom:slots:MinutesToBook` | The code constant MINUTES_TO_BOOK and the environment variable NEXT_PUBLIC_MINUTES_TO_BOOK are aliases of one term; the statement relates them as two things ('WHERE MINUTES_TO_BOOK = env NEXT_PUBLIC_MINUTES_TO_BOOK'), which now reads X = X at concept level. | CAL-018.n1 |
| `calcom:slots:ReservationLifetime` | Conflicting term whose name occurs in no statement (the heading 'Reservation lifetime:' was dropped by the normalizer). The R7.2 flag cannot fire by surface matching; added by hand as `related` on the doc-voice statement only. | CAL-018.n1, CAL-018.n2, CAL-018.n3, CAL-018.n4 |
| `calcom:slots:BookerTimeZone` | Elliptical surface "booker's zone" is not listed; section 7(2) forbids treating an unlisted paraphrase as alias, so the mapping is `related`. | CAL-029.n5 |
| `calcom:slots:RestrictionScheduleTimeZone` | Elliptical surface "restriction schedule's zone" (the observation's only wording, also used in the glossary's own definition of useBookerTimezone) is not listed; mapping is `related`. | CAL-040.n3, CAL-040.n4 |
| `calcom:slots:RangeIntersection` | Bare 'intersection' (CAL-021, n-ary across hosts) is not a surface; the term is defined for two ranges although CAL-021 is cited as evidence. | CAL-021.n1, CAL-023.n2, CAL-023.n3 |
| `calcom:slots:TimeZone` | The definition of BookerTimeZone ('only when supplied') assumes that the supplied input time zone of CAL-028 is the booker's; the observation does not say so (the normalizer flagged it), so the bare word stays `ambiguous`. | CAL-028.n3, CAL-028.n4 |
| `calcom:slots:Limit` | 'Yearly limits' cannot be assigned to booking-count or duration limit; DurationLimit is itself undetermined, so every mention of duration limits is `ambiguous`. | CAL-034.n5, CAL-034.n6 |
| `calcom:slots:Frequency` | Status ambiguous/undetermined forces an `ambiguous` mapping (and an ambiguities entry) on every mention, although the statements use the identifier `frequency` unambiguously. Same for showOptimizedSlots. | CAL-003.n1, CAL-003.n2, CAL-003.n3 |
| `calcom:slots:SlotGeneration` | Definitions of SlotGeneration and StateReserved use 'slot grid', and AlignmentInterval implies 'alignment' as an operation, but neither 'slot grid' nor 'alignment' is a term; both stay unmapped/related. | CAL-009.n2, CAL-009.n3 |
| `calcom:slots:LimitPeriodTimeZone` | Terms that exist only as names of dropped headings or of a rule spelled out in a statement (LimitPeriodTimeZone, MultiHostAggregation, Rescheduling, FutureBookingLimit in CAL-029) are never mentioned by surface; statements that state their definition cannot be linked except by a hand-added `related`. | CAL-034.n4, CAL-021.n1, CAL-036.n1, CAL-029.n1 |
| `calcom:slots:AlignmentIntervalTable` | A constant whose value (the literal list) is what statements use; the literal is not a surface, so the mention is `related`. Same for DateOverrideWidening ('one day on each side'). | CAL-003.n1, CAL-003.n2, CAL-028.n1, CAL-028.n2 |

## Proposals for unmapped mentions (rules section 10; generated)

| proposed id | kind | surfaces | sids | definition (from the observation, via the normalizer's local vocabulary) | nearest terms rejected | human flag |
|---|---|---|---|---|---|---|
| `new:calcom:slots:FirstPossibleStart` | quantity | first possible start | CAL-003.n3 | A range's first possible slot start (CAL-003). | calcom:slots:Slot (a slot is a candidate start; the first possible start of a range is a bound, not a slot) |  |
| `new:calcom:slots:SlotGrid` | entity | slot grid | CAL-009.n2, CAL-009.n3 | The series of slot starts of a day, which re-anchors after each busy block (CAL-009). | calcom:slots:SlotGeneration (its definition speaks of the slot grid, but it is the operation, not the grid) |  |
| `new:calcom:slots:FixedGrid` | entity | fixed grid | CAL-009.n2 | A grid that does not shift after busy blocks (CAL-009). |  |  |
| `new:calcom:slots:AttendeeSideMatch` | operation | attendee-side match | CAL-012.n2 | The match of a host to a booking through the attendee list (CAL-012). |  |  |
| `new:calcom:slots:AccountEmail` | attribute | account email | CAL-012.n4 | The host's account email against which attendees are matched (CAL-012). |  |  |
| `new:calcom:slots:SeatReference` | entity | seat references | CAL-015.n1, CAL-015.n2, CAL-015.n3, CAL-015.n6 | Seat references of a booking on a seated event type (CAL-015). | calcom:slots:SeatedBooking (defined by having seat references) |  |
| `new:calcom:slots:SeatedBookingCounter` | quantity | counter | CAL-015.n6 | Counter that increments once per booking row with seat references (CAL-015); possibly the count compared with seatsPerTimeSlot. | calcom:slots:SeatsPerTimeSlot (the setting the count is compared with) |  |
| `new:calcom:slots:ApiV2` | entity | API v2 (2024-09-04) | CAL-018.n3 | API v2 (2024-09-04) (CAL-018). | calcom:slots:ApiV2ReservationDuration (a constant of that API) |  |
| `new:calcom:slots:CommonAvailability` | quantity | common availability | CAL-021.n7 | Common availability of the fixed hosts (CAL-021); possibly the intersection of their ranges. | calcom:slots:RangeIntersection (the operation; the mention is its result for the fixed hosts); calcom:slots:AvailabilityRange |  |
| `new:calcom:slots:RequestedWindow` | entity | requested window | CAL-028.n1, CAL-028.n2 | The requested window of a slots query (CAL-028). | calcom:slots:DateOverrideWidening (the widening applied to it, not the window) |  |
| `new:calcom:slots:DateKey` | entity | date key | CAL-028.n3 | Date key of the slots result (CAL-028). |  |  |
| `new:calcom:slots:CompensatingFilter` | operation | compensating filter | CAL-028.n4 | The filter that drops date keys outside the requested dates (CAL-028). | calcom:slots:SlotListing (the whole read path; the filter is one step) |  |
| `new:calcom:slots:CalendarDay` | quantity | calendar days | CAL-029.n2 | Calendar days (CAL-029). |  |  |
| `new:calcom:slots:BusinessDay` | quantity | business days | CAL-029.n3 | Business days (CAL-029). |  |  |
| `new:calcom:slots:BookerOffset` | quantity | booker offset | CAL-029.n4 | UTC offset derived once from the booker's time zone at request time (CAL-029). | calcom:slots:BookerTimeZone (the offset is derived from it once per request; section 8: setting vs derived value) |  |
| `new:calcom:slots:BookingCreation` | operation | booking creation | CAL-033.n6 | Creation of a booking (CAL-033). | calcom:slots:IsOutOfBounds (a check applied at booking time, not the creation) |  |
| `new:calcom:slots:LimitCheckService` | entity | limit-check service | CAL-034.n6 | Service to which yearly limits are delegated (CAL-034). |  |  |
| `new:calcom:slots:BookingLookupWindow` | quantity | booking lookup window | CAL-036.n4 | Window in which bookings are looked up (CAL-036). |  |  |
| `new:calcom:slots:RequestedDuration` | quantity | requested duration | CAL-036.n4 | The requested duration (CAL-036). |  |  |
| `new:calcom:slots:RescheduleOwnershipCheck` | permission | ownership check | CAL-036.n6 | Check that the caller owns the booking named by rescheduleUid (CAL-036). | calcom:slots:RescheduleUid (the parameter that would be checked) | yes |
| `new:calcom:slots:RestrictionLogic` | operation | restriction logic | CAL-040.n2, CAL-040.n3, CAL-040.n4 | Logic in the slots service that keeps only slots inside the restriction schedule (CAL-040). | calcom:slots:RestrictionSchedule (the entity); calcom:slots:RestrictionScheduleGate (the gate in front of the logic) |  |
| `new:calcom:slots:RestrictionBranch` | operation | restriction branch | CAL-040.n7 | Code branch that applies the restriction schedule (CAL-040); possibly the same as the restriction logic. | calcom:slots:RestrictionScheduleGate; new:calcom:slots:RestrictionLogic (possibly the same thing; the observation does not equate them) |  |
| `new:calcom:slots:FeaturesRepository` | entity | features repository | CAL-040.n8 | Features repository mocked by the test (CAL-040). |  |  |
| `new:calcom:slots:TeamIdArgument` | attribute | _teamId argument | CAL-040.n9 | Argument _teamId of the gate method (CAL-040). |  |  |

## Flags for human clarification (rules section 7; generated)

Every `ambiguous` mapping also has a `TERM:` entry in the statement's `ambiguities`.

| sid | flag | surface | concept | note |
|---|---|---|---|---|
| CAL-003.n1 | related | [60, 30, 20, 15, 10, 5] | `calcom:slots:AlignmentIntervalTable` | added-by-mapper; the literal list is the value of the constant 'alignment interval table'; the list is not a listed surface |
| CAL-003.n2 | related | [60, 30, 20, 15, 10, 5] | `calcom:slots:AlignmentIntervalTable` | added-by-mapper; the literal list is the value of the constant 'alignment interval table'; the list is not a listed surface |
| CAL-009.n3 | related | alignment | `calcom:slots:AlignmentInterval` | 'alignment' (the rounding of slot starts) is not defined in CAL-009; the alignment interval is needed to understand it, but the mention is the rounding behaviour, not the interval |
| CAL-013.n3 | subtype | bookedEventType.beforeEventBuffer | `calcom:slots:BeforeEventBuffer` | narrowing: the buffer 'of the booked event type' (observation: 'bookedEventType.beforeEventBuffer') |
| CAL-013.n3 | subtype | requestedEventType.afterEventBuffer | `calcom:slots:AfterEventBuffer` | narrowing: the buffer 'of the requested event type' (observation: 'the requested event type's buffers') |
| CAL-013.n3 | subtype | bookedEventType.afterEventBuffer | `calcom:slots:AfterEventBuffer` | narrowing: the buffer 'of the booked event type' (observation: 'bookedEventType.afterEventBuffer') |
| CAL-013.n3 | subtype | requestedEventType.beforeEventBuffer | `calcom:slots:BeforeEventBuffer` | narrowing: the buffer 'of the requested event type' (observation: 'the requested event type's buffers') |
| CAL-013.n4 | subtype | requested event type's afterEventBuffer | `calcom:slots:AfterEventBuffer` | narrowing: the buffer 'of the requested event type' (observation: 'the requested event type's buffers') |
| CAL-013.n4 | subtype | requested event type's beforeEventBuffer | `calcom:slots:BeforeEventBuffer` | narrowing: the buffer 'of the requested event type' (observation: 'the requested event type's buffers') |
| CAL-015.n1 | related | booking has seat references | `calcom:slots:SeatedBooking` | added-by-mapper; the phrase equals the definition of 'seated booking' ('a booking that has seat references') but is not a listed surface; no substitution made |
| CAL-015.n2 | related | booking has seat references | `calcom:slots:SeatedBooking` | added-by-mapper; the phrase equals the definition of 'seated booking' ('a booking that has seat references') but is not a listed surface; no substitution made |
| CAL-015.n3 | related | booking has seat references | `calcom:slots:SeatedBooking` | added-by-mapper; the phrase equals the definition of 'seated booking' ('a booking that has seat references') but is not a listed surface; no substitution made |
| CAL-015.n4 | subtype | open seated booking | `calcom:slots:SeatedBooking` | narrowing: 'open' ('such an open seated booking'; 'open' is not defined, probably count below seatsPerTimeSlot) |
| CAL-015.n6 | related | booking row | `calcom:slots:Booking` | 'booking row' is the stored row of a booking; the glossary has no term for the row |
| CAL-015.n7 | related | slot whose seats are all taken | `calcom:slots:StateFull` | added-by-mapper; the phrase equals the definition of 'full' (status ambiguous/undetermined) but is not a listed surface |
| CAL-018.n4 | conflicting-term | expire after 10 minutes | `calcom:slots:ReservationLifetime` | added-by-mapper; reading B (documentation: 10 minutes) of the conflicting term 'reservation lifetime'; the statement does not use the term's name (the heading that names it was dropped by the normalizer) |
| CAL-018.n4 | related | expire after 10 minutes | `calcom:slots:ReservationLifetime` | added-by-mapper; reading B (documentation: 10 minutes) of the conflicting term 'reservation lifetime'; the statement does not use the term's name (the heading that names it was dropped by the normalizer) |
| CAL-021.n1 | subtype | offered ranges | `calcom:slots:AvailabilityRange` | narrowing: 'offered' (the ranges that result from aggregating all hosts) |
| CAL-021.n1 | related | intersection | `calcom:slots:RangeIntersection` | n-ary intersection across all hosts; the term is defined for two ranges and bare 'intersection' is not a listed surface |
| CAL-022.n1 | related | round-robin availability | `calcom:slots:SchedulingRoundRobin` | the availability (ranges) of hosts under round-robin scheduling; the mention is a set of ranges, not the scheduling type |
| CAL-023.n3 | related | zero-length intersections | `calcom:slots:RangeIntersection` | a result of range intersection (a zero-length range), not the operation |
| CAL-028.n1 | related | widened by one day on each side | `calcom:slots:DateOverrideWidening` | added-by-mapper; states the value of the constant 'date override window widening'; the phrase is not a listed surface |
| CAL-028.n2 | related | widened by one day on each side | `calcom:slots:DateOverrideWidening` | added-by-mapper; states the value of the constant 'date override window widening'; the phrase is not a listed surface |
| CAL-029.n5 | related | window of period type ROLLING | `calcom:slots:PeriodTypeRolling` | bare 'the rolling window' selected as the ROLLING reading by the identifier in the observation's heading ('period type ROLLING'); text rewritten. The mention is the time window that the period type defines, not the period type (a state), hence related, not exact |
| CAL-029.n5 | related | booker's zone | `calcom:slots:BookerTimeZone` | ellipsis of 'booker time zone'; 'zone' is not a listed surface (alias proposal) |
| CAL-033.n1 | subtype | ROLLING_WINDOW future limit | `calcom:slots:FutureBookingLimit` | narrowing: the future limit 'for ROLLING_WINDOW' (one period type) |
| CAL-033.n5 | subtype | ROLLING_WINDOW future limit | `calcom:slots:FutureBookingLimit` | bare 'limit' selected as future booking limit by the qualifier ROLLING_WINDOW (a period type) and by 'the ROLLING_WINDOW future limit' in the preceding sentence of the observation; text rewritten. Narrowing: the future limit 'for ROLLING_WINDOW'; split from normalizer surface 'ROLLING_WINDOW limit' |
| CAL-033.n5 | related | bookings made through the API | `calcom:slots:ApiCaller` | added-by-mapper; 'API caller' (status ambiguous/undetermined) is defined as the party making bookings through the API; the statement names the bookings, not the party |
| CAL-034.n1 | subtype | whole-period busy blocks | `calcom:slots:BusyTime` | narrowing: a busy block that covers a whole limit period ('whole-period busy blocks') |
| CAL-034.n2 | subtype | counted bookings | `calcom:slots:Booking` | narrowing: 'counted' (bookings that count toward the limit; which ones is not stated) |
| CAL-034.n3 | subtype | counted bookings | `calcom:slots:Booking` | narrowing: 'counted' (bookings that count toward the limit; which ones is not stated) |
| CAL-034.n4 | related | event schedule's time zone, falling back to the first host's time zone, then UTC | `calcom:slots:LimitPeriodTimeZone` | added-by-mapper; the statement spells out the definition of 'limit period time zone' without naming it |
| CAL-036.n1 | subtype | booking being rescheduled | `calcom:slots:Booking` | narrowing: the booking named by rescheduleUid ('the booking being rescheduled') |
| CAL-036.n2 | subtype | booking being rescheduled | `calcom:slots:Booking` | narrowing: the booking named by rescheduleUid ('the booking being rescheduled') |
| CAL-036.n3 | subtype | original booking | `calcom:slots:Booking` | narrowing: 'the original booking' (probably the booking being rescheduled; the observation does not equate them) |
| CAL-036.n5 | subtype | original booking | `calcom:slots:Booking` | narrowing: 'the original booking' (probably the booking being rescheduled; the observation does not equate them) |
| CAL-040.n3 | related | restriction schedule's zone | `calcom:slots:RestrictionScheduleTimeZone` | ellipsis of 'restriction schedule time zone'; 'zone' is not a listed surface (alias proposal) |
| CAL-040.n4 | related | restriction schedule's zone | `calcom:slots:RestrictionScheduleTimeZone` | ellipsis of 'restriction schedule time zone'; 'zone' is not a listed surface (alias proposal) |
| CAL-040.n6 | conflicting-term | checkRestrictionScheduleEnabled | `calcom:slots:RestrictionScheduleGate` | conflicting term; this statement uses reading B (implementation as read: hard-wired false), as the observation states |
| CAL-040.n8 | conflicting-term | checkRestrictionScheduleEnabled | `calcom:slots:RestrictionScheduleGate` | conflicting term; this statement uses reading B (implementation as read: hard-wired false), as the observation states |
| CAL-040.n9 | conflicting-term | checkRestrictionScheduleEnabled | `calcom:slots:RestrictionScheduleGate` | conflicting term; this statement uses reading B (implementation as read: hard-wired false), as the observation states |
| CAL-036.n6 | unmapped-permission | ownership check | `new:calcom:slots:RescheduleOwnershipCheck` | Check that the caller owns the booking named by rescheduleUid (CAL-036). |
| CAL-003.n1 | ambiguous | `frequency` | `calcom:slots:Frequency` | glossary term has status ambiguous (undetermined): the evidence does not fix what it denotes |
| CAL-003.n2 | ambiguous | `frequency` | `calcom:slots:Frequency` | glossary term has status ambiguous (undetermined): the evidence does not fix what it denotes |
| CAL-003.n3 | ambiguous | showOptimizedSlots | `calcom:slots:ShowOptimizedSlots` | glossary term has status ambiguous (undetermined): the evidence does not fix what it denotes |
| CAL-015.n8 | ambiguous | full | `calcom:slots:StateFull` | added-by-mapper; glossary term has status ambiguous (undetermined); it is defined for a seated slot, the statement says it of seated bookings |
| CAL-028.n3 | ambiguous | time zone | `calcom:slots:TimeZone` | bare 'a time zone was supplied' / 'input time zone': the observation does not say whose zone the input is (candidates calcom:slots:BookerTimeZone, calcom:slots:EventScheduleTimeZone, calcom:slots:HostTimeZone, calcom:slots:RestrictionScheduleTimeZone; most likely the booker time zone, which the glossary definition assumes) |
| CAL-028.n4 | ambiguous | time zone | `calcom:slots:TimeZone` | bare 'a time zone was supplied' / 'input time zone': the observation does not say whose zone the input is (candidates calcom:slots:BookerTimeZone, calcom:slots:EventScheduleTimeZone, calcom:slots:HostTimeZone, calcom:slots:RestrictionScheduleTimeZone; most likely the booker time zone, which the glossary definition assumes) |
| CAL-033.n1 | ambiguous | ROLLING_WINDOW | `calcom:slots:RollingWindow` | identifier ROLLING_WINDOW is the surface of the disambiguation entry 'rolling window' (candidates calcom:slots:PeriodTypeRolling, calcom:slots:PeriodTypeRollingWindow). The identifier points to period type ROLLING_WINDOW, but that candidate is itself ambiguous/undetermined and the observation does not say whether it differs from ROLLING of CAL-029; split from normalizer surface 'ROLLING_WINDOW future limit' |
| CAL-033.n3 | ambiguous | ROLLING_WINDOW | `calcom:slots:RollingWindow` | identifier ROLLING_WINDOW is the surface of the disambiguation entry 'rolling window' (candidates calcom:slots:PeriodTypeRolling, calcom:slots:PeriodTypeRollingWindow). The identifier points to period type ROLLING_WINDOW, but that candidate is itself ambiguous/undetermined and the observation does not say whether it differs from ROLLING of CAL-029 |
| CAL-033.n5 | ambiguous | ROLLING_WINDOW | `calcom:slots:RollingWindow` | identifier ROLLING_WINDOW is the surface of the disambiguation entry 'rolling window' (candidates calcom:slots:PeriodTypeRolling, calcom:slots:PeriodTypeRollingWindow). The identifier points to period type ROLLING_WINDOW, but that candidate is itself ambiguous/undetermined and the observation does not say whether it differs from ROLLING of CAL-029; split from normalizer surface 'ROLLING_WINDOW limit' |
| CAL-033.n6 | ambiguous | rolling window | `calcom:slots:RollingWindow` | lower-case 'the rolling window' in the uncertainty text of CAL-033; whether it is the ROLLING_WINDOW future limit of the claim is not stated (candidates calcom:slots:PeriodTypeRolling, calcom:slots:PeriodTypeRollingWindow) |
| CAL-034.n5 | ambiguous | duration limits | `calcom:slots:DurationLimit` | added-by-mapper; glossary term has status ambiguous (undetermined): the evidence does not fix what it denotes |
| CAL-034.n6 | ambiguous | Yearly limits | `calcom:slots:Limit` | 'Yearly limits': booking-count limit or duration limit per year is not stated (candidates calcom:slots:BookingLimit, calcom:slots:DurationLimit; calcom:slots:FutureBookingLimit excluded by 'yearly') |
| CAL-036.n3 | ambiguous | interval | `calcom:slots:Interval` | added-by-mapper; the meaning is clear here (the time span of the original booking), but the disambiguation entry has no may_mean candidate for it (candidates calcom:slots:AlignmentInterval, calcom:slots:AvailabilityScheduleInterval); proposed new:calcom:slots:BookingInterval |
