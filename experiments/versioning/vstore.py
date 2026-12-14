#!/usr/bin/env python3
"""vstore - a representation-neutral revision store for functional statements (research prototype, D1).

NOT an Atlas implementation. It exists to find out what a purely structural versioning layer can and
cannot do when the statement content is opaque.

What the store knows about a statement
  sid    stable identity, chosen by the caller, never reused (also not after removal)
  body   opaque JSON - the store never looks inside
  refs   optional list of sids this statement depends on (the ONLY inter-statement knowledge the store has)
  from   optional list of sids this statement was derived from (split / merge / replacement lineage)
plus an optional caller-supplied `projector(body) -> JSON` that says which part of a body is "semantic"
(e.g. everything except evidence citations). The store only compares hashes of that projection.

Objects are content-addressed (sha256 of canonical JSON) and write-once:
  statement version  {"t":"stmt","body":...}
  change set         {"t":"cs","title","rationale","ops":[...],"links":[...]}
  revision           {"t":"rev","parents":[...],"entries":{sid: entry},"changesets":[...],"meta":{...}}
  attestation        {"t":"att", ...}   (verification evidence ABOUT a revision; never changes a revision)
entry = {"v": <stmt hash>, "sem": <projection hash>, "refs":[...], "from":[...]}            (live)
      | {"tomb": true, "last": <stmt hash>, "by":[sids], "reason": str}                      (tombstone)
Branches are the only mutable thing: name -> revision id.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path


def canon(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def oid(obj) -> str:
    return hashlib.sha256(canon(obj)).hexdigest()


class StoreError(Exception):
    pass


class PreconditionFailed(StoreError):
    pass


class VerificationRequired(StoreError):
    pass


class MergeConflict(StoreError):
    def __init__(self, result):
        super().__init__(f"{len(result['conflicts'])} conflict(s): " + ", ".join(
            f"{c['type']}({','.join(c['sids'])})" for c in result["conflicts"]))
        self.result = result


class RebaseConflict(StoreError):
    def __init__(self, changeset, title, problems):
        super().__init__(f"change set '{title}' does not apply: {problems}")
        self.changeset, self.title, self.problems = changeset, title, problems


class Store:
    def __init__(self, projector=None, protected=("main",)):
        self.objects: dict[str, bytes] = {}
        self.refs: dict[str, str] = {}
        self.attestation_log: list[str] = []          # append-only
        self.projector = projector or (lambda body: body)
        self.protected = set(protected)

    # ------------------------------------------------------------------ objects
    def _put(self, obj) -> str:
        data = canon(obj)
        h = hashlib.sha256(data).hexdigest()
        self.objects.setdefault(h, data)              # write-once
        return h

    def get(self, h: str):
        return json.loads(self.objects[h])

    def verify(self) -> list[str]:
        """Re-hash every object; return ids whose content no longer matches (tamper detection)."""
        return [h for h, data in self.objects.items() if hashlib.sha256(data).hexdigest() != h]

    def _entry(self, body, refs=(), derived_from=()):
        e = {"v": self._put({"t": "stmt", "body": body}), "sem": oid(self.projector(body))}
        if refs:
            e["refs"] = sorted(set(refs))
        if derived_from:
            e["from"] = sorted(set(derived_from))
        return e

    # ------------------------------------------------------------------ change sets
    def changeset(self, title, ops, rationale="", links=()):
        """Create (but do not apply) a change set. ops are dicts:
        {"op":"add","sid","body","refs"?, "from"?}
        {"op":"modify","sid","body","refs"?, "expect"?}     expect = stmt hash the author looked at
        {"op":"remove","sid","reason"?, "expect"?}
        {"op":"supersede","sids":[old...],"by":[{"sid","body","refs"?}...],"reason"?}   split / merge / replace
        """
        return self._put({"t": "cs", "title": title, "rationale": rationale, "ops": list(ops), "links": list(links)})

    def _apply_ops(self, entries, cs_id, fill_expect=False):
        """Return (new_entries, problems). Never mutates `entries`."""
        cs = self.get(cs_id)
        out, problems = dict(entries), []

        def live(sid):
            return sid in out and not out[sid].get("tomb")

        for n, op in enumerate(cs["ops"]):
            kind = op["op"]
            if kind == "add":
                if op["sid"] in out:
                    problems.append(f"op{n} add {op['sid']}: identity already exists" +
                                    (" (tombstoned - identities are never reused)" if out[op["sid"]].get("tomb") else ""))
                    continue
                out[op["sid"]] = self._entry(op["body"], op.get("refs", ()), op.get("from", ()))
            elif kind == "modify":
                if not live(op["sid"]):
                    problems.append(f"op{n} modify {op['sid']}: not a live statement")
                    continue
                if op.get("expect") and out[op["sid"]]["v"] != op["expect"]:
                    problems.append(f"op{n} modify {op['sid']}: statement changed since the change set was written")
                    continue
                prev = out[op["sid"]]
                out[op["sid"]] = self._entry(op["body"], op.get("refs", prev.get("refs", ())), prev.get("from", ()))
            elif kind == "remove":
                if not live(op["sid"]):
                    problems.append(f"op{n} remove {op['sid']}: not a live statement")
                    continue
                if op.get("expect") and out[op["sid"]]["v"] != op["expect"]:
                    problems.append(f"op{n} remove {op['sid']}: statement changed since the change set was written")
                    continue
                out[op["sid"]] = {"tomb": True, "last": out[op["sid"]]["v"], "by": [], "reason": op.get("reason", "")}
            elif kind == "supersede":
                olds, news = op["sids"], op["by"]
                bad = [s for s in olds if not live(s)] + [x["sid"] for x in news if x["sid"] in out and x["sid"] not in olds]
                if bad:
                    problems.append(f"op{n} supersede: not applicable for {bad}")
                    continue
                new_ids = [x["sid"] for x in news]
                for s in olds:
                    if s in new_ids:
                        continue                      # the old identity survives as one of the successors
                    out[s] = {"tomb": True, "last": out[s]["v"], "by": sorted(new_ids), "reason": op.get("reason", "")}
                for x in news:
                    out[x["sid"]] = self._entry(x["body"], x.get("refs", ()), olds)
            else:
                problems.append(f"op{n}: unknown op {kind}")
        return out, problems

    @staticmethod
    def dangling(entries):
        """(sid, ref) pairs where a live statement depends on a statement that is absent or tombstoned."""
        out = []
        for sid, e in sorted(entries.items()):
            if e.get("tomb"):
                continue
            for r in e.get("refs", []):
                tgt = entries.get(r)
                if tgt is None or tgt.get("tomb"):
                    out.append((sid, r))
        return out

    # ------------------------------------------------------------------ revisions / branches
    def _commit(self, parents, entries, changesets, meta):
        return self._put({"t": "rev", "parents": list(parents), "entries": entries,
                          "changesets": list(changesets), "meta": meta})

    def init(self, branch, statements, message="", git=(), author=""):
        """Root revision. statements: {sid: body} or {sid: (body, refs)}."""
        entries = {}
        for sid, v in statements.items():
            body, refs = v if isinstance(v, tuple) else (v, ())
            entries[sid] = self._entry(body, refs)
        if self.dangling(entries):
            raise PreconditionFailed(f"dangling dependencies: {self.dangling(entries)}")
        rev = self._commit([], entries, [], {"message": message, "author": author, "git": list(git)})
        self.refs[branch] = rev
        return rev

    def branch(self, name, from_ref):
        if name in self.refs:
            raise StoreError(f"branch {name} exists")
        self.refs[name] = self.resolve_ref(from_ref)
        return self.refs[name]

    def resolve_ref(self, ref):
        return self.refs.get(ref, ref)

    def apply(self, branch, cs_id, author="", message="", git=()):
        """Apply one change set atomically to a non-protected branch -> one new revision."""
        if branch in self.protected:
            raise VerificationRequired(f"'{branch}' is protected: changes arrive only by verified merge")
        head = self.refs[branch]
        before = self.get(head)["entries"]
        entries, problems = self._apply_ops(before, cs_id)
        problems += [f"{a} depends on {b}, which this change set removes or never defines"
                     for a, b in self.dangling(entries) if (a, b) not in self.dangling(before)]
        if problems:
            raise PreconditionFailed("; ".join(problems))
        rev = self._commit([head], entries, [cs_id],
                           {"message": message or self.get(cs_id)["title"], "author": author, "git": list(git)})
        self.refs[branch] = rev
        return rev

    def entries(self, ref):
        return self.get(self.resolve_ref(ref))["entries"]

    def checkout(self, ref, include_tombstones=False):
        """Exact reconstruction of a revision: {sid: body}."""
        out = {}
        for sid, e in self.entries(ref).items():
            if e.get("tomb"):
                if include_tombstones:
                    out[sid] = {"__tombstone__": True, "superseded_by": e["by"], "reason": e["reason"],
                                "last_body": self.get(e["last"])["body"]}
            else:
                out[sid] = self.get(e["v"])["body"]
        return out

    def ancestors(self, ref):
        """{rev: depth-from-root-ish generation} for rev and all its ancestors."""
        start, seen, stack = self.resolve_ref(ref), {}, []
        order = []
        stack.append(start)
        while stack:
            r = stack.pop()
            if r in seen:
                continue
            seen[r] = None
            order.append(r)
            stack.extend(self.get(r)["parents"])
        gen = {}

        def g(r):
            if r not in gen:
                ps = self.get(r)["parents"]
                gen[r] = 0 if not ps else 1 + max(g(p) for p in ps)
            return gen[r]
        for r in order:
            g(r)
        return gen

    def merge_base(self, a, b):
        ga, gb = self.ancestors(a), self.ancestors(b)
        common = set(ga) & set(gb)
        if not common:
            return None
        return max(common, key=lambda r: (ga[r], r))

    # ------------------------------------------------------------------ diff
    @staticmethod
    def _semkey(e):
        if e is None:
            return None
        return ("tomb", tuple(e["by"])) if e.get("tomb") else ("live", e["sem"])

    @staticmethod
    def _state(e):
        if e is None:
            return "absent"
        return "tomb" if e.get("tomb") else "live"

    def diff(self, a, b):
        """Structural + projection diff from revision a to revision b."""
        ea, eb = self.entries(a), self.entries(b)
        d = {k: [] for k in ("added", "removed", "superseded", "modified_semantic", "modified_nonsemantic",
                             "refs_changed", "unchanged", "attention")}
        for sid in sorted(set(ea) | set(eb)):
            x, y = ea.get(sid), eb.get(sid)
            sx, sy = self._state(x), self._state(y)
            if sx != "live" and sy == "live":
                d["added"].append(sid)
            elif sx == "live" and sy == "tomb":
                (d["superseded"] if y["by"] else d["removed"]).append(sid)
            elif sx == "live" and sy == "live":
                if x["sem"] != y["sem"]:
                    d["modified_semantic"].append(sid)
                elif x["v"] != y["v"]:
                    d["modified_nonsemantic"].append(sid)
                else:
                    d["unchanged"].append(sid)
                if x.get("refs", []) != y.get("refs", []):
                    d["refs_changed"].append(sid)
        touched = set(d["modified_semantic"]) | set(d["removed"]) | set(d["superseded"])
        for sid in d["unchanged"] + d["modified_nonsemantic"]:
            hit = sorted(set(eb[sid].get("refs", [])) & touched)
            if hit:
                d["attention"].append({"sid": sid, "depends_on_changed": hit})
        return d

    # ------------------------------------------------------------------ three-way merge
    def merge3(self, base, ours, theirs):
        """Pure function: returns {"entries", "conflicts", "attention"}; nothing is written to a branch."""
        eb = self.entries(base) if base else {}
        eo, et = self.entries(ours), self.entries(theirs)
        merged, conflicts, attention = {}, [], []
        changed_o, changed_t = set(), set()
        for sid in sorted(set(eb) | set(eo) | set(et)):
            b, o, t = eb.get(sid), eo.get(sid), et.get(sid)
            # "changed" for the attention check means SEMANTICALLY changed: a citation re-pin that touches
            # every statement must not count as "the author re-examined it"
            if self._semkey(o) != self._semkey(b):
                changed_o.add(sid)
            if self._semkey(t) != self._semkey(b):
                changed_t.add(sid)
            if o == t:
                res = o
            elif o == b:
                res = t
            elif t == b:
                res = o
            else:                                       # both sides changed it, differently
                so, st = self._state(o), self._state(t)
                if b is None:
                    conflicts.append({"type": "add-add", "sids": [sid],
                                      "detail": "both sides introduced this identity with different content"})
                elif so == "live" and st == "live":
                    if o["v"] == t["v"]:                # same body, only refs/lineage differ
                        res = dict(o)
                        res["refs"] = sorted(set(o.get("refs", [])) | set(t.get("refs", [])))
                        if not res["refs"]:
                            res.pop("refs")
                        merged[sid] = res
                        continue
                    semantic = not (o["sem"] == t["sem"])
                    conflicts.append({"type": "same-statement", "sids": [sid], "semantic": semantic,
                                      "detail": "both sides modified the statement" if semantic else
                                                "both sides changed only non-semantic parts (e.g. evidence) differently"})
                elif so == "tomb" and st == "tomb":
                    if o["by"] or t["by"]:
                        conflicts.append({"type": "identity", "sids": [sid], "ours_successors": o["by"],
                                          "theirs_successors": t["by"],
                                          "detail": "both sides retired the statement with different successors"})
                    else:                               # both plainly removed (reasons differ): keep ours
                        res = o
                        merged[sid] = res
                        continue
                else:
                    tomb = o if so == "tomb" else t
                    conflicts.append({"type": "identity" if tomb["by"] else "modify-vs-remove", "sids": [sid],
                                      "successors": tomb["by"],
                                      "detail": "one side modified the statement, the other " +
                                                ("superseded it (split/merge/replace)" if tomb["by"] else "removed it")})
                res = o                                 # placeholder so later checks can run
            if res is not None:
                merged[sid] = res
        # dependency checks on the merged result - possible only because refs are declared
        pre = set(self.dangling(eo)) | set(self.dangling(et))
        for sid, r in self.dangling(merged):
            if (sid, r) in pre:
                continue                                # already broken on one side: not caused by the merge
            conflicts.append({"type": "dependency-removed", "sids": [sid, r],
                              "successors": (merged.get(r) or {}).get("by", []),
                              "detail": f"{sid} depends on {r}, which is removed/superseded in the merge result"})
        for sid, e in sorted(merged.items()):
            if e.get("tomb"):
                continue
            for r in e.get("refs", []):
                tgt = merged.get(r)
                if tgt is None or tgt.get("tomb"):
                    continue
                if (sid in changed_o and r in changed_t and sid not in changed_t) or \
                   (sid in changed_t and r in changed_o and sid not in changed_o) or \
                   (sid not in changed_o | changed_t and r in changed_o | changed_t):
                    attention.append({"type": "dependency-changed", "sids": [sid, r],
                                      "detail": f"{sid} was not re-examined against the change to {r}"})
        return {"entries": merged, "conflicts": conflicts, "attention": attention}

    def merge(self, into, source, verification=None, author="", message="", git=()):
        """Merge branch `source` into branch `into`. A protected target needs verification evidence
        (opaque record produced by ANOTHER system) - the store only checks that it is present and names a result."""
        o, t = self.refs[into], self.resolve_ref(source)
        base = self.merge_base(o, t)
        res = self.merge3(base, o, t)
        if res["conflicts"]:
            raise MergeConflict(res)
        if into in self.protected:
            if not verification or verification.get("result") != "pass":
                raise VerificationRequired(f"merge into '{into}' needs passing verification evidence")
        csets = []
        for r in self._chain(t, base):
            csets.extend(self.get(r)["changesets"])
        meta = {"message": message or f"merge {source} into {into}", "author": author, "git": list(git),
                "merged_branch": source, "attention": res["attention"]}
        if verification:
            meta["verification"] = verification
        rev = self._commit([o, t], res["entries"], csets, meta)
        self.refs[into] = rev
        return rev

    def _chain(self, tip, stop):
        """First-parent chain from just after `stop` to `tip` (oldest first)."""
        out, r = [], tip
        while r and r != stop:
            out.append(r)
            ps = self.get(r)["parents"]
            r = ps[0] if ps else None
        return out[::-1]

    # ------------------------------------------------------------------ rebase (replay change sets)
    def rebase(self, branch, onto):
        """Replay the branch's change sets, one by one, on top of `onto`. Each modify/remove is checked
        against the statement version its author saw. Raises RebaseConflict naming the change set."""
        tip, target = self.refs[branch], self.resolve_ref(onto)
        base = self.merge_base(tip, target)
        chain = self._chain(tip, base)
        head, new = target, []
        for r in chain:
            rev = self.get(r)
            parent_entries = self.get(rev["parents"][0])["entries"]
            for cs_id in rev["changesets"]:
                cs = self.get(cs_id)
                ops = []
                for op in cs["ops"]:
                    op = dict(op)
                    if op["op"] in ("modify", "remove") and not op.get("expect"):
                        seen = parent_entries.get(op["sid"])
                        if seen and not seen.get("tomb"):
                            op["expect"] = seen["v"]
                    ops.append(op)
                pinned = self._put({**cs, "ops": ops})
                onto_entries = self.get(head)["entries"]
                entries, problems = self._apply_ops(onto_entries, pinned)
                problems += [f"{a} depends on {b}, which no longer exists on the new base"
                             for a, b in self.dangling(entries) if (a, b) not in self.dangling(onto_entries)]
                if problems:
                    raise RebaseConflict(cs_id, cs["title"], problems)
                head = self._commit([head], entries, [cs_id], {**rev["meta"], "rebased_from": r})
                new.append(head)
        self.refs[branch] = head
        return new

    # ------------------------------------------------------------------ history
    def history(self, sid, ref):
        """Events for one identity along the first-parent chain ending at ref (oldest first)."""
        chain = self._chain(self.resolve_ref(ref), None)
        events, prev = [], None
        for r in chain:
            rev = self.get(r)
            e = rev["entries"].get(sid)
            if e != prev:
                if prev is None:
                    kind = "added"
                elif e.get("tomb"):
                    kind = "superseded" if e["by"] else "removed"
                elif prev.get("tomb"):
                    kind = "revived"
                elif e["sem"] != prev["sem"]:
                    kind = "modified"
                elif e["v"] != prev["v"]:
                    kind = "modified-nonsemantic"
                else:
                    kind = "links-changed"
                ev = {"rev": r, "event": kind, "changesets": rev["changesets"], "message": rev["meta"].get("message", "")}
                if len(rev["parents"]) > 1:
                    ev["via_merge_of"] = rev["parents"][1]
                if e.get("tomb"):
                    ev["superseded_by"] = e["by"]
                if e.get("from"):
                    ev["derived_from"] = e["from"]
                events.append(ev)
                prev = e
        return events

    def successors(self, sid, ref):
        """Follow supersession links to the statements that are live at ref."""
        entries, out, todo, seen = self.entries(ref), [], [sid], set()
        while todo:
            s = todo.pop()
            if s in seen:
                continue
            seen.add(s)
            e = entries.get(s)
            if e is None:
                continue
            if e.get("tomb"):
                todo.extend(e["by"])
            else:
                out.append(s)
        return sorted(out)

    def body_at(self, sid, ref):
        e = self.entries(ref).get(sid)
        if e is None:
            return None
        return self.get(e["last"] if e.get("tomb") else e["v"])["body"]

    # ------------------------------------------------------------------ links to git / verification
    def revisions_for_git(self, sha):
        """All revisions and attestations that mention a git commit."""
        out = []
        for h, data in self.objects.items():
            o = json.loads(data)
            if o.get("t") == "rev":
                links = list(o["meta"].get("git", []))
                v = o["meta"].get("verification")
                if v:
                    links += v.get("git", [])
                for l in links:
                    if l.get("sha") == sha:
                        out.append({"kind": "revision", "id": h, "role": l.get("role")})
            elif o.get("t") == "att":
                for l in o.get("git", []):
                    if l.get("sha") == sha:
                        out.append({"kind": "attestation", "id": h, "role": l.get("role"), "result": o["result"]})
        return sorted(out, key=lambda x: (x["kind"], x["id"]))

    def attest(self, rev, sids, result, git, verifier, note=""):
        """Record verification evidence about statements of an EXISTING revision. Creates no revision and
        moves no branch: this is how 'a bug fix restored specified behavior' is recorded."""
        rev = self.resolve_ref(rev)
        entries = self.get(rev)["entries"]
        missing = [s for s in sids if s not in entries or entries[s].get("tomb")]
        if missing:
            raise StoreError(f"cannot attest: not live in {rev[:8]}: {missing}")
        a = self._put({"t": "att", "rev": rev, "statements": {s: entries[s]["v"] for s in sids},
                       "result": result, "git": list(git), "verifier": verifier, "note": note,
                       "seq": len(self.attestation_log)})
        self.attestation_log.append(a)
        return a

    def attestations(self, sid=None):
        out = [dict(self.get(a), id=a) for a in self.attestation_log]
        return [a for a in out if sid is None or sid in a["statements"]]

    # ------------------------------------------------------------------ persistence
    def save(self, path):
        Path(path).write_text(json.dumps({
            "objects": {h: d.decode("utf-8") for h, d in sorted(self.objects.items())},
            "refs": self.refs, "attestation_log": self.attestation_log}, ensure_ascii=False, indent=0))

    @classmethod
    def load(cls, path, projector=None, protected=("main",)):
        raw = json.loads(Path(path).read_text())
        s = cls(projector=projector, protected=protected)
        s.objects = {h: d.encode("utf-8") for h, d in raw["objects"].items()}
        s.refs, s.attestation_log = raw["refs"], raw["attestation_log"]
        return s
