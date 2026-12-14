"""Hand encoding of evaluations/blind/edits.jsonl as native change lists for models/structured (Model.apply).

Written with unit ids in the natural form <OBS>.<local>; build_edits.py rewrites ids of observations whose id is not
<letters>-<digits> (ACT-E01, ACT-N54 ...) to the only spelling schema.ID_RE accepts (ACTE-01.x, ACTN-54.x), adds
ep/intent to new units that cannot inherit them, and appends the mechanical reference repairs for removed units.
"""
from h import *

E = {}

HOLD = "call:holdForNextMonth"
MENU = "ui:to_budget_menu.open"
OTP_REQ = "http:POST /api/collections/{collection}/request-otp"
OTP_AUTH = "http:POST /api/collections/{collection}/auth-with-otp"
IMPERSONATE = "http:POST /api/collections/{collection}/impersonate/{id}"
REFRESH = "http:POST /api/collections/{collection}/auth-refresh"
UWE = "call:UpdateWorkflowExecution"
DEL_ASSETS = "http:DELETE /assets"
TRASH_VIEW = "ui:open trash view"
INCL = "include category in group and month totals"
RANGE_K = "viewed_month <= k and k <= latest_existing_month"

# ---------------------------------------------------------------------------------------------------------------- E001
E["E001"] = [
    mod("ACT-E02.1", set={"expr": "to_budget[m-1] + buffered_selected[m-1]",
                          "note": "buffered_selected = the previous month's selected hold (cell `buffered-selected`), manual or automatic"}),
]

# ---------------------------------------------------------------------------------------------------------------- E002
E["E002"] = [
    rm("ACT-008.1"),
    mod("ACT-008.2", set={
        "then": [set_("buffered[m]", "buffered[m] + max(req.amount, -buffered[m])")],
        "label": "hold: amount (floored at minus the hold) is ADDED to the manual hold",
        "note": "allowed for any To Budget value so that users can reserve income they expect later in the month"},
        unset=["if"]),
    rm("ACT-008.3"),
    mod("ACT-008.4", set={"note": "repeating the same request accumulates"}),
    rm("ACT-008.5"),
    add(cons("ACT-008.6", "absence", of="guard", on=HOLD, expr="to_budget[m] > 0",
             label="hold allowed for any To Budget value, incl. zero or negative")),
    add(cons("ACT-008.7", "absence", of="limit", on=HOLD, expr="req.amount <= to_budget[m]",
             label="requested amount no longer limited by the current To Budget")),
    add(cons("ACT-008.8", "invariant", mod="not_guaranteed", holds="to_budget[m] >= 0", enforced=[HOLD],
             label="To Budget may become negative as a direct result of holding")),
]

# ---------------------------------------------------------------------------------------------------------------- E003
E["E003"] = [
    mod("PB-031.tok", set={
        "expr": "if(has_prefix_ci(header.authorization, 'Bearer '), strip_prefix_ci(header.authorization, 'Bearer '), null)",
        "note": "the 'Bearer ' scheme is required (matched case-insensitively); a raw token without that prefix is ignored"}),
    add(rule("PB-031.3", on="event:http_request",
             if_=["header.authorization != ''", "not has_prefix_ci(header.authorization, 'Bearer ')"],
             then=[set_("caller.class", "'guest'"), respond(error="any", neg=True)],
             rel=[rel("derived_from", "PB-031.1")], label="raw token without 'Bearer ' is ignored: guest")),
]

# ---------------------------------------------------------------------------------------------------------------- E004
E["E004"] = [
    mod("PB-009.max", set={"scope": "per (otpId, client IP)"}),
    mod("PB-009.cnt", set={"scope": "per (otpId, client IP)",
                           "gloss": "auth-with-otp attempts that reached the limiter in the current fixed window, including this one; each OTP has its own counter"}),
    add(rule("PB-009.6", on=OTP_REQ, if_=["record.exists"],
             then=[set_("otp_attempts.count", "0", note="counter of the newly created OTP (key: new otpId, client IP)")],
             label="a newly requested OTP starts with a fresh attempt budget")),
    rm("PB-009.e3"), rm("PB-009.e4"), rm("PB-009.e5"), rm("PB-009.e9"),
]

# ---------------------------------------------------------------------------------------------------------------- E005
E["E005"] = [mod("ACT-016.min_after", set={"default": 18})]

# ---------------------------------------------------------------------------------------------------------------- E006
E["E006"] = [
    observe("ACT-E14"),
    add(defn("ACT-E14.1", "buffered_auto[m]", "sum_over(income_categories, sum_amount[m], carryover[m])",
             note="cell `buffered-auto`: sum of month m received amounts of every income category whose carryover flag for the same month m is set")),
    add(term("ACT-E14.flag", "carryover[m]", "state", "bool", when="category.kind == 'income'",
             scope="per category, per month",
             gloss="auto hold; the same per-month, per-category carryover field that means 'rollover overspending' on an expense category",
             rel=[rel("see", "ACT-E08")])),
]

# ---------------------------------------------------------------------------------------------------------------- E007
E["E007"] = [
    observe("ACT-N54"),
    add(rule("ACT-N54.1", on="call:getBudgetBounds",
             then=[respond(body={"start": "budget_range.start", "end": "budget_range.end"},
                           note="first and last existing budget month")])),
    add(cons("ACT-N54.2", "invariant", holds="resp.end <= current_month + const.range_max_after_current",
             scope="call:getBudgetBounds", label="returned last month never beyond the 60-month cap")),
    mod("ACT-016.max_after", set={"obs": ["ACT-016", "ACT-N54"]}),
]

# ---------------------------------------------------------------------------------------------------------------- E008
E["E008"] = [
    observe("IMM-N56"),
    add(rule("IMM-N56.1", on="job:AssetDelete", if_=["job.delete_on_disk == true", "asset.is_offline == false"],
             then=[delete("file:original"), delete("file:sidecar", note="removed together with the original file")],
             rel=[rel("see", "IMM-022.2")], label="sidecar removed together with the original")),
]

# ---------------------------------------------------------------------------------------------------------------- E009
E["E009"] = [
    observe("TMP-N01"),
    add(term("TMP-N01.cap", "const.wft.max_update_messages", "constant", "int", default=10,
             scope="per Workflow Task")),
    add(cons("TMP-N01.1", "invariant", holds="len(wft.update_messages) <= const.wft.max_update_messages",
             label="a Workflow Task carries at most 10 Update messages")),
    mod("TMP-023.max", set={"max": 10, "obs": ["TMP-023", "TMP-022", "TMP-037", "TMP-N01"]}),
    add(rule("TMP-N01.2", on="event:dynamic_config_loaded", if_=["config.history.maxInFlightUpdates > 10"],
             then=[respond(error="unspecified", note="the value is rejected")],
             label="maxInFlightUpdates above 10 rejected at config load")),
    add(cons("TMP-N01.3", "invariant", holds="wft.update_messages.truncated == false",
             rel=[rel("derived_from", "TMP-N01.1"), rel("derived_from", "TMP-N01.2")],
             label="the cap never truncates delivery")),
]

# ---------------------------------------------------------------------------------------------------------------- E010
E["E010"] = [
    mod("IMM-038.2", set={
        "obs": ["IMM-038", "IMM-009"],
        "then": [emit("event:AssetRestoreAll", if_="restored_rows > 0", note="payload: the restored ids"),
                 emit("ws:on_asset_restore", neg=True)],
        "label": "restore all emits AssetRestoreAll when rows were restored"}),
    mod("IMM-009.3", set={"then": [respond(200, body={"count": 0}), emit("notify:resource_change", neg=True),
                                   emit("event:AssetRestoreAll", neg=True)]}),
]

# ---------------------------------------------------------------------------------------------------------------- E011
E["E011"] = [
    mod("TMP-027.1", set={"key": "req.update_id",
                          "seq": ["lexicographically smaller Update ID", "lexicographically larger Update ID"],
                          "note": "stable lexicographic sort by Update ID",
                          "label": "Updates delivered sorted by Update ID"}),
    add(cons("TMP-027.5", "ordering", mod="not_guaranteed", key="update.admitted_time",
             seq=["earlier admitted Update", "later admitted Update"], scope="delivery of Updates to the worker",
             label="delivery order is not the admission order")),
]

# ---------------------------------------------------------------------------------------------------------------- E012
E["E012"] = [
    observe("TMP-N52"),
    add(rule("TMP-N52.1", on="msg:Rejection",
             then=[emit("history:WorkflowExecutionUpdateRejected", note="carries the rejection failure")],
             note="for auditability; every Update the Workflow rejects",
             label="every rejected Update is recorded in history")),
]

# ---------------------------------------------------------------------------------------------------------------- E013
E["E013"] = [
    observe("IMM-N55"),
    add(defn("IMM-N55.1", "admin.trash.earliest_deletion_date", "today + config.trash.days * 1d",
             note="earliest date on which an asset trashed today becomes eligible for automatic deletion")),
    add(rule("IMM-N55.2", on="ui:admin settings page", via="web",
             then=[emit("ui:earliest automatic deletion date", note="shown next to the trash.days setting; value admin.trash.earliest_deletion_date")],
             rel=[rel("depends_on", "IMM-N55.1")])),
]

# ---------------------------------------------------------------------------------------------------------------- E014
E["E014"] = [
    add(term("PB-034.maxlife", "const.token.max_lifetime", "constant", "duration", unit="s", default=94670856)),
    mod("PB-034.dur", set={"gloss": "custom token duration; omitted = collection auth token duration; an explicit 0 = maximum lifetime"},
        unset=["default"]),
    mod("PB-034.4", set={
        "if": ["caller.class == 'superuser'", "req.duration == null or req.duration >= 0"],
        "then": [create("auth_token", note="for the target record"), set_("token.refreshable", "false"),
                 set_("token.exp", "now + if(req.duration == null, config.token.auth.duration, if(req.duration == 0, const.token.max_lifetime, req.duration))"),
                 set_("auth.method", "''"), create("mfa_session", neg=True), emit("email:login_alert", neg=True),
                 set_("resp.record.hidden_fields_visible", "false"), respond(200)]}),
]

# ---------------------------------------------------------------------------------------------------------------- E015
E["E015"] = [
    observe("PB-N01"),
    add(rule("PB-N01.1", on="event:auth_response", actor="client", mod="may",
             if_=["resp.status == 400", "resp.message == 'A different authentication method is required.'"],
             then=[emit("call:authenticate with another auth method", note="immediately, with the same mfaId")])),
    add(cons("PB-N01.2", "invariant", holds="mfa_session.exists",
             if_=["resp.message == 'A different authentication method is required.'", "not mfa_session.expired"],
             label="mfaId stays usable until the MFA duration has elapsed",
             note="server guarantee; mfa_session.expired is measured against the collection's MFA duration")),
]

# ---------------------------------------------------------------------------------------------------------------- E016
E["E016"] = [
    mod("TMP-011.1", set={"if": ["wait.stage_reached == false"]}),
    mod("TMP-011.2", set={"if": ["wait.stage_reached == false"]}),
    rm("TMP-011.3"),
    mod("TMP-011.4", set={"label": "A success response means the requested stage was reached"}, unset=["mod"]),
    add(cons("TMP-011.5", "absence", of="effect", on=UWE,
             effect=respond(status="OK", body={"outcome": "empty", "stage": "update.reached_stage"}),
             label="no server-side soft timeout: never an empty success response")),
    add(cons("TMP-011.6", "absence", of="limit", on=UWE, expr="wait.elapsed >= config.history.longPollExpirationInterval",
             label="waiting has a single timeout (the caller's context)")),
]

# ---------------------------------------------------------------------------------------------------------------- E017
E["E017"] = [
    observe("PB-E12"),
    add(term("PB-E12.1", "otp.sent_to", "entity", "string",
             gloss="hidden system text field `sentTo` of an OTP record: where the OTP was delivered")),
    add(rule("PB-E12.2", on="change:otp.sent_to", actor="application code or superuser", mod="may",
             then=[set_("otp.sent_to", "req.sent_to")], label="sentTo is managed programmatically or by superusers")),
    add(cons("PB-E12.3", "absence", of="guard", on="change:otp.sent_to", expr="is_email(otp.sent_to)",
             note="may hold any string (email, phone, messenger id, ...)")),
]

# ---------------------------------------------------------------------------------------------------------------- E018
E["E018"] = [
    observe("IMM-N53"),
    add(rule("IMM-N53.1", on=DEL_ASSETS, via="server", if_=["config.trash.enabled == false"],
             not_required=["req.force == true"],
             then=[set_("asset.status", "'deleted'", note="permanent deletion of every listed asset")],
             label="trash disabled: server makes every delete permanent")),
    add(rule("IMM-N53.2", on=DEL_ASSETS, actor="third_party_api_client", mod="may",
             if_=["config.trash.enabled == false"], then=[set_("req.force", "true", neg=True)],
             label="clients need not send the force flag")),
]

# ---------------------------------------------------------------------------------------------------------------- E019
E["E019"] = [
    observe("TMP-N02"),
    add(rule("TMP-N02.1", on="msg:UpdateRequest", actor="workflow", mod="may", then=[emit("msg:Rejection")],
             note="rejection as a free pre-check; any number of Update requests over the Workflow's lifetime")),
    add(rule("TMP-N02.2", on="msg:Rejection",
             then=[set_("registry.completed_count", "registry.completed_count + 1", neg=True)],
             label="a rejected Update does not count toward the total")),
    add(cons("TMP-N02.3", "absence", of="limit", on=UWE,
             expr="updates.rejected_total >= config.history.maxTotalUpdates",
             label="no number of rejections leads to refusal of further Updates")),
]

# ---------------------------------------------------------------------------------------------------------------- E020
_ROUND = "if(avg.activity_sum < 0, -floor(-avg.activity_sum / avg.qualifying_months + 0.5), floor(avg.activity_sum / avg.qualifying_months + 0.5))"
E["E020"] = [
    mod("ACT-025.value", set={
        "expr": f"if(avg.qualifying_months == 0, 0, if(category.kind == 'expense', -1, 1) * {_ROUND})",
        "note": "mean rounded to an integer half away from zero (the absolute budget is rounded up on an exact half), then sign flip for expense categories"}),
    mod("ACT-025.first", set={"gloss": "the category's first month of activity"}),
]

# ---------------------------------------------------------------------------------------------------------------- E021
E["E021"] = [mod("TMP-011.soft", set={"default": 30})]

# ---------------------------------------------------------------------------------------------------------------- E022
E["E022"] = [
    add(defn("TMP-025.total", "updates.admitted_total", "count_distinct(run.admitted_update_ids)",
             note="distinct Update IDs ever admitted in this run, whether later accepted, completed or rejected")),
    mod("TMP-025.1", set={"if": ["config.history.maxTotalUpdates != 0",
                                 "updates.admitted_total >= config.history.maxTotalUpdates"]}),
    rm("TMP-025.2"),
    mod("TMP-025.3", set={"then": [set_("updates.admitted_total", "updates.admitted_total - 1", neg=True)],
                          "label": "Rejecting an Update does not free capacity"}),
    add(rule("TMP-025.4", on="event:update_admitted",
             then=[set_("updates.admitted_total", "updates.admitted_total + 1")],
             label="Every admitted Update counts toward the total")),
]

# ---------------------------------------------------------------------------------------------------------------- E023
E["E023"] = [
    mod("PB-E02.1", set={"if": ["req.valid"], "label": "hook fires for every valid request-otp call"}),
    mod("PB-E02.2", set={"then": [emit("hook:OnRecordRequestOTPRequest", note="the event's Record is nil")],
                         "label": "unknown email: hook fires with a nil Record"}),
    rm("PB-E02.3"),
    add(rule("PB-E02.4", on="event:OnRecordRequestOTPRequest", actor="hook handler", mod="may",
             if_=["event.record == null"],
             then=[set_("event.record", "handler.record", note="for example a user it creates on the fly")],
             label="a handler may assign a record")),
    add(rule("PB-E02.5", on=OTP_REQ, if_=["not record.exists", "event.record != null"],
             then=[emit("event:request_otp_proceeds_as_for_existing_record")],
             rel=[rel("depends_on", "PB-E03.1")], label="assigned record: request proceeds as for an existing one")),
]

# ---------------------------------------------------------------------------------------------------------------- E024
E["E024"] = [mod("TMP-023.max", set={"default": 20})]

# ---------------------------------------------------------------------------------------------------------------- E025
E["E025"] = [
    observe("ACT-E16"),
    add(rule("ACT-E16.1", on="call:resetIncomeCarryover",
             then=[set_("carryover[m]", "false", if_="category.kind == 'income' and not category.deleted",
                        note="for every such category; exactly one month m"),
                   set_("carryover[k]", "false", neg=True, if_="k > m", note="later months keep their flags")],
             note="budget/reset-income-carryover; an undoable mutation",
             label="clears the auto-hold flag of all income categories, one month")),
]

# ---------------------------------------------------------------------------------------------------------------- E026
E["E026"] = [
    observe("PB-N56"),
    add(cons("PB-N56.1", "invariant", holds="resp.record.emailVisibility == record.email_visibility",
             if_=["resp.status == 200"], scope="event:auth_response",
             label="emailVisibility is returned as stored")),
    add(cons("PB-N56.2", "invariant", holds="'email' in resp.record.fields",
             if_=["resp.status == 200", "record.email_visibility == false"], scope="event:auth_response",
             label="own email present even when emailVisibility is false")),
]

# ---------------------------------------------------------------------------------------------------------------- E027
E["E027"] = [
    mod("IMM-010.3", set={
        "then": [set_("asset.status", "'active'", if_="asset.status == 'trashed'"),
                 set_("asset.deleted_at", "null", if_="asset.status == 'trashed'"),
                 respond(200, body={"count": "restored_rows"}),
                 emit("event:AssetRestoreAll", note="emitted even when zero rows changed"),
                 emit("ws:on_asset_restore", to="acting_user", note="payload: all submitted ids"),
                 emit("notify:resource_change", to="acting_user", if_="restored_rows > 0")],
        "label": "restore by ids: count = rows actually restored"}, unset=["rel"]),
    mod("IMM-010.4", set={"note": "guard missing on the AssetRestoreAll event; present only on the resource-change notification"}),
]

# ---------------------------------------------------------------------------------------------------------------- E028
E["E028"] = [mod("IMM-015.days", set={"default": 90})]

# ---------------------------------------------------------------------------------------------------------------- E029
_COVER_IF = ["available[from] > 0", "req.amount != 0", "leftover[to] < 0 or req.amount != null"]
E["E029"] = [
    mod("ACT-020.moved", set={"expr": "min(abs(if(req.amount == null, leftover[to], req.amount)), available[from])",
                              "note": "available[from] = to_budget[m] when req.from == 'to-budget', else leftover[from]"}),
    mod("ACT-020.1", set={"if": ["req.from != 'to-budget'"] + _COVER_IF}),
    mod("ACT-020.2", set={"if": ["req.from == 'to-budget'"] + _COVER_IF}),
    mod("ACT-020.3", set={"if": ["req.amount == null and leftover[to] >= 0"]}),
    add(rule("ACT-020.8", on="call:coverOverspending", if_=["req.amount == 0"], then=[none()],
             label="an explicit amount of 0 is a no-op")),
]

# ---------------------------------------------------------------------------------------------------------------- E030
E["E030"] = [
    observe("ACT-N04"),
    add(defn("ACT-N04.1", "activity_panel.entries[m]",
             "parse_lines(notes[m], '- Reassigned <amount> from <source> → <target> on <date>')",
             rel=[rel("depends_on", "ACT-022.1"), rel("depends_on", "ACT-022.2"), rel("depends_on", "ACT-022.3")],
             note="built by reading the lines that the transfer / cover actions append to the month's notes")),
    add(rule("ACT-N04.2", on="ui:budget month activity panel", via="ui",
             then=[emit("ui:list activity_panel.entries",
                        note="every category-to-category transfer, cover-overspending and cover-overbudgeted action of that month")])),
]

# ---------------------------------------------------------------------------------------------------------------- E031
E["E031"] = [
    observe("ACT-E17"),
    add(rule("ACT-E17.1", on=MENU, via="desktop", if_=["ui.for_next_month[m] > 0", "buffered[m] == 0"],
             then=[emit("ui:menu item 'Disable current auto hold'")],
             note="held amount > 0 with manual hold 0 means the held amount is an automatic hold")),
    add(rule("ACT-E17.2", on="ui:to_budget_menu.disable_current_auto_hold", via="desktop",
             then=[set_("carryover[m]", "false", if_="category.kind == 'income'",
                        note="auto-hold flags of all income categories, that month (action of ACT-E16)")])),
]

# ---------------------------------------------------------------------------------------------------------------- E032
E["E032"] = [
    observe("TMP-N56"),
    add(rule("TMP-N56.1", on=UWE,
             then=[respond(body={"update_ref": {"run_id": "workflow.handling_run_id"}},
                           note="run ID of the Workflow run that handled the request")],
             label="response's Update reference includes the handling run ID")),
]

# ---------------------------------------------------------------------------------------------------------------- E033
E["E033"] = [mod("PB-009.max", set={"default": 3})]

# ---------------------------------------------------------------------------------------------------------------- E034
E["E034"] = [
    mod("IMM-014.1", set={"then": [set_("asset.status", "'deleted'"), delete("asset", timing="eventually")],
                          "label": "empty trash also removes offline library assets"}),
    add(rule("IMM-014.2", on="http:POST /trash/empty", if_=["asset.owner_id == caller.id", "asset.deleted_at != null"],
             not_required=["asset.status == 'trashed'"], then=[set_("asset.status", "'deleted'")],
             label="every asset of the caller with deletedAt set is marked deleted")),
    mod("IMM-014.e1", set={"expect": {"asset.exists": False}}),
]

# ---------------------------------------------------------------------------------------------------------------- E035
E["E035"] = [
    mod("ACT-027.2", set={"then": [emit(INCL, neg=True)]}),
    mod("ACT-027.3", unset=["rel"]),
]

# ---------------------------------------------------------------------------------------------------------------- E036
E["E036"] = [
    observe("TMP-N03"),
    add(cons("TMP-N03.1", "ordering", strict=True, key="client.send_order",
             seq=["Update sent earlier", "Update sent later"],
             if_=["client.waits_for_each_call_to_return == true"],
             scope="handling by the Workflow, also when several are delivered on the same Workflow Task",
             label="sequential client: Updates handled in the order sent")),
]

# ---------------------------------------------------------------------------------------------------------------- E037
E["E037"] = [
    observe("PB-N52"),
    add(rule("PB-N52.1", on="event:auth_response", if_=["resp.status == 200"],
             then=[respond(200, body={"token": "string", "tokenKey": "record.token_key"},
                           note="the record's tokenKey next to the token")],
             note="to let clients detect a key rotation", label="successful auth response includes tokenKey")),
]

# ---------------------------------------------------------------------------------------------------------------- E038
E["E038"] = [
    observe("IMM-N02"),
    mod("IMM-015.days", set={"max": 60, "obs": ["IMM-015", "IMM-016", "IMM-018", "IMM-036", "IMM-N02"]}),
    add(cons("IMM-N02.1", "invariant", holds="config.trash.days >= 0d and config.trash.days <= 60d",
             enforced=["event:system_config_save", "event:server_start"],
             label="trash.days must be 0..60 inclusive")),
    add(rule("IMM-N02.2", on="event:system_config_save", if_=["config.trash.days < 0d or config.trash.days > 60d"],
             then=[respond(error="unspecified", note="the system configuration is rejected")])),
    add(rule("IMM-N02.3", on="event:server_start", if_=["config.trash.days < 0d or config.trash.days > 60d"],
             then=[respond(error="unspecified", note="the system configuration is rejected")])),
]

# ---------------------------------------------------------------------------------------------------------------- E039
E["E039"] = [
    observe("IMM-N54"),
    add(term("IMM-N54.max", "const.delete_assets.max_ids", "constant", "int", default=1000,
             scope="request body of DELETE /assets")),
    add(rule("IMM-N54.1", on=DEL_ASSETS, if_=["len(req.ids) > const.delete_assets.max_ids"],
             then=[respond(400, note="rejected by request validation"),
                   emit("call:access.check asset.delete", neg=True)],
             label="more than 1000 ids: 400 before any access check")),
    add(cons("IMM-N54.2", "ordering", seq=["IMM-N54.1", "access check of the full id set"], strict=True)),
]

# ---------------------------------------------------------------------------------------------------------------- E040
_API_SUM = "api.month.incomeAvailable + api.month.lastMonthOverspent + api.month.totalBudgeted - api.month.forNextMonth"
E["E040"] = [
    observe("ACT-N53"),
    add(defn("ACT-N53.1", "mobile.month.to_budget", _API_SUM,
             note="recomputed on the device from the API month fields")),
    add(cons("ACT-N53.2", "invariant", holds=_API_SUM + " == api.month.toBudget",
             label="recomputed value always equals the API toBudget field")),
    add(rule("ACT-N53.3", on="ui:mobile month summary", via="mobile",
             then=[emit("ui:to budget amount", note="mobile.month.to_budget and api.month.toBudget are shown interchangeably")])),
]

# ---------------------------------------------------------------------------------------------------------------- E041
_SENT = dict(target="otp.sent_to", value="email.to[0]")
E["E041"] = [
    observe("PB-E11"),
    add(rule("PB-E11.1", on="event:otp_email_sent", if_=["otp.exists", "otp.sent_to == ''"],
             then=[set_(best_effort=True, note="first recipient address of that mail; failures to find or update the OTP are only logged", **_SENT)],
             label="sentTo set after the OTP email has actually been sent")),
    add(rule("PB-E11.2", on="event:otp_email_sent", if_=["otp.sent_to != ''"], then=[set_(neg=True, **_SENT)],
             label="an already assigned sentTo is never overwritten")),
    add(rule("PB-E11.3", on="event:otp_email_suppressed_by_hook", then=[set_(neg=True, **_SENT)],
             note="send intercepted by an OnMailerRecordOTPSend handler; no mail sent",
             label="intercepted send leaves sentTo empty")),
    add(rule("PB-E11.4", on="event:otp_email_send_failed", then=[set_(neg=True, **_SENT)],
             label="failed send leaves sentTo empty")),
]

# ---------------------------------------------------------------------------------------------------------------- E042
E["E042"] = [
    observe("PB-N03"),
    add(rule("PB-N03.1", on="event:http_request", actor="cli_client",
             then=[set_("header.authorization", "client.stored_auth_token",
                        note="bare value, no scheme prefix; on every request")],
             label="CLI sends the bare token as Authorization header")),
    add(cons("PB-N03.2", "invariant", holds="req.auth_token == header.authorization",
             if_=["not has_prefix_ci(header.authorization, 'Bearer ')"],
             rel=[rel("depends_on", "PB-031.tok")],
             note="the CLI's authenticated commands (including auth-refresh) rely on the server accepting the token in that form",
             label="server accepts a raw token without scheme prefix")),
]

# ---------------------------------------------------------------------------------------------------------------- E043
_NO_REAPPLY = [emit("history:WorkflowExecutionUpdateAdmitted", to="new run", neg=True),
               create("update", where="update.run == workflow.new_run", neg=True, note="not reapplied to the new run")]
E["E043"] = [
    mod("TMP-037.1", set={"if": ["update.received_after_reset_point == true"], "then": _NO_REAPPLY,
                          "label": "Updates after the reset point are not reapplied to the new run"}, unset=["rel"]),
    mod("TMP-037.2", set={"if": ["update.received_after_reset_point == true"], "then": _NO_REAPPLY,
                          "label": "Updates after the reset point are not reapplied to the new run"}, unset=["rel"]),
    rm("TMP-037.3"),
    rm("TMP-037.4"),
    mod("TMP-023.max", set={"obs": ["TMP-023", "TMP-022"]}),
    add(rule("TMP-037.5", on="event:workflow_reset", actor="caller", mod="must",
             if_=["update.received_after_reset_point == true"],
             then=[emit(UWE, note="resend the Update")], label="callers must resend Updates lost by a reset")),
    add(cons("TMP-037.6", "absence", of="effect", effect=emit("history:WorkflowExecutionUpdateAdmitted"),
             note="the event is removed from the product", label="WorkflowExecutionUpdateAdmitted is never written")),
]

# ---------------------------------------------------------------------------------------------------------------- E044
E["E044"] = [
    mod("IMM-015.1", set={"on": TRASH_VIEW, "actor": "asset_owner",
                          "if": ["asset.owner_id == caller.id", "asset.deleted_at <= now - trash.retention"],
                          "label": "expired assets queued when their owner opens the trash view"}),
    add(cons("IMM-015.2", "absence", of="effect", effect=emit("job:AssetDelete", timing="scheduled"),
             label="permanent deletion only on demand, not automatically")),
]

# ---------------------------------------------------------------------------------------------------------------- E045 / E071
_ALLOC_GLOSS = mod("ACT-016.alloc", set={"gloss": "latest month with a non-zero budget amount"})
E["E045"] = [mod("ACT-016.max_after", set={"default": 120}), _ALLOC_GLOSS]
E["E071"] = [mod("ACT-016.max_after", set={"default": 120}), _ALLOC_GLOSS]
E["E068"] = [mod("ACT-016.max_after", set={"default": 36}), _ALLOC_GLOSS]

# ---------------------------------------------------------------------------------------------------------------- E046
_CLAMPED = "buffered[m] + clamp(req.amount, -buffered[m], max(to_budget[m], 0))"
E["E046"] = [
    mod("ACT-008.2", set={"then": [set_("buffered[m]", _CLAMPED),
                                   respond(body=_CLAMPED, note="the resulting total hold (no longer a boolean)")]}),
    mod("ACT-008.3", unset=["mod", "note"]),
    mod("ACT-008.4", set={"note": "repeating the same request accumulates; an over-large request succeeds with a smaller effect"}),
]

# ---------------------------------------------------------------------------------------------------------------- E047
E["E047"] = [
    mod("ACT-E06.1", set={"if": ["ui.for_next_month[m] > 0", "buffered[m] != 0"],
                          "note": "held amount > 0 with a non-zero manual hold means the held amount is a manual hold"}),
    add(rule("ACT-E06.2", on=MENU, via="desktop", if_=["not (ui.for_next_month[m] > 0 and buffered[m] != 0)"],
             then=[emit("ui:menu item 'Reset next month\\'s buffer'", neg=True)])),
]

# ---------------------------------------------------------------------------------------------------------------- E048
E["E048"] = [
    observe("ACT-N03"),
    add(rule("ACT-N03.1", on="call:archiveCategory",
             then=[set_("category.hidden", "true"),
                   set_("to_budget[k]", "to_budget[k]", neg=True, note="no month's To Budget is changed")],
             label="archiving marks the category hidden")),
    add(cons("ACT-N03.2", "invariant", holds="to_budget[k] == to_budget_before", enforced=["call:archiveCategory"],
             scope="every month k", label="archiving never changes any month's To Budget")),
    add(rule("ACT-N03.3", on="event:totals computed", if_=["category.archived"], then=[emit(INCL)],
             note="the archived category's budgeted amounts stay part of each month's total budgeted, so the money remains assigned")),
]

# ---------------------------------------------------------------------------------------------------------------- E049
E["E049"] = [
    mod("TMP-015.3", set={
        "then": [emit("history:WorkflowExecutionUpdateAdmitted", to="new run", note="carries the original request"),
                 create("update", where="update.run == workflow.new_run"),
                 set_("update.state", "'Admitted'"), set_("update.durable", "true"),
                 emit("msg:UpdateRequest", to="worker", note="delivered to the worker again")],
        "label": "Accepted Updates are carried over to the new run"}),
]

# ---------------------------------------------------------------------------------------------------------------- E050
def _rollback(uid, ev):
    return add(rule(uid, on=ev, if_=["hold.to_budget_after < 0"],
                    then=[set_("buffered[m]", "buffered[m]", note="the action is rolled back: pre-state restored"),
                          respond(error="unspecified", note="an error is reported")],
                    note="hold.to_budget_after = To Budget immediately after the hold action completes"))
E["E050"] = [
    observe("ACT-N02"),
    add(cons("ACT-N02.1", "invariant", holds="to_budget[m] >= 0",
             enforced=[HOLD, "call:holdBudgetForNextMonth"],
             label="a hold action never leaves To Budget below zero", note="checked after every hold action")),
    _rollback("ACT-N02.2", HOLD),
    _rollback("ACT-N02.3", "call:holdBudgetForNextMonth"),
]

# ---------------------------------------------------------------------------------------------------------------- E051
E["E051"] = [
    observe("IMM-N04"),
    add(rule("IMM-N04.1", on="time:trash retention elapsed",
             not_required=["owner.signed_in_again", "user.interaction"],
             then=[delete("file:asset_files", within="1d", timing="scheduled",
                          note="at the latest about one day after the retention period has passed")],
             label="expired asset's files removed without user interaction")),
    add(cons("IMM-N04.2", "invariant", holds="asset.removal_delay <= trash.retention + 1d",
             note="'about' one day: the bound is approximate", rel=[rel("see", "IMM-017.4")])),
]

# ---------------------------------------------------------------------------------------------------------------- E052
E["E052"] = [
    observe("ACT-N52"),
    add(rule("ACT-N52.1", on="call:transferCategory", if_=["req.amount > leftover[from]"],
             then=[respond(error="unspecified", note="the transfer is refused"),
                   set_("budget[from]", "budget[from] - req.amount", neg=True)],
             label="transfer refused when amount exceeds the source balance")),
    add(cons("ACT-N52.2", "invariant", holds="budget[from] >= 0 and leftover[from] >= 0",
             enforced=["call:transferCategory"], if_=["req.to != 'to-budget'"],
             label="category transfer never leaves the source negative")),
]

# ---------------------------------------------------------------------------------------------------------------- E053
E["E053"] = [
    mod("ACT-021.1", set={"if": ["to_budget[m] < 0 or req.amount != null", "leftover[m] > 0", "req.amount != 0"]}),
    add(rule("ACT-021.4", on="call:coverOverbudgeted", if_=["req.amount == 0"], then=[none()],
             label="an explicit amount of 0 is a no-op")),
]

# ---------------------------------------------------------------------------------------------------------------- E054
E["E054"] = [
    rm("IMM-017.1"),
    mod("IMM-017.2", set={"label": "nightly jobs no longer include the retention sweep"}, unset=["if"]),
    rm("IMM-017.start"), rm("IMM-017.cleanup"), rm("IMM-017.3"), rm("IMM-017.4"), rm("IMM-017.5"),
    add(rule("IMM-017.6", on=TRASH_VIEW, actor="asset_owner",
             then=[emit("job:AssetDeleteCheck", note="the check runs for that owner's assets only")],
             label="expired assets queued only when the owner opens the trash")),
    add(rule("IMM-017.7", on="time:trash retention elapsed", if_=["not owner.opened_trash_view"],
             then=[emit("job:AssetDelete", neg=True)], ep="inferred",
             rel=[rel("derived_from", "IMM-017.2"), rel("derived_from", "IMM-017.6")],
             label="owner never opens the trash: never expired automatically")),
]

# ---------------------------------------------------------------------------------------------------------------- E055
E["E055"] = [
    mod("ACT-E05.1", set={"if": ["buffered_auto[m] == 0"], "not_required": ["to_budget[m] > 0"],
                          "rel": [rel("see", "ACT-E03.1", "the hold action itself still does nothing when To Budget is not positive")]}),
    mod("ACT-E05.2", set={"if": ["buffered_auto[m] != 0"]}),
    rm("ACT-E05.3"),
    mod("ACT-E05.4", set={"then": [emit("ui:hold amount step"),
                                   set_("carryover[m]", "false", if_="category.kind == 'income'",
                                        note="every income category, that month; immediately on choosing the item (action of ACT-E16)")]},
        unset=["note"]),
]

# ---------------------------------------------------------------------------------------------------------------- E056
E["E056"] = [
    rm("TMP-034.1"),
    mod("TMP-034.kind", set={"values": ["acceptance", "completion"]}),
    add(cons("TMP-034.5", "invariant", holds="update.state != 'Admitted'", enforced=["event:registry_constructed"],
             scope="Updates loaded from mutable state", label="no Update is ever loaded in state Admitted")),
]

# ---------------------------------------------------------------------------------------------------------------- E057
E["E057"] = [
    mod("PB-006.dur", set={"min": 600, "default": 600}),
    mod("PB-006.2", set={"expr": "config.otp.enabled == false and (config.otp.duration < 600 or config.otp.length < 4)"}),
]

# ---------------------------------------------------------------------------------------------------------------- E058
E["E058"] = [
    observe("TMP-N51"),
    add(rule("TMP-N51.1", on=UWE, if_=["registry.inflight_count > config.history.maxInFlightUpdates"],
             then=[respond(error="ResourceExhausted", note="refused for exceeding the in-flight limit")],
             label="in-flight limit: refused only when strictly greater")),
    add(rule("TMP-N51.2", on=UWE, if_=["registry.inflight_count <= config.history.maxInFlightUpdates"],
             then=[respond(error="ResourceExhausted", neg=True)], label="at the limit a new Update is still admitted")),
    add(example("TMP-N51.e1", of="TMP-N51.2",
                given={"config.history.maxInFlightUpdates": 10, "registry.inflight_count": 10},
                expect={"update.admitted": True}, note="with the default of 10, an eleventh concurrent Update is still admitted")),
    mod("TMP-023.max", set={"obs": ["TMP-023", "TMP-022", "TMP-037", "TMP-N51"]}),
]

# ---------------------------------------------------------------------------------------------------------------- E059
E["E059"] = [
    mod("ACT-E09.1", set={"then": [emit("ui:menu item 'Enable auto hold'", note="or 'Disable auto hold'"),
                                   emit("ui:menu item 'Disable auto hold'", note="or 'Enable auto hold'"),
                                   emit("ui:menu item 'View transactions'")]}),
    add(rule("ACT-E09.2", on="ui:income category menu.view_transactions", via="desktop",
             then=[emit("ui:category transactions for the month")],
             label="transactions are reached through 'View transactions'")),
]

# ---------------------------------------------------------------------------------------------------------------- E060
_EN, _DIS = "ui:enable auto hold on income category", "ui:disable auto hold on income category"
E["E060"] = [
    observe("ACT-E15"),
    add(rule("ACT-E15.1", on=_EN, via="desktop", if_=["category.kind == 'income'"],
             then=[emit("call:resetHold", note="manual hold of the viewed month; first"),
                   set_("carryover[k]", "true", if_=RANGE_K, note="second; for each month k, that category")],
             rel=[rel("depends_on", "ACT-E04.1"), rel("depends_on", "ACT-E07.1")],
             label="desktop enable: reset manual hold, then flag fan-out")),
    add(cons("ACT-E15.2", "ordering", seq=["call:resetHold", "call:setCategoryCarryover"], strict=True, scope=_EN)),
    add(rule("ACT-E15.3", on=_DIS, via="desktop", if_=["category.kind == 'income'"],
             then=[set_("carryover[k]", "false", if_=RANGE_K, note="same range"), emit("call:resetHold", neg=True)],
             label="desktop disable: clears the flag, manual hold untouched")),
    add(rule("ACT-E15.4", on=_EN, via="mobile", if_=["category.kind == 'income'"],
             then=[set_("carryover[k]", "true", if_=RANGE_K), emit("call:resetHold", neg=True)],
             rel=[rel("contrasts", "ACT-E15.1")], label="mobile enable: never resets the manual hold")),
    add(rule("ACT-E15.5", on=_DIS, via="mobile", if_=["category.kind == 'income'"],
             then=[set_("carryover[k]", "false", if_=RANGE_K), emit("call:resetHold", neg=True)],
             label="mobile disable: never resets the manual hold")),
]

# ---------------------------------------------------------------------------------------------------------------- E061
E["E061"] = [
    mod("PB-003.1", set={
        "then": [create("otp"), set_("otp.record_ref", "record.id"), set_("otp.collection_ref", "collection.id"),
                 set_("otp.password", "random_digits(config.otp.length)"),
                 emit("email:otp_code", to="record.email", timing="sync", best_effort=True,
                      note="handed to the mail server; the request waits until the mail server accepts it; a delivery failure is only logged"),
                 respond(200, body={"otpId": "string"}, note="otpId is the id of the new OTP; sent only after the mail hand-off")],
        "label": "request-otp: create OTP, wait for mail hand-off, then 200"}),
    mod("PB-003.2", set={"seq": ["email:otp_code accepted by the mail server", "respond 200"], "strict": True},
        unset=["mod", "note"]),
    add(rule("PB-003.3", on="event:otp_email_send_failed",
             then=[emit("log:error"), respond(200, body={"otpId": "string"})],
             label="delivery failure is logged; the response is still 200")),
]

# ---------------------------------------------------------------------------------------------------------------- E062
_EXPIRED = "now - otp.created > config.otp.duration or now - otp.created > const.otp.max_age"
E["E062"] = [
    add(term("PB-008.cap", "const.otp.max_age", "constant", "duration", unit="s", default=300,
             gloss="hard cap that overrides the configured duration")),
    mod("PB-008.exp", set={"expr": _EXPIRED,
                           "note": "evaluated at use time against the collection's current duration setting"}),
    mod("PB-008.3", set={"then": [set_("otp.expired", _EXPIRED, note="already issued OTPs are retroactively shortened/extended")]}),
]

# ---------------------------------------------------------------------------------------------------------------- E063
E["E063"] = [
    observe("ACT-N56"),
    add(rule("ACT-N56.1", on="ui:transfer dialog", via="ui",
             then=[emit("ui:target option", neg=True, if_="option.category_id == req.from",
                        note="the source category itself is filtered out of the target choices")],
             label="source category cannot be picked as transfer target")),
    add(cons("ACT-N56.2", "ordering", seq=["ACT-N56.1", "call:transferCategory"], strict=True,
             note="filtered in the UI before any transfer action is sent")),
]

# ---------------------------------------------------------------------------------------------------------------- E064
E["E064"] = [
    mod("IMM-026.2", set={"then": [set_("stack.primary_asset_id", "max_by(stack.remaining_assets, asset.created_at)",
                                        note="the most recently created remaining asset")],
                          "label": "most recently created remaining asset promoted"}),
]

# ---------------------------------------------------------------------------------------------------------------- E065
E["E065"] = [
    mod("PB-034.dur", set={"min": 1, "gloss": "custom token duration; must be > 0; omitted = collection auth token duration"},
        unset=["default"]),
    mod("PB-034.3", set={"if": ["caller.class == 'superuser'", "req.duration != null", "req.duration <= 0"]}),
    mod("PB-034.4", set={
        "if": ["caller.class == 'superuser'", "req.duration == null or req.duration > 0"],
        "then": [create("auth_token", note="for the target record"), set_("token.refreshable", "false"),
                 set_("token.exp", "now + if(req.duration == null, config.token.auth.duration, req.duration)"),
                 set_("auth.method", "''"), create("mfa_session", neg=True), emit("email:login_alert", neg=True),
                 set_("resp.record.hidden_fields_visible", "false"), respond(200)]}),
]

# ---------------------------------------------------------------------------------------------------------------- E066
E["E066"] = [
    observe("PB-N02"),
    add(cons("PB-N02.1", "equivalence", mod="must", cases=["record.exists", "not record.exists"],
             observable=["timing"], rules=["PB-002.1", "PB-003.1"],
             note="both cases must complete within the same latency envelope, so that response time cannot be used to enumerate accounts",
             label="request-otp latency must not depend on record existence")),
]

# ---------------------------------------------------------------------------------------------------------------- E067
E["E067"] = [
    observe("TMP-N55"),
    add(rule("TMP-N55.1", on="msg:Rejection",
             then=[emit("metric:update_rejection_counter", note="incremented"),
                   emit("history:any_update_event", neg=True)],
             label="rejection increments a metric; nothing written to history")),
]

# ---------------------------------------------------------------------------------------------------------------- E069
E["E069"] = [
    mod("ACT-E01.1", set={"expr": "available_funds[m] + last_month_overspent[m] + total_budgeted[m] - buffered_selected[m]",
                          "note": "held amount = the month's selected hold (cell `buffered-selected`, see ACT-E13); total_budgeted is stored negated"}),
]

# ---------------------------------------------------------------------------------------------------------------- E070
E["E070"] = [
    mod("PB-024.4", set={"then": [respond(400, message="A different authentication method is required."),
                                  delete("mfa_session", note="the user has to start again from the first step")],
                         "label": "MFA: same method; session deleted, start again"}),
]

# ---------------------------------------------------------------------------------------------------------------- E072
E["E072"] = [mod("PB-030.auth", set={"default": 604800, "note": "7 days"})]

# ---------------------------------------------------------------------------------------------------------------- E073
E["E073"] = [
    observe("TMP-N54"),
    add(rule("TMP-N54.1", on="event:metrics_export",
             then=[emit("metric:gauge registry.inflight_count", to="per namespace",
                        note="number of Updates currently in the Registry"),
                   emit("metric:gauge config.history.maxInFlightUpdates", to="per namespace",
                        note="the configured value")],
             label="in-flight count and limit exported as gauges")),
]

# ---------------------------------------------------------------------------------------------------------------- E074
E["E074"] = [
    mod("PB-E01.1", set={"if": ["not record.exists", "event.record == null"],
                         "note": "no record matches the submitted email and no OnRecordRequestOTPRequest handler supplies one (PB-E02)",
                         "label": "request-otp: unknown email still answers 200"}),
    add(rule("PB-E01.3", on=OTP_REQ, actor="anyone", group="pb.request_otp", seq=1, if_=["record.lookup_error"],
             then=[respond(500, error="internal server error")],
             note="a record lookup error other than 'not found' is no longer masked",
             label="request-otp: lookup error is returned as 500")),
]

# ---------------------------------------------------------------------------------------------------------------- E075
E["E075"] = [
    mod("PB-E09.1", set={
        "if": ["req.password == otp.password", "record.verified == false", "otp.sent_to != ''",
               "otp.sent_to == record.email"],
        "not_required": ["resp.status == 200"],
        "then": [set_("record.verified", "true", best_effort=True,
                      note="a failure to save is only logged and does not fail the login")],
        "label": "OTP login marks the record verified"}, unset=["note"]),
    add(rule("PB-E09.2", on=OTP_AUTH,
             if_=["req.password == otp.password", "otp.sent_to == '' or otp.sent_to != record.email"],
             then=[set_("record.verified", "true", neg=True)],
             label="empty or different sentTo: verified state unchanged")),
    add(cons("PB-E09.3", "ordering", seq=["PB-E09.1", "event:auth_response"], strict=True,
             note="as soon as the OTP password has been validated; before and regardless of the outcome of the shared auth-response step (also when MFA still requires a second factor)")),
]

# ---------------------------------------------------------------------------------------------------------------- E076
E["E076"] = [
    observe("TMP-N53"),
    add(rule("TMP-N53.1", on="event:soft_timeout_response", actor="client", mod="may",
             if_=["resp.stage == 'ADMITTED'"],
             then=[emit(UWE, neg=True, note="the client can stop"), emit("call:PollWorkflowExecutionUpdate", note="later")],
             label="after an empty ADMITTED response the client may just poll later")),
    add(cons("TMP-N53.2", "invariant", holds="update.durable == true", if_=["update.state == 'Admitted'"],
             label="an admitted Update is retained by the server")),
    add(rule("TMP-N53.3", on="event:history_host_restart", if_=["update.state == 'Admitted'"],
             then=[delete("update", neg=True), emit("msg:UpdateRequest", to="worker", timing="eventually")],
             label="admitted Update reaches the worker despite a host restart")),
]

# ---------------------------------------------------------------------------------------------------------------- E077
_CAP = "otp.non_expired_count > const.otp.reuse_threshold"
E["E077"] = [
    observe("PB-N54"),
    add(cons("PB-N54.1", "invariant", holds="resp.body.fields == ['otpId']", if_=["record.exists", _CAP],
             scope=OTP_REQ, label="cap-reuse response body contains only otpId")),
    add(cons("PB-N54.2", "equivalence", cases=[_CAP, "otp.non_expired_count <= const.otp.reuse_threshold"],
             observable=["body"], rules=["PB-004.1", "PB-003.1"],
             label="reuse response body is exactly as for a newly created OTP")),
]

# ---------------------------------------------------------------------------------------------------------------- E078
E["E078"] = [
    observe("IMM-N51"),
    add(rule("IMM-N51.1", on=DEL_ASSETS, if_=["any_id(req.ids, asset.exists and asset.owner_id != caller.id)"],
             then=[set_("asset.status", "'trashed'", if_="asset.owner_id == caller.id",
                        note="the caller's own assets in the same request are trashed"),
                   set_("asset.status", "'trashed'", neg=True, if_="asset.owner_id != caller.id",
                        note="ids the caller does not own are skipped"),
                   respond(body={"skipped": "ids the caller does not own"})],
             label="DELETE /assets is best-effort: non-owned ids skipped")),
]

# ---------------------------------------------------------------------------------------------------------------- E079
E["E079"] = [
    observe("ACT-E13"),
    add(defn("ACT-E13.1", "buffered_selected[m]", "if(buffered[m] != 0, buffered[m], buffered_auto[m])",
             note="cell `buffered-selected`: the hold that reduces To Budget; a manual hold replaces, and is never added to, the automatic hold",
             label="manual hold replaces auto hold; 0 means absent")),
    add(cons("ACT-E13.2", "equivalence", cases=["buffered[m] == 0", "'no manual hold exists for month m'"],
             observable=["buffered_selected[m]"], rel=[rel("derived_from", "ACT-E13.1")])),
]

# ---------------------------------------------------------------------------------------------------------------- E080
E["E080"] = [
    rm("IMM-016.ret"),
    rm("IMM-016.e1"),
    mod("IMM-016.1", set={"if": ["config.trash.enabled == false"],
                          "then": [emit("job:AssetDelete", neg=True), delete("asset", neg=True,
                                   note="assets that already have a deletedAt are kept until the trash is enabled again")],
                          "label": "trash disabled: the deletion check does nothing"}),
    rm("IMM-016.2"),
    add(rule("IMM-016.3", on="change:config.trash", if_=["config.trash.enabled == true", "asset.deleted_at != null"],
             then=[set_("asset.effective_expiry", "asset.deleted_at + trash.retention")],
             rel=[rel("derived_from", "IMM-018.3")], note="trash.retention = the configured trash.days (IMM-015.ret)",
             label="after re-enabling, the configured trash.days applies")),
]

# ---------------------------------------------------------------------------------------------------------------- E081
E["E081"] = [
    mod("IMM-038.2", set={"then": [emit("ws:on_asset_restore", to="acting_user", note="payload: array of ids")],
                          "label": "restore all sends on_asset_restore"}, unset=["rel"]),
]

# ---------------------------------------------------------------------------------------------------------------- E082
E["E082"] = [
    observe("PB-N53"),
    add(rule("PB-N53.1", on="ui:sign out other devices", actor="client",
             then=[emit(REFRESH, note="called once; the client keeps the newly issued token")])),
    add(rule("PB-N53.2", on=REFRESH,
             then=[create("auth_token"),
                   set_("token.valid", "false", note="every previously issued token for that record, from that moment")],
             label="auth-refresh invalidates all previously issued tokens")),
]

# ---------------------------------------------------------------------------------------------------------------- E083
E["E083"] = [
    mod("ACT-E11.1", set={"expr": "buffered_selected[m]",
                          "note": "desktop client: figure shown in the budget summary and used in the To Budget menu; cell `buffered-selected`"}),
    add(defn("ACT-E11.2", "buffered_selected[m]", "if(buffered[m] != 0, buffered[m], buffered_auto[m])",
             note="the manual hold if non-zero, otherwise the automatic hold")),
]

# ---------------------------------------------------------------------------------------------------------------- E084
E["E084"] = [
    observe("IMM-N03"),
    add(rule("IMM-N03.1", on="http:POST /trash/restore/assets", actor="asset_owner", if_=["asset.status == 'trashed'"],
             then=[set_("asset.deleted_at", "null", note="the retention countdown stops")],
             note="only the owner explicitly restoring the asset stops the countdown",
             label="owner restore is the only way to stop the countdown")),
    add(cons("IMM-N03.2", "absence", of="effect", effect=set_("asset.deleted_at", "null"),
             if_=["asset.status == 'trashed'", "actor.kind == 'background_process'"],
             label="no background process takes an asset out of the trash")),
    add(cons("IMM-N03.3", "absence", of="effect", effect=set_("asset.deleted_at", "now"),
             if_=["asset.status == 'trashed'", "actor.kind == 'background_process'"],
             label="no background process restarts the countdown")),
]

# ---------------------------------------------------------------------------------------------------------------- E085
E["E085"] = [
    observe("PB-N51"),
    add(term("PB-N51.len", "config.otp.length", "config", "int", unit="chars", default=6, min=4, max=6,
             when="config.otp.enabled", scope="per auth collection",
             gloss="default applies to a new auth collection")),
]

# ---------------------------------------------------------------------------------------------------------------- E086
E["E086"] = [
    mod("ACT-E04.2", set={"if": ["buffered_auto[m] == 0"],
                          "label": "reset releases only manually held money"}),
    mod("ACT-E04.3", set={"label": "manual hold is 0 after a reset"}),
    add(rule("ACT-E04.4", on="call:resetHold", if_=["buffered_auto[m] != 0"],
             then=[set_("buffered_selected[m]", "0", neg=True)],
             rel=[rel("derived_from", "ACT-E04.1")],
             note="a manual hold of 0 means 'use the automatic hold' (ACT-E13): if any income category has auto hold set for that month, that automatic amount is still held",
             label="reset does not release money held by auto hold")),
]

# ---------------------------------------------------------------------------------------------------------------- E087
E["E087"] = [
    observe("ACT-N01"),
    add(term("ACT-N01.max", "const.month_picker.max_forward", "constant", "int", unit="mo", default=60)),
    add(rule("ACT-N01.1", on="ui:month picker", via="ui",
             if_=["target_month > current_month + const.month_picker.max_forward"],
             then=[emit("ui:jump to month", neg=True)], label="month picker: at most 60 months forward")),
    add(cons("ACT-N01.2", "invariant", holds="const.month_picker.max_forward >= const.range_max_after_current",
             rel=[rel("depends_on", "ACT-016.max_after")],
             note="sufficient to reach every existing budget month: budget months never exist further than 60 months after the current month",
             label="picker range reaches every existing budget month")),
    mod("ACT-016.max_after", set={"obs": ["ACT-016", "ACT-N01"]}),
]

# ---------------------------------------------------------------------------------------------------------------- E088
E["E088"] = [
    mod("TMP-029.timeout", set={"default": 10}),
    mod("TMP-029.2", set={"label": "Speculative WFT times out after 10s; normal WFT scheduled"}),
]

# ---------------------------------------------------------------------------------------------------------------- E089
E["E089"] = [
    mod("IMM-032.2", set={"if": ["asset.is_offline == true", "file.present == true"],
                          "not_required": ["asset.status != 'trashed'"],
                          "then": [set_("asset.is_offline", "false"), set_("asset.deleted_at", "null"),
                                   set_("asset.status", "'active'", note="in every case, including when the user had trashed the asset")],
                          "label": "file comes back: asset online and active again"}),
    rm("IMM-032.3"),
]

# ---------------------------------------------------------------------------------------------------------------- E090
E["E090"] = [rm(i) for i in ("ACT-022.1", "ACT-022.2", "ACT-022.3", "ACT-022.line", "ACT-022.4", "ACT-022.5",
                             "ACT-022.unc")]

# ---------------------------------------------------------------------------------------------------------------- E091
E["E091"] = [mod("TMP-024.max", set={"default": 41943040, "gloss": "0 disables the limit; default is 40*1024*1024"})]

# ---------------------------------------------------------------------------------------------------------------- E092
E["E092"] = [mod("PB-028.max", set={"default": 10})]

# ---------------------------------------------------------------------------------------------------------------- E093
E["E093"] = [
    add(rule("IMM-016.3", on=DEL_ASSETS, if_=["config.trash.enabled == false"],
             then=[emit("job:AssetDeleteCheck", timing="async",
                        note="triggered right after every delete request, in addition to the nightly run")],
             label="trash disabled: deletion check runs right after each delete")),
]

# ---------------------------------------------------------------------------------------------------------------- E094
E["E094"] = [
    observe("ACT-N51"),
    add(term("ACT-N51.max", "const.range_max_after_current", "constant", "int", unit="mo", default=24)),
    add(cons("ACT-N51.1", "invariant", holds="budget_range.end <= current_month + const.range_max_after_current",
             note="no allocation, however far in the future, extends the range beyond that",
             label="budget months never created more than 24 months ahead")),
]

# ---------------------------------------------------------------------------------------------------------------- E095
E["E095"] = [mod("PB-026.dur", set={"max": 43200})]

# ---------------------------------------------------------------------------------------------------------------- E096
E["E096"] = [
    observe("PB-N55"),
    add(rule("PB-N55.1", on="ui:dashboard record login origins", actor="superuser", mod="may", via="dashboard",
             if_=["caller.is_superuser"],
             then=[respond(body={"origins": [{"fingerprint": "origin.fingerprint", "created": "origin.created"}]},
                           note="list of the stored login origins of an auth record")],
             label="dashboard: superuser can view a record's login origins")),
]

# ---------------------------------------------------------------------------------------------------------------- E097
E["E097"] = [
    mod("TMP-002.2", set={"then": [emit("history:WorkflowExecutionUpdateAccepted"),
                                   set_("accepted_event.request", "update.request"),
                                   set_("update.request.location", "'history:WorkflowExecutionUpdateAccepted'")],
                          "label": "Accepted event always carries the request payload"}, unset=["if"]),
    rm("TMP-002.3"),
]

# ---------------------------------------------------------------------------------------------------------------- E098
E["E098"] = [mod("IMM-015.days", set={"default": 60})]

# ---------------------------------------------------------------------------------------------------------------- E099
E["E099"] = [
    observe("ACT-N55"),
    add(rule("ACT-N55.1", on="ui:hover to budget amount", via="ui",
             then=[emit("ui:breakdown line 'available funds'"), emit("ui:breakdown line 'overspent in the previous month'"),
                   emit("ui:breakdown line 'budgeted'"), emit("ui:breakdown line 'held for next month'")],
             label="hovering To Budget shows a four-line breakdown")),
    add(cons("ACT-N55.2", "invariant", holds="len(ui.to_budget_breakdown.lines) == 4")),
]

# ---------------------------------------------------------------------------------------------------------------- E100
E["E100"] = [
    mod("TMP-031.3", set={"then": [respond(error="InvalidArgument"),
                                   set_("req.update_id", "uuid()", neg=True,
                                        note="the server no longer generates a UUID; callers must supply an ID")]}),
]

# ---------------------------------------------------------------------------------------------------------------- E101
E["E101"] = [mod("PB-006.dur", set={"max": 3600})]

# ---------------------------------------------------------------------------------------------------------------- E102
E["E102"] = [
    observe("IMM-N52"),
    add(rule("IMM-N52.1", on="job:AssetDelete", not_required=["asset.is_offline == false"],
             then=[delete("file:original", note="always removed from disk, including for offline external-library assets")],
             label="permanent deletion always removes the original file")),
]

# ---------------------------------------------------------------------------------------------------------------- E103
_OFF = ["asset.is_offline == true", "asset.library.external == true"]
E["E103"] = [
    observe("IMM-N01"),
    add(rule("IMM-N01.1", on="event:library_scan", if_=["asset.is_offline == true", "file.present == true"],
             then=[set_("asset.is_offline", "false"), set_("asset.deleted_at", "null", note="leaves the trash view")],
             label="way 1: original file restored and a scan brings it online")),
    add(rule("IMM-N01.2", on="job:AssetDeleteCheck", if_=_OFF + ["asset.deleted_at <= now - trash.retention"],
             then=[emit("job:AssetDelete")], label="way 2: the retention period expires")),
    add(rule("IMM-N01.3", on="http:POST /trash/restore", if_=_OFF,
             then=[set_("asset.deleted_at", "null", neg=True), set_("asset.is_offline", "false", neg=True)])),
    add(rule("IMM-N01.4", on="http:POST /trash/restore/assets", if_=_OFF,
             then=[set_("asset.deleted_at", "null", neg=True), set_("asset.is_offline", "false", neg=True)])),
    add(rule("IMM-N01.5", on="http:POST /trash/empty", if_=_OFF,
             then=[delete("asset", neg=True, timing="eventually"), set_("asset.status", "'deleted'", neg=True)])),
    add(cons("IMM-N01.6", "absence", of="operation",
             expr="'a third way for an offline external-library asset to leave the trash view'",
             rel=[rel("see", "IMM-N01.1"), rel("see", "IMM-N01.2")],
             label="offline asset leaves the trash view in only two ways")),
]

# ---------------------------------------------------------------------------------------------------------------- E104
E["E104"] = [
    mod("ACT-008.2", set={"then": [set_("buffered[m]", "clamp(req.amount, 0, to_budget[m] + buffered[m])"),
                                   respond(body="true")],
                          "label": "hold: clamped amount REPLACES the manual hold"}),
    mod("ACT-008.3", unset=["mod", "note"]),
    rm("ACT-008.4"),
    rm("ACT-008.5"),
]

# ---------------------------------------------------------------------------------------------------------------- E105
E["E105"] = [mod("TMP-023.max", set={"default": 50})]
