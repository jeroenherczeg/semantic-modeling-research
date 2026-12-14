"""Assemble data/discovery.jsonl from the observation file + tools/annotations.py.

What is mechanical here and what is hand work:
  mechanical: claim / uncertainty / conflicts / hard_to_model copied VERBATIM into unit text,
              `detail` flattened to "label: value" note lines, evidence copied, link pins computed,
              observation ids mentioned in text turned into links when no hand link covers them.
  by hand   : titles, modality tags, typed links with their reasons, scenarios (annotations.py).
Run from the workspace root:  .venv/bin/python models/natural-language/tools/build_data.py
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)
from adapter import text_pin, canonical, MODALITY, STRONG_RELS, WEAK_RELS  # noqa: E402
from annotations import A, S  # noqa: E402

SRC = os.path.join(ROOT, "..", "..", "observations", "_combined", "discovery.jsonl")
OUT = os.path.join(ROOT, "data", "discovery.jsonl")
ID = re.compile(r"\b(ACT|PB|TMP|IMM)-(\d{3})(?:(\.\.|/)(?:(?:ACT|PB|TMP|IMM)-)?(\d{3}))?")


def mentioned(text):
    out = []
    for m in ID.finditer(text or ""):
        p, a, sep, b = m.group(1), int(m.group(2)), m.group(3), m.group(4)
        ids = [a]
        if sep == ".." and b:
            ids = list(range(a, int(b) + 1))
        elif sep == "/" and b:
            ids = [a, int(b)]
        for i in ids:
            oid = f"{p}-{i:03d}"
            if oid not in out:
                out.append(oid)
    return out


def flatten(value, label=""):
    """Free-form `detail` -> prose-ish note lines. Order and wording of values are kept."""
    lab = label.replace("_", " ")
    if isinstance(value, dict):
        out = []
        for k, v in value.items():
            out += flatten(v, f"{label}.{k}" if label else str(k))
        return out
    if isinstance(value, list):
        if all(not isinstance(x, (dict, list)) for x in value):
            return [f"{lab}: " + "; ".join(str(x) for x in value)]
        out = []
        for i, x in enumerate(value, 1):
            out += flatten(x, f"{label}[{i}]")
        return out
    if isinstance(value, bool):
        value = "true" if value else "false"
    return [f"{lab}: {value}"]


def main():
    rows = [json.loads(l) for l in open(SRC, encoding="utf-8")]
    assert len(rows) == 153 and set(A) == {r["id"] for r in rows}, "annotations must cover every observation"
    primary = {r["id"]: r["id"] + (".q" if r["epistemic"] == "unknown" else ".a") for r in rows}
    units, auto_links = [], 0
    for r in rows:
        title, mods, links = A[r["id"]]
        mods = mods.split()
        assert all(m in MODALITY for m in mods), (r["id"], mods)
        pid = primary[r["id"]]
        ls = []
        for ln in links:
            rel, to, why = ln.split(" ", 2)
            assert rel in STRONG_RELS + WEAK_RELS and to in primary and to != r["id"], ln
            ls.append({"rel": rel, "to": primary[to], "why": why})
        for oid in mentioned(r["claim"]):
            if oid != r["id"] and primary[oid] not in [l["to"] for l in ls]:
                ls.append({"rel": "see-also", "to": primary[oid], "why": "mentioned in the text"})
                auto_links += 1
        ev = [{**e, "repo": r["repo"], "sha": r["sha"]} for e in r["evidence"]]
        u = {"id": pid, "kind": "question" if r["epistemic"] == "unknown" else "assertion",
             "title": title, "text": r["claim"], "modality": mods,
             "epistemic": r["epistemic"], "intent": r["intent"], "obs": [r["id"]],
             "source": {"repo": r["repo"], "sha": r["sha"], "researcher": r["researcher"]},
             "links": ls, "notes": flatten(r.get("detail") or {}), "evidence": ev}
        if r.get("hard_to_model"):
            u["modeling_note"] = r["hard_to_model"]
        units.append(u)
        for field, letter, kind in (("uncertainty", "u", "caveat"), ("conflicts", "c", "conflict")):
            if r.get(field):
                sl = [{"rel": "about", "to": pid, "why": f"{field} recorded with the observation"}]
                for oid in mentioned(r[field]):
                    if oid != r["id"]:
                        sl.append({"rel": "involves", "to": primary[oid], "why": "named in the text"})
                units.append({"id": f"{r['id']}.{letter}", "kind": kind, "title": "", "text": r[field],
                              "obs": [r["id"]], "source": {"repo": r["repo"], "sha": r["sha"], "researcher": r["researcher"]},
                              "links": sl})
    count = {}
    repo = {r["id"]: r for r in rows}
    for obs, title, text in S:
        count[obs] = count.get(obs, 0) + 1
        r = repo[obs]
        units.append({"id": f"{obs}.s{count[obs]}", "kind": "scenario", "title": title, "text": text, "obs": [obs],
                      "source": {"repo": r["repo"], "sha": r["sha"], "researcher": "B1-natural-language",
                                 "origin": "hand-written from the assertion text; not executed"},
                      "links": [{"rel": "verifies", "to": primary[obs], "why": "scenario written from this assertion"}]})
    by_id = {u["id"]: u for u in units}
    assert len(by_id) == len(units)
    for u in units:
        for ln in u["links"]:
            ln["pin"] = text_pin(by_id[ln["to"]]["text"])
    with open(OUT, "w", encoding="utf-8") as f:
        for u in units:
            f.write(canonical(u) + "\n")
    kinds = {}
    for u in units:
        kinds[u["kind"]] = kinds.get(u["kind"], 0) + 1
    print(f"wrote {len(units)} units {kinds}; links {sum(len(u['links']) for u in units)} "
          f"(auto 'mentioned' links: {auto_links}); {os.path.getsize(OUT)} bytes -> {OUT}")


if __name__ == "__main__":
    main()
