# Normalization rules and pilot

subagent_type: general-purpose

---

You are the NORMALIZATION RESEARCHER in a research project (not production code). Work in the repo `/home/jeroen/code/protoku/atlas/semantic-modeling-research`. A first study there concluded that verbatim natural-language statements are the best record of software behavior, but that independent encoders invent different identifiers and that nothing can detect contradictions between prose statements. The new hypothesis to TEST (not to prove): behavior is represented more consistently when observations are normalized into ATOMIC statements in a CONTROLLED sentence syntax. You design the controlled syntax and the decomposition rules. A different researcher handles domain vocabulary/glossary; you must NOT design a glossary.

Read first:
- `experiments/controlled-language/FORMAT.md` (mandatory output envelope and hard rules)
- `observations/EVIDENCE_FORMAT.md` and `observations/_combined/discovery.jsonl` (153 observations from 4 repos: actual, pocketbase, temporal, immich). Read ALL the claims (not only a sample) before fixing the rules.
- `reports/02-behavioral-primitives.md` (kinds of behavior found in the first study) – useful for knowing what is hard.
Do NOT read: `observations/_heldout/`, any other repo's observations, `experiments/controlled-language/private/`, `experiments/controlled-language/glossary/`, `evaluations/fixtures*`, `evaluations/private`. The rules must be developed from the discovery observations only.

Task, stage 1 (this run):
1. Design a controlled natural language for behavioral statements, starting from EARS-style patterns (Unconditional "The System MUST …"; Event-driven "WHEN <event>, the System MUST …"; State-dependent "WHILE <state>, …"; Conditional "IF <condition>, …"; Prohibition "The System MUST NOT …") and decide experimentally, on the real observations, which additional constructs are needed for: temporal requirements, concurrency, invariants, quantitative limits, exceptions, non-guarantees, eventual consistency, ordering constraints, idempotency, state transitions, authorization, decision tables/formulas, permissions ("MAY"), observed-but-unintended behavior, unknowns. Do not force behavior into a pattern if that loses meaning: define an explicit escape (`unpatterned` statement / residual text) and say when to use it.
2. Design the atomicity rule. Candidate: "one independently verifiable behavioral rule per statement" – semantic, not grammatical atomicity. Decide when to split, when NOT to split (a formula, a decision table, a state machine, a rule plus its inseparable condition), how siblings refer to each other (relations: exception-of, refines, depends-on, alternative-of, part-of … choose a small set), and how context shared by siblings is kept so each statement is still meaningful alone.
3. Decide how per-statement status (explicit/inferred/unknown; intended/observed/unclear), uncertainty notes and source conflicts of the observation are carried.
4. Decide the ambiguity rule: what the normalizer must flag instead of deciding (e.g. actor not named, "should", quantifier scope, whether two words mean the same thing, missing else-branch).
5. Term handling WITHOUT a glossary: statements keep the observation's own domain words (no renaming). In the `terms` field the normalizer assigns its own invented concept id to each domain noun phrase and keeps a `local_vocabulary.jsonl`. Give a short, concrete convention for forming ids, so an independent person would have a fair chance of choosing the same.
6. PILOT the rules on 32 observations (8 per repo, deliberately including the hardest kinds: formulas, tables, state machines, non-guarantees, unknowns, observations with source conflicts). Revise the rules where the pilot shows loss or awkwardness. Keep a log of what failed.
7. Write a mechanical linter `experiments/controlled-language/rules/lint.py` (stdlib only, run with `.venv/bin/python`): given a `statements.jsonl` + `observations.jsonl` + the source observation file it checks the FORMAT envelope, that every `source_spans` entry is an exact substring of the observation fields, that every observation has a record, and that each `text` conforms to the declared `pattern` (regex-level), printing counts.

Write these files (all under `experiments/controlled-language/`):
- `rules/controlled-language.md` – patterns with grammar, keywords, modality words and their exact meaning, 2+ real examples each, and an explicit list "cannot be expressed / use escape".
- `rules/atomicity.md` – split / do-not-split rules with real before/after examples, relation types, context carrying.
- `rules/ambiguity.md` – what must be flagged, how assumptions are recorded, status carrying, forbidden transformations (e.g. never turn observed behavior into MUST without marking intent).
- `rules/NORMALIZER_GUIDE.md` – step-by-step procedure that an OUTSIDER who has never seen your work can follow using only the four rules files + FORMAT.md; 4 fully worked examples (JSON) incl. one hard one; and how to normalize a single new claim that is an edit (modify/add) rather than a full observation.
- `rules/lint.py`
- `normalized/discovery/A/pilot_statements.jsonl`, `pilot_observations.jsonl`, `pilot_local_vocabulary.jsonl` (the 32 pilot observations, passing your linter)
- `normalized/discovery/A/PILOT_LOG.md` – which constructs were needed beyond EARS with counts, what could not be normalized safely, where you had to make assumptions, what you changed after the pilot, honest estimate of judgment calls per observation.

Constraints: follow the hard rules in FORMAT.md. This is research: record failures, do not hide them. Do not execute any code from `repositories/`. Use a uniquely named private temp folder under `/tmp/claude-1000/s/129898598010/scratchpad/normA/` for scratch files. Do not touch files outside the paths listed. If a `.md` write is refused by the harness, return the full content of that file in your final message, clearly delimited with a line `=====FILE: <path>=====`.

Final message: a concise report (patterns chosen with pilot counts, statements per observation in the pilot, share fully/partially/not normalizable, the main failure cases, and any open design doubts). A stage 2 request (normalize all 153) will follow later; do not start it now.
