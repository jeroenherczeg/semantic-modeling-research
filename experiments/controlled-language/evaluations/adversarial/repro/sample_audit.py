#!/usr/bin/env python3
"""Random-sample audit of team A's statements_C.jsonl (120 statements, seed in cases/sample_sids.json, drawn by
draw_sample.py). Every sampled statement was read by the adversary against its source observation (claim,
uncertainty, conflicts, observation-level epistemic/intent) and against the glossary definition of each mapped term.
The verdicts below are that manual judgment; this script only joins them with the data and writes
sample_inspection.jsonl, so that each verdict can be re-checked next to source and normalized text.

verdict 'defect'  = the statement text, read alone as a requirement, says something the observation does not
                    (or is unintelligible alone). 'flagged' = the normalizer itself recorded the issue in
                    assumptions/ambiguities (the conflict views do not carry those fields).
'debatable' rows are counted as ok in the strict rate and as defects in the lenient rate.
A separate column 'term_issue' records glossary-mapping problems; they are NOT part of the statement defect rate."""
import json
from pathlib import Path
ADV = Path(__file__).resolve().parents[1]; E = ADV.parents[1]; ROOT = E.parents[1]
obs = {json.loads(l)["id"]: json.loads(l) for l in open(ROOT / "observations/_combined/discovery.jsonl")}
S = json.load(open(ADV / "cases/sample_sids.json"))
# sid: (type, inherent(rules caused it), note)
DEFECT = {
 "PB-012.n4": ("lost-condition", False, "Source: 'if the record is unverified and ... . If sentTo is empty or differs from the email, the record stays unverified'. The statement drops 'IF the auth record is unverified': read alone it demands that an already verified record 'MUST stay unverified'. Sibling n1-n3 repeat the condition, n4/n5 do not (atomicity.md §6 violated)."),
 "IMM-014.n4": ("status-upgrade", True, "A test TITLE ('should remove offline assets') that the test's own assertion contradicts, and about which the observation says 'which of title or assertion expresses intent is unknown' (obs intent: unclear), becomes 'the System MUST remove offline assets' (explicit/intended). Mandated by ambiguity.md §3 ('a test title's will/should in a conflict -> MUST with source_voice') and §4 basis 'voice'. In the conflict views the voice/confidence fields are gone: the base contains both 'IS OBSERVED NOT TO remove' and 'MUST remove'."),
 "IMM-018.n5": ("invented-requirement", True, "Source: the doc phrase 'until the deletion date' 'could be read as a per-asset fixed date, which the code does not have'. Normalized: 'An asset in the trash MUST have a per-asset fixed deletion date.' No source states this obligation; the normalizer admits 'the statement is my wording of the reading the observation names'. Rule §4 'voice' (qualified reading -> inferred/intended) still yields MUST."),
 "IMM-019.n6": ("not-standalone", False, "'WHILE trash is disabled, the code IS OBSERVED TO use 0.' Use 0 of what, for what? Source: 'the code uses the admin-configurable trash.days (and 0 when trash is disabled)'. Unintelligible alone; the quantity (retention days) was lost in the split. Flagged only as UNIT."),
 "IMM-037.n2": ("negation-distortion", True, "Source: 'I found no transition out of status deleted other than row removal' (evidence that deleted is final). Normalized with the non-guarantee pattern, whose proposition must be positive: 'it is NOT GUARANTEED THAT a transition out of status \"deleted\" other than row removal exists'. The finding 'none exists' became 'one may exist'; a requirement 'a force-deleted asset can be restored' no longer collides with it. Forced by controlled-language.md §3/§6.9 + ambiguity.md §3 ('I found no X' -> non-guarantee)."),
 "TMP-001.n2": ("scope-widening+missing-exception", False, "Source scope is 'an Update that the Workflow (worker) rejects ... no Update Admitted/Received event is written on receipt'. Normalized for EVERY Update: 'WHEN the System receives an Update, the System MUST NOT write an \"Update Admitted/Received\" event', with no UNLESS although TMP-037 ('in the reset path an Update Admitted event IS written', recorded as qualifying TMP-001) is a known exception (atomicity.md §5: 'a general statement without UNLESS that has a known exception is an error'). Normalizer flagged SCOPE."),
 "TMP-008.n3": ("not-standalone", False, "'IF a worker message arrives for an Update in any other combination of message and state, the System MUST return InvalidArgument'. 'Any other' than what? The allowed combinations live in siblings n1/n2; alone the statement has no determinate condition."),
 "TMP-015.n6": ("lost-condition", False, "From the conflicts field: the functional test 'asserts the frontend caller does receive this ResourceExhausted error' (the error for Updates NOT YET ACCEPTED). Normalized: 'WHEN the Workflow closes by creating a new run, the frontend caller MUST receive the ResourceExhausted error' - for every Update. False for already accepted Updates (they get a failure outcome, same observation). Also test voice -> MUST, while base sibling n4 says 'MUST NOT return ErrWorkflowClosing to the API caller'."),
 "TMP-037.n3": ("not-standalone", False, "'... the converted Updates MUST be durable in state Admitted.' Converted from what into what? The conversion (accepted/completed Updates after the reset point -> UpdateAdmitted events) is in sibling n2 only."),
 "ACT-023.n5": ("status-upgrade", True, "Observation is inferred / intent UNCLEAR and reports a conflict between the two copy variants with docs saying only 'use the same budget as last month'. Because the uncertainty text says 'The group behaviour is tested', the statement becomes 'the System MUST overwrite ...' (explicit/intended, basis 'stated'). FORMAT.md §5 says 'normalizing never upgrades status'; ambiguity.md §4 ('the test shows' -> stated, 'up or down') permits it. Normalizer flagged STATUS."),
}
DEBATABLE = {
 "TMP-027.n4": ("modality-weakening", True, "Source: ordering relative to signals/other events 'is explicitly NOT preserved (messages always after events)'. Normalized: 'It is NOT GUARANTEED THAT the ordering ... is preserved' (definition: 'it may still hold'). A definite negative became a possibility; sibling n3 keeps the mechanism, so the loss is partial."),
 "IMM-012.n3": ("biconditional-weakened", True, "Source: 'only when count > 0 does it notify the user'. Normalized: 'MUST notify the user ONLY IF count > 0' with the rule that ONLY IF is necessity only; that notification DOES happen when count > 0 is no longer asserted. Normalizer flagged MODALITY. Same pattern in PB-031.n3, IMM-025.n1 of the sample (counted ok)."),
 "ACT-026.n2": ("vacuous-fragment", True, "'Computed cells ARE OBSERVED TO pass through a guard.' True but empty alone (which guard, checking what?); the content is in n3. Product of 'one modal per statement'."),
}
TERM = {
 "PB-016.n2": "one term, two referents: request parameter 'identityField' and setting 'configured identity fields' both -> pocketbase:auth:IdentityField (the statement compares the two). Flagged by mapper.",
 "PB-004.n3": "negation as alias: 'non-expired OTPs' -> pocketbase:otp:OTPExpired [alias]",
 "PB-012.n2": "negation as alias: 'unverified' -> pocketbase:auth:Verified [alias]",
 "PB-012.n4": "negation as alias: 'unverified' -> pocketbase:auth:Verified [alias]",
 "PB-013.n2": "negation as alias: 'unverified' -> Verified [alias]; 'without MFA' -> MFAEnabled [related]",
 "PB-025.n2": "negation as alias: 'MFA disabled' -> pocketbase:mfa:MFAEnabled [alias]",
 "IMM-016.n3": "the feature word 'trash' ('Disabling trash') -> setting immich:trash:TrashEnabled [alias]",
 "IMM-019.n6": "negation as alias: 'trash is disabled' -> immich:trash:TrashEnabled [alias]",
 "IMM-020.n8": "negation as alias: 'trash is disabled' -> immich:trash:TrashEnabled [alias]",
 "IMM-036.n4": "ok",
 "PB-031.n7": "'401' -> ambiguous Status401 whose candidate for this meaning is the ACTOR Guest (kind mismatch noted by mapper)",
 "ACT-005.n3": "'deficit' -> actual:envelope:ToBudget [subtype]: a negative To Budget is a value range of the quantity, mapped as a narrower concept",
}
rows = []
for repo, sids in S["sample"].items():
    st = {json.loads(l)["sid"]: json.loads(l) for l in open(E / "normalized/discovery/A" / repo / "statements_C.jsonl")}
    for sid in sids:
        s = st[sid]; o = obs[s["obs_id"]]
        if sid in DEFECT: v, (typ, inh, note), deb = "defect", DEFECT[sid], False
        elif sid in DEBATABLE: v, (typ, inh, note), deb = "ok", DEBATABLE[sid], True
        else: v, typ, inh, note, deb = "ok", "", None, "text agrees with the cited source spans; modality and status follow the observation", False
        flagged = bool(s.get("ambiguities") or s.get("assumptions"))
        rows.append(dict(sid=sid, repo=repo, verdict=v, type=typ, inherent=inh, debatable=deb, normalizer_flagged=flagged if (v == "defect" or deb) else None,
                         note=note, term_issue=TERM.get(sid) if TERM.get(sid) != "ok" else None,
                         text=s["text"], modality=s["modality"], status=f"{s['epistemic']}/{s['intent']}/{s.get('status_basis')}",
                         obs_status=f"{o['epistemic']}/{o['intent']}", source_spans=s["source_spans"]))
with open(ADV / "sample_inspection.jsonl", "w") as fh:
    for r in rows: fh.write(json.dumps(r, ensure_ascii=False) + "\n")
n = len(rows); d = [r for r in rows if r["verdict"] == "defect"]; deb = [r for r in rows if r["debatable"]]
import math
def wilson(k, n, z=1.96):
    p = k / n; den = 1 + z * z / n; c = (p + z * z / (2 * n)) / den; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return c - h, c + h
print(f"sample: {n} statements (30 per repo, seed {S['seed']})")
lo, hi = wilson(len(d), n)
print(f"statement defects (strict): {len(d)}/{n} = {len(d)/n:.1%}  (95% Wilson interval {lo:.1%}-{hi:.1%})")
lo, hi = wilson(len(d) + len(deb), n)
print(f"statement defects incl. debatable: {len(d)+len(deb)}/{n} = {(len(d)+len(deb))/n:.1%}  (95% Wilson interval {lo:.1%}-{hi:.1%})")
import collections
print("by repo:", dict(collections.Counter(r["repo"] for r in d)))
print("by type:", dict(collections.Counter(r["type"] for r in d)))
print(f"caused by the rules (intrinsic): {sum(1 for r in d if r['inherent'])}; normalizer error (fixable): {sum(1 for r in d if not r['inherent'])}")
print(f"defects the normalizer itself flagged in assumptions/ambiguities: {sum(1 for r in d if r['normalizer_flagged'])}/{len(d)} (those fields are not exported to the conflict views)")
t = [r for r in rows if r["term_issue"]]
print(f"statements with a term-mapping issue (separate count): {len(t)}/{n} = {len(t)/n:.1%}; of these negation-as-alias: {sum('negation' in r['term_issue'] for r in t)}")
for r in d: print(f"  DEFECT {r['sid']} [{r['type']}; {'intrinsic' if r['inherent'] else 'fixable'}] {r['text']}")
