#!/usr/bin/env python3
"""Self-test of the code path for variants B/C/D on a tiny synthetic view (no LLM call, nothing from the
benchmark). Builds a throw-away view D in a temp dir, runs typed / term / lex and prints the judge prompt."""
import json
import os
import sys
import tempfile

import detect as D

base = [
 {"uid": "DM-001.1", "obs_id": "DM-001", "repo": "demo", "text": "The otp length is at least 4 digits.",
  "terms": ["otp", "otp-length"],
  "typed": [{"kind": "quantity", "subject": "otp", "attr": "length", "op": "ge", "value": 4, "unit": "digits"}]},
 {"uid": "DM-001.2", "obs_id": "DM-001", "repo": "demo", "text": "The otp lifetime defaults to 3 minutes.",
  "terms": ["otp", "otp-lifetime"],
  "typed": [{"kind": "quantity", "subject": "otp", "attr": "lifetime", "op": "eq", "value": 3, "unit": "min",
             "modality": "default"}]},
 {"uid": "DM-002.1", "obs_id": "DM-002", "repo": "demo", "text": "When an asset is trashed, a restore moves it to active.",
  "terms": ["asset", "restore"],
  "typed": [{"kind": "transition", "entity": "asset", "from": "trashed", "event": "restore", "to": "active"}]},
 {"uid": "DM-003.1", "obs_id": "DM-003", "repo": "demo", "text": "A hold requires the to-budget amount to be greater than 0.",
  "terms": ["hold", "to-budget"],
  "typed": [{"kind": "precondition", "action": "hold",
             "requires": [{"subject": "to-budget", "attr": "amount", "op": "gt", "value": 0}]}]},
]
changes = [
 # value mismatch through unit conversion: default 180 s is fine, 240 s is not
 {"case_id": "T1", "branch": "a", "op": "add", "obs_id": "DM-N1", "units": [
     {"uid": "DM-N1.1'", "text": "The otp lifetime defaults to 240 seconds.", "terms": ["otp", "otp-lifetime"],
      "typed": [{"kind": "quantity", "subject": "otp", "attr": "lifetime", "op": "eq", "value": 240, "unit": "s",
                 "modality": "default"}]}]},
 {"case_id": "T2", "branch": "a", "op": "add", "obs_id": "DM-N2", "units": [
     {"uid": "DM-N2.1'", "text": "The otp lifetime defaults to 180 seconds.", "terms": ["otp", "otp-lifetime"],
      "typed": [{"kind": "quantity", "subject": "otp", "attr": "lifetime", "op": "eq", "value": 180, "unit": "s",
                 "modality": "default"}]}]},
 # bound violated
 {"case_id": "T3", "branch": "a", "op": "add", "obs_id": "DM-N3", "units": [
     {"uid": "DM-N3.1'", "text": "The otp length is at most 3 digits.", "terms": ["otp", "otp-length"],
      "typed": [{"kind": "quantity", "subject": "otp", "attr": "length", "op": "le", "value": 3, "unit": "digits"}]}]},
 # transition: two branches, same uid reused, different target states
 {"case_id": "T4", "branch": "a", "op": "modify", "obs_id": "DM-002", "units": [
     {"uid": "DM-002.1'", "text": "When an asset is trashed, a restore moves it to archived.", "terms": ["asset", "restore"],
      "typed": [{"kind": "transition", "entity": "asset", "from": "trashed", "event": "restore", "to": "archived"}]}]},
 {"case_id": "T4", "branch": "b", "op": "modify", "obs_id": "DM-002", "units": [
     {"uid": "DM-002.1'", "text": "When an asset is trashed, a restore moves it to hidden.", "terms": ["asset", "restore"],
      "typed": [{"kind": "transition", "entity": "asset", "from": "trashed", "event": "restore", "to": "hidden"}]}]},
 # a conditional exception to a general rule: contexts only overlap -> weak finding, verdict stays compatible
 {"case_id": "T7", "branch": "a", "op": "add", "obs_id": "DM-N4", "units": [
     {"uid": "DM-N4.1'", "text": "A restore of a trashed asset is forbidden for guests.", "terms": ["asset", "restore"],
      "typed": [{"kind": "transition", "entity": "asset", "from": "trashed", "event": "restore", "allowed": False,
                 "when": [{"subject": "actor", "attr": "role", "op": "eq", "value": "guest"}]}]}]},
 # precondition vs an outcome in an excluded situation
 {"case_id": "T5", "branch": "a", "op": "add", "obs_id": "DM-N5", "units": [
     {"uid": "DM-N5.1'", "text": "When the to-budget amount is below 0, a hold still increases the held amount.",
      "terms": ["hold", "to-budget"],
      "typed": [{"kind": "postcondition", "action": "hold",
                 "when": [{"subject": "to-budget", "attr": "amount", "op": "lt", "value": 0}],
                 "ensures": [{"subject": "hold", "attr": "changed", "op": "eq", "value": True}]}]}]},
 # removal + multi-unit modify
 {"case_id": "T6", "branch": "a", "op": "remove", "obs_id": "DM-003", "units": [{"uid": "DM-003'", "text": ""}]},
 {"case_id": "T6", "branch": "b", "op": "modify", "obs_id": "DM-001", "units": [
     {"uid": "DM-001.1'", "text": "The otp length is at least 6 digits.", "terms": ["otp", "otp-length"],
      "typed": [{"kind": "quantity", "subject": "otp", "attr": "length", "op": "ge", "value": 6, "unit": "digits"}]},
     {"uid": "DM-001.2'", "text": "The otp lifetime defaults to 3 minutes.", "terms": ["otp", "otp-lifetime"],
      "typed": [{"kind": "quantity", "subject": "otp", "attr": "lifetime", "op": "eq", "value": 3, "unit": "min",
                 "modality": "default"}]}]},
]
expect = {"T1": "conflict", "T2": "compatible", "T3": "conflict", "T4": "conflict", "T5": "conflict",
          "T6": "compatible", "T7": "compatible"}

tmp = tempfile.mkdtemp()
os.makedirs(os.path.join(tmp, "D"))
with open(os.path.join(tmp, "D", "base_demo.jsonl"), "w") as fh:
    fh.writelines(json.dumps(u) + "\n" for u in base)
with open(os.path.join(tmp, "D", "changes.jsonl"), "w") as fh:
    fh.writelines(json.dumps(c) + "\n" for c in changes)
json.dump({"otp": "A one-time password sent to a user.", "otp-length": "Number of digits of an otp.",
           "otp-lifetime": "Time an otp stays valid.", "asset": "A stored photo or video.",
           "restore": "Taking an asset out of the trash.", "hold": "Reserving money for next month.",
           "to-budget": "Money not yet assigned to a category."}, open(os.path.join(tmp, "D", "defs_demo.json"), "w"))
view = D.View("D", tmp)
view.cases = {c: {"case_id": c, "repo": "demo", "shape": "two-branch" if c in ("T4", "T6") else "addition"}
              for c in expect}
params = D.load_params()
fail = 0
for cid, want in expect.items():
    r = D.run_case(view, cid, "typed", 1, params)
    ok = r["verdict"] == want
    fail += not ok
    print(cid, "typed:", r["verdict"], "(expected", want + ")", "OK" if ok else "FAIL",
          [(f["units"], f["kind"]) for f in r["findings"]], "weak:", len(r.get("weak_findings", [])))
    for m in ("term", "lex", "retrieval-only"):
        rr = D.run_case(view, cid, m, 1, params)
        print("    ", m, rr["verdict"], [(f["units"], f["kind"]) for f in rr["findings"]])
if "--prompt" in sys.argv:
    case = D.Case(view, "T6")
    print(D.build_prompt(case, D.retrieve(case, params)["shown"], view))
# verification rules
case = D.Case(view, "T4")
ok, bad = D.verify_findings(case, {"CHG-1", "CHG-2", "DM-001.1"}, [
    {"units": ["CHG-1", "CHG-2"], "kind": "transition-mismatch", "explanation": "x",
     "quotes": {"CHG-1": "moves it to archived", "CHG-2": "moves it to hidden"}},
    {"units": ["CHG-1", "DM-002.1"], "quotes": {"CHG-1": "moves it", "DM-002.1": "moves it"}},      # not shown
    {"units": ["CHG-1", "CHG-2"], "quotes": {"CHG-1": "moves it to Archived", "CHG-2": "moves it"}},  # inexact
    {"units": ["DM-001.1", "CHG-1"], "quotes": {"CHG-1": "moves it"}},                             # missing quote
    {"units": ["CHG-1"], "quotes": {"CHG-1": "moves it"}}])                                        # one unit
assert len(ok) == 1 and [b["reason"] for b in bad] == ["unit-not-shown", "quote-not-exact", "missing-quote",
                                                        "fewer-than-two-units"], (ok, bad)
print("verification rules OK;", "typed self-test", "FAILED" if fail else "passed")
sys.exit(1 if fail else 0)
