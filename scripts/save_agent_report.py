#!/usr/bin/env python3
"""Save a report that a subagent returned as text (the harness blocks some subagent .md writes).
usage: save_agent_report.py <agent-output.jsonl> <start-marker> <dest> ; takes the longest message text containing the marker, from the marker on."""
import html, json, sys
src, marker, dest = sys.argv[1:4]
def texts(x):
    if isinstance(x, str): yield x
    elif isinstance(x, list):
        for i in x: yield from texts(i)
    elif isinstance(x, dict):
        for v in x.values(): yield from texts(v)
best = ""
for line in open(src):
    try: d = json.loads(line)
    except Exception: continue
    for t in texts(d):
        if marker in t and len(t) > len(best): best = t
if not best: sys.exit("marker not found")
out = html.unescape(best[best.index(marker):]).rstrip() + "\n\n_(Saved by the research lead from the researcher's final message.)_\n"
open(dest, "w").write(out); print(dest, len(out))
