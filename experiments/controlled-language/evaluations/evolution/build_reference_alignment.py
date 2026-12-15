#!/usr/bin/env python3
"""Reference alignment between independent extractions of the SAME commit - the researcher's own judgment, NOT ground truth.

Made by reading every claim and every normalized statement of the eight files (D1 fully; of the X files every
observation, and every statement of each X observation that touches a D1 observation). It was written BEFORE any
matcher was run, and it was not revised afterwards (see VERSIONING_FINDINGS.md, "circularity").

Level 1 (variant A): for each D1 observation
  primary    X observations that state the rule (or a necessary part of it)
  secondary  X observations that merely repeat one clause of it
  coverage   full | partial (some clause of the D1 observation is stated nowhere in X) | none
Level 2 (variants B and C share statement cuts and sids): for each D1 statement
  x     X statements that state the same atomic rule (same condition and outcome; wording and level of detail may differ)
  cov   full    the X statement(s) carry the whole D1 statement
        partial the X statement is broader / narrower / states it only as part of a list, a parenthesis, or by implication
  conf  high | medium | low   how sure I am

The relation labels (1:1, 1:n, n:1, n:m, partial, none) are DERIVED mechanically from these sets in exp2_reextraction.py.
Also written: reference_alignment_x_<repo>.jsonl - X(before) observation -> X(after) observation(s) with the status I
expect a correct diff to report, derived from the D1 ground truth where a D1 observation exists, otherwise my reading.
"""
from common import HERE, wjl

H, M, L = "high", "medium", "low"
F, P = "full", "partial"


def S(x, cov=F, conf=H, note=""):
    return {"x": x if isinstance(x, list) else [x], "cov": cov, "conf": conf, "note": note}


NONE = lambda note="", conf=H: {"x": [], "cov": "none", "conf": conf, "note": note}

PAIRS = {}

# ----------------------------------------------------------------------------- actual, before (D1 vs X1)
PAIRS["actual_before"] = dict(d1="D1_actual_before", x="X1_actual_before", dp="ACT-", xp="X1-ACT-", rows=[
    ("E01", ["01"], [], F, H, "same formula; X adds two consequences", {
        "n1": S("01.n1")}),
    ("E02", ["03"], [], F, H, "X states 'negative To Budget also rolls over' where D1 says 'not clamped at zero'", {
        "n1": S("03.n1"), "n2": S("03.n4", F, M, "same fact from the other side (negative To Budget rolls into M+1)")}),
    ("E03", ["07"], [], F, H, "", {
        "n1": S("07.n2"), "n2": S("07.n7"), "n3": S("07.n8"), "n4": S("07.n3"),
        "n5": S(["07.n4", "07.n5"], F, H, "X cuts 'add to the stored hold' into add + save"), "n6": S("07.n6")}),
    ("E04", ["08"], [], P, H, "X states the write of 0; the consequence 'nothing held, amount back in To Budget' is nowhere in X", {
        "n1": S("08.n1"), "n2": NONE("consequence not stated by X"), "n3": NONE("consequence not stated by X")}),
    ("E05", ["12", "13"], [], P, H, "condition in X1-ACT-12, effect in X1-ACT-13; 'no other effect' not stated", {
        "n1": S("12.n3"), "n2": S("12.n2"), "n3": S("13.n2"), "n4": NONE("negative fact not stated by X")}),
    ("E06", ["12"], [], F, H, "one of five rules inside X1-ACT-12", {
        "n1": S("12.n5")}),
    ("E07", [], ["19"], "none", H, "X1 never describes set-carryover's month range (X1-ACT-19 only mentions that the toggle sends the flag)", {
        "n1": NONE(), "n2": NONE()}),
    ("E08", ["04", "05"], [], F, M, "D1 one rule about the flag; X two formulas (last-month-overspent, category balance)", {
        "n1": NONE("framing sentence, no X statement", M),
        "n2": S("05.n1", F, M, "formula form: balance includes previous balance unless flag off"),
        "n3": S("05.n2"), "n4": S("04.n1", F, M, "formula form"), "n5": S("04.n3", F, M)}),
    ("E09", ["20"], [], F, H, "one of several facts in X1-ACT-20", {
        "n1": S("20.n2")}),
    ("E10", ["11"], [], F, H, "X lists forNextMonth among the summary fields", {
        "n1": S("11.n1", P, H, "one item in a list of returned fields")}),
    ("E11", ["11"], [], P, M, "X: client uses forNextMonth -> buffered; 'shown in summary and used in the menu' only implicit (X1-ACT-12.n5)", {
        "n1": S("11.n3", P, M, "binding stated as a naming remark")}),
])

# ----------------------------------------------------------------------------- actual, after (D1 vs X2)
PAIRS["actual_after"] = dict(d1="D1_actual_after", x="X2_actual_after", dp="ACT-", xp="X2-ACT-", rows=[
    ("E01", ["01"], ["05"], F, H, "", {"n1": S("01.n1")}),
    ("E02", ["02"], [], F, H, "", {"n1": S("02.n1"), "n2": S("02.n4", F, M, "negative To Budget flows into M+1")}),
    ("E03", ["06"], [], F, H, "X has no separate 'only if' statement", {
        "n1": S("06.n7", P, M, "implied by the 'To Budget 0 or negative -> store nothing' statement"),
        "n2": S("06.n7"), "n3": S("06.n8"), "n4": S("06.n1"), "n5": S(["06.n2", "06.n3"], F, H, "add + save"),
        "n6": S("06.n4")}),
    ("E04", ["08"], ["05"], F, H, "", {
        "n1": S("08.n1"), "n2": S("05.n2", F, M, "the selection rule; also the counterpart of E13.n2"),
        "n3": S("08.n2", P, M, "X: does not touch auto-hold flags"), "n4": S("08.n3")}),
    ("E05", ["13", "14"], [], F, H, "condition in X2-ACT-13, effects in X2-ACT-14", {
        "n1": S(["13.n2", "13.n8"], F, H, "condition + 'even if To Budget <= 0'"), "n2": S("13.n9"), "n3": S("14.n1"),
        "n4": S("14.n2"), "n5": NONE("statement about another commit; an artefact of normalizing the conflicts field")}),
    ("E06", ["13"], [], F, H, "", {"n1": S("13.n5")}),
    ("E07", ["10"], [], F, M, "", {
        "n1": S("10.n1"), "n2": S("10.n4", P, M, "X: the same action serves expense and income categories")}),
    ("E08", ["03"], [], F, M, "", {
        "n1": NONE("framing sentence", M), "n2": S("03.n3"), "n3": S("03.n4"), "n4": S("03.n1", F, M),
        "n5": S("03.n2", P, L, "X states the converse (flag set -> not deducted from To Budget)")}),
    ("E09", ["17"], ["18"], F, H, "X2-ACT-17 also carries E15", {
        "n1": S(["17.n1", "17.n2"], F, H, "X cuts 'click opens menu with items' into opening + items"),
        "n2": S("17.n2", P, M, "the 'View transactions' item is listed; that transactions are reached through it is implicit")}),
    ("E10", ["12"], [], F, H, "", {"n1": S("12.n1")}),
    ("E11", ["12", "05"], [], F, H, "stated twice in X (X2-ACT-05.n5 and X2-ACT-12.n2)", {
        "n1": S(["12.n2", "05.n5"], F, H, "X states it twice"),
        "n2": S("12.n3", P, M, "X gives the concrete case (API reports 0 while toBudget is reduced)")}),
    ("E13", ["05"], [], F, H, "", {
        "n1": S("05.n1"), "n2": S("05.n2"), "n3": S("05.n1", P, M, "'replaces' is only implied by the selection rule"),
        "n4": S("05.n3"), "n5": NONE("not stated by X")}),
    ("E14", ["04"], ["10"], F, H, "", {
        "n1": S("04.n1"), "n2": S("10.n4", P, L, "X says the same ACTION serves both; D1 says it is the same FLAG")}),
    ("E15", ["17", "18"], ["10", "16"], F, H, "desktop in X2-ACT-17, mobile in X2-ACT-18; the month range only via X2-ACT-10/16", {
        "n1": S("17.n4"), "n2": S("17.n5", P, M, "X does not repeat the month range here"), "n3": S("17.n6"),
        "n4": S("17.n7", P, M, "'dispatches ONLY carryover false' carries n4 and n5 together"),
        "n5": S("17.n7", P, M), "n6": S("18.n4"), "n7": S("18.n6")}),
    ("E16", ["09"], ["16"], F, H, "", {
        "n1": S("09.n1"), "n2": S("09.n2"), "n3": S("16.n2", P, H, "one of four methods in a list")}),
    ("E17", ["13", "14"], [], F, H, "condition in X2-ACT-13, effect in X2-ACT-14", {
        "n1": S("13.n4"), "n2": S("14.n4")}),
])

# ----------------------------------------------------------------------------- pocketbase, before (D1 vs X2)
PAIRS["pocketbase_before"] = dict(d1="D1_pocketbase_before", x="X2_pocketbase_before", dp="PB-", xp="X2-PB-", rows=[
    ("E01", ["03"], [], P, H, "X says 'no auth record exists'; D1 says the lookup fails for ANY reason (the clause the upstream change is about)", {
        "n1": NONE("X gives the purpose only as a remark, not as a statement", M),
        "n2": S("03.n1", P, H, "X condition narrower: only 'no record'"), "n3": S("03.n2", P, H), "n4": S("03.n3", P, H)}),
    ("E02", ["03", "04"], ["19"], F, H, "spread over three X observations", {
        "n1": S(["04.n2", "19.n3"], P, M, "X: fires for an existing record; the 'only' is in other statements"),
        "n2": S(["03.n4", "19.n7"], F, H, "X states it twice"), "n3": NONE("consequence not stated by X")}),
    ("E03", ["04", "05"], [], F, H, "", {
        "n1": S(["04.n4", "04.n1"], F, H, "X cuts creation and password generation apart"), "n2": S("05.n1"), "n3": S("04.n5")}),
    ("E04", ["07"], [], F, H, "", {"n1": S("07.n4"), "n2": S("07.n5"), "n3": S("07.n6")}),
    ("E05", ["05"], [], F, H, "second half of X2-PB-05", {
        "n1": S("05.n4"), "n2": S("05.n3"), "n3": S("05.n6", F, M, "client holds an otpId that no longer exists")}),
    ("E06", ["13"], [], F, H, "", {"n1": S("13.n1")}),
    ("E07", ["14"], [], F, H, "", {
        "n1": S("14.n1"), "n2": S(["14.n4", "14.n5"], F, H, "429 + 'regardless of whether the password is correct'"),
        "n3": S("14.n2"), "n4": S("14.n3")}),
    ("E08", ["16"], [], F, H, "", {"n1": S("16.n2"), "n2": S("16.n3"), "n3": S("16.n6"), "n4": S("16.n5")}),
    ("E09", ["17"], [], F, H, "", {"n1": S("17.n1")}),
    ("E10", ["15"], [], P, H, "'the record's own email is included' is not in X", {
        "n1": S("15.n5"), "n2": S("15.n4"), "n3": NONE("not stated by X"),
        "n4": S("15.n4", P, H, "inside a parenthesis of the 200 statement")}),
])

# ----------------------------------------------------------------------------- pocketbase, after (D1 vs X1)
PAIRS["pocketbase_after"] = dict(d1="D1_pocketbase_after", x="X1_pocketbase_after", dp="PB-", xp="X1-PB-", rows=[
    ("E01", ["04", "03"], [], F, H, "fake 200 in X1-PB-04, the 500 in X1-PB-03 (which is mainly about the hook = E02)", {
        "n1": NONE("purpose only as a remark", M), "n2": S("04.n1"), "n3": S("04.n2"), "n4": S("04.n3"), "n5": S("03.n2"),
        "n6": NONE("D1's own open question")}),
    ("E02", ["03"], ["19"], P, H, "'the request then proceeds as for an existing record' is only implicit in X", {
        "n1": S(["19.n1", "03.n4"], F, H, "X states it twice"), "n2": S("03.n3"), "n3": S("03.n5"),
        "n4": NONE("implicit in X1-PB-04's 'still no record after the hook chain'", M)}),
    ("E03", ["05", "07"], [], F, H, "", {
        "n1": S(["05.n1", "05.n2"], F, H, "creation and password generation cut apart"), "n2": S("07.n1"), "n3": S("05.n8")}),
    ("E04", ["06"], ["07"], F, H, "", {"n1": S("06.n4"), "n2": S(["06.n5", "07.n6"], F, H, "stated twice"), "n3": S("06.n6")}),
    ("E05", ["07"], [], P, H, "the 'app captured before the hook' remark is not in X", {
        "n1": S("07.n5"), "n2": S("07.n4"), "n3": S("07.n7"), "n4": NONE("implementation remark not in X")}),
    ("E06", ["13"], [], F, H, "", {"n1": S("13.n1")}),
    ("E07", ["14"], [], F, H, "", {
        "n1": S("14.n1"), "n2": S(["14.n4", "14.n7"], F, H, "429 + 'even if the password is correct'"),
        "n3": S("14.n2"), "n4": S("14.n3")}),
    ("E08", ["17"], [], P, H, "the nil-guard remark is not in X", {
        "n1": S("17.n2"), "n2": S("17.n3"), "n3": S("17.n4"), "n4": S("17.n5"), "n5": NONE("implementation remark not in X")}),
    ("E09", ["15"], [], F, H, "", {
        "n1": S("15.n1"), "n2": S("15.n2", P, M, "X: inside the hook chain before the auth response"), "n3": S("15.n2"),
        "n4": S("15.n3"), "n5": S("15.n3", P, H, "the MFA case is a parenthesis of the same X statement"),
        "n6": S("15.n6"), "n7": S("15.n4"), "n8": S("15.n5")}),
    ("E10", ["16"], [], P, H, "'the record's own email is included' is not in X", {
        "n1": S("16.n4"), "n2": S("16.n2"), "n3": NONE("not stated by X"), "n4": S("16.n2", P, H, "parenthesis"),
        "n5": S("16.n2", P, H, "parenthesis")}),
    ("E11", ["09"], ["08"], F, H, "", {
        "n1": S("09.n1"), "n2": S("09.n5"), "n3": S("09.n8", P, H, "X covers interception; the 'send fails' case is not stated"),
        "n4": S(["09.n4", "09.n6"], F, H, "X cuts 'find or update fails' in two")}),
    ("E12", ["10", "11"], [], P, M, "field facts in X1-PB-10 (a list of all fields), 'any string' in X1-PB-11; 'managed programmatically or by superusers' not in X", {
        "n1": S(["10.n2", "10.n3"], P, M, "sentTo is one of six fields in a list; 'system' in a second statement"),
        "n2": NONE("not stated by X"), "n3": S("11.n6")}),
])

# ----------------------------------------------------------------------------- X(before) -> X(after), observation level
# status: same = I expect a correct diff to call the pair unchanged; modified = the pair covers a D1-modified behavior
#         (or, where no D1 observation exists, the two claims state different behavior); none = no counterpart
# basis:  D1 = follows from expected_diff.json through the alignments above; own = my reading only
XX = {
    "actual": dict(b="X1-ACT-", a="X2-ACT-", rows=[
        ("01", ["01"], "modified", "D1", "ACT-E01 (operand buffered -> buffered-selected)"),
        ("02", ["01"], "same", "own", "available funds formula; in X2 it is a clause of X2-ACT-01"),
        ("03", ["02"], "modified", "D1", "ACT-E02"),
        ("04", ["03"], "same", "D1", "ACT-E08 unchanged"),
        ("05", ["03"], "same", "D1", "ACT-E08 unchanged; two X1 observations vs one X2 observation"),
        ("06", ["07", "02"], "same", "own", "storage of the hold; blank month"),
        ("07", ["06"], "same", "D1", "ACT-E03 unchanged"),
        ("08", ["08", "07"], "modified", "D1", "ACT-E04"),
        ("09", ["16"], "modified", "own", "dispatcher gained two actions"),
        ("10", ["11"], "same", "own", "API hold methods (X2 adds set-carryover, which X1 did not describe)"),
        ("11", ["12"], "modified", "D1", "ACT-E10 unchanged but ACT-E11 modified"),
        ("12", ["13"], "modified", "D1", "ACT-E05, ACT-E06, ACT-E17"),
        ("13", ["15", "14"], "same", "own", "desktop popover flow; the new side effect is in X2-ACT-14"),
        ("14", [], "none", "own", "desktop hold form: X2 did not describe it (nothing was removed upstream)"),
        ("15", ["19"], "same", "own", "mobile summary modal"),
        ("16", ["20", "19"], "same", "own", "transfer-available"),
        ("17", ["20", "19"], "same", "own", "cover-overbudgeted"),
        ("18", [], "none", "own", "To Budget as pseudo-category: X2 did not describe it (nothing was removed upstream)"),
        ("19", ["20"], "same", "own", "expense balance menu"),
        ("20", ["17", "18"], "modified", "D1", "ACT-E09"),
    ], after_new={"04": "ACT-E14", "05": "ACT-E13", "09": "ACT-E16", "14": "ACT-E05 effect + ACT-E17", "18": "ACT-E15 (mobile)"},
        after_scope_only={"10": "set-carryover existed before (ACT-E07 unchanged); X1 did not describe it"}),
    "pocketbase": dict(b="X2-PB-", a="X1-PB-", rows=[
        ("01", ["01"], "same", "own", ""), ("02", ["02"], "same", "own", ""),
        ("03", ["04", "03"], "modified", "D1", "PB-E01, PB-E02"),
        ("04", ["05", "03"], "modified", "D1", "contains the hook trigger (PB-E02 modified); creation itself (PB-E03) unchanged"),
        ("05", ["07"], "same", "D1", "PB-E05 unchanged"),
        ("06", ["08"], "same", "own", "OTP email"),
        ("07", ["06"], "same", "D1", "PB-E04 unchanged"),
        ("08", ["10"], "modified", "D1", "PB-E12 added: the field list gained sentTo"),
        ("09", [], "none", "own", "OTP record validation: X1 did not describe it (nothing was removed upstream)"),
        ("10", ["11"], "same", "own", "expiry definition (X1 adds the sentTo remark, X2 has defaults)"),
        ("11", ["11"], "same", "own", "cleanup cron"),
        ("12", ["12"], "same", "own", ""), ("13", ["13"], "same", "D1", "PB-E06 unchanged"),
        ("14", ["14"], "same", "D1", "PB-E07 unchanged"), ("15", ["16"], "same", "D1", "PB-E10 unchanged"),
        ("16", ["17"], "same", "D1", "PB-E08 unchanged"), ("17", ["15"], "modified", "D1", "PB-E09"),
        ("18", ["18"], "same", "own", ""), ("19", ["19"], "modified", "D1", "hook summary: PB-E02"),
    ], after_new={"09": "PB-E11"}, after_scope_only={}),
}


def relation(nx, shared, cov):
    if nx == 0:
        return "none"
    if cov == "partial":
        return "partial"
    if nx == 1:
        return "n:1" if shared else "1:1"
    return "n:m" if shared else "1:n"


def main():
    for pair, p in PAIRS.items():
        use_obs, use_st = {}, {}
        for e, prim, sec, cov, conf, note, st in p["rows"]:
            for x in prim:
                use_obs.setdefault(x, set()).add(e)
            for n, s in st.items():
                for x in s["x"]:
                    use_st.setdefault(x, set()).add(e + "." + n)
        out = []
        for e, prim, sec, cov, conf, note, st in p["rows"]:
            shared = any(len(use_obs[x]) > 1 for x in prim)
            row = {"pair": pair, "d1_file": p["d1"], "x_file": p["x"], "d1_obs": p["dp"] + e,
                   "x_obs_primary": [p["xp"] + x for x in prim], "x_obs_secondary": [p["xp"] + x for x in sec],
                   "coverage": cov, "relation": relation(len(prim), shared, cov), "confidence": conf, "note": note,
                   "statements": {}}
            for n, s in st.items():
                sh = any(len(use_st[x]) > 1 for x in s["x"])
                row["statements"][p["dp"] + e + "." + n] = {
                    "x_sids": [p["xp"] + x for x in s["x"]], "coverage": s["cov"],
                    "relation": relation(len(s["x"]), sh, s["cov"]), "confidence": s["conf"], "note": s["note"]}
            out.append(row)
        wjl(HERE / f"reference_alignment_{pair}.jsonl", out)
        print(pair, len(out), "D1 observations,", sum(len(r["statements"]) for r in out), "D1 statements")
    for repo, x in XX.items():
        out = [{"repo": repo, "x_before_obs": x["b"] + b, "x_after_obs": [x["a"] + a for a in aft], "expected": status,
                "basis": basis, "note": note} for b, aft, status, basis, note in x["rows"]]
        out.append({"repo": repo, "after_truly_new": {x["a"] + k: v for k, v in x["after_new"].items()},
                    "after_new_by_scope_only": {x["a"] + k: v for k, v in x["after_scope_only"].items()}})
        wjl(HERE / f"reference_alignment_x_{repo}.jsonl", out)
        print("x", repo, len(out) - 1)


if __name__ == "__main__":
    main()
