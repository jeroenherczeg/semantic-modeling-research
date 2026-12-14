# Encoding notes — discovery dataset

All 153 observations of `observations/_combined/discovery.jsonl` are encoded in `discovery.json`. None left out
(no `NOT_ENCODED.md`).

## How it was made

- Hand-written by the model author: `../encoding/<repo>.ent` (entities) and `../encoding/<repo>.ann` (statement
  boundaries, kind, modality, entity roles, conditions, triggers, facts, links). 58 KB in total.
- Copied mechanically by `../encoding/build.py`: statement text (sentence spans of the claim), evidence, sha, repo,
  researcher, epistemic, intent, uncertainty, conflicts, hard_to_model, detail.
- The build refuses to run unless every sentence of every claim is assigned to exactly one statement and the
  statements of each observation, joined in order, equal the claim.

## Counts

| | |
|---|---|
| observations | 153 |
| statements (units) | 310 (mean 2.03 per observation, max 4; 111 observations split) |
| entities | 163 |
| statement→entity edges | 962 |
| statement→statement links | 169 (51 follow a cross-reference in the source, 118 by encoder judgment) |
| facts | 147 (146 distinct keys) |
| statements with conditions / trigger | 95 / 45 |
| statement-level epistemic overrides | 14 |

## Where the representation had to be bent

- **Sentence-boundary splitting only.** Long single-sentence claims (TMP-031, TMP-030, PB-024, ACT-035, IMM-032,
  TMP-035) hold several rules in one statement. The alternative was rewording, which was ruled out.
- **Splitter errors.** ACT-038, PB-012, TMP-021, TMP-030, TMP-032 were cut inside a quotation or after "e.g.";
  the pieces were kept in one statement (`s 0-1`, `s 1-2`, `s *`).
- **State machines.** TMP-008's eleven states are six entities; the provisional states live in aliases.
  IMM-007's transitions are text, plus four `depends-on` links to the statements that define them.
- **Matrices.** TMP-014/015/016 and PB-032/PB-034 cells are facts with ad-hoc qualifiers
  (`[pre-accepted]`, `[no-token]`); not every cell was turned into a fact.
- **Formulas.** No structured form. `detail.formula` stays in the observation record.
- **Source conflicts.** 35 observations have a `conflicts` text. Only where the claim itself contains the
  dissenting sentence did it become a `conflict` statement (4: ACT-009.2, ACT-011.2, IMM-019.3, IMM-028.2); 11
  `contradicts` links were added. The other conflict texts are carried verbatim on the observation record and
  rendered with every statement of that observation.
- **Epistemic status per statement.** The envelope has one value per observation. 14 statements override it where
  the observation's own uncertainty text says which part is inferred or documented. This is the encoder's reading.
- **Kind and modality.** 185 statements are `rule` and 204 are `is`: most observed behavior has no modal word, and
  the kind list has no better bucket for "what an operation does".
- **Evidence.** Kept per observation; not attributed to individual statements.
- **Conditions and triggers** are short paraphrases written by the encoder, present on fewer than a third of the
  statements.

## Known weaknesses of this particular encoding

- Links are uneven across repositories and were written in one pass; ACT-001↔ACT-004 (two formulas that feed each
  other) has no link.
- 16 entities are used by a single statement.
- Fact attribute names were invented per statement; only one key occurs twice.
- A second encoder agreed on entities (Jaccard 0.89 given the entity list) but not on links (0.32) or fact keys
  (0.10); see `../experiments/results.json`, section `e_encoder_agreement`.
