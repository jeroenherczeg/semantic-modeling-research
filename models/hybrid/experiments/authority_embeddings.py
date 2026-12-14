"""Experiment (d): can an embedding alone carry an exact rule (numbers, operators, modality)?
Also: seeded-contradiction detection by check() and the versioning cost of the derived embedding index."""
import json, re, time, shutil
from collections import defaultdict
import numpy as np
from common import fresh_model, save
from adapter import numbers_in, negations_in, NEAR_DUP_COS

NUM = re.compile(r"(?<![A-Za-z_\-])\d+(?:\.\d+)?")
OPS = [(" at most ", " at least "), (" at least ", " at most "), (">=", ">"), ("<=", "<"), (" before ", " after "),
       (" more than ", " fewer than "), (" fewer than ", " more than "), (" greater than ", " less than ")]
MOD = [(" must not ", " must "), (" cannot ", " can "), (" does not ", " does "), (" is not ", " is "), (" never ", " always "),
       (" only if ", " even if "), (" must ", " may "), (" are not ", " are "), (" no ", " a "), (" not ", " ")]

PARAPHRASED = [  # (target unit, contradicting claim in different words) - written by the model author
 ("PB-009.1", "The OTP verification guard permits up to 10 auth-with-otp tries in each 60-second window per auth record and client IP before answering 429."),
 ("PB-006.2", "New auth collections start with OTP turned off, a 300 s duration and a code length of 6."),
 ("TMP-023.1", "A new Update is turned away with ResourceExhausted once the Registry already holds history.maxInFlightUpdates Updates; the per-namespace default is 50 and 0 turns the limit off."),
 ("IMM-015.2", "Out of the box the trash is enabled and keeps assets for 7 days."),
 ("ACT-016.1", "Budget months are available from 6 months before the month of the earliest transaction up to a minimum of 24 months past the current month."),
 ("PB-028.3", "No more than 10 origins are stored for each record; the oldest one is dropped when a new one arrives."),
 ("TMP-019.1", "In-flight Updates block a Workflow from completing: a completion command fails while Updates are admitted or accepted."),
 ("IMM-028.1", "A partner can view the owner's trashed assets: GET /assets/:id for a partner's trashed asset returns 200."),
 ("PB-031.1", "A missing, malformed, expired or wrongly-signed Authorization token always produces a 401 error by itself."),
 ("ACT-018.1", "Moving money from To Budget into a category may make To Budget negative; the amount is not clamped."),
 ("IMM-003.2", "Bulk delete supports partial success: ids the caller owns are trashed and the others are reported as errors."),
 ("PB-026.1", "Enabling MFA requires at least 3 auth methods to be enabled on the collection; the MFA duration defaults to 300 seconds."),
]

def perturb_number(text):
    m = NUM.search(text)
    if not m: return None
    v = m.group(0)
    new = str(int(v) + 1) if v.isdigit() else str(round(float(v) + 0.1, 3))
    return text[:m.start()] + new + text[m.end():], f"{v}->{new}"

def perturb_number_x10(text):
    m = NUM.search(text)
    if not m or not m.group(0).isdigit() or int(m.group(0)) == 0: return None
    v = m.group(0)
    return text[:m.start()] + str(int(v) * 10) + text[m.end():], f"{v}->{int(v) * 10}"

def swap(text, table):
    for a, b in table:
        if a in text:
            return text.replace(a, b, 1), f"{a.strip()}->{b.strip() or '(deleted)'}"
    return None

def main():
    m, d = fresh_model("auth")
    ix = m._index()
    em = ix.emb()
    sims = em @ em.T
    np.fill_diagonal(sims, -1)
    nn_other = sims.max(axis=1)           # similarity to the nearest DIFFERENT stored statement
    kinds = {"number +1": perturb_number, "number x10": perturb_number_x10,
             "comparison operator": lambda t: swap(t, OPS), "modality / negation": lambda t: swap(t, MOD)}
    res, examples = {}, {}
    for name, fn in kinds.items():
        idx, texts, notes = [], [], []
        for n, s in enumerate(ix.stmts):
            r = fn(" " + s["text"] + " ")
            if r:
                idx.append(n); texts.append(r[0].strip()); notes.append(r[1])
        pv = m._embed(texts)                # document-side encoding, same as stored statements
        cos = np.array([float(pv[i] @ em[n]) for i, n in enumerate(idx)])
        # does the perturbed (wrong) rule still retrieve the original as its nearest neighbour?
        top1 = np.array([int(np.argmax(em @ pv[i]) == n) for i, n in enumerate(idx)])
        res[name] = {"n": len(idx), "cosine_to_original_mean": round(float(cos.mean()), 4), "cosine_min": round(float(cos.min()), 4),
                     "share_cosine_ge_0.95": round(float((cos >= 0.95).mean()), 3),
                     "share_closer_to_original_than_any_other_statement_is": round(float((cos > nn_other[idx]).mean()), 3),
                     "share_where_wrong_rule_retrieves_original_top1": round(float(top1.mean()), 3)}
        j = int(np.argmax(cos))
        examples[name] = {"unit": ix.ids[idx[j]], "change": notes[j], "cosine": round(float(cos[j]), 4)}
    res["reference: nearest different statement in the dataset"] = {"n": len(ix.ids), "cosine_mean": round(float(nn_other.mean()), 4), "cosine_max": round(float(nn_other.max()), 4)}
    # ---- storage / precision loss
    f16 = em.astype(np.float16).astype(np.float32)
    quant = {"float32_bytes": int(em.nbytes), "float16_bytes": int(em.nbytes // 2),
             "top1_neighbour_unchanged_under_float16": round(float((np.argmax(f16 @ f16.T - 2 * np.eye(len(f16)), 1) == np.argmax(sims, 1)).mean()), 3)}
    # ---- near-duplicate threshold: false positives on the untouched dataset
    base_fp = {}
    s2 = em @ em.T
    iu = np.triu_indices(len(em), 1)
    for th in (0.80, 0.85, 0.90, 0.93, 0.95):
        pairs = [(a, b) for a, b in zip(*iu) if s2[a, b] >= th]
        div = [(ix.ids[a], ix.ids[b]) for a, b in pairs
               if numbers_in(ix.stmts[a]["text"]) != numbers_in(ix.stmts[b]["text"]) or negations_in(ix.stmts[a]["text"]) != negations_in(ix.stmts[b]["text"]) or ix.stmts[a]["modality"] != ix.stmts[b]["modality"]]
        base_fp[str(th)] = {"pairs_at_or_above": len(pairs), "would_be_flagged": len(div), "examples": div[:3]}
    # alternative rule considered: lower threshold but only inside pairs that define/limit the same entity
    defd = [{a["entity"] for a in st["about"] if a["role"] in ("defines", "limits")} for st in ix.stmts]
    alt = {}
    for th in (0.75, 0.80, 0.85):
        cnt = sum(1 for a, b in zip(*iu) if s2[a, b] >= th and defd[a] & defd[b] and ix.stmts[a]["obs"] != ix.stmts[b]["obs"]
                  and numbers_in(ix.stmts[a]["text"]) != numbers_in(ix.stmts[b]["text"]))
        alt[str(th)] = cnt
    base_fp["alternative_same_defined_entity_and_numbers_differ"] = alt
    # ---- seeded contradictions, encoded text-only (no facts): does check() notice?
    def seeded(pairs, tag):
        mm, dd = fresh_model("seed")
        before = {tuple(f["units"]) for f in mm.check() if f["kind"] == "near-duplicate-divergence"}
        ids = []
        for i, (unit, text) in enumerate(pairs):
            src = mm.get(unit)
            out = mm.apply({"op": "add", "data": {"obs": f"SEED-{tag}-{i:03d}", "text": text, "repo": src["repo"],
                                                   "about": src["about"], "kind": src["kind"], "modality": src["modality"]}})
            ids.append((unit, out[0]))
        found = [f for f in mm.check() if f["kind"] == "near-duplicate-divergence" and tuple(f["units"]) not in before]
        hit = sum(1 for unit, new in ids if any(set(f["units"]) == {unit, new} for f in found))
        emx = mm._embed([t for _, t in pairs]); emo = mm._embed([mm.get(u)["text"] for u, _ in pairs])
        cos = [float(a @ b) for a, b in zip(emx, emo)]
        shutil.rmtree(dd, ignore_errors=True)
        return {"seeded": len(pairs), "detected_against_the_contradicted_unit": hit, "other_findings_raised": len(found) - hit,
                "cosine_to_contradicted_unit": {"min": round(min(cos), 3), "mean": round(float(np.mean(cos)), 3), "max": round(max(cos), 3)}}
    literal = []
    for n, s in enumerate(ix.stmts):
        r = perturb_number(" " + s["text"] + " ")
        if r and len(literal) < 60 and n % 3 == 0:
            literal.append((s["id"], r[0].strip()))
    seed = {"literal_number_edit (text-only encoding)": seeded(literal, "L"),
            "paraphrased_contradiction (text-only encoding)": seeded(PARAPHRASED, "P"),
            "paraphrased_cosines": [[u, round(float(x), 3)] for (u, _), x in zip(PARAPHRASED, (m._embed([t for _, t in PARAPHRASED]) * m._embed([m.get(u)["text"] for u, _ in PARAPHRASED])).sum(1))],
            "threshold": NEAR_DUP_COS}
    # ---- versioning cost of the derived index: branch with 10 changed statements
    m.stats["embedded_texts"] = 0
    m.branch("edit"); m.checkout("edit")
    for u in m.unit_ids()[:10]:
        m.apply({"op": "modify", "id": u, "data": {"text": m.get(u)["text"] + " (edited)"}})
    m.commit("edit 10")
    t = time.perf_counter(); m.search("anything", 5); dt = time.perf_counter() - t
    version = {"statements_changed_on_branch": 10, "texts_re_embedded_for_branch_index": m.stats["embedded_texts"],
               "seconds_first_search_on_branch": round(dt, 3),
               "note": "vectors are cached by hash of (model name, text): a branch re-embeds only texts not seen before; unchanged statements share vectors across all branches and revisions"}
    out = {"perturbation_similarity": res, "closest_example_per_kind": examples, "quantisation": quant,
           "near_duplicate_rule_false_positives_on_untouched_data": base_fp, "seeded_contradictions_check": seed,
           "versioning_cost": version}
    save("d_authority", out)
    print(json.dumps(out, indent=1))
    shutil.rmtree(d, ignore_errors=True)

if __name__ == "__main__":
    main()
