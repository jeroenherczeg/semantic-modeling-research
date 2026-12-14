# Held-out encoding A — hybrid (frozen), 45 observations (calcom, outline, medusa)

All 45 observations of `observations/_heldout/sample_A.jsonl` are encoded. None left out, no placeholders.

Files
- `part_A.json` — data file (`format: hybrid-graph/1`), built by the designer's unmodified `models/hybrid/encoding/build.py`
  (`--obs observations/_heldout/sample_A.jsonl --ann-dir evaluations/encoded/hybrid/heldout/src_A --out …/part_A.json`).
- `src_A/{calcom,outline,medusa}.ent|.ann` — the hand-written layer (38 KB). `src_A/make_failures_A.py` writes `failures_A.jsonl`.
- `failures_A.jsonl` — 67 records. `verify_A.py` — verification and counts.

## Verification (`.venv/bin/python evaluations/encoded/hybrid/heldout/verify_A.py`)

- Fresh `Model` in a temp dir loads `part_A.json` without error.
- 45/45 observation ids return ≥ 1 unit; `render(units, "spec")` and `render(units, "scenarios")` return non-empty text for all 45.
- Statements of each observation, joined in order, equal the claim (45/45); sha, researcher, epistemic, intent, uncertainty,
  conflicts, hard_to_model, detail and evidence of each record equal the source (45/45).
- `check()`: 13 findings, all of the expected informational kinds: 9 `recorded-source-conflict` (observations with a non-empty
  `conflicts` text) and 4 `recorded-conflict` (my `contradicts` links: CAL-018, CAL-033, CAL-040, MED-029). No `fact-mismatch`,
  `dangling-link`, `unknown-entity`, `missing-observation` or `near-duplicate-divergence` (embeddings were available).
  None is an encoding problem; all 13 are real source disagreements reported as designed. MED-029's is a *possible* conflict in the
  source and is reported with the same weight as the certain ones.

## Counts

| | |
|---|---|
| observations | 45 (37 split; max 7 statements, OUT-022) |
| statements | 110 (calcom 35, outline 41, medusa 34) — 2.44 per observation (designer: 2.03) |
| entities | 101 (calcom 32, outline 36, medusa 33); 19 used by a single statement |
| statement→entity edges | 387 (reads 153, defines 110, mentions 56, writes 26, actor 14, triggers 14, governed-by 10, limits 4) |
| links | 86 (depends-on 42, refines 22, contrasts 6, exception-of 5, jointly-imply 5, contradicts 4, same-term 2) |
| — following an explicit cross-reference (observation id) in the source | **0**. The source has 6 such references (CAL-016, CAL-020, OUT-021, OUT-024, OUT-028, MED-001); all point outside the sample and could not be encoded |
| — by my judgment | 86: 56 inside one observation (most follow a cue in the claim: "therefore", "however", "likewise", "such", an example sentence), 30 between observations (2 of them follow an unnamed mention in uncertainty / hard_to_model) |
| facts | 65, 65 distinct keys (no key repeated) |
| kinds | rule 57, permission 8, sideeffect 8, limit 6, definition 5, formula 4, conflict 4, invariant 4, absence 4, open 3, nonguarantee 3, transition 3, obligation 1 |
| modalities | is 74, only-if 12, must 8, must-not 5, at-most 3, unknown 3, eventually 2, may 2, at-least 1 |
| conditions / trigger / statement-level uncertainty | 60 / 20 / 9 statements |
| epistemic or intent overrides | 8 statements |

## Hand effort

One pass, one encoder, roughly: read guide + design (≈40 KB), read the 45 claims with all side fields, write three entity lists
(101 lines) and three annotation files (≈200 lines). Everything that is not verbatim is judgment: 110 split/kind/modality
decisions, 387 role choices, 86 links with notes, 65 fact keys. No second pass over entities after writing the annotations.
The build passed on the first run (one placeholder link target was corrected before the run); the verbatim guarantee cost nothing.

## Guide ambiguities met

1. Step 1/2 presuppose the whole repository's claims and an existing entity list. For a sample of a new repository there is no
   procedure; entities were chosen from 15 claims per repository.
2. "1 entity per 2 statements" conflicts with "create an entity for every setting, endpoint/action, state, actor": the second rule
   alone gave 101 entities for 110 statements.
3. Example sentences ("Test: PER_DAY 1 … leaves 0 slots") occur in 8 observations. No kind fits; I used `rule` + `refines`.
   Another encoder could equally keep them inside the rule statement (no split) or use `depends-on`.
4. Modality "the strongest modal word" — no ranking is given (`only-if` vs `eventually` in OUT-030, `only-if` vs `at-most` in OUT-032.1).
   Whether "does not"/"cannot" in implementation-observed text is `must-not` or `is` is not settled (I used `must-not` for
   "cannot"/"never", `is` for "does not").
5. Kind when a sentence is both a formula and a rule (MED-017.1), a permission and a limit (OUT-032.1), a transition and a
   permission (OUT-022.4/.5): the tie-breaker order decides, which is arbitrary.
6. Step 7 says "do not put the outcome in a condition"; the clarification allows `condition => outcome`. Multi-branch sentences
   (MED-013.1, MED-028.1, MED-029.1) can only be encoded with the second.
7. Step 6 overrides: the guide does not say what status the factual sentence of an `unknown` observation gets (OUT-036.2), nor
   whether "code only" in the uncertainty text warrants `in=observed` on that statement (I did so 3 times).
8. `u=`: the guide lists the key but not when to use it. I copied the relevant phrase of the observation's uncertainty when it
   named one statement (9 times).
9. `conflict` kind assumes the dissenting source is a document. In CAL-040 and MED-029 the dissenting sentence reports the
   implementation against a test/comment; in CAL-033 it reports a comment against the code.
10. Whether a fact is wanted for yes/no properties that nobody would "change independently" (e.g. `lifecycle_state.stored_status = no`).
11. Links inside one observation: the guide's yield figure (0.5 per statement) and its examples do not say whether every split
    should be re-joined by a link. I did so in most cases (56 intra links), giving 0.78 links per statement.

## Failures by severity (failures_A.jsonl, 67 records)

- lossy 22 — 6 cross-references to observations outside the sample (typed link dropped, text kept); 16 observations where a
  behaviour, an open question or a source conflict is stated only in `uncertainty` / `conflicts` / `hard_to_model` / `detail`.
  Nothing is lost from the record (it is copied verbatim and rendered), but that content cannot be a statement: no kind, modality,
  entity, fact, link, and it is not in the search index. Examples: MED-008 and OUT-032 doc-vs-code conflicts, CAL-015/CAL-029/MED-025
  open questions, OUT-031's retry/backoff numbers.
- awkward 36 — sub-sentence structure (11), example sentences (8), matrices / mode tables / tagged unions / partial orders /
  compound predicates / alternative fact values, uncertain entity identity (ROLLING vs ROLLING_WINDOW), tentative conflict, status
  of statements inside an `unknown` observation, evidence per statement.
- cosmetic 9 — hedges, double modality, quantifier / schedule properties kept as prose, the entity-ratio rule.

## Would another encoder choose the same?

- Statement text: identical by construction. Split points: moderate (I split 37 of 45; example sentences and OUT-022's seven
  parts are the likely disagreements). I expect roughly the designer's 12/16.
- Entities: **low to moderate without my list** — names are invented (`busy_times`, `restore_ability`, `webhook_workflow`), and
  several cuts are arbitrary (slot_generation vs slots_service; restore_endpoint vs restore_term vs restore_ability; webhook vs
  webhook_workflow vs webhook_subscriber; one `st_deleted` for "deleted" and "trashed"). With my list given, probably near the
  designer's 0.89; roles lower (the `reads`/`mentions` and `defines`/`writes` boundaries were coin flips in perhaps a third of the edges).
- Links: low. Targets of the 30 inter-observation links maybe one in three; types less. The 4 `contradicts` and the
  exception-of links (CAL-015→CAL-012, CAL-036→CAL-012, OUT-015→OUT-013) are the ones I would expect to recur.
- Fact keys: very low. 65 keys, all invented, none repeated, none comparable with the discovery data (different repositories,
  entities are per repository). The only reused *attribute names* are generic ones (`status[...]`, `default`, `schedule`).
  Fact-based contradiction detection therefore did nothing in this sample.
- Kind / modality: 57 of 110 are `rule`, 74 are `is`; agreement on the rest is uncertain (see ambiguities 4, 5).

## Was anything systematically harder than the guide's examples?

- **Cross-feature pipelines and composition (calcom, medusa).** Many claims are about the order of steps (subtract-then-generate,
  order-then-parallel-then-authorize), about two modules compensating each other (CAL-028, MED-037), or about properties of
  interleavings (MED-025, MED-035). The guide's examples are endpoint rules with a status code. These became prose with `rule`/`is`
  and a `depends-on` link; conditions, facts and the scenario view add little to them.
- **Permission formulas and state-indexed ability tables (outline).** Nested AND/OR predicates (OUT-020), a 12-cell ability
  matrix (OUT-013), a three-mode endpoint (OUT-022), orthogonal state flags (OUT-001). Conditions are a flat list and states are
  single entities, so the structure is in the text and in `detail` only.
- **Substance outside the claim.** These researchers put much of the interesting material in `uncertainty`, `conflicts` and
  `hard_to_model` (source conflicts in 5 observations without a dissenting sentence in the claim; open questions in 5; extra
  behaviours in 6). The representation annotates the claim only, so this material is carried but not modelled.
- **Example sentences** are frequent in calcom and medusa (tested numeric examples) and have no home in the kind list.
- **Sampling.** A 15-observation sample per repository removes most link targets: all 6 explicit cross-references were unencodable.
  That is a property of this test set-up as much as of the representation, but the representation has no notion of a link to
  something not yet encoded.
- Not harder: the verbatim/record layer, the build checks, loading, rendering and `check()` worked unchanged on unseen repositories.
  The sentence splitter mis-cut once (MED-025, inside "SELECT ... FOR UPDATE") and failed to cut once (OUT-013).
