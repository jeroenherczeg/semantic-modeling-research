"""Hand-authored metadata for the 153 discovery observations (researcher B1).

Everything in this file was written by hand after reading each claim:
  A[obs_id] = (title, modality tags, [links])      link = "rel TARGET-OBS why..."
  S         = hand-written acceptance scenarios    (obs_id, title, Given/When/Then text)
The prose of the behaviours themselves is NOT here: build_data.py copies claim,
uncertainty, conflicts and hard_to_model verbatim from the observation file.
"""

A = {
# ---------------------------------------------------------------- actual
"ACT-001": ("Envelope category balance and its month-to-month carry-in", "is-defined-as", [
    "depends-on ACT-032 the recurrence needs the blank month before the first budget month as its base case",
    "depends-on ACT-027 'spent' is the category activity defined there"]),
"ACT-002": ("Default: overspending leaves the category and is deducted from next month's To Budget", "must must-not", [
    "depends-on ACT-001 the category restarts from zero because of the floor in the balance formula",
    "together-imply ACT-003 the two rules read the same flag so a deficit is counted exactly once: in the category or in To Budget"]),
"ACT-003": ("Rollover overspending keeps the deficit in the category; the previous month's flag decides", "must must-not only-if", [
    "exception-of ACT-002 with the flag set the deficit is not deducted from To Budget",
    "depends-on ACT-015 the flag only exists for months that existed when it was set",
    "same-term ACT-007 the same carryover field means auto hold on income categories"]),
"ACT-004": ("To Budget formula", "is-defined-as", [
    "depends-on ACT-005 defines the amount coming from last month",
    "depends-on ACT-006 defines the selected hold that is subtracted",
    "depends-on ACT-002 defines last month's overspending"]),
"ACT-005": ("Amount from last month is the unclamped previous To Budget plus hold", "is-defined-as must-not", [
    "depends-on ACT-004 uses the previous month's To Budget",
    "depends-on ACT-032 base case for the first month"]),
"ACT-006": ("A non-zero manual hold replaces the automatic hold; zero means no manual hold", "is-defined-as only-if", [
    "depends-on ACT-007 defines the automatic hold that is the fallback"]),
"ACT-007": ("Automatic hold; the carryover flag has a second meaning on income categories", "is-defined-as only-if", [
    "same-term ACT-003 the same carryover field means rollover overspending on expense categories"]),
"ACT-008": ("Hold for next month: only with positive To Budget, clamped, accumulating", "only-if at-most at-least must-not", [
    "depends-on ACT-004 the guard and clamp read To Budget",
    "depends-on ACT-006 the amount is added to the manual hold defined there",
    "contrasts-with ACT-009 the public API forbids amounts this internal action accepts"]),
"ACT-009": ("API holdBudgetForNextMonth rejects amounts <= 0; reference and implementation differ", "must-not only-if", [
    "contrasts-with ACT-008 the internal action accepts negative amounts and returns a boolean"]),
"ACT-010": ("Resetting the hold writes a manual hold of 0 and does not release auto-held money", "must must-not only-if", [
    "depends-on ACT-006 a manual hold of 0 falls back to the automatic hold",
    "see-also ACT-012 the UI action that disables the current auto hold"]),
"ACT-011": ("Enabling auto hold sets the flag through the latest existing month (docs: 12 months)", "must", [
    "depends-on ACT-015 same per-existing-month write of the flag",
    "depends-on ACT-016 the latest existing month is set by the month range rule",
    "depends-on ACT-007 the flag being set is the auto-hold flag",
    "contrasts-with ACT-013 the public API cannot set this flag on income categories"]),
"ACT-012": ("Manual hold from the menu clears the month's auto-hold flags", "must only-if", [
    "depends-on ACT-007 the flags cleared are the auto-hold flags",
    "see-also ACT-008 the hold action that the menu item runs"]),
"ACT-013": ("API setBudgetCarryover accepts only existing expense categories", "only-if must-not", [
    "depends-on ACT-007 auto hold is the same flag on an income category",
    "contrasts-with ACT-011 the UI path sets the flag on income categories without this validation"]),
"ACT-014": ("API month summary reports only the manual hold as forNextMonth", "is-defined-as", [
    "depends-on ACT-006 manual hold versus selected hold",
    "contrasts-with ACT-004 the reported fields do not add up to To Budget under auto hold"]),
"ACT-015": ("The rollover/auto-hold flag is written only for months that exist at that moment", "must not-guaranteed", [
    "depends-on ACT-016 which months exist is set by the month range rule"]),
"ACT-016": ("Budget month range: 3 months back to at least 12 ahead, extended up to 60", "is-defined-as at-least at-most", []),
"ACT-017": ("The month range only grows while a budget file is open", "must-not eventually", [
    "refines ACT-016 session behaviour of the range"]),
"ACT-018": ("Transfer from To Budget to a category is clamped between 0 and To Budget", "at-most at-least must-not", [
    "depends-on ACT-004 the clamp reads To Budget"]),
"ACT-019": ("Category-to-category transfer has no balance or sign check", "must not-guaranteed", [
    "contrasts-with ACT-018 the sibling action clamps",
    "contrasts-with ACT-020 the cover action is limited by what the source has available",
    "contrasts-with ACT-021 the cover action is limited by the category balance"]),
"ACT-020": ("Cover overspending moves at most what the source has available", "at-most only-if", [
    "depends-on ACT-001 overspent means a negative category balance",
    "see-also ACT-021 sibling cover action for an over-budgeted month"]),
"ACT-021": ("Cover an over-budgeted month from a category, limited by the category balance", "at-most only-if", [
    "depends-on ACT-004 over-budgeted means a negative To Budget"]),
"ACT-022": ("Reassign actions append a line to the month's notes", "must must-not", [
    "refines ACT-019 side effect of the category transfer",
    "refines ACT-020 side effect of cover overspending",
    "refines ACT-021 side effect of cover over-budgeted",
    "contrasts-with ACT-018 that action writes no note"]),
"ACT-023": ("Copy last month's budget: whole-month and per-group variants differ", "must must-not", [
    "contrasts-with ACT-028 sibling bulk action with a different hidden-category scope",
    "see-also ACT-024 another copy action"]),
"ACT-024": ("Copy until year end overwrites later months of the same calendar year", "must must-not", [
    "depends-on ACT-016 only existing months are written",
    "see-also ACT-023 another copy action"]),
"ACT-025": ("Set to N-month average: window, cut-off, rounding and sign", "is-defined-as at-most", [
    "depends-on ACT-027 the monthly activity that is averaged"]),
"ACT-026": ("Budget arithmetic is integer-only and range-guarded", "must must-not only-if", []),
"ACT-027": ("What counts as category activity; hidden categories in totals", "is-defined-as only-if", [
    "see-also ACT-029 envelope versus tracking mode"]),
"ACT-028": ("Set budgets to zero includes hidden categories, unlike the other bulk actions", "must", [
    "contrasts-with ACT-023 copy last month skips hidden categories",
    "contrasts-with ACT-025 the average action skips hidden categories"]),
"ACT-029": ("Budget values are stored per budget type; only the active type applies", "must must-not only-if", [
    "see-also ACT-034 tracking-budget carry-over rules",
    "depends-on ACT-016 values of the other type do not extend the month range"]),
"ACT-030": ("Deleting a category with a transfer target conserves budget and leaves no overspending", "must must-not", [
    "depends-on ACT-031 when a transfer target is required",
    "together-imply ACT-002 the deleted category contributes nothing to last-month-overspent"]),
"ACT-031": ("Deleting a category requires a transfer target if it is in use", "must only-if", [
    "see-also ACT-030 what the transfer does"]),
"ACT-032": ("The month before the first budget month is a blank sheet", "is-defined-as", []),
"ACT-033": ("A manual hold is not re-validated; To Budget can go negative afterwards", "not-guaranteed may", [
    "exception-of ACT-008 the 'cannot hold non-existent money' intent holds only at the instant of holding",
    "depends-on ACT-004 the hold is subtracted in the To Budget formula"]),
"ACT-034": ("Tracking budget: nothing carries over by default", "must-not only-if", [
    "contrasts-with ACT-001 envelope budgets carry positive balances",
    "same-term ACT-003 rollover overspending carries the whole balance here, positive or negative"]),
"ACT-035": ("Change triggers that recompute activity cells", "must only-if", [
    "depends-on ACT-027 the activity cell being recomputed"]),
"ACT-036": ("Open: concurrent money moves on two devices", "unknown", [
    "questions ACT-019 absolute writes per category in a transfer",
    "questions ACT-018 absolute write of the category budget",
    "questions ACT-020 absolute writes in cover"]),
"ACT-037": ("Open: are bulk budget actions undone as a single step", "unknown", [
    "questions ACT-023 bulk copy", "questions ACT-025 bulk average", "questions ACT-028 bulk set to zero"]),
"ACT-038": ("Open: no direct test for the core carryover arithmetic", "unknown", [
    "questions ACT-001 positive rollover", "questions ACT-002 overspending deduction",
    "questions ACT-003 rollover-overspending flag", "questions ACT-006 hold precedence"]),
# ------------------------------------------------------------ pocketbase
"PB-001": ("request-otp: 404 and 403 are decided before the body is read", "must only-if", []),
"PB-002": ("request-otp must not reveal whether an email exists", "must-not must", [
    "contrasts-with PB-003 the existing-record path that must look the same from outside",
    "together-imply PB-004 the capped path also answers 200 with an otpId"]),
"PB-003": ("request-otp for an existing record creates an OTP and emails it in the background", "must only-if eventually", [
    "depends-on PB-004 applies only below the per-record cap",
    "depends-on PB-006 OTP length comes from the collection configuration"]),
"PB-004": ("Per-record cap of 10 non-expired OTPs", "at-most must-not only-if", [
    "exception-of PB-003 at the cap no OTP is created and no email is sent",
    "depends-on PB-008 defines non-expired"]),
"PB-005": ("A failed OTP email deletes the OTP after the 200 was sent; sentTo semantics", "eventually only-if", [
    "refines PB-003 failure of the background send"]),
"PB-006": ("OTP configuration constraints and defaults", "must at-least at-most only-if", []),
"PB-007": ("auth-with-otp answers every OTP-specific failure with the same generic 400", "must must-not", [
    "depends-on PB-008 defines expired",
    "see-also PB-002 the other non-disclosure rule of the OTP flow"]),
"PB-008": ("OTP expiry is evaluated at use time against the current duration; hourly purge", "is-defined-as eventually", [
    "depends-on PB-006 the duration setting and its bounds"]),
"PB-009": ("At most 5 auth-with-otp attempts per 180 s per record and client IP", "at-most must-not", [
    "refines PB-007 failures that happen before the limiter are not counted",
    "contrasts-with PB-036 the configurable rate limiter has exemptions this hard-coded one lacks"]),
"PB-010": ("A correct OTP is single-use and consumed before the login outcome is known", "at-most-once must", [
    "depends-on PB-022 the 401 MFA outcome after which the OTP is already consumed",
    "depends-on PB-018 the 403 AuthRule outcome after which the OTP is already consumed"]),
"PB-011": ("Open: concurrent redemption of the same OTP", "unknown", [
    "questions PB-010 single use is not shown to hold under concurrency"]),
"PB-012": ("OTP login marks an unverified record verified and may reset its password", "must only-if", [
    "depends-on PB-005 sentTo is filled only after a successful send",
    "depends-on PB-025 whether MFA is enabled decides the password reset",
    "see-also PB-010 both effects happen before the login outcome"]),
"PB-013": ("Cascade of the verified upgrade: tokens, OTPs and external auths", "must only-if", [
    "together-imply PB-012 the password reset that starts the cascade",
    "together-imply PB-029 a password change rotates tokenKey and invalidates tokens"]),
"PB-014": ("auth-with-password: 403, 404 and one generic 400", "must only-if", [
    "see-also PB-007 the equivalent generic failure of the OTP flow"]),
"PB-015": ("Dummy password check equalises timing when the identity is unknown", "must only-if", [
    "refines PB-014 timing of the generic failure"]),
"PB-016": ("Identity resolution for password login", "must only-if", [
    "refines PB-014 how the record is looked up"]),
"PB-017": ("Identity case sensitivity follows the unique index collation", "is-defined-as only-if", [
    "refines PB-016 how an identity value is matched"]),
"PB-018": ("One shared AuthRule gate for every authentication path", "must only-if must-not", []),
"PB-019": ("A superuser request context bypasses the AuthRule", "may", [
    "exception-of PB-018 even a nil rule does not block a superuser-authenticated request",
    "see-also PB-034 impersonation is the superuser path through the gate"]),
"PB-020": ("Logging in while already authenticated is allowed", "may", [
    "see-also PB-031 how the existing Authorization token is treated"]),
"PB-021": ("Superuser IP allow-list precedes the AuthRule and MFA checks", "only-if must-not", [
    "see-also PB-018 the check that follows", "see-also PB-022 the MFA check that follows"]),
"PB-022": ("MFA first step: 401 with an mfaId instead of a token", "must must-not only-if", [
    "depends-on PB-025 when MFA applies"]),
"PB-023": ("MFA second step: conditions for completing the login", "only-if", [
    "depends-on PB-022 the MFA record created by the first step",
    "depends-on PB-027 defines the MFA duration and expiry"]),
"PB-024": ("MFA failure outcomes and their effect on the MFA record", "must", [
    "refines PB-023 what happens when each condition fails"]),
"PB-025": ("When MFA applies: per record and per request", "only-if must-not", [
    "see-also PB-032 auth-refresh has an empty auth method",
    "see-also PB-034 impersonate has an empty auth method"]),
"PB-026": ("MFA configuration invariants", "at-least at-most only-if must", [
    "see-also PB-006 OTP duration has the same 10..86400 bounds"]),
"PB-027": ("MFA session lifetime, invalidation and the missing cap", "is-defined-as eventually not-guaranteed", [
    "depends-on PB-026 bounds of the MFA duration",
    "contrasts-with PB-004 OTPs have a per-record cap, pending MFA records do not",
    "see-also PB-008 same use-time expiry pattern as OTPs"]),
"PB-028": ("New-device login alert", "only-if at-most must-not", [
    "see-also PB-025 an empty auth method also skips MFA"]),
"PB-029": ("Record tokens are stateless; rotating tokenKey or the secret invalidates them", "is-defined-as must", []),
"PB-030": ("Token lifetime bounds and defaults", "at-least at-most", []),
"PB-031": ("An invalid Authorization token never errors by itself", "must-not only-if may", [
    "depends-on PB-029 how a token is verified"]),
"PB-032": ("auth-refresh: who may refresh and what comes back", "only-if must must-not", [
    "depends-on PB-018 the AuthRule gate applies again",
    "depends-on PB-031 a missing or invalid token means guest, hence 401",
    "depends-on PB-025 MFA is skipped because the auth method is empty"]),
"PB-033": ("Open: refreshing does not revoke the previous token", "unknown not-guaranteed", [
    "questions PB-032 what happens to the old token on refresh",
    "depends-on PB-029 tokens are stateless", "depends-on PB-030 each token has its own duration"]),
"PB-034": ("Impersonation: superuser only, non-refreshable token", "only-if must must-not", [
    "depends-on PB-018 passes through the shared gate",
    "depends-on PB-019 the caller is a superuser so the AuthRule is bypassed",
    "depends-on PB-030 fallback to the collection's auth token duration"]),
"PB-035": ("Successful auth response shape", "must must-not may", []),
"PB-036": ("Configurable rate limiting of auth endpoints", "only-if must must-not", [
    "contrasts-with PB-009 the hard-coded OTP limiter appears not to honour these exemptions"]),
"PB-037": ("Open: no in-repo public documentation for these auth flows", "unknown", [
    "questions PB-004 the cap of 10 as a user-facing guarantee",
    "questions PB-009 the 5-per-180 s limit as a user-facing guarantee",
    "questions PB-012 the verified upgrade as a user-facing guarantee"]),
# -------------------------------------------------------------- temporal
"TMP-001": ("A rejected Update must leave no trace in Workflow history", "must-not", []),
"TMP-002": ("The Update request lives in memory until accepted; where request and outcome are persisted", "must only-if", [
    "see-also TMP-003 consequence for durability",
    "see-also TMP-037 the reset path that writes an Admitted event"]),
"TMP-003": ("Admitted Updates are not durable", "not-guaranteed", [
    "depends-on TMP-033 when the Registry is cleared",
    "see-also TMP-012 what the client must do about it"]),
"TMP-004": ("Rejected Updates are not stored and cannot be deduplicated", "not-guaranteed must-not", [
    "exception-of TMP-005 dedup by Update ID does not hold after a rejection",
    "together-imply TMP-001 no history trace means nothing to deduplicate against"]),
"TMP-005": ("Update requests are deduplicated by Update ID within a run", "at-most-once must", []),
"TMP-006": ("A completed Update returns the same stored outcome on repeat", "must must-not", [
    "refines TMP-005 dedup after completion"]),
"TMP-007": ("NotFound when the Workflow is not running or the first run ID mismatches", "must only-if", [
    "depends-on TMP-006 an existing completed Update is still answered after close"]),
"TMP-008": ("Worker messages are accepted only in specific Update states", "only-if must-not", [
    "see-also TMP-022 why Admitted is tolerated", "see-also TMP-009 how a transition is applied"]),
"TMP-009": ("State transitions are two-phase: provisional, then commit or rollback", "must only-if", [
    "refines TMP-008 how each accepted message changes state"]),
"TMP-010": ("Accepted and completed in one Workflow Task: outcome resolves first", "must", [
    "refines TMP-009 a specific provisional path"]),
"TMP-011": ("Two timeouts while waiting, with different results", "must only-if eventually", []),
"TMP-012": ("Client obligation after a soft-timeout response", "must must-not", [
    "depends-on TMP-011 the soft timeout response", "depends-on TMP-003 ADMITTED means not persisted",
    "depends-on TMP-013 the registry-cleared Unavailable error"]),
"TMP-013": ("Registry cleared: what a waiter receives", "must", [
    "depends-on TMP-033 when the Registry is cleared", "see-also TMP-039 who retries is not established"]),
"TMP-014": ("Workflow closes without a new run: abort outcome depends on Update state", "must", []),
"TMP-015": ("Workflow closes by creating a new run: abort outcome depends on Update state", "must must-not", [
    "contrasts-with TMP-014 not-yet-accepted Updates get a retryable error instead of NotFound",
    "see-also TMP-020 consequence for exactly-once delivery"]),
"TMP-016": ("Workflow Task fails inside RespondWorkflowTaskCompleted: abort by state", "must must-not", [
    "contrasts-with TMP-017 a worker-reported failure does not abort",
    "depends-on TMP-013 the registry-cleared error given to not-yet-sent Updates"]),
"TMP-017": ("Worker fails the Workflow Task explicitly: the Update is not aborted", "must-not must", [
    "contrasts-with TMP-016 a failure inside the server's processing does abort",
    "depends-on TMP-011 the caller ends on its own deadline"]),
"TMP-018": ("Completed and aborted Updates cannot be aborted; Aborted is terminal", "must-not", [
    "refines TMP-014 states for which the abort is a no-op",
    "refines TMP-015 states for which the abort is a no-op",
    "refines TMP-016 states for which the abort is a no-op"]),
"TMP-019": ("In-flight Updates never block Workflow completion", "must-not must", [
    "depends-on TMP-014 how those Updates are aborted afterwards"]),
"TMP-020": ("Update delivery across continue-as-new is not exactly-once", "not-guaranteed may", [
    "exception-of TMP-005 dedup scope is a single run",
    "depends-on TMP-015 accepted Updates are not carried over to the new run",
    "depends-on TMP-022 resurrection on the old run"]),
"TMP-021": ("A Sent Update the worker ignores is rejected by the server on its behalf", "must only-if", [
    "see-also TMP-004 it is a rejection, so it is not stored",
    "see-also TMP-014 the just-completed-Workflow exception aborts instead"]),
"TMP-022": ("Update resurrection from a worker message", "only-if may", [
    "depends-on TMP-008 the resurrected Update is in state Admitted",
    "depends-on TMP-025 the limit that is still checked",
    "exception-of TMP-023 the in-flight limit is not checked on resurrection"]),
"TMP-023": ("In-flight Update count limit (default 10)", "at-most only-if", []),
"TMP-024": ("In-flight Update payload size limit (default 20 MiB)", "at-most only-if", []),
"TMP-025": ("Total Updates limit per run (default 2000)", "at-most only-if", []),
"TMP-026": ("Continue-as-new suggestion threshold", "must only-if", [
    "depends-on TMP-025 the total limit the threshold multiplies"]),
"TMP-027": ("Updates are delivered in admission order", "must", []),
"TMP-028": ("Scheduling the Workflow Task that delivers an Update", "must only-if", [
    "depends-on TMP-005 no task for a duplicate Update ID"]),
"TMP-029": ("Speculative task push failure: 5 s timeout, then a normal task", "eventually must-not", [
    "exception-of TMP-001 Workflow Task events stay in history although the Update was rejected",
    "refines TMP-028 failure of the speculative task"]),
"TMP-030": ("Admission guards and their order", "must only-if", [
    "depends-on TMP-023 registry limit checked afterwards", "depends-on TMP-024 registry limit checked afterwards",
    "depends-on TMP-025 registry limit checked afterwards",
    "see-also TMP-015 the same 'workflow is closing' error", "see-also TMP-035 completion-callback handling"]),
"TMP-031": ("Frontend request preparation and feature flags", "must only-if must-not", []),
"TMP-032": ("PollWorkflowExecutionUpdate: NotFound and non-blocking default", "must may", [
    "contrasts-with TMP-031 Update defaults the wait stage, Poll does not",
    "depends-on TMP-011 same server soft timeout",
    "see-also TMP-004 Poll for a rejected Update is NotFound"]),
"TMP-033": ("When the Update Registry is discarded and rebuilt", "must", [
    "depends-on TMP-034 how it is rebuilt from mutable state"]),
"TMP-034": ("Building the Registry from mutable state", "must", [
    "refines TMP-033 the rebuild step",
    "depends-on TMP-014 the workflow-completed failure outcome",
    "see-also TMP-037 where admission info in mutable state comes from"]),
"TMP-035": ("Completion callbacks: handling by state, dedup by request ID", "must only-if at-most-once", []),
"TMP-036": ("Concurrency invariant: everything under the Workflow lock except waiting", "must only-if", []),
"TMP-037": ("Reset reapplies Updates as durable Admitted events", "must may", [
    "exception-of TMP-001 an Update Admitted event is written in the reset path",
    "exception-of TMP-003 admission is durable in the reset path",
    "exception-of TMP-023 reapplied Updates may exceed the in-flight limit"]),
"TMP-038": ("Worker messages when no event can be added to the Workflow", "must only-if", [
    "refines TMP-014 abort with reason WorkflowCompleted", "see-also TMP-008 normal message handling"]),
"TMP-039": ("Unknown: who retries the retryable Update errors, and what exhaustion looks like", "unknown", [
    "questions TMP-013 the retryable Unavailable error", "questions TMP-015 the retryable ResourceExhausted error"]),
"TMP-040": ("Unknown: delivery order of Updates with the same admission timestamp", "unknown", [
    "questions TMP-027 admission-order delivery",
    "depends-on TMP-034 rebuilt Updates get a new admission time",
    "depends-on TMP-022 resurrected Updates get a new admission time"]),
# ---------------------------------------------------------------- immich
"IMM-001": ("DELETE /assets without force is a soft delete", "must must-not", []),
"IMM-002": ("DELETE /assets with force marks 'deleted' now and removes asynchronously", "must eventually", [
    "contrasts-with IMM-001 the non-force path queues no job",
    "depends-on IMM-013 the AssetEmptyTrash job", "depends-on IMM-021 the AssetDelete job"]),
"IMM-003": ("Bulk delete authorization is all-or-nothing", "only-if must-not", []),
"IMM-004": ("Only the owner can trash, delete or restore", "only-if must-not", [
    "refines IMM-003 what 'access' means"]),
"IMM-005": ("Locked assets additionally need an elevated session", "only-if", [
    "refines IMM-004 extra condition for locked visibility"]),
"IMM-006": ("There is no separate trash or restore permission", "only-if must", [
    "see-also IMM-004 how asset.delete is evaluated"]),
"IMM-007": ("Asset lifecycle status and its observed transitions", "is-defined-as must-not", [
    "together-imply IMM-001 active to trashed", "together-imply IMM-002 to deleted by force",
    "together-imply IMM-009 trashed to active", "together-imply IMM-012 trashed to deleted",
    "together-imply IMM-021 row removal"]),
"IMM-008": ("isTrashed is derived from deletedAt, not from status", "is-defined-as", [
    "same-term IMM-007 'trashed' as a status value",
    "depends-on IMM-032 the library scan sets deletedAt without changing status"]),
"IMM-009": ("POST /trash/restore restores all of the caller's trashed assets", "must", []),
"IMM-010": ("POST /trash/restore/assets: count is the number of ids submitted", "must only-if not-guaranteed", [
    "contrasts-with IMM-009 that endpoint counts rows actually restored",
    "depends-on IMM-003 same ownership check"]),
"IMM-011": ("Offline external-library assets cannot be restored from the trash", "must-not", [
    "exception-of IMM-009 offline assets are not restored", "exception-of IMM-010 offline assets are not restored",
    "depends-on IMM-032 how an asset becomes offline"]),
"IMM-012": ("POST /trash/empty marks trashed assets 'deleted'; removal is asynchronous", "must only-if eventually", [
    "depends-on IMM-013 the job that is queued"]),
"IMM-013": ("The AssetEmptyTrash job is not scoped to the triggering user", "must not-guaranteed", [
    "depends-on IMM-021 the per-asset job it queues"]),
"IMM-014": ("Emptying the trash does not remove offline external-library assets", "must-not", [
    "exception-of IMM-012 offline assets stay",
    "contrasts-with IMM-019 the retention sweep does expire offline assets",
    "see-also IMM-034 the skipped test that asserts the opposite"]),
"IMM-015": ("Trashed assets are permanently deleted after the retention period (default 30 days)", "eventually must", []),
"IMM-016": ("With trash disabled the retention window is 0 days", "only-if", [
    "exception-of IMM-015 trash.days is ignored"]),
"IMM-017": ("The retention sweep runs only with the nightly jobs", "only-if eventually not-guaranteed", [
    "refines IMM-015 when the check actually runs"]),
"IMM-018": ("The retention cutoff is computed at sweep time; config changes are retroactive", "is-defined-as", [
    "refines IMM-015 how the cutoff is computed"]),
"IMM-019": ("The retention sweep selects by deletedAt only, so it also expires offline assets", "must", [
    "refines IMM-015 which assets the sweep selects",
    "depends-on IMM-008 deletedAt and status can disagree",
    "depends-on IMM-032 offline assets have deletedAt set"]),
"IMM-020": ("Trash versus permanent delete is decided by the client's force flag, not by the server setting", "not-guaranteed only-if", [
    "depends-on IMM-001 force absent or false", "depends-on IMM-002 force true",
    "depends-on IMM-016 the nightly sweep that purges soft-deleted assets when trash is disabled"]),
"IMM-021": ("The AssetDelete job removes the row and reports Failed if the asset is gone", "must", []),
"IMM-022": ("Which files are queued for deletion on permanent delete", "must only-if must-not", [
    "refines IMM-021 file handling of the job"]),
"IMM-023": ("File removal is best-effort and decoupled from record removal", "not-guaranteed eventually", [
    "refines IMM-022 what happens when unlinking fails"]),
"IMM-024": ("Permanent deletion decreases the owner's storage usage, except for library assets", "must only-if", [
    "refines IMM-021 usage accounting of the job"]),
"IMM-025": ("Deleting a live photo also deletes its motion video unless it is shared", "must only-if", [
    "refines IMM-021 cascade of the job"]),
"IMM-026": ("Deleting a stacked asset repairs the stack", "must only-if", []),
"IMM-027": ("Which stack members count as remaining during deletion", "is-defined-as", [
    "refines IMM-026 the count used by the repair", "depends-on IMM-007 status values trashed and deleted"]),
"IMM-028": ("A partner cannot view the owner's trashed assets", "must-not", [
    "see-also IMM-004 partners get no delete or restore right either"]),
"IMM-029": ("Trashing removes an asset from shared-link and album access", "must-not only-if", [
    "depends-on IMM-008 the checks read deletedAt", "see-also IMM-028 partner visibility"]),
"IMM-030": ("Upload duplicate detection does not exclude trashed assets", "must must-not", [
    "see-also IMM-008 isTrashed in the duplicate response"]),
"IMM-031": ("Trashing is not guarded by the current state", "not-guaranteed may", [
    "depends-on IMM-001 the soft-delete update", "depends-on IMM-018 a new deletedAt restarts the window",
    "exception-of IMM-007 would give a deleted to trashed transition"]),
"IMM-032": ("Library scan and trash share the deletedAt column", "must only-if", [
    "same-term IMM-008 deletedAt set does not mean the user trashed the asset"]),
"IMM-033": ("A scan leaves an offline asset alone when it is pending permanent deletion", "must-not", [
    "exception-of IMM-032 status 'deleted' is not brought back online"]),
"IMM-034": ("No working end-to-end verification that an offline asset's original file is kept", "must-not not-guaranteed", [
    "depends-on IMM-022 the rule that the original of an offline asset is left on disk",
    "see-also IMM-014 the active test on offline assets"]),
"IMM-035": ("Open: what makes a read-only library file re-appear after emptying the trash", "unknown", [
    "questions IMM-023 the FAQ statement quoted there"]),
"IMM-036": ("Open: is trash.days = 0 meant to equal disabling the trash", "unknown", [
    "questions IMM-016 disabled trash is treated as 0 days", "questions IMM-015 the retention period"]),
"IMM-037": ("Open: can a permanent deletion be cancelled before the job runs", "unknown", [
    "questions IMM-007 no transition out of 'deleted'"]),
"IMM-038": ("Notification channels for trash state changes", "must must-not", [
    "depends-on IMM-009 restore all", "depends-on IMM-010 restore by ids"]),
}

# Hand-written scenarios. Only conditions and values that the verified assertion states.
S = [
("ACT-008", "Hold is refused when To Budget is not positive",
 "Given an envelope budget month whose To Budget is zero or negative\nWhen 'hold for next month' is requested for that month\nThen nothing is written\nAnd the action returns false"),
("ACT-009", "API rejects a non-positive hold amount",
 "Given a budget file is open and the month is valid\nWhen holdBudgetForNextMonth is called through the public API with an amount of 0\nThen the call fails with the error 'Amount to hold needs to be greater than 0'"),
("ACT-018", "Transfer to a category is capped at To Budget",
 "Given a month whose To Budget is positive\nWhen an amount larger than To Budget is moved from To Budget into a category\nThen the category's budget increases by exactly the current To Budget\nAnd To Budget does not become negative"),
("ACT-018", "Transfer does nothing when To Budget is not positive",
 "Given a month whose To Budget is not positive\nWhen money is moved from To Budget into a category\nThen the category's budget is unchanged"),
("ACT-021", "Covering an over-budgeted month with enough balance",
 "Given a month whose To Budget is negative\nAnd a category whose balance is at least the absolute value of To Budget\nWhen the over-budgeted month is covered from that category without giving an amount\nThen the category's budget is lowered by the absolute value of To Budget\nAnd To Budget is exactly 0"),
("ACT-030", "Category delete refuses an income/expense transfer",
 "Given an income category and an expense category\nWhen one is deleted with the other as transfer target\nThen the request is rejected with 'Cannot transfer between income and expense categories.'\nAnd nothing is deleted"),
("PB-002", "request-otp for an unknown email looks successful",
 "Given an auth collection with OTP enabled\nAnd no record matches the submitted email\nWhen POST /api/collections/{collection}/request-otp is called\nThen the response is 200 with a freshly generated random otpId\nAnd no OTP is created\nAnd no email is sent"),
("PB-004", "request-otp at the per-record cap",
 "Given the app is not in dev mode\nAnd a record that already has 10 non-expired OTPs\nWhen request-otp is called for that record's email\nThen the response is 200 with the id of the most recently issued existing OTP\nAnd no new OTP is created\nAnd no email is sent"),
("PB-009", "Sixth OTP attempt in the window is refused even with the right code",
 "Given 5 auth-with-otp attempts for the same auth record from the same client IP have reached the limiter within one 180-second window\nWhen a further auth-with-otp attempt is made in that window with the correct code\nThen the response is 429 'Too many attempts, please try again later with a new OTP.'"),
("PB-014", "Unknown identity and wrong password are indistinguishable",
 "Given an auth collection with password auth enabled\nWhen auth-with-password is called with an unknown identity\nAnd auth-with-password is called with a known identity and a wrong password\nThen both responses are 400 'Failed to authenticate.' with empty data"),
("PB-022", "First factor with MFA enabled returns an mfaId, not a token",
 "Given a collection with MFA enabled and an MFA rule (if any) that matches the record\nWhen a first-factor authentication with a non-empty auth method succeeds without an mfaId\nThen the response is 401 with body {mfaId}\nAnd no token is returned\nAnd an MFA record for the collection, record and method exists"),
("PB-024", "Second factor with the same method is refused but the session survives",
 "Given an MFA record created by one auth method\nWhen the second step supplies that mfaId using the same auth method\nThen the response is 400 'A different authentication method is required.'\nAnd the MFA record is kept"),
("PB-034", "A non-superuser cannot impersonate",
 "Given a request authenticated as a non-superuser record\nWhen POST /api/collections/{collection}/impersonate/{id} is called\nThen the response is 403"),
("TMP-005", "Duplicate Update ID while the first is in flight",
 "Given an UpdateWorkflowExecution with some Update ID is in flight on a workflow run\nWhen a second UpdateWorkflowExecution with the same Update ID arrives\nThen no second Update and no second Workflow Task are created\nAnd both callers receive the same outcome\nAnd history contains exactly one UpdateAccepted/UpdateCompleted pair"),
("TMP-007", "Update to a closed Workflow with an unknown Update ID",
 "Given the target Workflow is not running\nAnd no Update with the requested ID exists\nWhen UpdateWorkflowExecution is called\nThen it fails with NotFound 'workflow execution already completed'"),
("TMP-011", "Server soft timeout before acceptance",
 "Given an Update that has not been accepted\nAnd the caller's context deadline is later than the server-side soft timeout\nWhen the soft timeout (history.longPollExpirationInterval, default 20s) expires\nThen the call succeeds with an empty outcome\nAnd the reported stage is ADMITTED"),
("TMP-014", "Workflow completes while an Update is accepted but not completed",
 "Given an Update that has already been accepted\nWhen the Workflow closes without creating a new run\nThen the completed future gets a failure outcome of type 'AcceptedUpdateCompletedWorkflow' with message 'Workflow Update failed because the Workflow completed before the Update completed.'\nAnd later repeated requests return the same failure"),
("TMP-023", "In-flight limit reached",
 "Given history.maxInFlightUpdates is 10\nAnd 10 Updates are currently in the Registry\nWhen an Update with a new Update ID is requested\nThen it is refused with ResourceExhausted (cause CONCURRENT_LIMIT, scope NAMESPACE)"),
("TMP-031", "Waiting for stage ADMITTED is not supported",
 "Given the Update API is enabled for the namespace\nWhen UpdateWorkflowExecution is called with wait stage ADMITTED\nThen it fails with PermissionDenied '...waiting on update admitted is not supported.'"),
("IMM-001", "Soft delete",
 "Given active assets owned by the caller\nWhen DELETE /assets is called with their ids and force absent or false\nThen the response is 204 with no body\nAnd every listed asset has status 'trashed' and deletedAt set\nAnd no deletion job is queued\nAnd the owner can still fetch each asset and sees isTrashed: true"),
("IMM-003", "One foreign id fails the whole bulk delete",
 "Given a list of asset ids of which one is not owned by the caller\nWhen DELETE /assets is called with that list\nThen the request fails with 400 'Not found or no asset.delete access'\nAnd nothing is trashed"),
("IMM-009", "Restore all with an empty trash",
 "Given the caller has no assets with status 'trashed'\nWhen POST /trash/restore is called\nThen the response is 200 with { count: 0 }\nAnd no change notification is sent"),
("IMM-011", "Restoring an offline library asset silently does nothing",
 "Given an offline external-library asset\nWhen either trash restore endpoint is called for it\nThen the response is 200\nAnd the asset stays trashed and offline"),
("IMM-016", "Disabled trash ignores trash.days",
 "Given trash.enabled is false and trash.days has any configured value\nAnd an asset whose deletedAt is in the past\nWhen the deletion check runs\nThen an AssetDelete job is queued for that asset"),
("IMM-026", "Deleting the primary of a stack with enough members",
 "Given a stack in which at least 2 assets would remain after the deletion\nWhen the primary asset is deleted\nThen the first remaining asset is promoted to primary"),
]
