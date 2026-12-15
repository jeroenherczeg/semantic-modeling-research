

---
## agent result: v2:5bb7b337b581b71cdc09c06e3c9d2f76d40aca70c1bc81dd95dcab9fd0ffc825

Typed assertions are written for medusa and redis; every output has the same sids and line count as its input, and each line is unchanged apart from the added `typed` list.

## Counts

| repo | set | statements | typed | assertions | quantity | precondition | postcondition | transition |
|---|---|---|---|---|---|---|---|---|
| medusa | spec | 95 | 57 | 62 | 35 | 3 | 24 | 0 |
| medusa | changes | 35 | 27 | 29 | 16 | 2 | 9 | 2 |
| redis | spec | 91 | 71 | 92 | 66 | 3 | 21 | 2 |
| redis | changes | 39 | 36 | 44 | 35 | 0 | 9 | 0 |

Assertions of statements that are not explicit/intended carry `"status": "<epistemic>/<intent>"`. A change line whose text is byte-identical to a spec line gets the same assertions.

## Untyped categories

**medusa spec (38)**
- Procedural or error-handling mechanism: 8
- Structural copy or record-creation effects: 7
- Ordering or temporal: 5
- UNKNOWN questions: 5
- Equality or arithmetic between two quantities: 4
- Summary, actor obligation or tautology: 4
- Hedged `[[...]]` text carrying the checkable part: 3
- Condition is the complement of a set: 2

**medusa changes (8)**
- Ordering: 4
- Procedural: 1
- UNKNOWN: 1
- Hedged: 1
- "Change ONLY" exclusivity: 1

**redis spec (20)**
- Summary or mechanism description: 6
- Timed scenario, timing or ordering: 5
- UNKNOWN: 3
- "NOT GUARANTEED THAT": 2
- Code-level or procedural: 2
- Arithmetic: 1
- Hedged: 1

**redis changes (3)**
- Hedged: 1
- "NOT GUARANTEED": 1
- Summary: 1

## Schema gaps

- **Ordering between operations:** not expressible.
  - medusa: MED-016.n6 (only "last major operation" typed), MED-022.n3, MED-025.n5, MED-027.n1, MED-035.n5, K098.a.MED-X03.n2, K021.a.MED-035.n5, K035.b.MED-035.n5, K035.a.MED-025.n5.
  - redis: RED-029.n3 (only the deletion typed), RED-025.n7, RED-001.n5.
- **Liveness ("EVENTUALLY"):** MED-027.n8.
- **Relation between two quantities, or symbolic bounds:** MED-011.n4, MED-011.n5, MED-011.n6, MED-017.n3, RED-012.n1 (only `<= 0` typed), RED-021.n3, RED-021.n4 (reduced to weights 0.05 and 0.95), RED-025.n6.
- **No `not in` operator:** MED-029.n6, MED-029.n7.
- **No disjunction in `when`:** split into one assertion per alternative in MED-008.n5, MED-029.n5, RED-003.n2, RED-029.n2; RED-021.n1 became `when [not A, not B]`.
- **No microsecond unit:** RED-021.n2 and K012.a.RED-021.n2 state "N x 1000 us"; I wrote these as 1 ms duration and 2 ms / 4 ms interval, and also kept the multiple in a `fast_cycle_durations` dimension.
- **`postcondition` has no modality:** the MAY statements K139.a.MED-X08.n1 and K012.b.RED-X03.n1 are `quantity` with `modality: possible`.
- **"EVEN IF" / "regardless of":** only expressible by leaving the condition out (MED-007.n3, K122.a.MED-X07.n1, RED-031.n1, K034.b.RED-X08.n1/n2).
- **"ONLY" exclusivity over effects:** K107.b.MED-X05.n1.
- **No comparison between two subjects:** RED-002 needed three attrs on Key with a `when` on `now_minus_expire_time`.

## Judgment calls and doubts

- **Subject convention, medusa:** where the glossary has a constant, setting or quantity concept, the subject is the owning entity and the attr is the snake-case concept name, e.g. (CartLock, `cart_lock_ttl`), (PromotionRowLock, `promotion_lock_timeout`), (Cart, `total`).
- **Subject convention, redis:** settings and states have no owning entity, so the subject is the setting or state concept with attr `value` / `active` / `set`; server role is (`server`, `role`).
- **Non-glossary subjects:** plain snake-case spellings, not the mapper's `new:` ids (e.g. `add_shipping_method`, `payment_captured`, `restore`, `pttl_command`, `replicated_write`).
- **K021.b.MED-X02.n1:** "expire by itself two minutes after acquired" reuses `cart_lock_ttl` on the glossary definition; its "IF never released" clause is not written as `when`.
- **K145.a.MED-X06.n1:** "capped at 3000 milliseconds" reuses `promotion_lock_timeout` with `eq`.
- **K107.a / K107.b:** both are transitions on Order with event `payment_captured`. "Order created through cart completion" is not a `when`, because the glossary defines every order that way.
- **K005.a.MED-X01.n1:** uses a new attr `held_amount_equals_cart_total` on PaymentProvider; it is not shared with MED-011.n2 because the identity of the two amounts cannot be judged from the text.
- **MED-016.n6 / K098.a.MED-X03.n1:** share (OpAuthorize, `major_operation_position`) as `last` / `first`; the spec side comes from hedged `[[...]]` text.
- **MED-017.n6 / n7:** both use `count_per_product_variant` (`>= 2` when kit, `= 1` without `when`), each from its own text.
- **Outcomes, medusa:** attrs `result` / `error_type` / `error_message` on the operation; HTTP status always sits on OpCompleteRoute, even where the sentence says "completion fails (HTTP 400)".
- **RED-012.n1:** typed twice per command (SET with expire, SETEX/PSETEX, GETEX): a precondition `expire_argument > 0` and a postcondition `rejected` when `<= 0`. The precondition is the contrapositive of the stated rejection.
- **RED-002.n2:** "ONLY IF now > when" is typed only in the stated direction. RED-002.n5/n6 reuse the `*_treats_as_expired` attrs of n3/n4.
- **K158.a.RED-X02.n1:** "report the key as missing" while loading is equated with (Key, `lookup_treats_as_expired`); its `when` also holds `now_minus_expire_time > 0`, which RED-003.n2 does not have.
- **K029.b.RED-X07:** `when [master, command pexpire, expire_argument 0, key exists]`, not unified with RED-009's `resulting_time_in_future = false`.
- **K034.b.RED-X08:** names SCAN, so its `when` uses (`command`, `name`) = scan, not the "touches arbitrary keys" flag condition used in RED-024.
- **RED-001.n2 / RED-025.n5:** transitions of Key from `logically_expired` to `deleted` on event `access`.
- **Propagation subjects:** (ExpiredKeyDeletion, `propagated_as`) and (ExpireFamily, `propagated_as`) are kept as different subjects on purpose.

## Files

All under `/home/jeroen/code/protoku/atlas/semantic-modeling-research/experiments/controlled-language/normalized/heldout/`:
- `medusa/statements_D.jsonl`
- `medusa/typed_registry.json`
- `medusa/TYPED_NOTES.md`
- `redis/statements_D.jsonl`
- `redis/typed_registry.json`
- `redis/TYPED_NOTES.md`
- `changes/medusa/statements_D.jsonl`
- `changes/redis/statements_D.jsonl`

Generator scripts are in `/tmp/claude-1000/s/129898598010/scratchpad/htyped_medusa/` (`common.py`, `medusa.py`, `redis.py`).

---
## agent result: v2:7e0607efe3160ce6f2a27864063f89289f24eb56c059605f6b0b27bcffcf218a

Typed assertions are written for both repos; every `statements_D.jsonl` has the same sids, order and count as its input, and each line is the input line plus `typed`. I did not run them through the detector or its selftest, since those sit in the directory I was told not to read.

## Counts

| repo | set | typed / total | assertions | quantity | transition | precondition | postcondition |
|---|---|---|---|---|---|---|---|
| calcom | spec | 45 / 76 | 47 | 47 | 0 | 0 | 0 |
| calcom | changes | 18 / 22 | 18 | 16 | 2 | 0 | 0 |
| outline | spec | 82 / 109 | 108 | 53 | 3 | 15 | 37 |
| outline | changes | 21 / 30 | 25 | 10 | 0 | 3 | 12 |

Registry sizes: calcom has 72 (subject, attr, unit) entries, 1 (entity, event) and 0 actions; outline has 110, 3 and 14.

## Untyped categories

**calcom spec (31)**
- Formula over other attributes: 4
- Value only in bracketed unresolved text: 1 (CAL-003.n2)
- Procedural behaviour with no checkable value: 13
- Ordering: 1
- Vague or implementation remark: 5
- Open question: 3
- Source note or unpatterned: 3
- Non-guarantee: 1

**calcom changes (4)**
- Formula: 2 (K019.a.CAL-018.n1, K131.a.CAL-018.n1)
- Doubtful attribute: 1 (K149.a.CAL-X02.n2, "count against the host")
- Ordinal trigger on "the oldest": 1 (K131.b.CAL-X08.n2)

**outline spec (27)**
- Structural or descriptive: 5
- Reachability ("CAN"): 2
- Optional input: 1
- Ability defined by other abilities: 1
- Implementation remark: 4
- SHOULD-hedged model behaviour: 1
- Ordering: 3
- Bracketed formula: 1
- Non-guarantee: 2
- Selection steps and "eventually": 4
- Source note: 1
- Open question: 1
- Restatement of a neighbour: 1

**outline changes (9)**
- Message text: 2
- Implementation remark: 2
- Bracketed formula: 2
- Non-guarantee: 2
- Ordering: 1 (K110.a.OUT-X07.n2)

## Schema gaps

- **Arithmetic between attributes** cannot be stated (CAL-013.n3, CAL-013.n4, CAL-018.n1 and its two change copies, CAL-029.n1). As a result `MinutesToBook.value` and `Reservation.lifetime` never meet symbolically. In outline, `deletedAt + N days` is encoded as an offset quantity (OUT-031.n3).
- **Attribute-to-attribute comparison** in a condition is missing; I used boolean stand-ins such as `SeatsPerTimeSlot.reached` and `BookingLimit.reached` (CAL-015.n1, CAL-034.n2, CAL-034.n3).
- **`when` and `requires` are conjunctions only.**
  - Disjunctions were split per branch: CAL-012.n1, CAL-021.n1, OUT-007.n2, OUT-014.n6, OUT-018.n4 to n7, OUT-020.n4.
  - The OR groups were dropped from the preconditions of OUT-020.n1 and OUT-020.n2.
- **Orthogonal state dimensions** do not fit one `from`/`to`. Outline document state is carried as boolean conditions (`is_draft`, `is_archived`, `is_soft_deleted`, `is_active`); only OUT-001.n8, OUT-001.n9 and OUT-018.n1 use `transition`.
- **Refusal with a named outcome** has no kind. I used a quantity on `<operation>.response` or `<operation>.allowed = false` (OUT-007.n2, OUT-010.n3, OUT-013.n4, OUT-014.n6, OUT-015.n7, OUT-015.n9, OUT-020.n3, OUT-020.n4, OUT-022.n5, OUT-032.n11).
- **No kind** for ordering, non-guarantee, "eventually", reachability or open questions.
- **Smaller gaps:**
  - rate units (OUT-032.n2)
  - role ordering (OUT-022.n10)
  - "eligible for" an action (K137.b.OUT-X04.n1)
  - ordinal or "oldest" effects (K131.b.CAL-X08.n2)
  - "first table entry that divides X" (CAL-003.n1)
  - ordered fallback lists (CAL-034.n4)
  - the hedge "typically" (CAL-018.n4)

## Judgment calls and doubts on shared spellings

**calcom**
- **Default configuration:** "WHILE default configuration", "env not set" and "no environment override" are encoded as `modality: default`, not as `when`. "Through the tRPC reserve handler" stays as a `when` condition.
- **`Reservation.lifetime`** is shared by CAL-018.n4 (and its two change copies), K153.a, K007.a and K019.b. K019.b is the weakest link: "offered to other bookers again within 10 minutes" is read as the hold ending, typed `le 10 min`.
- **"Typically expire after 10 minutes"** is typed as `lifetime = 10 min`, default.
- **`MinutesToBook.value`**, `ApiV2ReservationDuration.value` and `Reservation.lifetime` are kept as three separate spellings. The `"5"` default is typed as 5 `min`, with the unit taken from the concept.
- **`Host.busy_during_booking`** is shared by CAL-012.n1 and K149.a.n1. The role in `when` follows each statement's own term (`Organizer`, `Attendee`, local `Guest`), so guest and attendee contexts are symbolically disjoint.
- **Reservation transitions:** the event `booking_created` is shared by K047.a and K047.b.n1; the state names `stored` and `deleted` are mine.

**outline**
- **Cleanup sentence** ("destroy documents whose deletedAt is MORE THAN N days old … without a policy check") gets three assertions in the spec and in both change copies:
  - a precondition `DeletedAt.age gt N days`
  - a postcondition that the document is permanently deleted
  - `policy_check_performed = false`

  The precondition reads "whose" as a selection criterion; it is the one place a lower bound is taken from a positive sentence.
- **Other cleanup changes:** K075.a is a precondition only, K045.a and K024.b are postconditions only, and K137.b uses a separate `eligible_for_permanent_destruction` attr.
- **`DeletedAt.age`** covers "days old", "deleted N ago", "hours since deleted" and "hours in the trash". `TrashRetentionDays.value` is a separate spelling.
- **"Hourly"** is not typed anywhere.
- **Authorization:**
  - "ONLY IF" becomes a precondition.
  - A positive "MUST allow … TO act" becomes a postcondition with the situation in `when` (K126.a, action `OpUnpublishApi` by glossary definition).
  - Abilities on archived documents become `Ability*.granted` quantities.
- **Share spellings:** `Share.public_link_enabled` (OUT-010.n1, OUT-010.n4, K002.a) and `ShareFlagPublished.value` (OUT-010.n2, K025.a) follow each statement's wording and never match each other.
- **Placement:** `placed_at_collection_root` (OUT-006.n2) and `placed_at_top_of_collection_structure` (K110.b) are deliberately distinct.
- **Restore endpoint:** assertions on `OpDocumentsRestore` with a state condition do not meet those on the mode operations `OpRestoreDeleted` and `OpUnarchive`.
- **Reason limit** is typed as `DeprecatedReason.length le 2000 chars`, not on the `ReasonMaxLength` constant.
- **`share_create`** is the only action without any concept id.

**Both repos**
- Assertions of statements that are not explicit/intended carry `status`.
- Each change was typed from its own text; identical sentences get identical assertions only because the same rules were applied.

## Files

All under `/home/jeroen/code/protoku/atlas/semantic-modeling-research/experiments/controlled-language/normalized/heldout/`:
- `calcom/statements_D.jsonl`
- `calcom/typed_registry.json`
- `calcom/TYPED_NOTES.md`
- `outline/statements_D.jsonl`
- `outline/typed_registry.json`
- `outline/TYPED_NOTES.md`
- `changes/calcom/statements_D.jsonl`
- `changes/outline/statements_D.jsonl`

The generator scripts are in `/tmp/claude-1000/s/129898598010/scratchpad/htyped_calcom/` (`lib.py`, `calcom.py`, `outline.py`).

---
## agent result: v2:37ee27b8083007ae23df55fb45cde434455faaf555388128f1eb4e158c8dd489

**Typed assertions written for fastapi and sentry**

All four `statements_D.jsonl` files have the same sids, order and line count as their inputs, each line unchanged apart from the added `typed` list. Assertions were checked only against my own structural validator (allowed keys and ops), since `detect.py` was off limits. Both `TYPED_NOTES.md` writes succeeded.

## Counts

| Repo | Part | Statements typed | Assertions | quantity | transition | precondition | postcondition |
|---|---|---|---|---|---|---|---|
| fastapi | spec | 66 / 72 | 71 | 68 | 0 | 0 | 3 |
| fastapi | changes | 33 / 33 | 37 | 37 | 0 | 0 | 0 |
| sentry | spec | 93 / 121 | 107 | 47 | 13 | 4 | 43 |
| sentry | changes | 51 / 53 | 60 | 30 | 9 | 2 | 19 |

Registry sizes:
- **fastapi:** 91 (subject, attr, unit) entries, 0 (entity, event), 2 actions.
- **sentry:** 116 (subject, attr, unit) entries (10 first used by a change), 7 (entity, event), 12 actions.

Status is carried as `"status": "<epistemic>/<intent>"` on every assertion of a statement that is not explicit/intended.

## Untyped categories

**fastapi spec (6):**
- Value passing with no checkable value: 1 (FA-001.n2).
- Disjunctive or relative value: 1 (FA-007.n1).
- Rejection observed with no named outcome: 1 (FA-012.n3).
- Developer obligation or MAY without a fixed value: 2 (FA-016.n2, FA-016.n4).
- Unresolved `[[...]]` referent: 1 (FA-037.n5).

**fastapi changes:** none untyped.

**sentry spec (28):**
- Implementation observations (code path, key spelling): 12.
- Qualitative characterisations with no checkable value: 9.
- Unpatterned, unknown or source note: 5.
- Unresolved `[[...]]` referent: 2 (SEN-002.n6, SEN-031.n5).

**sentry changes (2):** qualitative (K032.a.SEN-030.n14, K089.a.SEN-030.n14, "delete the options").

## Schema gaps

- **No ordering or temporal relation.** Before/after statements are symbolic `before`/`after` quantities on `runs_relative_to_<reference>` attrs (FA-009, FA-014.n3-n4, FA-023, FA-029, FA-041.n3, K060.a.FA-X04.n1). Transitive contradictions cannot be found.
- **No version ranges.** `Framework.version` values are symbols (FA-029.n1-n6).
- **No disjunction in `when`.** SEN-014.n8 and SEN-030.n3 are split into two assertions each, and SEN-022.n2 into three postconditions. FA-027.n3/n4 fold "include_router or app" into one boolean.
- **No OTHERWISE or negated disjunction.** The OTHERWISE branches of SEN-005.n2, K054.b.SEN-005.n2 and SEN-023.n5 are not typed.
- **No arithmetic between quantities.**
  - SEN-012.n6 (TTL = window * 60 s) is typed as a per-window-minute value of 60 s.
  - K089.b.SEN-X03.n1 (144 times per day) sits on `Scheduler.runs_per_day` and cannot be compared with the interval in minutes.
  - Comparisons between two quantities are symbolic (SEN-012.n3-n5, SEN-015.n3, SEN-030.n4).
- **Partial states.** A transition from `IGNORED` is not matched with one from `IGNORED/UNTIL_ESCALATING`.
- **Rule plus error outcome.** Typing a rule as a precondition and its error as a postcondition of the same action would be reported as a conflict. FA-012.n1/n2 and FA-037.n3/n4 are therefore quantity plus postcondition.
- **No form for ONLY IF, NOT GUARANTEED, approximate values, payload or anchoring details.** Affected: SEN-005.n1, K084.a.SEN-X02.n1, SEN-030.n15, SEN-026.n10, SEN-023.n5, SEN-026.n6/n9.
- **Synonymous events without a glossary concept.** `periodic_task` (K071.a.SEN-X04.n1) and `scheduled_job` (K071.b.SEN-X05.n2) are spelled from their own sentences and will not match each other.

## Doubts about shared subject/attr

- **`ValidationErrorStatus.value` (fastapi).** Used for FA-035.n4 (default), FA-035.n8 (always) and K160.b.FA-X02.n1 (default). K160.b does not name RequestValidationError; I matched it on the glossary definition, and it could instead be `Client.response_status`.
- **`ComputedScope.value` (fastapi).** FA-008.n1 and K087.a.FA-008.n1 say "the scope of the dependency", which the mapping marks ambiguous. FA-009.n4 is on `DependencyScope.value` with modality default, so the two are not compared.
- **K011.a.FA-X01.n1 (fastapi).** It is on a local subject `dependency_value`, not `DependencyCache.spans_http_requests`, because the sentence does not name the cache. K011.a.FA-X01.n2 does share `called_again_for_later_http_request` with FA-001.n4.
- **Three "calls per request" spellings (fastapi).** Per cache key, per scope list, and yield setups are kept apart.
- **`AutoResolveProjectMinInterval.value` (sentry).** K049.a.SEN-X06.n1 (600 s) was matched on the glossary definition only.
- **`TransitionAfterDays.value` (sentry).** K084.a.SEN-X02.n1 (72 h) was matched on the glossary definition only.
- **`HourlyCountCacheTtl.value` (sentry).** K054.a.SEN-015.n2 was matched on the glossary definition only.
- **Event `ManualUnresolve` for K084.a.SEN-X02 (sentry).** The sentence is passive and names no user or API.
- **`Issue.save_proceeds` (sentry).** Shared by SEN-002.n3 and K004.a.SEN-X01, which says "sub-state" and "main state" (mapped `related`).
- **K114.a.SEN-X07.n1/n2 (sentry).** They carry the condition `case = "base"`, which the sentence does not define.
- **`ResolutionRecord.exists` vs `.created` (sentry).** Kept as two spellings on purpose.

## Judgment calls

- Change statements that repeat a spec family (FA-035, FA-027, FA-008, SEN-005, SEN-015, SEN-030) were typed with the same template as the spec, using the values in their own text. No assertion was adjusted against another statement.
- FA-001.n1 "ONLY once" is `eq 1`, although the statement itself lists at-most-once as an ambiguity.
- MAY/CAN statements use modality `possible` (FA-029.n6, FA-041.n1, K064.b.FA-X03.n1).
- "WHILE default error handling" in K160.b.FA-X02.n1 is modality `default`, not a condition.
- `HTTPException(403)` and `HTTPException(503)` statuses are conditions on `ExitCode.raised_http_exception_status`.
- The EVEN IF clause of K064.a.FA-027.n3 is not typed.
- Sentry states are spelled `STATUS/SUBSTATUS`, with the status completed from the substatus's glossary definition.
- SEN-005.n3 uses `from "*"`.
- SEN-010.n4 is conditional quantities rather than a transition, because no event is named.
- SEN-010.n5 is the only precondition on `UnarchiveOnEvent`, so SEN-014.n8 is a quantity.
- SEN-014.n1 "un-archive" is `ensures IssueStatus ne IGNORED`.
- SEN-015.n10 "a day old" is `lt 1 days`.
- SEN-026.n2 is a precondition plus the 5 s constant.
- SEN-031.n4 is a precondition of `AutoResolve`, although the sentence only says "candidates".
- SEN-032.n2 uses the action `SignalIssueResolved`.
- `MaxNewEscalationAge.value` is asserted only by n1 and n7 of the SEN-015 family.
- Local spellings (no glossary concept):
  - fastapi subjects: `connection`, `response`, `annotated_parameter`, `dependencies_list_item`, `assertion_error_checks`, `python_interpreter`, `dependency_value`, `validation_error_response`.
  - sentry subjects: `pre_save_hook`, `queryset_update_write`, `snooze_builder`, `analytics`.
  - sentry events: `periodic_task`, `scheduled_job`.
  - sentry action: `save_project_option`.

## Files

Under `/home/jeroen/code/protoku/atlas/semantic-modeling-research/experiments/controlled-language/normalized/heldout/`:
- `fastapi/statements_D.jsonl`
- `fastapi/typed_registry.json`
- `fastapi/TYPED_NOTES.md`
- `sentry/statements_D.jsonl`
- `sentry/typed_registry.json`
- `sentry/TYPED_NOTES.md`
- `changes/fastapi/statements_D.jsonl`
- `changes/sentry/statements_D.jsonl`

Generator scripts are in `/tmp/claude-1000/s/129898598010/scratchpad/htyped_fastapi/` (`common.py`, `fa.py`, `sen.py`, `fa_notes.md`, `sen_notes.md`).

---
## agent result: v2:bada76db71f0e0a3e69f317b3de9f66062ce603e2c5c7578f2e067a6be30d542

# Adversarial review of variants A–D: key tables and most damaging reproduced findings

The plain-text variant A mostly survived the attack; B is measurably worse on the same cases, and C/D add nothing I could measure over B. All numbers reproduce from cache with `bash repro/run_all.sh` (re-run twice, exit 0, no new LLM calls). I made 450 LLM calls (budget 500), wrote nothing outside `evaluations/adversarial/`, and did not read `private/`.

Two limits on what this shows:
- **Same-family bias remains.** My 63 cases were written by a model of the same family as the judge.
- **C/D figures are not comparable with B's.** The 22-case C/D subset does not contain the five cases B missed; on that subset B scored 12 and 13 of 13.

## Findings by area and severity

57 findings in `findings.jsonl`: 36 intrinsic to the rules or design, 21 fixable.

| Area | Critical | Major | Minor | Total |
|---|---|---|---|---|
| normalization | 5 | 17 | 9 | 31 |
| glossary | 1 | 1 | 3 | 5 |
| typed | 1 | 3 | 0 | 4 |
| conflict-review | 2 | 3 | 4 | 9 |
| retrieval | 0 | 2 | 0 | 2 |
| evaluation | 1 | 4 | 1 | 6 |

## LLM judge on 63 new hard cases

The set has 34 conflicts and 29 compatible cases, covers all ten classes, and has 8 labels marked debatable. C and D ran on a 22-case subset (13 conflicts, 9 compatible).

| Variant | Trial | Cases | TP | FN | FP | TN | Firm labels only (TP/FN/FP/TN) |
|---|---|---|---|---|---|---|---|
| A | 1 | 63 | 31 | 3 | 0 | 29 | 31/1/0/23 |
| A | 2 | 63 | 31 | 3 | 0 | 29 | 30/2/0/23 |
| B | 1 | 63 | 28 | 6 | 4 | 25 | 26/6/0/23 |
| B | 2 | 63 | 29 | 5 | 4 | 25 | 27/5/0/23 |
| C | 1, 2 | 22 | 13 | 0 | 2 | 7 | 11/0/0/5 |
| D | 1 | 22 | 13 | 0 | 3 | 6 | 11/0/0/5 |
| D | 2 | 22 | 13 | 0 | 4 | 5 | 11/0/0/5 |

- **Trial stability:** verdicts differ between trials in A on 2 of 63 cases, B 1 of 63, D 1 of 22, C 0. The lead reported identical verdicts.
- **Deterministic methods:** lexical, term and retrieval-only checks are at chance or worse (B lexical: 25 of 29 false alarms).
- **Typed check (D):** TP 8, FN 5, FP 3, TN 6; on firm labels 6/5/1/4. The lead claimed 15/32 with no false alarms.

## Retrieval dilution

33 addition-shaped conflict cases, trial 1.

| Variant | Specification | Contradicted unit among candidates | Verdict right |
|---|---|---|---|
| A | own repository (37–40 units) | 31 | 30 |
| A | four repositories pooled (153 units) | 29 | 28 |
| A | own repository + 500 distractors | 29 | 27 |
| B | own repository (201–221 statements) | 33 | 27 |
| B | pooled (837 statements) | 31 | 26 |

The B column counts any statement of the contradicted observation, so it overstates retrieval. Nothing here tests more than about 540 units.

## Random sample of normalized statements

120 statements, seed 20261215, 30 per repository, read against source.

- **Defect rate:** 10 of 120 defective (8.3%, 95% interval 4.6–14.7%); 13 (10.8%) if the three debatable ones count.
- **Cause:** 4 intrinsic to the rules, 6 normalizer errors.
- **Already flagged:** the normalizer itself flagged 9 of the 10, in fields the conflict views do not export.
- **Term mapping (separate count):** 11 of 120 have a mapping issue, 7 of them a negated surface mapped as an alias of the positive term.
- **Hunted defects (reported separately):** 30 concrete findings citing 49 statements, 19 intrinsic and 11 fixable.

## Most damaging reproduced findings

1. **The B/C/D base contradicts itself.** The rules turn doc wording and test titles into `MUST` (26 "voice" statements, 20 as MUST/MUST NOT), and the views drop the marker. Examples:
   - IMM-014.n4 "MUST remove offline assets" beside n1 "IS OBSERVED NOT TO remove".
   - ACT-011.n4 "current month and the following 12 months" beside n2.
   - IMM-019.n4 "fixed 30 days" beside n5.
   - TMP-017.n7 "WHEN a Workflow Task fails, the caller MUST NOT get an error" beside TMP-016.

   The normalizer recorded 37 `conflicts-with` relations inside the base. The lead's typed check, run on the unchanged base, reports 158 hits, 8 of them verdict-deciding.

2. **Voice statements cause false alarms in B, C and D.** I14 and I15 are flagged in all three, both trials; A15 in B and D; T17 in D trial 2. A says compatible on all four. Removing the 26 voice statements from the B base turns I14, I15 and A15 compatible. These labels are debatable.

3. **A voice statement hides a true conflict (case I11).** "Purging the recycle bin also wipes imported photos whose files went missing" contradicts IMM-014. In B the only IMM-014 statement retrieved is n4, which agrees with the wrong claim. B misses it in both trials, with k=30, and without voice statements; A catches it in both trials.

4. **Atomization hides the decisive statement.** B misses I03, I11, P07, T07 and T11 in both trials, and T03 in one. A catches four of these in both trials and T11 in trial 1 only, there citing the wrong observation. The judge sees 52% of the contradicted observation's statements, drawn from 7.1 observations (A: 10 whole ones). With `--param k=30`, 4 of the 6 are recovered.

5. **A's own failures.**
   - P08: a lexically distant paraphrase is not among 10 candidates of a 38-unit specification; missed in both trials.
   - T11: trial 1 says "conflict" citing an unrelated observation, yet scores as a hit; trial 2 says compatible.
   - A12 (both trials) and P12 (trial 1): the contradicting fact is only in the uncertainty text, which A does not carry.

6. **Typed check failures.** It misses boundary and subsumed-context conflicts (A01, A03, A14, I01, T03), because only identical contexts decide. It flags a legitimate error path (P14, firm label). Only 64% of statements carry a typed assertion, and attribute names are free strings.

7. **Glossary erases polarity.** Ten aliases are negations of their own term ("unverified" under `Verified`, "trash disabled" under `TrashEnabled`, "MFA disabled" under `MFAEnabled`), used in 44 statements. "trash" maps to three concepts within one repository.

8. **Decomposition defects.**
   - ACT-030.n3/n4 lost the category-deletion context: "the System MUST NOT delete anything".
   - PB-009.n3 "keyed by the auth record" contradicts n1 "PER (auth record, client IP)".
   - PB-012.n4 and TMP-015.n6 lost a condition.
   - IMM-037.n2: "I found no transition" became "NOT GUARANTEED THAT a transition ... exists".
   - IMM-018.n5 invents a requirement.

9. **Two independent teams disagree on modality.** Of 683 span-matched pairs, 17 differ in modality and 8 in force (for example "owner MUST see isTrashed" against "owner MAY still fetch ... and see"). 54 of 153 observations got a different number of statements.

10. **The lead's evaluation cannot support an A-versus-B comparison as "same content, different form".**
    - 134 of 837 B statements (16%) come from uncertainty/conflicts text that A's view lacks.
    - The headline "55/56 vs 27–28/32" is on different case sets. The lead's own score files give the like-for-like figure on 64 hidden discovery cases: A 31/32, B 27/32, both 0/32 false alarms.
    - Retrieval is barely exercised: the judge sees 32% of a discovery repository and 72% of a held-out one, and the cited unit is at rank 3 or better in 85% of addition cases.
    - 55 of 112 hidden cases are two-branch, and 48 of 112 show the old text of a modified observation.
    - Quote verification discarded 0 of 1,353 findings in the lead's runs and 0 of 260 in mine.

## What survives

- **A's judge:** 31 of 34 hard conflicts with 0 of 29 false alarms, including all 8 multi-hop, 3 long-claim and 17 numeric-boundary cases, and 23 alarming-but-compatible ones.
- **B/C/D on firm labels:** no false alarms.
- **Term mapping:** reproducible across teams; 2 of 563 shared surfaces disagree.
- **Numbers and defaults:** no invented numbers; defaults are typed consistently.
- **Uncertainty text:** B/C/D catch the conflicts that need it (A12, P12).

## Deviations

- `repro/run_detect.py` wraps the lead's unmodified `detect.py` to redirect its cache and case list into the adversarial directory.
- Variations used: `--views-dir` (four view directories) and one run with `--param k=30`.

## Files

All in `/home/jeroen/code/protoku/atlas/semantic-modeling-research/experiments/controlled-language/evaluations/adversarial/`:
- `ADVERSARIAL_REPORT.md`
- `findings.jsonl`
- `sample_inspection.jsonl`
- `repro_output.txt`
- `repro/run_all.sh`
- `cases/cases.jsonl`
- `cases/labels.jsonl`
- `runs/summary.json`