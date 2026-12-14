from _dsl import *

# ---- one event string per API / message / internal event
UWE = "call:UpdateWorkflowExecution"
POLL = "call:PollWorkflowExecutionUpdate"
RWTC = "call:RespondWorkflowTaskCompleted"
RWTF = "call:RespondWorkflowTaskFailed"
ACC = "msg:Acceptance"
REJ = "msg:Rejection"
RESP = "msg:Response"
REQ = "msg:UpdateRequest"
ABORT = "event:update_abort"
CLEAR = "event:registry_cleared"
CLOSED = "event:workflow_closed"
ADMITTED = "event:update_admitted"
COMMIT = "event:persistence_commit"
ROLLBACK = "event:persistence_rollback"
BUILD = "event:registry_constructed"
SOFT = "time:server_soft_timeout"

PRE_SEEN = "update.state in ['Created', 'ProvisionallyAdmitted', 'Admitted']"
PRE_ACC = "update.state in ['Created', 'ProvisionallyAdmitted', 'Admitted', 'Sent']"
NOOP = "update.state in ['Completed', 'ProvisionallyAborted', 'Aborted']"
INFLIGHT = "registry.inflight_count"
DONE = "registry.completed_count"
MAXIF = "config.history.maxInFlightUpdates"
MAXPAY = "config.history.maxInFlightUpdatePayloads"
MAXTOT = "config.history.maxTotalUpdates"
THR = "config.history.maxTotalUpdates.suggestContinueAsNewThreshold"
BADMSG = set_("wft.failure_cause", "'BAD_UPDATE_WORKFLOW_EXECUTION_MESSAGE'")
WF_DONE_FAILURE = respond(
    body={"channel": "outcome.failure", "failure_type": "AcceptedUpdateCompletedWorkflow", "non_retryable": True,
          "source": "Server"},
    message="Workflow Update failed because the Workflow completed before the Update completed.",
    note="delivered on the completed future only, as an outcome, not as an error")

# ================================================================= TMP-001
rule("TMP-001.1", on=UWE, then=[emit("history:WorkflowExecutionUpdateAdmitted", neg=True)],
     label="No Update Admitted/Received event on receipt")
rule("TMP-001.2", on=REJ, then=[emit("history:WorkflowExecutionUpdateRejected", neg=True),
                                emit("history:any_update_event", neg=True)],
     label="A rejected Update leaves no Update event in history")
rule("TMP-001.3", on=REJ, if_="wft.kind == 'speculative'",
     then=[delete("workflow_task:speculative", note="discarded"), emit("history:WorkflowTask_events", neg=True)],
     label="Speculative WFT that carried a rejected Update is discarded")
cons("TMP-001.4", "invariant", holds="command.produces_history_event == true",
     note="consequences: the request is shipped as a protocol Message, not an event; a rejection cannot be a "
          "Command; the delivery Workflow Task must not be persisted in mutable state",
     label="Every Command must produce an event")
rule("TMP-001.5", on=ADMITTED, then=[emit(REQ, to="worker"), emit("history:update_request_event", neg=True)],
     label="Request shipped as protocol Message, not as event")

# ================================================================= TMP-002
cons("TMP-002.1", "invariant", holds="update.request.location == 'memory'", if_=PRE_ACC,
     label="Request payload only in server memory until accepted")
rule("TMP-002.2", on=ACC, if_="update.request != null",
     then=[emit("history:WorkflowExecutionUpdateAccepted"),
           set_("update.request.location", "'history:WorkflowExecutionUpdateAccepted'")],
     label="Request first persisted inside the Accepted event")
rule("TMP-002.3", on=ACC, if_=["update.request == null", "history.has_update_admitted_event == true"],
     then=[emit("history:WorkflowExecutionUpdateAccepted"), set_("accepted_event.request", "null")],
     note="e.g. after reset the WorkflowExecutionUpdateAdmitted event already holds the request",
     label="Accepted event written without request payload")
rule("TMP-002.4", on=RESP,
     then=[emit("history:WorkflowExecutionUpdateCompleted"), set_("completed_event.outcome", "update.outcome")],
     label="Outcome stored in the Completed event")
term("TMP-002.5", "update.outcome.kind", "state", "enum", values=["success", "failure"],
     gloss="A failure outcome is distinct from a rejection.")
cons("TMP-002.6", "invariant", holds="update.outcome.kind == 'failure' implies update.rejected == false",
     label="Failure outcome is not a rejection")

# ================================================================= TMP-003
cons("TMP-003.1", "invariant", holds="update_registry.storage == 'memory'", label="Update Registry is memory-only")
cons("TMP-003.2", "invariant", mod="not_guaranteed", holds="update.durable == true", if_=PRE_ACC,
     label="No durability before acceptance")
rule("TMP-003.3", on=CLEAR, if_=PRE_ACC, then=[delete("update", note="lost")],
     label="Admitted Updates are lost when the registry is cleared/lost")
rule("TMP-003.4", on=CLEAR, if_=[PRE_ACC, "caller.retried == false"],
     then=[create("workflow_task", neg=True), emit("history:any_update_event", neg=True)],
     label="Lost Update without retry: no WFT, no Update events")
rule("TMP-003.5", on=UWE, actor="caller or internal retry", if_="update.in_registry == false",
     then=[create("update", note="retry recreates the Update")], label="Retry recreates a lost Update")
for i, ev in enumerate(["event:workflow_context_cleared", "event:cache_eviction", "event:shard_movement"]):
    rule(f"TMP-003.c{i+1}", on=ev, then=[emit(CLEAR)], obs=["TMP-003", "TMP-013"],
         note="operational dependency: history workflow cache size" if "cache" in ev else None)

# ================================================================= TMP-004
cons("TMP-004.1", "idempotency", guarantee="not_deduplicated", on=UWE, key=["req.update_id"],
     if_="update.rejected == true", scope="rejected Updates", rel=[rel("contrasts", "TMP-005.1")],
     label="Rejected Updates are not deduplicated by Update ID")
cons("TMP-004.2", "absence", of="effect", on=REJ, effect=create("stored_rejection"),
     label="Rejections are not stored anywhere")
rule("TMP-004.3", on=UWE, mod="may", if_=["update.previously_rejected == true"],
     then=[emit(REQ, to="worker")], label="Repeat after rejection can be shipped to the worker again")
rule("TMP-004.4", on=POLL, if_="update.rejected == true",
     then=[respond(error="NotFound"), respond(body="rejection failure", neg=True)],
     label="Poll for a rejected Update returns NotFound")

# ================================================================= TMP-005
cons("TMP-005.1", "idempotency", guarantee="deduplicated", on=UWE, key=["req.update_id"],
     scope="workflow run (registry + mutable state UpdateInfo)", if_="update.in_flight == true",
     label="Dedup by Update ID within a run")
rule("TMP-005.2", on=UWE, if_=["update.exists == true", "update.in_flight == true"],
     then=[create("update", neg=True), create("workflow_task", neg=True),
           respond(body="update.outcome", note="both callers wait on the same Update and get the same outcome")],
     label="Second request with same Update ID while in flight")
cons("TMP-005.3", "invariant",
     holds="count(history.UpdateAccepted, update_id) == 1 and count(history.UpdateCompleted, update_id) == 1",
     if_="update.completed == true", label="Exactly one Accepted/Completed pair in history")
rule("TMP-005.4", on="call:Admit", if_="update.state != 'Created'", then=[none()],
     label="Admit() is a no-op unless state is Created")
cons("TMP-005.5", "absence", of="guard", on=UWE, expr="req.payload == update.request.payload", intent="unclear",
     label="Second request's payload is not compared to the first")

# ================================================================= TMP-006
rule("TMP-006.1", on=UWE, if_="update.state == 'Completed'", not_required=["workflow.running == true"],
     then=[respond(body="update.outcome", note="loaded from the UpdateCompleted history event via mutable state"),
           create("workflow_task", neg=True)],
     label="Repeat after completion returns the stored outcome")
cons("TMP-006.2", "invariant", holds="api.semantics == 'get-or-create'", scope=UWE)
cons("TMP-006.3", "invariant", holds="api.semantics == 'get'", scope=POLL)

# ================================================================= TMP-007 (also rows 1-2 of TMP-030 order)
rule("TMP-007.1", on=UWE, group="tmp.admission", seq=2, obs=["TMP-007", "TMP-030"],
     if_=["workflow.running == false", "update.exists == false"],
     then=[respond(error="NotFound", message="workflow execution already completed")],
     label="Closed workflow and unknown Update ID")
rule("TMP-007.2", on=UWE, group="tmp.admission", seq=1, obs=["TMP-007", "TMP-030"], intent="observed",
     if_=["req.first_execution_run_id != null", "req.first_execution_run_id != workflow.first_run_id"],
     then=[respond(error="NotFound", message="workflow execution not found")],
     label="FirstExecutionRunId mismatch")

# ================================================================= TMP-008
term("TMP-008.state", "update.state", "state", "enum",
     values=["Created", "ProvisionallyAdmitted", "Admitted", "Sent", "ProvisionallyAccepted", "Accepted",
             "ProvisionallyCompleted", "ProvisionallyCompletedAfterAccepted", "Completed", "ProvisionallyAborted",
             "Aborted"],
     initial="Created", terminal=["Completed", "Aborted"],
     obs=["TMP-008", "TMP-009", "TMP-010", "TMP-013", "TMP-014", "TMP-015", "TMP-016", "TMP-018"])
rule("TMP-008.1", on=ACC, if_="update.state in ['Sent', 'Admitted']",
     then=[set_("update.state", "'ProvisionallyAccepted'")],
     note="Admitted is tolerated because the Registry may have been cleared and recreated (by a retry) after the "
          "Update was sent", label="Acceptance legal in Sent or Admitted")
rule("TMP-008.2", on=ACC, if_="update.state not in ['Sent', 'Admitted']",
     then=[respond(error="InvalidArgument", message="invalid state transition attempted"),
           emit("history:WorkflowTaskFailed"), BADMSG], label="Acceptance in any other state")
rule("TMP-008.3", on=REJ, if_="update.state not in ['Sent', 'Admitted']",
     then=[respond(error="InvalidArgument", message="invalid state transition attempted"),
           emit("history:WorkflowTaskFailed"), BADMSG], label="Rejection legal only in Sent or Admitted")
rule("TMP-008.4", on=RESP, if_="update.state in ['ProvisionallyAccepted', 'Accepted']",
     then=[set_("update.state", "'ProvisionallyCompleted'")], label="Response legal in (Provisionally)Accepted")
rule("TMP-008.5", on=RESP, if_="update.state not in ['ProvisionallyAccepted', 'Accepted']",
     then=[respond(error="InvalidArgument", message="invalid state transition attempted"),
           emit("history:WorkflowTaskFailed"), BADMSG], label="Response in any other state")
cons("TMP-008.6", "absence", of="transition", target="update.state", from_="Sent", to="Admitted",
     label="Once Sent, never back to Admitted")

# ================================================================= TMP-009
rule("TMP-009.1", on=COMMIT, if_="update.state == 'ProvisionallyAccepted'",
     then=[set_("update.state", "'Accepted'"), emit("event:accepted_future_resolved")])
rule("TMP-009.2", on=COMMIT, if_=["update.state == 'ProvisionallyCompleted'", "update.accepted_same_wft == false"],
     then=[set_("update.state", "'Completed'"), emit("event:outcome_future_resolved")])
rule("TMP-009.3", on=COMMIT, if_=["update.state == 'ProvisionallyAborted'", "update.accepted_same_wft == false"],
     then=[set_("update.state", "'Aborted'")])
rule("TMP-009.4", on=ROLLBACK,
     if_="update.state in ['ProvisionallyAccepted', 'ProvisionallyCompleted', 'ProvisionallyAborted']",
     then=[set_("update.state", "update.state_before_provisional")], label="Rollback restores the previous state")
cons("TMP-009.5", "invariant", holds="waiter.unblocked implies persistence.committed",
     label="Waiters are unblocked only after durable commit")
cons("TMP-009.6", "ordering", seq=["event:persistence_commit", "effects_applied"], strict=True,
     note="effects must be applied immediately after a successful persistence write")

# ================================================================= TMP-010
rule("TMP-010.1", on=COMMIT, if_=["update.state == 'ProvisionallyCompleted'", "update.accepted_same_wft == true"],
     then=[emit("event:outcome_future_resolved"), set_("update.state", "'ProvisionallyCompletedAfterAccepted'")])
rule("TMP-010.2", on=COMMIT, if_=["update.state == 'ProvisionallyAborted'", "update.accepted_same_wft == true"],
     then=[emit("event:outcome_future_resolved"), set_("update.state", "'ProvisionallyCompletedAfterAccepted'")],
     note="accepted and aborted in the same Workflow Task because the Workflow closed")
rule("TMP-010.3", on=COMMIT, if_="update.state == 'ProvisionallyCompletedAfterAccepted'",
     then=[emit("event:accepted_future_resolved"), set_("update.state", "if(update.aborted, 'Aborted', 'Completed')")])
cons("TMP-010.4", "ordering", key="update.state", strict=True,
     seq=["Sent", "ProvisionallyAccepted", "ProvisionallyCompleted", "ProvisionallyCompletedAfterAccepted",
          "Completed"], if_="update.accepted_same_wft == true", label="Accept+complete in one WFT skips Accepted")
cons("TMP-010.5", "ordering", key="update.state", strict=True,
     seq=["Sent", "ProvisionallyAccepted", "ProvisionallyAborted", "ProvisionallyCompletedAfterAccepted", "Aborted"],
     if_=["update.accepted_same_wft == true", "workflow.running == false"])
cons("TMP-010.6", "ordering", seq=["event:outcome_future_resolved", "event:accepted_future_resolved"], strict=True,
     if_="update.accepted_same_wft == true", label="Outcome future is resolved before accepted future")
rule("TMP-010.7", on=UWE, if_=["req.wait_stage == 'ACCEPTED'", "update.accepted_same_wft == true"],
     then=[respond(body={"stage": "COMPLETED", "outcome": "update.outcome"})],
     label="Waiter for ACCEPTED receives COMPLETED with outcome")

# ================================================================= TMP-011
term("TMP-011.soft", "config.history.longPollExpirationInterval", "config", "duration", unit="s", default=20,
     scope="per namespace", obs=["TMP-011", "TMP-032"])
term("TMP-011.stage", "req.wait_stage", "input", "enum", values=["UNSPECIFIED", "ADMITTED", "ACCEPTED", "COMPLETED"],
     obs=["TMP-011", "TMP-031", "TMP-032"])
defn("TMP-011.reached", "update.reached_stage", "if(update.accepted, 'ACCEPTED', 'ADMITTED')",
     if_="update.completed == false")
rule("TMP-011.1", on="time:caller_context_deadline",
     if_=["wait.stage_reached == false", "timer.first == 'caller_context'"],
     then=[respond(error="DeadlineExceeded", note="the caller's context error")])
rule("TMP-011.2", on="event:caller_context_cancelled",
     if_=["wait.stage_reached == false", "timer.first == 'caller_context'"], then=[respond(error="Canceled")])
rule("TMP-011.3", on=SOFT,
     if_=["wait.stage_reached == false", "timer.first == 'server_soft_timeout'",
          "wait.elapsed >= config.history.longPollExpirationInterval"],
     then=[respond(status="OK", body={"outcome": "empty", "stage": "update.reached_stage"})],
     label="Soft timeout: success with the most advanced stage reached")
cons("TMP-011.4", "invariant", mod="not_guaranteed", holds="resp.stage == req.wait_stage", if_="resp.error == null",
     label="A success response does not mean the requested stage was reached")

# ================================================================= TMP-012
rule("TMP-012.1", on="event:soft_timeout_response", actor="client", mod="should", if_="resp.stage == 'ADMITTED'",
     then=[emit(UWE, note="retry")], rel=[rel("depends_on", "TMP-003.2")],
     note="at ADMITTED the Update was not persisted and might be lost")
rule("TMP-012.2", on="event:soft_timeout_response", actor="client", mod="should", if_="resp.stage == 'ACCEPTED'",
     then=[emit(UWE, neg=True), emit(POLL)], label="After ACCEPTED: do not retry, poll")
rule("TMP-012.3", on="event:error_response", actor="client", mod="should", if_="resp.error == 'Unavailable'",
     then=[emit(UWE, note="retry, as for ADMITTED")], obs=["TMP-012", "TMP-013"])

# ================================================================= TMP-013  (abort matrix: RegistryCleared)
term("TMP-013.reason", "abort.reason", "state", "enum",
     values=["RegistryCleared", "WorkflowCompleted", "WorkflowContinuing", "WorkflowTaskFailed"],
     obs=["TMP-013", "TMP-014", "TMP-015", "TMP-016", "TMP-018"])
rule("TMP-013.1", on=CLEAR, if_="update.state not in ['Completed', 'Aborted']",
     then=[set_("abort.reason", "'RegistryCleared'"), emit(ABORT),
           set_("update.futures.error", "'registryClearedErr'")], obs=["TMP-013", "TMP-033"],
     label="Registry clear fails every non-terminal Update's futures")
rule("TMP-013.2", on=ABORT, group="tmp.abort_matrix", if_=["abort.reason == 'RegistryCleared'", PRE_ACC],
     then=[respond(error="Unavailable", message="workflow update was aborted", retryable=True)])
rule("TMP-013.3", on=ABORT, group="tmp.abort_matrix",
     if_=["abort.reason == 'RegistryCleared'",
          "update.state in ['Accepted', 'ProvisionallyCompleted', 'ProvisionallyCompletedAfterAccepted']"],
     then=[respond(body={"stage": "ACCEPTED"}), respond(error="any", neg=True)],
     note="'already accepted' is read as accepted future resolved; ProvisionallyAccepted is left unassigned")
rule("TMP-013.5", on="event:shard_close", then=[emit(CLEAR)])
rule("TMP-013.6", on="event:error_response", mod="should",
     actor="history handler | history client in frontend | SDK | user client", if_="resp.error == 'Unavailable'",
     then=[emit(UWE, note="retry recreates the Update in the Registry")], rel=[rel("see", "TMP-039")])
sides("TMP-013", side("doc", "WorkflowUpdateAbortedErr", field="error identifier", value="WorkflowUpdateAbortedErr"),
      side("code", "AbortedByServerErr", field="error identifier", value="AbortedByServerErr"))

# ================================================================= TMP-014  (WorkflowCompleted)
rule("TMP-014.1", on=CLOSED,
     if_=["workflow.new_run_created == false",
          "workflow.close_kind in ['completed', 'failed', 'terminated', 'timed_out']"],
     then=[set_("abort.reason", "'WorkflowCompleted'"), emit(ABORT)])
rule("TMP-014.2", on=ABORT, group="tmp.abort_matrix", if_=["abort.reason == 'WorkflowCompleted'", PRE_ACC],
     then=[respond(error="NotFound", message="workflow update was aborted by closing workflow", retryable=False,
                   note="both futures")])
rule("TMP-014.3", on=ABORT, group="tmp.abort_matrix",
     if_=["abort.reason == 'WorkflowCompleted'", "update.state in ['ProvisionallyAccepted', 'Accepted']"],
     then=[WF_DONE_FAILURE, respond(error="any", neg=True)])
rule("TMP-014.4", on=UWE, if_=["update.state == 'Aborted'", "update.accepted == true"], then=[WF_DONE_FAILURE],
     label="Same failure returned on later repeated requests")

# ================================================================= TMP-015  (WorkflowContinuing)
rule("TMP-015.1", on=CLOSED,
     if_=["workflow.new_run_created == true", "workflow.close_kind in ['continue_as_new', 'retry', 'cron']"],
     then=[set_("abort.reason", "'WorkflowContinuing'"), emit(ABORT)])
rule("TMP-015.2", on=ABORT, group="tmp.abort_matrix", if_=["abort.reason == 'WorkflowContinuing'", PRE_ACC],
     then=[respond(error="ResourceExhausted", retryable=True,
                   message="workflow operation can not be applied because workflow is closing",
                   body={"cause": "BUSY_WORKFLOW", "scope": "NAMESPACE"})])
rule("TMP-015.3", on=ABORT, group="tmp.abort_matrix",
     if_=["abort.reason == 'WorkflowContinuing'", "update.state in ['ProvisionallyAccepted', 'Accepted']"],
     then=[WF_DONE_FAILURE, create("update", where="update.run == workflow.new_run", neg=True)],
     label="Accepted Updates are not carried over to the new run")
rule("TMP-015.4", on=UWE, if_=["req.is_retry == true", "req.run_id == null", "workflow.new_run_created == true"],
     then=[set_("req.target_run", "workflow.new_run")], label="Retry lands on the new run (no run ID in request)")
sides("TMP-015",
      side("doc", "ErrWorkflowClosing will not be returned to the API caller but will be retried internally",
           field="caller sees ResourceExhausted", value=False),
      side("test", "TestContinueAsNew_UpdateIsNotCarriedOver: frontend caller receives ResourceExhausted",
           field="caller sees ResourceExhausted", value=True),
      side("comment", "the SDK will retry the API call", field="who retries", value="SDK"),
      side("test", "TestContinueAsNewAfterUpdateAdmitted: server internally retries", field="who retries",
           value="server"))

# ================================================================= TMP-016  (WorkflowTaskFailed)
rule("TMP-016.1", on=RWTC, if_="wft.failed_unexpectedly == true",
     then=[set_("abort.reason", "'WorkflowTaskFailed'"), emit(ABORT)],
     note="e.g. a malformed Update message. The explicit abort exists to avoid continuous retries of "
          "UpdateWorkflowExecution that would exhaust and surface as Unavailable")
rule("TMP-016.2", on=ABORT, group="tmp.abort_matrix", if_=["abort.reason == 'WorkflowTaskFailed'", PRE_SEEN],
     then=[respond(error="Unavailable", message="workflow update was aborted", retryable=True,
                   note="registryClearedErr")])
rule("TMP-016.3", on=ABORT, group="tmp.abort_matrix",
     if_=["abort.reason == 'WorkflowTaskFailed'", "update.state == 'Sent'"],
     then=[respond(error="WorkflowNotReady", retryable=False,
                   message="Unable to perform workflow execution update due to unexpected workflow task failure.")])
rule("TMP-016.4", on=ABORT, group="tmp.abort_matrix",
     if_=["abort.reason == 'WorkflowTaskFailed'",
          "update.state in ['ProvisionallyAccepted', 'Accepted', 'ProvisionallyCompleted', "
          "'ProvisionallyCompletedAfterAccepted', 'Completed', 'ProvisionallyAborted', 'Aborted']"],
     then=[none()], label="At or past ProvisionallyAccepted: not aborted")
_S1617 = [side("doc", "section 'Workflow Task Failure': the caller does not get an error (gets a timeout)",
               field="caller gets error on workflow task failure", value=False),
          side("doc", "section 'Aborting an Update' item 4, and test: caller gets WorkflowNotReady when the failure "
                      "arises inside RespondWorkflowTaskCompleted",
               field="caller gets error on workflow task failure", value=True)]
sides("TMP-016", *_S1617)
sides("TMP-017", *_S1617)

# ================================================================= TMP-017
rule("TMP-017.1", on=RWTF, actor="worker",
     then=[emit(ABORT, neg=True), emit(CLEAR, neg=True),
           emit(REQ, to="worker", timing="eventually",
                note="redelivered on the next (transient) Workflow Task, includeAlreadySent; state stays Sent")],
     rel=[rel("contrasts", "TMP-016.1")], label="Worker-reported WFT failure does not abort the Update")
rule("TMP-017.2", on=RWTF, actor="worker",
     then=[respond(error="failure description", neg=True),
           respond(error="DeadlineExceeded", timing="eventually", note="the caller's own deadline")],
     label="Update caller gets no error, only its own timeout")

# ================================================================= TMP-018
rule("TMP-018.1", on=ABORT, group="tmp.abort_matrix", if_=NOOP, then=[none()],
     label="Completed / ProvisionallyAborted / Aborted: abort is a no-op")
cons("TMP-018.2", "absence", of="transition", target="update.state", from_="Aborted",
     label="Aborted is terminal")
rule("TMP-018.3", on=ABORT, if_="'the (state, abort reason) pair is not a known one'",
     then=[respond(error="panic", message="unknown workflow update abort reason ...")],
     label="Unmatched state/reason pair panics")

# ================================================================= TMP-019
rule("TMP-019.1", on="msg:CompleteWorkflowExecution", if_="update.state in ['Admitted', 'Accepted']",
     then=[set_("workflow.running", "false"), respond(error="any", neg=True),
           emit(ABORT, note="in-flight Updates are aborted afterwards")],
     rel=[rel("see", "TMP-014.1")], label="Completion command succeeds despite in-flight Updates")
cons("TMP-019.2", "absence", of="guard", on="msg:CompleteWorkflowExecution", expr="registry.inflight_count == 0",
     note="blocking would fail the WFT, clear the registry, fail all Updates and create a race between WFT retry "
          "and Update retry", label="In-flight Updates never block completion")

# ================================================================= TMP-020
cons("TMP-020.1", "idempotency", guarantee="at_least_once", on=UWE, key=["req.update_id"],
     scope="across a run boundary (continue-as-new)", rel=[rel("contrasts", "TMP-005.1")],
     label="Delivery across continue-as-new is at-least-once")
cons("TMP-020.2", "idempotency", guarantee="exactly_once", mod="not_guaranteed", on=UWE, key=["req.update_id"],
     scope="across a run boundary (continue-as-new)")
rule("TMP-020.3", on=UWE, mod="may",
     if_=["wft.has_update_response == true", "wft.has_new_run_command == true", "req.is_retry == true",
          "'result lost (history node died after persisting) or registry cleared after send and Update "
          "resurrected and completed on the old run'"],
     then=[emit(REQ, to="worker of the new run", note="the same Update is delivered to both old and new run")],
     label="Update can be delivered to both old and new run")

# ================================================================= TMP-021
rule("TMP-021.1", on=REQ, actor="worker", if_="update.state == 'Sent'",
     then=[emit("msg:Acceptance | msg:Rejection | msg:Response", note="on that same Workflow Task")],
     label="Worker must accept, reject or complete a Sent Update")
rule("TMP-021.2", on=RWTC,
     if_=["update.state == 'Sent'", "wft.processed_update == false", "wft.kind != 'heartbeat'",
          "workflow.running == true"],
     then=[respond(body={"channel": "rejection failure", "failure_type": "UnprocessedUpdate",
                         "non_retryable": True, "source": "Server"},
                   message="...it wasn't processed by worker. Probably, Workflow Update is not supported by the "
                           "worker.")],
     note="server rejects on the worker's behalf, to avoid re-delivering forever",
     label="Unprocessed Sent Update is rejected by the server")
rule("TMP-021.3", on=RWTC, if_=["update.state == 'Sent'", "wft.processed_update == false", "wft.kind == 'heartbeat'"],
     then=[none()], rel=[rel("exception_of", "TMP-021.2")], label="Not done for heartbeat Workflow Tasks")
rule("TMP-021.4", on=RWTC,
     if_=["update.state == 'Sent'", "wft.processed_update == false", "workflow.running == false"],
     then=[emit(ABORT)], rel=[rel("exception_of", "TMP-021.2")], label="Workflow just completed: aborted instead")
rule("TMP-021.5", on=RWTC,
     if_=["update.state in ['Created', 'Admitted', 'Accepted', 'Completed']", "wft.processed_update == false"],
     then=[none()], label="Only Sent Updates are affected")

# ================================================================= TMP-022
for i, ev in enumerate([ACC, REJ]):
    rule(f"TMP-022.{i+1}", on=ev,
         if_=["update.in_registry == false", "update.completed == false", "msg.original_request != null",
              "delivering_wft.kind == 'normal'"],
         not_required=["registry.inflight_count < config.history.maxInFlightUpdates",
                       "registry.approx_size + req.size < config.history.maxInFlightUpdatePayloads"],
         then=[create("update"), set_("update.state", "'Admitted'")],
         rel=[rel("depends_on", "TMP-025.1", "only the total-Updates limit is checked")],
         label="Resurrection: Update recreated in state Admitted")
    rule(f"TMP-022.{i+3}", on=ev,
         if_=["update.in_registry == false", "update.completed == false", "msg.original_request == null"],
         then=[emit("history:WorkflowTaskFailed"), BADMSG,
               respond(error="NotFound", message="update ... wasn't found on the server")],
         label="Message without original request: cannot resurrect")
rule("TMP-022.5", on=CLEAR, if_="delivering_wft.kind == 'speculative'",
     then=[delete("workflow_task:speculative", note="lost together with the registry; no resurrection possible")])
cons("TMP-022.6", "absence", of="limit", on=ACC, expr="registry.inflight_count >= config.history.maxInFlightUpdates",
     rel=[rel("exception_of", "TMP-023.1")], label="Resurrection does not check the in-flight limit")

# ================================================================= TMP-023
term("TMP-023.max", MAXIF, "config", "int", default=10, scope="per namespace, dynamic config read at each check",
     gloss="0 disables the limit", obs=["TMP-023", "TMP-022", "TMP-037"])
defn("TMP-023.count", INFLIGHT, "count(registry.updates)",
     note="in-flight = admitted but not yet completed")
rule("TMP-023.1", on=UWE, group="tmp.admission", seq=7, obs=["TMP-023", "TMP-030"],
     if_=[f"{MAXIF} != 0", f"{INFLIGHT} >= {MAXIF}", "update.exists == false"],
     then=[respond(error="ResourceExhausted", body={"cause": "CONCURRENT_LIMIT", "scope": "NAMESPACE"},
                   message="limit on number of concurrent in-flight updates has been reached (N)")],
     label="In-flight Update count limit")
rule("TMP-023.2", on="event:update_rejected_or_completed", then=[set_(INFLIGHT, f"{INFLIGHT} - 1")],
     label="Rejection or completion frees a slot")
rule("TMP-023.3", on="event:update_admitted_or_sent", then=[set_(INFLIGHT, f"{INFLIGHT} - 1", neg=True)],
     label="Admitting or sending does not free a slot")
example("TMP-023.e1", of="TMP-023.1", given={MAXIF: 10, INFLIGHT: 10, "update.exists": False},
        expect={"resp.error": "ResourceExhausted"})

# ================================================================= TMP-024
term("TMP-024.max", MAXPAY, "config", "size", unit="B", default=20971520, scope="per namespace",
     gloss="0 disables the limit; default is 20*1024*1024")
rule("TMP-024.1", on=UWE, group="tmp.admission", seq=9, obs=["TMP-024", "TMP-030"],
     if_=[f"{MAXPAY} != 0", f"registry.approx_size + req.size >= {MAXPAY}"],
     then=[respond(error="ResourceExhausted", body={"cause": "CONCURRENT_LIMIT"},
                   message="limit on total payload size of in-flight updates has been reached (N bytes)"),
           delete("update", note="the just-created Update is removed from the Registry immediately")],
     label="In-flight Update payload size limit")

# ================================================================= TMP-025
term("TMP-025.max", MAXTOT, "config", "int", default=2000, scope="per namespace", gloss="0 disables the limit",
     obs=["TMP-025", "TMP-026", "TMP-022"])
rule("TMP-025.1", on=UWE, group="tmp.admission", seq=8, obs=["TMP-025", "TMP-030"],
     if_=[f"{MAXTOT} != 0", f"{INFLIGHT} + {DONE} >= {MAXTOT}"],
     then=[respond(error="FailedPrecondition",
                   message="The limit on the total number of distinct updates in this workflow has been reached "
                           "(N)...", note="message suggests Continue-as-New")],
     label="Total Updates limit per workflow run")
rule("TMP-025.2", on="event:update_completed", if_="update.has_accepted_event == true",
     then=[set_(DONE, f"{DONE} + 1")], label="Only accepted Updates are counted on completion")
rule("TMP-025.3", on=REJ, then=[set_(DONE, f"{DONE} + 1", neg=True), set_(INFLIGHT, f"{INFLIGHT} - 1")],
     label="Rejected Updates do not count; rejecting frees capacity")

# ================================================================= TMP-026
term("TMP-026.thr", THR, "config", "number", default=0.9)
defn("TMP-026.limit", "updates.suggest_can_at", f"ceil({MAXTOT} * {THR})")
rule("TMP-026.1", on="event:workflow_task_started",
     if_=[f"{INFLIGHT} + {DONE} >= updates.suggest_can_at", f"{THR} != 0", f"{MAXTOT} != 0"],
     not_required=[f"{INFLIGHT} >= {MAXIF}"],
     then=[set_("wft_started.suggest_continue_as_new", "true"),
           set_("wft_started.suggest_reason", "'TOO_MANY_UPDATES'")],
     label="Continue-as-new suggestion on WorkflowTaskStarted")
example("TMP-026.e1", of="TMP-026.limit", given={MAXTOT: 3, THR: 0.5}, expect={"updates.suggest_can_at": 2})
example("TMP-026.e2", of="TMP-026.limit", given={MAXTOT: 2000, THR: 0.9}, expect={"updates.suggest_can_at": 1800})
example("TMP-026.e3", of="TMP-026.1",
        given={MAXTOT: 3, THR: 0.5, "updates.suggest_can_at": 2, INFLIGHT: 1, DONE: 0,
               "wft_started.suggest_continue_as_new": False},
        expect={"wft_started.suggest_continue_as_new": False}, label="first update: no suggestion")
example("TMP-026.e4", of="TMP-026.1",
        given={MAXTOT: 3, THR: 0.5, "updates.suggest_can_at": 2, INFLIGHT: 2, DONE: 0,
               "wft_started.suggest_continue_as_new": False},
        expect={"wft_started.suggest_continue_as_new": True}, label="second update: suggestion")

# ================================================================= TMP-027
cons("TMP-027.1", "ordering", key="update.admitted_time", seq=["earlier admitted Update", "later admitted Update"],
     scope="delivery of Updates to the worker", strict=False,
     note="stable sort by admission time (UTC wall clock at commit of admission), because Go map iteration is "
          "non-deterministic", label="Updates delivered in admission order")
defn("TMP-027.2", "msg.sequencing_event_id", "wft_started.event_id - 1",
     label="All Update messages carry WorkflowTaskStarted event ID - 1")
cons("TMP-027.3", "ordering", seq=["history events of the Workflow Task", "Update messages"], strict=True,
     label="All messages are processed after all events")
cons("TMP-027.4", "ordering", mod="not_guaranteed", seq=["signals / other events", "Update messages"],
     key="arrival_order", label="Order relative to signals/events is not preserved")

# ================================================================= TMP-028
term("TMP-028.pending", "pending_wft.state", "state", "enum", values=["none", "scheduled", "started"])
rule("TMP-028.1", on=ADMITTED, group="tmp.delivery_wft", if_=["workflow.running == true", "pending_wft.state == 'none'"],
     then=[create("workflow_task:speculative",
                  note="not written to history / mutable-state persistence; pushed directly to matching after "
                       "lock release")], label="No pending WFT: speculative WFT")
rule("TMP-028.2", on=ADMITTED, group="tmp.delivery_wft",
     if_=["workflow.running == true", "pending_wft.state == 'scheduled'"],
     then=[create("workflow_task", neg=True),
           emit(REQ, to="worker", timing="eventually", note="attached to the pending WFT when it starts")],
     label="Scheduled, not started WFT: attach on start")
rule("TMP-028.3", on=ADMITTED, group="tmp.delivery_wft",
     if_=["workflow.running == true", "pending_wft.state == 'started'"],
     then=[create("workflow_task:speculative", timing="eventually",
                  note="a new WFT (speculative if possible) is created when the started one completes")],
     label="Started WFT: new WFT after completion")
rule("TMP-028.4", on=UWE, if_="update.exists == true", then=[create("workflow_task", neg=True)],
     rel=[rel("see", "TMP-005.2")], label="Duplicate Update ID: no Workflow Task")
rule("TMP-028.5", on=ADMITTED, if_=["wft.requested_kind == 'speculative'", "wft.kind == 'normal'"],
     then=[respond(error="inconsistent state")], label="Normal WFT when speculative requested: request fails")

# ================================================================= TMP-029
term("TMP-029.timeout", "const.SpeculativeWorkflowTaskScheduleToStartTimeout", "constant", "duration", unit="s",
     default=5, gloss="compile-time constant; in-memory SCHEDULE_TO_START timer")
rule("TMP-029.1", on="event:speculative_wft_push_failed",
     then=[emit("log:error"), respond(error="any", neg=True, note="not returned to the Update caller")],
     label="Push to matching fails: logged only")
rule("TMP-029.2", on="time:speculative_wft_schedule_to_start",
     if_=["wft.wait_elapsed >= const.SpeculativeWorkflowTaskScheduleToStartTimeout",
          "task_queue.kind in ['normal', 'sticky']"],
     then=[emit("history:WorkflowTaskTimedOut"), create("workflow_task:normal", note="via transfer task"),
           set_("wft.converted_from_speculative", "true")],
     label="Speculative WFT times out after 5s; normal WFT scheduled")
rule("TMP-029.3", on=UWE, if_=["wft.converted_from_speculative == true", "caller.deadline_exceeded == false"],
     then=[respond(body="valid response", note="caller only observes a delay")])
rule("TMP-029.4", on=REJ, if_="wft.converted_from_speculative == true",
     then=[emit("history:WorkflowTask_events",
                note="Scheduled / TimedOut / Scheduled / Started / Completed remain in history"),
           emit("history:any_update_event", neg=True)],
     rel=[rel("exception_of", "TMP-001.3")], obs=["TMP-029", "TMP-001"],
     label="WFT events stay in history although Update was rejected")
rule("TMP-029.5", on="event:sticky_worker_unavailable", then=[emit("workflow_task", to="normal task queue")],
     label="Sticky worker unavailable: re-sent to normal queue")

# ================================================================= TMP-030 (rows 1-2: TMP-007, 7-9: TMP-023/025/024)
term("TMP-030.attempts", "const.failUpdateWorkflowTaskAttemptCount", "constant", "int", default=3)
rule("TMP-030.1", on=UWE, group="tmp.admission", seq=3, if_="workflow.paused == true",
     then=[respond(error="FailedPrecondition", message="Workflow is paused. Cannot update the workflow.")])
rule("TMP-030.2", on=UWE, group="tmp.admission", seq=4,
     if_="wft.attempt >= const.failUpdateWorkflowTaskAttemptCount",
     then=[respond(error="WorkflowNotReady",
                   message="Unable to perform workflow execution update due to Workflow Task in failed state.")],
     note="fail fast: Updates are applied after events and cannot fix a failing Workflow Task")
rule("TMP-030.3", on=UWE, group="tmp.admission", seq=5,
     if_=["workflow.close_attempted_on_previous_wft == true", "pending_wft.state == 'started'"],
     then=[respond(error="ResourceExhausted", message="workflow is closing", retryable=True)])
rule("TMP-030.4", on=UWE, group="tmp.admission", seq=6, if_="'completion-callback limits are exceeded'",
     then=[respond(error="unspecified")], rel=[rel("see", "TMP-035")], label="Completion-callback limits")
rule("TMP-030.5", on=UWE, group="tmp.admission", seq=10, if_="'request validation fails'",
     then=[respond(error="unspecified")], label="Request validation (last)")
cons("TMP-030.6", "ordering", strict=True,
     seq=["TMP-007.2", "TMP-007.1", "TMP-030.1", "TMP-030.2", "TMP-030.3", "TMP-030.4", "TMP-023.1", "TMP-025.1",
          "TMP-024.1", "TMP-030.5"], scope="before the Update is created", label="Admission guard order")
sides("TMP-030", side("doc", "flowchart 'Waiters' shows only exists/running checks before waiting",
                      field="admission guards", value=["exists", "running"]),
      side("code", "also paused, WFT attempt >= 3, closing, callback limits, registry limits",
           field="admission guards", value=["paused", "wft_attempt", "closing", "callback_limits", "limits"]))

# ================================================================= TMP-031
term("TMP-031.f1", "config.frontend.enableUpdateWorkflowExecution", "config", "bool", default=True,
     scope="per namespace")
term("TMP-031.f2", "config.frontend.enableUpdateWorkflowExecutionAsyncAccepted", "config", "bool", default=True)
FE = dict(on=UWE, via="frontend", group="tmp.frontend_prepare")
rule("TMP-031.1", if_="config.frontend.enableUpdateWorkflowExecution == false",
     then=[respond(error="PermissionDenied")], **FE)
rule("TMP-031.2", if_="len(req.update_id) > frontend.max_id_length",
     then=[respond(error="InvalidArgument", message="UpdateId length exceeds limit.")], **FE)
rule("TMP-031.3", if_="req.update_id == ''", then=[set_("req.update_id", "uuid()")], **FE)
rule("TMP-031.4", if_="req.meta == null or req.input == null or req.input.name == ''",
     then=[respond(error="unspecified")], **FE)
rule("TMP-031.5", if_="req.wait_policy == null", then=[set_("req.wait_policy", "default_wait_policy()")], **FE)
rule("TMP-031.6", if_="req.wait_stage == 'UNSPECIFIED'", then=[set_("req.wait_stage", "'COMPLETED'")], **FE)
rule("TMP-031.7", if_="req.wait_stage == 'ADMITTED'",
     then=[respond(error="PermissionDenied", message="...waiting on update admitted is not supported.")],
     note="refused pending a future feature ('Durable Admitted')", **FE)
rule("TMP-031.8", if_=["req.wait_stage == 'ACCEPTED'",
                       "config.frontend.enableUpdateWorkflowExecutionAsyncAccepted == false"],
     then=[respond(error="unspecified", note="claim only says ACCEPTED is allowed only if the flag is on")], **FE)

# ================================================================= TMP-032
rule("TMP-032.1", on=POLL, if_=["update.in_registry == false", "update.completed == false"],
     then=[respond(error="NotFound", message='update "<id>" not found')], ep="explicit")
rule("TMP-032.2", on=POLL, if_="req.wait_stage == 'UNSPECIFIED'", not_required=["caller.deadline_exceeded == false"],
     then=[respond(body={"stage": "update.reached_stage"}, timing="sync",
                   note="returned immediately: non-blocking status read")],
     rel=[rel("contrasts", "TMP-031.6")], label="Poll with unspecified stage returns current status at once")
cons("TMP-032.3", "absence", of="effect", on=POLL, effect=set_("req.wait_stage", "'COMPLETED'"),
     label="Frontend does not default the wait stage for Poll")
rule("TMP-032.4", on=SOFT, via="poll", if_="wait.elapsed >= config.history.longPollExpirationInterval",
     then=[respond(status="OK", body={"outcome": "empty", "stage": "update.reached_stage"})],
     rel=[rel("see", "TMP-011.3")], ep="explicit", label="Poll uses the same server soft timeout")

# ================================================================= TMP-033
rule("TMP-033.1", on="event:mutable_state_loaded", intent="observed",
     if_="registry.failover_version != mutable_state.current_version",
     then=[emit(CLEAR), delete("update_registry"), create("update_registry", note="rebuilt from mutable state")])
rule("TMP-033.2", on="event:workflow_context_cleared", then=[emit(CLEAR)])
rule("TMP-033.3", on="event:any_error_on_workflow", then=[emit("event:workflow_context_cleared")],
     label="Workflow context is cleared on every error")
rule("TMP-033.4", on=CLEAR, then=[set_("abort.reason", "'RegistryCleared'"), emit(ABORT), set_(DONE, "0")],
     rel=[rel("see", "TMP-013.1")], label="Clear aborts all Updates and resets completed count")

# ================================================================= TMP-034
rule("TMP-034.1", on=BUILD, group="tmp.registry_rebuild", if_="update_info.kind == 'admission'",
     then=[create("update"), set_("update.state", "'Admitted'"), set_("update.request", "null")],
     note="payload lives in the UpdateAdmitted event")
rule("TMP-034.2", on=BUILD, group="tmp.registry_rebuild",
     if_=["update_info.kind == 'acceptance'", "workflow.running == true"],
     then=[create("update"), set_("update.state", "'Accepted'"), emit("event:accepted_future_resolved")])
rule("TMP-034.3", on=BUILD, group="tmp.registry_rebuild",
     if_=["update_info.kind == 'acceptance'", "workflow.running == false"],
     then=[create("update"), set_("update.state", "'Accepted'"), emit("event:accepted_future_resolved"),
           set_("abort.reason", "'WorkflowCompleted'"), emit(ABORT, note="immediately")],
     rel=[rel("see", "TMP-014.3")])
rule("TMP-034.4", on=BUILD, group="tmp.registry_rebuild", if_="update_info.kind == 'completion'",
     then=[create("update", neg=True, note="lazy load on Find"), set_(DONE, f"{DONE} + 1")])
term("TMP-034.kind", "update_info.kind", "state", "enum", values=["admission", "acceptance", "completion"])

# ================================================================= TMP-035
CB = "len(req.callbacks) > 0"
rule("TMP-035.1", on=UWE, group="tmp.callbacks", if_=[CB, "req.request_id == ''"],
     then=[respond(error="InvalidArgument")])
rule("TMP-035.2", on=UWE, group="tmp.callbacks",
     if_=[CB, "update.state in ['Admitted', 'Sent']", "req.request_id not in update.buffered_request_ids"],
     then=[create("buffered_callbacks", note="in memory, once per request ID")])
rule("TMP-035.3", on=ACC, if_="len(update.buffered_request_ids) > 0",
     then=[emit("history:WorkflowExecutionOptionsUpdated",
                note="one event per buffered entry, in the same transaction as the UpdateAccepted event")])
rule("TMP-035.4", on=UWE, group="tmp.callbacks",
     if_=[CB, "update.state == 'Accepted'", "req.request_id not in update.attached_request_ids"],
     then=[emit("history:WorkflowExecutionOptionsUpdated")])
rule("TMP-035.5", on=UWE, group="tmp.callbacks", if_=[CB, "update.state == 'Completed'"],
     then=[create("callback_attachment", neg=True), respond(body="update.outcome", timing="sync")])
rule("TMP-035.6", on=UWE, group="tmp.callbacks",
     if_=[CB, "update.state in ['ProvisionallyAdmitted', 'ProvisionallyAccepted', 'ProvisionallyCompleted', "
              "'ProvisionallyCompletedAfterAccepted', 'ProvisionallyAborted']"],
     then=[respond(error="ResourceExhausted", body={"cause": "BUSY_WORKFLOW"}, retryable=True)])
rule("TMP-035.7", on=REJ, then=[delete("buffered_callbacks")])
rule("TMP-035.8", on=ABORT, then=[delete("buffered_callbacks")])
cons("TMP-035.9", "idempotency", guarantee="deduplicated", on=UWE, key=["req.update_id", "req.request_id"],
     scope="completion callbacks of one Update", label="Callbacks deduplicated by request ID under Update ID")

# ================================================================= TMP-036
cons("TMP-036.1", "invariant", holds="access.holds_workflow_lock == true",
     if_="access.method != 'WaitLifecycleStage'", scope="all Update and Registry methods and fields")
cons("TMP-036.2", "invariant", mod="must_not", holds="access.holds_workflow_lock == true",
     if_=["access.method == 'WaitLifecycleStage'", "access.waiting == true"], rel=[rel("exception_of", "TMP-036.1")],
     note="touches only thread-safe futures; RespondWorkflowTaskCompleted needs the lock to process the worker's "
          "response")
cons("TMP-036.3", "invariant", holds="admission.holds_workflow_lock == true and admission.host == execution.owner_host",
     scope=UWE, label="Admission under the workflow lock on the single owning history host")
cons("TMP-036.4", "ordering", seq=["workflow_lock_released", "call:AddWorkflowTask"], strict=True,
     note="sync-match deadlock otherwise", ep="explicit")

# ================================================================= TMP-037
RESET_IF = ["update.received_after_reset_point == true", "update.state in ['Accepted', 'Completed']"]
for i, ev in enumerate(["event:workflow_reset", "event:history_branch_reconciliation"]):
    rule(f"TMP-037.{i+1}", on=ev, if_=RESET_IF,
         then=[emit("history:WorkflowExecutionUpdateAdmitted", to="new run", note="carries the original request"),
               set_("update.state", "'Admitted'"), set_("update.durable", "true")],
         rel=[rel("exception_of", "TMP-001.1"), rel("exception_of", "TMP-003.2")],
         label="Updates after the reset point are reapplied to the new run")
rule("TMP-037.3", on="event:workflow_reset", if_=["reset.is_further_reset == true", "update.reapplied == true"],
     not_required=["update.rejected_on_second_attempt == false"],
     then=[emit("history:WorkflowExecutionUpdateAdmitted", to="new run")],
     label="Reapplied again on a further reset even if rejected")
cons("TMP-037.4", "absence", of="limit", on="event:workflow_reset",
     expr="registry.inflight_count >= config.history.maxInFlightUpdates", rel=[rel("exception_of", "TMP-023.1")],
     note="all reapplied Updates become in-flight", label="Reapplied Updates may exceed maxInFlightUpdates")

# ================================================================= TMP-038
rule("TMP-038.1", on=REJ, if_="workflow.can_add_event == false",
     then=[respond(body="worker rejection", note="processed normally; creates no events")], ep="explicit")
for i, ev in enumerate([ACC, RESP]):
    rule(f"TMP-038.{i+2}", on=ev, if_="workflow.can_add_event == false",
         then=[set_("abort.reason", "'WorkflowCompleted'"), emit(ABORT), respond(error="any", neg=True, note="to the worker")],
         rel=[rel("see", "TMP-014.2")], intent="observed")
rule("TMP-038.4", on=ADMITTED, if_="workflow.can_add_event == false",
     then=[set_("abort.reason", "'WorkflowCompleted'"), emit(ABORT),
           respond(error="NotFound", message="workflow update was aborted by closing workflow")],
     rel=[rel("see", "TMP-014.2")], label="Update admitted when no event can be added is sealed by abort")

# ================================================================= TMP-039
caveat("TMP-039.q", "open_question",
       "How many times, for how long and by which component are the retryable Update errors (Unavailable "
       "'workflow update was aborted'; ResourceExhausted 'workflow is closing') retried inside the server, and what "
       "exactly does the caller see when those retries are exhausted? Sub-questions: retry count / backoff / total "
       "budget per layer; is ResourceExhausted(BUSY_WORKFLOW) retried by the frontend or only by SDKs; error "
       "surfaced on exhaustion. The retry policy/budget was not located in the update package or handler.",
       topic=[UWE, "resp.error", "retry.policy"], about=["TMP-039.1", "TMP-039.2", "TMP-013.2", "TMP-015.2"],
       looked_at=["service/history/workflow/update", "updateworkflow handler",
                  "not read: common/rpc, client/history retryable client, docs/architecture/retry.md"])
rule("TMP-039.1", on="event:error_response", mod="should", ep="explicit", ev=[0, 1],
     actor="history gRPC handler | history gRPC client in frontend | frontend gRPC handler",
     if_="resp.retryable == true", then=[emit(UWE, note="retry")], label="Doc: three server layers retry")
rule("TMP-039.2", on="event:retries_exhausted", ep="explicit", ev=[0, 1], then=[respond(error="Unavailable")],
     label="Doc: exhaustion surfaces as Unavailable")
example("TMP-039.e1", of="TMP-015.2", ep="explicit", ev=[2],
        given={"abort.reason": "WorkflowContinuing", "update.state": "Admitted"},
        expect={"caller.resp.error": "ResourceExhausted"}, label="Test: ResourceExhausted reaches the caller")

# ================================================================= TMP-040
caveat("TMP-040.q", "open_question",
       "What is the delivery order of Updates that share the same admission timestamp? Could not be established as "
       "deterministic: the stable sort runs over a slice built from Go map iteration, and no tie-break was found. "
       "Affected: equal timestamps, resurrected Updates, Updates rebuilt from UpdateInfo.admission (and reapplied "
       "vs newly admitted Updates).",
       topic=["update.admitted_time", BUILD], about=["TMP-040.1", "TMP-040.2", "TMP-027.1"],
       looked_at=["Registry construction", "resurrection", "delivery sort"])
for i, ev in enumerate([BUILD, ACC, REJ]):
    rule(f"TMP-040.{i+1}", on=ev, ep="explicit", intent="observed",
         if_="update.recreated_from_store_or_resurrected == true", then=[set_("update.admitted_time", "now")],
         note="not the original admission time")
cons("TMP-040.4", "absence", of="operation", expr="tie_break(update.admitted_time)",
     searched=["stable sort over map-iteration order"], label="No tie-break for equal admission timestamps")
