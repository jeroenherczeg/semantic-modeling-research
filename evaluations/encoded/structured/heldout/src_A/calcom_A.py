from _dsl import *

# cal.com slot availability (15 held-out observations, sample A). Hand-encoded.
SCHED = "call:getSchedule"                 # slot listing (slots service)
BUSY = "call:getBusyTimes"
AGG = "call:getAggregatedAvailability"
OOB = "call:isOutOfBounds"
LIMITS = "call:calculatePeriodLimits"

# ---------------------------------------------------------------- CAL-003 slot start alignment
term("CAL-003.tbl", "const.slot.interval_table", "constant", "set", unit="min", values=[60, 30, 20, 15, 10, 5],
     gloss="candidates are tried in the listed order; the first that divides the frequency wins")
term("CAL-003.env", "config.availability.schedule_interval", "config", "int", unit="min", intent="observed", ev=[1],
     gloss="deployment env NEXT_PUBLIC_AVAILABILITY_SCHEDULE_INTERVAL; unset, 0 or non-numeric is treated as absent")
defn("CAL-003.1", "slot.align_interval", "first_dividing(const.slot.interval_table, event_type.frequency)",
     if_=["any_dividing(const.slot.interval_table, event_type.frequency)"], ev=[0],
     label="alignment interval: first table entry dividing frequency")
defn("CAL-003.2", "slot.align_interval",
     "if(config.availability.schedule_interval != null and config.availability.schedule_interval != 0, "
     "config.availability.schedule_interval, 1)",
     if_=["not any_dividing(const.slot.interval_table, event_type.frequency)"], ev=[1], intent="observed",
     rel=[rel("contrasts", "CAL-003.1")], note="1 means no rounding",
     label="no table entry divides frequency: env value or 1")
defn("CAL-003.3", "slot.first_minute", "ceil(range.start_minute / slot.align_interval) * slot.align_interval",
     if_=["req.show_optimized_slots == false", "not multiple_of(range.start_minute, slot.align_interval)"], ev=[2],
     note="minutes counted from the start of the hour of the range's first possible start; always rounded up",
     label="first start rounded up to next multiple within the hour")
example("CAL-003.e1", of=["CAL-003.2", "CAL-003.3"], ev=[3],
        given={"event_type.frequency": 8, "range.start": "07:22", "range.start_minute": 22},
        expect={"slot.align_interval": 1, "slot.start[0]": "07:22", "slot.start[1]": "07:30", "slot.start[2]": "07:38",
                "slot.start[3]": "07:46"},
        label="8-minute event on a range starting 07:22 is not rounded")

# ---------------------------------------------------------------- CAL-009 busy time subtracted before generation
cons("CAL-009.1", "ordering", strict=True,
     seq=["step.build_ranges", "step.subtract_busy", "step.aggregate_hosts", "step.generate_slots",
          "step.filter_reserved", "step.filter_bounds"],
     on=SCHED, label="busy time is removed from ranges before slots are generated")
defn("CAL-009.2", "host.free_ranges", "subtract(host.date_ranges, host.busy_times)", ev=[0], ep="explicit")
defn("CAL-009.3", "slot.grid_anchor", "free_range.start", rel=[rel("derived_from", "CAL-009.1"), rel("derived_from", "CAL-009.2")],
     note="each free range left after the subtraction starts its own slot grid, so slots after a busy block shift; "
          "there is no fixed day grid",
     label="slot grid re-anchors after each busy block")
example("CAL-009.e1", of=["CAL-009.3"], ev=[2], ep="explicit",
        given={"event_type.length": 45, "availability.start": "04:00Z", "booking.accepted_count": 0},
        expect={"slot.start[0]": "04:00Z", "slot.start[1]": "04:45Z", "slot.start[2]": "05:30Z"},
        label="free day, 45-minute slots")
example("CAL-009.e2", of=["CAL-009.3"], ev=[1], ep="explicit",
        given={"event_type.length": 45, "availability.start": "04:00Z", "booking.status": "accepted",
               "booking.start": "04:00Z", "booking.end": "04:15Z"},
        expect={"slot.start[0]": "04:15Z", "slot.start[1]": "05:00Z", "slot.start[2]": "05:45Z"},
        label="day with an accepted booking 04:00-04:15")

# ---------------------------------------------------------------- CAL-012 who is busy during a booking
defn("CAL-012.1", "booking.blocks_host", "booking.user_id == host.id or host.email in booking.attendee_emails",
     label="host is busy if owner or attendee (by email) of the booking")
cons("CAL-012.2", "absence", of="guard", on=BUSY, expr="booking.event_type_id == req.event_type_id",
     label="bookings of all event types count")
cons("CAL-012.3", "idempotency", guarantee="deduplicated", on=BUSY, key=["booking.id"],
     if_="booking.organizer_email in booking.attendee_emails", scope="owner match and attendee match of one booking",
     ev=[2], note="the attendee-side match is dropped", label="organizer who is also attendee: booking counted once")

# ---------------------------------------------------------------- CAL-013 buffers widen busy blocks
term("CAL-013.src", "busy.source", "entity", "enum", values=["cal_booking", "calendar"],
     gloss="cal_booking = existing Cal booking; calendar = external calendar busy time")
term("CAL-013.before", "requested_type.before_buffer", "config", "int", unit="min", default=0,
     values=[5, 10, 15, 20, 30, 45, 60, 90, 120], obs=["CAL-013"],
     gloss="beforeEventBuffer of the event type being requested; unset counts as 0")
term("CAL-013.after", "requested_type.after_buffer", "config", "int", unit="min", default=0,
     values=[5, 10, 15, 20, 30, 45, 60, 90, 120],
     gloss="afterEventBuffer of the event type being requested; unset counts as 0")
defn("CAL-013.1", "busy.block_start",
     "booking.start - (booked_type.before_buffer + requested_type.after_buffer) * 1min",
     if_=["busy.source == 'cal_booking'"], ev=[0], label="Cal booking: block start widened by two buffers")
defn("CAL-013.2", "busy.block_end", "booking.end + (booked_type.after_buffer + requested_type.before_buffer) * 1min",
     if_=["busy.source == 'cal_booking'"], ev=[1])
defn("CAL-013.3", "busy.block_start", "busy.start - requested_type.after_buffer * 1min",
     if_=["busy.source == 'calendar'"], ev=[2], rel=[rel("contrasts", "CAL-013.1")],
     label="calendar busy time: only the requested type's buffers")
defn("CAL-013.4", "busy.block_end", "busy.end + requested_type.before_buffer * 1min",
     if_=["busy.source == 'calendar'"], ev=[2], rel=[rel("contrasts", "CAL-013.2")])
cons("CAL-013.5", "absence", of="operation", on=SCHED, expr="pad(slot, requested_type.before_buffer, requested_type.after_buffer)",
     label="buffers are never applied to candidate slots")
example("CAL-013.e1", of=["CAL-013.1", "CAL-013.2"], ev=[3],
        given={"busy.source": "cal_booking", "event_type.length": 120, "requested_type.before_buffer": 120,
               "requested_type.after_buffer": 120, "booked_type.before_buffer": 120, "booked_type.after_buffer": 120,
               "booking.status": "accepted", "booking.start": "04:00Z", "booking.end": "05:59Z"},
        expect={"slot.available['05:30Z']": False, "slot.available['08:30Z']": False, "slot.available['10:30Z']": True},
        note="10:30Z is the only slot left", label="Cal booking with 120/120 buffers")
example("CAL-013.e2", of=["CAL-013.3", "CAL-013.4"], ev=[4],
        given={"busy.source": "calendar", "event_type.length": 120, "requested_type.before_buffer": 120,
               "requested_type.after_buffer": 120, "busy.start": "04:00Z", "busy.end": "05:59Z"},
        expect={"slot.available['08:30Z']": True, "slot.available['10:30Z']": True},
        label="same block from an external calendar")

# ---------------------------------------------------------------- CAL-015 seated event types
term("CAL-015.seats", "event_type.seats_per_slot", "config", "int", default=1,
     gloss="seatsPerTimeSlot; unset counts as 1")
defn("CAL-015.cnt", "seated.booking_count",
     "count_where(bookings, booking.has_seat_refs and booking.event_type_id == req.event_type_id and "
     "booking.start == seated_booking.start and booking.end == seated_booking.end)",
     note="incremented once per booking row that has seat references, not per attendee or seat; equality on exact instants")
rule("CAL-015.1", on=BUSY,
     if_=["booking.has_seat_refs", "booking.event_type_id == req.event_type_id",
          "seated.booking_count < event_type.seats_per_slot"],
     then=[create("busy_time:booking_interval", neg=True), create("busy_time:buffer_intervals")], ev=[0, 1],
     rel=[rel("exception_of", "CAL-012.2", why="seated bookings are the one case where the booked event type matters")],
     label="open seated booking on the queried event type: buffers only")
rule("CAL-015.2", on=BUSY, if_=["booking.has_seat_refs", "booking.event_type_id != req.event_type_id"],
     then=[create("busy_time:booking_interval")], ev=[0], rel=[rel("contrasts", "CAL-015.1")],
     label="same booking blocks normally for other event types")
rule("CAL-015.3", on=BUSY,
     then=[delete("busy_time:calendar_interval", where="overlaps(calendar_busy, seated.open_range)")], ev=[2],
     note="so that the calendar copy of the seated meeting does not block further seats",
     label="calendar copy of an open seated booking is subtracted")
rule("CAL-015.4", on="call:checkForConflicts", if_=["slot.start == seated_booking.start"],
     then=[respond(body="false")], ev=[3, 4], intent="intended",
     note="body is the boolean result: no conflict",
     label="slot starting at an existing seated booking's start is no conflict")

# ---------------------------------------------------------------- CAL-018 reservation lifetime
term("CAL-018.mtb", "config.minutes_to_book", "config", "int", unit="min", default=5, ev=[0],
     gloss="env NEXT_PUBLIC_MINUTES_TO_BOOK; default is the string \"5\", parsed as an integer")
rule("CAL-018.1", on="call:reserveSlot", via="trpc",
     then=[set_("reservation.release_at", "now + config.minutes_to_book * 1min")], ev=[1], intent="observed",
     label="tRPC reserve handler sets releaseAt")
term("CAL-018.v2", "const.reservation.default_duration", "constant", "int", unit="min", default=5, ev=[2],
     scope="API v2 (2024-09-04)", intent="observed")
sides("CAL-018",
      side("doc", "Reservations automatically expire after a short period (typically 10 minutes).",
           field="reservation.lifetime", value="10min", ev=3),
      side("code", "default of MINUTES_TO_BOOK and of the API v2 reservation duration", field="reservation.lifetime",
           value="5min", ev=0))

# ---------------------------------------------------------------- CAL-021 multi-host aggregation
term("CAL-021.st", "event_type.scheduling_type", "config", "enum", values=["COLLECTIVE", "ROUND_ROBIN"],
     gloss="may also be null (no scheduling type)")
defn("CAL-021.1", "offered.ranges", "intersect_all(hosts, host.free_ranges)",
     if_=["event_type.scheduling_type == null or event_type.scheduling_type == 'COLLECTIVE'"], ev=[0],
     label="no type or COLLECTIVE: intersection over all hosts")
defn("CAL-021.2", "offered.ranges",
     "intersect(intersect_all(fixed_hosts, host.free_ranges), "
     "intersect_all(rr_host_groups, union_all(group.hosts, host.free_ranges)))",
     if_=["event_type.scheduling_type == 'ROUND_ROBIN'"], ev=[0, 2, 3], rel=[rel("contrasts", "CAL-021.1")],
     note="at least one round-robin host from each host group must be available; within a group ranges are unioned, "
          "across groups intersected",
     label="ROUND_ROBIN: fixed hosts AND one RR host per group")
defn("CAL-021.3", "host.effective_group", "if(host.group_id == null, 'DEFAULT_GROUP_ID', host.group_id)",
     label="hosts without a group share a default group")
defn("CAL-021.4", "offered.ranges", "[]",
     if_=["event_type.scheduling_type == 'ROUND_ROBIN'", "len(fixed_hosts) > 0", "len(fixed.common_ranges) == 0"],
     ev=[1, 4], rel=[rel("exception_of", "CAL-021.2"), rel("contrasts", "CAL-021.1")],
     note="even when round-robin hosts are free: empty fixed availability means the fixed hosts are busy, not that "
          "there is no constraint",
     label="fixed hosts with empty common availability: nothing offered")
example("CAL-021.e1", of=["CAL-021.4"], ev=[4],
        given={"event_type.scheduling_type": "ROUND_ROBIN", "fixed_host.fully_busy": True, "rr_host.free": True},
        expect={"len(offered.ranges)": 0})

# ---------------------------------------------------------------- CAL-022 RR ranges are not merged
cons("CAL-022.1", "absence", of="operation", on=AGG, expr="merge_overlapping(rr_host.free_ranges)", ev=[0],
     label="round-robin ranges of different hosts are not merged")
cons("CAL-022.2", "invariant", holds="exists_host(rr_hosts, contains(host.free_range, slot))", scope=AGG, ev=[0],
     note="a slot must fit entirely inside one single host's free range; host identity is not carried in the ranges",
     label="every offered slot fits inside one host's range")
example("CAL-022.e1", of=["CAL-022.2"], ev=[0],
        given={"host_a.free_range": "11:00-11:20", "host_b.free_range": "11:15-11:30"},
        expect={"slot.bookable['11:00-11:30']": False, "slot.bookable['11:00-11:20']": True})
rule("CAL-022.3", on=AGG, then=[delete("date_range", where="contained_in(date_range, other.date_range)")], ev=[1],
     note="dropped as redundant", label="ranges fully contained in another range are dropped")
cons("CAL-022.4", "idempotency", guarantee="deduplicated", on=AGG, key=["date_range.start", "date_range.end"],
     scope="identical ranges offered by several round-robin hosts", ev=[1, 2])

# ---------------------------------------------------------------- CAL-023 strict intersection
defn("CAL-023.1", "ranges.intersect", "max(a.start, b.start) < min(a.end, b.end)", ev=[0],
     label="two ranges intersect only when max(starts) < min(ends)")
cons("CAL-023.2", "invariant", holds="intersection.start < intersection.end", scope="call:intersect", ev=[0],
     label="zero-length intersections are never produced")
example("CAL-023.e1", of=["CAL-023.1"], ev=[1], given={"a.start": 9, "a.end": 10, "b.start": 10, "b.end": 11},
        expect={"ranges.intersect": False, "len(intersection)": 0},
        note="values are hours of day: 09:00-10:00 and 10:00-11:00 only touch at an endpoint")

# ---------------------------------------------------------------- CAL-028 date override widening + compensating filter
defn("CAL-028.1", "override.included", "override.date >= req.date_from - 1d and override.date <= req.date_to + 1d",
     ev=[0], note="workaround flagged TODO for local/UTC date mismatches that otherwise caused 'no available users "
                  "found' errors",
     label="date overrides: window widened by one day on each side")
rule("CAL-028.2", on=SCHED, mod="may", then=[create("slot", where="slot.date < req.start_date or slot.date > req.end_date")],
     ev=[1], rel=[rel("derived_from", "CAL-028.1")], label="widening can leak slots from adjacent days")
rule("CAL-028.3", on=SCHED, if_=["req.time_zone != null"],
     then=[delete("slot_date_key", where="date_key < req.start_date or date_key > req.end_date")], ev=[1, 3],
     note="final step of the slots service; start and end dates taken in the booker's time zone",
     label="date keys outside the requested window are dropped")
rule("CAL-028.4", on=SCHED, if_=["req.time_zone == null"],
     then=[delete("slot_date_key", where="date_key < req.start_date or date_key > req.end_date", neg=True)], ev=[2],
     label="no time zone supplied: compensating filter skipped")
cons("CAL-028.5", "invariant", holds="slot.date >= req.start_date and slot.date <= req.end_date",
     if_="req.time_zone != null", scope=SCHED, ep="inferred",
     rel=[rel("derived_from", "CAL-028.1"), rel("derived_from", "CAL-028.3")],
     label="only requested dates are returned (when a time zone is given)")
cons("CAL-028.6", "invariant", mod="not_guaranteed", holds="slot.date >= req.start_date and slot.date <= req.end_date",
     if_="req.time_zone == null", scope=SCHED, ep="inferred", rel=[rel("derived_from", "CAL-028.4")])

# ---------------------------------------------------------------- CAL-029 ROLLING future limit
term("CAL-029.pt", "event_type.period_type", "config", "enum", values=["ROLLING", "ROLLING_WINDOW"],
     obs=["CAL-029", "CAL-033"], gloss="only the values named by these observations; the enumeration may be larger")
term("CAL-029.pd", "event_type.period_days", "config", "int", unit="d")
term("CAL-029.cal", "event_type.period_calendar_days", "config", "bool",
     gloss="periodCountCalendarDays: true = calendar days, false = business days")
defn("CAL-029.1", "rolling.end_day", "add_days(today_in(booker.time_zone), event_type.period_days)",
     if_=["event_type.period_calendar_days == true"])
defn("CAL-029.2", "rolling.end_day", "add_business_days(today_in(booker.time_zone), event_type.period_days)",
     if_=["event_type.period_calendar_days == false"], rel=[rel("contrasts", "CAL-029.1")])
defn("CAL-029.3", "booking.future_limit", "end_of_day(rolling.end_day, booker.time_zone)",
     if_=["event_type.period_type == 'ROLLING'"], ev=[0, 1],
     note="the booker's time zone is used so that the earliest possible slot, which may be on an earlier day for the "
          "booker than in the event time zone, stays bookable",
     label="ROLLING limit = end of day in the booker's time zone")
cons("CAL-029.4", "invariant", holds="slot.start <= booking.future_limit", if_="event_type.period_type == 'ROLLING'",
     scope=SCHED, label="slots are bookable only up to the rolling limit")
example("CAL-029.e1", of=["CAL-029.3"], ev=[2],
        given={"event_type.period_type": "ROLLING", "event_type.period_days": 2, "now": "2024-05-31T07:00+05:30",
               "booker.utc_offset": "+05:30"},
        expect={"slot.offered_on['2024-06-01']": True, "slot.offered_on['2024-06-02']": True,
                "slot.offered_on['2024-06-03']": False})
example("CAL-029.e2", of=["CAL-029.3"], ev=[3],
        given={"event_type.period_type": "ROLLING", "event_type.period_days": 2, "now": "2024-05-31T07:00+05:30",
               "booker.utc_offset": "-11:00", "booker.local_date": "2024-05-30"},
        expect={"slot.offered_on['2024-06-02']": False})

# ---------------------------------------------------------------- CAL-033 ROLLING_WINDOW not enforced at booking time
term("CAL-033.skip", "req.skip_rolling_window_check", "input", "bool", scope=LIMITS,
     gloss="_skipRollingWindowCheck; labelled a temporary workaround")
rule("CAL-033.1", on=OOB, then=[emit(LIMITS, note="always with req.skip_rolling_window_check = true")], ev=[2],
     label="isOutOfBounds always skips the rolling-window check")
rule("CAL-033.2", on=LIMITS, if_=["req.skip_rolling_window_check == true", "event_type.period_type == 'ROLLING_WINDOW'"],
     then=[respond(body="null", note="no limit is returned")], ev=[1])
cons("CAL-033.3", "absence", of="guard", on=OOB,
     expr="event_type.period_type == 'ROLLING_WINDOW' and slot.start > rolling_window.limit",
     rel=[rel("derived_from", "CAL-033.1"), rel("derived_from", "CAL-033.2"), rel("contrasts", "CAL-033.4")],
     label="booking-time bounds check does not enforce ROLLING_WINDOW")
rule("CAL-033.4", on=OOB, via="api", mod="should",
     if_=["event_type.period_type == 'ROLLING_WINDOW'", "slot.start > rolling_window.limit"],
     then=[respond(body="true", note="out of bounds")], ev=[0], intent="unclear",
     note="need stated by the code comment ('absolutely need to check'); not implemented",
     label="stated need: API bookings must be checked against ROLLING_WINDOW")
caveat("CAL-033.conf", "source_conflict",
       "Comment states a need ('absolutely need to check') that the code in the same file does not meet.",
       about=["CAL-033.3", "CAL-033.4"], topic=[OOB, "event_type.period_type"],
       sides=[side("comment", "acceptable because the frontend will not offer such slots",
                   field="rolling_window.enforced_at_booking", value=False, ev=0),
              side("comment", "for the booking that happen through API, we absolutely need to check the ROLLING_WINDOW limits",
                   field="rolling_window.enforced_at_booking", value=True, ev=0),
              side("code", "_skipRollingWindowCheck: true on every call", field="rolling_window.enforced_at_booking",
                   value=False, ev=2)])

# ---------------------------------------------------------------- CAL-034 booking-count limits as busy blocks
term("CAL-034.unit", "booking_limit.unit", "config", "enum", values=["PER_DAY", "PER_WEEK", "PER_MONTH", "PER_YEAR"],
     gloss="period of the limit: day / week / month / year")
rule("CAL-034.1", on="call:getBusyTimesFromLimits", if_=["period.booking_count >= booking_limit.value"],
     then=[create("busy_time:whole_period")], ev=[0],
     note="the entire period is marked busy and yields no slots",
     label="booking count reaches the limit: whole period busy")
defn("CAL-034.2", "limit.time_zone", "coalesce(event_type.schedule.time_zone, first_host.time_zone, 'UTC')", ev=[2, 3],
     label="period boundaries: schedule zone, then first host, then UTC")
example("CAL-034.e1", of=["CAL-034.1"], ev=[1],
        given={"booking_limit.unit": "PER_DAY", "booking_limit.value": 1, "period.booking_count": 1,
               "booking.status": "accepted"},
        expect={"day.slot_count": 0})
example("CAL-034.e2", of=["CAL-034.1"], ev=[1],
        given={"booking_limit.unit": "PER_DAY", "booking_limit.value": 2, "period.booking_count": 1},
        expect={"day.slot_count": 23}, note="hourly slots")
cons("CAL-034.3", "absence", of="evidence",
     expr="'active test for PER_WEEK duration limits, team-wide duration limits or combined booking+duration limits'",
     searched=["test.skip: test that PER_WEEK duration limits work correctly", "skipped team-wide duration limit test",
               "skipped combined booking+duration limit test"], ev=[4], label="three related tests are skipped")

# ---------------------------------------------------------------- CAL-036 rescheduling
term("CAL-036.uid", "req.reschedule_uid", "input", "string", ev=[3], intent="intended",
     gloss="optional; booking UID if rescheduling")
rule("CAL-036.1", on=BUSY, if_=["req.reschedule_uid != null", "booking.uid == req.reschedule_uid"],
     then=[create("busy_time:booking_interval", neg=True)], ev=[0],
     note="so that its current time is offered again; the code comment itself asks 'Why?'",
     label="booking being rescheduled is not busy for its host")
rule("CAL-036.2", on=BUSY, if_=["req.reschedule_uid != null", "booking.uid == req.reschedule_uid"],
     then=[create("busy_time:buffer_intervals", neg=True)], ep="inferred",
     rel=[rel("derived_from", "CAL-036.1")], label="its buffers are released with it")
rule("CAL-036.3", on=BUSY, if_=["req.reschedule_uid != null"],
     then=[delete("busy_time:calendar_interval", where="overlaps(calendar_busy, reschedule_booking.interval)")], ev=[1],
     label="calendar busy time covering the original interval is removed")
rule("CAL-036.4", on=SCHED, if_=["req.reschedule_uid != null"],
     then=[set_("lookup.start", "req.start - req.duration * 1min"), set_("lookup.end", "req.end + req.duration * 1min")],
     ev=[2], label="booking lookup window widened by the requested duration")
cons("CAL-036.5", "absence", of="guard", on=BUSY, expr="reschedule_booking.user_id == caller.id", ep="inferred",
     searched=["getBusyTimes", "slots util"], label="no ownership check of rescheduleUid seen on this path")

# ---------------------------------------------------------------- CAL-040 restriction schedules behind a dead gate
rule("CAL-040.1", on=SCHED, if_=["event_type.restriction_schedule_id != null", "feature.restriction_schedule == true"],
     then=[delete("slot", where="not any_range(restriction.ranges, slot.start >= range.start and slot.end <= range.end)")],
     ev=[1, 3], ep="explicit", intent="intended",
     label="keep only slots fully inside the restriction schedule")
defn("CAL-040.2", "restriction.time_zone", "booker.time_zone", if_=["event_type.use_booker_timezone == true"])
defn("CAL-040.3", "restriction.time_zone", "restriction_schedule.time_zone",
     if_=["event_type.use_booker_timezone == false"], rel=[rel("contrasts", "CAL-040.2")])
rule("CAL-040.4", on=SCHED,
     if_=["event_type.restriction_schedule_id != null", "feature.restriction_schedule == true",
          "event_type.use_booker_timezone == false", "restriction_schedule.time_zone == null"],
     then=[respond(error="unspecified")], label="restriction schedule without a time zone is an error")
defn("CAL-040.5", "feature.restriction_schedule", "false", ev=[0], ep="explicit", intent="observed",
     note="checkRestrictionScheduleEnabled returns false unconditionally in this snapshot and ignores its team id argument",
     label="feature gate is hard-wired off")
rule("CAL-040.6", on=SCHED, if_=["event_type.restriction_schedule_id != null"],
     then=[delete("slot", where="not any_range(restriction.ranges, slot.start >= range.start and slot.end <= range.end)",
                  neg=True)],
     intent="observed", rel=[rel("derived_from", "CAL-040.5"), rel("derived_from", "CAL-040.1")],
     label="as shipped the restriction branch cannot execute")
sides("CAL-040",
      side("test", "restriction schedule is respected; the feature is enabled by mocking a features repository that "
                   "the gate does not consult", field="feature.restriction_schedule", value=True, ev=2),
      side("code", "the gate returns false unconditionally", field="feature.restriction_schedule", value=False, ev=0))
