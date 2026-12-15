#!/usr/bin/env python3
"""Mechanical linter for controlled-language statements (variant A/B rules, stdlib only).

Usage:
  .venv/bin/python experiments/controlled-language/rules/lint.py \
      STATEMENTS.jsonl OBSERVATIONS.jsonl SOURCE_OBSERVATIONS.jsonl \
      [--vocab LOCAL_VOCABULARY.jsonl] [--subset] [--quiet]

Checks (E = error, W = warning):
  E envelope of FORMAT.md section 1 and 2 (fields, enums, sid numbering)
  E every source_spans entry (and every verbatim side field, residual, dropped text)
    is an exact substring of the observation's claim / uncertainty / conflicts / a string in detail
  E every source observation has a record (with --subset: every observation that has statements)
  E text conforms to the declared pattern; declared pattern == pattern computed from the text
  E declared modality == modality computed from the text; modality/intent rule; status rule
  E relations: known type, target exists (sid in file, or an observation id)
  E terms: surface occurs in text, concept id format, one concept per surface per repo,
    concept present in the vocabulary (if --vocab)
  W pronouns, compound main clause, ambiguous segment without ambiguity entry, low claim coverage
Exit status 1 if any error.

`classify(text)` and `modality_of(text)` are importable: pattern and modality are functions of the text.
"""
import json
import re
import sys
from collections import Counter, defaultdict

PATTERNS = [
    "ubiquitous", "event", "state", "conditional",          # EARS
    "formula", "table", "transition", "definition", "ordering",
    "authorization", "non-guarantee", "invariant",
    "open-question", "source-note", "unpatterned",
]
MODALITIES = ["MUST", "MUST NOT", "OBSERVED", "OBSERVED NOT", "MAY", "CAN",
              "SHOULD", "SHOULD NOT", "NOT GUARANTEED", "DEFINITION", "UNKNOWN", "NONE"]
RELATIONS = ["exception-of", "refines", "depends-on", "alternative-of", "part-of",
             "consequence-of", "conflicts-with"]
EPISTEMIC = ["explicit", "inferred", "unknown"]
INTENT = ["intended", "observed", "unclear"]
CONFIDENCE = ["high", "medium", "low"]
STATUS_BASIS = ["inherited", "stated", "uncertainty-default", "voice", "unknown-obs-fact"]
NORMALIZABLE = ["full", "partial", "none"]
VERBATIM_FIELDS = ["uncertainty_notes", "source_conflict", "rationale", "examples"]

# modal phrases, longest first
MODAL_ALT = (r"MUST NOT|MUST NEVER|MUST ALWAYS|MUST|"
             r"(?:IS|ARE) OBSERVED NOT TO|(?:IS|ARE) OBSERVED TO NEVER|(?:IS|ARE) OBSERVED TO ALWAYS|"
             r"(?:IS|ARE) OBSERVED TO|SHOULD NOT|SHOULD|MAY|CAN")
MODAL_RE = re.compile(r"\b(" + MODAL_ALT + r")\b")
SCOPE_RE = re.compile(r"^IN [^,]+, ")
LEAD_RE = re.compile(r"(?:^|, )(WHILE|WHEN|IF) ")
PRONOUN_RE = re.compile(r"\b(it|its|they|them|their|this|these|those|former|latter)\b", re.I)
SID_RE = re.compile(r"^([A-Z]+-\d+)\.n(\d+)$")
OBS_RE = re.compile(r"^[A-Z]+-\d+$")
CONCEPT_RE = re.compile(r"^[a-z0-9]+/[a-z0-9][a-z0-9._=<>/+:\-]*$")
TABLE_RE = re.compile(r" BY CASE: CASE .+? => .+?(; CASE .+? => .+?)+(; OTHERWISE => .+?)?\.$|"
                      r" BY CASE: CASE .+? => .+?; OTHERWISE => .+?\.$")


def _body(text):
    """Text after the optional leading 'IN <scope>, ' clause."""
    m = SCOPE_RE.match(text)
    return text[m.end():] if m else text


def classify(text):
    """Pattern name computed from the text (fixed precedence, see controlled-language.md section 4)."""
    if text.startswith("UNKNOWN: "):
        return "open-question"
    if text.startswith("UNPATTERNED: "):
        return "unpatterned"
    if text.startswith("SOURCE NOTE: "):
        return "source-note"
    if " MEANS " in text:
        return "definition"
    if "it is NOT GUARANTEED THAT " in text or text.startswith("It is NOT GUARANTEED THAT "):
        return "non-guarantee"
    if re.search(r"\b(?:MUST|OBSERVED TO) EQUAL\b", text):
        return "formula"
    if " BY CASE: " in text:
        return "table"
    if re.search(r"\b(?:" + MODAL_ALT + r") move .+ FROM .+ TO ", text):
        return "transition"
    if re.search(r"\b(?:" + MODAL_ALT + r") allow (?:ONLY )?.+ TO ", text):
        return "authorization"
    if re.search(r"\b(?:MUST|OBSERVED TO) (?:ALWAYS|NEVER)\b", text):
        return "invariant"
    if re.search(r"\b(?:BEFORE|AFTER)\b", text):
        return "ordering"
    body = _body(text)
    if body.startswith("WHILE "):
        return "state"
    if body.startswith("WHEN "):
        return "event"
    if body.startswith("IF "):
        return "conditional"
    return "ubiquitous"


def modality_of(text):
    """Modality value computed from the text."""
    if text.startswith("UNKNOWN: "):
        return "UNKNOWN"
    if text.startswith("UNPATTERNED: ") or text.startswith("SOURCE NOTE: "):
        return "NONE"
    if " MEANS " in text:
        return "DEFINITION"
    if "NOT GUARANTEED THAT" in text:
        return "NOT GUARANTEED"
    m = MODAL_RE.search(text)
    if not m:
        return None
    w = m.group(1)
    if w in ("MUST NOT", "MUST NEVER"):
        return "MUST NOT"
    if w.startswith("MUST"):
        return "MUST"
    if "OBSERVED NOT TO" in w or w.endswith("NEVER"):
        return "OBSERVED NOT"
    if "OBSERVED" in w:
        return "OBSERVED"
    return w


def strip_literals(text):
    t = re.sub(r'"[^"]*"', '""', text)
    t = re.sub(r"`[^`]*`", "``", t)
    t = re.sub(r"\[\[.*?\]\]", "[[]]", t)
    return t


def check_text(text, pattern):
    """Return (errors, warnings) for the regex-level conformance of text to pattern."""
    errs, warns = [], []
    if text != text.strip() or "\n" in text:
        errs.append("text has leading/trailing whitespace or a newline")
    if pattern == "open-question":
        if not re.match(r"^UNKNOWN: .+\?$", text):
            errs.append("open-question must be 'UNKNOWN: <question>?'")
        return errs, warns
    if pattern in ("unpatterned", "source-note"):
        head = "UNPATTERNED: " if pattern == "unpatterned" else "SOURCE NOTE: "
        if not (text.startswith(head) and len(text) > len(head) + 3):
            errs.append("%s must start with '%s'" % (pattern, head))
        return errs, warns
    if not text.endswith("."):
        errs.append("statement must end with '.'")
    bare = strip_literals(text)
    modals = MODAL_RE.findall(bare)
    ng = "NOT GUARANTEED THAT" in bare
    if pattern == "definition":
        if not re.search(r"^(IN [^,]+, )?.+ MEANS .+\.$", text):
            errs.append("definition must be '[IN <scope>, ]<term> MEANS <definiens>.'")
        if modals or ng:
            errs.append("definition must not contain a modal keyword")
    elif pattern == "non-guarantee":
        if not re.search(r"(^|, )[Ii]t is NOT GUARANTEED THAT .+\.$", text):
            errs.append("non-guarantee must be '[clauses, ]it is NOT GUARANTEED THAT <proposition>.'")
        if modals:
            errs.append("non-guarantee must not contain another modal keyword")
    else:
        if ng:
            errs.append("NOT GUARANTEED THAT only in pattern non-guarantee")
        if len(modals) == 0:
            errs.append("no modal keyword (MUST / IS OBSERVED TO / MAY / CAN / SHOULD ...)")
        elif len(modals) > 1:
            errs.append("more than one modal keyword (%s): split the statement" % ", ".join(modals))
    if pattern == "formula" and not re.search(r"\b(MUST|OBSERVED TO) EQUAL .+\.$", text):
        errs.append("formula must contain '<quantity> MUST EQUAL|IS OBSERVED TO EQUAL <expression>.'")
    if pattern == "table" and not TABLE_RE.search(text):
        errs.append("table must be '... BY CASE: CASE <c> => <o>; CASE <c> => <o>[; ...][; OTHERWISE => <o>].' "
                    "with at least 3 branches, or 2 when one is OTHERWISE")
    if pattern == "table":
        n_case = len(re.findall(r"(?:: |; )CASE ", text)) + (1 if "; OTHERWISE => " in text else 0)
        if n_case < 3 and "; OTHERWISE => " not in text:
            errs.append("table with fewer than 3 branches: use conditional statements with alternative-of")
    # clause order before the main modal: IN < WHILE < WHEN < IF, each at most once
    m = MODAL_RE.search(bare) or re.search(r"NOT GUARANTEED THAT| MEANS ", bare)
    head = bare[:m.start()] if m else bare
    seq = LEAD_RE.findall(_body(head))
    order = {"WHILE": 0, "WHEN": 1, "IF": 2}
    if [order[k] for k in seq] != sorted(set(order[k] for k in seq)):
        errs.append("leading clauses out of order or repeated (%s); required order IN, WHILE, WHEN, IF" % " ".join(seq))
    if pattern in ("state", "event", "conditional"):
        want = {"state": "WHILE ", "event": "WHEN ", "conditional": "IF "}[pattern]
        if not _body(text).startswith(want):
            errs.append("%s must start with %s(after optional IN clause)" % (pattern, want))
    if pattern == "ubiquitous" and re.match(r"^(WHILE|WHEN|IF) ", _body(text)):
        errs.append("ubiquitous must not start with WHILE/WHEN/IF")
    # warnings
    pm = PRONOUN_RE.findall(re.sub(r"(^|, )[Ii]t is NOT GUARANTEED", " ", bare))
    if pm:
        warns.append("pronoun(s) %s: a statement must be meaningful alone" % sorted(set(x.lower() for x in pm)))
    if m and pattern != "table" and re.search(r"\b(and|or)\b (?:then |also )?(?:the System |the server )", bare[m.end():]):
        warns.append("possible compound main clause ('and/or the System ...')")
    return errs, warns


def strings_of(o):
    """All string values inside an arbitrary JSON value."""
    if isinstance(o, str):
        yield o
    elif isinstance(o, dict):
        for k, v in o.items():
            yield str(k)
            yield from strings_of(v)
    elif isinstance(o, list):
        for v in o:
            yield from strings_of(v)


def load_jsonl(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except ValueError as e:
                raise SystemExit("%s:%d: invalid JSON: %s" % (path, i, e))
    return rows


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    opts = [a for a in argv if a.startswith("--")]
    vocab_path = None
    if "--vocab" in argv:
        vocab_path = argv[argv.index("--vocab") + 1]
        args.remove(vocab_path)
    if len(args) != 3:
        print(__doc__)
        return 2
    subset = "--subset" in opts
    quiet = "--quiet" in opts
    stmts, recs, src = load_jsonl(args[0]), load_jsonl(args[1]), load_jsonl(args[2])
    source = {o["id"]: o for o in src}
    haystack = {}
    for oid, o in source.items():
        haystack[oid] = [o.get("claim") or "", o.get("uncertainty") or "", o.get("conflicts") or ""] + \
            list(strings_of(o.get("detail") or {}))
    E, W = [], []
    err = lambda where, msg: E.append("E %s: %s" % (where, msg))
    warn = lambda where, msg: W.append("W %s: %s" % (where, msg))

    def verbatim(where, oid, s, what):
        if not isinstance(s, str) or not s:
            err(where, "%s entry must be a non-empty string" % what)
            return 0
        if not any(s in h for h in haystack.get(oid, [])):
            err(where, "%s is not an exact substring of the observation: %r" % (what, s[:80]))
        return len(s)

    sids = set(s.get("sid") for s in stmts)
    per_obs = defaultdict(list)
    surface_concept = defaultdict(dict)
    vocab = None
    if vocab_path:
        vocab = {}
        for v in load_jsonl(vocab_path):
            for f in ("concept", "repo", "definition", "surfaces"):
                if f not in v:
                    err("vocab", "entry %r lacks %s" % (v.get("concept"), f))
            if v.get("concept") in vocab:
                err("vocab", "duplicate concept %s" % v.get("concept"))
            vocab[v.get("concept")] = v
    used_concepts = set()
    carried = defaultdict(list)   # obs -> verbatim strings carried anywhere
    pat_count, mod_count = Counter(), Counter()
    req = ["sid", "obs_id", "repo", "text", "pattern", "modality", "source_spans", "epistemic",
           "intent", "relations", "terms", "assumptions", "ambiguities", "confidence"]
    for s in stmts:
        sid = s.get("sid", "?")
        miss = [f for f in req if f not in s]
        if miss:
            err(sid, "missing fields %s" % miss)
            continue
        m = SID_RE.match(sid)
        oid = s["obs_id"]
        if not m or m.group(1) != oid:
            err(sid, "sid must be <obs_id>.n<k>")
        if oid not in source:
            err(sid, "obs_id not in source file")
            continue
        if s["repo"] != source[oid]["repo"]:
            err(sid, "repo differs from the observation's repo")
        per_obs[oid].append(s)
        text, pattern = s["text"], s["pattern"]
        if pattern not in PATTERNS:
            err(sid, "unknown pattern %r" % pattern)
        else:
            pat_count[pattern] += 1
            comp = classify(text)
            if comp != pattern:
                err(sid, "declared pattern %s but the text classifies as %s" % (pattern, comp))
            es, ws = check_text(text, pattern)
            for x in es:
                err(sid, x)
            for x in ws:
                warn(sid, x)
        if s["modality"] not in MODALITIES:
            err(sid, "unknown modality %r" % s["modality"])
        else:
            mod_count[s["modality"]] += 1
            if modality_of(text) != s["modality"]:
                err(sid, "declared modality %s but the text has %s" % (s["modality"], modality_of(text)))
        for f, enum in (("epistemic", EPISTEMIC), ("intent", INTENT), ("confidence", CONFIDENCE)):
            if s[f] not in enum:
                err(sid, "%s must be one of %s" % (f, enum))
        for f in ("source_spans", "relations", "terms", "assumptions", "ambiguities"):
            if not isinstance(s[f], list):
                err(sid, "%s must be a list" % f)
        if not s["source_spans"]:
            err(sid, "source_spans is empty")
        for sp in s["source_spans"]:
            verbatim(sid, oid, sp, "source_spans")
            carried[oid].append(sp)
        for f in VERBATIM_FIELDS:
            for sp in s.get(f, []):
                verbatim(sid, oid, sp, f)
                carried[oid].append(sp)
        # status rules
        o = source[oid]
        basis = s.get("status_basis", "inherited")
        if basis not in STATUS_BASIS:
            err(sid, "status_basis must be one of %s" % STATUS_BASIS)
        changed = (s["epistemic"] != o["epistemic"]) or (s["intent"] != o["intent"])
        if changed and basis == "inherited":
            err(sid, "epistemic/intent differ from the observation (%s/%s) but status_basis is 'inherited'"
                % (o["epistemic"], o["intent"]))
        rank = {"explicit": 2, "inferred": 1, "unknown": 0}
        if s["epistemic"] in rank and rank[s["epistemic"]] > rank[o["epistemic"]] and \
                basis not in ("stated", "voice", "unknown-obs-fact"):
            err(sid, "epistemic upgraded above the observation's without basis stated/voice/unknown-obs-fact")
        if basis == "unknown-obs-fact" and (o["epistemic"] != "unknown" or s["epistemic"] != "inferred"):
            err(sid, "unknown-obs-fact only for inferred statements in an unknown observation")
        if pattern == "open-question" and s["epistemic"] != "unknown":
            err(sid, "open-question must have epistemic unknown")
        if s["epistemic"] == "unknown" and pattern not in ("open-question", "source-note", "unpatterned"):
            err(sid, "epistemic unknown only on open-question / source-note / unpatterned statements")
        # modality / intent rule
        mod = s["modality"]
        if mod in ("MUST", "MUST NOT", "SHOULD", "SHOULD NOT") and s["intent"] != "intended":
            err(sid, "%s requires intent=intended (observed behavior is written with IS OBSERVED TO)" % mod)
        if mod in ("OBSERVED", "OBSERVED NOT") and s["intent"] == "intended" and \
                not any(str(a).startswith("LIMITATION:") for a in s["assumptions"]):
            err(sid, "IS OBSERVED TO with intent=intended needs a 'LIMITATION:' entry in assumptions")
        if "[[" in text and not s["ambiguities"]:
            err(sid, "ambiguous segment [[...]] without an entry in ambiguities")
        for a in s["assumptions"] + s["ambiguities"]:
            if not isinstance(a, str) or not re.match(r"^[A-Z][A-Z-]+: .+", a):
                err(sid, "assumptions/ambiguities entries must be 'CODE: text': %r" % (a,))
        for r in s["relations"]:
            if not isinstance(r, dict) or r.get("type") not in RELATIONS:
                err(sid, "relation type must be one of %s: %r" % (RELATIONS, r))
                continue
            to = r.get("to", "")
            if to == sid:
                err(sid, "relation to itself")
            elif SID_RE.match(to):
                if to not in sids:
                    err(sid, "relation target %s not in file" % to)
            elif not OBS_RE.match(to):
                err(sid, "relation target must be a sid or an observation id: %r" % to)
            elif to not in source:
                err(sid, "relation target observation %s not in source" % to)
        low = text.lower()
        for t in s["terms"]:
            if not isinstance(t, dict) or "surface" not in t or "concept" not in t:
                err(sid, "term must have surface and concept: %r" % (t,))
                continue
            if t["surface"].lower() not in low:
                err(sid, "term surface %r does not occur in text" % t["surface"])
            c = t["concept"]
            if not CONCEPT_RE.match(c) or not c.startswith(s["repo"] + "/"):
                err(sid, "concept id must be '<repo>/<slug>': %r" % c)
            prev = surface_concept[s["repo"]].setdefault(t["surface"].lower(), c)
            if prev != c:
                err(sid, "surface %r mapped to %s and to %s" % (t["surface"], prev, c))
            used_concepts.add(c)
            if vocab is not None:
                if c not in vocab:
                    err(sid, "concept %s not in the vocabulary" % c)
                elif t["surface"].lower() not in [x.lower() for x in vocab[c].get("surfaces", [])]:
                    err(sid, "surface %r not listed under %s in the vocabulary" % (t["surface"], c))
        if not s["terms"] and pattern not in ("source-note", "open-question", "unpatterned"):
            warn(sid, "no terms")
    # numbering
    for oid, ss in per_obs.items():
        ks = [int(SID_RE.match(x["sid"]).group(2)) for x in ss if SID_RE.match(x["sid"])]
        if ks != list(range(1, len(ks) + 1)):
            err(oid, "sids must be n1..n%d in file order, got %s" % (len(ks), ks))
    # observation records
    rec_ids = Counter(r.get("obs_id") for r in recs)
    norm_count = Counter()
    decisions = []
    for r in recs:
        oid = r.get("obs_id", "?")
        for f in ("obs_id", "n_statements", "normalizable", "residual", "dropped", "decisions", "notes"):
            if f not in r:
                err(oid, "record lacks %s" % f)
        if rec_ids[oid] > 1:
            err(oid, "more than one record")
        if oid not in source:
            err(oid, "record for an observation that is not in the source file")
            continue
        live = [x for x in per_obs.get(oid, []) if x.get("change") != "retired"]
        if r.get("n_statements") != len(live):
            err(oid, "n_statements=%r but %d live statements in file" % (r.get("n_statements"), len(live)))
        if r.get("normalizable") not in NORMALIZABLE:
            err(oid, "normalizable must be one of %s" % NORMALIZABLE)
        else:
            norm_count[r["normalizable"]] += 1
        if not isinstance(r.get("decisions"), int):
            err(oid, "decisions must be an integer")
        else:
            decisions.append(r["decisions"])
        for x in r.get("residual", []):
            verbatim(oid, oid, x, "residual")
            carried[oid].append(x)
        for x in r.get("dropped", []):
            if not isinstance(x, dict) or not x.get("reason") or "text" not in x:
                err(oid, "dropped entries must be {text, reason}")
                continue
            verbatim(oid, oid, x["text"], "dropped.text")
            carried[oid].append(x["text"])
        if r.get("normalizable") == "full" and r.get("residual"):
            err(oid, "normalizable=full with a non-empty residual")
        pats = set(x["pattern"] for x in per_obs.get(oid, []))
        if r.get("normalizable") == "full" and pats & {"unpatterned"}:
            err(oid, "normalizable=full but an unpatterned statement exists")
        if r.get("normalizable") == "none" and pats - {"unpatterned", "source-note", "open-question"}:
            err(oid, "normalizable=none but patterned behavioral statements exist")
    for oid in per_obs:
        if oid not in rec_ids:
            err(oid, "statements exist but there is no observation record")
    missing = [oid for oid in source if oid not in rec_ids]
    if missing and not subset:
        err("records", "%d source observations without a record (use --subset for a pilot): %s ..."
            % (len(missing), missing[:5]))
    if vocab is not None:
        for c in vocab:
            if c not in used_concepts:
                warn("vocab", "concept %s is not used by any statement" % c)
    # coverage of claim / uncertainty / conflicts characters by carried verbatim text
    cov = {}
    for oid in rec_ids:
        if oid not in source:
            continue
        o = source[oid]
        tot = hit = 0
        for field in ("claim", "uncertainty", "conflicts"):
            txt = o.get(field) or ""
            mask = [False] * len(txt)
            for sp in carried.get(oid, []):
                start = txt.find(sp)
                while start >= 0 and sp:
                    for i in range(start, start + len(sp)):
                        mask[i] = True
                    start = txt.find(sp, start + 1)
            tot += len(txt)
            hit += sum(mask)
        cov[oid] = hit / tot if tot else 1.0
        if cov[oid] < 0.6:
            warn(oid, "only %.0f%% of claim+uncertainty+conflicts characters are carried verbatim "
                      "(spans, side fields, residual, dropped)" % (100 * cov[oid]))
    if not quiet:
        for x in E + W:
            print(x)
    n_obs = len(rec_ids)
    print("---- summary ----")
    print("statements: %d   observation records: %d of %d source observations%s"
          % (len(stmts), n_obs, len(source), "  (subset mode)" if subset else ""))
    if n_obs:
        print("statements per observation: mean %.2f  min %d  max %d"
              % (len(stmts) / n_obs, min(len(per_obs.get(o, [])) for o in rec_ids),
                 max(len(per_obs.get(o, [])) for o in rec_ids)))
    print("patterns: " + ", ".join("%s=%d" % (p, pat_count[p]) for p in PATTERNS if pat_count[p]))
    print("modalities: " + ", ".join("%s=%d" % (p, mod_count[p]) for p in MODALITIES if mod_count[p]))
    print("normalizable: " + ", ".join("%s=%d" % (p, norm_count[p]) for p in NORMALIZABLE))
    for f, enum in (("epistemic", EPISTEMIC), ("intent", INTENT), ("confidence", CONFIDENCE)):
        c = Counter(s.get(f) for s in stmts)
        print("%s: " % f + ", ".join("%s=%d" % (k, c[k]) for k in enum))
    print("status_basis: " + ", ".join("%s=%d" % kv for kv in
                                       sorted(Counter(s.get("status_basis", "inherited") for s in stmts).items())))
    print("relations: " + (", ".join("%s=%d" % kv for kv in sorted(
        Counter(r.get("type") for s in stmts for r in s.get("relations", []) if isinstance(r, dict)).items())) or "none"))
    print("statements with assumptions: %d   with ambiguities: %d   with [[ambiguous segment]]: %d"
          % (sum(1 for s in stmts if s.get("assumptions")), sum(1 for s in stmts if s.get("ambiguities")),
             sum(1 for s in stmts if "[[" in s.get("text", ""))))
    print("distinct concepts used: %d   term occurrences: %d"
          % (len(used_concepts), sum(len(s.get("terms", [])) for s in stmts)))
    if decisions:
        print("judgment calls per observation (self-reported): mean %.1f  max %d"
              % (sum(decisions) / len(decisions), max(decisions)))
    if cov:
        print("verbatim coverage of claim+uncertainty+conflicts: mean %.0f%%  min %.0f%%"
              % (100 * sum(cov.values()) / len(cov), 100 * min(cov.values())))
    print("errors: %d   warnings: %d" % (len(E), len(W)))
    return 1 if E else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
