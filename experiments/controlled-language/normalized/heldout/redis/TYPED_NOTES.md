# Typed assertions (variant D): redis

Schema: `evaluations/conflicts/TYPED_SCHEMA.md` (frozen). Text, terms and all other fields of every line are unchanged; only `typed` is added.
Each statement was typed from its own text. A change line whose text is byte-identical to a specification line receives the same assertions (only `status` follows its own epistemic/intent).

## Counts

| | statements | typed | assertions | quantity | precondition | postcondition | transition |
|---|---|---|---|---|---|---|---|
| specification | 91 | 71 | 92 | 66 | 3 | 21 | 2 |
| changes | 39 | 36 | 44 | 35 | 0 | 9 | 0 |

`status` is carried on every assertion of a statement that is not explicit/intended.

## Untyped statements

Specification (20):

| category | count | sids |
|---|---|---|
| general summary / mechanism description | 6 | RED-001.n3, RED-002.n1, RED-003.n1, RED-015.n2, RED-017.n2, RED-024.n1 |
| timed scenario, timing or ordering ("one second later UNTIL", "AFTER", "at the instant") | 5 | RED-001.n4, RED-001.n5, RED-025.n7, RED-035.n2, RED-035.n3 |
| UNKNOWN questions | 3 | RED-002.n8, RED-025.n8, RED-035.n7 |
| "NOT GUARANTEED THAT" | 2 | RED-015.n6, RED-021.n7 |
| code-level condition / procedural | 2 | RED-017.n4, RED-031.n2 |
| arithmetic ("increase by the number of keys") | 1 | RED-025.n6 |
| hedged text (`[[...]]`) carries the checkable part | 1 | RED-035.n8 |

Changes (3): hedged 1 (K016.a.RED-X05.n2); "NOT GUARANTEED" 1 (K012.a.RED-021.n7); summary 1 (K034.a.RED-024.n1).

## Schema gaps

- No microsecond unit: RED-021.n2 and K012.a.RED-021.n2 state "2 x 1000 us" / "4 x 1000 us". An unknown unit would be its own dimension, so the fast-cycle duration is written as `1 ms` and the interval as `2 ms` / `4 ms`. This is a unit conversion of the stated figures. The multiple is also kept in the dimension `fast_cycle_durations`.
- No relation between quantities or symbolic bounds: RED-012.n1 (`> LLONG_MAX/1000` and the overflow case are not typed; only `<= 0` is), RED-021.n3 (time limit = fast-cycle duration, written as a symbol), RED-021.n4 (the formula is reduced to its two weights 0.05 and 0.95), RED-025.n6.
- No disjunction in `when`: RED-003.n2 (two assertions), RED-021.n1 ("UNLESS A OR B" becomes `when [not A, not B]` with boolean conditions), RED-029.n2 (one assertion per case).
- No ordering / temporal operators: RED-029.n3 (only "deletes the key" is typed, not "AFTER the value has been returned"), RED-025.n7, RED-001.n5, RED-015.n4 ("UNTIL the master's DEL arrives" is a boolean `when` condition).
- `postcondition` has no `modality`; MAY in K012.b.RED-X03.n1 is a `quantity` with `modality: possible`.
- "EVEN IF" (RED-031.n1) and "regardless of the value of ..." (K034.b.RED-X08.n1 / n2) can only be expressed by leaving the condition out of `when`.
- Three comparison sites for "expired" (RED-002) need three attrs on Key with a `when` on `now_minus_expire_time`; the schema has no comparison between two subjects.

## Conventions (see `typed_registry.json`)

- Settings and flags have no owning entity in the glossary, so the subject is the setting concept and the attr is `value` (LazyfreeLazyExpire, LazyexpireNestedArbitraryKeys, ActiveExpireEffort) or `set` / `active` for flags and states (AllowAccessExpired, StateLoading, StateClientsPaused, StateNestedExecution).
- Server role is `(server, role)` = master | replica; the glossary has no concept for the server.
- Commands: subject and action = the command concept; attrs `expire_argument`, `expire_option`, `result` (accepted | rejected), `error`, `reply`, `propagated_as` (del, unlink, pexpireat, set_pxat, persist, verbatim, nothing).
- Time relative to the expire time is `(Key, now_minus_expire_time)` in ms (0 = exactly at the boundary).
- Subjects without a glossary concept are plain snake-case: `server`, `restore`, `ttl_setting_command`, `pttl_command`, `command`, action `replicated_write`.

## Doubts about shared subject / attr

- K158.a.RED-X02.n1 ("a lookup of a key whose expiry time has already passed MUST report the key as missing" while loading) reuses (Key, lookup_treats_as_expired) and (StateLoading, active). "Report as missing" is equated with the lookup treating the key as expired, on the glossary definitions of the logically expired and loading states. Its `when` also holds `now_minus_expire_time > 0`, which RED-003.n2 does not have. "Loading the dataset at startup" is taken as the glossary loading state.
- K050.a.RED-X04.n1, K012.b.RED-X03.n1 and K012.a.RED-021.n2 share (FastExpireCycle, interval_since_previous_fast_cycle_start, ms) with RED-021.n2. "The effort is the default effort" is the same `when` condition as "at default effort". RED-021.n8 ("1x duration") uses the same attr only in the `fast_cycle_durations` dimension.
- K163.a.RED-X01 and K029.a.RED-X06 use (SetWithExpire, expire_argument) from RED-012.n1 and add (SetWithExpire, expire_option) = ex / px. Their `when` is `= 0` plus the option, where the specification has `<= 0`.
- K029.b.RED-X07 (PEXPIRE key 0 on an existing key) uses action ExpireFamily with `when [role master, command pexpire, expire_argument 0, key exists]`. RED-009 uses `resulting_time_in_future = false`. The two are not unified because the change text does not say that. PTTL is a new subject `pttl_command`, not the glossary TTL command.
- K034.b.RED-X08 names SCAN, not the flag "touches arbitrary keys"; its `when` uses `(command, name) = scan` and the nested-execution state.
- K151.a.RED-014.n7 reuses (Getex, propagated_as) with value `verbatim`, the same symbol as in RED-029.n1 (`ne verbatim`) and RED-014.n6.
- (Key, deleted) serves as the effect of a command (postconditions), as a fact under pause (RED-025.n3) and for replicated writes (RED-017.n3). (Key, logically_expired) and (Key, lookup_treats_as_expired) are separate attrs, although the glossary notes that "logically expired" has two readings.
- (ExpiredKeyDeletion, propagated_as) (RED-034) and (ExpireFamily, propagated_as) (RED-009, RED-014) are different subjects on purpose: deletion due to expiry versus the propagation of a command.

## Judgment calls

- RED-012.n1 is typed twice per command (SET with expire, SETEX/PSETEX, GETEX): a precondition `expire_argument > 0` and a postcondition `rejected` when `<= 0`. The precondition is the contrapositive of the stated rejection.
- RED-002.n2 ("expired ONLY IF now > when") is typed only in its stated direction: not expired when `now - when <= 0`. RED-002.n3 states both directions and has two assertions.
- RED-002.n5 / n6 ("deletable by the active cycle", "EXPIREAT ... deletes the key" at now == when) reuse the `*_treats_as_expired` attrs of n3 / n4.
- RED-009.n6 "UNLESS lazyfree-lazy-expire is enabled" is `when value = no`.
- RED-001.n2 and RED-025.n5 are transitions of Key from `logically_expired` to `deleted` on event `access`; replica and pause exceptions are stated by other units as quantities.
- RED-024.n3 / n4 "delete/propagate" is split into two attrs on LazyExpire (`deletes_encountered_expired_keys`, `propagates_deletion`).
- RED-014.n2: EXPIRE / PEXPIRE / EXPIREAT is typed on the ExpireFamily concept; RESTORE has no concept.
- RED-014.n1 in the change variant: "UNLESS the TTL-setting command is GETEX" is `when command != getex`.
- RED-015.n4: the "(DBSIZE = 1)" example value is not typed.
- RED-021.n6 "CAN overrun" is `modality: possible`.
