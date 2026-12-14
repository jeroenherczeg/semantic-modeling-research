#!/usr/bin/env python3
"""Replay the two REAL evolutions (and the real bug-fix case) through vstore (researcher D1).

main at `before`  ->  branch applying the change as change sets  ->  verified merge  ->  must equal `after`.
The store treats every observation as an opaque body. The only representation-specific inputs are
  * the identity (the E-ids, i.e. the researcher's ground truth in expected_diff.json),
  * `detail.depends_on` passed as refs,
  * the projector that declares claim/epistemic/intent "semantic" and the evidence citations "non-semantic".
Verification evidence is SIMULATED: no upstream code was executed.
Run from the workspace root: .venv/bin/python experiments/versioning/replay.py
"""
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from vstore import Store, VerificationRequired  # noqa: E402

EVOL = HERE / "evolution"


def projector(body):
    return {k: body.get(k) for k in ("claim", "epistemic", "intent")}


def read_jsonl(p):
    return [json.loads(l) for l in Path(p).read_text().splitlines() if l.strip()]


def refs_of(o):
    return tuple(o.get("detail", {}).get("depends_on", []))


def quotes(o):
    return sorted((e["path"], e["quote"]) for e in o["evidence"])


def replay(repo):
    d = EVOL / repo
    change = json.loads((d / "change.json").read_text())
    exp = json.loads((d / "expected_diff.json").read_text())
    before = {o["id"]: o for o in read_jsonl(d / "before.jsonl")}
    after = {o["id"]: o for o in read_jsonl(d / "after.jsonl")}
    b_sha, a_sha = change["before_sha"], change["after_sha"]

    s = Store(projector=projector)
    root = s.init("main", {i: (o, refs_of(o)) for i, o in before.items()},
                  message=f"accepted specification of {repo} area as observed at {b_sha[:10]}",
                  git=[{"repo": repo, "sha": b_sha, "role": "observed-at"}], author="D1")
    br = "change/" + (change["upstream_reference"].get("pr") or a_sha[:10])
    s.branch(br, "main")
    head = s.entries("main")

    functional, repin = [], []
    for i, o in after.items():
        if i not in before:
            functional.append({"op": "add", "sid": i, "body": o, "refs": list(refs_of(o))})
        elif o["claim"] != before[i]["claim"]:
            functional.append({"op": "modify", "sid": i, "body": o, "refs": list(refs_of(o)), "expect": head[i]["v"]})
        else:
            repin.append({"op": "modify", "sid": i, "body": o, "refs": list(refs_of(o)), "expect": head[i]["v"]})
    for i in before:
        if i not in after:
            functional.append({"op": "remove", "sid": i, "expect": head[i]["v"]})
    link = {"repo": repo, "sha": a_sha, "role": "implements", "ref": change["upstream_reference"]}
    cs1 = s.changeset(change["upstream_reference"]["title"], functional, rationale=change["description"], links=[link])
    cs2 = s.changeset(f"re-pin evidence of unchanged statements to {a_sha[:10]}", repin,
                      rationale="no functional change; citations follow the code", links=[link])
    r1 = s.apply(br, cs1, author="D1")
    r2 = s.apply(br, cs2, author="D1")

    refused = False
    try:
        s.merge("main", br)
    except VerificationRequired:
        refused = True
    merged = s.merge("main", br, author="D1",
                     verification={"system": "external verifier - SIMULATED, no code executed", "result": "pass",
                                   "git": [{"repo": repo, "sha": a_sha, "role": "verified-implementation"}]})

    dd = s.diff(root, merged)
    nonsem = dd["modified_nonsemantic"]
    repinned_only = [i for i in nonsem if quotes(before[i]) == quotes(after[i])]
    evidence_text_changed = [i for i in nonsem if i not in repinned_only]
    ids = lambda key: sorted(x["id"] for x in exp[key])
    with tempfile.TemporaryDirectory() as tmp:
        s.save(Path(tmp) / "store.json")
        s2 = Store.load(Path(tmp) / "store.json", projector=projector)
        reload_ok = (s2.checkout(root) == before and s2.checkout("main") == after and not s2.verify())

    checks = {
        "merge into main refused without verification": refused,
        "checkout(main) == after.jsonl (exact)": s.checkout("main") == after,
        "checkout(root revision) == before.jsonl (exact, after the merge)": s.checkout(root) == before,
        "checkout(branch rev 1) has functional change but old citations": all(
            s.checkout(r1)[i]["sha"] == b_sha for i in (x["sid"] for x in repin)),
        "object store integrity (re-hash)": s.verify() == [],
        "save/load reproduces both revisions": reload_ok,
        "diff.added == expected added": dd["added"] == ids("added"),
        "diff.removed == expected removed": sorted(dd["removed"] + dd["superseded"]) == ids("removed"),
        "diff.modified_semantic == expected modified": dd["modified_semantic"] == ids("modified"),
        "diff.modified_nonsemantic == expected unchanged + textual-only": sorted(nonsem) == sorted(
            ids("unchanged") + ids("textually_different_functionally_unchanged")),
        "git sha of `after` resolves to the merge revision": any(
            x["id"] == merged for x in s.revisions_for_git(a_sha)),
    }
    return {
        "repo": repo, "before_sha": b_sha, "after_sha": a_sha,
        "revisions": {"root": root, "branch_functional": r1, "branch_repin": r2, "merge": merged},
        "changesets": {"functional": {"id": cs1, "ops": len(functional)}, "repin": {"id": cs2, "ops": len(repin)}},
        "objects": len(s.objects),
        "diff_root_to_merge": {k: v for k, v in dd.items() if k != "unchanged"},
        "nonsemantic_split": {"citations_repinned_only": repinned_only,
                              "evidence_text_changed": evidence_text_changed,
                              "expected_textual_only": ids("textually_different_functionally_unchanged")},
        "attention_at_merge": s.get(merged)["meta"]["attention"],
        "history_example": {sid: [(e["event"], e["rev"][:10]) for e in s.history(sid, "main")]
                            for sid in (dd["modified_semantic"][:1] + dd["added"][:1])},
        "checks": checks,
        "ok": all(checks.values()),
    }


def replay_bugfix():
    """Real pocketbase regression + fix: recorded as attestations, never as a specification revision."""
    bug = json.loads((EVOL / "pocketbase" / "bugfix.json").read_text())
    sh = bug["shas"]
    s = Store(projector=projector)
    body = {"claim": bug["specified_statement"], "epistemic": "explicit", "intent": "intended",
            "corresponds_to": bug["affected_discovery_observation"]}
    root = s.init("main", {"PB-025": body}, git=[{"repo": "pocketbase", "sha": sh["good"], "role": "observed-at"}])
    v = "D1 static reading - SIMULATED verifier, no code executed"
    a0 = s.attest("main", ["PB-025"], "pass", [{"repo": "pocketbase", "sha": sh["good"], "role": "verified-implementation"}], v)
    a1 = s.attest("main", ["PB-025"], "fail", [{"repo": "pocketbase", "sha": sh["regressed"], "role": "verified-implementation"}], v,
                  note="implementation regression")
    a2 = s.attest("main", ["PB-025"], "pass", [{"repo": "pocketbase", "sha": sh["fix"], "role": "verified-implementation"}], v,
                  note=bug["upstream_reference"]["title"])
    checks = {
        "main head unchanged by regression and fix": s.refs["main"] == root,
        "statement body unchanged": s.checkout("main")["PB-025"] == body,
        "three attestations on the same statement version": len({json.dumps(a["statements"]) for a in s.attestations("PB-025")}) == 1
                                                              and len(s.attestations("PB-025")) == 3,
        "fix sha resolves to an attestation, not a revision": [x["kind"] for x in s.revisions_for_git(sh["fix"])] == ["attestation"],
        "conformance timeline is pass, fail, pass": [a["result"] for a in s.attestations("PB-025")] == ["pass", "fail", "pass"],
    }
    return {"case": "pocketbase restored mfa ErrNoRows check", "shas": sh, "attestations": [a0, a1, a2],
            "spec_revisions_created": 0, "checks": checks, "ok": all(checks.values())}


def main():
    out = {"note": "real evolutions replayed through vstore; verification evidence is simulated",
           "replays": [replay("actual"), replay("pocketbase")], "bugfix": replay_bugfix()}
    res = HERE / "results"
    res.mkdir(exist_ok=True)
    (res / "replay.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    for r in out["replays"]:
        dd = r["diff_root_to_merge"]
        print(f"{r['repo']}: ok={r['ok']} added={len(dd['added'])} modified_semantic={len(dd['modified_semantic'])} "
              f"removed={len(dd['removed'])} nonsemantic={len(dd['modified_nonsemantic'])} "
              f"(re-pinned only {len(r['nonsemantic_split']['citations_repinned_only'])}, evidence text changed "
              f"{len(r['nonsemantic_split']['evidence_text_changed'])}) attention={len(r['attention_at_merge'])}")
        for k, v in r["checks"].items():
            print(f"   {'PASS' if v else 'FAIL'}  {k}")
        print("   attention (unchanged statement -> changed dependency):",
              sorted({tuple(a["sids"]) for a in r["attention_at_merge"]}))
        print("   evidence text changed:", r["nonsemantic_split"]["evidence_text_changed"],
              "| expected textual-only:", r["nonsemantic_split"]["expected_textual_only"])
    b = out["bugfix"]
    print(f"bugfix ({b['case']}): ok={b['ok']} spec revisions created={b['spec_revisions_created']}")
    for k, v in b["checks"].items():
        print(f"   {'PASS' if v else 'FAIL'}  {k}")
    sys.exit(0 if all(r["ok"] for r in out["replays"]) and b["ok"] else 1)


if __name__ == "__main__":
    main()
