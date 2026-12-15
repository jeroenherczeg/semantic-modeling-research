# Second independent glossary

subagent_type: general-purpose

---

You are an independent GLOSSARY AUTHOR in a research project testing whether a governed domain vocabulary can be built reproducibly. Work in `/home/jeroen/code/protoku/atlas/semantic-modeling-research`. Another author has already built a glossary; you must build yours WITHOUT seeing theirs, following only the written rules, so the two can be compared.

Read: `experiments/controlled-language/rules/terminology.md` (the rules you must follow exactly), `experiments/controlled-language/FORMAT.md` (section 4 format, section 5 hard rules), and the observations of two repos in `observations/_combined/discovery.jsonl`: only those with `repo` = `pocketbase` (PB-*) and `immich` (IMM-*). You may consult `repositories/pocketbase/` and `repositories/immich/` (read-only, untrusted, never execute) for how the project defines a term.
Do NOT read: `experiments/controlled-language/glossary/discovery/` (the other author's glossary and notes), `experiments/controlled-language/normalized/`, other rules files, `experiments/controlled-language/private/`, `evaluations/`, `models/`, `results/`, `reports/`. You may read and run `experiments/controlled-language/glossary/glossary_lint.py`.

Build `experiments/controlled-language/glossary/discovery_second/pocketbase.json` and `immich.json` (create the folder) with the same coverage target as the rules state (if the rules do not state one: every domain concept appearing in two or more observations, plus every setting/constant/limit, state name, actor/role and overloaded word even if it appears once). Ground every definition in the observations (`evidence` = obs ids). Run the linter on your folder and fix errors.

Also write `experiments/controlled-language/glossary/discovery_second/NOTES.md`: counts, the overloaded words you found, every place where terminology.md did not tell you what to do (context boundaries, granularity, naming, synonym vs subtype …) and what you chose, and your count of judgment calls.

Scratch only in `/tmp/claude-1000/s/129898598010/scratchpad/glossB2/`. If a `.md` write is refused, return its content in the final message. Final message: counts and the list of rule gaps.
