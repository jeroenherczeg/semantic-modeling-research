# Typed assertions for `temporal` (variant D)

Schema: `evaluations/conflicts/TYPED_SCHEMA.md` only. Natural-language text is unchanged; `statements_D.jsonl` = `statements_C.jsonl` + `typed`.
Assertions were authored per distinct statement text (a text-keyed table), so two statements with identical text always get identical assertions and no statement was typed by looking at another one. Registry: `typed_registry.json`.

## Counts

| | statements | with >= 1 assertion | assertions | by kind |
|---|---|---|---|---|
| specification | 214 | 125 | 200 | postcondition 2, precondition 18, quantity 176, transition 4 |
| changes | 171 | 122 | 190 | postcondition 2, precondition 25, quantity 160, transition 3 |
| total | 385 | 247 | 390 | postcondition 4, precondition 43, quantity 336, transition 7 |

Registry: 184 (subject, attr, unit) entries, 4 (entity, event) entries, 9 action spellings; 14 of these entries were first needed for the changes (all others were fixed while typing the specification).
Of the 171 change statements, 61 have a text identical to a specification statement (44 of them typed, identically); 110 have their own text (78 typed).
Assertions of statements that are not explicit/intended carry `status` (11 specification statements: inferred/unclear 6, inferred/observed 3, explicit/observed 1, explicit/unclear 1; no change statement).

## Conventions chosen (all applied uniformly)

- Identifiers are glossary concept ids (`temporal:update:StateSent`, ...), also as symbolic values (states, stages, error types).
- "IF cond, X is refused/fails with error E" = `precondition` on the action requiring the negation of cond (when cond is a single expressible condition) + `quantity` `error` = E on the refusing subject with `when` = cond. A refusal is never a `postcondition`: the method would report it against its own precondition.
- Admission guards and limits: action `temporal:update:Admission`, error on `temporal:update:AdmissionRefusal`. Frontend validation: action and error subject `temporal:api:UpdateWorkflowExecution`. What a waiter gets when the server aborts an Update: subject `temporal:update:Abort` (`error`, `error_retryable`, `error_cause`, `outcome_kind`, `reported_stage`, ...), with the situation in `when`.
- Limits compared with a configured value: boolean condition `reached` on the limit concept, plus `threshold_comparison` (`ge`/`gt`) and `enforced=false when value=0`.
- Defaults: `attr: value`, `modality: default`. Constants: `modality` always. "NOT GUARANTEED"/"CAN"/"MAY": `modality: possible`.
- `error_message` / `failure_message` only where the statement quotes the full message (no `...`, `N`, `<id>`).
- Update state lists are typed as `state in [...]` only when the statement lists states; bare words (accepted, completed, in flight, rejected) become boolean attrs (`already_accepted`, ...), since the glossary marks them ambiguous.

## Deliberately untyped: specification (89 of 214)

| category | count | sids |
|---|---|---|
| Open questions, source notes, unpatterned remarks (no behaviour to type) | 13 | TMP-005.n8, TMP-013.n4, TMP-013.n5, TMP-015.n7, TMP-018.n5, TMP-024.n5, TMP-025.n9, TMP-030.n6, TMP-039.n1, TMP-039.n2, TMP-039.n6, TMP-040.n1, TMP-040.n4 |
| Unresolved `[[...]]` placeholder in the checkable part | 9 | TMP-018.n4, TMP-023.n7, TMP-024.n4, TMP-028.n4, TMP-029.n8, TMP-029.n10, TMP-033.n4, TMP-033.n5, TMP-040.n8 |
| Ordering / sequencing / eventual or two-phase behaviour (no temporal logic in the schema) | 14 | TMP-009.n1, TMP-009.n2, TMP-009.n3, TMP-009.n4, TMP-009.n5, TMP-010.n1, TMP-010.n2, TMP-010.n3, TMP-019.n3, TMP-027.n3, TMP-030.n1, TMP-030.n5, TMP-017.n6, TMP-029.n3 |
| Checkable but not expressible (relation between two quantities, transition without event) | 2 | TMP-008.n5, TMP-027.n2 |
| Definitions / distinctions | 3 | TMP-002.n4, TMP-022.n1, TMP-023.n3 |
| Procedural behaviour without a fixed value, limit or state (log, schedule, load, attach, wait on same Update, ...) | 36 | TMP-003.n4, TMP-003.n5, TMP-004.n3, TMP-005.n4, TMP-005.n5, TMP-006.n3, TMP-012.n3, TMP-013.n1, TMP-014.n1, TMP-014.n5, TMP-020.n2, TMP-021.n1, TMP-022.n3, TMP-022.n8, TMP-024.n2, TMP-025.n4, TMP-028.n1, TMP-028.n3, TMP-028.n6, TMP-029.n1, TMP-029.n5, TMP-029.n6, TMP-029.n7, TMP-029.n9, TMP-031.n4, TMP-031.n11, TMP-032.n3, TMP-033.n1, TMP-033.n2, TMP-034.n2, TMP-037.n4, TMP-038.n1, TMP-038.n4, TMP-038.n5, TMP-039.n3, TMP-039.n5 |
| Locking / concurrency invariants | 4 | TMP-036.n1, TMP-036.n2, TMP-036.n3, TMP-036.n4 |
| Inferred implementation observations judged too doubtful to formalise | 8 | TMP-005.n7, TMP-018.n6, TMP-025.n8, TMP-040.n2, TMP-040.n3, TMP-040.n5, TMP-040.n6, TMP-040.n7 |

## Deliberately untyped: changes (49 of 171)

| category | count | sids |
|---|---|---|
| Text identical to an untyped specification statement (same decision) | 17 | K142.a.TMP-029.n1, K142.a.TMP-029.n3, K142.a.TMP-029.n5, K142.a.TMP-029.n6, K142.a.TMP-029.n7, K142.a.TMP-029.n8, K142.a.TMP-029.n9, K142.a.TMP-029.n10, K157.b.TMP-024.n2, K106.a.TMP-031.n4, K142.b.TMP-031.n6, K148.a.TMP-031.n4, K157.a.TMP-023.n3, K027.a.TMP-023.n3, K039.a.TMP-027.n2, K039.a.TMP-027.n3, K125.b.TMP-002.n5 |
| Checkable but not expressible (relation between two quantities) | 2 | K082.b.TMP-X16.n1, K088.b.TMP-X06.n1 |
| Unresolved `[[...]]` placeholder | 4 | K082.b.TMP-X16.n2, K088.b.TMP-X06.n2, K165.a.TMP-021.n6, K023.a.TMP-021.n6 |
| Unpatterned remark | 2 | K165.a.TMP-021.n1, K023.a.TMP-021.n1 |
| Ordering / sequencing | 6 | K085.a.TMP-X03.n2, K039.b.TMP-N03.n1, K015.a.TMP-030.n1, K015.a.TMP-030.n5, K077.a.TMP-030.n1, K077.a.TMP-030.n5 |
| Logging / metrics | 3 | K059.a.TMP-X12.n1, K129.a.TMP-N55.n1, K141.a.TMP-N54.n1 |
| Procedural behaviour without a fixed value, limit or state, or too vague | 15 | K125.b.TMP-037.n2, K125.b.TMP-034.n4, K165.b.TMP-X14.n2, K106.a.TMP-031.n7, K148.a.TMP-031.n7, K027.b.TMP-N01.n2, K062.a.TMP-N02.n1, K077.b.TMP-X05.n2, K015.b.TMP-X13.n2, K125.a.TMP-015.n5, K052.a.TMP-X02.n3, K023.b.TMP-X07.n1, K074.a.TMP-N53.n2, K113.b.TMP-011.n1, K156.a.TMP-X04.n3 |

## Where the schema could not express a checkable property

- **Comparison between two quantities / arithmetic.** A condition only compares with a literal. TMP-023.n1, TMP-024.n1, TMP-025.n1 (count or size `>=` configured limit), TMP-026.n1 (`>= ceil(limit * threshold)`), TMP-027.n2 (sequencing id = started event id - 1), K082.b.TMP-X16.n1 and K088.b.TMP-X06.n1 (one timeout shorter than another), K041.a.TMP-N51.n1 and n3 (strictly greater; "eleventh Update admitted at limit 10"), K062.b.TMP-025.n1 (what is counted: "distinct Update IDs ever admitted" versus "in-registry + completed"). Workaround used: boolean `reached` + symbolic `threshold_comparison`; the counted quantity itself is not typed, and K041.a.TMP-N51.n3 only carries the default value it states.
- **Derived numbers.** K079.a.TMP-X01.n1 / K147.a.TMP-X09.n1 state a fraction and an onset count (1500 / 1800); the relation onset = limit * fraction cannot be stated, so they are two independent quantities.
- **Transition without a named event ("never from A to B", "never changes").** TMP-008.n5 (untyped), TMP-018.n2 and n3 (typed as `terminal=true` on the state concept instead of a transition).
- **Ordering and temporal properties.** TMP-009.n1-n5, TMP-010.n1-n3, TMP-027.n3, TMP-030.n1, TMP-030.n5, TMP-019.n3, K085.a.TMP-X03.n2, K039.b.TMP-N03.n1, and the same texts in K015.a / K077.a (TMP-030.n1, n5). TMP-027.n1 and K039.a.TMP-027.n1 are reduced to a symbolic `order_key`.
- **Disjunction.** `when`/`requires` are conjunctions. TMP-021.n2 and TMP-023.n1 ("UNLESS a OR b") are typed with both exceptions negated in `when`; TMP-026.n3 ("IF a OR b") as two assertions; TMP-030.n4 (conjunctive guard, its negation is a disjunction) has no precondition, only the error quantity; TMP-031.n3 works because the negation of "a or b or c missing" is a conjunction.
- **Non-guarantees.** TMP-003.n1, TMP-020.n1, TMP-027.n4: `modality: possible` with value false is the nearest form ("a case exists where it does not hold").
- **Absence of a mechanism / dependencies.** K113.b.TMP-011.n3 (no soft timeout), K125.b.TMP-037.n3 and n4 (event must not exist / never written), K125.b.TMP-034.n5: expressible only as a boolean `exists`/`written`; statements that rely on the mechanism do not become comparable.
- **Percent versus fraction.** `percent` has no conversion to a dimensionless fraction; K147.a.TMP-X09.n1 ("90 percent") is written as 0.9 without unit, the spelling the same attribute has in TMP-026.n2.
- **BY CASE statements** (TMP-016.n1, TMP-034.n1, TMP-035.n3) need several assertions with different `when` under one sid; cases whose effect is procedural (buffering and event writing in TMP-035.n3) are only partly covered.

## Unsure whether two statements share subject/attr

- TMP-011.n4 (and K082.a / K113.a / K088.a TMP-011.n4): `history.longPollExpirationInterval` typed as `temporal:api:ServerSoftTimeout`.`value`, following the term mapping (alias) and TMP-011.n3; the statement itself only names the config key.
- TMP-003.n1 (`durable`), TMP-012.n2 ("not persisted"), TMP-037.n3, K125.a.TMP-015.n4, K074.a.TMP-N53.n3 ("must reach the worker even if the history host restarts"): all put on `Update`.`durable`. K074.a.TMP-N53.n2 ("retain an admitted Update") left untyped as too vague to equate with durability.
- TMP-013/014/015/016/034 abort results, K028.a.TMP-X11.n1/n2 ("the waiting call MUST fail ...") and K102.a.TMP-X10.n3: subject `temporal:update:Abort`, although X11 and X10 do not use the word abort (glossary: Abort = "what waiters receive depends on reason x state").
- K028.a.TMP-X11: "run timeout fires" typed as `Workflow`.`close_cause = run_timeout`, not as `close_kind = ClosedWithoutNewRun` (the glossary lists "times out" there, but the statement does not say that no new run follows). It is therefore not provably the same situation as TMP-014.n2.
- TMP-021.n2 (`rejected_by_server`) versus K023.b.TMP-X07.n2 ("caller MUST receive a failure saying the Update was not processed"; "worker that has no support for Updates completes a Workflow Task that carried the Update"): typed as the same attr via the glossary definition of UnprocessedUpdateRejection; the `when` omits the state Sent because the statement does not name it.
- K165.b.TMP-X14.n1 ("MUST NOT end the Sent Update"): typed as `rejected_by_server=false` and `aborted=false`.
- TMP-025.n3 (`counts_rejected_updates`) versus K062.b.TMP-025.n3 ("EACH admitted Update MUST count, EVEN IF ... rejected") and K062.a.TMP-N02.n2 ("turn down any number ... without being refused"): same attr on `MaxTotalUpdates` by glossary definition; N02.n2 does not name the limit.
- TMP-026.n2 versus K079.a.TMP-X01.n1 / K147.a.TMP-X09.n1: "three quarters / 90 percent of the Update allowance" typed as `SuggestContinueAsNewThreshold`.`value` (default); "Update allowance" is an unmapped term.
- TMP-034.n1 (`state_after_registry_construction`) versus K125.b.TMP-034.n6 ("MUST NEVER load an Update in state Admitted"): same attr, `ne StateAdmitted`, without the registry-construction `when`.
- TMP-018.n2/n3 (`StateAborted`.`terminal = true`) versus K156.a.TMP-X04.n1 ("MUST NOT be final"): same attr.
- TMP-019.n1/n2, K102.a.TMP-X10.n1/n2, K052.a.TMP-X02.n1/n2: one attr `Workflow`.`completion_blocked_by_in_flight_updates`; the X statements speak of accepted-but-unanswered Updates only (kept in `when`).
- TMP-001.n1 / K053.a.TMP-N52.n1 / K129.a.TMP-N55.n2: "no trace in history", "record in history as ... event", "MUST NOT write anything to the history for the Update" all on `WorkerRejection`.`recorded_in_history` (plus the specific event attrs).
- TMP-011.n2 (`ServerSoftTimeout`.`on_expiry_*`) versus K148.b.TMP-X08.n1 (`UpdateWorkflowExecution`.`reported_stage`) and K113.b.TMP-011.n4 (`Server`.`returns_empty_success_with_reached_stage`): kept as different subject/attr because the statements name different subjects; they are therefore not comparable symbolically.
- TMP-001.n2, TMP-037.n2, K125.a.TMP-015.n3, K125.b.TMP-037.n4: one attr `UpdateAdmittedEvent`.`written` with a `trigger` condition so that different occasions are disjoint.
- TMP-030.n3 versus K077.b.TMP-X05.n1 / K015.b.TMP-X13.n1: same action and `WorkflowTaskAttempt`.`value`; the X statements add running/unpaused to `when`.

## Judgment calls

33 in total: the 15 subject/attr decisions listed above and 18 further ones:

- refusal = precondition(negated condition) + error quantity, never postcondition
- limits as boolean `reached` + `threshold_comparison`
- TMP-030.n3: constant `FailUpdateWorkflowTaskAttemptCount = 3` typed from the apposition "(constant ...)"; in K015.a/K077.a TMP-030.n3 ("> 3, i.e. from the fourth attempt on") the constant is not typed because its value is not clear from the text
- K077.b.TMP-X05.n1 / K015.b.TMP-X13.n1: "on the third/fifth attempt ... turn away" typed as `requires attempt ne N` and error `when attempt eq N` (no threshold inferred)
- K041.a.TMP-N51.n3: only the default 10 typed
- K027.b.TMP-N01.n3/n4: upper bound typed as `MaxInFlightUpdates`.`value le 10` (always)
- TMP-031.n6: `StageAdmitted`.`requestable_as_wait_stage=false` from "not supported"; K106.a/K148.a TMP-031.n7 ("call returns as soon as admitted") left untyped
- TMP-021.n4 and TMP-035.n2: concept used as action (`UnprocessedUpdateRejection`, `CompletionCallback`)
- TMP-022.n2: transition with `from: not_in_registry` (no glossary state)
- TMP-012: client SHOULD statements typed as plain boolean quantities (SHOULD strength is lost)
- TMP-015.n4 versus n6: `ErrWorkflowClosing` not equated with ResourceExhausted
- TMP-017.n7: bare "Workflow Task fails" typed with the ambiguous concept `WorkflowTaskFailure` as `failure_kind`
- TMP-005.n6: "EXACTLY one pair" typed as a count on `WorkflowHistory`
- TMP-023.n6 (inferred): Registry holds Aborted Updates typed on `StateAborted`.`kept_in_registry`
- TMP-016.n1 first case: only `error_retryable=true` typed ("registry-cleared error" not resolved to an error type)
- K102.a.TMP-X10.n1 "CAN finish": `modality: possible`
- K074.a.TMP-N53.n1 "MAY ... poll later": `possible` on `polls_with_poll_workflow_execution_update`
- full-message rule for `error_message`
