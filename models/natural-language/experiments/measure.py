"""Size / time / vocabulary measurements. Run from the workspace root:
   .venv/bin/python models/natural-language/experiments/measure.py"""
import json, os, sys, tempfile, time
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from adapter import Model, modality_markers, canonical, sentences

DATA = os.path.join(HERE, "..", "data", "discovery.jsonl")
units = [json.loads(l) for l in open(DATA, encoding="utf-8")]
out = {"units": len(units), "by_kind": dict(Counter(u["kind"] for u in units)), "file_bytes": os.path.getsize(DATA)}
out["bytes_prose_text"] = sum(len(u["text"].encode()) for u in units)
out["bytes_evidence"] = sum(len(canonical(u.get("evidence", [])).encode()) for u in units)
out["bytes_notes"] = sum(len(canonical(u.get("notes", [])).encode()) for u in units)
out["bytes_links"] = sum(len(canonical(u.get("links", [])).encode()) for u in units)
out["links_by_relation"] = dict(Counter(l["rel"] for u in units for l in u["links"]).most_common())
prim = [u for u in units if u["kind"] in ("assertion", "question")]
ns = [len(sentences(u["text"])) for u in prim]
out["sentences_per_primary_unit"] = {"total": sum(ns), "mean": round(sum(ns) / len(ns), 2), "max": max(ns), "units_with_1": ns.count(1),
                                     "units_with_4_or_more": sum(n >= 4 for n in ns)}
out["chars_per_primary_unit"] = {"mean": round(sum(len(u["text"]) for u in prim) / len(prim)), "max": max(len(u["text"]) for u in prim)}
out["primary_units_without_outgoing_link"] = sum(not u["links"] for u in prim)

# does a controlled vocabulary help? hand tag vs. marker words found in the verbatim prose
agree = {}
for tag in ("must-not", "only-if", "at-most", "at-least", "at-most-once", "eventually", "not-guaranteed", "is-defined-as", "may", "must", "unknown"):
    tagged = [u for u in prim if tag in u.get("modality", [])]
    lex = [u for u in prim if tag in modality_markers(u["text"])]
    both = [u for u in tagged if tag in modality_markers(u["text"])]
    agree[tag] = {"hand_tagged": len(tagged), "marker_found_in_text": len(lex), "both": len(both),
                  "recall_of_lexicon": round(len(both) / len(tagged), 2) if tagged else None,
                  "precision_of_lexicon": round(len(both) / len(lex), 2) if lex else None}
out["modality_hand_vs_lexicon"] = agree

d = tempfile.mkdtemp()
m = Model(d, embeddings=False)
t = time.time(); rev = m.load(DATA); out["load_seconds"] = round(time.time() - t, 3)
t = time.time(); m.search("otp attempts"); out["first_search_seconds_lexical (builds index)"] = round(time.time() - t, 3)
t = time.time(); [m.search("how many otp attempts are allowed") for _ in range(100)]; out["search_ms_lexical"] = round((time.time() - t) * 10, 2)
t = time.time(); m.check(); out["check_seconds"] = round(time.time() - t, 3)
t = time.time(); m.render(m.unit_ids(), "spec"); out["render_all_spec_seconds"] = round(time.time() - t, 3)
out["sqlite_bytes_after_load"] = os.path.getsize(os.path.join(d, "store.sqlite"))
m.apply({"op": "modify", "id": "PB-009.a", "set": {"text": m.get("PB-009.a")["text"].replace("at most 5", "at most 6")}})
m.commit("one-unit change")
out["sqlite_bytes_after_one_unit_commit"] = os.path.getsize(os.path.join(d, "store.sqlite"))
out["revision_tree_bytes"] = len(m.db.execute("SELECT tree FROM revisions ORDER BY seq DESC LIMIT 1").fetchone()[0])
print(json.dumps(out, indent=1))
json.dump(out, open(os.path.join(HERE, "results_measure.json"), "w"), indent=1)
