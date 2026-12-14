"""Tests for the natural-language model. Run from the workspace root:
   .venv/bin/python -m unittest discover -s models/natural-language/tests -v
"""
import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
import adapter  # noqa: E402
from adapter import Model, ModelError, split_segments, sentences, text_pin, quantities, tokens  # noqa: E402

DATA = os.path.join(ROOT, "data", "discovery.jsonl")
OBS = os.path.join(ROOT, "..", "..", "observations", "_combined", "discovery.jsonl")
TAG = "[#"


def leaves(v):
    if isinstance(v, dict):
        for x in v.values():
            yield from leaves(x)
    elif isinstance(v, list):
        for x in v:
            yield from leaves(x)
    else:
        yield "true" if v is True else "false" if v is False else str(v)


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="nl-test-")
        self.m = Model(self.dir, embeddings=False)
        self.rev0 = self.m.load(DATA)

    def tearDown(self):
        self.m.db.close()
        shutil.rmtree(self.dir, ignore_errors=True)

    def set_text(self, uid, old, new):
        t = self.m.get(uid)["text"]
        self.assertIn(old, t)
        return self.m.apply({"op": "modify", "id": uid, "set": {"text": t.replace(old, new)}})

    def two_branches(self, a_fn, b_fn):
        m = self.m
        m.branch("a"); m.branch("b")
        m.checkout("a"); a_fn(); m.commit("a")
        m.checkout("b"); b_fn(); m.commit("b")
        r1 = m.merge("a", "main")
        self.assertEqual(r1["conflicts"], [])
        return m.merge("b", "main")


class TestPreservation(Base):
    def test_every_observation_is_encoded_verbatim(self):
        rows = [json.loads(l) for l in open(OBS, encoding="utf-8")]
        self.assertEqual(len(rows), 153)
        for r in rows:
            ids = self.m.units_for_observation(r["id"])
            units = [self.m.get(u) for u in ids]
            prim = [u for u in units if u["kind"] in ("assertion", "question")]
            self.assertEqual(len(prim), 1, r["id"])
            p = prim[0]
            self.assertEqual(p["text"], r["claim"])
            self.assertEqual(p["epistemic"], r["epistemic"])
            self.assertEqual(p["intent"], r["intent"])
            self.assertEqual(p["kind"] == "question", r["epistemic"] == "unknown")
            self.assertEqual(p.get("modeling_note", ""), r["hard_to_model"])
            self.assertEqual(self.m.observations_for_unit(p["id"]), [r["id"]])
            if r["uncertainty"]:
                self.assertIn(r["uncertainty"], [u["text"] for u in units if u["kind"] == "caveat"])
            if r["conflicts"]:
                self.assertIn(r["conflicts"], [u["text"] for u in units if u["kind"] == "conflict"])
            prov = self.m.provenance(p["id"])
            self.assertEqual(len(prov), len(r["evidence"]))
            for e, pe in zip(r["evidence"], prov):
                for k in ("path", "lines", "kind", "quote"):
                    self.assertEqual(e[k], pe[k])
                self.assertEqual(pe["sha"], r["sha"])
                self.assertEqual(e.get("test_id"), pe.get("test_id"))
            notes = "\n".join(p["notes"])
            for leaf in leaves(r.get("detail") or {}):
                self.assertIn(leaf, notes, f"{r['id']}: detail value lost")

    def test_unit_counts_and_vocabulary(self):
        st = self.m.stats()
        self.assertEqual(st["by_kind"]["assertion"] + st["by_kind"]["question"], 153)
        for uid in self.m.unit_ids():
            u = self.m.get(uid)
            for tag in u.get("modality", []):
                self.assertIn(tag, adapter.MODALITY)
            for ln in u["links"]:
                self.assertIn(ln["to"], self.m.unit_ids())
                self.assertEqual(ln["pin"], text_pin(self.m.get(ln["to"])["text"]))

    def test_baseline_check_has_no_structural_errors(self):
        f = self.m.check()
        self.assertEqual([x for x in f if x["severity"] == "error"], [])
        self.assertEqual([x for x in f if x["kind"] == "stale-link"], [])
        self.assertEqual(sum(x["kind"] == "recorded-conflict" for x in f), 35)
        self.assertEqual(sum(x["kind"] == "open-question" for x in f), 11)
        self.assertLessEqual(sum(x["severity"] == "warning" for x in f), 2)


class TestText(unittest.TestCase):
    def test_segments_concatenate_to_text(self):
        for line in open(DATA, encoding="utf-8"):
            t = json.loads(line)["text"]
            self.assertEqual("".join(split_segments(t)), t)

    def test_sentence_split_keeps_abbreviations(self):
        s = sentences("It fails (e.g. a malformed message). Then it retries. Stage is ADMITTED.")
        self.assertEqual(len(s), 3)

    def test_quantities_and_tokens(self):
        q = quantities("at most 5 attempts per 180-second window, default 10")
        self.assertEqual(q["attempt"], {"5"})
        self.assertEqual(q["second"], {"180"})
        self.assertEqual(q["<default"], {"10"})
        self.assertIn("=requestotp", tokens("requestOTP"))
        self.assertIn("=requestotp", tokens("request-otp"))
        self.assertEqual(tokens("deleted"), tokens("deleting"))


class TestRetrieval(Base):
    def test_exact_get_and_missing(self):
        u = self.m.get("PB-009.a")
        self.assertIn("at most 5 auth-with-otp attempts per 180-second", u["text"])
        self.assertEqual(u["modality"], ["at-most", "must-not"])
        self.assertEqual({a["unit_id"] for a in u["_derived"]["attached"]}, {"PB-009.c", "PB-009.s1", "PB-009.u"})
        with self.assertRaises(KeyError):
            self.m.get("NOPE")

    def test_search_finds_and_abstains(self):
        self.assertEqual(self.m.search("how many OTP attempts are allowed", 3)[0], "PB-009.a")
        self.assertIn("IMM-028.a", self.m.search("can a partner see trashed assets", 3))
        self.assertIn("ACT-009.a", self.m.search("holdBudgetForNextMonth amount", 3))
        self.assertEqual(self.m.search("kubernetes autoscaling of pods", 5), [])
        self.assertEqual(self.m.search("", 5), [])
        self.assertLessEqual(len(self.m.search("update workflow", 4)), 4)

    def test_search_is_deterministic_and_ref_aware(self):
        a = self.m.search("retention days trash", 10)
        self.assertEqual(a, self.m.search("retention days trash", 10))
        self.m.branch("x"); self.m.checkout("x")
        self.m.apply({"op": "add", "unit": {"id": "X.a", "kind": "assertion", "text": "Zebra quokka wombat rule about marsupial quotas.",
                                           "epistemic": "unknown", "intent": "unclear"}})
        self.m.commit("x")
        self.assertEqual(self.m.search("quokka wombat marsupial", 3)[0], "X.a")
        self.assertEqual(self.m.search("quokka wombat marsupial", 3, ref="main"), [])

    def test_related_explicit_links_first(self):
        rel = self.m.related("PB-004.a", 12)
        by = {r["unit_id"]: r for r in rel}
        self.assertIn("exception-of", by["PB-003.a"]["relation"])
        self.assertIn("inverse:depends-on", by["PB-003.a"]["relation"])
        self.assertIn("PB-004.u", by)
        self.assertTrue(all(r["why"] is not None for r in rel))
        self.assertEqual(rel[0]["unit_id"], "PB-003.a")
        lex = self.m.related("ACT-016.a", 15)
        self.assertTrue(any(r["relation"] == "lexically-similar" for r in lex))


class TestRender(Base):
    def test_every_content_line_is_tagged_and_copied(self):
        ids = ["PB-004.a", "IMM-016.a", "TMP-039.q", "ACT-003.a", "TMP-021.a"]
        store = {u: self.m.get(u) for u in self.m.unit_ids()}
        for view in ("spec", "scenarios", "agent_context"):
            out = self.m.render(ids, view)
            for line in out.split("\n")[1:]:
                if not line.strip() or line.startswith("## "):
                    continue
                self.assertIn(TAG, line, f"{view}: untagged line {line!r}")
                tagged = [t.split("]")[0] for t in line.split(TAG)[1:]]
                for t in tagged:
                    self.assertIn(t, store)
            # the full prose of each requested primary unit appears verbatim in spec and agent_context
            if view != "scenarios":
                for u in ids:
                    self.assertIn(store[u]["text"], out)
        spec = self.m.render(["ACT-003.a"], "spec")
        self.assertIn(store["ACT-003.u"]["text"], spec)      # recorded doubt always travels with the assertion
        self.assertIn(store["ACT-003.c"]["text"], spec)

    def test_scenarios_view(self):
        out = self.m.render(["PB-004.a"], "scenarios")
        self.assertIn("Given the app is not in dev mode [#PB-004.s1]", out)
        derived = self.m.render(["TMP-021.a"], "scenarios")
        self.assertIn("DERIVED", derived)
        q = self.m.render(["TMP-039.q"], "scenarios")
        self.assertIn("No scenario: open question", q)
        self.assertEqual(self.m.render(["PB-004.a"], "scenarios"), out)

    def test_stale_scenario_is_marked(self):
        self.set_text("PB-004.a", "10 or more", "5 or more")
        self.assertIn("STALE", self.m.render(["PB-004.a"], "scenarios"))


class TestVersioning(Base):
    def test_branch_isolation_and_uncommitted_state(self):
        m = self.m
        fp = m.fingerprint("main")
        m.branch("p"); m.checkout("p")
        self.set_text("IMM-015.a", "30 days", "45 days")
        self.assertIn("45 days", m.get("IMM-015.a")["text"])                 # working state
        self.assertIn("30 days", m.get("IMM-015.a", ref="p")["text"])        # not committed yet
        r = m.commit("45", meta={"git": "abc"})
        self.assertIn("45 days", m.get("IMM-015.a", ref="p")["text"])
        self.assertIn("30 days", m.get("IMM-015.a", ref="main")["text"])
        self.assertEqual(m.fingerprint("main"), fp)
        m.checkout("main")
        self.assertIn("30 days", m.get("IMM-015.a")["text"])
        self.assertEqual(m.current(), self.rev0)
        self.assertEqual(m.log("p")[0]["meta"], {"git": "abc"})
        self.assertEqual(m.log("p")[0]["revision"], r)

    def test_add_modify_remove_and_diff(self):
        m = self.m
        m.branch("p"); m.checkout("p")
        new = m.apply({"op": "add", "unit": {"kind": "assertion", "obs": ["NEW-1"], "text": "A new rule.", "epistemic": "inferred",
                                            "intent": "unclear", "evidence": [{"path": "x", "lines": "1-1", "kind": "doc", "quote": "q", "sha": "0"}]}})
        self.assertEqual(new, ["NEW-1.a1"])
        self.assertEqual(self.set_text("PB-009.a", "at most 5", "at most 3"), ["PB-009.a"])
        gone = m.apply({"op": "remove", "observation": "ACT-022"})
        self.assertEqual(sorted(gone), ["ACT-022.a", "ACT-022.u"])
        m.commit("changes")
        d = {x["unit_id"]: x for x in m.diff("main", "p")}
        self.assertEqual({k: v["kind"] for k, v in d.items()},
                         {"NEW-1.a1": "added", "PB-009.a": "modified", "ACT-022.a": "removed", "ACT-022.u": "removed"})
        self.assertIn("numbers removed ['5'] added ['3']", d["PB-009.a"]["summary"])
        self.assertTrue(d["PB-009.a"]["semantic"])
        self.assertEqual(m.diff("p", "p"), [])
        self.assertEqual(m.units_for_observation("ACT-022"), [])
        self.assertEqual(len(m.units_for_observation("ACT-022", ref="main")), 2)
        with self.assertRaises(ModelError):
            m.apply({"op": "modify", "id": "PB-009.a", "set": {"id": "other"}})

    def test_modify_by_observation_and_rewrite_hint(self):
        m = self.m
        m.branch("p"); m.checkout("p")
        self.assertEqual(m.apply({"op": "modify", "observation": "IMM-028", "set": {"text": "Partners cannot see trashed assets."}}), ["IMM-028.a"])
        old = m.get("TMP-019.a")
        m.apply({"op": "remove", "id": "TMP-019.a", "cascade": True})
        m.apply({"op": "add", "unit": {**{k: v for k, v in old.items() if k != "_derived"}, "id": "TMP-019.b",
                                      "text": old["text"].replace("never block", "do not block")}})
        m.commit("rewrite under a new id")
        d = {x["unit_id"]: x for x in m.diff("main", "p")}
        self.assertEqual(d["TMP-019.b"].get("resembles_removed"), "TMP-019.a")

    def test_historical_reconstruction_and_persistence(self):
        m = self.m
        fp0 = m.fingerprint(self.rev0)
        snapshot = {u: m.get(u, ref=self.rev0) for u in m.unit_ids(self.rev0)}
        self.set_text("PB-009.a", "at most 5", "at most 3")
        m.apply({"op": "remove", "id": "IMM-001.s1"})
        r1 = m.commit("c1")
        self.assertNotEqual(m.fingerprint(r1), fp0)
        self.assertEqual(m.fingerprint(self.rev0), fp0)
        m.db.close()
        m2 = Model(self.dir, embeddings=False)            # reopen the same store
        self.m = m2
        self.assertEqual(m2.current(), r1)
        self.assertEqual(m2.fingerprint(self.rev0), fp0)
        self.assertEqual({u: m2.get(u, ref=self.rev0) for u in m2.unit_ids(self.rev0)}, snapshot)
        m2.checkout(self.rev0)
        self.assertIn("at most 5", m2.get("PB-009.a")["text"])
        with self.assertRaises(ModelError):
            m2.apply({"op": "remove", "id": "PB-009.a"})       # detached: read-only
        m2.checkout("main")
        self.assertEqual([h["revision"] for h in m2.history("PB-009.a")], [r1, self.rev0])

    def test_same_content_same_fingerprint(self):
        other = Model(tempfile.mkdtemp(prefix="nl-test-"), embeddings=False)
        other.load(DATA)
        self.assertEqual(other.fingerprint(), self.m.fingerprint())
        self.assertEqual(other.current(), self.m.current())      # revision ids are content-addressed
        other.db.close(); shutil.rmtree(other.workdir, ignore_errors=True)


class TestMerge(Base):
    def test_clean_three_way_merge(self):
        r = self.two_branches(lambda: self.set_text("IMM-026.a", "fewer than 2", "fewer than 3"),
                              lambda: self.set_text("PB-030.a", "432000", "86400"))
        self.assertEqual(r["conflicts"], [])
        self.assertIsNotNone(r["revision"])
        self.assertIn("fewer than 3", self.m.get("IMM-026.a", ref="main")["text"])
        self.assertIn("86400 s (comment", self.m.get("PB-030.a", ref="main")["text"])
        self.assertEqual(len(self.m.log("main")[0]["parents"]), 2)

    def test_same_unit_different_sentences_automerge(self):
        r = self.two_branches(lambda: self.set_text("PB-009.a", "at most 5", "at most 6"),
                              lambda: self.set_text("PB-009.a", "including successful ones", "including the successful ones"))
        self.assertEqual(r["conflicts"], [])
        t = self.m.get("PB-009.a", ref="main")["text"]
        self.assertIn("at most 6", t); self.assertIn("including the successful ones", t)
        self.assertTrue(any(w["kind"] == "sentence-level-automerge" for w in r["warnings"]))

    def test_same_sentence_conflict_blocks(self):
        before = self.m.fingerprint("main")
        r = self.two_branches(lambda: self.set_text("PB-009.a", "at most 5", "at most 6"),
                              lambda: self.set_text("PB-009.a", "at most 5", "at most 3"))
        self.assertIsNone(r["revision"])
        self.assertEqual(r["conflicts"][0]["kind"], "same-unit")
        self.assertIn("at most 6", self.m.get("PB-009.a", ref="main")["text"])   # target untouched by failed merge
        self.assertNotEqual(before, self.m.fingerprint("main"))

    def test_conflict_between_different_linked_units(self):
        r = self.two_branches(lambda: self.set_text("PB-004.a", "10 or more", "5 or more"),
                              lambda: self.set_text("PB-003.a", "fewer than 10", "fewer than 20"))
        self.assertIsNone(r["revision"])
        c = [x for x in r["conflicts"] if x["kind"] == "linked-units-changed"]
        self.assertEqual(sorted(c[0]["units"]), ["PB-003.a", "PB-004.a"])

    def test_conflict_assertion_vs_its_caveat_and_new_scenario(self):
        r = self.two_branches(lambda: self.set_text("IMM-012.a", "count > 0", "count > 1"),
                              lambda: self.m.apply({"op": "add", "unit": {
                                  "kind": "scenario", "obs": ["IMM-012"], "text": "Given one trashed asset\nWhen POST /trash/empty is called\nThen the AssetEmptyTrash job is queued",
                                  "links": [{"rel": "verifies", "to": "IMM-012.a"}]}}))
        self.assertIsNone(r["revision"])
        self.assertEqual(sorted(r["conflicts"][0]["units"]), ["IMM-012.a", "IMM-012.s1"])

    def test_conflict_unlinked_units_by_number(self):
        def unit(uid, text):
            return {"op": "add", "unit": {"id": uid, "kind": "assertion", "text": text, "epistemic": "inferred", "intent": "unclear",
                                          "evidence": [{"path": "x", "lines": "1-1", "kind": "doc", "quote": "q", "sha": "0"}]}}
        r = self.two_branches(lambda: self.m.apply(unit("N-1", "The upload size limit for a single asset is 100 megabytes by default.")),
                              lambda: self.m.apply(unit("N-2", "By default the upload size limit for a single asset is 250 megabytes.")))
        self.assertIsNone(r["revision"])
        self.assertEqual(r["conflicts"][0]["kind"], "possible-contradiction")
        self.assertEqual(sorted(r["conflicts"][0]["units"]), ["N-1", "N-2"])

    def test_modify_remove_and_dangling(self):
        r = self.two_branches(lambda: self.m.apply({"op": "remove", "id": "PB-008.a", "cascade": True}),
                              lambda: self.set_text("PB-004.a", "10 or more", "12 or more"))
        self.assertIsNone(r["revision"])
        self.assertIn("dangling-link", {c["kind"] for c in r["conflicts"]})

    def test_known_miss_paraphrased_contradiction_in_unlinked_units(self):
        """Documents a limit: the merge is clean although the two changes contradict each other."""
        r = self.two_branches(lambda: self.set_text("ACT-026.a", "All budget arithmetic is done on integers", "Every budget computation is carried out on whole numbers"),
                              lambda: self.set_text("ACT-025.a", "The mean is rounded to an integer with Math.round", "The mean is kept with two decimal places"))
        self.assertEqual(r["conflicts"], [])

    def test_fast_forward_and_already_merged(self):
        m = self.m
        m.branch("a"); m.checkout("a")
        self.set_text("PB-030.a", "432000", "86400"); ra = m.commit("a")
        r = m.merge("a", "main")
        self.assertEqual((r["revision"], r["note"]), (ra, "fast-forward"))
        self.assertEqual(m.merge("a", "main")["note"], "already merged")


class TestCheck(Base):
    def new(self, uid, text):
        return self.m.apply({"op": "add", "unit": {"id": uid, "kind": "assertion", "text": text, "epistemic": "explicit", "intent": "intended",
                                                   "evidence": [{"path": "x", "lines": "1-1", "kind": "doc", "quote": "q", "sha": "0"}]}})

    def pairs(self, kind=None):
        return [tuple(sorted(f["units"])) for f in self.m.check() if f["severity"] in ("warning", "error", "review") and (kind is None or f["kind"] == kind)]

    def test_seeded_number_contradiction(self):
        self.new("S-1", "Default configuration is trash enabled with 14 days.")
        self.assertIn(("IMM-015.a", "S-1"), self.pairs("possible-contradiction"))

    def test_seeded_negation_contradiction(self):
        self.new("S-2", "A partner (user the library is shared with) can view the owner's trashed assets.")
        self.assertIn(("IMM-028.a", "S-2"), self.pairs("possible-contradiction"))

    def test_known_miss_paraphrased_contradiction(self):
        """Documents a limit: nothing lexical connects this sentence to IMM-004 / IMM-028."""
        before = self.pairs()
        self.new("S-3", "Album editors are permitted to move other members' photos to the trash.")
        self.assertEqual(self.pairs(), before)

    def test_modification_makes_dependents_stale_until_repinned(self):
        self.set_text("PB-004.a", "10 or more", "5 or more")
        stale = {p[0] if p[1] == "PB-004.a" else p[1] for p in self.pairs("stale-link")}
        self.assertTrue({"PB-003.a", "PB-004.s1", "PB-004.u", "PB-037.q"} <= stale)
        self.m.apply({"op": "repin", "id": "PB-003.a"})
        stale2 = {u for p in self.pairs("stale-link") for u in p}
        self.assertNotIn("PB-003.a", stale2)

    def test_structural_findings(self):
        self.m.apply({"op": "remove", "id": "PB-008.a"})
        kinds = {f["kind"] for f in self.m.check() if f["severity"] == "error"}
        self.assertIn("dangling-link", kinds)
        self.m.apply({"op": "add", "unit": {"id": "E-1", "kind": "assertion", "text": "No evidence here.", "epistemic": "explicit", "intent": "intended",
                                           "modality": ["sometimes"]}})
        f = [x for x in self.m.check() if x["units"] == ["E-1"]]
        self.assertEqual({x["kind"] for x in f}, {"missing-evidence", "invalid-field"})


class TestHybrid(unittest.TestCase):
    def test_dense_ranker_if_available(self):
        d = tempfile.mkdtemp(prefix="nl-test-")
        m = Model(d)
        m.load(DATA)
        res = m.search("Does asking for a one-time code reveal whether the email address is registered?", 3)
        if not m.embeddings:
            self.skipTest("encoder not available; model fell back to lexical search")
        self.assertIn("PB-002.a", res)
        self.assertEqual(m.search("How is the Kubernetes deployment autoscaled?", 3), [])
        self.assertEqual(res, m.search("Does asking for a one-time code reveal whether the email address is registered?", 3))
        m.db.close(); shutil.rmtree(d, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
