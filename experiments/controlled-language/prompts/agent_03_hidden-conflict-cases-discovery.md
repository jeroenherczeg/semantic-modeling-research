# Hidden conflict cases discovery

subagent_type: general-purpose

---

You are an independent FIXTURE AUTHOR in a research project on representing software behavior. Work in `/home/jeroen/code/protoku/atlas/semantic-modeling-research`. You write new test cases with HIDDEN expected outcomes for a conflict-detection experiment. You must not look at any candidate system: do NOT read anything under `experiments/controlled-language/` (except the one output folder below), `models/`, `evaluations/encoded/`, `evaluations/adversarial/`, `results/`.

Base data: `observations/_combined/discovery.jsonl` – 153 accepted behavioral observations (field `claim`, plus `detail`, `uncertainty`, `conflicts`) from four repos: actual (ACT-*), pocketbase (PB-*), temporal (TMP-*), immich (IMM-*). Treat the set of claims of one repo as the accepted functional specification ("main") of that system. You may read `evaluations/fixtures/change_scenarios.jsonl` and `evaluations/fixtures/seeded_contradictions.jsonl` (the first study's fixtures) ONLY to avoid repeating them and to see the style; do not reuse their cases. A known weakness of those fixtures that you must avoid: in most of their conflicting two-branch cases, one branch adds a claim that explicitly names the rule the other branch edits, so "these are linked" was enough to detect them, and there were only 8 compatible controls.

Write 64 new synthetic cases, 16 per repo, exactly half `conflict` and half `compatible` per repo. Two shapes:
- `addition`: one proposed change (a new claim, op `add`, or a modification of one observation, op `modify` with the full new claim text) checked against the rest of main. `conflict` means: accepting it makes the specification contradict at least one OTHER existing observation that is not being modified (list them in `contradicts`).
- `two-branch`: branch `a` and branch `b` each make one change (add or modify, on DIFFERENT observations). Each change alone is consistent with main. `conflict` means the two changes cannot both be accepted (they contradict each other), `compatible` means both can be accepted together.
Use each shape for about half the cases.

Required coverage (state per case in `conflict_type` and `tags`):
- conflicts through negation / prohibition vs obligation (>=6), numeric limits and thresholds incl. same value expressed in other units or boundary operators (>=6), temporal constraints / ordering / timeouts (>=6), authorization or state/lifecycle (>=4), conservation/invariant style (>=2);
- at least 16 of the 32 conflicts must use DIFFERENT TERMINOLOGY from the contradicted observation (synonyms, user-facing words vs code names, paraphrase, different units) – tag `terminology: "different"`; the others `"same"`;
- at least 20 of the 32 compatible cases must be HARD controls: closely related to an existing rule or to the other branch (same feature, same terms, even explicitly naming the other rule; e.g. tightening wording without changing behavior, adding an independent condition elsewhere, changing a different quantity of the same feature, equivalent rewording of an existing rule with different words/units – tag `equivalent-rewrite`), so that "related" must not be mistaken for "contradictory";
- at least 8 compatible cases must contain a TERM COLLISION: the same word as in another observation but with a different meaning or in a different part of the system (tag `term-collision`), so that naive term matching would raise a false alarm;
- at least 4 cases (conflict or compatible) span two different functional areas of the same repo (tag `cross-context`).
Do not put hints in the claim text (no "contrary to ACT-016", no observation ids inside claims, no words like "instead of the current"). Write claims in the same plain style and level of detail as the observations. Never invent facts about the real software beyond the synthetic change itself; a `modify` must restate the whole claim of the observation with only the intended change.

For each case verify the label by re-reading every observation of that repo that touches the same feature: a `compatible` case must not contradict ANY observation; a `conflict` case must list all contradicted observations and the contradiction must be definite (not a matter of taste). Record your verification.

Also write 10 GLOSSARY-CHANGE cases (2–3 per repo): a domain term used by several observations of that repo whose definition is changed (e.g. "non-expired OTP" redefined, "trashed asset" redefined). For each: the term as written in the observations, the current meaning with the obs ids that establish it, the proposed new definition, `affected` = obs ids whose behavior would change in meaning under the new definition, `mentions_unaffected` = obs ids that contain the same word(s) but whose meaning would NOT change (include at least one where possible), and an explanation.

Output (create the folder): `experiments/controlled-language/private/fixtures/`
- `conflict_cases_discovery.jsonl`: `{"case_id":"NC-<REPO>-01", "repo", "shape":"addition"|"two-branch", "changes":[{"branch":"a"|"b","op":"add"|"modify","obs_id":<existing id for modify, a new id like "ACT-X01" for add>,"new_claim":"..."}], "label":"conflict"|"compatible", "conflict_type", "terminology":"same"|"different"|null, "tags":[...], "contradicts":[obs ids] (addition conflicts) , "explanation", "verification":"which observations you re-read", "synthetic":true}`
- `glossary_change_cases_discovery.jsonl`: `{"case_id":"GC-<REPO>-01","repo","term","current_meaning","established_by":[...],"new_definition","affected":[...],"mentions_unaffected":[...],"explanation"}`
- `validate_cases.py` (stdlib): checks counts and quotas above, that every obs id exists, that modify targets exist and differ between branches, that no claim contains an observation id; prints a summary. Run it with `.venv/bin/python`.
- `FIXTURE_NOTES.md`: quotas achieved, which labels you are least sure about and why.

Scratch files only in `/tmp/claude-1000/s/129898598010/scratchpad/fixD/`. If a `.md` write is refused, return its content in your final message. Final message: counts per repo/shape/label/type and the list of case ids you consider least certain.
