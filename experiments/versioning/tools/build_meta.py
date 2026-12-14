#!/usr/bin/env python3
"""Write change.json, expected_diff.json and bugfix.json for each evolution case (researcher D1).

`files_touched` is taken mechanically from `git diff --name-only before after`; everything else is the
researcher's hand-written ground truth. Evidence in bugfix.json carries its own sha per entry.
Run: .venv/bin/python -I experiments/versioning/tools/build_meta.py
"""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from evlib import EVOL, REPOS, locate  # noqa: E402


def files_touched(repo, b, a):
    r = subprocess.run(["git", "-c", "core.hooksPath=/dev/null", "-C", str(REPOS / repo), "diff", "--name-only", b, a],
                       capture_output=True, text=True, check=True)
    return r.stdout.split("\n")[:-1]


def E(repo, sha, path, quote, kind="code", near=None, note=None):
    line = locate(repo, sha, path, quote, near)
    d = dict(sha=sha, path=path, lines=f"{line}-{line}", kind=kind, quote=quote)
    if note:
        d["note"] = note
    return d


def dump(p, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=1, ensure_ascii=False) + "\n")


# ------------------------------------------------------------------------------- actual
ACT_B = "02c59d9a1ce29c7fd6d231bc16e24d14d34e134b"
ACT_A = "47cb5e1ecf5ebfe420ccc0734c22010e3b9756f9"

act_change = {
    "repo": "actual",
    "url": "https://github.com/actualbudget/actual",
    "before_sha": ACT_B,
    "after_sha": ACT_A,
    "relation": "after_sha is a single squash commit whose only parent is before_sha",
    "upstream_reference": {"pr": "#4778", "commit": ACT_A,
                           "title": "Add ability to auto hold funds for future months (#4778)",
                           "author_date": "2025-06-05",
                           "in_repo_note": "upcoming-release-notes/4778.md (category: Features)"},
    "relation_to_discovery_sha": "after_sha is an ancestor of the discovery SHA 20b629eb...; the area kept evolving "
                                 "(e.g. the To Budget menu condition of ACT-E05 changed again before discovery, see ACT-012).",
    "description": "Before the change, the only way to keep money out of a month's To Budget was a manual per-month "
                   "hold amount. The change lets an income category be flagged 'auto hold' (re-using the per-month "
                   "carryover flag that means 'rollover overspending' on expense categories); the month's received "
                   "amounts of flagged income categories form an automatic hold. To Budget and 'from last month' now "
                   "subtract/add a *selected* hold (manual if non-zero, else automatic) instead of the manual hold. "
                   "The desktop To Budget menu and the income-category cell were reworked to offer the new actions, "
                   "and a server action that clears the income flags of one month was added. The public API summary "
                   "was not touched.",
    "files_touched": files_touched("actual", ACT_B, ACT_A),
    "evidence_kinds_available": "code and one release note; no tests and no in-repo docs for this area at either SHA",
}

act_diff = {
    "repo": "actual", "before_sha": ACT_B, "after_sha": ACT_A,
    "identity_rule_used": "A statement keeps its id when it still answers the same question about the same "
                          "subject and trigger (see FINDINGS.md section 2); the answer may change.",
    "counts": {"before": 11, "after": 16, "added": 5, "modified": 7, "removed": 0,
               "unchanged": 4, "textually_different_functionally_unchanged": 0},
    "added": [
        {"id": "ACT-E13", "summary": "selected hold = manual if non-zero else automatic",
         "identity": "New question (which hold applies when two exist); nothing before answered it because only one hold existed."},
        {"id": "ACT-E14", "summary": "automatic hold = received amounts of flagged income categories",
         "identity": "New derived quantity. Not a modification of ACT-E08 although it gives the same stored flag a second meaning: ACT-E08's answer for expense categories is unchanged."},
        {"id": "ACT-E15", "summary": "enable/disable auto hold from the income menu (desktop resets manual hold first, mobile does not)",
         "identity": "New user action."},
        {"id": "ACT-E16", "summary": "budget/reset-income-carryover clears income flags for one month",
         "identity": "New server action."},
        {"id": "ACT-E17", "summary": "'Disable current auto hold' menu item and its condition",
         "identity": "New menu item. Considered and rejected: treating it as a split of ACT-E06 (see splits_and_merges)."},
    ],
    "modified": [
        {"id": "ACT-E01", "kind": "operand redefined",
         "before": "held amount = manual hold (`buffered`)", "after": "held amount = selected hold (`buffered-selected`)",
         "identity": "Same derived quantity (To Budget), same formula shape; one operand now refers to a different statement."},
        {"id": "ACT-E02", "kind": "operand redefined",
         "before": "from last month = prev To Budget + prev manual hold", "after": "... + prev selected hold",
         "identity": "Same derived quantity."},
        {"id": "ACT-E04", "kind": "consequence changed, source code byte-identical",
         "before": "reset => nothing held for next month", "after": "reset => only the manual hold is released; an automatic hold still applies",
         "identity": "Same action. The cited action code did not change at all; the statement changed only because ACT-E01's operand changed. "
                     "A code diff over the statement's evidence would report 'unchanged'."},
        {"id": "ACT-E05", "kind": "condition replaced + side effect added",
         "before": "offered when To Budget > 0; no side effect", "after": "offered when automatic hold == 0 (To Budget no longer required); choosing it clears the month's income auto-hold flags",
         "identity": "Same menu item (same label, same resulting step)."},
        {"id": "ACT-E06", "kind": "condition narrowed",
         "before": "offered when held > 0", "after": "offered when held > 0 AND manual hold != 0",
         "identity": "Same menu item; its old condition space is now shared with the new ACT-E17."},
        {"id": "ACT-E09", "kind": "outcome replaced",
         "before": "click opens the category's transactions", "after": "click opens a menu; transactions are one item in it",
         "identity": "Same trigger (click on income received cell). Borderline: could be seen as remove + add; kept as one identity because the trigger and the reachable goal persist."},
        {"id": "ACT-E11", "kind": "binding changed",
         "before": "UI 'for next month' = manual hold", "after": "UI 'for next month' = selected hold",
         "identity": "Same displayed figure."},
    ],
    "removed": [],
    "unchanged": [
        {"id": "ACT-E03", "note": "claim identical; cited code lines byte-identical (same line numbers)"},
        {"id": "ACT-E07", "note": "claim identical; cited code identical. The action is now also used for income categories (ACT-E15) but its own rule did not change."},
        {"id": "ACT-E08", "note": "claim identical; cited code identical"},
        {"id": "ACT-E10", "note": "claim identical; cited code identical. BUT see derived_effects: its relation to ACT-E01/E11 changed."},
    ],
    "textually_different_functionally_unchanged": [],
    "out_of_scope_textual_changes": [
        "EnvelopeBudgetComponents.tsx: comment typo 'ue to' -> 'due to' (no behavior).",
        "EnvelopeBudgetComponents.tsx: notification text apostrophe changed (’ -> ‘) in 'Budget set to last month‘s budget.' - user-visible text, not covered by any statement here.",
        "BalanceMenu.tsx: three callback props became optional (type-level only).",
    ],
    "keeps_identity": ["ACT-E01", "ACT-E02", "ACT-E03", "ACT-E04", "ACT-E05", "ACT-E06", "ACT-E07", "ACT-E08",
                       "ACT-E09", "ACT-E10", "ACT-E11"],
    "splits_and_merges": [
        {"candidate": "ACT-E06 -> {ACT-E06, ACT-E17}",
         "decision": "not a split",
         "reason": "The old condition (held > 0) is now partitioned between two menu items, which looks like a split of the "
                   "condition space. But the actions differ (reset manual hold vs clear income flags), so ACT-E17 answers a new "
                   "question. Recorded as modify(E06) + add(E17) with a derived_from link E17 -> E06."},
    ],
    "derived_effects": [
        {"statements": ["ACT-E10", "ACT-E01", "ACT-E11"],
         "effect": "Before, the API's forNextMonth (E10) equalled the amount subtracted in To Budget (E01) and the UI figure (E11). "
                   "After, E10 is unchanged but E01/E11 moved to the selected hold, so the API summary no longer adds up under auto hold. "
                   "No statement that changed mentions the API; the inconsistency is only visible through E10's dependency on E01.",
         "discovery_counterpart": "ACT-014 records exactly this inconsistency at the discovery SHA."},
        {"statements": ["ACT-E05", "ACT-E03"],
         "effect": "After the change the menu can offer 'Hold for next month' when To Budget <= 0, where the unchanged E03 makes it a no-op."},
    ],
    "granularity_note": "Discovery observation ACT-012 corresponds to parts of ACT-E05, ACT-E06, ACT-E16 and ACT-E17 here; "
                        "ACT-011 corresponds to ACT-E15. Two extractions of the same code chose different statement boundaries.",
}

act_bugfix = {
    "repo": "actual",
    "classification": "CONTESTED bug fix - recorded because it is NOT a clean 'restore specified behavior' case",
    "upstream_reference": {"pr": "#7272", "issue": "#7131",
                           "title": "Fix leftover balance usage in budget covering logic (#7131) (#7272)",
                           "release_note_category": "Bugfixes"},
    "shas": {"original": "6bb90efad3c1758458034b0f03dd91ee8f465e5c",
             "feature_that_changed_behavior": "0043577695ba7ac56d39bb35e0e8d87564bac9b6",
             "before_fix": "9232e0d91030f882acc5b545f4a8a1ec320c9374",
             "fix": "53db33a2b2727d449b53cc60dc552c6210860f92"},
    "affected_discovery_observation": "ACT-021",
    "timeline": [
        "original (parent of #5988): covering an over-budgeted month from a category subtracts the whole negative To Budget from that category's budget, with no guard at all.",
        "#5988 (feature 'allow entering amount'): adds a guard and clamp based on the covering category's BUDGETED amount for the month.",
        "#7272 (labelled Bugfixes): guard and clamp now use the covering category's BALANCE (leftover).",
    ],
    "evidence": [
        E("actual", "6bb90efad3c1758458034b0f03dd91ee8f465e5c", "packages/loot-core/src/server/budget/actions.ts",
          "await setBudget({ category, month, amount: categoryBudget + toBudget });", note="original: unguarded"),
        E("actual", "9232e0d91030f882acc5b545f4a8a1ec320c9374", "packages/loot-core/src/server/budget/actions.ts",
          "if (amountToCover >= 0 || categoryBudget <= 0) {", note="before fix: guard on budgeted amount"),
        E("actual", "9232e0d91030f882acc5b545f4a8a1ec320c9374", "packages/loot-core/src/server/budget/actions.ts",
          "// Don't allow the budget of the covering category to go negative.", kind="comment",
          note="before fix: the comment states the budget-based clamp as the intent"),
        E("actual", "53db33a2b2727d449b53cc60dc552c6210860f92", "packages/loot-core/src/server/budget/actions.ts",
          "if (amountToCover >= 0 || categoryLeftover <= 0) {", note="fix: guard on balance"),
        E("actual", "53db33a2b2727d449b53cc60dc552c6210860f92", "packages/loot-core/src/server/budget/actions.ts",
          "// Don't exceed the available balance of the covering category.", kind="comment"),
        E("actual", "53db33a2b2727d449b53cc60dc552c6210860f92", "upcoming-release-notes/7272.md",
          "Fixed an issue that prevented category's leftover from being able to cover an overbudgeted amount.", kind="changelog"),
        E("actual", "53db33a2b2727d449b53cc60dc552c6210860f92", "packages/loot-core/src/server/budget/actions.test.ts",
          "it('partially covers the overbudget when category leftover is insufficient', async () => {", kind="test",
          note="tests for this behavior first appear WITH the fix"),
    ],
    "should_spec_change": "It depends on what the accepted specification said before the fix, and the repository cannot tell us. "
                          "(a) If the spec was extracted from code at before_fix it contains 'clamped to the category's budgeted amount' "
                          "(and a code comment supports that as intent); then the 'bug fix' is a functional change to an accepted statement. "
                          "(b) If the spec said 'a category can cover over-budgeting up to its available balance', the fix restores it and the "
                          "spec must not change. Upstream calls it a bug fix, but no test or doc stated (b) before the fix, and the fixed "
                          "behavior is not the original (unguarded) behavior either. So a commit labelled 'fix' is not sufficient evidence that the "
                          "specification stays the same.",
}

# ----------------------------------------------------------------------------- pocketbase
PB_B = "10a5c685ab0a189be6442e1f3adb58d7c8992109"
PB_A = "9f606bdeca20061b7a5c5327f77a2b51c436836c"

pb_change = {
    "repo": "pocketbase",
    "url": "https://github.com/pocketbase/pocketbase",
    "before_sha": PB_B,
    "after_sha": PB_A,
    "relation": "after_sha is a single commit whose only parent is before_sha",
    "upstream_reference": {"pr": None, "commit": PB_A,
                           "title": "otp changes - added sentTo field, allow e.Record to be nil when requesting OTP, etc.",
                           "author_date": "2024-11-13",
                           "in_repo_note": "CHANGELOG.md, section 'v0.23.0-rc13 (WIP)' (two entries added by this commit)"},
    "relation_to_discovery_sha": "after_sha is an ancestor of the discovery SHA 7f2773ec...; PB-012 there describes a later "
                                 "form of the verified-upgrade rule.",
    "description": "One commit changes three things in the OTP flow. (1) request-otp no longer short-circuits before the "
                   "OnRecordRequestOTPRequest hook when no record matches the email: the hook now fires with a nil record so that "
                   "application code can supply one; the fake-200 response moved inside the hook's default handler, and lookup "
                   "errors other than not-found now return 500 instead of the fake 200. (2) OTP records gain a hidden system "
                   "field sentTo, filled with the recipient address after the OTP mail was actually sent. (3) auth-with-otp, "
                   "which until then explicitly did NOT touch the record's verified state, now marks the record verified when "
                   "the OTP's sentTo equals the record's email - before, and independent of, the final auth response.",
    "files_touched": files_touched("pocketbase", PB_B, PB_A),
    "evidence_kinds_available": "code, API tests, changelog, doc comments",
}

pb_diff = {
    "repo": "pocketbase", "before_sha": PB_B, "after_sha": PB_A,
    "identity_rule_used": "A statement keeps its id when it still answers the same question about the same "
                          "subject and trigger (see FINDINGS.md section 2); the answer may change.",
    "counts": {"before": 10, "after": 12, "added": 2, "modified": 3, "removed": 0,
               "unchanged": 7, "textually_different_functionally_unchanged": 4},
    "added": [
        {"id": "PB-E11", "summary": "sentTo is filled after the OTP mail was really sent, never overwritten",
         "identity": "New behavior; depends on the new field."},
        {"id": "PB-E12", "summary": "hidden system field sentTo on OTP records; any string",
         "identity": "New data-model fact."},
    ],
    "modified": [
        {"id": "PB-E01", "kind": "condition narrowed + new error outcome",
         "before": "ANY lookup failure -> fake 200", "after": "only 'no record' -> fake 200; other lookup errors -> 500",
         "identity": "Same guarantee (non-disclosure on request-otp), same trigger."},
        {"id": "PB-E02", "kind": "trigger condition widened (documented breaking change)",
         "before": "hook fires only for an existing record", "after": "hook fires always; Record may be nil and may be assigned",
         "identity": "Same extension point."},
        {"id": "PB-E09", "kind": "polarity flip: 'never' -> 'when provenance is known'",
         "before": "OTP login never changes verified (explicitly, with rationale)", "after": "OTP login sets verified iff unverified AND sentTo non-empty AND sentTo == email; decoupled from the final response",
         "identity": "Same question: 'what does a valid OTP do to the verified flag?'. Alternative reading: remove the negative "
                     "statement and add a positive one. Kept as one identity because every statement that relied on 'OTP does not "
                     "verify' must be re-examined, and a reviewer needs to see the old and new answer side by side. A store that "
                     "can only express remove+add must link them with a supersedes relation to preserve this."},
    ],
    "removed": [],
    "unchanged": [
        {"id": "PB-E06", "note": "claim identical; cited code and test lines byte-identical"},
        {"id": "PB-E04", "note": "claim identical; quotes identical; only the test's line numbers moved (153 -> 213) because cases were inserted above"},
        {"id": "PB-E03", "note": "claim identical; one cited test line changed its expected event count (1 -> 2) because of the ADDED behavior PB-E11, not because this statement changed"},
    ],
    "textually_different_functionally_unchanged": [
        {"id": "PB-E07", "what_changed": "code comment reworded ('we enforce an extra rate limit rule to prevent enumerations' -> 'enforce an extra rate limit rule as basic enumaration protection')",
         "confidence": "certain - comment only, limiter call identical"},
        {"id": "PB-E10", "what_changed": "tests renamed ('valid otp with valid password' -> '... (enabled MFA)'; '... (disabled MFA)' -> '... and empty sentTo (disabled MFA)')",
         "confidence": "certain - assertions on status/body identical"},
        {"id": "PB-E08", "what_changed": "nil guard `if e.OTP != nil` around the delete was removed",
         "confidence": "judgment - equivalent on every built-in path; differs only if a hook handler sets the event's OTP to nil"},
        {"id": "PB-E05", "what_changed": "mail send and cleanup delete use `originalApp` (captured before the hook) instead of the hook event's app",
         "confidence": "judgment - equivalent by default; may differ when the hook chain runs in a transaction. Could not be settled by reading."},
    ],
    "keeps_identity": ["PB-E01", "PB-E02", "PB-E03", "PB-E04", "PB-E05", "PB-E06", "PB-E07", "PB-E08", "PB-E09", "PB-E10"],
    "splits_and_merges": [
        {"candidate": "discovery PB-002 vs {PB-E01, PB-E02}",
         "decision": "granularity difference between two extractions, not a split in the product",
         "reason": "The discovery researcher wrote non-disclosure and hook behavior as one observation; this change touches the two "
                   "halves differently (E01 narrowed, E02 widened), which is why they are separate here. Had the accepted spec "
                   "contained the merged statement, this change would have forced a split."},
        {"candidate": "discovery PB-005 vs {PB-E05, PB-E11}",
         "decision": "same: one discovery observation, two statements with different fates (E05 unchanged, E11 added)",
         "reason": "see above"},
    ],
    "derived_effects": [
        {"statements": ["PB-E09", "PB-E11"],
         "effect": "sentTo is written by a background routine after the 200 response (E11) while the verified upgrade reads it at "
                   "redemption time (E09). Whether a very fast redemption can miss the upgrade is not established by any test."},
        {"statements": ["PB-E01", "PB-E02"],
         "effect": "Because the fake-200 moved inside the hook's default handler, a handler that returns early without calling "
                   "the default now controls the response for unknown emails; the non-disclosure guarantee became conditional on app code."},
    ],
}

T = "apis/record_helpers_test.go"
H = "apis/record_helpers.go"
GOOD, REGR, FIX = ("396aa0f97cfca1ea95d7f39c1ceecf311ef32125", "cc833ad643ac061d1af4c1c491bd291e114355a7",
                   "846136dcfb95878ef99f8eafe4ea5670201c43d3")
pb_bugfix = {
    "repo": "pocketbase",
    "classification": "PURE bug fix restoring already-specified behavior - the specification should NOT change",
    "upstream_reference": {"commit": FIX, "title": "restored mfa ErrNoRows check", "author_date": "2024-11-13"},
    "shas": {"good": GOOD, "regressed": REGR, "intermediate": "bc378d33f6029446bbb1aa86df30e36577502d89", "fix": FIX},
    "affected_discovery_observation": "PB-025",
    "specified_statement": "When the collection has MFA enabled and a non-empty MFA rule that does not match the authenticating "
                           "record, MFA is skipped: the first factor alone yields the token and no MFA record is created.",
    "what_happened": "Commit cc833ad ('updated mfa defaults and errors check') dropped the tolerance for sql.ErrNoRows in "
                     "wantsMFA while also making errors return 'MFA wanted' and making checkMFA turn any error into 400 'Failed to "
                     "authenticate.'. A rule that matches no row is reported by the query as ErrNoRows, so a record NOT matching the MFA "
                     "rule would have been refused login instead of skipping MFA (inferred from the code; not executed). Ten minutes "
                     "and one unrelated commit later, 846136d restored the check. The two test files that state the intended behavior "
                     "are byte-identical (same git blob) at all three commits.",
    "blob_identity": {"apis/record_helpers_test.go": "b5a98631d8c40d0bf8ad905ce0ecaad61ce7014d at good, regressed and fix",
                      "apis/record_auth_with_password_test.go": "75d47bd2dd3264e07637f78099cf9c42dd4d25be at good, regressed and fix"},
    "evidence": [
        E("pocketbase", GOOD, T, 't.Run("no mfa wanted (mfa rule check failure)", func(t *testing.T) {', kind="test", note="spec, good"),
        E("pocketbase", REGR, T, 't.Run("no mfa wanted (mfa rule check failure)", func(t *testing.T) {', kind="test", note="spec, regressed (unchanged)"),
        E("pocketbase", FIX, T, 't.Run("no mfa wanted (mfa rule check failure)", func(t *testing.T) {', kind="test", note="spec, fix (unchanged)"),
        E("pocketbase", FIX, T, 't.Fatalf("Expected no mfaId in the response body, got\\n%v", body)', kind="test", near=571),
        E("pocketbase", GOOD, H, "if err != nil && !errors.Is(err, sql.ErrNoRows) {", note="implementation, good"),
        E("pocketbase", REGR, H, "err = query.AndWhere(expr).Limit(1).Row(&exists)", note="implementation, regressed: next line is a bare `if err != nil {`"),
        E("pocketbase", REGR, H, "return true, err", near=153, note="implementation, regressed: ErrNoRows now means 'MFA wanted' + error"),
        E("pocketbase", REGR, H, 'return "", e.BadRequestError("Failed to authenticate.", fmt.Errorf("MFA rule failure: %w", err))', note="regressed: error -> 400"),
        E("pocketbase", FIX, H, "if err != nil && !errors.Is(err, sql.ErrNoRows) {", note="implementation, restored"),
    ],
    "should_spec_change": "No. The accepted statement (PB-025) is true of the intent at all three commits and of the implementation at "
                          "good and fix. The regressed commit is an implementation that fails verification of an unchanged statement. "
                          "What needs recording is NOT a specification revision but (1) a failed-verification record of the statement "
                          "against cc833ad and (2) a passed-verification record against 846136d.",
    "caveat": "Whether the regression was observable was derived by reading (dbx Row returning ErrNoRows on an empty result); no code was run. "
              "The fix commit itself does not say which behavior it restores - that knowledge comes from the unchanged tests.",
}


def main():
    dump(EVOL / "actual" / "change.json", act_change)
    dump(EVOL / "actual" / "expected_diff.json", act_diff)
    dump(EVOL / "actual" / "bugfix.json", act_bugfix)
    dump(EVOL / "pocketbase" / "change.json", pb_change)
    dump(EVOL / "pocketbase" / "expected_diff.json", pb_diff)
    dump(EVOL / "pocketbase" / "bugfix.json", pb_bugfix)
    print("files touched:", len(act_change["files_touched"]), len(pb_change["files_touched"]))


if __name__ == "__main__":
    main()
