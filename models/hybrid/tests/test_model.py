"""Tests for the hybrid model. Run from the workspace root:
   .venv/bin/python -m unittest discover -s models/hybrid/tests -v"""
import json, os, re, shutil, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from adapter import Model, numbers_in  # noqa: E402

DATA = os.path.join(HERE, "..", "data", "discovery.json")
SRC = os.path.join(HERE, "..", "..", "..", "observations", "_combined", "discovery.jsonl")


def fact(subject, attr, op, value, unit="", qualifier=""):
    return {"subject": subject, "attr": attr, "qualifier": qualifier, "op": op, "value": str(value), "unit": unit}


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="hybrid-test-")
        self.m = Model(self.dir)
        self.rev0 = self.m.load(DATA)

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def edit(self, branch, unit, old, new, **extra):
        m = self.m
        m.checkout(branch)
        text = m.get(unit)["text"]
        self.assertIn(old, text)
        m.apply({"op": "modify", "id": unit, "data": {"text": text.replace(old, new, 1), **extra}})
        return m.commit(f"{branch}: {unit}")


class Preservation(Base):
    def test_all_observations_encoded_losslessly(self):
        src = [json.loads(l) for l in open(SRC)]
        self.assertEqual(len(src), 153)
        for o in src:
            units = self.m.units_for_observation(o["id"])
            self.assertTrue(units, o["id"])
            joined = " ".join(self.m.get(u)["text"] for u in units)
            self.assertEqual(" ".join(joined.split()), " ".join(o["claim"].split()), o["id"])
            self.assertEqual(numbers_in(joined), numbers_in(" ".join(o["claim"].split())))
            g = self.m.get(units[0])
            for k in ("uncertainty", "conflicts", "hard_to_model", "sha", "researcher", "epistemic", "intent"):
                self.assertEqual(g["source"][k], o[k], (o["id"], k))
            self.assertEqual(g["source"]["detail"], o.get("detail") or {})
            prov = self.m.provenance(units[-1])
            self.assertEqual([{k: e[k] for k in ev} for e, ev in zip(prov, o["evidence"])], o["evidence"])
            for u in units:
                self.assertEqual(self.m.observations_for_unit(u), [o["id"]])

    def test_unknown_stays_unknown(self):
        src = [json.loads(l) for l in open(SRC)]
        for o in src:
            if o["epistemic"] == "unknown":
                us = self.m.units_for_observation(o["id"])
                self.assertTrue(all(self.m.get(u)["epistemic"] == "unknown" for u in us), o["id"])
                self.assertNotIn("Scenario:", self.m.render(us, "scenarios"))

    def test_vocabulary_is_enforced(self):
        with self.assertRaises(ValueError):
            self.m.apply({"op": "add", "data": {"obs": "X-001", "text": "t", "kind": "shall"}})
        with self.assertRaises(ValueError):
            self.m.apply({"op": "modify", "id": "PB-009.1", "data": {"links": [{"type": "related", "target": "PB-001.1"}]}})

    def test_loaded_data_has_no_unrecorded_inconsistency(self):
        kinds = {f["kind"] for f in self.m.check()}
        self.assertLessEqual(kinds, {"recorded-conflict", "recorded-source-conflict"})


class Retrieval(Base):
    def test_keyword_search_without_embeddings(self):
        res, _ = self.m.search_scored("history.maxInFlightUpdates default", 5, mode="bm25_ent")
        self.assertIn("TMP-023.1", [u for u, _ in res[:3]])

    def test_default_search_and_ref(self):
        hits = self.m.search("How many non-expired OTPs can a record have?", 5)
        self.assertIn("PB-004", {h.rsplit(".", 1)[0] for h in hits})
        self.assertEqual(self.m.search("trash retention days", 3, ref=self.rev0)[:1], self.m.search("trash retention days", 3)[:1])

    def test_related_reports_typed_links_first(self):
        rel = self.m.related("IMM-016.1", 10)
        self.assertEqual((rel[0]["unit_id"], rel[0]["relation"]), ("IMM-015.1", "exception-of"))
        self.assertTrue(all(r["why"] for r in rel))
        back = self.m.related("IMM-015.1", 20)
        self.assertIn(("IMM-016.1", "has-exception"), {(r["unit_id"], r["relation"]) for r in back})


class Projection(Base):
    def test_every_line_is_tagged_and_text_is_verbatim(self):
        ids = self.m.unit_ids()
        for view in ("spec", "scenarios", "agent_context"):
            out = self.m.render(ids, view)
            for u in ("ACT-001.1", "PB-024.1", "TMP-030.1", "IMM-032.1"):
                self.assertIn(self.m.get(u)["text"], out, (view, u))
            for line in out.splitlines():
                if not line.strip() or line in ("STATEMENTS", "GLOSSARY") or (view == "spec" and line.startswith("# ")):
                    continue
                self.assertRegex(line, r"\[[A-Z]+-\d{3}\.\d+\]", (view, line[:80]))

    def test_projection_adds_no_numbers(self):
        """Every number in a rendered unit comes from stored content of that unit, its observation or its entities."""
        for u in ("PB-009.1", "TMP-026.1", "ACT-016.2", "IMM-017.3"):
            g = self.m.get(u)
            stored = json.dumps(g) + json.dumps(self.m.provenance(u)) + " ".join(
                json.dumps(self.m.get("entity:" + a["entity"])) for a in g["about"])
            for r in self.m.related(u, 50):
                stored += r["unit_id"] + r["why"]
            for view in ("spec", "scenarios", "agent_context"):
                for n in numbers_in(self.m.render([u], view)):
                    self.assertIn(n.lstrip("-"), stored, (u, view, n))


class Versioning(Base):
    def test_branch_isolation_and_history(self):
        m = self.m
        fp0 = m.fingerprint()
        m.branch("b1")
        self.edit("b1", "PB-009.1", "at most 5", "at most 3")
        m.checkout("main")
        self.assertIn("at most 5", m.get("PB-009.1")["text"])
        self.assertIn("at most 3", m.get("PB-009.1", ref="b1")["text"])
        self.assertEqual(m.fingerprint("main"), fp0)
        self.assertEqual(m.fingerprint(self.rev0), fp0)
        self.assertNotEqual(m.fingerprint("b1"), fp0)
        d = m.diff("main", "b1")
        self.assertEqual([(x["unit_id"], x["kind"]) for x in d], [("PB-009.1", "modified")])

    def test_uncommitted_changes_stay_on_their_branch(self):
        m = self.m
        m.branch("b1"); m.checkout("b1")
        m.apply({"op": "remove", "id": "PB-001.1"})
        self.assertNotIn("PB-001.1", m.unit_ids())
        m.checkout("main")
        self.assertIn("PB-001.1", m.unit_ids())

    def test_revision_ids_and_fingerprints_are_reproducible(self):
        d2 = tempfile.mkdtemp(prefix="hybrid-test-")
        try:
            m2 = Model(d2)
            self.assertEqual(m2.load(DATA), self.rev0)
            self.assertEqual(m2.fingerprint(), self.m.fingerprint())
        finally:
            shutil.rmtree(d2, ignore_errors=True)

    def test_add_modify_remove_and_diff(self):
        m = self.m
        ids = m.apply({"op": "add", "data": {"obs": "NEW-001", "repo": "immich", "text": "A new behavior.", "about": [{"entity": "immich:stack", "role": "defines"}]},
                       "observation": {"repo": "immich", "epistemic": "inferred", "intent": "observed", "uncertainty": "not sure"}})
        self.assertEqual(ids, ["NEW-001.1"])
        self.assertEqual(m.get("NEW-001.1")["epistemic"], "inferred")
        self.assertEqual(m.get("NEW-001.1")["source"]["uncertainty"], "not sure")
        m.apply({"op": "remove", "id": "IMM-038.2"})
        r = m.commit("x", meta={"git": "deadbeef"})
        kinds = {(d["unit_id"], d["kind"]) for d in m.diff(self.rev0, r)}
        self.assertEqual(kinds, {("NEW-001.1", "added"), ("obs:NEW-001", "added"), ("IMM-038.2", "removed")})
        self.assertEqual(m.log()[0]["meta"], {"git": "deadbeef"})
        self.assertEqual(len(m.unit_ids(self.rev0)), 310)


class Merge(Base):
    def two(self):
        self.m.branch("a"); self.m.branch("b")

    def test_independent_changes_merge_cleanly(self):
        m = self.m; self.two()
        self.edit("a", "PB-030.2", "file 180 s", "file 120 s")
        self.edit("b", "IMM-026.1", "the first remaining asset", "the newest remaining asset")
        m.checkout("main")
        self.assertEqual(m.merge("a")["conflicts"], [])
        r = m.merge("b")
        self.assertTrue(r["revision"]); self.assertEqual(r["conflicts"], [])
        self.assertIn("file 120 s", m.get("PB-030.2")["text"]); self.assertIn("newest", m.get("IMM-026.1")["text"])
        self.assertEqual(m.current(), r["revision"])

    def test_same_unit_conflict_blocks(self):
        m = self.m; self.two()
        self.edit("a", "PB-009.1", "at most 5", "at most 3")
        self.edit("b", "PB-009.1", "at most 5", "at most 8")
        m.checkout("main"); m.merge("a")
        before = m.fingerprint("main")
        r = m.merge("b")
        self.assertIsNone(r["revision"]); self.assertEqual(r["conflicts"][0]["kind"], "same-unit")
        self.assertEqual(m.fingerprint("main"), before)

    def test_text_and_status_changes_on_one_unit_automerge(self):
        m = self.m; self.two()
        self.edit("a", "PB-009.1", "at most 5", "at most 3")
        m.checkout("b"); m.apply({"op": "modify", "id": "PB-009.1", "data": {"epistemic": "inferred"}}); m.commit("b")
        m.checkout("main"); m.merge("a"); r = m.merge("b")
        self.assertTrue(r["revision"])
        g = m.get("PB-009.1")
        self.assertIn("at most 3", g["text"]); self.assertEqual(g["epistemic"], "inferred")

    def test_modify_remove_conflict(self):
        m = self.m; self.two()
        self.edit("a", "IMM-038.2", "emits no", "emits one")
        m.checkout("b"); m.apply({"op": "remove", "id": "IMM-038.2"}); m.commit("b")
        m.checkout("main"); m.merge("a")
        self.assertEqual(m.merge("b")["conflicts"][0]["kind"], "modify-remove")

    def test_different_units_conflicting_facts_block(self):
        m = self.m; self.two()
        self.edit("a", "IMM-015.2", "30 days", "60 days", facts=[fact("immich:trash_days", "default", "=", 60, "days"), fact("immich:trash_enabled", "default", "=", "on")])
        m.checkout("b")
        m.apply({"op": "modify", "id": "IMM-036.1", "data": {"facts": [fact("immich:trash_days", "default", "=", 30, "days")]}})
        m.commit("b")
        m.checkout("main"); self.assertTrue(m.merge("a")["revision"])
        r = m.merge("b")
        self.assertIsNone(r["revision"])
        c = [c for c in r["conflicts"] if c["kind"] == "fact-mismatch"]
        self.assertEqual(c[0]["units"], ["IMM-015.2", "IMM-036.1"])

    def test_different_units_joined_by_link_block(self):
        m = self.m; self.two()
        self.edit("a", "IMM-015.1", "at or before", "before")
        self.edit("b", "IMM-016.1", "0 days", "1 day")
        m.checkout("main"); m.merge("a")
        r = m.merge("b")
        self.assertIsNone(r["revision"]); self.assertEqual(r["conflicts"][0]["kind"], "linked-statements")
        self.assertEqual(sorted(r["conflicts"][0]["units"]), ["IMM-015.1", "IMM-016.1"])

    def test_shared_entity_only_warns(self):
        m = self.m; self.two()
        self.edit("a", "PB-014.1", "returns 403 if password", "returns 401 if password")
        self.edit("b", "PB-016.2", "with 'email' moved to the front", "in their configured order")
        m.checkout("main"); m.merge("a")
        r = m.merge("b")
        self.assertTrue(r["revision"]); self.assertEqual(r["warnings"][0]["kind"], "shared-defined-entity")

    def test_removed_target_of_new_link_blocks(self):
        m = self.m; self.two()
        m.checkout("a"); m.apply({"op": "remove", "kind": "observation", "id": "IMM-024"}); m.commit("a")
        m.checkout("b")
        m.apply({"op": "modify", "id": "IMM-025.1", "data": {"links": [{"type": "depends-on", "target": "IMM-024.1"}]}}); m.commit("b")
        m.checkout("main"); m.merge("a")
        r = m.merge("b")
        self.assertIsNone(r["revision"]); self.assertIn("dangling-link", {c["kind"] for c in r["conflicts"]})


class Check(Base):
    def test_seeded_fact_contradiction(self):
        m = self.m
        new = m.apply({"op": "add", "data": {"obs": "SEED-001", "repo": "temporal", "text": "The default of history.maxInFlightUpdates is 25.",
                                              "about": [{"entity": "temporal:max_in_flight", "role": "defines"}],
                                              "facts": [fact("temporal:max_in_flight", "default", "=", 25)]}})[0]
        f = [x for x in m.check() if x["kind"] == "fact-mismatch"]
        self.assertEqual(len(f), 1); self.assertEqual(f[0]["units"], ["SEED-001.1", "TMP-023.1"]); self.assertEqual(new, "SEED-001.1")

    def test_recorded_contradiction_is_reported_as_recorded(self):
        m = self.m
        m.apply({"op": "add", "data": {"obs": "SEED-002", "repo": "temporal", "text": "The default of history.maxInFlightUpdates is 25.",
                                        "facts": [fact("temporal:max_in_flight", "default", "=", 25)],
                                        "links": [{"type": "contradicts", "target": "TMP-023.1", "note": "blog post vs config"}]}})
        kinds = [x["kind"] for x in m.check() if "SEED-002.1" in x["units"]]
        self.assertEqual(sorted(set(kinds)), ["recorded-conflict"])

    def test_structural_findings(self):
        m = self.m
        m.apply({"op": "remove", "id": "PB-004.1"})
        m.apply({"op": "remove", "kind": "entity", "id": "pocketbase:dev_mode"})
        kinds = {x["kind"] for x in m.check()}
        self.assertIn("dangling-link", kinds); self.assertIn("unknown-entity", kinds)

    def test_literal_near_duplicate_with_other_number(self):
        m = self.m
        if m._embed(["probe"]) is None:
            self.skipTest("embedding model not available")
        t = m.get("PB-009.1")["text"].replace("at most 5", "at most 9")
        m.apply({"op": "add", "data": {"obs": "SEED-003", "repo": "pocketbase", "text": t}})
        f = [x for x in m.check() if x["kind"] == "near-duplicate-divergence"]
        self.assertEqual([x["units"] for x in f], [["PB-009.1", "SEED-003.1"]])


if __name__ == "__main__":
    unittest.main()
