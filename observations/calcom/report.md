# calcom — extraction report (researcher A-calcom)

Pinned SHA `ae027bb70e694e2d2c44569f398d6cbcee0389b1`. Status: completed extraction; read and search only, no code or tests executed.

## Area and why

**Public slot availability computation** — the pipeline behind "which start times can a booker pick" (`AvailableSlotsService._getAvailableSlots`): working hours and date overrides → per-host ranges → minus busy time (bookings, calendars, buffers, limits) → multi-host aggregation → slot generation (interval, alignment, minimum notice, offset) → reservation filtering → future-limit filtering → date grouping.

Chosen because it is dense in real rules, has both unit tests and scenario tests, is mostly pure computation (readable without running), and combines many independently configured features.

## Boundaries

In: `packages/features/schedules/lib/{slots,date-ranges}.ts`, `packages/lib/isOutOfBounds.tsx`, `packages/trpc/server/routers/viewer/slots/util.ts`, `getAggregatedAvailability`, `getBusyTimes`, `checkForConflicts`, the booking query used for busy times, selected-slot reservations as they affect listing.

Out: booking creation and its re-validation, round-robin host selection (lucky user), calendar provider adapters and caching, API v2 controllers and output formatting, UI, duration limits in depth, holidays, travel schedules, host-qualification and routing logic.

## Kinds of behavior found (40 observations: 33 explicit, 5 inferred, 2 unknown)

- Boundary arithmetic: 1-second fit tolerance, half-open overlap, strict intersection, the 23:59 sentinel.
- Time-zone-relative rules: alignment in the booker's zone, ROLLING limits in the booker's zone but RANGE in the event's zone, date keys in the booker's zone with UTC values.
- Precedence and fallback chains: slotInterval → duration → length; date override over weekly hours; time-zone fallbacks for limits.
- Cross-entity rules: buffers summed crosswise between the booked and the requested event type; PENDING blocking tied to flags of the booked event type.
- Quantified aggregation: all fixed hosts and at least one round-robin host per group.
- Soft locks and viewer-relative results: reservations keyed by a cookie uid.
- Side effects on read: expired-reservation cleanup, no-slots notification.
- Partial failure: calendar errors fail closed per host, or open behind a flag.
- Config and edition dependence: env vars, a feature gate hard-wired off.

## Hardest to represent

1. **Viewer-dependent output** (CAL-004, 016, 029): the same event type yields different absolute instants per booker time zone and cookie, so "the slots" is not one set.
2. **Emergent from step order** (CAL-009 against 016): bookings shift the slot grid, reservations do not; no single rule says so.
3. **Self-referential limit** (CAL-030): ROLLING_WINDOW is defined over the availability it filters, with a cap and a look-back.
4. **Layered or compensating mechanisms** (CAL-006, 028): the requirement is the composition of redundant checks, or of an over-approximation plus a later filter.
5. **Intentionally preserved defects and admitted gaps** (CAL-008, 031, 033): tests pin "known sub-optimal" or "stays broken" behavior; a comment says a check is "absolutely" needed while the code skips it.
6. **Path-dependent rules** (CAL-014): buffer look-around holds on one call path and apparently not on another.

## Evidence quality

Validator: 163 of 163 quotes exact, no schema errors. About two thirds of the observations have a test or doc citation beside code. Scenario tests (`apps/web/test/lib/getSchedule*.ts`) are strong on intent because they assert concrete slot lists. Code-only clauses are named in `uncertainty`. Tests were read, not run, and some were read by title only (CAL-034, CAL-037).

## Docs/code conflicts

- Reservation expiry: the doc says "typically 10 minutes"; the code default is 5 (CAL-018).
- Restriction schedule: tests expect enforcement; the gate returns `false` unconditionally (CAL-040).
- A comment requires the ROLLING_WINDOW check for API bookings; `isOutOfBounds` always skips it (CAL-033).
- Skipped tests leave DST-end and weekly, team and combined duration limits unverified (CAL-027, 034).
- Prose docs in the repo are thin: an agent-skill API reference only. The OpenAPI JSON was not mined.

## Limitations

- Single reader, static reading only.
- `getUserAvailability` was read in part.
- Not traced: `getUsersAvailability` batching, team and global limits, holidays, travel schedules, the calendar-cache `mode`.
- Reachability claims (CAL-006, 038) are unproven.
- Booking-time enforcement was out of scope, so "listed" does not imply "bookable".

## Coverage estimate

Roughly 55–65% of the distinct rules in the listing pipeline as bounded above. This is a judgement, not a measurement:

- Slot generation and bounds: `slots.ts` and `isOutOfBounds.tsx` were read in full, so close to complete.
- Aggregation and reservations: mostly covered.
- Busy-time sources: about half. Duration limits, team limits, the yearly path, holidays and event-level selected calendars are only touched.
- Host qualification and routing: essentially uncovered beyond the two-week fallback.

_(Saved by the research lead from the researcher's final message.)_
