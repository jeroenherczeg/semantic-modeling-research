#!/usr/bin/env python3
"""Experiment 4 - operations on identity in the first study's revision store (experiments/versioning/vstore.py,
imported, not modified) with natural-language claims (A) versus normalized statements (B / C).

Each test builds a tiny store from REAL statements where the data has the case (marked real) and from clearly
labelled SYNTHETIC ones otherwise, applies one change set, and records: what `diff` shows, whether the identity
survives, and how many decisions a reviewer has to take ("is this the same statement?" / "is this still true?").
A decision is counted per identity the reviewer must look at; the count is my bookkeeping, not a measurement of effort.

Projections used (the store only compares hashes of the projection):
  pA     the claim text
  pText  the controlled statement text                                    (B and C)
  pSig   (pattern, modality, sorted firm glossary term ids)               (C only: the 'term signature')
"""
import sys
from collections import Counter

from common import FIRM, NORM, PARTS, VERS, assign, jl, load_obs, text_sim_matrix, tok, wjson

sys.path.insert(0, str(VERS))
from vstore import PreconditionFailed, Store  # noqa: E402

pA = lambda b: b["claim"]
pText = lambda b: b["text"]
firm = lambda b: sorted({t["concept"] for t in b["terms"] if t.get("mapping") in FIRM})
pSig = lambda b: [b["pattern"], b["modality"], firm(b)]

OBS = {f: {o["id"]: o for o in load_obs(f)} for f in
       ("D1_actual_before", "D1_actual_after", "D1_pocketbase_before", "D1_pocketbase_after",
        "X2_pocketbase_before", "X1_actual_before")}
ST = {(f, v): {s["sid"]: s for s in jl(NORM / f / ("statements.jsonl" if v == "B" else "statements_C.jsonl"))}
      for f in OBS for v in "BC"}


def A(f, oid):
    return {"claim": OBS[f][oid]["claim"]}


def stm(f, v, obs):
    return {k: {x: s[x] for x in ("text", "pattern", "modality", "terms")} for k, s in ST[(f, v)].items() if s["obs_id"] == obs}


def run(projector, init, ops, title):
    s = Store(projector=projector)
    s.init("main", init)
    s.branch("work", "main")
    s.apply("work", s.changeset(title, ops))
    d = s.diff("main", "work")
    return s, {k: d[k] for k in ("added", "removed", "superseded", "modified_semantic", "modified_nonsemantic", "unchanged")}


def brief(d):
    return {k: len(v) for k, v in d.items()}


R = {}


# ----------------------------------------------------------------------------------------------- 1 modification
def t_modification():
    """REAL: PB-E01 (condition narrowed + new 500 outcome)."""
    fb, fa = "D1_pocketbase_before", "D1_pocketbase_after"
    _, dA = run(pA, {"PB-E01": A(fb, "PB-E01")}, [{"op": "modify", "sid": "PB-E01", "body": A(fa, "PB-E01")}], "E01")
    b, a = stm(fb, "C", "PB-E01"), stm(fa, "C", "PB-E01")
    # the reviewer maps before statements to after statements; n1..n4 keep their identity, n5 and n6 are new
    ops = [{"op": "modify", "sid": k, "body": a[k]} for k in b] + [{"op": "add", "sid": k, "body": a[k], "from": ["PB-E01.n2"]} for k in a if k not in b]
    _, dC = run(pText, b, ops, "E01")
    assert brief(dA)["modified_semantic"] == 1
    bc = brief(dC)
    assert (bc["added"], bc["modified_semantic"], bc["modified_nonsemantic"] + bc["unchanged"]) == (2, 3, 1), bc
    R["modification"] = {
        "data": "real (PB-E01)", "A": brief(dA), "BC": brief(dC),
        "identity_survives": {"A": "yes (1 identity)", "BC": "yes for 4 statements; 2 new identities"},
        "decisions": {"A": 1, "BC": 5},
        "what_the_reviewer_sees": {
            "A": "one modified paragraph; the narrowed condition and the new 500 are inside it",
            "BC": "the prohibition (n1) is shown unchanged; ONE narrowed condition shows as 3 modified statements because "
                  "it is repeated in each of them; the 500 and the open question are separate additions"}}


# ----------------------------------------------------------------------------------------------- 2 addition
def t_addition():
    """REAL: ACT-E13 (selected hold) is added and ACT-E01 starts to depend on it."""
    fb, fa = "D1_actual_before", "D1_actual_after"
    sA = Store(projector=pA)
    sA.init("main", {"ACT-E01": A(fb, "ACT-E01")})
    sA.branch("work", "main")
    # modifying E01 so that it depends on E13 without adding E13 is refused
    try:
        sA.apply("work", sA.changeset("partial", [{"op": "modify", "sid": "ACT-E01", "body": A(fa, "ACT-E01"), "refs": ["ACT-E13"]}]))
        refused = False
    except PreconditionFailed:
        refused = True
    sA.apply("work", sA.changeset("full", [{"op": "add", "sid": "ACT-E13", "body": A(fa, "ACT-E13")},
                                           {"op": "modify", "sid": "ACT-E01", "body": A(fa, "ACT-E01"), "refs": ["ACT-E13"]}]))
    dA = sA.diff("main", "work")
    b, a13, a01 = stm(fb, "C", "ACT-E01"), stm(fa, "C", "ACT-E13"), stm(fa, "C", "ACT-E01")
    # which of the five ACT-E13 statements does the formula depend on? the reviewer must choose: n1 and n2 (the selection rule)
    ops = [{"op": "add", "sid": k, "body": v} for k, v in a13.items()] + \
          [{"op": "modify", "sid": "ACT-E01.n1", "body": a01["ACT-E01.n1"], "refs": ["ACT-E13.n1", "ACT-E13.n2"]}]
    _, dC = run(pText, b, ops, "E13")
    assert refused and len(dA["added"]) == 1 and len(dC["added"]) == 5
    R["addition"] = {"data": "real (ACT-E13 + its effect on ACT-E01)",
                     "A": {k: len(dA[k]) for k in ("added", "modified_semantic")}, "BC": brief(dC),
                     "partial_change_set_refused": refused,
                     "identity_survives": {"A": "n/a (new)", "BC": "n/a (new); 5 identities minted for one behavior"},
                     "decisions": {"A": 2, "BC": 7},
                     "note": "B/C adds a decision that A does not have: WHICH of the five statements a dependent statement "
                             "refers to (2 chosen here). Counted: 1 per added identity + 1 for the dependent + 1 for the choice."}


# ----------------------------------------------------------------------------------------------- 3 removal
def t_removal():
    """SYNTHETIC change on real statements: 'Move to a category' is no longer offered (ACT-E05.n2 at the before commit)."""
    fb = "D1_actual_before"
    edited = dict(A(fb, "ACT-E05"), claim=A(fb, "ACT-E05")["claim"].replace(" (the same condition as 'Move to a category')", ""))
    _, dA = run(pA, {"ACT-E05": A(fb, "ACT-E05")}, [{"op": "modify", "sid": "ACT-E05", "body": edited}], "rm")
    b = stm(fb, "C", "ACT-E05")
    s, dC = run(pText, b, [{"op": "remove", "sid": "ACT-E05.n2", "reason": "item no longer offered (synthetic)"}], "rm")
    try:
        s.apply("work", s.changeset("reuse", [{"op": "add", "sid": "ACT-E05.n2", "body": b["ACT-E05.n3"]}]))
        reuse = "accepted"
    except PreconditionFailed:
        reuse = "refused"
    assert brief(dA)["modified_semantic"] == 1 and brief(dC)["removed"] == 1 and reuse == "refused"
    R["removal"] = {"data": "synthetic change on real statements (ACT-E05)", "A": brief(dA), "BC": brief(dC),
                    "identity_survives": {"A": "the observation's identity survives; the removal is invisible as a removal (it is a modification)",
                                          "BC": "tombstone for exactly the removed rule; the other 3 statements untouched"},
                    "reuse_of_removed_sid": reuse,
                    "decisions": {"A": 1, "BC": 1},
                    "note": "With positional sids (<obs>.n<k>, FORMAT.md) a later re-normalization that renumbers would try to "
                            "re-add n2 with other content; the store refuses, so sids must be minted, not positional."}


# ----------------------------------------------------------------------------------------------- 4 split
def t_split():
    """(i) SYNTHETIC composition of two REAL claims: a coarse unit 'PB-M' = PB-E01 + PB-E02 (the shape of discovery PB-002)
    must be split because the upstream change narrows one half and widens the other.
    (ii) REAL: the two normalizers cut PB-E10 'tokenKey and password never included' as one statement (before) and two (after),
    although the claim is byte-identical."""
    fb, fa = "D1_pocketbase_before", "D1_pocketbase_after"
    merged = {"claim": A(fb, "PB-E01")["claim"] + " " + A(fb, "PB-E02")["claim"]}
    sA, dA = run(pA, {"PB-M": merged}, [{"op": "supersede", "sids": ["PB-M"], "reason": "halves evolve differently",
                                         "by": [{"sid": "PB-E01", "body": A(fa, "PB-E01")}, {"sid": "PB-E02", "body": A(fa, "PB-E02")}]}], "split")
    succ = sA.successors("PB-M", "work")
    # atomic statements: the coarse unit's statements ARE the statements of E01 and E02; nothing to split
    b = dict(stm(fb, "C", "PB-E01"), **stm(fb, "C", "PB-E02"))
    _, dC = run(pText, b, [{"op": "modify", "sid": "PB-E01.n2", "body": stm(fa, "C", "PB-E01")["PB-E01.n2"]}], "no split needed")
    # (ii)
    b10, a10 = stm(fb, "C", "PB-E10"), stm(fa, "C", "PB-E10")
    same_claim = OBS[fb]["PB-E10"]["claim"] == OBS[fa]["PB-E10"]["claim"]
    s2, d2 = run(pText, {"PB-E10.n4": b10["PB-E10.n4"]},
                 [{"op": "supersede", "sids": ["PB-E10.n4"], "reason": "normalizer cut it in two",
                   "by": [{"sid": "PB-E10.n4a", "body": a10["PB-E10.n4"]}, {"sid": "PB-E10.n4b", "body": a10["PB-E10.n5"]}]}], "split2")
    assert succ == ["PB-E01", "PB-E02"] and brief(dA)["superseded"] == 1 and brief(dC)["superseded"] == 0 and same_claim
    assert brief(d2) == {"added": 2, "removed": 0, "superseded": 1, "modified_semantic": 0, "modified_nonsemantic": 0, "unchanged": 0}
    R["split"] = {
        "coarse_unit_forced_to_split": {
            "data": "synthetic composition of two real claims (PB-E01 + PB-E02)", "A": brief(dA), "BC": brief(dC),
            "identity_survives": {"A": "no: PB-M is tombstoned, two new identities with lineage; every dependent must be re-pointed",
                                  "BC": "yes: all 7 statement identities survive, no split operation at all"},
            "decisions": {"A": 3, "BC": 0},
            "note": "holds only if statement identity is not derived from the observation id (sid = <obs>.n<k> would rename all 7)"},
        "atomic_statement_cut_differently_by_two_normalizers": {
            "data": "real (PB-E10.n4 before vs n4 + n5 after; claim byte-identical: %s)" % same_claim,
            "A": {"modified_semantic": 0, "unchanged": 1}, "BC": brief(d2),
            "identity_survives": {"A": "yes, nothing happened", "BC": "no: 1 tombstone + 2 new identities for a behavior that did not change"},
            "decisions": {"A": 0, "BC": 3}}}


# ----------------------------------------------------------------------------------------------- 5 merge
def t_merge():
    """REAL statements, cut difference between extractors: X1 writes 'add the clamped amount' and 'save the result' as two
    statements, D1 as one (ACT-E03.n5). Adopting D1's cut in a store that holds X1's is a merge."""
    x = stm("X1_actual_before", "C", "X1-ACT-07")
    d = stm("D1_actual_before", "C", "ACT-E03")
    s, dC = run(pText, {"X1-ACT-07.n4": x["X1-ACT-07.n4"], "X1-ACT-07.n5": x["X1-ACT-07.n5"]},
                [{"op": "supersede", "sids": ["X1-ACT-07.n4", "X1-ACT-07.n5"], "reason": "one rule",
                  "by": [{"sid": "S-add-to-hold", "body": d["ACT-E03.n5"]}]}], "merge")
    assert s.successors("X1-ACT-07.n4", "work") == ["S-add-to-hold"] and brief(dC)["superseded"] == 2
    R["merge"] = {"data": "real statements of two extractors (X1-ACT-07.n4 + n5 -> ACT-E03.n5)",
                  "A": "not needed: both extractors have the rule inside one observation (X1-ACT-07, ACT-E03)", "BC": brief(dC),
                  "identity_survives": {"A": "yes", "BC": "no: 2 tombstones, 1 new identity, lineage kept"},
                  "decisions": {"A": 0, "BC": 2}}


# ----------------------------------------------------------------------------------------------- 6 supersession
def t_supersession():
    """REAL: PB-E09 'never changes verified' -> 'marks verified when ...' recorded as replace instead of modify."""
    fb, fa = "D1_pocketbase_before", "D1_pocketbase_after"
    sA, dA = run(pA, {"PB-E09": A(fb, "PB-E09")}, [{"op": "supersede", "sids": ["PB-E09"], "by": [{"sid": "PB-E09b", "body": A(fa, "PB-E09")}]}], "sup")
    a = stm(fa, "C", "PB-E09")
    sC, dC = run(pText, stm(fb, "C", "PB-E09"), [{"op": "supersede", "sids": ["PB-E09.n1"],
                                                  "by": [{"sid": k + "x", "body": v} for k, v in a.items()]}], "sup")
    nA, nC = len(sA.successors("PB-E09", "work")), len(sC.successors("PB-E09.n1", "work"))
    assert (nA, nC) == (1, 8)
    R["supersession"] = {"data": "real (PB-E09)", "A": brief(dA), "BC": brief(dC), "successors": {"A": nA, "BC": nC},
                         "identity_survives": {"A": "by lineage only (1 successor)", "BC": "by lineage only (8 successors)"},
                         "decisions": {"A": 1, "BC": 1},
                         "note": "'modify or supersede' stays a judgment in both; in B/C a dependent of the old statement must "
                                 "pick among 8 successors (more decisions downstream, not counted here)."}


# ----------------------------------------------------------------------------------------------- 7 equivalent rewrite
def paired_statements(fb, fa, v, obs):
    b = [dict(s, text=s["text"]) for s in ST[(fb, v)].values() if s["obs_id"] == obs]
    a = [s for s in ST[(fa, v)].values() if s["obs_id"] == obs]
    M = text_sim_matrix(b, a)
    return [(b[i], a[j]) for i, j, _ in assign(M, 0.5)], len(b), len(a)


def t_equivalent_rewrite():
    """REAL: the 11 D1 observations whose claim is byte-identical before and after (4 actual, 7 pocketbase) were normalized
    by two different normalizers. A sees nothing. What do B and C see, by projection?  Then the same projections on
    statements that really changed: does the term signature hide real changes?"""
    import json
    res = {"data": "real (all D1 observations with identical claims)", "per_repo": {}}
    tot = Counter()
    for repo, fb, fa in (("actual", "D1_actual_before", "D1_actual_after"), ("pocketbase", "D1_pocketbase_before", "D1_pocketbase_after")):
        exp = json.load(open(VERS / "evolution" / repo / "expected_diff.json"))
        ids = [x["id"] for x in exp["unchanged"] + exp["textually_different_functionally_unchanged"]]
        c = Counter()
        for oid in ids:
            assert OBS[fb][oid]["claim"] == OBS[fa][oid]["claim"]
            c["observations"] += 1
            for v in "BC":
                pairs, nb, na = paired_statements(fb, fa, v, oid)
                c[f"{v}_statements_before"] += nb
                c[f"{v}_statements_after"] += na
                c[f"{v}_paired"] += len(pairs)
                c[f"{v}_text_identical"] += sum(1 for x, y in pairs if x["text"] == y["text"])
                c[f"{v}_text_identical_ignoring_case_punct"] += sum(1 for x, y in pairs if tok(x["text"]) == tok(y["text"]))
                if v == "C":
                    c["C_signature_identical"] += sum(1 for x, y in pairs if pSig(x) == pSig(y))
                    c["C_firm_term_set_identical"] += sum(1 for x, y in pairs if firm(x) == firm(y))
                c[f"{v}_cut_differs_obs"] += nb != na
        res["per_repo"][repo] = dict(c)
        tot.update(c)
    res["total"] = dict(tot)
    # run one of them through the store: ACT-E03, 6 statements each side
    pairs, nb, na = paired_statements("D1_actual_before", "D1_actual_after", "C", "ACT-E03")
    keep = lambda s: {x: s[x] for x in ("text", "pattern", "modality", "terms")}
    init = {f"S{i}": keep(x) for i, (x, _) in enumerate(pairs)}
    ops = [{"op": "modify", "sid": f"S{i}", "body": keep(y)} for i, (_, y) in enumerate(pairs)]
    _, d_text = run(pText, init, ops, "rewrite")
    _, d_sig = run(pSig, init, ops, "rewrite")
    _, d_terms = run(firm, init, ops, "rewrite")
    res["store_ACT-E03"] = {"A": {"unchanged": 1}, "BC_text_projection": brief(d_text), "C_signature_projection": brief(d_sig),
                            "C_firm_term_set_projection": brief(d_terms)}
    # real changes: are they visible to the signature?
    changed = [("D1_actual", "ACT-E01.n1", "ACT-E01.n1"), ("D1_actual", "ACT-E02.n1", "ACT-E02.n1"), ("D1_actual", "ACT-E05.n1", "ACT-E05.n1"),
               ("D1_actual", "ACT-E06.n1", "ACT-E06.n1"), ("D1_actual", "ACT-E09.n1", "ACT-E09.n1"), ("D1_actual", "ACT-E11.n1", "ACT-E11.n1"),
               ("D1_pocketbase", "PB-E01.n2", "PB-E01.n2"), ("D1_pocketbase", "PB-E01.n3", "PB-E01.n3"), ("D1_pocketbase", "PB-E01.n4", "PB-E01.n4"),
               ("D1_pocketbase", "PB-E02.n1", "PB-E02.n1"), ("D1_pocketbase", "PB-E09.n1", "PB-E09.n1")]
    vis = []
    for f, b, a in changed:
        x, y = ST[(f + "_before", "C")][b], ST[(f + "_after", "C")][a]
        vis.append({"before": b, "after": a, "firm_term_set_differs": firm(x) != firm(y), "signature_differs": pSig(x) != pSig(y)})
    res["real_changes_visible_to_signature"] = {
        "pairs": vis, "n": len(vis), "firm_term_set_differs": sum(v["firm_term_set_differs"] for v in vis),
        "signature_differs": sum(v["signature_differs"] for v in vis),
        "note": "statement pairs I read as really changed (see exp1 localization); a pair whose signature does NOT differ "
                "would be filed as a non-semantic edit by a signature projection"}
    # synthetic: a changed number is invisible to any term signature
    s = dict(keep(ST[("D1_pocketbase_before", "C")]["PB-E04.n1"]))
    s2 = dict(s, text=s["text"].replace("MORE THAN 9", "MORE THAN 5"))
    _, d_num = run(pSig, {"S": s}, [{"op": "modify", "sid": "S", "body": s2}], "number")
    assert s2["text"] != s["text"] and brief(d_num)["modified_nonsemantic"] == 1
    res["synthetic_number_change_under_signature_projection"] = brief(d_num)
    n = tot["C_paired"]
    res["decisions"] = {"A": 0, "BC_text_projection": n - tot["C_text_identical"],
                        "C_signature_projection": n - tot["C_signature_identical"]}
    res["identity_survives"] = {"A": "yes, trivially (byte-identical claims)",
                                "BC": "only if someone pairs the reworded statements; the store reports them as modified"}
    R["equivalent_rewrite"] = res


# ----------------------------------------------------------------------------------------------- 8 terminology change
def t_terminology():
    """SYNTHETIC glossary edits on REAL statements (D1_actual_after, 16 observations / 50 statements).
    (a) rename actual:envelope:ManualHold -> actual:envelope:ManualBuffer, surface 'manual hold' -> 'manual buffer'
    (b) definition of actual:envelope:ManualHold changes (rev 1 -> 2), no wording changes anywhere."""
    import re
    f = "D1_actual_after"
    OLD, NEW = "actual:envelope:ManualHold", "actual:envelope:ManualBuffer"
    pat = re.compile(r"manual hold|manually held amount|manually held", re.I)
    sub = lambda t: pat.sub("manual buffer", t)
    # ---- (a) rename
    a0 = {k: A(f, k) for k in OBS[f]}
    opsA = [{"op": "modify", "sid": k, "body": {"claim": sub(v["claim"])}} for k, v in a0.items() if sub(v["claim"]) != v["claim"]]
    _, dA = run(pA, a0, opsA, "rename")
    c0 = {k: {x: s[x] for x in ("text", "pattern", "modality", "terms")} for k, s in ST[(f, "C")].items()}
    ren = lambda b: dict(b, text=sub(b["text"]), terms=[dict(t, concept=NEW if t["concept"] == OLD else t["concept"],
                                                              surface=sub(t["surface"])) for t in b["terms"]])
    opsC = [{"op": "modify", "sid": k, "body": ren(v)} for k, v in c0.items() if ren(v) != v]
    _, dB = run(pText, c0, opsC, "rename")                      # B (and C compared by text)
    alias_of = {OLD: NEW}
    pIds = lambda b: [b["pattern"], b["modality"], sorted({alias_of.get(t["concept"], t["concept"]) for t in b["terms"] if t.get("mapping") in FIRM})]
    _, dC = run(pIds, c0, opsC, "rename")                       # C compared by term ids, old id resolved through alias_of
    n_firm = sum(1 for v in c0.values() if any(t["concept"] == OLD and t.get("mapping") in FIRM for t in v["terms"]))
    n_weak = sum(1 for v in c0.values() if any(t["concept"] == OLD and t.get("mapping") not in FIRM for t in v["terms"]))
    n_word_only = sum(1 for v in c0.values() if pat.search(v["text"]) and not any(t["concept"] == OLD for t in v["terms"]))
    assert brief(dC)["modified_semantic"] == 0
    rename = {"A_claims_rewritten": brief(dA), "B_text_projection": brief(dB), "C_term_id_projection_with_alias_of": brief(dC),
              "statements_linked_firm": n_firm, "statements_linked_related_or_ambiguous": n_weak,
              "statements_with_the_words_but_no_link": n_word_only,
              "decisions": {"A": brief(dA)["modified_semantic"], "B": brief(dB)["modified_semantic"], "C": n_weak + n_word_only},
              "identity_survives": {"A": "yes, but every rewritten claim shows as semantically modified",
                                    "B": "same as A, at statement level", "C": "yes; rewrite is mechanical and files as non-semantic"}}
    # ---- (b) definition change
    pin = lambda b, rev: dict(b, pins={t["concept"]: rev.get(t["concept"], 1) for t in b["terms"] if not t["concept"].startswith("new:")})
    c1 = {k: pin(v, {}) for k, v in c0.items()}
    stale = sorted(k for k, v in c1.items() if any(t["concept"] == OLD for t in v["terms"]))
    stale_firm = sorted(k for k, v in c1.items() if any(t["concept"] == OLD and t.get("mapping") in FIRM for t in v["terms"]))
    s = Store(projector=pText)
    s.init("main", c1)
    s.branch("work", "main")
    d_none = s.diff("main", "work")                                             # the glossary changed; the store did not
    # after review, statements whose meaning is unaffected are re-pinned to rev 2 (terminology.md R9.5)
    s.apply("work", s.changeset("re-pin after review", [{"op": "modify", "sid": k, "body": pin(c0[k], {OLD: 2})} for k in stale]))
    d_repin = s.diff("main", "work")
    a_mentions = sum(1 for v in a0.values() if pat.search(v["claim"]))
    assert len(d_none["unchanged"]) == len(c1) and len(d_repin["modified_nonsemantic"]) == len(stale)
    defchange = {"A_store_diff": {"unchanged": len(a0)}, "A_claims_that_contain_the_words": a_mentions,
                 "BC_store_diff_before_review": brief({k: d_none[k] for k in ("added", "removed", "superseded", "modified_semantic", "modified_nonsemantic", "unchanged")}),
                 "C_statements_flagged_stale_by_term_id": len(stale), "C_of_which_firm": len(stale_firm),
                 "C_observations_flagged": len({k.rsplit(".", 1)[0] for k in stale}),
                 "C_store_diff_after_repin": brief({k: d_repin[k] for k in ("added", "removed", "superseded", "modified_semantic", "modified_nonsemantic", "unchanged")}),
                 "decisions": {"A": "unknown: nothing is flagged; a keyword search finds %d of 16 claims" % a_mentions,
                               "B": "unknown: nothing is flagged", "C": len(stale)},
                 "identity_survives": {"A": "yes, silently with a different meaning", "B": "same as A",
                                       "C": "yes; staleness is computed outside the store from the two glossary revisions"}}
    R["terminology_change"] = {"data": "synthetic glossary edits on real statements (D1_actual_after)", "rename": rename,
                               "definition_change": defchange}


# ----------------------------------------------------------------------------------------------- positional sids
def t_positional_sid():
    """REAL: is <obs>.n<k> a usable identity? For D1 observations present before and after, pair statements by text inside
    the observation and check whether the pair has the same sid."""
    c = Counter()
    for fb, fa in (("D1_actual_before", "D1_actual_after"), ("D1_pocketbase_before", "D1_pocketbase_after")):
        for oid in OBS[fb]:
            pairs, nb, na = paired_statements(fb, fa, "B", oid)
            c["statement_pairs"] += len(pairs)
            c["pairs_with_same_sid"] += sum(1 for x, y in pairs if x["sid"] == y["sid"])
            common = {s["sid"] for s in ST[(fb, "B")].values() if s["obs_id"] == oid} & {s["sid"] for s in ST[(fa, "B")].values() if s["obs_id"] == oid}
            c["sids_present_on_both_sides"] += len(common)
            c["same_sid_but_not_paired_by_text"] += len(common) - sum(1 for x, y in pairs if x["sid"] == y["sid"])
    R["positional_sid"] = dict(c, note="same sid on both sides but a different rule: e.g. ACT-E04.n2 (before: 'nothing is held'; "
                                       "after: 'a manual hold of 0 MEANS use the automatic hold')")


def main():
    for t in (t_modification, t_addition, t_removal, t_split, t_merge, t_supersession, t_equivalent_rewrite, t_terminology, t_positional_sid):
        t()
        print("ok", t.__name__)
    tab = {}
    for k in ("modification", "addition", "removal", "supersession", "merge"):
        tab[k] = R[k]["decisions"]
    tab["split (coarse unit)"] = R["split"]["coarse_unit_forced_to_split"]["decisions"]
    tab["split (normalizer cut)"] = R["split"]["atomic_statement_cut_differently_by_two_normalizers"]["decisions"]
    tab["equivalent rewrite (11 obs)"] = R["equivalent_rewrite"]["decisions"]
    tab["term renamed"] = R["terminology_change"]["rename"]["decisions"]
    tab["term definition changed"] = R["terminology_change"]["definition_change"]["decisions"]
    R["decision_table"] = tab
    wjson(PARTS / "exp4.json", R)
    import json
    print(json.dumps(tab, indent=1))
    print(json.dumps(R["equivalent_rewrite"]["total"]), R["equivalent_rewrite"]["store_ACT-E03"])
    print(json.dumps(R["equivalent_rewrite"]["real_changes_visible_to_signature"], indent=0)[:1500])
    print(json.dumps(R["terminology_change"], indent=0)[:2500])
    print(R["positional_sid"])


if __name__ == "__main__":
    main()
