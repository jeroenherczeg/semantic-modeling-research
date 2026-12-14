# Encoder B — natural-language model on held-out sample B

Input: `observations/_heldout/sample_B.jsonl` (45 observations: 15 redis, 15 fastapi, 15 sentry).
The representation was used as documented (DESIGN.md, ENCODING_GUIDE.md); nothing under `models/` was changed.

## Files

- `part_B.jsonl` — the encoding (139,044 bytes), loadable by `Model.load`.
- `build_B.py` — assembles `part_B.jsonl`; contains all hand-written metadata.
- `failures_B.jsonl` — 56 entries.
- `verify_B.py`, `verify_results_B.json` — verification and its full output.

## Units produced

45/45 observations encoded, 115 units: 44 assertions, 1 question (SEN-006), 39 caveats, 9 conflicts,
22 scenarios (on 17 observations). 138 links: 65 typed links with reasons written by hand, 48 `about`,
22 `verifies`, 3 `involves`. 148 note lines on 38 units.

## Hand effort

Copied mechanically, verbatim: every claim (unit text), uncertainty (caveat text), conflicts (conflict text),
hard_to_model (modeling_note), every evidence entry (+ repo, sha), epistemic, intent, source; `detail`
flattened to notes by the guide's step-4 rule.

Written by me: 45 titles, 45 modality tag sets, 65 links with a `why`, 22 scenarios. Titles took the most
rework: 19 of 45 first drafts were over the 90-character limit because these claims carry several points.
No claim was split; no claim text was edited.

`verify_B.py` asserts the verbatim copies against the input (claim, classification, evidence, uncertainty,
conflicts, hard_to_model) for all 45 observations: no differences.

## Verification

Fresh `Model` in a temp dir (lexical mode, `embeddings=False`): load OK, 115 units; all 45 observation ids
return >= 1 unit; `render(units, "spec")` and `render(units, "scenarios")` work for all 45 and the spec view
contains the verbatim claim, uncertainty and conflict text.

`check()`: 11 findings, 0 errors.

- 9 `recorded-conflict` (info) and 1 `open-question` (info): the data recording what the observations say.
  One of the nine is questionable: FA-016.c is a contrast with a sibling rule, not a source conflict
  (see failures).
- 1 `possible-contradiction` (warning), SEN-030.a vs SEN-031.s1, "10 minutes" (scheduler period) vs
  "60 minutes" (resolve age in the example): a false alarm. The guide offers no way to dismiss it, so it is
  left in place.

Not tested: hybrid (embedding) mode, search quality, diff/merge on this data.

## Failures by severity

56 entries on 37 of 45 observations: 14 lossy, 35 awkward, 7 cosmetic. "Lossy" here means the information
is still present as prose but has lost its classification or its relation; no sentence of any observation
was dropped.

| group | entries | lossy |
|---|---|---|
| clause-level epistemic/intent (one value per unit) | 15 | 5 |
| behaviour stated inside the uncertainty text, stored as an unclassified caveat | 7 | 5 |
| links to observations outside the sample (dangling-link would be an error) | 9 | 2 |
| tables, matrices, orders, formulas, quantities (documented limits L2/L3/L10) | 11 | 0 |
| version validity intervals (FA-029) | 1 | 1 |
| mixed or unclassifiable intent (SEN-002, SEN-010, FA-007) | 3 | 1 |
| actor/role scope, overloaded term (RED-017, RED-001) | 2 | 0 |
| kind forced by the guide (FA-016 conflict, SEN-006 question) | 2 | 0 |
| flattening rules, false warning, modality vocabulary | 6 | 0 |

The three I consider most important:

1. **Clause-level status.** 15 observations are `explicit/intended` as a unit while the researcher says one
   clause is code-only or inferred (e.g. SEN-005 bulk fallback, FA-016 override after startup, SEN-032
   "including unchanged issues"). A consumer filtering on `epistemic` or `intent` gets those clauses with the
   wrong status; the correction is prose in a caveat.
2. **Behaviour hidden in caveats.** In 7 observations the uncertainty text contains further rules, sometimes
   an exception to the claim (RED-014: a client-supplied PXAT/PEXPIREAT is propagated without rewriting, while
   the claim says "every TTL-setting command"; SEN-030: auto-resolve stores no resolution record, so the next
   event regresses). Caveat units have no epistemic, intent, evidence or modality, and they read as doubt.
3. **References outside the encoded set.** 14 references in 9 observations point at observations that are
   not in the sample (SEN-026's two exceptions are defined only in SEN-027 and SEN-028). A link to a missing
   unit is a `check()` error and there is no placeholder form, so the links were dropped and the ids survive
   only in the prose. This is partly an artefact of sampling 15 of each repository, but the same happens to
   any incremental encoding.

## Guide ambiguities

- Step 4: no rule for JSON `null` (I wrote `null`; the designer's tool would print `None`) or for an empty
  object leaf (I wrote `{}`; the designer's tool drops it). Both are deviations from `tools/build_data.py`
  but not from the guide text.
- Step 4: "underscores -> spaces" also rewrites identifiers inside keys that are conditions
  (`first_seen` -> `first seen` in SEN-005); list values joined with `; ` collide with scalar values that
  contain `;` (FA-009 `mechanism`).
- Step 5/6: `involves` links are specified only for conflict units; DESIGN allows them on caveats and the
  designer's build tool adds them. I added them for caveats too (FA-001.u, FA-023.u).
- Step 6 is unconditional: a non-empty `conflicts` field becomes a `conflict` unit even when it is a
  contrast (FA-016) or an internal inconsistency within one observation (RED-002, RED-021).
- Step 7: "every observation id in the claim text must have a link" has no answer when the target is not
  encoded. `questions` assumes a question targets an existing assertion (SEN-006 has none).
- Question units: the guide's example has `evidence: []`; SEN-006 has 5 evidence entries. I kept them.
- "Say so in `modeling_note`" for tables conflicts with copying `hard_to_model` verbatim into the same
  field. I kept the verbatim copy and added nothing.
- Scenarios: the guide's example has no `source`; the designer's data has one with an `origin` key. I followed
  the data (`researcher: "encoder-B"`), because the spec view groups by `source.repo`.
- Step 9 gives no way to record that a lexical warning was read and is not a contradiction.
- Title limit of 90 characters with "put the key number in it" is hard for claims with four or five numbers.

## Was anything systematically harder than the guide's examples?

Yes, in three ways.

- **Uncertainty is not a single doubt.** The guide's example caveat is one untested boundary. Here 39 of 45
  observations have an uncertainty text, and it typically mixes per-clause provenance ("X is code-only"),
  further behaviour, and what was not read. All of it goes into one caveat unit.
- **Redis: one distinction runs through everything.** Logical expiry (hidden from reads) versus physical
  deletion (still stored, counted by DBSIZE), and who evaluates it (client, replication link, cron, paused
  server). 8 of 15 units became `exception-of` / `refines` / `depends-on` RED-001 by my judgement; the
  representation has no term or state to hang this on. Propagation rewrites (RED-014, RED-029) are mappings,
  stored as note lines.
- **Sentry: long compound claims.** SEN-026 and SEN-030 each carry a guard, a list of six to eight side
  effects, constants and exceptions in one paragraph (SEN-030 is 890 characters). The guide says not to
  split a claim about one subject, so these are single units with coarse identity (documented limit L7).
  Sentry also had the most intent problems: stated-but-unenforced invariants (SEN-002) and emergent
  behaviour of unknown intent (SEN-010).

FastAPI fitted best: short claims, declaration-level rules, scenarios easy to write without inventing
values. Its one new shape was FA-029, a rule whose truth depends on the framework version.

Scenarios were written for 17 observations only. For the rest, a scenario would have needed values the
claim does not give, or the claim is a non-guarantee, a timing property or an internal mechanism.
