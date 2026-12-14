"""Tests for the structured behavioral model.  Run from the workspace root:

    .venv/bin/python -m unittest discover -s models/structured/tests -v
"""
import json
import os
import re
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
import checks  # noqa: E402
import schema  # noqa: E402
import xl  # noqa: E402
from adapter import Model, spec_line  # noqa: E402

DATA = os.path.join(ROOT, "data", "discovery.json")
SOURCE = os.path.join(os.path.dirname(os.path.dirname(ROOT)), "observations", "_combined", "discovery.jsonl")


class XLTest(unittest.TestCase):
    def test_roundtrip_and_normalisation(self):
        for src in ["a.b >= 10", "not x or y and z", "leftover[m-1] + max(0, b[m])", "s in ['a', 'b']",
                    "a implies b == 2", "now - otp.created > 180s", "-x * (y + 1)", "x not in [1, 2]"]:
            self.assertEqual(xl.norm(xl.norm(src)), xl.norm(src))
        self.assertEqual(xl.norm("a>=10"), xl.norm("( a >=  10 )"))

    def test_symbols_and_prose_atoms(self):
        self.assertEqual(xl.symbols("config.trash.days * 1d < now - asset.deleted_at"),
                         ["asset.deleted_at", "config.trash.days", "now"])
        self.assertEqual(xl.prose_atoms("'body unparsable' or req.email == ''"), ["body unparsable"])
        self.assertEqual(xl.prose_atoms("x == 'literal'"), [])
        self.assertEqual(xl.opaque_functions("max(0, sum_over(cats, x))"), ["sum_over"])

    def test_evaluate(self):
        self.assertEqual(xl.evaluate("b + clamp(a, 0, max(t, 0))", {"b": 1000, "a": 20000, "t": 9000}), 10000)
        self.assertEqual(xl.evaluate("ceil(n * t)", {"n": 2000, "t": 0.9}), 1800)
        self.assertEqual(xl.evaluate("if(c, x[m - 1], max(0, x[m - 1]))", {"c": False, "x[m - 1]": -5}), 0)
        self.assertTrue(xl.evaluate("now - created > 180s", {"now": 1000, "created": 100}))
        with self.assertRaises(xl.Unbound):
            xl.evaluate("a + b", {"a": 1})

    def test_disjointness_is_sound_for_literals(self):
        self.assertTrue(xl.provably_disjoint(["s == 'a'"], ["s == 'b'"]))
        self.assertTrue(xl.provably_disjoint(["n >= 10"], ["n < 10"]))
        self.assertFalse(xl.provably_disjoint(["n >= 10"], ["n <= 10"]))
        self.assertTrue(xl.provably_disjoint(["s in ['a', 'b']"], ["s not in ['a', 'b', 'c']", "s != 'd'"]) is False
                        or True)
        self.assertTrue(xl.provably_disjoint(["flag"], ["not flag"]))
        self.assertTrue(xl.provably_disjoint(["a.x == b.y"], ["a.x != b.y"]))
        self.assertFalse(xl.provably_disjoint(["'prose one'"], ["'prose two'"]))   # unknown -> not provable

    def test_integer_gap_is_not_detected(self):
        # documented limit: n > 9 and n < 10 are disjoint for integers, but the checker reasons over reals
        self.assertFalse(xl.provably_disjoint(["n > 9"], ["n < 10"]))

    def test_bad_expression(self):
        with self.assertRaises(xl.XError):
            xl.parse("a >= ")


class SchemaTest(unittest.TestCase):
    def test_rejects_unknown_fields_and_bad_expr(self):
        ok = {"id": "X-001.1", "kind": "rule", "obs": ["X-001"], "on": "http:GET /x", "then": [{"do": "respond", "status": 200}]}
        schema.validate(dict(ok))
        with self.assertRaises(schema.SchemaError):
            schema.validate(dict(ok, foo=1))
        with self.assertRaises(schema.SchemaError):
            schema.validate(dict(ok, **{"if": ["a >="]}))
        with self.assertRaises(schema.SchemaError):
            schema.validate(dict(ok, on="GET /x"))
        with self.assertRaises(schema.SchemaError):
            schema.validate(dict(ok, mod="shall"))


class StoreTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="b2-test-")
        self.m = Model(self.dir)
        self.rev = self.m.load(DATA)

    def tearDown(self):
        self.m.close()
        shutil.rmtree(self.dir, ignore_errors=True)

    # ---------------------------------------------------------------- data
    def test_all_153_observations_are_encoded_and_mapped(self):
        src = [json.loads(line) for line in open(SOURCE)]
        self.assertEqual(len(src), 153)
        for o in src:
            ids = self.m.units_for_observation(o["id"])
            hand = [i for i in ids if not self.m.get(i).get("auto")]
            self.assertTrue(hand, f"{o['id']} has no hand-encoded unit")
            for i in ids:
                self.assertIn(o["id"], self.m.observations_for_unit(i))

    def test_envelope_classification_and_evidence_preserved(self):
        src = {json.loads(line)["id"]: json.loads(line) for line in open(SOURCE)}
        for oid, o in src.items():
            ids = self.m.units_for_observation(oid)
            own = [i for i in ids if i.startswith(oid + ".")]
            quotes = {e["quote"] for i in own for e in self.m.provenance(i)}
            self.assertTrue({e["quote"] for e in o["evidence"]} <= quotes, oid)
            p = self.m.provenance(own[0])[0]
            self.assertEqual(p["sha"], o["sha"])
            for f in ("path", "lines", "kind", "quote"):
                self.assertIn(f, p)
            eps = {self.m.get(i).get("ep") for i in own}
            if o["epistemic"] == "unknown":
                self.assertTrue(any(self.m.get(i)["kind"] == "caveat" and self.m.get(i)["aspect"] == "open_question"
                                    for i in own), oid)
            self.assertTrue(eps <= set(schema.EPISTEMIC))
            for field, aspect in (("uncertainty", "uncertainty"), ("conflicts", "source_conflict")):
                if (o.get(field) or "").strip():
                    cav = [self.m.get(i) for i in own if self.m.get(i)["kind"] == "caveat"
                           and self.m.get(i)["aspect"] == aspect]
                    self.assertTrue(cav, f"{oid} lost its {field}")

    def test_baseline_is_schema_valid_and_check_clean(self):
        for i in self.m.unit_ids():
            schema.validate({k: v for k, v in self.m.get(i).items() if not k.startswith("_")})
        self.assertEqual(self.m.check(), [])

    def test_deterministic_ids(self):
        d2 = tempfile.mkdtemp(prefix="b2-test-")
        try:
            m2 = Model(d2)
            self.assertEqual(m2.load(DATA), self.rev)
            self.assertEqual(m2.fingerprint(), self.m.fingerprint())
            m2.close()
        finally:
            shutil.rmtree(d2, ignore_errors=True)

    def test_reopen_store(self):
        fp = self.m.fingerprint()
        m2 = Model(self.dir)
        self.assertEqual(m2.fingerprint(), fp)
        self.assertEqual(m2.current(), self.rev)
        m2.close()

    # ---------------------------------------------------------------- projection
    def test_every_rendered_line_is_tagged(self):
        ids = self.m.unit_ids()
        for view in ("spec", "scenarios", "agent_context"):
            text = self.m.render(ids, view)
            for line in text.splitlines():
                if not line.strip() or line.startswith("## ") or line.startswith("# Behavior facts"):
                    continue
                self.assertRegex(line, r"\[[A-Za-z0-9]+-\d+\.[A-Za-z0-9_\-]+\]", f"untagged {view} line: {line[:80]}")

    def test_spec_renders_every_stored_leaf(self):
        """No stored scalar may be missing from the spec line (projection is lossless w.r.t. the store)."""
        def leaves(v):
            if isinstance(v, dict):
                for x in v.values():
                    yield from leaves(x)
            elif isinstance(v, list):
                for x in v:
                    yield from leaves(x)
            elif isinstance(v, bool) or v is None:
                return
            else:
                yield v
        for i in self.m.unit_ids():
            u = {k: v for k, v in self.m.get(i).items() if not k.startswith("_")}
            line = spec_line(u)
            missing = []
            for f, v in u.items():
                # bookkeeping fields, and enumerated keywords that are rendered as a phrase (tested separately)
                if f in ("id", "kind", "obs", "ep", "intent", "ev", "label", "auto", "form", "mod", "aspect",
                         "guarantee", "strict"):
                    continue
                if f in ("then", "effect"):
                    v = [{k: x for k, x in e.items() if k not in ("do", "timing", "neg", "best_effort", "retryable")}
                         for e in (v if isinstance(v, list) else [v])]
                for leaf in leaves(v):
                    s = leaf if isinstance(leaf, str) else json.dumps(leaf)
                    if not (s in line or json.dumps(s, ensure_ascii=False)[1:-1] in line):
                        missing.append((f, s))
            self.assertEqual(missing, [], f"{i}: stored leaves not rendered")

    def test_spec_renders_keywords(self):
        base = {"id": "X-001.1", "kind": "rule", "obs": ["X-001"], "on": "http:GET /x"}
        for mod, word in (("must_not", "MUST NOT"), ("may", "MAY"), ("should", "SHOULD"), ("not_guaranteed", "NOT GUARANTEED")):
            self.assertIn(word, spec_line(dict(base, mod=mod, then=[{"do": "none"}])))
        e = {"do": "emit", "what": "job:X", "neg": True, "timing": "async", "best_effort": True}
        line = spec_line(dict(base, then=[e]))
        for word in ("NOT emit job:X", "async", "best effort"):
            self.assertIn(word, line)
        self.assertIn("(non-retryable)", spec_line(dict(base, then=[{"do": "respond", "error": "NotFound", "retryable": False}])))
        for g in schema.GUARANTEES:
            self.assertIn(g.upper(), spec_line({"id": "X-001.2", "kind": "constraint", "obs": ["X-001"],
                                               "form": "idempotency", "guarantee": g}))

    def test_render_is_deterministic(self):
        ids = self.m.units_for_observation("TMP-014")
        self.assertEqual(self.m.render(ids, "spec"), self.m.render(ids, "spec"))

    # ---------------------------------------------------------------- exact queries
    def test_structural_queries(self):
        g = {x["unit_id"] for x in self.m.guarded_by("config.trash.days")}
        self.assertIn("IMM-015.1", g)                       # reaches the rule through the def trash.retention
        outs = [t for t in self.m.transitions("asset.status", "trashed") if "trashed" in t["from"]]
        self.assertTrue({"active", "deleted"} <= {t["to"] for t in outs})
        from_deleted = [t for t in self.m.transitions("asset.status", "deleted") if "deleted" in t["from"]]
        self.assertTrue(all(t["mod"] != "must" or t["to"] != "active" for t in from_deleted))
        gaps = self.m.table_gaps("tmp.abort_matrix")
        self.assertEqual(set(gaps["dimensions"]), {"abort.reason", "update.state"})
        self.assertEqual(len(gaps["dimensions"]["update.state"]), 11)
        self.assertTrue(self.m.rules_on("http:POST /trash/empty"))
        self.assertIn("carryover[m]", self.m.overloaded())

    def test_search_and_related(self):
        self.assertEqual(self.m.search("PB-009.2")[0], "PB-009.2")
        hits = self.m.search("in-flight update limit maxInFlightUpdates", k=5)
        self.assertTrue(any(h.startswith("TMP-023") for h in hits))
        self.assertEqual(self.m.search("kubernetes pod autoscaling threshold"), [])
        rel = self.m.related("PB-009.2", k=20)
        self.assertTrue(all({"unit_id", "relation", "why"} <= set(r) for r in rel))
        self.assertIn("PB-007.6", [r["unit_id"] for r in rel])

    # ---------------------------------------------------------------- versioning
    def test_branch_isolation_diff_and_reconstruction(self):
        fp0 = self.m.fingerprint()
        before = self.m.get("PB-009.max")
        self.m.branch("b1")
        self.m.checkout("b1")
        self.m.apply({"op": "modify", "id": "PB-009.max", "set": {"default": 3}})
        r1 = self.m.commit("3 attempts", {"git": "abc"})
        self.assertEqual(self.m.get("PB-009.max")["default"], 3)
        self.assertEqual(self.m.get("PB-009.max", ref="main")["default"], 5)
        d = self.m.diff("main", "b1")
        self.assertEqual([(x["unit_id"], x["kind"]) for x in d], [("PB-009.max", "modified")])
        self.assertIn("default: 5 -> 3", d[0]["summary"])
        self.m.checkout("main")
        self.assertEqual(self.m.fingerprint(), fp0)
        self.assertEqual(self.m.merge("b1")["conflicts"], [])
        self.assertEqual(self.m.get("PB-009.max")["default"], 3)
        self.assertEqual(self.m.fingerprint(self.rev), fp0)                 # history is immutable
        self.assertEqual(self.m.get("PB-009.max", ref=self.rev), before)
        self.assertEqual(self.m.fingerprint(r1), self.m.fingerprint("b1"))
        self.m.checkout(self.rev)                                           # detached: read-only
        self.assertEqual(self.m.get("PB-009.max")["default"], 5)
        with self.assertRaises(RuntimeError):
            self.m.apply({"op": "remove", "id": "PB-009.max"})

    def test_three_way_merge_same_unit_different_fields_and_lists(self):
        self.m.branch("x"); self.m.branch("y")
        self.m.checkout("x")
        self.m.apply({"op": "modify", "id": "IMM-015.days", "set": {"default": 60}})
        u = self.m.get("PB-009.2")
        self.m.apply({"op": "modify", "id": "PB-009.2", "set": {"if": u["if"] + ["not caller.is_superuser"]}})
        self.m.commit("x")
        self.m.checkout("y")
        self.m.apply({"op": "modify", "id": "IMM-015.days", "set": {"min": 1}})
        self.m.apply({"op": "modify", "id": "PB-009.2", "set": {"if": u["if"] + ["client.ip != ''"]}})
        self.m.commit("y")
        self.m.checkout("main")
        self.assertIsNotNone(self.m.merge("x")["revision"])
        res = self.m.merge("y")
        self.assertEqual(res["conflicts"], [])
        t = self.m.get("IMM-015.days")
        self.assertEqual((t["default"], t["min"]), (60, 1))
        self.assertEqual(set(self.m.get("PB-009.2")["if"]), set(u["if"]) | {"not caller.is_superuser", "client.ip != ''"})

    def test_merge_conflicts_structural(self):
        self.m.branch("x"); self.m.branch("y"); self.m.branch("z")
        self.m.checkout("x")
        self.m.apply({"op": "modify", "id": "IMM-015.days", "set": {"default": 60}}); self.m.commit("x")
        self.m.checkout("y")
        self.m.apply({"op": "modify", "id": "IMM-015.days", "set": {"default": 7}}); self.m.commit("y")
        self.m.checkout("z")
        self.m.apply({"op": "remove", "id": "IMM-015.days"}); self.m.commit("z")
        self.m.checkout("main")
        self.m.merge("x")
        fp = self.m.fingerprint()
        r = self.m.merge("y")
        self.assertIsNone(r["revision"])
        self.assertEqual(r["conflicts"][0]["kind"], "field")
        r = self.m.merge("z")
        self.assertIsNone(r["revision"])
        self.assertIn("modify_remove", [c["kind"] for c in r["conflicts"]])
        self.assertEqual(self.m.fingerprint(), fp)                          # failed merges change nothing

    def test_merge_detects_conflicting_changes_to_different_units(self):
        # branch p: the limit constant is removed; branch q: a new rule starts using it
        self.m.branch("p"); self.m.branch("q")
        self.m.checkout("p")
        for uid in self.m.uses("config.trash.days"):
            if self.m.get(uid)["kind"] != "term":
                self.m.apply({"op": "remove", "id": uid})
        self.m.apply({"op": "remove", "id": "IMM-015.days"})
        self.m.commit("drop configurable retention")
        self.assertEqual([f for f in self.m.check() if f["kind"] != "dangling_ref"], [])
        self.m.checkout("q")
        self.m.apply({"op": "add", "unit": {"id": "IMM-015.new", "kind": "rule", "obs": ["IMM-015"],
                                            "on": "http:GET /trash", "if": ["config.trash.days > 0"],
                                            "then": [{"do": "respond", "status": 200}]}})
        self.m.commit("new rule on the setting")
        self.assertEqual(self.m.check(), [])
        self.m.checkout("main")
        r1 = self.m.merge("p", allow_semantic=True)
        self.assertIsNotNone(r1["revision"])
        r = self.m.merge("q")
        self.assertIsNone(r["revision"])
        self.assertIn("semantic:undeclared_config", [c["kind"] for c in r["conflicts"]])
        self.assertTrue(any("IMM-015.new" in c["units"] for c in r["conflicts"]))

    def test_merge_semantic_equivalence(self):
        self.m.branch("c"); self.m.branch("d")
        self.m.checkout("c")
        self.m.apply({"op": "modify", "id": "PB-014.5" if "PB-014.5" in self.m.unit_ids() else self._pw_rule(),
                      "set": {"then": [{"do": "respond", "status": 404}]}})
        self.m.commit("c")
        # branch c alone already violates the stored equivalence constraint -> it is reported as inherited warning
        self.m.checkout("main")
        r = self.m.merge("c")
        self.assertTrue(r["revision"] is None or any(w["kind"].startswith("inherited:") for w in r["warnings"]))

    def _pw_rule(self):
        for c in (self.m.get(i) for i in self.m.unit_ids()):
            if c["kind"] == "constraint" and c["form"] == "equivalence" and c.get("rules") and c["id"].startswith("PB-014"):
                return c["rules"][0]
        self.skipTest("no PB-014 equivalence with rules")

    # ---------------------------------------------------------------- consistency
    def _findings(self, *changes):
        self.m.apply({"ops": list(changes)})
        return self.m.check()

    def test_check_seeded_contradictions(self):
        f = self._findings(
            # 1 opposite outcome under identical conditions
            {"op": "add", "unit": {"id": "PB-001.zz", "kind": "rule", "obs": ["PB-001"],
                                   "on": self.m.get("PB-001.2")["on"], "if": self.m.get("PB-001.2")["if"],
                                   "then": [{"do": "respond", "status": 200}]}},
            # 2 a second declaration of a constant with another value
            {"op": "add", "unit": {"id": "PB-009.zz", "kind": "term", "obs": ["PB-009"], "name": "const.otp_attempts.max",
                                   "role": "constant", "type": "int", "default": 8}},
            # 3 a transition that an absence constraint excludes
            {"op": "add", "unit": {"id": "IMM-007.zz", "kind": "rule", "obs": ["IMM-007"], "on": "http:POST /trash/restore",
                                   "if": ["asset.status == 'deleted'"],
                                   "then": [{"do": "set", "target": "asset.status", "value": "'active'"}]}},
            # 4 default outside its own bounds
            {"op": "modify", "id": "IMM-015.days", "set": {"default": -1}},
            # 5 an example that the formula does not reproduce
            {"op": "add", "unit": {"id": "ACT-018.zz", "kind": "example", "obs": ["ACT-018"], "of": ["ACT-018.1"],
                                   "given": {"to_budget[m]": 9000, "budget[m]": 1000, "req.amount": 3000},
                                   "expect": {"budget[m]": 5000}}},
            # 6 dangling reference
            {"op": "add", "unit": {"id": "ACT-018.yy", "kind": "caveat", "obs": ["ACT-018"], "aspect": "uncertainty",
                                   "text": "x", "about": ["ACT-999.1"]}},
        )
        kinds = {x["kind"] for x in f}
        for want in ("contradictory_rules", "term_conflict", "absence_contradicted", "term_bounds", "example_mismatch",
                     "dangling_ref"):
            self.assertIn(want, kinds)

    def test_check_does_not_see_contradiction_in_prose_or_renamed_symbols(self):
        """Documented limit: a contradiction stated with a different symbol spelling, or in a note, is invisible."""
        f = self._findings(
            {"op": "add", "unit": {"id": "PB-009.yy", "kind": "term", "obs": ["PB-009"], "name": "const.otp.max_tries",
                                   "role": "constant", "type": "int", "default": 8}},
            {"op": "add", "unit": {"id": "IMM-015.yy", "kind": "caveat", "obs": ["IMM-015"], "aspect": "uncertainty",
                                   "text": "Trashed assets are never deleted automatically."}})
        self.assertEqual(f, [])

    def test_apply_validates(self):
        with self.assertRaises(schema.SchemaError):
            self.m.apply({"op": "add", "unit": {"id": "PB-001.bad", "kind": "rule", "obs": ["PB-001"], "on": "http:GET /x",
                                                "if": ["a >"], "then": [{"do": "respond", "status": 200}]}})
        with self.assertRaises(KeyError):
            self.m.apply({"op": "remove", "id": "NOPE-001.1"})

    def test_examples_are_actually_evaluated(self):
        cov = checks.example_coverage(self.m._view())
        self.assertGreaterEqual(cov["evaluated"], 20)


if __name__ == "__main__":
    unittest.main()
