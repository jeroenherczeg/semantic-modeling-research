#!/usr/bin/env python3
"""Build experiments/versioning/evolution/<repo>/{before,after}.jsonl (researcher D1).

Statements are authored here by hand; line numbers are located mechanically from the verbatim
quote at the respective SHA (single-line quotes, `near` disambiguates repeated lines).
The SAME id on both sides is the researcher's ground-truth identity decision (see expected_diff.json).
Run: .venv/bin/python -I experiments/versioning/tools/build_evolution.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from evlib import EVOL, locate, write_jsonl  # noqa: E402

RESEARCHER = "D1-versioning"


def ev(path, quote, kind="code", near=None, test_id=None):
    return dict(path=path, quote=quote, kind=kind, near=near, test_id=test_id)


def S(id, claim, evidence, epistemic="explicit", intent="observed", uncertainty="", conflicts="",
      hard="", **detail):
    return dict(id=id, claim=claim, evidence=evidence, epistemic=epistemic, intent=intent,
                uncertainty=uncertainty, conflicts=conflicts, hard_to_model=hard, detail=detail)


def materialise(repo, sha, stmts):
    out = []
    for s in stmts:
        evs = []
        for e in s["evidence"]:
            line = locate(repo, sha, e["path"], e["quote"], e["near"])
            d = dict(path=e["path"], lines=f"{line}-{line}", kind=e["kind"], quote=e["quote"])
            if e["test_id"]:
                d["test_id"] = e["test_id"]
            evs.append(d)
        out.append(dict(id=s["id"], repo=repo, sha=sha, claim=s["claim"], evidence=evs,
                        epistemic=s["epistemic"], intent=s["intent"], researcher=RESEARCHER,
                        uncertainty=s["uncertainty"], conflicts=s["conflicts"],
                        hard_to_model=s["hard_to_model"], detail=s["detail"]))
    return out


# =====================================================================================
# actual: "Add ability to auto hold funds for future months" (#4778)
# =====================================================================================
ACT_B = "02c59d9a1ce29c7fd6d231bc16e24d14d34e134b"
ACT_A = "47cb5e1ecf5ebfe420ccc0734c22010e3b9756f9"
ENV = "packages/loot-core/src/server/budget/envelope.ts"
ACTS = "packages/loot-core/src/server/budget/actions.ts"
APP = "packages/loot-core/src/server/budget/app.ts"
API = "packages/loot-core/src/server/api.ts"
TBM = "packages/desktop-client/src/components/budget/envelope/budgetsummary/ToBudgetMenu.tsx"
EBC = "packages/desktop-client/src/components/budget/envelope/EnvelopeBudgetComponents.tsx"
INC = "packages/desktop-client/src/components/budget/envelope/IncomeMenu.tsx"
MOB = "packages/desktop-client/src/components/mobile/budget/IncomeCategoryListItem.tsx"
QRY = "packages/desktop-client/src/queries/queries.ts"
QSL = "packages/desktop-client/src/queries/queriesSlice.ts"
RN = "upcoming-release-notes/4778.md"

# ---- statements that exist on both sides with an unchanged claim -------------------
act_E03 = S(
    "ACT-E03",
    "Holding money for next month (holdForNextMonth) only happens when the month's To Budget is strictly "
    "positive; otherwise nothing is written and the action returns false. The requested amount is clamped to "
    "at most the current To Budget (floored at 0) and at least minus the amount already manually held, and is "
    "added to the stored manual hold; the action then returns true.",
    [ev(ACTS, "if (toBudget > 0) {", near=389),
     ev(ACTS, "amount = Math.min(Math.max(amount, -buffered), Math.max(toBudget, 0));"),
     ev(ACTS, "return buffered + amount;"),
     ev(ACTS, "await setBuffer(month, bufferedAmount);")],
    hard="Saturating action with a silent no-op branch; the postcondition is 'as much as allowed'.",
    corresponds_to="ACT-008",
    depends_on=["ACT-E01"],
)
act_E07 = S(
    "ACT-E07",
    "Setting a category's carryover flag (budget/set-carryover) writes the flag for every month from the given "
    "start month through the latest budget month that exists at that moment; the action itself does not check "
    "the category's type.",
    [ev(ACTS, "const months = getAllMonths(startMonth);"),
     ev(ACTS, "setCarryover(table, category, dbMonth(month).toString(), flag);"),
     ev(ACTS, "return monthUtils.rangeInclusive(startMonth, latest);")],
    epistemic="explicit", intent="observed",
    hard="'From now on' is a finite fan-out over the months that currently exist.",
    corresponds_to="ACT-015",
)
act_E08 = S(
    "ACT-E08",
    "For an expense category, the carryover flag of month M decides what month M+1 receives: with the flag set "
    "the whole balance of M (also when negative) is carried into the category; with the flag off only a "
    "positive balance is carried and a negative balance is instead added (as a non-positive number) to M+1's "
    "'last month overspent', which reduces M+1's To Budget.",
    [ev(ENV, "(prevCarryover ? number(prevLeftover) : number(prevLeftoverPos)),"),
     ev(ENV, "return total + Math.min(0, number(leftover));"),
     ev(ENV, "return leftover < 0 ? 0 : leftover;")],
    hard="Conservation emerges from two formulas that read the same flag.",
    corresponds_to="ACT-003",
)
act_E10 = S(
    "ACT-E10",
    "The public API's budget-month summary reports `forNextMonth` as the value of the month's stored manual "
    "hold cell (`buffered`).",
    [ev(API, "forNextMonth: value('buffered') as number,")],
    corresponds_to="ACT-014",
    depends_on=["ACT-E01"],
)

act_before = [
    S("ACT-E01",
      "To Budget for a month = available funds + last month's overspending (a non-positive number) + total "
      "budgeted (stored negated) - the amount held for next month, where the held amount is the month's "
      "manually held amount (cell `buffered`).",
      [ev(ENV, "sheet.get().createDynamic(sheetName, 'to-budget', {"),
       ev(ENV, "'buffered',", near=165),
       ev(ENV, "number(totalBudgeted) -"),
       ev(ENV, "number(buffered),", near=172)],
      hard="Derived-value formula; the meaning of one operand is defined by another statement.",
      corresponds_to="ACT-004",
      formula="to_budget[m] = available_funds[m] + last_month_overspent[m] + total_budgeted[m] - buffered[m]"),
    S("ACT-E02",
      "The amount a month receives 'from last month' is the previous month's To Budget plus the previous "
      "month's manually held amount (`buffered`); the previous To Budget is not clamped at zero.",
      [ev(ENV, "dependencies: [`${prevSheetName}!to-budget`, `${prevSheetName}!buffered`],"),
       ev(ENV, "safeNumber(number(toBudget) + number(buffered)),")],
      corresponds_to="ACT-005",
      depends_on=["ACT-E01"],
      formula="from_last_month[m] = to_budget[m-1] + buffered[m-1]"),
    act_E03,
    S("ACT-E04",
      "Resetting the hold (budget/reset-hold) unconditionally writes a manual hold of 0 for the month. "
      "Afterwards nothing is held for next month: the whole previously held amount is back in that month's "
      "To Budget.",
      [ev(ACTS, "export async function resetHold({ month }: { month: string }): Promise<void> {"),
       ev(ACTS, "await setBuffer(month, 0);"),
       ev(ENV, "'buffered',", near=165)],
      epistemic="inferred",
      uncertainty="The 'nothing is held afterwards' consequence is derived from the To Budget formula (ACT-E01), not asserted by a test.",
      hard="The consequence lives in another statement's formula, not in the action's code.",
      corresponds_to="ACT-010",
      depends_on=["ACT-E01"]),
    S("ACT-E05",
      "In the desktop To Budget menu, 'Hold for next month' is offered only when To Budget is greater than 0 "
      "(the same condition as 'Move to a category'). Choosing it opens the hold-amount step and has no other "
      "effect.",
      [ev(TBM, "...(toBudget > 0"),
       ev(TBM, "text: t('Hold for next month'),"),
       ev(TBM, "onHoldBuffer?.();")],
      corresponds_to="ACT-012",
      depends_on=["ACT-E03"]),
    S("ACT-E06",
      "In the desktop To Budget menu, 'Reset next month's buffer' is offered whenever the amount held for next "
      "month is greater than 0.",
      [ev(TBM, "...(forNextMonth > 0"),
       ev(TBM, "name: 'reset-buffer',"),
       ev(QRY, "forNextMonth: 'buffered',")],
      corresponds_to="ACT-012",
      depends_on=["ACT-E04", "ACT-E11"]),
    act_E07,
    act_E08,
    S("ACT-E09",
      "On the desktop envelope budget, clicking an income category's received amount for a month opens that "
      "category's transactions for the month directly.",
      [ev(EBC, "<span onClick={() => onShowActivity(category.id, month)}>", near=577)],
      intent="observed"),
    act_E10,
    S("ACT-E11",
      "The 'for next month' figure the desktop client shows in the budget summary and uses in the To Budget "
      "menu is the month's manually held amount (cell `buffered`).",
      [ev(QRY, "forNextMonth: 'buffered',")],
      depends_on=["ACT-E01"]),
]

act_after = [
    S("ACT-E01",
      "To Budget for a month = available funds + last month's overspending (a non-positive number) + total "
      "budgeted (stored negated) - the amount held for next month, where the held amount is the month's "
      "selected hold (cell `buffered-selected`, see ACT-E13).",
      [ev(ENV, "sheet.get().createDynamic(sheetName, 'to-budget', {"),
       ev(ENV, "'buffered-selected',", near=199),
       ev(ENV, "number(totalBudgeted) -"),
       ev(ENV, "number(buffered),", near=206)],
      hard="Derived-value formula; the meaning of one operand is defined by another statement.",
      corresponds_to="ACT-004",
      depends_on=["ACT-E13"],
      formula="to_budget[m] = available_funds[m] + last_month_overspent[m] + total_budgeted[m] - buffered_selected[m]"),
    S("ACT-E02",
      "The amount a month receives 'from last month' is the previous month's To Budget plus the previous "
      "month's selected hold (`buffered-selected`, manual or automatic); the previous To Budget is not clamped "
      "at zero.",
      [ev(ENV, "`${prevSheetName}!buffered-selected`,"),
       ev(ENV, "safeNumber(number(toBudget) + number(buffered)),")],
      corresponds_to="ACT-005",
      depends_on=["ACT-E01", "ACT-E13"],
      formula="from_last_month[m] = to_budget[m-1] + buffered_selected[m-1]"),
    act_E03,
    S("ACT-E04",
      "Resetting the hold (budget/reset-hold) unconditionally writes a manual hold of 0 for the month. "
      "Because a manual hold of 0 means 'use the automatic hold' (ACT-E13), this releases only manually held "
      "money: if any income category has auto hold set for that month, that automatic amount is still held.",
      [ev(ACTS, "export async function resetHold({ month }: { month: string }): Promise<void> {"),
       ev(ACTS, "await setBuffer(month, 0);"),
       ev(ENV, "if (man !== 0) {")],
      epistemic="inferred",
      uncertainty="Derived by composing the unchanged action with the new selection rule; not asserted by a test.",
      hard="The action's code is byte-identical at both commits; its functional consequence changed because a statement it depends on changed.",
      corresponds_to="ACT-010",
      depends_on=["ACT-E01", "ACT-E13"]),
    S("ACT-E05",
      "In the desktop To Budget menu, 'Hold for next month' is offered whenever the month's automatic hold is 0, "
      "independent of To Budget (it is no longer tied to To Budget > 0, although the hold action itself still "
      "does nothing when To Budget is not positive, ACT-E03). Choosing the menu item opens the hold-amount "
      "step and, immediately on choosing it, clears the auto-hold flag of every income category for that month "
      "(ACT-E16).",
      [ev(TBM, "...(autoBuffered === 0"),
       ev(TBM, "text: t('Hold for next month'),"),
       ev(TBM, "onHoldBuffer?.();"),
       ev(TBM, "onBudgetAction?.(month, 'reset-income-carryover', {});", near=93)],
      uncertainty="Whether dropping the To Budget > 0 condition was intended is not stated; at the discovery SHA the item again requires To Budget > 0 (ACT-012).",
      conflicts="Menu offers an action that ACT-E03 turns into a no-op when To Budget <= 0.",
      corresponds_to="ACT-012",
      depends_on=["ACT-E03", "ACT-E13", "ACT-E16"]),
    S("ACT-E06",
      "In the desktop To Budget menu, 'Reset next month's buffer' is offered only when the amount held for next "
      "month is greater than 0 and the manual hold is non-zero (i.e. the held amount is a manual hold).",
      [ev(TBM, "...(forNextMonth > 0 && manualBuffered !== 0"),
       ev(TBM, "name: 'reset-buffer',"),
       ev(QRY, "manualBuffered: 'buffered',")],
      corresponds_to="ACT-012",
      depends_on=["ACT-E04", "ACT-E11", "ACT-E13"]),
    act_E07,
    act_E08,
    S("ACT-E09",
      "On the desktop envelope budget, clicking an income category's received amount for a month opens a menu "
      "with 'Enable auto hold' / 'Disable auto hold' and 'View transactions'; the category's transactions are "
      "reached through 'View transactions'.",
      [ev(EBC, "setIncomeMenuOpen(true);", near=603),
       ev(INC, "text: carryover ? t('Disable auto hold') : t('Enable auto hold'),"),
       ev(INC, "text: t('View transactions'),"),
       ev(INC, "onShowActivity(categoryId, month);")],
      intent="observed",
      depends_on=["ACT-E15"]),
    act_E10,
    S("ACT-E11",
      "The 'for next month' figure the desktop client shows in the budget summary and uses in the To Budget "
      "menu is the month's selected hold (cell `buffered-selected`: the manual hold if non-zero, otherwise the "
      "automatic hold).",
      [ev(QRY, "forNextMonth: 'buffered-selected',")],
      conflicts="ACT-E10: the public API still reports the manual hold only, so UI and API can now show different 'for next month' amounts for the same month.",
      depends_on=["ACT-E01", "ACT-E13"]),
    # ---- added by the change -----------------------------------------------------
    S("ACT-E13",
      "The hold that reduces To Budget for a month (`buffered-selected`) is the manually held amount if that is "
      "non-zero, otherwise the automatic hold. A manual hold replaces, and is never added to, the automatic "
      "hold; a manual hold of exactly 0 is indistinguishable from 'no manual hold'.",
      [ev(ENV, "sheet.get().createDynamic(sheetName, 'buffered-selected', {"),
       ev(ENV, "if (man !== 0) {"),
       ev(ENV, "return auto;")],
      hard="Zero doubles as 'absent'; precedence rule between two sources of one quantity.",
      corresponds_to="ACT-006",
      depends_on=["ACT-E14"]),
    S("ACT-E14",
      "The automatic hold of a month (`buffered-auto`) is the sum of that month's received amounts of every "
      "income category whose carryover flag for that same month is set. The flag is the same per-month, "
      "per-category carryover field that means 'rollover overspending' on an expense category (ACT-E08).",
      [ev(ENV, "sheet.get().createDynamic(sheetName, 'buffered-auto', {"),
       ev(ENV, "`${sheetName}!carryover-${c.id}`,"),
       ev(ENV, "return total + sumAmount;"),
       ev(RN, "Add ability to automatically hold funds in income categories for future months", kind="changelog")],
      intent="intended",
      hard="One stored field with two meanings depending on the category type.",
      corresponds_to="ACT-007",
      depends_on=["ACT-E08"]),
    S("ACT-E15",
      "Enabling auto hold on an income category from the desktop income menu first resets the manual hold of "
      "the viewed month (ACT-E04) and then sets the category's carryover flag from the viewed month through "
      "the latest existing month (ACT-E07); disabling it clears the flag over the same range and does not "
      "touch the manual hold. The mobile income balance menu sets or clears the flag the same way but never "
      "resets the manual hold.",
      [ev(INC, "if (!carryover) onBudgetAction(month, 'reset-hold');"),
       ev(INC, "flag: !carryover,"),
       ev(QSL, "startMonth: month,", near=683),
       ev(MOB, "onBudgetAction(month, 'carryover', {")],
      epistemic="inferred",
      uncertainty="The desktop/mobile difference is read from the two call sites; no test covers either.",
      hard="Composite action defined by the client, not the server; two entry points differ.",
      corresponds_to="ACT-011",
      depends_on=["ACT-E04", "ACT-E07", "ACT-E14"]),
    S("ACT-E16",
      "budget/reset-income-carryover clears the carryover (auto-hold) flag of every non-deleted income category "
      "for exactly one month (later months keep their flags); it is an undoable mutation.",
      [ev(ACTS, "export async function resetIncomeCarryover({"),
       ev(ACTS, "'SELECT * FROM v_categories WHERE is_income = 1 AND tombstone = 0',"),
       ev(ACTS, "await setCarryover(table, category.id, dbMonth(month).toString(), false);"),
       ev(APP, "mutator(undoable(actions.resetIncomeCarryover)),")],
      corresponds_to="ACT-012",
      depends_on=["ACT-E14"]),
    S("ACT-E17",
      "In the desktop To Budget menu, 'Disable current auto hold' is offered when the amount held for next "
      "month is greater than 0 and the manual hold is 0 (i.e. the held amount is an automatic hold); choosing "
      "it clears the auto-hold flags of all income categories for that month (ACT-E16).",
      [ev(TBM, "...(forNextMonth > 0 && manualBuffered === 0"),
       ev(TBM, "text: t('Disable current auto hold'),"),
       ev(TBM, "onBudgetAction?.(month, 'reset-income-carryover', {});", near=99)],
      corresponds_to="ACT-012",
      depends_on=["ACT-E11", "ACT-E13", "ACT-E16"]),
]

# =====================================================================================
# pocketbase: "otp changes - added sentTo field, allow e.Record to be nil when requesting OTP, etc."
# =====================================================================================
PB_B = "10a5c685ab0a189be6442e1f3adb58d7c8992109"
PB_A = "9f606bdeca20061b7a5c5327f77a2b51c436836c"
REQ = "apis/record_auth_otp_request.go"
REQT = "apis/record_auth_otp_request_test.go"
OTP = "apis/record_auth_with_otp.go"
OTPT = "apis/record_auth_with_otp_test.go"
MAIL = "mails/record.go"
CHG = "CHANGELOG.md"
COREAPP = "core/app.go"
OTPM = "core/otp_model.go"
MIG = "migrations/1640988000_init.go"

C_E03 = ("For an existing auth record (and while the issuance cap PB-E04 is not hit) request-otp creates a new OTP "
         "linked to the record and its collection with a random numeric password of the collection's configured "
         "OTP length, sends the OTP email in the background, and responds 200 with the new OTP's id.")
C_E04 = ("Per-record OTP issuance cap (skipped in dev mode): if the record already has more than 9 non-expired "
         "OTPs, request-otp creates no new OTP and sends no email; it responds 200 with the id of the most "
         "recently issued OTP.")
C_E05 = ("If the background OTP email fails to send, the just-created OTP is deleted and the error is logged; "
         "the client has already received 200 with that otpId.")
C_E06 = ("auth-with-otp answers every OTP-specific failure with the same generic 400 'Invalid or expired OTP': "
         "unknown otpId, OTP of a different collection than the one in the path, expired OTP, OTP whose auth "
         "record no longer exists, and wrong password.")
C_E07 = ("Brute-force guard on OTP verification: at most 5 auth-with-otp attempts per 180 seconds per (auth "
         "record, client IP); further attempts get 429 'Too many attempts, please try again later with a new "
         "OTP.' even when the submitted password is correct. The guard runs after the OTP and record are "
         "resolved and before the password is compared.")
C_E08 = ("A correctly presented OTP is deleted after the shared auth-response step returns without error - "
         "including when that step answered 401 with an mfaId because MFA is required; if the auth-response "
         "step fails (for example the AuthRule check), the OTP is not deleted. A failure to delete is only "
         "logged.")
C_E10 = ("A correct OTP on a collection with MFA enabled yields 401 with an mfaId and no token; with MFA "
         "disabled it yields 200 with token and record (the record's own email included, tokenKey and password "
         "never included).")

pb_E06 = S("PB-E06", C_E06,
           [ev(OTP, 'return e.BadRequestError("Invalid or expired OTP", err)'),
            ev(OTP, 'return e.BadRequestError("Invalid or expired OTP", errors.New("the OTP is for a different collection"))'),
            ev(OTP, 'return e.BadRequestError("Invalid or expired OTP", errors.New("the OTP is expired"))'),
            ev(OTP, 'return e.BadRequestError("Invalid or expired OTP", errors.New("incorrect password"))'),
            ev(OTPT, 'Name:   "otp for different collection",', kind="test", test_id="TestRecordAuthWithOTP/otp for different collection")],
           intent="intended",
           hard="Indistinguishability across five internal causes.",
           corresponds_to="PB-007")

pb_before = [
    S("PB-E01",
      "request-otp does not reveal whether an email belongs to an auth record: when looking up the record by "
      "the submitted email fails for ANY reason (no such record, or any other lookup error), the endpoint "
      "answers 200 with a freshly generated random otpId, creates no OTP and sends no email.",
      [ev(REQ, "record, err := e.App.FindAuthRecordByEmail(collection, form.Email)"),
       ev(REQ, "if err != nil {", near=35),
       ev(REQ, "// eagerly write a dummy 200 response as a very rudimentary user emails enumeration protection", kind="comment"),
       ev(REQT, 'Name:           "missing auth record",', kind="test", test_id="TestRecordRequestOTP/missing auth record"),
       ev(REQT, 't.Fatalf("Expected zero emails, got %d", app.TestMailer.TotalSend())', kind="test", test_id="TestRecordRequestOTP/missing auth record")],
      intent="intended",
      hard="Property over pairs of executions (existing vs missing email must look the same).",
      corresponds_to="PB-002"),
    S("PB-E02",
      "The OnRecordRequestOTPRequest hook fires only when an auth record matching the submitted email was "
      "found; for an unknown email no hook is triggered at all, so application code cannot intervene (for "
      "example to create the user on the fly).",
      [ev(REQT, 'ExpectedEvents: map[string]int{"*": 0},', kind="test", near=89, test_id="TestRecordRequestOTP/missing auth record"),
       ev(REQ, "return e.App.OnRecordRequestOTPRequest().Trigger(event, func(e *core.RecordCreateOTPRequestEvent) error {"),
       ev(REQ, 'return fmt.Errorf("failed to fetch %s record with email %s: %w", collection.Name, form.Email, err)')],
      intent="intended",
      hard="Extension-point contract: when a hook fires and with which (possibly nil) payload.",
      corresponds_to="PB-002"),
    S("PB-E03", C_E03,
      [ev(REQ, 'event.Password = security.RandomStringWithAlphabet(collection.OTP.Length, "1234567890")'),
       ev(REQ, "otp.SetRecordRef(e.Record.Id)"),
       ev(REQ, "// (in the background as a very basic timing attacks and emails enumeration protection)", kind="comment"),
       ev(REQT, 'Name:   "existing auth record (with < 9 non-expired)",', kind="test", test_id="TestRecordRequestOTP/existing auth record (with < 9 non-expired)"),
       ev(REQT, '"OnRecordValidate":           1,', kind="test", near=143, test_id="TestRecordRequestOTP/existing auth record (with < 9 non-expired)")],
      intent="intended", corresponds_to="PB-003", depends_on=["PB-E04"]),
    S("PB-E04", C_E04,
      [ev(REQ, "if totalRecent > 9 {"),
       ev(REQ, "otp = otps[0] // otps are DESC sorted"),
       ev(REQ, "if !e.App.IsDev() {"),
       ev(REQT, 'Name:   "existing auth record (with > 9 non-expired)",', kind="test", test_id="TestRecordRequestOTP/existing auth record (with > 9 non-expired)"),
       ev(REQT, 't.Fatalf("Expected 0 sent emails, got %d", app.TestMailer.TotalSend())', kind="test", test_id="TestRecordRequestOTP/existing auth record (with > 9 non-expired)")],
      intent="intended", corresponds_to="PB-004"),
    S("PB-E05", C_E05,
      [ev(REQ, "err = mails.SendRecordOTP(app, e.Record, otp.Id, e.Password)"),
       ev(REQ, 'app.Logger().Error("Failed to send OTP email", "error", errors.Join(err, e.App.Delete(otp)))')],
      epistemic="inferred", corresponds_to="PB-005", depends_on=["PB-E03"]),
    pb_E06,
    S("PB-E07", C_E07,
      [ev(OTP, 'err = checkRateLimit(e, "@pb_otp_"+event.Record.Id, core.RateLimitRule{MaxRequests: 5, Duration: 180})'),
       ev(OTP, "// since otps are usually simple digit numbers we enforce an extra rate limit rule to prevent enumerations", kind="comment"),
       ev(OTP, 'return e.TooManyRequestsError("Too many attempts, please try again later with a new OTP.", nil)'),
       ev(OTPT, '{otpAId, "123456", 429}, // reject even if it is correct', kind="test", test_id="TestRecordAuthWithOTPManualRateLimiterCheck"),
       ev("apis/middlewares_rate_limit.go", "key := e.RealIP()")],
      intent="intended", corresponds_to="PB-009"),
    S("PB-E08", C_E08,
      [ev(OTP, "err = RecordAuthResponse(e.RequestEvent, e.Record, core.MFAMethodOTP, nil)"),
       ev(OTP, "if e.OTP != nil {"),
       ev(OTP, "err = e.App.Delete(e.OTP)"),
       ev(OTP, 'e.App.Logger().Error("Failed to delete used OTP", "error", err, "otpId", e.OTP.Id)'),
       ev(OTPT, '"OnModelDelete":             1, // otp delete', kind="test", near=225, test_id="TestRecordAuthWithOTP/valid otp with valid password")],
      epistemic="inferred", intent="intended", corresponds_to="PB-010", depends_on=["PB-E10"]),
    S("PB-E09",
      "Authenticating with a valid OTP never changes the record's `verified` state. The stated reason: it is "
      "not known whether the OTP reached the user through their email address (it could have come through "
      "another channel such as SMS).",
      [ev(OTP, "// note: we don't update the user verified state the same way as in the password reset confirmation", kind="comment"),
       ev(OTP, "// at the moment because it is not clear whether the otp confirmation came from the user email", kind="comment"),
       ev(OTP, "// (e.g. it could be from an sms or some other channel)", kind="comment")],
      intent="intended",
      hard="A negative requirement whose only source is a code comment giving the rationale.",
      corresponds_to="PB-012"),
    S("PB-E10", C_E10,
      [ev(OTPT, 'Name:   "valid otp with valid password",', kind="test", test_id="TestRecordAuthWithOTP/valid otp with valid password"),
       ev(OTPT, 'ExpectedContent: []string{`"mfaId":"`},', kind="test", near=215, test_id="TestRecordAuthWithOTP/valid otp with valid password"),
       ev(OTPT, 'Name:   "valid otp with valid password (disabled MFA)",', kind="test", test_id="TestRecordAuthWithOTP/valid otp with valid password (disabled MFA)")],
      intent="intended", corresponds_to="PB-022"),
]

pb_after = [
    S("PB-E01",
      "request-otp does not reveal whether an email belongs to an auth record: when no record matches the "
      "submitted email (and no OnRecordRequestOTPRequest handler supplies one, PB-E02) the endpoint answers 200 "
      "with a freshly generated random otpId, creates no OTP and sends no email. A record lookup error other "
      "than 'not found' is no longer masked: it is returned as a 500 internal server error.",
      [ev(REQ, "if err != nil && !errors.Is(err, sql.ErrNoRows) {"),
       ev(REQ, 'return e.InternalServerError("", err)'),
       ev(REQ, "if e.Record == nil {"),
       ev(REQ, "// write a dummy 200 response as a very rudimentary user emails enumeration protection", kind="comment"),
       ev(REQT, 'Name:           "missing auth record",', kind="test", test_id="TestRecordRequestOTP/missing auth record"),
       ev(REQT, 't.Fatalf("Expected zero emails, got %d", app.TestMailer.TotalSend())', kind="test", test_id="TestRecordRequestOTP/missing auth record")],
      intent="intended",
      uncertainty="The 500 branch has no test; whether it weakens the non-disclosure property depends on which lookup errors can occur.",
      hard="Property over pairs of executions (existing vs missing email must look the same).",
      corresponds_to="PB-002", depends_on=["PB-E02"]),
    S("PB-E02",
      "The OnRecordRequestOTPRequest hook fires for every valid request-otp call, also when no auth record "
      "matches the submitted email; in that case the event's Record is nil and a handler may assign a record "
      "(for example a user it creates on the fly), after which the request proceeds as for an existing record.",
      [ev(CHG, "- ⚠️ Changed `OnRecordRequestOTPRequest` hook to be triggered even if there is no record matching the email (aka. `e.Record` could be `nil`), allowing you to manually create a new user with", kind="changelog"),
       ev(COREAPP, "// [RecordCreateOTPRequestEvent.Record] could be nil if no matching identity is found, allowing", kind="comment"),
       ev(REQT, '"OnRecordRequestOTPRequest": 1,', kind="test", near=91, test_id="TestRecordRequestOTP/missing auth record"),
       ev(REQ, "if e.Record == nil {")],
      intent="intended",
      hard="Extension-point contract: when a hook fires and with which (possibly nil) payload.",
      corresponds_to="PB-002"),
    S("PB-E03", C_E03,
      [ev(REQ, 'event.Password = security.RandomStringWithAlphabet(collection.OTP.Length, "1234567890")'),
       ev(REQ, "otp.SetRecordRef(e.Record.Id)"),
       ev(REQ, "// (in the background as a very basic timing attacks and emails enumeration protection)", kind="comment"),
       ev(REQT, 'Name:   "existing auth record (with < 9 non-expired)",', kind="test", test_id="TestRecordRequestOTP/existing auth record (with < 9 non-expired)"),
       ev(REQT, '"OnRecordValidate":           2,', kind="test", near=147, test_id="TestRecordRequestOTP/existing auth record (with < 9 non-expired)")],
      intent="intended", corresponds_to="PB-003", depends_on=["PB-E04"]),
    S("PB-E04", C_E04,
      [ev(REQ, "if totalRecent > 9 {"),
       ev(REQ, "otp = otps[0] // otps are DESC sorted"),
       ev(REQ, "if !e.App.IsDev() {"),
       ev(REQT, 'Name:   "existing auth record (with > 9 non-expired)",', kind="test", test_id="TestRecordRequestOTP/existing auth record (with > 9 non-expired)"),
       ev(REQT, 't.Fatalf("Expected 0 sent emails, got %d", app.TestMailer.TotalSend())', kind="test", test_id="TestRecordRequestOTP/existing auth record (with > 9 non-expired)")],
      intent="intended", corresponds_to="PB-004"),
    S("PB-E05", C_E05,
      [ev(REQ, "err = mails.SendRecordOTP(originalApp, e.Record, otp.Id, e.Password)"),
       ev(REQ, 'originalApp.Logger().Error("Failed to send OTP email", "error", errors.Join(err, originalApp.Delete(otp)))')],
      epistemic="inferred",
      uncertainty="The app handle used for sending and for the cleanup delete changed from the hook event's app to the app captured before the hook; assumed equivalent unless the hook chain runs inside a transaction.",
      corresponds_to="PB-005", depends_on=["PB-E03"]),
    pb_E06,
    S("PB-E07", C_E07,
      [ev(OTP, 'err = checkRateLimit(e, "@pb_otp_"+event.Record.Id, core.RateLimitRule{MaxRequests: 5, Duration: 180})'),
       ev(OTP, "// since otps are usually simple digit numbers, enforce an extra rate limit rule as basic enumaration protection", kind="comment"),
       ev(OTP, 'return e.TooManyRequestsError("Too many attempts, please try again later with a new OTP.", nil)'),
       ev(OTPT, '{otpAId, "123456", 429}, // reject even if it is correct', kind="test", test_id="TestRecordAuthWithOTPManualRateLimiterCheck"),
       ev("apis/middlewares_rate_limit.go", "key := e.RealIP()")],
      intent="intended", corresponds_to="PB-009"),
    S("PB-E08", C_E08,
      [ev(OTP, "err = RecordAuthResponse(e.RequestEvent, e.Record, core.MFAMethodOTP, nil)"),
       ev(OTP, "err = e.App.Delete(e.OTP)"),
       ev(OTP, 'e.App.Logger().Error("Failed to delete used OTP", "error", err, "otpId", e.OTP.Id)'),
       ev(OTPT, '"OnModelDelete":             1, // otp delete', kind="test", near=225, test_id="TestRecordAuthWithOTP/valid otp with valid password (enabled MFA)")],
      epistemic="inferred", intent="intended",
      uncertainty="The nil guard around the delete was removed; equivalent unless a hook handler clears the event's OTP.",
      corresponds_to="PB-010", depends_on=["PB-E10"]),
    S("PB-E09",
      "Authenticating with a valid OTP marks the record as verified when all of these hold: the record is not "
      "yet verified, the OTP's sentTo is non-empty, and sentTo equals the record's current email. This happens "
      "as soon as the OTP password has been validated, before and regardless of the outcome of the shared "
      "auth-response step (so also when MFA still requires a second factor). With an empty or different sentTo "
      "the verified state is left unchanged. A failure to save the verified state is only logged and does not "
      "fail the login.",
      [ev(OTP, 'if !e.Record.Verified() && otpSentTo != "" && e.Record.Email() == otpSentTo {'),
       ev(OTP, "// note: don't wait for success auth response (it could fail because of MFA) and because we already validated the OTP above", kind="comment"),
       ev(OTP, 'e.App.Logger().Error("Failed to update record verified state after successful OTP validation",'),
       ev(OTPT, 't.Fatal("Expected the user to remain unverified because sentTo != email")', kind="test", test_id="TestRecordAuthWithOTP/valid otp with valid password and empty sentTo (disabled MFA)"),
       ev(OTPT, 't.Fatal("Expected the user to be marked as verified")', kind="test", test_id="TestRecordAuthWithOTP/valid otp with valid password and nonempty sentTo=email (disabled MFA)"),
       ev(CHG, "This allow us on valid `auth-with-otp` request to automatically mark the user email as verified.", kind="changelog")],
      intent="intended",
      hard="Side effect decoupled from the final response; polarity of the rule flipped from 'never' to 'when provenance is known'.",
      corresponds_to="PB-012", depends_on=["PB-E11"]),
    S("PB-E10", C_E10,
      [ev(OTPT, 'Name:   "valid otp with valid password (enabled MFA)",', kind="test", test_id="TestRecordAuthWithOTP/valid otp with valid password (enabled MFA)"),
       ev(OTPT, 'ExpectedContent: []string{`"mfaId":"`},', kind="test", near=215, test_id="TestRecordAuthWithOTP/valid otp with valid password (enabled MFA)"),
       ev(OTPT, 'Name:   "valid otp with valid password and empty sentTo (disabled MFA)",', kind="test", test_id="TestRecordAuthWithOTP/valid otp with valid password and empty sentTo (disabled MFA)")],
      intent="intended", corresponds_to="PB-022"),
    # ---- added by the change -----------------------------------------------------
    S("PB-E11",
      "After the OTP email has actually been sent, the OTP's sentTo is set to the first recipient address of "
      "that mail - only if the OTP still exists and its sentTo is still empty (an already assigned sentTo is "
      "never overwritten). If the send is intercepted by an OnMailerRecordOTPSend handler (no mail sent) or "
      "fails, sentTo stays empty. Failures to find or update the OTP are only logged.",
      [ev(MAIL, 'return nil // was already sent to another target'),
       ev(MAIL, "otp.SetSentTo(toAddress)"),
       ev(MAIL, "toAddress = e.Message.To[0].Address"),
       ev(MAIL, '// This method will also update the "sentTo" field of the related OTP record to the mail sent To address (if the OTP exists and not already assigned).', kind="comment"),
       ev(REQT, 't.Fatalf("Expected to find 1 OTP with sentTo %q, found %d", "test@example.com", len(otps))', kind="test", test_id="TestRecordRequestOTP/existing auth record (with < 9 non-expired)"),
       ev(REQT, 't.Fatalf("Expected to find 0 OTPs with sentTo %q, found %d", "test@example.com", len(otps))', kind="test", test_id="TestRecordRequestOTP/existing auth record with intercepted email (with < 9 non-expired)")],
      intent="intended",
      hard="Happens in a background routine after the HTTP response; ordering against a fast auth-with-otp call is not guaranteed.",
      corresponds_to="PB-005", depends_on=["PB-E03", "PB-E12"]),
    S("PB-E12",
      "OTP records have a hidden system text field `sentTo` recording where the OTP was delivered. It is managed "
      "programmatically or by superusers and may hold any string (email, phone, messenger id, ...), not only "
      "an email address.",
      [ev(MIG, 'Name:   "sentTo",'),
       ev(CHG, "- Added new `sentTo` system field to the `_otps` collection (it is managed programmatically or by superusers; it could be anything - email, phone, messanger app id, etc.).", kind="changelog"),
       ev(OTPM, "// It could be any string value (email, phone, message app id, etc.)", kind="comment")],
      intent="intended"),
]


def main():
    for repo, b, a, before, after in (("actual", ACT_B, ACT_A, act_before, act_after),
                                      ("pocketbase", PB_B, PB_A, pb_before, pb_after)):
        rb, ra = materialise(repo, b, before), materialise(repo, a, after)
        write_jsonl(EVOL / repo / "before.jsonl", rb)
        write_jsonl(EVOL / repo / "after.jsonl", ra)
        print(repo, "before", len(rb), "after", len(ra),
              "evidence", sum(len(r["evidence"]) for r in rb), sum(len(r["evidence"]) for r in ra))


if __name__ == "__main__":
    main()
