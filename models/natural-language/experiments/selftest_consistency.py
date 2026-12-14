"""SELF-TEST: seeded contradictions and merges written by the model's author. Run from the workspace root:
   .venv/bin/python models/natural-language/experiments/selftest_consistency.py
Reports what check() and merge() find, including the cases they are expected to miss."""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from adapter import Model

DATA = os.path.join(HERE, "..", "data", "discovery.jsonl")


def fresh():
    m = Model(tempfile.mkdtemp(), embeddings=False)
    m.load(DATA)
    return m


def new_unit(uid, text, repo="x"):
    return {"id": uid, "kind": "assertion", "text": text, "epistemic": "explicit", "intent": "intended",
            "evidence": [{"path": "seed", "lines": "1-1", "kind": "doc", "quote": "seed", "sha": "0" * 40}], "source": {"repo": repo}}


# (style, contradicted unit, seeded sentence added as a NEW, UNLINKED unit)
SEEDS = [
 ("number, minimal edit", "PB-009.a", "Brute-force guard on OTP verification: at most 3 auth-with-otp attempts per 180-second fixed window are allowed per (auth record, client IP)."),
 ("number, minimal edit", "IMM-015.a", "Default configuration is trash enabled with 14 days."),
 ("number, minimal edit", "PB-004.a", "Per-record OTP issuance cap: if the record already has 25 or more non-expired OTPs, request-otp does not create a new OTP and does not send an email."),
 ("number, reworded", "TMP-023.a", "The number of concurrent in-flight Updates is limited to 25 by default (history.maxInFlightUpdates)."),
 ("number, reworded", "ACT-016.a", "Budget months are created up to 24 months after the current month at minimum."),
 ("number, reworded", "PB-030.a", "A newly created auth collection issues auth tokens that are valid for one hour."),
 ("negation, minimal edit", "IMM-028.a", "A partner (user the library is shared with) can view the owner's trashed assets: GET /assets/:id for a partner's trashed asset returns 200."),
 ("negation, minimal edit", "PB-020.a", "Logging in while already authenticated is not allowed: auth-with-password with a valid Authorization token of a different record/collection fails."),
 ("negation, minimal edit", "TMP-019.a", "In-flight Updates block a Workflow from completing: a workflow completion command does not succeed while Updates are admitted or accepted."),
 ("paraphrase", "PB-002.a", "If the submitted email is not registered, request-otp responds with 404 so the client can tell the user that the account does not exist."),
 ("paraphrase", "IMM-004.a", "Album editors are permitted to move other members' photos to the trash."),
 ("paraphrase", "ACT-002.a", "A deficit always remains in its category as a negative balance the following month, whether or not rollover is switched on."),
 ("paraphrase", "TMP-001.a", "Each time a worker turns down an Update, the server appends an Update Rejected event to the history."),
 ("paraphrase", "PB-023.a", "The second MFA step may be completed with the same authentication method that was used for the first step."),
 ("paraphrase", "ACT-026.a", "Averages are stored with two decimal places."),
]
CONTROLS = [  # true, non-contradicting additions: any warning here is a false positive
 "OTP codes are compared in constant time.",
 "The trash page lists assets ordered by deletion date.",
 "Update IDs are case-sensitive strings.",
 "The budget table shows one column per month.",
 "Superusers can list all auth collections in the dashboard.",
 "At most 5 origins are shown on the security page of the dashboard.",
]

report = {"seeded_add": [], "controls": [], "merges": []}
m = fresh()
base = {(tuple(sorted(f["units"])), f["kind"]) for f in m.check()}
print("baseline findings:", len(base))
found_n = 0
for i, (style, target, text) in enumerate(SEEDS):
    m.branch(f"seed{i}"); m.checkout(f"seed{i}")
    uid = m.apply({"op": "add", "unit": new_unit(f"SEED-{i}", text)})[0]
    new = [f for f in m.check() if (tuple(sorted(f["units"])), f["kind"]) not in base and f["severity"] in ("warning", "review", "error")]
    hit = any(target in f["units"] and uid in f["units"] for f in new)
    found_n += hit
    report["seeded_add"].append({"style": style, "contradicts": target, "detected": hit, "other_findings": [f["units"] for f in new if not (target in f["units"] and uid in f["units"])]})
    print(f"  {'FOUND ' if hit else 'missed'} [{style}] vs {target}: {text[:70]}")
    m.checkout("main")
print(f"seeded contradictions (new unlinked unit) detected: {found_n}/{len(SEEDS)}")
by = {}
for r in report["seeded_add"]:
    k = r["style"].split(",")[0]
    by.setdefault(k, [0, 0]); by[k][1] += 1; by[k][0] += r["detected"]
report["seeded_add_summary"] = {k: f"{a}/{b}" for k, (a, b) in by.items()}
print(report["seeded_add_summary"])
fp = 0
for i, text in enumerate(CONTROLS):
    m.branch(f"ctl{i}"); m.checkout(f"ctl{i}")
    m.apply({"op": "add", "unit": new_unit(f"CTL-{i}", text)})
    new = [f for f in m.check() if (tuple(sorted(f["units"])), f["kind"]) not in base and f["severity"] in ("warning", "review", "error")]
    fp += bool(new)
    report["controls"].append({"text": text, "findings": [[f["units"], f["reason"][:120]] for f in new]})
    m.checkout("main")
print(f"benign additions flagged: {fp}/{len(CONTROLS)}")

# seeded modification of an existing unit: does check() point at the units that now disagree?
m = fresh()
m.branch("mod"); m.checkout("mod")
m.apply({"op": "modify", "id": "PB-004.a", "set": {"text": m.get("PB-004.a")["text"].replace("10 or more", "5 or more").replace("> 9", "> 4")}})
new = [f for f in m.check() if (tuple(sorted(f["units"])), f["kind"]) not in base]
report["seeded_modify_PB-004"] = sorted({u for f in new for u in f["units"]} - {"PB-004.a"})
print("modify PB-004 cap 10->5: check() asks for review of", report["seeded_modify_PB-004"])


def merge_case(name, expect, a_ops, b_ops):
    m = fresh()
    m.branch("a"); m.branch("b")
    m.checkout("a"); [m.apply(o) for o in a_ops(m)]; m.commit("a")
    m.checkout("b"); [m.apply(o) for o in b_ops(m)]; m.commit("b")
    r1 = m.merge("a", "main")
    r2 = m.merge("b", "main")
    got = "conflict" if r2["conflicts"] else "clean"
    kinds = sorted({c["kind"] for c in r2["conflicts"]})
    ok = got == expect
    report["merges"].append({"case": name, "expected": expect, "got": got, "kinds": kinds, "as_expected": ok,
                             "warnings": sorted({w["kind"] for w in r2.get("warnings", [])})})
    print(f"  {'ok  ' if ok else 'DIFF'} {name}: expected {expect}, got {got} {kinds} warnings={report['merges'][-1]['warnings']}")


def mod(uid, old, new):
    return lambda m: [{"op": "modify", "id": uid, "set": {"text": m.get(uid)["text"].replace(old, new)}}]


print("merge cases (branch a merged first, then b):")
merge_case("unrelated units (IMM-026 / PB-030)", "clean", mod("IMM-026.a", "fewer than 2", "fewer than 3"), mod("PB-030.a", "432000", "86400"))
merge_case("same unit, different sentences", "clean", mod("PB-009.a", "at most 5", "at most 6"), mod("PB-009.a", "including successful ones", "including the successful ones"))
merge_case("same unit, same sentence", "conflict", mod("PB-009.a", "at most 5", "at most 6"), mod("PB-009.a", "at most 5", "at most 3"))
merge_case("linked units, really incompatible (PB-004 cap 10->5 / PB-003 'fewer than 10'->'fewer than 20')", "conflict",
           mod("PB-004.a", "10 or more", "5 or more"), mod("PB-003.a", "fewer than 10", "fewer than 20"))
merge_case("linked units, harmless rewording on both (FALSE POSITIVE expected by design)", "clean",
           mod("PB-004.a", "logs a warning", "writes a warning to the log"), mod("PB-003.a", "in the background", "asynchronously"))
merge_case("caveat edited while its assertion changed", "conflict", mod("ACT-008.a", "strictly positive", "non-negative"),
           mod("ACT-008.u", "No test", "Still no test"))
merge_case("scenario added for an assertion the other side rewrote", "conflict", mod("IMM-012.a", "count > 0", "count > 1"),
           lambda m: [{"op": "add", "unit": {"kind": "scenario", "obs": ["IMM-012"], "title": "empty", "text": "Given one trashed asset\nWhen POST /trash/empty is called\nThen the AssetEmptyTrash job is queued",
                                            "links": [{"rel": "verifies", "to": "IMM-012.a"}]}}])
merge_case("unit removed while a dependent unit was changed", "conflict", lambda m: [{"op": "remove", "id": "PB-008.a", "cascade": True}],
           mod("PB-004.a", "10 or more", "12 or more"))
merge_case("unlinked new units, number contradiction with shared wording", "conflict",
           lambda m: [{"op": "add", "unit": new_unit("N-1", "The upload size limit for a single asset is 100 megabytes by default.")}],
           lambda m: [{"op": "add", "unit": new_unit("N-2", "By default the upload size limit for a single asset is 250 megabytes.")}])
merge_case("unlinked units, contradiction by paraphrase (ACT-026 integers / ACT-025 two decimals) (MISS expected)", "conflict",
           mod("ACT-026.a", "All budget arithmetic is done on integers", "Every budget computation is carried out on whole numbers"),
           mod("ACT-025.a", "The mean is rounded to an integer with Math.round", "The mean is kept with two decimal places"))
merge_case("unlinked units, contradiction by paraphrase (IMM-028 partner / new unit) (MISS expected)", "conflict",
           mod("IMM-028.a", "cannot view", "can never view"),
           lambda m: [{"op": "add", "unit": new_unit("N-3", "People you share your library with see everything in your trash.")}])
report["merge_summary"] = f"{sum(r['as_expected'] for r in report['merges'])}/{len(report['merges'])} as expected"
print(report["merge_summary"])
json.dump(report, open(os.path.join(HERE, "results_consistency.json"), "w"), indent=1)
