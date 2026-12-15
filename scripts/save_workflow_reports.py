#!/usr/bin/env python3
"""Save every agent's final report from a workflow journal into one markdown file.
usage: save_workflow_reports.py <journal.jsonl> <dest.md>"""
import json, sys
out = []
for l in open(sys.argv[1]):
    d = json.loads(l)
    if d.get("type") == "result":
        out.append(f"\n\n---\n## agent result: {d.get('key')}\n\n{d.get('result')}")
open(sys.argv[2], "w").write("".join(out)); print(len(out), "reports")
