# Hidden conflict cases held-out

subagent_type: general-purpose

---

You are an independent FIXTURE AUTHOR in a research project on representing software behavior. Work in `/home/jeroen/code/protoku/atlas/semantic-modeling-research`. You write new test cases with HIDDEN expected outcomes for a conflict-detection experiment on held-out repositories. You must not look at any candidate system: do NOT read anything under `experiments/controlled-language/` (except the one output folder below), `models/`, `evaluations/encoded/`, `evaluations/adversarial/`, `results/`, and do not read `observations/_combined/`.

Base data: `observations/_heldout/sample.jsonl` – 90 accepted behavioral observations (field `claim`, plus `detail`, `uncertainty`, `conflicts`), 15 from each of six repos: calcom, outline, medusa, redis, fastapi, sentry. Treat the 15 claims of one repo as the accepted functional specification ("main") of that system. Use ONLY these 90 (not the larger `all.jsonl`).

Write 48 new synthetic cases, 8 per repo, exactly 4 `conflict` and 4 `compatible` per repo. Two shapes:
- `addition`: one proposed change (a new claim, op `add`, or a modification of one observation, op `modify` with the full new claim text) checked against the rest of main. `conflict` means: accepting it makes the specification contradict at least one OTHER existing observation that is not being modified (list them in `contradicts`).
- `two-branch`: branch `a` and branch `b` each make one change (add or modify, on DIFFERENT observations). Each change alone is consistent with main. `conflict` means the two changes cannot both be accepted, `compatible` means both can be accepted together.
Use each shape for about half the cases.

Required coverage (state per case in `conflict_type` and `tags`):
- conflicts through negation / prohibition vs obligation (>=5), numeric limits incl. same value in other units or boundary operators (>=5), temporal / ordering / timeouts (>=5), authorization or state/lifecycle (>=4);
- at least 12 of the 24 conflicts must use DIFFERENT TERMINOLOGY from the contradicted observation (synonyms, user-facing words vs code names, paraphrase, other units) – `terminology: "different"`; others `"same"`;
- at least 15 of the 24 compatible cases must be HARD controls: closely related to an existing rule or to the other branch (same feature, same terms, even naming the same mechanism; an independent condition elsewhere; a different quantity of the same feature; an equivalent rewording of an existing rule in other words/units – tag `equivalent-rewrite`), so that "related" must not be mistaken for "contradictory";
- at least 6 compatible cases must contain a TERM COLLISION: the same word as in another observation but with a different meaning or in another part of the system (tag `term-collision`).
Do not put hints in the claim text (no observation ids inside claims, no "contrary to", no "instead of the current"). Write claims in the same plain style and level of detail as the observations. A `modify` must restate the whole claim with only the intended change. Do not invent facts about the real software beyond the synthetic change itself.

Verify each label by re-reading every observation of that repo: a `compatible` case must not contradict ANY of the 15; a `conflict` must list all contradicted observations and be definite. Record the verification.

Also write 6 GLOSSARY-CHANGE cases (one per repo): a domain term used by at least two observations of that repo whose definition is changed. For each: the term as written, the current meaning with the obs ids that establish it, the proposed new definition, `affected` = obs ids whose meaning would change, `mentions_unaffected` = obs ids containing the same word(s) whose meaning would not change (where one exists), explanation.

Output (create the folder if needed): `experiments/controlled-language/private/fixtures/`
- `conflict_cases_heldout.jsonl`: `{"case_id":"NH-<REPO>-01","repo","shape","changes":[{"branch":"a"|"b","op":"add"|"modify","obs_id":<existing id for modify, new id like "RED-X01" for add>,"new_claim":"..."}],"label","conflict_type","terminology","tags":[...],"contradicts":[...],"explanation","verification","synthetic":true}`
- `glossary_change_cases_heldout.jsonl`: `{"case_id":"GH-<REPO>-01","repo","term","current_meaning","established_by":[...],"new_definition","affected":[...],"mentions_unaffected":[...],"explanation"}`
- `validate_cases_heldout.py` (stdlib; checks counts/quotas, that obs ids exist in sample.jsonl, modify targets differ between branches, no claim contains an observation id); run with `.venv/bin/python`.
- `FIXTURE_NOTES_HELDOUT.md`: quotas achieved and least-certain labels.
Only create files with exactly these names in that folder (another author writes other files there; do not touch them).

Scratch files only in `/tmp/claude-1000/s/129898598010/scratchpad/fixH/`. If a `.md` write is refused, return its content in the final message. Final message: counts per repo/shape/label/type and least-certain case ids.
