"""Unit schema for the structured behavioral model: validation, field typing, escape-hatch accounting."""
import re
import xl

KINDS = ("term", "def", "rule", "constraint", "example", "caveat")
TERM_ROLES = ("config", "constant", "state", "input", "entity", "predicate")
TERM_TYPES = ("bool", "int", "number", "duration", "size", "enum", "string", "set", "record", "other")
MODALITIES = ("must", "must_not", "may", "should", "not_guaranteed")
FORMS = ("invariant", "equivalence", "absence", "ordering", "idempotency")
ABSENCE_OF = ("guard", "transition", "effect", "limit", "operation", "evidence")
GUARANTEES = ("idempotent", "not_idempotent", "at_most_once", "exactly_once", "at_least_once", "deduplicated",
              "not_deduplicated")
EFFECT_VERBS = ("respond", "set", "create", "delete", "emit", "none")
TIMINGS = ("sync", "async", "eventually", "scheduled")
ASPECTS = ("uncertainty", "source_conflict", "open_question")
EPISTEMIC = ("explicit", "inferred", "unknown")
INTENT = ("intended", "observed", "unclear")
REL_TYPES = ("exception_of", "derived_from", "contrasts", "depends_on", "see")
EVENT_TYPES = ("http", "call", "ui", "job", "schedule", "msg", "event", "change", "time")
ID_RE = re.compile(r"^[A-Za-z0-9]+-\d+\.[A-Za-z0-9_\-]+$")
EVENT_RE = re.compile(r"^(%s):\S.*$" % "|".join(EVENT_TYPES))

COMMON = {"id", "kind", "obs", "label", "note", "ep", "intent", "ev", "rel"}
FIELDS = {
    "term": {"name", "role", "type", "values", "unit", "default", "min", "max", "when", "gloss", "scope",
             "initial", "terminal"},
    "def": {"name", "expr", "if"},
    "rule": {"on", "then", "if", "actor", "via", "mod", "seq", "group", "not_required"},
    "constraint": {"form", "mod", "holds", "if", "scope", "enforced", "cases", "observable", "rules", "of", "on",
                   "expr", "target", "from", "to", "effect", "searched", "seq", "strict", "key", "guarantee"},
    "example": {"of", "given", "when", "expect"},
    "caveat": {"aspect", "text", "about", "topic", "sides", "looked_at", "auto"},
}
EFFECT_FIELDS = {
    "respond": {"status", "error", "message", "body", "retryable"},
    "set": {"target", "value"},
    "create": {"what", "where"},
    "delete": {"what", "where"},
    "emit": {"what", "to"},
    "none": set(),
}
EFFECT_COMMON = {"do", "timing", "within", "if", "neg", "best_effort", "note"}
# fields holding X expressions (str or list of str)
X_FIELDS = {"term": ("when",), "def": ("expr", "if"), "rule": ("if", "not_required"),
            "constraint": ("holds", "if", "cases", "expr", "key"), "example": (), "caveat": ()}
# free-text (escape hatch) fields, by class
PROSE_FIELDS = {"label": "label", "note": "note", "gloss": "gloss", "text": "caveat_text"}


class SchemaError(ValueError):
    pass


def _exprs(v):
    return [v] if isinstance(v, str) else list(v or [])


def unit_exprs(u):
    """All (where, expression) pairs of a unit."""
    out = []
    for f in X_FIELDS.get(u["kind"], ()):
        for e in _exprs(u.get(f)):
            out.append((f, e))
    for i, e in enumerate(u.get("then", []) or []):
        for f in ("if", "within", "target", "value", "where"):
            if e.get(f) is not None:
                out.append((f"then[{i}].{f}", e[f]))
    if u["kind"] == "constraint" and isinstance(u.get("effect"), dict):
        for f in ("if", "target", "value", "where"):
            if u["effect"].get(f) is not None:
                out.append((f"effect.{f}", u["effect"][f]))
    return out


def unit_symbols(u):
    s = set()
    for _, e in unit_exprs(u):
        s.update(xl.symbols(e))
    if u["kind"] in ("term", "def"):
        s.add(u["name"])
    if u["kind"] == "example":
        for d in (u.get("given") or {}, u.get("expect") or {}):
            for k in d:
                try:
                    s.update(xl.symbols(k))
                except xl.XError:
                    pass
    return sorted(s)


def validate_effect(e, where):
    if not isinstance(e, dict) or e.get("do") not in EFFECT_VERBS:
        raise SchemaError(f"{where}: effect needs do in {EFFECT_VERBS}: {e!r}")
    extra = set(e) - EFFECT_COMMON - EFFECT_FIELDS[e["do"]]
    if extra:
        raise SchemaError(f"{where}: unknown effect fields {sorted(extra)} for do={e['do']}")
    if e["do"] == "set" and not ("target" in e and "value" in e):
        raise SchemaError(f"{where}: set needs target and value")
    if e["do"] in ("create", "delete", "emit") and not isinstance(e.get("what"), str):
        raise SchemaError(f"{where}: {e['do']} needs what")
    if e["do"] == "respond" and not any(k in e for k in ("status", "error", "message", "body")):
        raise SchemaError(f"{where}: respond needs status, error, message or body")
    if "timing" in e and e["timing"] not in TIMINGS:
        raise SchemaError(f"{where}: timing must be in {TIMINGS}")
    for f in ("if", "within", "target", "value", "where"):
        if e.get(f) is not None:
            try:
                xl.parse(e[f])
            except xl.XError as ex:
                raise SchemaError(f"{where}.{f}: {ex}")


def validate(u):
    """Raise SchemaError if the unit is not well-formed. Returns the unit."""
    if not isinstance(u, dict):
        raise SchemaError(f"unit must be an object: {u!r}")
    uid = u.get("id")
    if not isinstance(uid, str) or not ID_RE.match(uid):
        raise SchemaError(f"bad unit id {uid!r} (want <OBS-ID>.<local>)")
    k = u.get("kind")
    if k not in KINDS:
        raise SchemaError(f"{uid}: kind must be in {KINDS}")
    extra = set(u) - COMMON - FIELDS[k]
    if extra:
        raise SchemaError(f"{uid}: unknown fields {sorted(extra)} for kind {k}")
    if not isinstance(u.get("obs"), list) or not u["obs"] or not all(isinstance(o, str) for o in u["obs"]):
        raise SchemaError(f"{uid}: obs must be a non-empty list of observation ids")
    if u.get("ep", "explicit") not in EPISTEMIC:
        raise SchemaError(f"{uid}: ep must be in {EPISTEMIC}")
    if u.get("intent", "intended") not in INTENT:
        raise SchemaError(f"{uid}: intent must be in {INTENT}")
    for r in u.get("rel", []) or []:
        if not isinstance(r, dict) or r.get("type") not in REL_TYPES or not isinstance(r.get("to"), str):
            raise SchemaError(f"{uid}: rel entries need type in {REL_TYPES} and to")
    if "ev" in u and not (isinstance(u["ev"], list) and all(isinstance(i, int) for i in u["ev"])):
        raise SchemaError(f"{uid}: ev must be a list of evidence indexes")

    def need(*fs):
        for f in fs:
            if u.get(f) in (None, "", []):
                raise SchemaError(f"{uid}: {k} needs {f}")

    if k == "term":
        need("name", "role", "type")
        if u["role"] not in TERM_ROLES or u["type"] not in TERM_TYPES:
            raise SchemaError(f"{uid}: role in {TERM_ROLES}, type in {TERM_TYPES}")
        if u["type"] == "enum" and not u.get("values"):
            raise SchemaError(f"{uid}: enum term needs values")
        xl.parse(u["name"])
    elif k == "def":
        need("name", "expr")
        xl.parse(u["name"])
    elif k == "rule":
        need("on", "then")
        if not EVENT_RE.match(u["on"]):
            raise SchemaError(f"{uid}: on must look like <type>:<name>, type in {EVENT_TYPES}")
        if u.get("mod", "must") not in MODALITIES:
            raise SchemaError(f"{uid}: mod must be in {MODALITIES}")
        for i, e in enumerate(u["then"]):
            validate_effect(e, f"{uid}.then[{i}]")
        if "seq" in u and not isinstance(u["seq"], (int, float)):
            raise SchemaError(f"{uid}: seq must be a number")
    elif k == "constraint":
        need("form")
        f = u["form"]
        if f not in FORMS:
            raise SchemaError(f"{uid}: form must be in {FORMS}")
        if u.get("mod", "must") not in MODALITIES:
            raise SchemaError(f"{uid}: mod must be in {MODALITIES}")
        if f == "invariant":
            need("holds")
        elif f == "equivalence":
            need("cases", "observable")
        elif f == "absence":
            need("of")
            if u["of"] not in ABSENCE_OF:
                raise SchemaError(f"{uid}: absence.of must be in {ABSENCE_OF}")
            if u["of"] == "guard":
                need("on", "expr")
            if u["of"] == "transition":
                need("target", "from")
            if u["of"] == "effect":
                need("effect")
                validate_effect(u["effect"], f"{uid}.effect")
        elif f == "ordering":
            need("seq")
        elif f == "idempotency":
            need("guarantee")
            if u["guarantee"] not in GUARANTEES:
                raise SchemaError(f"{uid}: guarantee must be in {GUARANTEES}")
        if "on" in u and not EVENT_RE.match(u["on"]):
            raise SchemaError(f"{uid}: on must look like <type>:<name>")
    elif k == "example":
        need("of")
        if not isinstance(u.get("given", {}), dict) or not isinstance(u.get("expect", {}), dict):
            raise SchemaError(f"{uid}: given/expect must be objects")
        if not u.get("given") and not u.get("expect"):
            raise SchemaError(f"{uid}: example needs given or expect")
    elif k == "caveat":
        need("aspect", "text")
        if u["aspect"] not in ASPECTS:
            raise SchemaError(f"{uid}: aspect must be in {ASPECTS}")
    for where, e in unit_exprs(u):
        try:
            xl.parse(e)
        except xl.XError as ex:
            raise SchemaError(f"{uid}.{where}: {ex}")
    return u


def is_boolean_field(kind, where):
    """Is a string literal at the root of this field a prose predicate (True) or a plain value (False)?"""
    leaf = where.split(".")[-1]
    if leaf in ("value", "target", "within", "key"):
        return False
    return not (kind == "def" and leaf == "expr")


# ---------------------------------------------------------------- escape-hatch accounting
def account(u):
    """Character counts per class for one unit.

    classes: structure (enumerated keywords, numbers, event ids, expressions minus prose atoms),
    literal (verbatim product strings: messages), label, gloss, note, prose_atom, caveat_text.
    Bookkeeping fields (id, obs, ev, ep, intent) are not counted in either direction.
    """
    c = dict(structure=0, literal=0, label=0, gloss=0, note=0, prose_atom=0, caveat_text=0)

    def expr(e, boolean=True):
        pa = sum(len(a) for a in xl.prose_atoms(e)) if boolean else 0
        c["prose_atom"] += pa
        c["structure"] += max(0, len(e) - pa)

    def generic(v):
        if isinstance(v, (list, tuple)):
            for x in v:
                generic(x)
        elif isinstance(v, dict):
            for kk, x in v.items():
                c["structure"] += len(str(kk))
                generic(x)
        elif v is not None:
            c["structure"] += len(str(v))

    xf = set(X_FIELDS.get(u["kind"], ()))
    for f, v in u.items():
        if f in ("id", "obs", "ev", "ep", "intent", "auto"):
            continue
        if f in PROSE_FIELDS:
            c[PROSE_FIELDS[f]] += len(v)
        elif f in xf:
            for e in _exprs(v):
                expr(e, boolean=is_boolean_field(u["kind"], f))
        elif f == "then" or (f == "effect" and isinstance(v, dict)):
            for e in (v if f == "then" else [v]):
                for ef, ev in e.items():
                    if ef == "note":
                        c["note"] += len(ev)
                    elif ef == "message":
                        c["literal"] += len(ev)
                    elif ef in ("if", "within", "target", "value", "where"):
                        expr(ev, boolean=ef in ("if", "where"))
                    else:
                        generic(ev)
        elif f == "sides":
            for s in v:
                c["caveat_text"] += len(s.get("says", ""))
                generic({kk: x for kk, x in s.items() if kk != "says"})
        elif f == "rel":
            for r in v:
                c["structure"] += len(r["type"]) + len(r["to"])
                c["note"] += len(r.get("why", ""))
        else:
            generic(v)
    return c


ESCAPE_CLASSES = ("label", "gloss", "note", "prose_atom", "caveat_text")
