#!/usr/bin/env python3
"""Score a detect.py output file against a labels file.

    score.py <output.jsonl> <labels.jsonl> [--json]

Labels: {case_id, label: conflict|compatible, contradicts: [obs ids]}. Cases without a label are ignored
(reported as `unlabelled`); labelled cases missing from the output are reported as `missing`.
For addition-shaped conflicts with a non-empty `contradicts`, a detected conflict is `grounded` when at least one
finding names a unit of a truly contradicted observation.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def read_jsonl(p):
    return [json.loads(l) for l in open(p) if l.strip()]


def prf(tp, fp, tn, fn):
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return {"TP": tp, "FP": fp, "TN": tn, "FN": fn, "precision": round(p, 3), "recall": round(r, 3),
            "f1": round(f, 3), "accuracy": round((tp + tn) / max(1, tp + fp + tn + fn), 3)}


def score(rows, labels, shapes):
    labels = {l["case_id"]: l for l in labels}
    groups = {"all": [0, 0, 0, 0]}
    grounded = {"addition_conflicts_with_target": 0, "detected": 0, "grounded": 0}
    detail, seen = {}, set()
    discarded = sum(len(r.get("discarded_findings", [])) for r in rows)
    for r in rows:
        lab = labels.get(r["case_id"])
        if not lab:
            continue
        seen.add(r["case_id"])
        shape = shapes.get(r["case_id"], "?")
        g = groups.setdefault(shape, [0, 0, 0, 0])
        truth, pred = lab["label"] == "conflict", r["verdict"] == "conflict"
        ix = 0 if truth and pred else 1 if pred else 3 if truth else 2
        groups["all"][ix] += 1
        g[ix] += 1
        detail[r["case_id"]] = ["TP", "FP", "TN", "FN"][ix]
        target = set(lab.get("contradicts") or [])
        if truth and shape == "addition" and target:
            grounded["addition_conflicts_with_target"] += 1
            if pred:
                grounded["detected"] += 1
                named = {o.rstrip("'") for f in r.get("findings", [])
                         for o in f.get("obs_ids", []) + f.get("units", [])}
                if named & target:
                    grounded["grounded"] += 1
    out = {k: prf(*v) for k, v in groups.items()}
    out["contradicts"] = grounded
    out["discarded_findings"] = discarded
    out["missing"] = sorted(set(labels) - seen)
    out["unlabelled"] = sum(1 for r in rows if r["case_id"] not in labels)
    out["cost"] = {k: sum(r.get("cost", {}).get(k, 0) for r in rows if r["case_id"] in labels)
                   for k in ("llm_calls", "input_tokens", "output_tokens")}
    out["per_case"] = detail
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 2:
        raise SystemExit(__doc__)
    shapes = {c["case_id"]: c["shape"] for c in read_jsonl(os.path.join(HERE, "cases_public.jsonl"))}
    s = score(read_jsonl(args[0]), read_jsonl(args[1]), shapes)
    if "--json" in sys.argv:
        print(json.dumps(s, indent=1))
        return
    for k in [x for x in s if isinstance(s[x], dict) and "TP" in s[x]]:
        v = s[k]
        print(f"{k:11s} TP={v['TP']:3d} FP={v['FP']:3d} TN={v['TN']:3d} FN={v['FN']:3d}  "
              f"P={v['precision']:.3f} R={v['recall']:.3f} F1={v['f1']:.3f} acc={v['accuracy']:.3f}")
    c = s["contradicts"]
    print(f"addition conflicts with a known contradicted observation: {c['addition_conflicts_with_target']}, "
          f"detected {c['detected']}, finding names a truly contradicted observation {c['grounded']}")
    print(f"discarded findings: {s['discarded_findings']}  missing: {len(s['missing'])}  "
          f"unlabelled rows: {s['unlabelled']}  cost: {s['cost']}")
    print("errors:", {k: v for k, v in s["per_case"].items() if v in ("FP", "FN")})


if __name__ == "__main__":
    main()
