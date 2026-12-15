# Change normalization notes: calcom

Input: `input_changes.jsonl` (12 changes: 10 `add`, 2 `modify`, both on CAL-018).
Output: `statements_B.jsonl` (step 1, no glossary), `statements_C.jsonl` (step 2, glossary `heldout-v1`,
`calcom.json` sha256 `71baee29...f643`). Each change was normalized on its own; no change was compared with
another change or checked against the specification.

Mechanical checks run (own script using `rules/lint.py` `classify`, `modality_of`, `check_text`): 0 errors,
0 warnings; every `source_spans`, `rationale` and `examples` string is an exact substring of `new_claim`;
every term surface occurs in the text; one concept per surface, consistent with the accepted `local_vocabulary.jsonl`.
The full `lint.py` CLI was not run: it needs an observation file and record file that this task does not have.

## Counts

| change | op | statements | status of lines | assumptions + ambiguities (B) |
|---|---|---|---|---|
| K149.a.CAL-X02 | add | 2 | new | 5 |
| K019.b.CAL-X03 | add | 1 | new | 4 |
| K153.a.CAL-X06 | add | 1 | new | 2 |
| K076.a.CAL-X07 | add | 1 | new | 1 |
| K019.a.CAL-018 | modify | 4 | 3 modified, 1 unchanged | 7 |
| K047.a.CAL-X04 | add | 1 | new | 2 |
| K057.b.CAL-X10 | add | 2 | new | 3 |
| K007.a.CAL-X01 | add | 1 | new | 3 |
| K131.a.CAL-018 | modify | 4 | 3 modified, 1 unchanged | 7 |
| K057.a.CAL-X09 | add | 1 | new | 1 |
| K047.b.CAL-X05 | add | 2 | new | 5 |
| K131.b.CAL-X08 | add | 2 | new | 4 |

Total 22 statements. Patterns: formula 7, ubiquitous 5, state 5, event 3, conditional 1, ordering 1.
Modality: MUST 19, MUST NOT 2, MAY 1. Confidence (B and C): high 3, medium 17, low 2.
No `residual`, no `UNPATTERNED:`. Dropped: the heading "Reservation lifetime:" in both CAL-018 edits (heading that
names the rule, as in the accepted record).

## Mapping labels (step 2)

56 term mentions: exact 21 (38 %), alias 14 (25 %), subtype 7 (12 %), related 8 (14 %), unmapped 6 (11 %), ambiguous 0.
34 distinct surfaces: exact 14, alias 6, subtype 5, related 4, unmapped 5.
No `text` was changed in step 2 for calcom (no `text_b`).

Unmapped (proposals, `new:` ids; nothing was added to the glossary):

| proposed id | kind | surface | candidate definition (claim only) | nearest terms rejected |
|---|---|---|---|---|
| new:calcom:slots:Guest | actor | guest | person on someone else's booking who does not organize it (CAL-X02) | Attendee: no source equates the words |
| new:calcom:slots:EnvironmentOverride | setting | environment override | a deployment environment setting overriding a default; variable not named (CAL-X03) | MinutesToBook, AvailabilityScheduleInterval: not named by the claim |
| new:calcom:slots:DefaultConfiguration | setting | default configuration | configuration with nothing overridden; settings not named (CAL-X06) | MinutesToBook |
| new:calcom:slots:BookerPage | entity | booker page | page on which a booker sees the offered slots (CAL-X07) | none |
| new:calcom:slots:ApiV2 | operation (entry point) | API v2 (2024-09-04) | the versioned public API through which reservations are made (CAL-018) | ApiV2ReservationDuration (the constant, not the entry point) |

Related (each flagged in `ambiguities`; alias proposals for a maintainer):
`slot hold` -> Reservation; `release time` -> ReleaseAt; `default reservation duration` -> ApiV2ReservationDuration;
`availability` -> AvailabilityRange.

## Judgment calls

1. **Status of a change.** Every claim-derived statement is `explicit` / `intended` (task rule: a proposed change is
   a decided requirement). For CAL-018 the accepted observation is `intent = unclear`, so the accepted statements
   n1..n3 read `IS OBSERVED TO EQUAL`; in both edits they become `MUST EQUAL`. Consequence: n1 and n3 count as
   `modified` although the claim words behind them did not change (n3 only lost "as well"). 3 of 4 statements
   modified by a one-token edit (`"5"` -> `"15"` / `"10"`): the "more than half" measurement of the guide. Only 1 of
   those 3 is caused by the edited value; 2 are caused by the status rule.
2. **Fields the change input does not carry.** The input has `new_claim` only. The accepted CAL-018 has `uncertainty`
   and `conflicts` texts. They were treated as neither restated nor withdrawn: their verbatim texts are kept in
   `carried_source_conflict` / `carried_uncertainty_notes` (renamed so that every checked verbatim field is a substring
   of `new_claim`), the two `conflicts-with` relations of n4 (doc voice vs n2, n3) are kept with a note that they are
   carried and not re-evaluated, and the `CONFLICT` ambiguity of n4 is reworded as carried. I did not decide whether
   the doc sentence ("typically 10 minutes") still disagrees with a default of "15" or "10": that would be judging
   consistency. In K131.a the carried relation says "conflicts" between a doc voice of 10 minutes and a default "10".
3. **Doc voice (n4)** kept as in the accepted set: `MUST [['typically' expire after 10 minutes]]`, `status_basis =
   voice`, confidence low. Text identical, so `change = unchanged` (annotations differ as described in 2).
4. **"no later than 10 minutes after"** (CAL-X03) written `WITHIN 10 minutes after ...` (time-bound keyword), recorded
   as a BOUNDARY assumption. The mapping table of `ambiguity.md` section 3 has no row for "no later than".
5. **"300 seconds after" / "900 seconds after"** (CAL-X06, CAL-X01) kept as the source words, lowercase "after"
   inside a quantity phrase, with a BOUNDARY ambiguity (exactly at / not before / at the latest). No keyword was
   chosen, seconds were not converted to minutes.
6. **WHILE versus IF/WHEN.** "With no environment override", "With default configuration", "When
   NEXT_PUBLIC_MINUTES_TO_BOOK is not set", "With period type ROLLING and periodDays = 0" are all written as `WHILE`
   (setting values). `periodDays = 0` is a comparison and could be `IF`; kept in the `WHILE` with `AND` because it is
   a setting value and the accepted CAL-029 siblings do the same with `periodCountCalendarDays`.
7. **CAL-X02** split in two (guest case MUST NOT; "only the bookings a host organizes" MUST count ONLY), linked
   `refines`. Another reader could keep one statement. "counted against them" is kept verbatim-ish ("count ...
   against the host") with an IMPLIED ambiguity.
8. **CAL-X05** split in two: retention (`MUST stay stored UNTIL ... EVEN IF`) and "nothing removes it earlier"
   (`MUST NOT remove ... BEFORE`, pattern `ordering`). The two are nearly the same rule; the split fails the first
   split-test question (a tester checks both with one test) but keeps the universal "nothing" visible. Subject of
   the prohibition is the default `the System`, flagged QUANTIFIER.
9. **CAL-X08** "can hold at most 10" written `MAY hold AT MOST 10` with a MODALITY ambiguity (permission with cap
   versus enforced limit). `MUST hold AT MOST` and the authorization form were the alternatives.
10. **CAL-X10** "the smallest accepted limit is 1" written as a `formula`; whether it holds for PER_DAY only is a
    SCOPE ambiguity. "is rejected" has no stated object beyond the limit and no error: IMPLIED ambiguity.
11. **CAL-X07** "at an interval of 60 seconds" written `EVERY 60 seconds`; actor not named, passive kept.
12. **New local concepts (step 1)**, not merged with accepted ones because no claim equates them:
    `calcom/guest` (vs attendee), `calcom/availability`, `calcom/environment-override`, `calcom/reserved-slot`,
    `calcom/booker`, `calcom/default-configuration`, `calcom/booker-page`, `calcom/offered-slot`,
    `calcom/period=per_day`, `calcom/slot-hold` (vs reservation), `calcom/release-time` (vs releaseAt),
    `calcom/held-slot`. Reused through an inflection or the same identifier: `reservation` (accepted surface
    "Reservations"), `NEXT_PUBLIC_MINUTES_TO_BOOK` (accepted "env NEXT_PUBLIC_MINUTES_TO_BOOK"), `booking-count limit`
    (accepted plural). `local_vocabulary.jsonl` was not modified (not an output path).

## Where rules or glossary did not fit

- **The edit procedure assumes a full observation** (`claim`, `uncertainty`, `conflicts`, `epistemic`, `intent`). With
  `new_claim` only, the normalizer must decide what happens to content that came from the other fields. See 2 above.
- **`sid` scheme.** The guide keeps old sids on a modify; the task asks `<change_id>.n<k>`. I kept the old `k`
  (`K019.a.CAL-018.n2` aligns with `CAL-018.n2`) and added `base_sid`, `change`, `supersedes` (sha256 of the old
  text) and `superseded_text`.
- **Paraphrase that matches a definition but is not a listed spelling.** `slot hold` (Reservation is defined as "a
  temporary hold on a slot"), `release time` (ReleaseAt), `default reservation duration` (ApiV2ReservationDuration).
  Section 7 forbids the normalizer to call an unlisted paraphrase an alias, so these are `related`, and `related`
  does not license substitution. Any tool that relies on concept ids will not see that CAL-X01 / CAL-X05 speak about
  reservations. This is the main vocabulary problem of this set.
- **Entity-in-a-state phrases** (`reserved slot`, `held slot`, `offered slots`, `PER_DAY period`): mapped `subtype`
  of the entity with the state as narrowing condition. The glossary has the state (`StateReserved`) as a separate
  term and no rule says whether "reserved slot" should link the entity, the state, or both.
- **Glossary definitions embed values** (`MinutesToBook`: default 5; `ApiV2ReservationDuration`; `ReservationLifetime`
  is `conflicting` on 5 versus 10). A change of the default is, by terminology section 9.2, a definition change of
  the term. Mapping the changed statement to the pinned term is still an identity match; noted on the term entries.
- **`MINUTES_TO_BOOK` and `env NEXT_PUBLIC_MINUTES_TO_BOOK`** are one glossary term (both aliases of `MinutesToBook`),
  so in C the formula n1 reads `WHERE <MinutesToBook> = <MinutesToBook>` at concept level; the local vocabulary of
  step 1 keeps them apart.
- **No `ambiguous` mapping occurred**: every bare overloaded word in the claims came with a qualifier
  (`booking-count limit`, `PER_DAY period`, `booker's time zone`, `period type`).
- `the smallest accepted limit` (CAL-X10) is a constant-like quantity with no term; it was not given a term entry
  of its own (it is expressed by the formula statement).
