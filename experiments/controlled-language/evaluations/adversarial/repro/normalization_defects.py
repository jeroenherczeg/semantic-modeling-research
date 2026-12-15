#!/usr/bin/env python3
"""Evidence for the normalization / glossary / typed findings that were HUNTED (not from the random sample).
Everything printed is read from the existing data files; no LLM. Sections:
  1 status: MUST where the observation's intent is not 'intended'; 'voice' statements; contradictions inside the base
  2 statements that are not meaningful alone (pattern scan + listed sids)
  3 listed concrete defects with source text and normalized text
  4 two independent teams: same source span, different modality / different term
  5 glossary: negations listed as aliases of the positive term; one surface -> several concepts
  6 information asymmetry between the variant A view and the B/C/D views"""
import json, re, collections
from pathlib import Path
ADV = Path(__file__).resolve().parents[1]; E = ADV.parents[1]; ROOT = E.parents[1]
REPOS = ["actual", "immich", "pocketbase", "temporal"]
obs = {json.loads(l)["id"]: json.loads(l) for l in open(ROOT / "observations/_combined/discovery.jsonl")}
def load(team, fn="statements_C.jsonl"):
    d = {}
    for r in REPOS:
        for l in open(E / "normalized/discovery" / team / r / fn):
            s = json.loads(l); d[s["sid"]] = s
    return d
A, C = load("A"), load("C")
viewB = {json.loads(l)["uid"]: json.loads(l) for l in open(E / "evaluations/conflicts/views/B/base_discovery.jsonl")}

print("=" * 100, "\n1. STATUS")
up = [s for s in A.values() if s["modality"] in ("MUST", "MUST NOT", "SHOULD", "SHOULD NOT") and obs[s["obs_id"]]["intent"] != "intended"]
print(f"MUST/MUST NOT/SHOULD statements whose observation has intent observed/unclear: {len(up)} of {len(A)}")
for s in up: print(f"  {s['sid']:11s} obs {obs[s['obs_id']]['epistemic']}/{obs[s['obs_id']]['intent']:8s} basis={s.get('status_basis')}/{s.get('source_voice')} | {s['text'][:150]}")
voice = [s for s in A.values() if s.get("status_basis") == "voice"]
vm = [s for s in voice if s["modality"] in ("MUST", "MUST NOT")]
print(f"\n'voice' statements (what a doc / test title / comment says, taken from the conflicts field): {len(voice)}; written as MUST/MUST NOT: {len(vm)}")
cw = [(s["sid"], r["to"]) for s in A.values() for r in s["relations"] if r["type"] == "conflicts-with"]
both = [(a, b) for a, b in cw if b in A]
print(f"conflicts-with relations recorded by the normalizer inside the base: {len(cw)} ({len(both)} between two base statements)")
print("fields of a base unit in the lead's B view:", sorted(next(iter(viewB.values())).keys()), "-> no voice, confidence, status or relation")
for a, b in both[:12]:
    print(f"  {a}: {A[a]['text'][:120]}\n     X {b}: {A[b]['text'][:120]}")

print("\n" + "=" * 100, "\n2. NOT MEANINGFUL ALONE (dangling reference)")
pat = re.compile(r"\b(any other|the other|anything else|the converted|the same failure|expires first)\b")
dang = [s for s in A.values() if pat.search(s["text"]) and s["pattern"] != "table"]
for s in dang: print(f"  {s['sid']:11s} | {s['text'][:190]}")
print(f"pattern scan hits: {len(dang)} (a floor: only six phrasings are searched)")

print("\n" + "=" * 100, "\n3. LISTED DEFECTS (sid | observation fields | normalized text)")
LIST = ["ACT-030.n3", "ACT-030.n4", "PB-009.n3", "PB-009.n1", "PB-009.n7", "PB-036.n3", "PB-036.n4", "IMM-032.n1", "TMP-036.n2",
        "PB-012.n5", "ACT-029.n3", "TMP-017.n7", "IMM-019.n4", "IMM-020.n6", "PB-019.n4", "PB-019.n3", "PB-025.n7", "PB-025.n5",
        "TMP-014.n5", "TMP-003.n1", "TMP-015.n4", "TMP-015.n6", "ACT-011.n4", "ACT-011.n2", "ACT-015.n6", "TMP-001.n1", "IMM-015.n3"]
for sid in LIST:
    s = A[sid]; o = obs[s["obs_id"]]
    print(f"\n  {sid} [{s['modality']}; {s['epistemic']}/{s['intent']}/{s.get('status_basis')}; obs {o['epistemic']}/{o['intent']}]")
    print(f"    NORMALIZED: {s['text']}")
    print(f"    SPANS: {s['source_spans']}")
print("\n  full claims for context:")
for oid in ["ACT-030", "PB-009", "PB-036", "TMP-014", "TMP-003"]:
    print(f"    {oid} CLAIM: {obs[oid]['claim'][:700]}")

print("\n" + "=" * 100, "\n4. TWO INDEPENDENT TEAMS")
tok = lambda x: set(re.findall(r"[a-z0-9]+", x.lower()))
byobsC = collections.defaultdict(list)
for s in C.values(): byobsC[s["obs_id"]].append(s)
pairs = diff = 0; ex = []
for a in A.values():
    ta = tok(" ".join(a["source_spans"]))
    if len(ta) < 4: continue
    best, bj = None, 0
    for c in byobsC.get(a["obs_id"], []):
        tc = tok(" ".join(c["source_spans"])); j = len(ta & tc) / max(1, len(ta | tc))
        if j > bj: best, bj = c, j
    if best and bj >= 0.7:
        pairs += 1
        if a["modality"] != best["modality"]:
            diff += 1; ex.append((a, best))
print(f"statement pairs of team A and team C built on (nearly) the same source span (Jaccard >= 0.7): {pairs}; modality differs: {diff}")
print(f"statements per team: A {len(A)}, C {len(C)}; observations with a different number of statements: "
      f"{sum(1 for o in obs if sum(s['obs_id']==o for s in A.values()) != len(byobsC.get(o, [])))} of {len(obs)}")
strength = lambda m: {"MUST": 3, "MUST NOT": 3, "OBSERVED": 2, "OBSERVED NOT": 2, "SHOULD": 2}.get(m, 1)
real = [(a, c) for a, c in ex if strength(a["modality"]) != strength(c["modality"]) or {a["modality"], c["modality"]} & {"MAY", "CAN", "NOT GUARANTEED", "DEFINITION"}]
print(f"of these, differences in force (obligation vs permission/possibility/non-guarantee/definition), not just polarity phrasing: {len(real)}")
for a, c in real:
    print(f"  A {a['sid']:11s} [{a['modality']}] {a['text'][:170]}\n  C {c['sid']:11s} [{c['modality']}] {c['text'][:170]}")
def smap(D):
    m = collections.defaultdict(collections.Counter)
    for s in D.values():
        for t in s["terms"]:
            if t.get("mapping") in ("exact", "alias"): m[(s["repo"], t["surface"].lower())][t["concept"]] += 1
    return m
ma, mc = smap(A), smap(C)
shared = set(ma) & set(mc)
dis = [k for k in sorted(shared) if not set(ma[k]) & set(mc[k])]
print(f"surfaces mapped exact/alias by both teams: {len(shared)}; mapped to disjoint concepts: {len(dis)}")
for k in dis: print("  ", k, dict(ma[k]), "VS", dict(mc[k]))
def mapkind(D):
    return collections.Counter(t.get("mapping") for s in D.values() for t in s["terms"])
print("mapping labels team A:", dict(mapkind(A))); print("mapping labels team C:", dict(mapkind(C)))

print("\n" + "=" * 100, "\n5. GLOSSARY")
def positive(al):
    """Return the alias with its negation removed, or None when the alias carries no negation."""
    x = al.lower()
    y = re.sub(r"^(non[- ]|not |un(?=verified))", "", x)
    y = re.sub(r"\b(is )?disabled\b", "enabled", y)
    return y if y != x else None
wset = lambda x: frozenset(re.findall(r"[a-z0-9]+", x.lower().rstrip("s")))
n_alias = 0; hits = []
for r in REPOS:
    g = json.load(open(E / "glossary/discovery" / f"{r}.json"))
    for t in g["terms"]:
        surf = {wset(t["name"])} | {wset(a) for a in t.get("aliases", [])}
        for al in t.get("aliases", []):
            n_alias += 1
            pos = positive(al)
            if pos and wset(pos) in surf:          # the un-negated form is itself a surface of the same term
                hits.append((t["id"], t["name"], al, t["definition"][:90]))
print(f"aliases in glossary discovery-v1: {n_alias}; aliases that are the NEGATION of another surface of the same term: {len(hits)}")
for h in hits: print(f"   {h[0]} (name '{h[1]}') has alias '{h[2]}'   def: {h[3]}")
print("  terminology.md 2.1(4) substitution test: 'Replace one mention with the other. If any claim changes truth value ... the mentions are different terms.'")
use = collections.Counter()
for s in A.values():
    for t in s["terms"]:
        for h in hits:
            if t["concept"] == h[0] and t["surface"].lower().replace("-", " ").startswith(h[2].lower().replace("-", " ")[:6]) and t.get("mapping") in ("alias", "exact"):
                use[(h[0], h[2])] += 1
print(f"  team A statements that link a negated surface to the positive term with mapping alias/exact: {sum(use.values())}")
multi = {k: v for k, v in ma.items() if len(v) > 1}
print(f"surfaces that team A maps (exact/alias) to more than one concept within one repo: {len(multi)}")
for k, v in sorted(multi.items()): print("  ", k, dict(v))

print("\n" + "=" * 100, "\n6. INFORMATION ASYMMETRY BETWEEN VARIANTS")
only = [s for s in A.values() if not any(sp in obs[s["obs_id"]]["claim"] for sp in s["source_spans"])]
print(f"variant A view text = the observation's claim only. B/C/D base units whose source spans lie entirely in the "
      f"uncertainty/conflicts/detail fields (text that variant A's judge never sees): {len(only)} of {len(A)} = {len(only)/len(A):.1%}")
print("  by modality:", dict(collections.Counter(s["modality"] for s in only)))
