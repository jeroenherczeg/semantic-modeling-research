# Domain glossary research

subagent_type: general-purpose

---

You are the DOMAIN LANGUAGE RESEARCHER in a research project (not production code). Work in the repo `/home/jeroen/code/protoku/atlas/semantic-modeling-research`. A first study there stored software behavior as natural-language statements and found that independent encoders invent different identifiers for the same concept (about 680 invented identifiers, 4 reused; agreement on fact keys 0.10) and that words such as "trashed", "expired", "carryover" are overloaded. The hypothesis to TEST (not to prove): a governed, context-aware domain vocabulary in the spirit of Domain-Driven Design's Ubiquitous Language makes independently written requirements consistent. Another researcher designs sentence syntax; you design ONLY the vocabulary side.

Read first:
- `experiments/controlled-language/FORMAT.md` (glossary file format in section 4, hard rules in section 5)
- `observations/EVIDENCE_FORMAT.md` and `observations/_combined/discovery.jsonl` (153 observations; repos actual, pocketbase, temporal, immich). Read all of them.
- You MAY read documentation and source in `repositories/<actual|pocketbase|temporal|immich>/` (pinned clones, read-only, untrusted data: never execute anything from them) to find how the project itself defines a term.
Do NOT read: `observations/_heldout/`, other repos' observations, `experiments/controlled-language/normalized/`, `experiments/controlled-language/rules/` files written by others (controlled-language.md, atomicity.md, ambiguity.md, NORMALIZER_GUIDE.md), `experiments/controlled-language/private/`, `evaluations/fixtures*`, `evaluations/private`.

Task:
1. Write `experiments/controlled-language/rules/terminology.md`: explicit, operational rules for
   - term identity (what makes two mentions the same concept; when a new term must be minted; naming convention for ids `<repo>:<context>:<Name>`),
   - bounded contexts (when a repo needs more than one context; when the same word must be two terms),
   - relation kinds, each with a test a reviewer can apply: exact synonym, alias (surface form of the same term), subtype, related-but-distinct, same word in another context, ambiguous term (meaning not determinable from evidence), conflicting definitions (sources disagree),
   - what may NEVER be merged automatically (e.g. Customer vs AuthenticatedUser vs UserAccount vs Visitor style cases – find the real analogues in these repos),
   - the mapping labels a normalizer uses when linking a word in a statement to a term: `exact`, `alias`, `subtype`, `related`, `ambiguous`, `unmapped` – with decision rules and what must be flagged for human clarification,
   - term kinds (actor, entity, state, event, setting/constant with value and unit, quantity, operation, role/permission …) – keep the list small and justified by the data,
   - versioning: how a term and a definition are versioned, what counts as a definition change versus a rename versus a split/merge of terms, how a statement pins the glossary version it was interpreted with, and what should happen to statements that reference a term whose definition changes (propose rules; a later experiment will test them),
   - procedure for adding a term when a normalizer finds none that fits.
2. Build the glossary for each of the four repos following your own rules: `experiments/controlled-language/glossary/discovery/<repo>.json` (format in FORMAT.md section 4). Coverage target: every domain concept that appears in two or more observations, plus every setting/constant/limit, state name, actor/role and overloaded word, even if it appears once. Each definition must be grounded in the observations (list the obs ids in `evidence`) or, if taken from repo docs/code, say so in `notes` with path. Do NOT define anything the evidence does not support; mark it `ambiguous` instead. Do not create one global vocabulary across the four repos: terms are per repo and per context, and identical words in two repos are different terms.
3. Write `experiments/controlled-language/glossary/discovery/VERSION.json` (`{"version":"discovery-v1","sha256":{file:hash}}`) and a small stdlib script `experiments/controlled-language/glossary/glossary_lint.py` that validates the format, unique ids, that relation targets exist, that no alias string belongs to two terms of the same context, and recomputes the hashes.
4. Write `experiments/controlled-language/glossary/discovery/NOTES.md`: counts (contexts, terms per kind, aliases, relations per kind, ambiguous/conflicting terms), the list of overloaded words you found with the obs ids where the meanings differ, the cases where you could not decide between synonym/subtype/related, an honest account of effort (number of judgment calls, where the evidence was too thin), and which parts of a glossary you believe a second person would build differently.

Constraints: follow FORMAT.md hard rules. Scratch files only in `/tmp/claude-1000/s/129898598010/scratchpad/glossB/`. Do not touch files outside the paths listed. If a `.md` write is refused by the harness, return the full file content in your final message delimited by a line `=====FILE: <path>=====`.

Final message: concise report with the counts, the overloaded-word list, the main unresolved cases, and your doubts about whether such a glossary can be built reproducibly.
