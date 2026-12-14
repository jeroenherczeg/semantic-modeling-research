# Encoder notes — natural-language model, blind edit list

Encoder: independent (not the designer). Inputs used: DESIGN.md, ENCODING_GUIDE.md, adapter.py (apply / load /
check / related), tools/build_data.py (only to copy the `detail` flattening rule), data/discovery.jsonl, the
blind edit list, the two evolution `before.jsonl` files. Nothing under models/ was changed.

## Files

| file | content |
|---|---|
| `edits.json` | eid -> list of native change dicts (105 edits, 155 change dicts) |
| `evolution/actual/before.jsonl` | 11 observations -> 12 units (11 assertions, 1 caveat), 12 links |
| `evolution/pocketbase/before.jsonl` | 10 observations -> 10 units (10 assertions), 7 links |
| `build_encoding.py` | all hand decisions as tables (titles, tags, links, note corrections, fate of attached units); assembles the three files above |
| `verify.py`, `verify_results.json` | mechanical verification, per-edit result |
| `build_report.json` | per modify edit: attached units deliberately left stale |

## Counts

- Edits: 105 encoded, 0 failed. modify 59, add 45, remove 1.
- Change dicts: 59 modify of a primary unit, 45 add, 1 remove-observation, 28 repin, 11 modify of an attached
  unit (caveat / scenario rewritten, with `"repin": true`), 11 remove of an attached unit.
- Of the 59 modifies: 36 also set a new title, 17 a new modality list, 41 a new notes list (44 note lines
  corrected, 16 dropped); 1 is text only (E035).
- Attached units left untouched on purpose (stale link = review signal): 10 units in 8 edits
  (E002, E022, E033, E034, E043, E046, E049, E104).
- 45 added units carry 80 links: depends-on 55, questions 15, refines 5, contrasts-with 4, same-term 1.
- No scenario was written for any new unit or for the evolution base sets (optional in the guide).

## Verification

`.venv/bin/python evaluations/encoded/natural-language/verify.py` (lexical mode, `NL_EMBEDDINGS=0`): for each
edit a fresh `Model` in a temp dir, `load` of the base file, `branch`, `checkout`, `apply` of every change,
`commit`, `diff("main", branch)`.

- 105 / 105 apply and commit without raising and give a non-empty diff.
- Additional checks I added: the primary unit's text equals `new_claim` byte for byte in 104 / 104 non-remove
  edits; `check()` reports no new `error` finding and no new `possible-contradiction` warning for any edit.
- New findings summed over all edits: 166 `stale-link` (review; intended by the guide), 45 `open-question`
  (info; one per add).
- Both base files load with 0 `error` findings.

Not verified: merge behaviour, retrieval, rendering. Each edit was applied alone, never in combination.

## Time / effort per edit type

No wall clock was kept; these are relative estimates of the hand work, in the order it cost.

- **Reading before the first edit** (the largest single cost): guide + design, then the full family (text,
  notes, caveat, conflict, scenario, inverse links) of the 37 distinct modify targets, about 56 kB of
  output, and the title list of all 153 primary units to find link targets for adds.
- **modify (59)**: about 2/3 of the per-edit effort. The text itself is a copy. The work is the four
  duplicates the guide asks to keep in step: title, modality tags, note lines, and every attached caveat /
  conflict / scenario (decide repin / rewrite / remove / leave). Simple number changes (E024, E028, E072,
  E091, E092, E095, E098, E105) are a minute each; behaviour reversals (E002, E016, E043, E049, E054, E080)
  need a decision per note line and per attached unit.
- **add (45)**: about 1/3. Title, tags, and choosing 1 to 4 link targets with a `why`. Choosing targets
  needs knowledge of the whole dataset; I used the title list plus the full text of about 30 candidates.
- **remove (1)**: trivial; no dangling links resulted.
- **evolution base sets (21 observations)**: mechanical apart from 21 titles, 21 tag sets, 17 typed links.
- Mechanical friction: 17 titles exceeded the 90-character limit on the first attempt and were shortened.

## Where the representation could not hold part of the new claim

No condition, number, modality word or exception of any `new_claim` was dropped from the text: the claim is
stored verbatim. What was lost or distorted is everything around the text.

1. **All 45 adds are stored as open questions, not as behaviour.** No add comes with evidence, and the guide
   says a unit without evidence must be `kind: question`, `epistemic: unknown`. So "X must be refused" is
   stored with status "not established", is rendered as `OPEN QUESTION`, and its title starts with "Open:".
   The asserted status of the claim is lost. Affected: E006, E007, E008, E009, E012, E013, E015, E017, E018,
   E019, E025, E026, E030, E031, E032, E036, E037, E038, E039, E040, E041, E042, E048, E050, E051, E052, E058,
   E060, E063, E066, E067, E073, E076, E077, E078, E079, E082, E084, E085, E087, E094, E096, E099, E102, E103.
2. **Contradiction with an existing assertion can only be expressed as a link.** 15 `questions` links mark
   adds that are at odds with a stored assertion (E012, E018, E037, E040, E052, E058, E076, E078, E085,
   E094, E102). `check()` raised no warning for any of them; the only trace is my hand-made link.
3. **References to observations that do not exist in the base cannot be linked.** E069 and E086 name
   ACT-E13, E055 and E031 name ACT-E16; both are created by other edits. A link would be a `dangling-link`
   error and its unit id (`.a` or `.q`) is unknown, so the reference exists only inside the prose.
4. **E090 (remove ACT-022).** The rationale states a behaviour ("transfers and cover actions no longer write
   a 'Reassigned' line"). A remove cannot hold a negative statement; after the edit the store says nothing.
   Also `ACT-020.a` keeps the note line `side effect: appends a movement note (ACT-022)`; it is not a link,
   so no check reports it and the guide does not ask to edit it.
5. **Rationale has no place** in a unit or a change dict (all 105 edits). It could go into the commit
   message / meta, which is outside `edits.json`.
6. **Evidence and epistemic status go stale silently on modify.** A modified unit keeps `epistemic:
   explicit` and the old evidence quotes although the new text has no source (e.g. E005 "18 months", E033
   "3 attempts", E062 "300 seconds"). Nothing marks the evidence as no longer supporting the text.
7. **`modeling_note` goes stale silently**: E035 ("in envelope mode hiding must not change totals"), E061
   ("the email send is deliberately decoupled"), E088 ("up to ~5s delay"), E092 ("5 origins"), E002.
8. **Outgoing links of a modified unit whose `why` became false were left** (guide silent, see below):
   E027 (`IMM-010.a` contrasts-with `IMM-009.a` "that endpoint counts rows actually restored"), E034
   (`IMM-014.a` exception-of `IMM-012.a`, contrasts-with `IMM-019.a`), E043 (`TMP-037.a` exception-of
   `TMP-001.a` / `TMP-003.a` / `TMP-023.a`), E095 (`PB-026.a` see-also `PB-006.a` "same 10..86400 bounds"),
   E080 (`IMM-016.a` exception-of `IMM-015.a` "trash.days is ignored"). Their pins are not stale, so
   `check()` is silent about them.
9. **Dropped note lines** (contradicted by the new claim, no replacement value in it): 16 lines, e.g. the
   tested request sequence of PB-009 (E004, E033), the cron / gate / bound lines of IMM-017 (E054), the
   soft-timeout timer lines of TMP-011 (E016).

## Where the guide was ambiguous, insufficient or wrong

No statement of the guide turned out to be factually wrong against the adapter. Gaps, with the choice made:

1. **Add without evidence.** The add template shows `kind: assertion` with evidence; the next sentence forces
   `question` when there is none. All 45 adds fall under the second. Chosen: question / unknown / unclear,
   `evidence: []`.
2. **Modality of such a question.** Example 2 tags only `unknown`; the tag list says "tag what the claim
   says". Chosen: `unknown` plus the tags of the claim (precedent: `PB-033.q`).
3. **Title of such a question.** "Start with Open: or Unknown:" was written for real open questions. Chosen:
   "Open: " + the point of the claim, which reads oddly for a stated rule.
4. **`source` of an added unit.** Step 1 says copy it from the envelope; a neutral change has no repo, sha or
   researcher and the add template has no `source`. Chosen: omitted. Consequence: the spec view files the
   unit under "unscoped".
5. **Id of an added unit.** "id may be omitted", but the adapter then generates `<OBS>.q1`, not the documented
   convention `<OBS>.q`. Chosen: explicit `<OBS>.q`.
6. **Link relation from a question to an assertion.** `questions` is defined as "which assertion is in
   doubt". Chosen: `questions` only when the new claim contradicts the target; otherwise the ordinary
   relation (depends-on, refines, contrasts-with, same-term). This rule is mine.
7. **Modify: outgoing links, evidence, epistemic, intent, modeling_note.** The modify steps cover title,
   modality, attached units and inverse links only. Chosen (most literal): not touched. New links were added
   only when the new claim names an existing observation not yet linked (E074 -> `PB-E02.a`).
8. **Notes.** "Add the corrected line" does not say what to do when the claim contradicts a line and gives
   no new value (chosen: drop the line), nor whether derived example values may be recomputed. I recomputed
   three example lines of ACT-016 by month arithmetic (E005 `2025-10..2028-04`, E045 / E071 `2036-10`, E068
   `2029-10`) and wrote two formula lines from the claim (E002, E104). These are my derivations, not source.
9. **"Decide whether it still holds" for caveats and conflicts** often needs the source code or tests, which
   an encoder of a neutral change does not have. Three outcomes are possible (repin, leave stale, remove)
   and the guide's own example uses all three without a rule. My rule: remove or rewrite when the new claim
   contradicts or resolves the unit; repin when the changed part does not touch it; leave stale when it
   quotes tests, docs or code whose new state is unknown. A second encoder would likely differ on several.
10. **Removing a sentence from a caveat** (E029, E020, E081, E093) is an edit the guide does not describe; I
    kept the remaining sentences verbatim and removed the `involves` link whose target is no longer named
    (E093).
11. **Scenario titles** are a fifth copy of the numbers (E033 "Sixth attempt" -> "Fourth attempt"); the guide
    mentions scenario text only.
12. **Batch form.** The task asks for a list; the guide shows `{"ops": [...]}`. Chosen: a flat list of single
    changes, primary modify first so that later `repin` ops pin against the new text.
13. **Evolution base sets.** `detail.depends_on` was encoded twice (note line and `depends-on` link);
    `detail.corresponds_to` points to discovery ids that are not in the dataset, so it is a note line only.
    The guide requires links only for ids in the claim text.
14. **Identical or competing edits.** E045 and E071 are the same change and got the same encoding. Several
    observations are targeted by more than one edit (ACT-016 four times, ACT-008 and IMM-015 three times);
    each was encoded against the base as instructed.

## Adapter behaviour noticed (nothing was fixed)

No adapter bug blocked any edit. Observations:

- `apply` validates almost nothing: a wrong modality tag, a question with `epistemic: explicit` or a link
  to a missing unit is accepted and only shows up in `check()`. An encoder who does not run `check()` gets
  no feedback.
- `{"op": "repin"}` re-pins every link of the unit, also `involves` links to other observations that the
  encoder may not have re-read.
- Auto-generated ids (`<OBS>.q1`) do not follow the documented id convention (`<OBS>.q`).
- `modify` with `set` replaces list fields whole; to correct one note line the full list must be resent.
- The dense ranker is on by default; verification was run with `NL_EMBEDDINGS=0`.
