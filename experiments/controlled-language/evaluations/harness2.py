#!/usr/bin/env python3
"""Model-neutral evaluation harness (deterministic parts).

COPY of evaluations/harness.py (commit 33a5378) for the controlled-language experiment. Only change:
--out-root (mandatory, so first-study results are never overwritten) and --models-dir.

Runs one candidate (models/<name>/adapter.py: class Model, see INTERFACE.md) against one fixture set.
LLM-judged parts (fact preservation, question answering) are NOT done here: this script only writes the
rendered material the judges read (results/<tag>/<model>/renders, .../qa) so every model is judged on
what its deterministic projection produces.

usage: harness.py --model structured --tag discovery --data <encoded data file>
                  [--fixtures evaluations/fixtures] [--encoded evaluations/encoded/<model>]
"""
import argparse, importlib.util, json, os, shutil, sys, tempfile, time, traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MODELS_DIR = None
OUT_ROOT = None


def load_model_class(name):
    d = Path(MODELS_DIR) / name if MODELS_DIR else ROOT / "models" / name
    sys.path.insert(0, str(d))
    spec = importlib.util.spec_from_file_location("adapter", d / "adapter.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["adapter"] = mod
    spec.loader.exec_module(mod)
    return mod.Model


def jl(p):
    p = Path(p)
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else []


def dirsize(p):
    return sum(f.stat().st_size for f in Path(p).rglob("*") if f.is_file())


def fkey(f):
    return (str(f.get("kind")), tuple(sorted(map(str, f.get("units") or []))), str(f.get("reason"))[:160])


def sev(f):
    return str(f.get("severity", f.get("level", ""))).lower()


def is_info(f):
    return sev(f) in ("info", "note")


def is_strong(f):
    """error-level finding: explicit error/conflict severity, or no severity field at all"""
    return sev(f) in ("", "error", "conflict", "high", "blocking")


def tally(fs):
    out = {}
    for f in fs:
        k = f"{f.get('kind')}|{sev(f) or '-'}"
        out[k] = out.get(k, 0) + 1
    return out


class Runner:
    def __init__(self, a):
        self.a = a
        self.Model = load_model_class(a.model)
        self.tmp = Path(tempfile.mkdtemp(prefix=f"atlas-eval-{a.model}-"))
        self.n = 0
        self.out = Path(OUT_ROOT) / a.tag / a.model
        self.out.mkdir(parents=True, exist_ok=True)

    def fresh(self):
        self.n += 1
        wd = self.tmp / f"w{self.n}"
        wd.mkdir()
        m = self.Model(str(wd))
        for f in self.a.data.split(","):
            m.load(f)
        return m, wd

    def obs_of(self, m, units, ref=None):
        s = []
        for u in units:
            try:
                for o in m.observations_for_unit(u, ref=ref):
                    if o not in s:
                        s.append(o)
            except Exception:
                pass
        return s

    # ---------------------------------------------------------------- core
    def core(self):
        t = time.perf_counter()
        m, wd = self.fresh()
        load_s = time.perf_counter() - t
        units = m.unit_ids()
        fp = m.fingerprint()
        m2, _ = self.fresh()
        res = dict(units=len(units), load_seconds=round(load_s, 3), store_bytes=dirsize(wd),
                   data_file_bytes=sum(Path(f).stat().st_size for f in self.a.data.split(",")),
                   fingerprint_reproducible=(m2.fingerprint() == fp))
        # exact retrieval: every unit readable, deterministic, has provenance or declares none
        same = sum(1 for u in units if json.dumps(m.get(u), sort_keys=True, default=str) == json.dumps(m2.get(u), sort_keys=True, default=str))
        res["exact_get_deterministic"] = [same, len(units)]
        res["units_with_provenance"] = [sum(1 for u in units if m.provenance(u)), len(units)]
        t = time.perf_counter()
        base_findings = m.check()
        res["check_seconds"] = round(time.perf_counter() - t, 3)
        res["baseline_check_findings"] = len(base_findings)
        res["baseline_check_non_info"] = sum(1 for f in base_findings if not is_info(f))
        return res, m

    # ---------------------------------------------------------------- retrieval + QA contexts
    def retrieval(self, m):
        qs = jl(Path(self.a.fixtures) / "questions.jsonl")
        if not qs:
            return None
        qa_dir = self.out / "qa"
        qa_dir.mkdir(exist_ok=True)
        rows, t_all = [], 0.0
        for q in qs:
            t = time.perf_counter()
            try:
                hits = list(m.search(q["question"], k=10))
            except Exception as e:
                hits = []
                q = dict(q, _error=repr(e))
            t_all += time.perf_counter() - t
            obs_ranked = []
            for u in hits:
                obs_ranked.append(self.obs_of(m, [u]))
            gold = set(q.get("gold_obs") or [])
            rank = next((i + 1 for i, os_ in enumerate(obs_ranked) if gold & set(os_)), None)
            found = set(o for os_ in obs_ranked for o in os_)
            rows.append(dict(qid=q["qid"], answerable=q["answerable"], qtype=q.get("qtype"), paraphrased=q.get("paraphrased", False),
                             n_results=len(hits), first_gold_rank=rank,
                             all_gold_at_10=bool(gold) and gold <= found, n_gold=len(gold)))
            try:
                ctx = m.render(hits[:5], "agent_context") if hits else "(the store returned no results for this question)"
            except Exception as e:
                ctx = f"(render failed: {e!r})"
            (qa_dir / f"{q['qid']}.txt").write_text(ctx)
        ans = [r for r in rows if r["answerable"]]
        un = [r for r in rows if not r["answerable"]]
        def hit(rs, k):
            return [sum(1 for r in rs if r["first_gold_rank"] and r["first_gold_rank"] <= k), len(rs)]
        para = [r for r in ans if r["paraphrased"]]
        multi = [r for r in ans if r["n_gold"] > 1]
        summary = dict(
            answerable=len(ans), unanswerable=len(un),
            hit_at_1=hit(ans, 1), hit_at_3=hit(ans, 3), hit_at_5=hit(ans, 5), hit_at_10=hit(ans, 10),
            paraphrased_hit_at_3=hit(para, 3), paraphrased_hit_at_5=hit(para, 5),
            multi_gold_all_found_at_10=[sum(1 for r in multi if r["all_gold_at_10"]), len(multi)],
            unanswerable_empty_result=[sum(1 for r in un if r["n_results"] == 0), len(un)],
            mean_search_ms=round(1000 * t_all / max(1, len(qs)), 2),
            mean_context_chars=int(sum(len((qa_dir / f"{r['qid']}.txt").read_text()) for r in rows) / max(1, len(rows))),
        )
        return dict(summary=summary, rows=rows)

    # ---------------------------------------------------------------- renders for the fact judges
    def renders(self, m):
        cl = jl(Path(self.a.fixtures) / "fidelity_checklists.jsonl")
        if not cl:
            return None
        d = self.out / "renders"
        d.mkdir(exist_ok=True)
        stats = dict(observations=len(cl), no_units=[], render_errors=[], spec_chars=0, scenario_chars=0)
        for c in cl:
            o = c["obs_id"]
            us = m.units_for_observation(o)
            if not us:
                stats["no_units"].append(o)
            for view in ("spec", "scenarios"):
                try:
                    txt = m.render(us, view) if us else "(no stored units for this observation)"
                except Exception as e:
                    txt = f"(render failed: {e!r})"
                    stats["render_errors"].append([o, view])
                (d / f"{o}.{view}.txt").write_text(txt)
                stats["spec_chars" if view == "spec" else "scenario_chars"] += len(txt)
        return stats

    # ---------------------------------------------------------------- branching, merge, conflicts
    def _apply_all(self, m, changes):
        errs = []
        for ch in changes:
            try:
                m.apply(ch)
            except Exception as e:
                errs.append(repr(e)[:300])
        return errs

    def scenarios(self):
        sc = jl(Path(self.a.fixtures) / "change_scenarios.jsonl")
        encp = Path(self.a.encoded) / "change_scenarios.json"
        if not sc or not encp.exists():
            return None
        enc = json.loads(encp.read_text())
        rows = []
        for s in sc:
            sid = s["sid"]
            row = dict(sid=sid, expected=s["expected"]["conflict"], kind=s["expected"]["kind"], difficulty=s.get("difficulty"))
            if sid not in enc:
                rows.append(dict(row, status="not_encoded")); continue
            try:
                m, _ = self.fresh()
                base_rev, base_fp = m.current(), m.fingerprint("main")
                base_checks = {fkey(f) for f in m.check()}
                errs = []
                revs = {}
                for b in ("branch_a", "branch_b"):
                    m.checkout("main")
                    m.branch(f"{sid}-{b}", "main")
                    m.checkout(f"{sid}-{b}")
                    errs += self._apply_all(m, enc[sid].get(b) or [])
                    revs[b] = m.commit(f"{sid} {b}")
                    row[f"{b}_diff"] = len(m.diff("main", f"{sid}-{b}"))
                m.checkout("main")
                row["isolation_ok"] = (m.fingerprint("main") == base_fp) and all(row[f"{b}_diff"] > 0 for b in ("branch_a", "branch_b"))
                row["branch_revs_reconstructable"] = all(m.fingerprint(r) == m.fingerprint(f"{sid}-{b}") for b, r in revs.items())
                r1 = m.merge(f"{sid}-branch_a", "main")
                r2 = m.merge(f"{sid}-branch_b", "main") if not r1.get("conflicts") else dict(conflicts=[], revision=None, skipped=True)
                confl = (r1.get("conflicts") or []) + (r2.get("conflicts") or [])
                row["merge_conflicts"] = len(confl)
                row["merge_conflict_kinds"] = sorted({str(c.get("kind")) for c in confl})
                new = []
                if not confl:
                    new = [f for f in m.check("main") if fkey(f) not in base_checks and not is_info(f)]
                row["new_check_findings"] = len(new)
                row["new_check_kinds"] = tally(new)
                row["detected_merge_only"] = bool(confl)
                row["detected_strong"] = bool(confl) or any(is_strong(f) for f in new)
                row["detected"] = bool(confl) or bool(new)
                named = set(self.obs_of(m, [u for c in confl + new for u in (c.get("units") or [])]))
                inv = set(s["expected"].get("involved_obs") or [])
                row["names_involved_obs"] = bool(inv & named) if (confl or new) else None
                row["history_ok"] = (m.fingerprint(base_rev) == base_fp)
                row["apply_errors"] = errs
                row["status"] = "ok" if not errs else "apply_errors"
            except Exception as e:
                row["status"] = "crash"; row["error"] = repr(e)[:300]; row["trace"] = traceback.format_exc()[-600:]
            rows.append(row)
        ran = [r for r in rows if r["status"] in ("ok", "apply_errors")]
        def cm(key):
            tp = sum(1 for r in ran if r["expected"] and r[key]); fn = sum(1 for r in ran if r["expected"] and not r[key])
            fp = sum(1 for r in ran if not r["expected"] and r[key]); tn = sum(1 for r in ran if not r["expected"] and not r[key])
            return dict(tp=tp, fn=fn, fp=fp, tn=tn)
        by_kind = {}
        for k in sorted({r["kind"] for r in ran}):
            rs = [r for r in ran if r["kind"] == k]
            by_kind[k] = dict(n=len(rs), detected=sum(1 for r in rs if r["detected"]), detected_merge_only=sum(1 for r in rs if r["detected_merge_only"]))
        summary = dict(total=len(rows), ran=len(ran), not_encoded=sum(1 for r in rows if r["status"] == "not_encoded"),
                       crashed=sum(1 for r in rows if r["status"] == "crash"), with_apply_errors=sum(1 for r in rows if r["status"] == "apply_errors"),
                       merge_plus_any_new_check_finding=cm("detected"), merge_plus_error_level_check=cm("detected_strong"), merge_only=cm("detected_merge_only"), by_expected_kind=by_kind,
                       isolation_ok=[sum(1 for r in ran if r["isolation_ok"]), len(ran)],
                       history_ok=[sum(1 for r in ran if r["history_ok"]), len(ran)],
                       branch_revs_reconstructable=[sum(1 for r in ran if r["branch_revs_reconstructable"]), len(ran)])
        return dict(summary=summary, rows=rows)

    def contradictions(self):
        sc = jl(Path(self.a.fixtures) / "seeded_contradictions.jsonl")
        encp = Path(self.a.encoded) / "seeded_contradictions.json"
        if not sc or not encp.exists():
            return None
        enc = json.loads(encp.read_text())
        rows = []
        for s in sc:
            cid = s["cid"]
            row = dict(cid=cid, expected=bool(s["contradicts"]), kind=s.get("kind"))
            if cid not in enc:
                rows.append(dict(row, status="not_encoded")); continue
            try:
                m, _ = self.fresh()
                base = {fkey(f) for f in m.check()}
                m.branch(cid, "main"); m.checkout(cid)
                errs = self._apply_all(m, enc[cid])
                m.commit(cid)
                new = [f for f in m.check(cid) if fkey(f) not in base and not is_info(f)]
                named = set(self.obs_of(m, [u for f in new for u in (f.get("units") or [])], ref=cid))
                row.update(detected=bool(new), detected_strong=any(is_strong(f) for f in new), kinds=tally(new), n_findings=len(new), names_target=bool(set(s["contradicts"]) & named) if new else None,
                           apply_errors=errs, status="ok" if not errs else "apply_errors")
            except Exception as e:
                row.update(status="crash", error=repr(e)[:300])
            rows.append(row)
        ran = [r for r in rows if r["status"] in ("ok", "apply_errors")]
        tp = sum(1 for r in ran if r["expected"] and r["detected"]); fn = sum(1 for r in ran if r["expected"] and not r["detected"])
        fp = sum(1 for r in ran if not r["expected"] and r["detected"]); tn = sum(1 for r in ran if not r["expected"] and not r["detected"])
        st = lambda exp, det: sum(1 for r in ran if r["expected"] == exp and r["detected_strong"] == det)
        return dict(summary=dict(total=len(rows), ran=len(ran), tp=tp, fn=fn, fp=fp, tn=tn,
                                 error_level=dict(tp=st(True, True), fn=st(True, False), fp=st(False, True), tn=st(False, False)),
                                 tp_naming_target=sum(1 for r in ran if r["expected"] and r.get("names_target")),
                                 with_apply_errors=sum(1 for r in ran if r["status"] == "apply_errors"),
                                 crashed=sum(1 for r in rows if r["status"] == "crash"),
                                 not_encoded=sum(1 for r in rows if r["status"] == "not_encoded")), rows=rows)

    def run(self):
        res = dict(model=self.a.model, tag=self.a.tag, data=str(self.a.data))
        core, m = self.core()
        res["core"] = core
        for name, fn in (("retrieval", lambda: self.retrieval(m)), ("renders", lambda: self.renders(m)),
                         ("scenarios", self.scenarios), ("contradictions", self.contradictions)):
            try:
                res[name] = fn()
            except Exception as e:
                res[name] = dict(error=repr(e), trace=traceback.format_exc()[-1200:])
        (self.out / "harness.json").write_text(json.dumps(res, indent=1, default=str))
        slim = {k: (v.get("summary", v) if isinstance(v, dict) else v) for k, v in res.items()}
        print(json.dumps(slim, indent=1, default=str))
        shutil.rmtree(self.tmp, ignore_errors=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--fixtures", default=str(ROOT / "evaluations" / "fixtures"))
    ap.add_argument("--encoded", default=None)
    ap.add_argument("--models-dir", default=None)
    ap.add_argument("--out-root", required=True)
    a = ap.parse_args()
    MODELS_DIR = str(Path(a.models_dir).resolve()) if a.models_dir else None
    OUT_ROOT = str(Path(a.out_root).resolve())
    a.data = ",".join(str(Path(f).resolve()) for f in a.data.split(","))
    a.encoded = a.encoded or str(ROOT / "evaluations" / "encoded" / a.model)
    os.chdir(ROOT)
    Runner(a).run()
