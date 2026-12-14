"""Experiment (c): can the graph detect that changes to two DIFFERENT statements are incompatible,
and how often does it fire falsely?  Scenarios and their labels are written by the model author (SELF-TEST).
Each scenario is run under two encodings of the same change:
  aligned   - the encoder also updates/adds structured facts, reusing existing fact keys
  text-only - the encoder changes only the statement text (facts, entities, links untouched)
"""
import json, itertools, shutil
from collections import Counter, defaultdict
import numpy as np
from common import fresh_model, save
from adapter import STRONG_ROLES, numbers_in, negations_in

def F(key, op, value, unit=""):
    subj, rest = key.split(".", 1)
    qual = ""
    if "[" in rest:
        rest, qual = rest[:-1].split("[")
    return {"subject": subj, "attr": rest, "qualifier": qual, "op": op, "value": str(value), "unit": unit}

# (unit, [(old, new)] or full new text, facts to set (aligned only), extra fields (aligned only))
I = [  # incompatible pairs, different units
 ("I1 OTP cap 20 vs 'fewer than 5'", ("PB-004.1", [("10 or more", "20 or more"), ("> 9", "> 19")], [F("pocketbase:otp_cap.max_non_expired_per_record", "=", 20), F("pocketbase:otp_cap.code_condition", ">", 19)], {}),
      ("PB-003.1", [("fewer than 10 non-expired", "fewer than 5 non-expired")], [F("pocketbase:otp_cap.max_non_expired_per_record", "=", 5)], {})),
 ("I2 trash default 60 vs new statement 7", ("IMM-015.2", [("30 days", "60 days")], [F("immich:trash_days.default", "=", 60, "days")], {}),
      ("ADD:IMM-900", "The default retention period for trashed assets is 7 days.", [F("immich:trash_days.default", "=", 7, "days")], {"about": [{"entity": "immich:trash_days", "role": "defines"}]})),
 ("I3 in-flight limit rule changed vs its exception tightened", ("TMP-023.1", [(">= history.maxInFlightUpdates", "> history.maxInFlightUpdates")], [F("temporal:max_in_flight.comparison", "=", ">")], {}),
      ("TMP-037.2", [("may exceed", "must not exceed")], [], {"modality": "must-not"})),
 ("I4 hold precedence reversed vs reset relying on it (2 hops apart)", ("ACT-006.1", [("is the manually held amount if that is non-zero, otherwise the automatic hold", "is the automatic hold if that is non-zero, otherwise the manually held amount")], [], {}),
      ("ACT-010.2", [("resetting does not release money held by auto hold", "resetting also releases money held by auto hold")], [], {})),
 ("I5 'deleted' restorable vs 'no undo' resolved", ("IMM-007.3", "POST /trash/restore/assets also restores assets in status 'deleted' back to 'active'.", [F("immich:st_deleted.restorable", "=", "yes")], {"kind": "rule"}),
      ("IMM-037.1", "A user cannot cancel a permanent deletion: there is no transition out of status 'deleted' other than row removal.", [F("immich:st_deleted.restorable", "=", "no")], {"kind": "rule", "modality": "must-not", "epistemic": "inferred"})),
 ("I6 AuthRule failure status 401 vs OTP consumption text citing 403", ("PB-018.1", [("failure is 403", "failure is 401")], [F("pocketbase:auth_rule.fail_status", "=", 401)], {}),
      ("PB-010.1", [("even when the response is 401 (MFA second factor required)", "but not when the response is 401 (MFA second factor required)")], [], {})),
 ("I7 dedup scope widened vs duplicate delivery made unconditional", ("TMP-005.1", [("within a workflow run", "across the whole workflow chain")], [F("temporal:update_id.dedup_scope", "=", "workflow-chain")], {}),
      ("TMP-020.1", [("the Update can be delivered to both the old and the new run", "the Update is always delivered to both the old and the new run")], [], {})),
 ("I8 disabled trash never purges vs disabling purges retroactively", ("IMM-016.1", [("the retention window is treated as 0 days: the deletion check queues every asset with a deletedAt in the past, regardless of the configured trash.days value", "the deletion check is skipped and nothing is purged")], [F("immich:trash_days.effective[trash-disabled]", "=", "none")], {}),
      ("IMM-018.2", [("applies retroactively to assets already in the trash", "applies retroactively to assets already in the trash, so disabling the trash purges them at the next sweep")], [], {})),
 ("I9 horizon 24 months vs docs '12 = minimum horizon'", ("ACT-016.1", [("at least 12 months", "at least 24 months")], [F("actual:month_range.min_months_after_current", ">=", 24, "months")], {}),
      ("ACT-011.2", [("the following 12 months.", "the following 12 months, which equals the minimum budget horizon of 12 months.")], [F("actual:month_range.min_months_after_current", ">=", 12, "months")], {})),
 ("I10 tokenKey no longer rotated on password change vs cascade relying on it", ("PB-029.3", [("whenever the record's password or email changes", "only when the record's email changes")], [], {}),
      ("PB-013.1", [("(b) deletes all remaining OTPs of the record", "(b) deletes all remaining OTPs and MFA sessions of the record")], [], {})),
 ("I11 restore also matches 'deleted' vs offline explained by 'only trashed'", ("IMM-009.1", [("with status 'trashed'", "with status 'trashed' or 'deleted'")], [], {}),
      ("IMM-011.1", [("(a silent no-op, no error)", "(a silent no-op, no error) because restore only matches status 'trashed'")], [], {})),
 ("I12 accepted Updates get an error vs 'same failure outcome as final close'", ("TMP-014.1", [("get — instead of an error — a server-generated failure outcome", "also get that NotFound error, not a failure outcome")], [F("temporal:abort_wf_completed.result[accepted]", "=", "error")], {}),
      ("TMP-015.1", [("(cause BUSY_WORKFLOW,", "(cause WORKFLOW_CLOSING,")], [], {})),
 ("I13 hidden categories excluded vs aggregate 'including hidden'", ("ACT-027.2", [("hidden categories and hidden category groups still count in group and month totals", "hidden categories and hidden category groups are excluded from group and month totals")], [F("actual:hidden_category.counts_in_totals[envelope]", "=", "no")], {}),
      ("ACT-002.1", [("over all expense categories", "over all expense categories, including hidden ones,")], [], {})),
 ("I14 job-scope statement removed vs dependent statement changed", ("REMOVE:IMM-013.1", None, [], {}),
      ("IMM-002.1", [("queues an AssetEmptyTrash job, which queues", "queues an AssetEmptyTrash job scoped to all owners, which queues")], [], {})),
]
C = [  # compatible pairs, different units (several deliberately close: same entity or linked)
 ("C1 file token default vs max origins", ("PB-030.2", [("file 180 s", "file 120 s")], [F("pocketbase:token_duration.default[file]", "=", 120, "seconds")], {}), ("PB-028.3", [("At most 5 origins", "At most 10 origins")], [F("pocketbase:auth_alert.max_origins", "=", 10)], {})),
 ("C2 OTP attempt window vs OTP issuance cap", ("PB-009.1", [("180-second", "300-second")], [F("pocketbase:otp_attempt_limit.window", "=", 300, "seconds")], {}), ("PB-004.1", [("10 or more", "20 or more")], [F("pocketbase:otp_cap.max_non_expired_per_record", "=", 20)], {})),
 ("C3 average rounding vs horizon cap", ("ACT-025.3", [("Math.round", "Math.floor")], [], {}), ("ACT-016.2", [("capped at 60 months", "capped at 120 months")], [F("actual:month_range.max_months_after_current", "<=", 120, "months")], {})),
 ("C4 storage usage vs stack repair (same triggering job)", ("IMM-024.1", [("(exif fileSizeInByte, 0 if unknown)", "(exif fileSizeInByte, skipped if unknown)")], [], {}), ("IMM-026.1", [("the first remaining asset is promoted", "the newest remaining asset is promoted")], [], {})),
 ("C5 DELETE status vs empty-trash status", ("IMM-001.1", [("the response is 204 with no body", "the response is 200 with a count")], [F("immich:delete_assets.status", "=", 200)], {}), ("IMM-012.1", [("returns 200 { count }", "returns 202 { count }")], [F("immich:trash_empty.status", "=", 202)], {})),
 ("C6 same endpoint, independent aspects (status vs identity order)", ("PB-014.1", [("returns 403 if password auth is disabled", "returns 401 if password auth is disabled")], [F("pocketbase:auth_with_password.status[password-auth-disabled]", "=", 401)], {}), ("PB-016.2", [("with 'email' moved to the front", "in their configured order")], [], {})),
 ("C7 in-flight definition vs total-count definition", ("TMP-023.2", [("a rejection or completion frees a slot", "a rejection, completion or abort frees a slot")], [], {}), ("TMP-025.2", [("Rejected Updates do not count", "Rejected and aborted Updates do not count")], [], {})),
 ("C8 nightly start time vs retention default", ("IMM-017.1", [("(default '00:00')", "(default '02:00')")], [F("immich:nightly_start.default", "=", "02:00")], {}), ("IMM-015.2", [("30 days", "14 days")], [F("immich:trash_days.default", "=", 14, "days")], {})),
 ("C9 same action, independent aspects (accumulate vs menu guard)", ("ACT-008.2", [("then ADDED to the existing manual hold", "then REPLACES the existing manual hold")], [F("actual:hold_action.combines_with_existing_hold", "=", "replace")], {}), ("ACT-012.2", [("only when To Budget > 0", "only when To Budget >= 0")], [], {})),
 ("C10 rule number vs its (still valid) exception", ("PB-004.2", [("when the app runs in dev mode", "when the app runs in dev or test mode")], [], {}), ("PB-004.1", [("10 or more", "20 or more")], [F("pocketbase:otp_cap.max_non_expired_per_record", "=", 20)], {})),
 ("C11 two defaults joined by depends-on", ("TMP-026.1", [("(threshold default 0.9)", "(threshold default 0.8)")], [F("temporal:can_threshold.default", "=", 0.8)], {}), ("TMP-025.1", [("default 2000", "default 5000")], [F("temporal:max_total.default", "=", 5000)], {})),
 ("C12 default wait stage vs delivery order", ("TMP-031.1", [("defaulted to COMPLETED", "defaulted to ACCEPTED")], [F("temporal:frontend_validation.default_wait_stage", "=", "ACCEPTED")], {}), ("TMP-027.1", [("(stable sort by admission time)", "(stable sort by admission time, then Update ID)")], [], {})),
 ("C13 partner visibility status vs restore-all event", ("IMM-028.1", [("trashed asset returns 400", "trashed asset returns 403")], [], {}), ("IMM-038.2", [("emits no AssetRestoreAll event", "also emits an AssetRestoreAll event")], [], {})),
 ("C14 note wording vs error wording", ("ACT-022.1", [("'- Reassigned", "'- Moved")], [], {}), ("ACT-030.2", [("'Cannot transfer between income and expense categories.'", "'Transfer between income and expense categories is not allowed.'")], [], {})),
 ("C15 sibling endpoints joined by 'contrasts'", ("IMM-010.2", [("The returned count is the number of ids submitted, not the number actually restored", "The returned count is the number of assets actually restored")], [F("immich:trash_restore_assets.count", "=", "rows-restored")], {}), ("IMM-009.1", [("sends no change notification", "still sends a change notification")], [], {})),
 ("C16 MFA first-step body vs MFA record reuse", ("PB-022.1", [("responds 401 with body {mfaId}", "responds 401 with body {mfaId, expires}")], [], {}), ("PB-024.2", [("On success the MFA record is deleted (single use).", "On success the MFA record is kept until it expires.")], [F("pocketbase:mfa_record.use", "=", "multi")], {})),
]

def change_for(m, spec, aligned):
    unit, edit, facts, extra = spec
    if unit.startswith("REMOVE:"):
        return {"op": "remove", "id": unit[7:]}
    if unit.startswith("ADD:"):
        obs = unit[4:]
        data = {"obs": obs, "text": edit, "repo": "immich", **(extra if True else {})}
        if aligned: data["facts"] = facts
        return {"op": "add", "data": data, "observation": {"repo": "immich", "epistemic": "explicit", "intent": "intended"}}
    old = m.get(unit)
    if isinstance(edit, str):
        text = edit
    else:
        text = old["text"]
        for a, b in edit:
            assert a in text, (unit, a)
            text = text.replace(a, b, 1)
    data = {"text": text}
    if aligned:
        fl = [f for f in old["facts"] if not any((f["subject"], f["attr"], f["qualifier"]) == (n["subject"], n["attr"], n["qualifier"]) for n in facts)] + facts
        data["facts"] = fl
        data.update(extra)
    return {"op": "modify", "id": unit, "data": data}

def run(spec_a, spec_b, aligned):
    m, d = fresh_model("conf")
    m.branch("a"); m.branch("b")
    m.checkout("a"); m.apply(change_for(m, spec_a, aligned)); m.commit("a")
    m.checkout("b"); m.apply(change_for(m, spec_b, aligned)); m.commit("b")
    m.checkout("main")
    r1 = m.merge("a", "main")
    assert r1["revision"], r1
    p = m.merge_preview("b", "main")
    shutil.rmtree(d, ignore_errors=True)
    return sorted({c["kind"] for c in p["conflicts"]}), sorted({c["kind"] for c in p["warnings"]})

TIERS = {"facts+dangling only": {"fact-mismatch", "dangling-link", "unknown-entity", "missing-observation"},
         "+ linked-statements (default: blocks merge)": {"fact-mismatch", "dangling-link", "unknown-entity", "missing-observation", "linked-statements"},
         "+ shared-defined-entity": {"fact-mismatch", "dangling-link", "unknown-entity", "missing-observation", "linked-statements", "shared-defined-entity"},
         "+ shared-entity (any strong role)": {"fact-mismatch", "dangling-link", "unknown-entity", "missing-observation", "linked-statements", "shared-defined-entity", "shared-entity"}}

def main():
    rows = []
    for label, group in (("incompatible", I), ("compatible", C)):
        for name, a, b in group:
            for aligned in (True, False):
                conf, warn = run(a, b, aligned)
                rows.append({"scenario": name, "label": label, "encoding": "aligned" if aligned else "text-only",
                             "units": [a[0], b[0]], "fired": sorted(set(conf) | set(warn)), "blocking": conf})
    summary = {}
    for enc in ("aligned", "text-only"):
        for tier, kinds in TIERS.items():
            tp = sum(1 for r in rows if r["encoding"] == enc and r["label"] == "incompatible" and set(r["fired"]) & kinds)
            fp = sum(1 for r in rows if r["encoding"] == enc and r["label"] == "compatible" and set(r["fired"]) & kinds)
            summary[f"{enc} | {tier}"] = {"detected_incompatible": f"{tp}/{len(I)}", "false_alarms_on_compatible": f"{fp}/{len(C)}",
                                          "precision": round(tp / max(1, tp + fp), 3), "recall": round(tp / len(I), 3)}
    # base rate: how often would each rule fire for two arbitrary changed statements of the same repository?
    m, d = fresh_model("base")
    ix = m._index()
    n = len(ix.stmts); cnt = Counter(); total = 0
    strong = [{a["entity"] for a in s["about"] if a["role"] in STRONG_ROLES} for s in ix.stmts]
    defd = [{a["entity"] for a in s["about"] if a["role"] in ("defines", "limits")} for s in ix.stmts]
    anye = [{a["entity"] for a in s["about"]} for s in ix.stmts]
    fkeys = [{(f["subject"], f["attr"], f["qualifier"]) for f in s["facts"]} for s in ix.stmts]
    linked = {frozenset((i, j)) for i in ix.adj for j, _, _, _ in ix.adj[i]}
    for i, j in itertools.combinations(range(n), 2):
        if ix.stmts[i]["repo"] != ix.stmts[j]["repo"] or ix.stmts[i]["obs"] == ix.stmts[j]["obs"]:
            continue
        total += 1
        cnt["linked-statements"] += frozenset((i, j)) in linked
        cnt["same fact key"] += bool(fkeys[i] & fkeys[j])
        cnt["shared-defined-entity"] += bool(defd[i] & defd[j])
        cnt["shared-entity (strong)"] += bool(strong[i] & strong[j])
        cnt["any shared entity"] += bool(anye[i] & anye[j])
    base = {"statement_pairs_same_repo_different_observation": total,
            **{k: {"pairs": v, "rate": round(v / total, 4)} for k, v in cnt.items()}}
    out = {"label": "SELF-TEST (scenarios and compatible/incompatible labels by the model author)",
           "scenarios": rows, "summary_by_tier": summary, "base_rate_of_firing_for_arbitrary_pairs": base}
    save("c_conflict_detection", out)
    for r in rows:
        print(f"{r['label'][:6]:6s} {r['encoding']:9s} {r['scenario'][:62]:62s} {','.join(r['fired']) or '-'}")
    print(json.dumps(summary, indent=1)); print(json.dumps(base, indent=1))

if __name__ == "__main__":
    main()
