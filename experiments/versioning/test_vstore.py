#!/usr/bin/env python3
"""Tests for vstore (researcher D1).

REAL  = uses only the evolution data extracted from upstream commit pairs.
SYNTHETIC = at least one side of the scenario is invented by the researcher (the real `before`
            state of actual is used as the base so that the statements are realistic). Every synthetic
            test says so in its name and docstring.
Run from the workspace root: .venv/bin/python -m unittest -v experiments/versioning/test_vstore.py
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import replay as rp  # noqa: E402
from vstore import (MergeConflict, PreconditionFailed, RebaseConflict, Store, StoreError,  # noqa: E402
                    VerificationRequired, oid)

PASS = {"system": "SIMULATED verifier", "result": "pass", "git": []}


def load(repo, side):
    return {o["id"]: o for o in rp.read_jsonl(rp.EVOL / repo / f"{side}.jsonl")}


def actual_main():
    """Store whose main is the REAL `before` state of actual."""
    before = load("actual", "before")
    s = Store(projector=rp.projector)
    s.init("main", {i: (o, rp.refs_of(o)) for i, o in before.items()})
    return s, before, load("actual", "after")


def real_change_ops(s, before, after, only=None, skip=()):
    ops = []
    head = s.entries("main")
    for i, o in after.items():
        if (only and i not in only) or i in skip:
            continue
        if i not in before:
            ops.append({"op": "add", "sid": i, "body": o, "refs": list(rp.refs_of(o))})
        elif o["claim"] != before[i]["claim"]:
            ops.append({"op": "modify", "sid": i, "body": o, "refs": list(rp.refs_of(o)), "expect": head[i]["v"]})
    return ops


def edit(o, claim):
    return {**o, "claim": claim}


class RealReplay(unittest.TestCase):
    def test_real_actual_replay_equals_after(self):
        r = rp.replay("actual")
        self.assertTrue(r["ok"], r["checks"])
        self.assertEqual((len(r["diff_root_to_merge"]["added"]), len(r["diff_root_to_merge"]["modified_semantic"])), (5, 7))

    def test_real_pocketbase_replay_equals_after(self):
        r = rp.replay("pocketbase")
        self.assertTrue(r["ok"], r["checks"])
        self.assertEqual((len(r["diff_root_to_merge"]["added"]), len(r["diff_root_to_merge"]["modified_semantic"])), (2, 3))

    def test_real_attention_flags_api_statement_left_behind(self):
        """REAL: ACT-E10 (API forNextMonth) is unchanged but depends on ACT-E01, which changed. This is the
        inconsistency the discovery researcher recorded as ACT-014. Found only because depends_on was declared."""
        r = rp.replay("actual")
        pairs = {tuple(a["sids"]) for a in r["attention_at_merge"]}
        self.assertIn(("ACT-E10", "ACT-E01"), pairs)

    def test_real_bugfix_creates_no_revision(self):
        self.assertTrue(rp.replay_bugfix()["ok"])

    def test_real_without_projector_everything_is_modified(self):
        """REAL: with the default identity projector the store cannot tell a citation re-pin from a functional
        change - all 11 statements shared by before/after of actual differ (their sha field changed)."""
        before, after = load("actual", "before"), load("actual", "after")
        s = Store()
        a = s.init("main", before)
        s.branch("x", "main")
        s.apply("x", s.changeset("all", [{"op": "modify", "sid": i, "body": after[i]} for i in before]))
        d = s.diff(a, "x")
        self.assertEqual(len(d["modified_semantic"]), 11)
        self.assertEqual(d["modified_nonsemantic"], [])


class Immutability(unittest.TestCase):
    def test_revision_id_is_content_address_and_tamper_is_detected(self):
        s, before, after = actual_main()
        root = s.refs["main"]
        self.assertEqual(root, oid(s.get(root)))
        self.assertEqual(s.verify(), [])
        s.objects[root] = s.objects[root].replace(b"ACT-E01", b"ACT-E99", 1)   # tamper
        self.assertEqual(s.verify(), [root])

    def test_same_content_same_revision_id(self):
        a, _, _ = actual_main()
        b, _, _ = actual_main()
        self.assertEqual(a.refs["main"], b.refs["main"])

    def test_history_survives_later_changes_exactly(self):
        s, before, after = actual_main()
        root = s.refs["main"]
        s.branch("f", "main")
        s.apply("f", s.changeset("real change", real_change_ops(s, before, after)))
        s.merge("main", "f", verification=PASS)
        self.assertEqual(s.checkout(root), before)
        self.assertNotEqual(s.refs["main"], root)

    def test_protected_main_rejects_direct_change_and_unverified_merge(self):
        s, before, after = actual_main()
        cs = s.changeset("x", [{"op": "remove", "sid": "ACT-E09"}])
        with self.assertRaises(VerificationRequired):
            s.apply("main", cs)
        s.branch("f", "main")
        s.apply("f", cs)
        with self.assertRaises(VerificationRequired):
            s.merge("main", "f")
        with self.assertRaises(VerificationRequired):
            s.merge("main", "f", verification={"system": "x", "result": "fail"})
        s.merge("main", "f", verification=PASS)

    def test_save_load_roundtrip(self):
        s, before, after = actual_main()
        with tempfile.TemporaryDirectory() as tmp:
            s.save(Path(tmp) / "s.json")
            t = Store.load(Path(tmp) / "s.json", projector=rp.projector)
        self.assertEqual(t.refs, s.refs)
        self.assertEqual(t.checkout("main"), before)
        self.assertEqual(t.verify(), [])


class ChangeSets(unittest.TestCase):
    def test_changeset_is_atomic(self):
        """SYNTHETIC failure: one bad op -> nothing of the change set is applied."""
        s, before, after = actual_main()
        s.branch("f", "main")
        ops = real_change_ops(s, before, after) + [{"op": "modify", "sid": "ACT-E99", "body": {}}]
        with self.assertRaises(PreconditionFailed):
            s.apply("f", s.changeset("bad", ops))
        self.assertEqual(s.refs["f"], s.refs["main"])

    def test_real_change_cannot_be_applied_partially_when_refs_are_declared(self):
        """REAL data, partial application: ACT-E01 (after) depends on ACT-E13, which the same change adds.
        Applying the E01 modification alone is rejected - the change set is the unit that is consistent."""
        s, before, after = actual_main()
        s.branch("f", "main")
        with self.assertRaises(PreconditionFailed):
            s.apply("f", s.changeset("only E01", real_change_ops(s, before, after, only={"ACT-E01"})))

    def test_merge_records_changesets_and_git_links(self):
        s, before, after = actual_main()
        s.branch("f", "main")
        cs = s.changeset("real change", real_change_ops(s, before, after),
                         links=[{"repo": "actual", "sha": "47cb5e1ecf5ebfe420ccc0734c22010e3b9756f9", "role": "implements"}])
        s.apply("f", cs, git=[{"repo": "actual", "sha": "47cb5e1ecf5ebfe420ccc0734c22010e3b9756f9", "role": "implements"}])
        m = s.merge("main", "f", verification=PASS)
        self.assertEqual(s.get(m)["changesets"], [cs])
        self.assertEqual([x["kind"] for x in s.revisions_for_git("47cb5e1ecf5ebfe420ccc0734c22010e3b9756f9")], ["revision"])

    def test_synthetic_counterfactual_forgotten_statement_is_flagged(self):
        """SYNTHETIC variation of the real change: the author forgets to update ACT-E04 (reset hold), whose
        code did not change. The declared dependency E04 -> E01 puts it on the attention list."""
        s, before, after = actual_main()
        root = s.refs["main"]
        s.branch("f", "main")
        s.apply("f", s.changeset("real change minus E04", real_change_ops(s, before, after, skip={"ACT-E04"})))
        att = {(a["sid"], tuple(a["depends_on_changed"])) for a in s.diff(root, "f")["attention"]}
        self.assertIn(("ACT-E04", ("ACT-E01",)), att)


class Tombstones(unittest.TestCase):
    def test_synthetic_remove_leaves_tombstone_and_identity_is_never_reused(self):
        """SYNTHETIC removal (neither real change removed a statement)."""
        s, before, after = actual_main()
        root = s.refs["main"]
        s.branch("f", "main")
        s.apply("f", s.changeset("drop", [{"op": "remove", "sid": "ACT-E09", "reason": "feature removed"}]))
        self.assertNotIn("ACT-E09", s.checkout("f"))
        self.assertEqual(s.checkout("f", include_tombstones=True)["ACT-E09"]["last_body"], before["ACT-E09"])
        self.assertIn("ACT-E09", s.checkout(root))                       # history query at the old revision
        self.assertEqual([e["event"] for e in s.history("ACT-E09", "f")], ["added", "removed"])
        with self.assertRaises(PreconditionFailed):
            s.apply("f", s.changeset("reuse", [{"op": "add", "sid": "ACT-E09", "body": {"claim": "other"}}]))

    def test_synthetic_remove_is_blocked_while_something_depends_on_it(self):
        """SYNTHETIC: ACT-E06 (before) depends on ACT-E04; removing E04 alone is rejected."""
        s, before, after = actual_main()
        s.branch("f", "main")
        with self.assertRaises(PreconditionFailed):
            s.apply("f", s.changeset("drop reset", [{"op": "remove", "sid": "ACT-E04"}]))

    def test_synthetic_split_and_merge_of_statements(self):
        """SYNTHETIC split (1 -> 2) and merge (2 -> 1) with lineage; the old identities resolve to successors."""
        s, before, after = actual_main()
        s.branch("f", "main")
        e03 = before["ACT-E03"]
        s.apply("f", s.changeset("split hold rule", [{"op": "supersede", "sids": ["ACT-E09"], "by": [
            {"sid": "ACT-E09a", "body": edit(before["ACT-E09"], "click opens transactions (desktop)")},
            {"sid": "ACT-E09b", "body": edit(before["ACT-E09"], "tap opens transactions (mobile)")}], "reason": "split by platform"}]))
        self.assertEqual(s.successors("ACT-E09", "f"), ["ACT-E09a", "ACT-E09b"])
        self.assertEqual(s.entries("f")["ACT-E09a"]["from"], ["ACT-E09"])
        d = s.diff("main", "f")
        self.assertEqual((d["superseded"], d["added"]), (["ACT-E09"], ["ACT-E09a", "ACT-E09b"]))
        s.apply("f", s.changeset("merge back", [{"op": "supersede", "sids": ["ACT-E09a", "ACT-E09b"], "by": [
            {"sid": "ACT-E09c", "body": edit(before["ACT-E09"], "click or tap opens transactions")}]}]))
        self.assertEqual(s.successors("ACT-E09", "f"), ["ACT-E09c"])
        self.assertEqual(s.entries("f")["ACT-E09c"]["from"], ["ACT-E09a", "ACT-E09b"])
        self.assertEqual(e03, s.checkout("f")["ACT-E03"])

    def test_synthetic_split_keeping_the_old_identity(self):
        """SYNTHETIC: a split where one part keeps the original identity (E06 narrowed, E17 carved out) -
        the shape of the real ACT-E06/E17 case if one chooses to call it a split."""
        s, before, after = actual_main()
        s.branch("f", "main")
        s.apply("f", s.changeset("carve out", [{"op": "supersede", "sids": ["ACT-E06"], "by": [
            {"sid": "ACT-E06", "body": edit(before["ACT-E06"], "narrowed"), "refs": ["ACT-E04", "ACT-E11"]},
            {"sid": "ACT-E17", "body": {"claim": "carved out"}}]}]))
        self.assertEqual(s.successors("ACT-E06", "f"), ["ACT-E06"])
        self.assertEqual(s.entries("f")["ACT-E17"]["from"], ["ACT-E06"])
        self.assertEqual([e["event"] for e in s.history("ACT-E06", "f")], ["added", "modified"])


class Conflicts(unittest.TestCase):
    """Branch `real` always carries the REAL actual change; branch `syn` is SYNTHETIC."""

    def setUp(self):
        self.s, self.before, self.after = actual_main()
        s = self.s
        s.branch("real", "main")
        s.branch("syn", "main")
        s.apply("real", s.changeset("real change", real_change_ops(s, self.before, self.after)))

    def conflict_types(self):
        s = self.s
        res = s.merge3(s.merge_base("real", "syn"), s.refs["real"], s.refs["syn"])
        return res, sorted((c["type"], tuple(c["sids"])) for c in res["conflicts"])

    def test_synthetic_same_statement_conflict(self):
        """SYNTHETIC: another branch redefines To Budget (ACT-E01) differently."""
        s = self.s
        s.apply("syn", s.changeset("cap hold", [{"op": "modify", "sid": "ACT-E01", "body": edit(
            self.before["ACT-E01"], "To Budget = ... - min(manual hold, available funds)")}]))
        res, types = self.conflict_types()
        self.assertEqual(types, [("same-statement", ("ACT-E01",))])
        self.assertTrue(res["conflicts"][0]["semantic"])
        s.merge("main", "real", verification=PASS)
        with self.assertRaises(MergeConflict):
            s.merge("main", "syn", verification=PASS)

    def test_synthetic_evidence_only_conflict_is_marked_nonsemantic(self):
        """SYNTHETIC: both branches re-cite the unchanged ACT-E08 differently."""
        s = self.s
        s.apply("real", s.changeset("repin a", [{"op": "modify", "sid": "ACT-E08", "body": {**self.before["ACT-E08"], "sha": "a" * 40}}]))
        s.apply("syn", s.changeset("repin b", [{"op": "modify", "sid": "ACT-E08", "body": {**self.before["ACT-E08"], "sha": "b" * 40}}]))
        res, types = self.conflict_types()
        self.assertEqual(types, [("same-statement", ("ACT-E08",))])
        self.assertFalse(res["conflicts"][0]["semantic"])

    def test_synthetic_joint_inconsistency_WITH_declared_dependency_gives_attention_not_conflict(self):
        """SYNTHETIC: the other branch documents the API promise 'forNextMonth is exactly the amount subtracted
        from To Budget' on ACT-E10 while the real branch changes ACT-E01. Different statements -> no structural
        conflict; the declared dependency E10 -> E01 yields a reviewer flag."""
        s = self.s
        s.apply("syn", s.changeset("api promise", [{"op": "modify", "sid": "ACT-E10", "body": edit(
            self.before["ACT-E10"], "API forNextMonth is exactly the amount subtracted from To Budget for that month.")}]))
        res, types = self.conflict_types()
        self.assertEqual(types, [])
        self.assertIn(("ACT-E10", "ACT-E01"), {tuple(a["sids"]) for a in res["attention"]})

    def test_synthetic_joint_inconsistency_WITHOUT_dependency_is_invisible(self):
        """SYNTHETIC, documents a LIMIT: the same contradiction as above, added as a new statement that declares
        no dependency. The merge is clean and nothing is flagged."""
        s = self.s
        s.apply("syn", s.changeset("api promise", [{"op": "add", "sid": "SYN-1", "body": {
            "claim": "API forNextMonth is exactly the amount subtracted from To Budget for that month."}}]))
        res, types = self.conflict_types()
        self.assertEqual(types, [])
        self.assertEqual([a for a in res["attention"] if "SYN-1" in a["sids"]], [])
        s.merge("main", "real", verification=PASS)
        s.merge("main", "syn", verification=PASS)                      # contradiction is now on main

    def test_synthetic_dependency_removed_conflict(self):
        """SYNTHETIC: the other branch retires 'rollover overspending' (ACT-E08; nothing depends on it in the
        `before` state, so the removal is valid on its own). The real branch adds ACT-E14 (automatic hold),
        which re-uses the carryover flag and declares a dependency on ACT-E08. Each branch is consistent;
        the merge result is not, and no statement was edited on both sides."""
        s = self.s
        s.apply("syn", s.changeset("retire rollover", [{"op": "remove", "sid": "ACT-E08"}]))
        _, types = self.conflict_types()
        self.assertEqual(types, [("dependency-removed", ("ACT-E14", "ACT-E08"))])

    def test_synthetic_modify_vs_remove_conflict(self):
        """SYNTHETIC: the other branch removes the income-cell click behavior the real change modifies."""
        s = self.s
        s.apply("syn", s.changeset("drop click", [{"op": "remove", "sid": "ACT-E09"}]))
        _, types = self.conflict_types()
        self.assertEqual(types, [("modify-vs-remove", ("ACT-E09",))])

    def test_synthetic_identity_conflict_both_split_differently(self):
        """SYNTHETIC: two branches (neither is the real change) split ACT-E03 differently."""
        s = self.s
        b = self.before["ACT-E03"]
        s.branch("syn2", "main")
        # every dependent must be re-pointed by the splitting change set, otherwise the store refuses it
        repoint = lambda to: [{"op": "modify", "sid": "ACT-E05", "body": self.before["ACT-E05"], "refs": [to]}]
        s.apply("syn2", s.changeset("split guard/clamp", [{"op": "supersede", "sids": ["ACT-E03"], "by": [
            {"sid": "ACT-E03-guard", "body": edit(b, "guard"), "refs": ["ACT-E01"]},
            {"sid": "ACT-E03-clamp", "body": edit(b, "clamp"), "refs": ["ACT-E01"]}]}] + repoint("ACT-E03-guard")))
        s.apply("syn", s.changeset("split ui/api", [{"op": "supersede", "sids": ["ACT-E03"], "by": [
            {"sid": "ACT-E03-ui", "body": edit(b, "ui"), "refs": ["ACT-E01"]},
            {"sid": "ACT-E03-api", "body": edit(b, "api"), "refs": ["ACT-E01"]}]}] + repoint("ACT-E03-ui")))
        res = s.merge3(s.merge_base("syn2", "syn"), s.refs["syn2"], s.refs["syn"])
        types = sorted((c["type"], tuple(c["sids"])) for c in res["conflicts"])
        self.assertIn(("identity", ("ACT-E03",)), types)
        c = [c for c in res["conflicts"] if c["type"] == "identity"][0]
        self.assertEqual((c["ours_successors"], c["theirs_successors"]),
                         (["ACT-E03-clamp", "ACT-E03-guard"], ["ACT-E03-api", "ACT-E03-ui"]))

    def test_synthetic_split_is_refused_while_dependents_still_point_at_the_old_identity(self):
        """SYNTHETIC split on the REAL after-state: ACT-E15 depends on ACT-E07, so splitting E07 without
        re-pointing E15 is rejected - a split is an edit to every dependent."""
        s = self.s
        b = self.before["ACT-E07"]
        with self.assertRaises(PreconditionFailed):
            s.apply("real", s.changeset("split by type", [{"op": "supersede", "sids": ["ACT-E07"], "by": [
                {"sid": "ACT-E07-exp", "body": edit(b, "expense")}, {"sid": "ACT-E07-inc", "body": edit(b, "income")}]}]))

    def test_synthetic_identity_conflict_split_vs_modify(self):
        """SYNTHETIC: the other branch splits ACT-E05, which the real change modifies."""
        s = self.s
        b = self.before["ACT-E05"]
        s.apply("syn", s.changeset("split", [{"op": "supersede", "sids": ["ACT-E05"], "by": [
            {"sid": "ACT-E05-offer", "body": edit(b, "offer"), "refs": ["ACT-E03"]}, {"sid": "ACT-E05-effect", "body": edit(b, "effect")}]}]))
        _, types = self.conflict_types()
        self.assertEqual(types, [("identity", ("ACT-E05",))])

    def test_synthetic_same_split_on_both_sides_merges_cleanly(self):
        """SYNTHETIC: the identical split made independently on two branches is not a conflict."""
        s = self.s
        b = self.before["ACT-E08"]
        op = {"op": "supersede", "sids": ["ACT-E08"], "by": [
            {"sid": "ACT-E08-carry", "body": edit(b, "carry")}, {"sid": "ACT-E08-overspent", "body": edit(b, "overspent")}]}
        s.branch("syn2", "main")
        s.apply("syn2", s.changeset("split", [op]))
        s.apply("syn", s.changeset("split", [op]))
        res = s.merge3(s.merge_base("syn2", "syn"), s.refs["syn2"], s.refs["syn"])
        self.assertEqual(res["conflicts"], [])
        self.assertEqual(s.refs["syn2"], s.refs["syn"])                 # same parent + same content => same revision id

    def test_synthetic_add_add_conflict_same_identity_different_content(self):
        """SYNTHETIC: both branches introduce the identity ACT-E13 with different content."""
        s = self.s
        s.apply("syn", s.changeset("other E13", [{"op": "add", "sid": "ACT-E13", "body": {"claim": "hold = manual + automatic"}}]))
        _, types = self.conflict_types()
        self.assertEqual(types, [("add-add", ("ACT-E13",))])

    def test_synthetic_duplicate_behavior_under_two_identities_is_invisible(self):
        """SYNTHETIC, documents a LIMIT: the other branch adds the real ACT-E13 statement under another id.
        Byte-identical body, different identity -> clean merge, main ends up with the behavior stated twice."""
        s = self.s
        s.apply("syn", s.changeset("dup", [{"op": "add", "sid": "SYN-13", "body": self.after["ACT-E13"]}]))
        res, types = self.conflict_types()
        self.assertEqual(types, [])
        self.assertEqual([a for a in res["attention"] if "SYN-13" in a["sids"]], [])
        self.assertEqual(res["entries"]["SYN-13"]["v"], res["entries"]["ACT-E13"]["v"])

    def test_synthetic_disjoint_changes_merge_cleanly(self):
        """SYNTHETIC: unrelated new statement + the real change."""
        s = self.s
        s.apply("syn", s.changeset("new", [{"op": "add", "sid": "SYN-2", "body": {"claim": "unrelated"}}]))
        s.merge("main", "real", verification=PASS)
        m = s.merge("main", "syn", verification=PASS)
        self.assertEqual(set(s.checkout("main")), set(self.after) | {"SYN-2"})
        self.assertEqual(len(s.get(m)["parents"]), 2)


class Rebase(unittest.TestCase):
    def setUp(self):
        self.s, self.before, self.after = actual_main()
        s = self.s
        s.branch("real", "main")
        s.branch("long", "main")
        s.apply("real", s.changeset("real change", real_change_ops(s, self.before, self.after)))

    def test_synthetic_rebase_replays_changesets_on_moved_main(self):
        """SYNTHETIC long-lived branch touching a statement the real change left alone."""
        s = self.s
        cs = s.changeset("clarify carryover", [{"op": "modify", "sid": "ACT-E08", "body": edit(self.before["ACT-E08"], "clarified")}])
        s.apply("long", cs)
        s.merge("main", "real", verification=PASS)
        new = s.rebase("long", "main")
        self.assertEqual(len(new), 1)
        self.assertEqual(s.get(new[0])["parents"], [s.refs["main"]])
        self.assertEqual(s.get(new[0])["changesets"], [cs])              # same change set, new revision
        self.assertEqual(s.checkout("long")["ACT-E08"]["claim"], "clarified")
        self.assertEqual(s.checkout("long")["ACT-E01"], self.after["ACT-E01"])

    def test_synthetic_rebase_stops_at_the_changeset_that_no_longer_applies(self):
        """SYNTHETIC: the long-lived branch edited ACT-E01 as it was before main moved."""
        s = self.s
        s.apply("long", s.changeset("ok", [{"op": "modify", "sid": "ACT-E08", "body": edit(self.before["ACT-E08"], "clarified")}]))
        s.apply("long", s.changeset("stale edit", [{"op": "modify", "sid": "ACT-E01", "body": edit(self.before["ACT-E01"], "stale")}]))
        tip = s.refs["long"]
        s.merge("main", "real", verification=PASS)
        with self.assertRaises(RebaseConflict) as cm:
            s.rebase("long", "main")
        self.assertEqual(cm.exception.title, "stale edit")
        self.assertEqual(s.refs["long"], tip)                            # branch untouched on failure

    def test_synthetic_merge_and_rebase_agree_on_content_when_clean(self):
        """SYNTHETIC: merging main into the branch and rebasing the branch give the same statements."""
        s = self.s
        s.apply("long", s.changeset("clarify", [{"op": "modify", "sid": "ACT-E08", "body": edit(self.before["ACT-E08"], "clarified")}]))
        s.merge("main", "real", verification=PASS)
        s.branch("long-merge", "long")
        s.merge("long-merge", "main")
        s.rebase("long", "main")
        self.assertEqual(s.checkout("long"), s.checkout("long-merge"))
        self.assertNotEqual(s.refs["long"], s.refs["long-merge"])        # different history, same content

    def test_synthetic_rebase_cannot_see_dependency_staleness_without_refs(self):
        """SYNTHETIC, documents a LIMIT: the long-lived branch adds a statement that silently assumes the OLD
        To Budget formula but declares no dependency. Rebase succeeds with no warning."""
        s = self.s
        s.apply("long", s.changeset("assume old formula", [{"op": "add", "sid": "SYN-3", "body": {
            "claim": "Resetting the hold always returns the full 'for next month' amount to To Budget."}}]))
        s.merge("main", "real", verification=PASS)
        s.rebase("long", "main")
        self.assertIn("SYN-3", s.checkout("long"))


class Attestations(unittest.TestCase):
    def test_attestation_requires_live_statement_and_is_append_only(self):
        s, before, after = actual_main()
        head = s.refs["main"]
        a = s.attest("main", ["ACT-E03"], "pass", [{"repo": "actual", "sha": "f" * 40, "role": "verified-implementation"}], "SIMULATED")
        self.assertEqual(s.refs["main"], head)
        self.assertEqual(s.attestations("ACT-E03")[0]["id"], a)
        self.assertEqual(s.attestations("ACT-E03")[0]["statements"]["ACT-E03"], s.entries("main")["ACT-E03"]["v"])
        with self.assertRaises(StoreError):
            s.attest("main", ["NOPE"], "pass", [], "SIMULATED")


if __name__ == "__main__":
    unittest.main(verbosity=2)
