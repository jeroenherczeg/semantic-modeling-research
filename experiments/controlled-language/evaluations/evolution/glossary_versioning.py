#!/usr/bin/env python3
"""Experiment 5a - prototype of rules/terminology.md section 9 (glossary versioning).

GlossaryHistory keeps every revision of one repo's glossary, addressed by content hash (revision 0 is the file as it is
on disk; its hash is the SHA-256 of the file bytes, i.e. the value in VERSION.json that statements already pin).
  change_definition  rev + 1, previous definition appended to history[]                        (9.2 definition change)
  editorial          definition text replaced, rev unchanged                                   (9.2 editorial)
  rename             new id; old id kept as tombstone (deprecated, alias_of -> new)            (9.2 rename, R9.3)
  resolve(stmt)      the (id, rev, definition) of every linked term AT THE REVISION THE STATEMENT PINS
  status(stmt)       current | stale, per R9.4: computed from two glossary revisions and the statement's term ids only
The glossary files and statements are read, never written.
"""
from __future__ import annotations

import copy
import hashlib
import json
import re
from collections import Counter

from common import CL, FIRM, PARTS, jl, wjson

HEX = re.compile(r"[0-9a-f]{64}")


def pin_of(stmt):
    """The pinned glossary hash. Three spellings occur in the data: {"version","sha256"}, "label:<sha>", "label@sha256:<sha>"."""
    m = HEX.search(json.dumps(stmt.get("glossary_version", "")))
    return m.group(0) if m else None


def canon_hash(terms):
    return hashlib.sha256(json.dumps(terms, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


class GlossaryHistory:
    def __init__(self, path):
        raw = open(path, "rb").read()
        g = json.loads(raw)
        self.repo = g["repo"]
        self.revs = {}                 # hash -> {"label", "parent", "terms": {id: term}, "change"}
        self.head = hashlib.sha256(raw).hexdigest()
        self.revs[self.head] = {"label": "v1", "parent": None, "terms": {t["id"]: t for t in g["terms"]}, "change": None}

    def _commit(self, terms, label, change):
        h = canon_hash(terms)
        self.revs[h] = {"label": label, "parent": self.head, "terms": terms, "change": change}
        self.head = h
        return h

    def terms(self, h=None):
        return self.revs[h or self.head]["terms"]

    def change_definition(self, tid, new_def, label, changed_in=""):
        terms = copy.deepcopy(self.terms())
        t = terms[tid]
        t.setdefault("history", []).append({"rev": t["rev"], "definition": t["definition"], "value": t.get("value"), "changed_in": changed_in})
        t["definition"], t["rev"] = new_def, t["rev"] + 1
        return self._commit(terms, label, {"kind": "definition", "term": tid})

    def editorial(self, tid, new_text):
        terms = copy.deepcopy(self.terms())
        terms[tid]["definition"] = new_text
        return self._commit(terms, self.revs[self.head]["label"], {"kind": "editorial", "term": tid})

    def rename(self, tid, new_id, new_name, label):
        terms = copy.deepcopy(self.terms())
        old = terms[tid]
        terms[new_id] = dict(copy.deepcopy(old), id=new_id, name=new_name)
        old["deprecated"] = True
        old["relations"] = [{"type": "alias_of", "to": new_id, "note": "renamed"}]
        return self._commit(terms, label, {"kind": "rename", "term": tid, "to": new_id})

    def _follow(self, tid, terms):
        seen = set()
        while tid in terms and terms[tid].get("deprecated") and tid not in seen:
            seen.add(tid)
            nxt = [r["to"] for r in terms[tid]["relations"] if r["type"] == "alias_of"]
            if not nxt:
                break
            tid = nxt[0]
        return tid

    def resolve(self, stmt):
        """Definitions the statement was interpreted with (its pinned revision)."""
        terms = self.terms(pin_of(stmt))
        return [{"surface": t["surface"], "id": t["concept"], "mapping": t.get("mapping"),
                 "rev": terms[t["concept"]]["rev"], "definition": terms[t["concept"]]["definition"]}
                for t in stmt["terms"] if t["concept"] in terms]

    def status(self, stmt, newest=None, firm_only=False):
        """R9.4: current iff every referenced term has the same (id, rev) in the newest glossary as in the pinned one,
        after following alias_of."""
        old, new = self.terms(pin_of(stmt)), self.terms(newest)
        stale = []
        for t in stmt["terms"]:
            c = t["concept"]
            if c not in old or (firm_only and t.get("mapping") not in FIRM):
                continue
            n = self._follow(c, new)
            if n not in new or new[n]["rev"] != old[c]["rev"]:
                stale.append(c)
        return ("stale" if stale else "current"), sorted(set(stale))

    def render(self, stmt):
        return stmt["text"] + "".join(f"\n    [{r['id']} rev {r['rev']}] {r['definition']}" for r in self.resolve(stmt))


def demo():
    out = {}
    gpath = CL / "glossary" / "discovery" / "actual.json"
    version = json.load(open(CL / "glossary" / "discovery" / "VERSION.json"))
    gh = GlossaryHistory(gpath)
    v1 = gh.head
    assert v1 == version["sha256"]["actual.json"]
    stmts = jl(CL / "normalized" / "discovery" / "A" / "actual" / "statements_C.jsonl")
    assert all(pin_of(s) == v1 for s in stmts)
    TB = "actual:envelope:ToBudget"
    case = [c for c in jl(CL / "evaluations" / "evolution" / "glossary_change_public.jsonl") if c["case_id"] == "GC-ACT-01"][0]
    old_def = gh.terms()[TB]["definition"]

    # 1 editorial change: hash differs, nothing is stale
    v1e = gh.editorial(TB, old_def.replace("Per month:", "For each month:"))
    st = Counter(gh.status(s)[0] for s in stmts)
    assert v1e != v1 and st["stale"] == 0
    out["editorial"] = {"hash_changed": v1e != v1, "statements": len(stmts), "stale": st["stale"]}

    # 2 definition change (the real case GC-ACT-01 from the fixture)
    v2 = gh.change_definition(TB, case["new_definition"], "discovery-v2", changed_in="GC-ACT-01")
    assert gh.terms()[TB]["rev"] == 2 and gh.terms()[TB]["history"][0]["definition"].startswith("For each month")
    flagged = [s for s in stmts if gh.status(s)[0] == "stale"]
    flagged_firm = [s for s in stmts if gh.status(s, firm_only=True)[0] == "stale"]
    untouched = [s for s in stmts if gh.status(s)[0] == "current"]
    assert all(any(t["concept"] == TB for t in s["terms"]) for s in flagged)
    assert not any(any(t["concept"] == TB for t in s["terms"]) for s in untouched)
    # statements pinned to v1 still resolve to the OLD definition
    s0 = flagged[0]
    r_old = [r for r in gh.resolve(s0) if r["id"] == TB][0]
    assert r_old["rev"] == 1 and r_old["definition"] == old_def
    # a statement re-interpreted against the new glossary pins v2 and resolves to the NEW definition
    s_new = dict(s0, glossary_version={"version": "discovery-v2", "sha256": v2})
    r_new = [r for r in gh.resolve(s_new) if r["id"] == TB][0]
    assert r_new["rev"] == 2 and r_new["definition"] == case["new_definition"] and gh.status(s_new)[0] == "current"
    # a historical revision of the specification (all statements as pinned) renders with its original meaning
    historical = "\n".join(gh.render(s) for s in stmts)
    assert case["new_definition"] not in historical and old_def in historical
    out["definition_change"] = {
        "term": TB, "old_rev": 1, "new_rev": 2, "statements": len(stmts), "observations": len({s["obs_id"] for s in stmts}),
        "stale_statements": len(flagged), "stale_statements_firm_only": len(flagged_firm),
        "stale_observations": len({s["obs_id"] for s in flagged}),
        "current_statements": len(untouched),
        "pinned_statement_resolves_to": {"sid": s0["sid"], "rev": r_old["rev"], "definition": r_old["definition"]},
        "repinned_statement_resolves_to": {"rev": r_new["rev"], "definition": r_new["definition"]},
        "historical_rendering_contains_new_definition": case["new_definition"] in historical,
        "example_rendering": gh.render(s0)[:700]}

    # 3 rename: mechanical, nothing stale after following alias_of (R9.4)
    v3 = gh.rename("actual:envelope:ManualHold", "actual:envelope:ManualBuffer", "Manual buffer", "discovery-v3")
    still = [s for s in stmts if gh.status(s)[0] == "stale"]
    refs = sum(1 for s in stmts if any(t["concept"] == "actual:envelope:ManualHold" for t in s["terms"]))
    assert {s["sid"] for s in still} == {s["sid"] for s in flagged}
    out["rename"] = {"statements_referencing_renamed_term": refs, "additional_stale_statements": len(still) - len(flagged),
                     "old_id_kept_as_tombstone": gh.terms()["actual:envelope:ManualHold"].get("deprecated") is True}
    out["revisions"] = [{"hash": h[:12], "label": r["label"], "change": r["change"]} for h, r in gh.revs.items()]

    # pin spelling across the normalized sets
    sp = Counter()
    for p in sorted((CL / "normalized").glob("*/**/statements_C.jsonl")):
        for s in jl(p)[:1]:
            gv = s.get("glossary_version")
            sp["object {version, sha256}" if isinstance(gv, dict) else ("label@sha256:<sha>" if "@sha256:" in str(gv) else
               ("label:<sha>" if ":" in str(gv) else "bare sha"))] += 1
    out["pin_spellings_per_statement_file"] = dict(sp)
    out["term_rev_pinned_per_term_entry"] = {
        "discovery/A/actual": sum(1 for s in stmts for t in s["terms"] if "rev" in t),
        "discovery/A/temporal": sum(1 for s in jl(CL / "normalized/discovery/A/temporal/statements_C.jsonl") for t in s["terms"] if "rev" in t)}
    wjson(PARTS / "exp5a.json", out)
    print(json.dumps({k: v for k, v in out.items() if k != "definition_change"}, indent=1))
    print(json.dumps({k: v for k, v in out["definition_change"].items() if k != "example_rendering"}, indent=1))
    print(out["definition_change"]["example_rendering"])


if __name__ == "__main__":
    demo()
