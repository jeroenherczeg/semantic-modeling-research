"""SELF-TEST (questions written by the model's own author, who also knows the encoding - optimistic by construction).

Measures: hit@1/3/10 at observation level for answerable questions, and abstention on unanswerable ones.
Run:  .venv/bin/python models/structured/tests/selftest_retrieval.py
"""
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from adapter import Model  # noqa: E402

ANSWERABLE = [
    # actual
    ("How is a category's balance for a month calculated?", ["ACT-001"]),
    ("What happens to overspending in a category next month when rollover is off?", ["ACT-002", "ACT-003"]),
    ("Does a negative To Budget carry over into the next month?", ["ACT-005"]),
    ("If I hold money manually and auto hold is also on, which one applies?", ["ACT-006"]),
    ("Can the public API hold a negative amount for next month?", ["ACT-009"]),
    ("How many months ahead does the budget extend?", ["ACT-016"]),
    ("Can moving money between two categories make the source category negative?", ["ACT-019"]),
    ("How is the 3 month average budget computed and rounded?", ["ACT-025"]),
    ("What happens to the budgeted amounts when a category is deleted?", ["ACT-030", "ACT-031"]),
    ("Are hidden categories included in totals?", ["ACT-027", "ACT-028"]),
    # pocketbase
    ("How many wrong OTP codes can be tried before the user is blocked?", ["PB-009"]),
    ("Does requesting a one-time password reveal whether the email is registered?", ["PB-002"]),
    ("What is the maximum number of active one-time passwords per user?", ["PB-004"]),
    ("When does an OTP expire?", ["PB-008", "PB-006"]),
    ("Can the same authentication method be used for both MFA steps?", ["PB-023", "PB-024"]),
    ("What response do I get on login with a wrong password versus an unknown user?", ["PB-014", "PB-015"]),
    ("Who is allowed to impersonate another user?", ["PB-034"]),
    ("Does refreshing a token invalidate the old token?", ["PB-033", "PB-032"]),
    ("When is a new device login alert email sent?", ["PB-028"]),
    ("What happens to existing tokens when the password changes?", ["PB-029", "PB-013"]),
    # temporal
    ("Is a rejected update recorded in the workflow history?", ["TMP-001"]),
    ("What happens to updates that were admitted but not accepted when the server loses its in-memory state?", ["TMP-003", "TMP-013"]),
    ("What if two requests use the same update id?", ["TMP-005", "TMP-006"]),
    ("How many updates can be in flight at the same time?", ["TMP-023"]),
    ("What is the total limit of updates per workflow run?", ["TMP-025"]),
    ("What does the caller receive when the workflow completes while an update is still running?", ["TMP-014"]),
    ("How long does the server wait before returning an empty response to an update call?", ["TMP-011"]),
    ("What should the client do after a timeout when the update was only admitted?", ["TMP-012"]),
    ("In which order are updates delivered to the worker?", ["TMP-027", "TMP-040"]),
    ("What happens if the worker ignores an update it was sent?", ["TMP-021"]),
    # immich
    ("After how many days are trashed photos permanently deleted?", ["IMM-015", "IMM-017"]),
    ("Can a partner see my trashed assets?", ["IMM-028"]),
    ("Can I restore an asset after it was force deleted?", ["IMM-037", "IMM-007"]),
    ("What permission is needed to restore assets from the trash?", ["IMM-006"]),
    ("What happens if one of the ids in a bulk delete does not belong to me?", ["IMM-003"]),
    ("Is the original file removed from disk for offline library assets?", ["IMM-022", "IMM-034"]),
    ("What happens to a stack when its primary asset is deleted?", ["IMM-026", "IMM-027"]),
    ("Does deleting an asset reduce my storage quota usage?", ["IMM-024"]),
    ("What happens when the trash feature is disabled and I delete a photo?", ["IMM-020", "IMM-016"]),
    ("Can I upload a file again while the same file is in the trash?", ["IMM-030"]),
]
UNANSWERABLE = [
    "How do I configure SAML single sign-on?",
    "What is the maximum upload file size for videos?",
    "Which database versions are supported for migration?",
    "How are scheduled transactions imported from a bank?",
    "What is the retry backoff for failed activity tasks?",
    "How does face recognition clustering pick a thumbnail?",
    "What Kubernetes autoscaling threshold is recommended?",
    "How is the GraphQL schema versioned?",
]


def run(model):
    res = {"n": len(ANSWERABLE), "hit@1": 0, "hit@3": 0, "hit@10": 0, "abstained_wrongly": 0, "misses": []}
    for q, want in ANSWERABLE:
        hits = model.search(q, k=10)
        obs = [h.split(".")[0] for h in hits]
        if not hits:
            res["abstained_wrongly"] += 1
        for k in (1, 3, 10):
            if any(o in want for o in obs[:k]):
                res[f"hit@{k}"] += 1
        if not any(o in want for o in obs[:10]):
            res["misses"].append({"q": q, "want": want, "top3": hits[:3]})
    un = {"n": len(UNANSWERABLE), "abstained": 0, "answered": []}
    for q in UNANSWERABLE:
        hits = model.search(q, k=10)
        if hits:
            un["answered"].append({"q": q, "top1": hits[0]})
        else:
            un["abstained"] += 1
    return {"answerable": res, "unanswerable": un}


if __name__ == "__main__":
    work = tempfile.mkdtemp(prefix="b2-selftest-")
    try:
        m = Model(work)
        m.load(os.path.join(os.path.dirname(HERE), "data", "discovery.json"))
        full = run(m)
        m.quote_weight = 0.0
        bare = run(m)
        for name, r in (("with evidence quotes in the index (default)", full), ("structure only (quotes excluded)", bare)):
            a, u = r["answerable"], r["unanswerable"]
            print(f"{name}: hit@1 {a['hit@1']}/{a['n']}  hit@3 {a['hit@3']}/{a['n']}  hit@10 {a['hit@10']}/{a['n']}  "
                  f"wrongly abstained {a['abstained_wrongly']}/{a['n']}  |  unanswerable abstained {u['abstained']}/{u['n']}")
        print(json.dumps({"misses_default": full["answerable"]["misses"],
                          "answered_unanswerable_default": full["unanswerable"]["answered"]}, indent=1))
    finally:
        shutil.rmtree(work, ignore_errors=True)
