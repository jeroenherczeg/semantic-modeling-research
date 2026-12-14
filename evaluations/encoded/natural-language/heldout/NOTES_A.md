# Held-out encoding, sample A — natural-language model (frozen)

Input: `observations/_heldout/sample_A.jsonl`, 45 observations (15 calcom, 15 outline, 15 medusa).
Output: `part_A.jsonl` (built by `build_A.py`), `failures_A.jsonl`, `verify_A.py`, `verify_A_results.json`.
The representation was used as documented; no unit kind, field, relation or modality tag was added.

## Units produced

45 / 45 observations encoded, 109 units, 123 links, 148,059 bytes.

| kind | count |
|---|---|
| assertion | 44 |
| question | 1 (OUT-036) |
| caveat | 36 |
| conflict | 9 |
| scenario | 19 (on 18 observations) |

Links: about 45, verifies 19, depends-on 26, see-also 16, refines 8, exception-of 4, contrasts-with 3,
questions 2. Eight primary units have no outgoing link (CAL-003, CAL-012, CAL-023, CAL-029, OUT-001, MED-007,
MED-010, MED-015); none is isolated, each is the target of another unit's link. 151 note lines, 43 modeling
notes. Primary text: 471 characters on average, 800 maximum.

## Hand effort

Copied mechanically, verbatim (checked by `verify_A.py`): every claim, uncertainty, conflicts and
hard_to_model text, every evidence entry (repo and sha added), epistemic, intent, source; `detail`
flattened to notes by the guide's step 4 rule.

Written by hand: 45 titles, 45 modality tag sets, 59 typed links with a reason each, 19 scenarios.
Ten titles had to be shortened once or twice to fit 90 characters.

Not done: no claim was split into several assertions; no scenario for the question, for the two
inferred/unclear units (CAL-040, MED-029), or where the claim gives no concrete outcome.

## Verification

`.venv/bin/python evaluations/encoded/natural-language/heldout/verify_A.py` (fresh `Model` in a temp dir,
`embeddings=False`): load succeeds; all 45 observation ids return at least one unit; `render(units, "spec")`
and `render(units, "scenarios")` work for each; claim, epistemic/intent, evidence, modeling note, uncertainty
and conflict text are equal to the envelope for all 45.

`check()`: 14 findings, 0 errors.

- 9 `recorded-conflict` (info) and 1 `open-question` (info): the data as recorded, not defects. One of the
  nine (CAL-009.c) is a mislabel forced by the guide: the field holds a contrast, not a source conflict.
- 4 `possible-contradiction` (warning), all false alarms:
  - CAL-009.a vs CAL-013.s1: time-of-day digits of two unrelated examples (`04:00` vs `05:59Z`).
  - OUT-031.s1 vs OUT-031.a: the scenario's "60 days ago" against the rule's "30 days"; the scenario is
    the claim's own example.
  - MED-017.s1 vs MED-017.a: "both variants have manage_inventory" against "If no variant ... manages
    inventory"; complementary cases, not a contradiction.
  - MED-007.s1 vs MED-028.a: HTTP 400 vs HTTP 200. A real, intended contrast (validation error vs payment
    error). It is linked `contrasts-with` between the two assertions, but the check only downgrades a
    finding when the two flagged units are linked directly.

No real problem was found by `check()`. Discovery baseline for comparison: 1 false warning in 320 units;
here 4 in 109.

## Guide ambiguities

1. **Observation ids outside the file.** "Every observation id that appears in the claim text must have a
   link" against "there must be no error findings" (a link to a missing unit is `dangling-link`). Six
   references leave the sample (CAL-016, CAL-020, OUT-021, OUT-024, OUT-028, MED-001). I dropped the links
   and kept the ids in the text. If the parts are later loaded together these links must be added, and the
   target's suffix (`.a` or `.q`) has to be looked up.
2. **A non-empty `conflicts` field that is not a source conflict** (CAL-009: "Contrast with CAL-016").
   Step 6 has no condition, so it became a `conflict` unit.
3. **Uncertainty text that states behaviour.** Step 5 copies the field into one caveat. In at least 8
   observations the field holds further inferred behaviour, not only doubt. I followed the guide.
4. **Question with evidence** (OUT-036). The guide's example has `evidence: []`; DESIGN lists evidence for
   assertions. I kept the entry; `check()` accepts it.
5. **`unknown` about intent, not about behaviour** (OUT-036). The guide says not to turn a question into an
   assertion with a caveat, so the established behaviour sits inside a unit rendered as "behaviour not
   established".
6. **When to split.** OUT-020 (restore and unarchive), OUT-006 (drop parent; copy memberships), CAL-018
   (tRPC and API v2) and MED-013 (two checks) each hold two rules. "Clearly different subjects that you
   expect to change independently" is a judgement; I never split, as the designer did.
7. **Flattening.** Booleans, keys that are identifiers or contain dots, and lists whose elements contain
   structure are not covered. "Underscores -> spaces" rewrites field names used as keys.
8. **Scenario `source`.** The guide's examples omit it; the designer's data has it with an `origin`. I
   followed the data (researcher `encoder-heldout-A`), since the spec view groups by `source.repo`.
9. **Step 9 on warnings** allows "one unit is wrong" or "add an exception link". There is no outcome for a
   false alarm.
10. **`contrasts-with` vs `see-also`** when two units cover sibling modes but the difference is not
    established (CAL-033 ROLLING_WINDOW vs CAL-029 ROLLING). I used `see-also`, which is invisible to merge.
11. **Modality.** "Tag what the claim says" leaves open whether a bound stated only in the caveat may be
    tagged (OUT-031 has no upper bound per the caveat). I tagged from the claim only.

## Failures by severity

48 rows in `failures_A.jsonl`, over 32 of the 45 observations: **lossy 2, awkward 36, cosmetic 10**.

Most important:

1. **OUT-036 (lossy)**: known behaviour with unknown intent has no form. It becomes a `question`, which the
   model defines and renders as "behaviour not established".
2. **Behaviour stated in the uncertainty field (awkward, 8 observations: OUT-007, OUT-030, OUT-022, OUT-031,
   CAL-036, CAL-015, OUT-035, MED-022)**: stored as caveats, which have no status, modality or evidence and
   are skipped by the contradiction pass. OUT-007's caveat holds the rule that OUT-020's `contrasts-with`
   link depends on.
3. **References outside the encoded set (6 observations: 4 awkward, 2 cosmetic)**: no unresolved-reference form, so the
   guide's own link rule cannot be met when a sample is encoded on its own.

Also notable: MED-027 / MED-035 / MED-025 (lossy) — the flattening rule alters identifiers used as detail
keys; `payment_collection.status` survives nowhere in exact form. One epistemic/intent value per unit
flattens mixed-status claims (7 rows, incl. CAL-033 and CAL-040 where intended and shipped behaviour
differ). 16 rows are structure stored as prose plus notes (matrices, boolean policies, step order,
formulas, concurrency properties); these match DESIGN L2, L3, L9, L10 and section 9.

## Was anything systematically harder than in the guide's examples?

Yes, in four ways. None blocked encoding, because the claim is stored verbatim.

- **Researcher style.** These researchers put a lot of second-order content into `uncertainty`: 36 of 45
  observations have one, often 2-3 sentences mixing doubt, extra inferred behaviour and notes on evidence
  quality ("title only read", "tests skipped", "code-only"). The guide's examples have one-line doubts.
- **Intent against shipped behaviour** recurs: CAL-033 (admitted gap), CAL-040 (gate hard-wired off), CAL-018
  (doc 10 vs default 5), OUT-007 (model idempotent, policy forbids), OUT-032 (UI text vs server), MED-008,
  MED-017, MED-029. 9 conflict units on 45 observations, and several are intent vs implementation inside
  one repository, not doc vs doc.
- **Outline is a state-predicate domain.** Almost every unit is a rule over combinations of draft / active /
  archived / deleted, with per-state ability lists and nested boolean policies. I could only link 7 units to
  OUT-001 with `depends-on`; the model cannot assemble or check the state x ability matrix.
- **Medusa is a workflow domain.** Step order, parallel groups, compensation, locks, races and "eventually by
  a later external event" dominate (MED-016, MED-025, MED-027, MED-035, MED-037). The modality list has
  nothing for ordering, atomicity or convergence; `must`, `at-most` and `at-most-once` are rough stand-ins.
- **Calcom** is closest to the discovery data (formulas, config-dependent values, time zones) and was the
  easiest. Its specific difficulty is behaviour that emerges from the order of pipeline steps (CAL-009,
  CAL-028).

Two smaller effects: claims are longer than in discovery (471 vs 388 characters on average, 800 vs 759
maximum), which makes the 90-character title and the coarse identity (L7) worse; and the false-warning rate
of `check()` rose (4 in 109 units vs 1 in 320), mostly scenario-vs-own-assertion pairs, which suggests the
thresholds were tuned to the discovery data (DESIGN L14).
