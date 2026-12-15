# Normalizer notes: team A, repo `immich`, discovery set, no-glossary variant

Input: the 38 observations with `repo = immich` in `observations/_combined/discovery.jsonl` (IMM-001 to IMM-038).
Rules followed as frozen: `FORMAT.md`, `rules/controlled-language.md`, `rules/atomicity.md`, `rules/ambiguity.md`, `rules/NORMALIZER_GUIDE.md`.
Not read: `rules/terminology.md`, `glossary/`, held-out data, evaluations, other teams' or repos' output.

Build script (hand-written statements, one call per statement): `/tmp/claude-1000/s/129898598010/scratchpad/norm_A_immich/build.py`, with `vocab.py` (hand-written vocabulary) and `lib.py` (JSONL writer, term matcher).

## 1. Counts

| | |
|---|---|
| observations | 38 (8 copied from the designer's pilot: IMM-002, 007, 008, 014, 017, 020, 026, 036; 30 normalized here) |
| statements | 193 (48 from the pilot, 145 new); mean 5.1 per observation, min 1 (IMM-026), max 11 (IMM-038) |
| concepts in `local_vocabulary.jsonl` | 156 (42 pilot ids reused, 114 new); 28 definitions say "possibly the same as ..." |
| term occurrences | 514 |
| normalizable | full 34, partial 4 (IMM-034, 035, 036, 037), none 0 |
| patterns | event 85, ubiquitous 57, state 14, formula 7, transition 6, ordering 6, open-question 6, authorization 3, source-note 3, non-guarantee 2, invariant 2, conditional 1, table 1, unpatterned 0 |
| modalities | OBSERVED 87, MUST 61, OBSERVED NOT 18, MUST NOT 11, UNKNOWN 6, CAN 4, NONE 3, NOT GUARANTEED 2, MAY 1 |
| status_basis | inherited 153, stated 15, unknown-obs-fact 9, uncertainty-default 8, voice 8 |
| confidence | high 141, medium 50, low 2 |
| relations | 109: refines 50, consequence-of 20, part-of 14, depends-on 9, conflicts-with 8, alternative-of 5, exception-of 3 |
| flags | 99 entries (29 statements with assumptions, 58 with ambiguities): MODALITY 23, SYNONYM 19, REFERENT 18, IMPLIED 15, CONFLICT 7, QUANTIFIER 6, STATUS 3, TIME 3, BOUNDARY 2, LIMITATION 2, UNIT 1 |
| ambiguous segments `[[ ]]` | 4 (IMM-010.n7, IMM-017.n7, IMM-022.n1, IMM-032.n6) |
| residual / dropped | 0 / 0 |
| verbatim coverage | mean 98 %, min 92 % |

Linter: `errors: 0   warnings: 1`. The one warning is `IMM-002.n2: no terms` ("... the System MUST return 204."). The pilot's only term there was `assets` taken from the endpoint path `DELETE /assets`, which guide step 9.8 excludes. The statement has no domain noun phrase, so the warning stays.

## 2. Judgment calls (honest count)

Self-reported `decisions` over the 38 records: **230** (mean 6.1, max 12).

- 139 are recorded in the output and counted mechanically: 99 flag entries, 40 statements with a non-inherited status.
- 91 are split / merge / WHILE-versus-IF / pattern choices, counted by me per observation after writing. This part is an estimate and probably low.

Not included in the 230, but real: the wording of every repeated leading clause (I rewrote noun phrases such as "Deleting assets", "On permanent deletion", "when the file comes back" into `WHEN` clauses about 25 times), the choice of relation type (50 `refines`, many of which could be `part-of` or `depends-on`), and about 114 concept-id decisions. My estimate of points where a second careful normalizer could differ is 9 to 12 per observation, so 350 to 450 in total.

The pilot records keep the pilot's own `decisions` numbers; I did not recount them.

## 3. What I changed in the pilot statements

Texts, spans, status and flags of the 48 pilot statements are unchanged. Changed:

1. **Terms taken from endpoint paths and identifiers were removed** (guide 9.8): `assets` in `DELETE /assets` and `GET /assets/:id` (IMM-002, IMM-020), `trash` in `POST /trash/empty` (IMM-014) and in `!features.trash` (IMM-020.n3).
2. **Verb and participle mis-tags removed**: `trash` in "ALWAYS trash regardless of the setting" (IMM-020.n5); `deleted` → `status=deleted` in "the deleted asset was the primary" (IMM-026.n1).
3. **Relation removed**: IMM-026.n1 `depends-on IMM-027`. The observation does not name IMM-027, and guide step 7 allows cross-observation ids only when it does.
4. **Terms added** that the pilot script missed because the surface was not in its list: `deleteOnDisk`, `asset-delete websocket event`, `duplicate-resolution path`, `integrity-report deletion`, `permanently delete`, `user`, `trashing` (the last inside the ambiguous segment of IMM-017.n7).
5. Every copied statement carries `"from_pilot": true`.

Concept ids of the pilot are reused unchanged. Two definitions were extended (`trash-disabled`: IMM-016 does equate it with `trash.enabled = false`; `deletedat` now also covers "deletedAt column").

## 4. Where the rules were unclear, contradictory or did not fit

### 4.1 Contradictions between rule files

- **Does a `SOURCE NOTE:` make an observation `partial`?** `controlled-language.md` §6 says both escapes "make the observation at most `partial`". Guide step 10 says `full` = "every behavior is in a patterned statement and `residual` is empty", and a source note is by definition not behavior. The linter enforces only the `unpatterned` half. I followed §6 (IMM-034 is `partial`). The effect on my work: to avoid turning observations partial for a remark about a test title, I put such remarks into `uncertainty_notes` or `source_conflict` instead of a `SOURCE NOTE` (IMM-004, IMM-016, IMM-028, IMM-032). So the rule changed where content went.
- **Coverage caveats: statement or side field?** Guide step 2 sends text "about tests, docs, naming, coverage" to a `SOURCE NOTE:` statement. `ambiguity.md` §4 sends "No test asserts timing" to `uncertainty_notes`. Same kind of sentence, two destinations. I used `uncertainty_notes` when the sentence qualifies a behavior statement and `SOURCE NOTE` only when the claim itself is about verification (IMM-034). Affected: IMM-004, 005, 011, 018, 019, 024, 030, 031, 033.
- **A doc sentence with two readings, one of which the observation rejects** (IMM-028). `ambiguity.md` §5.2 says: wording that the observation resolves goes to `source_conflict`, no statement. §5.1 plus the §4 status table ("could be read as" → voice statement, inferred/intended) says: write the other reading as a statement. I applied §5.2 in IMM-028 and §4 in IMM-018.n5, because IMM-028 states which reading is right and IMM-018 does not. A second normalizer can defend the opposite choice in both.
- **Readings compared with code: statement or residual?** `controlled-language.md` §6.4 sends "comparisons between two rules or two readings" to `residual`; `ambiguity.md` §4 wants a low-confidence voice statement. IMM-018.n5 ("An asset in the trash MUST have a per-asset fixed deletion date.") is built from a three-word doc quote. I am not sure that statement should exist.
- **An ambiguous segment and `normalizable`.** A statement whose disputed clause sits verbatim in `[[ ]]` is not in controlled form, but guide step 10 does not make the observation `partial` for it. IMM-032 is `full` with n6 ending in `[[- unless the asset's status is 'trashed']]`.

### 4.2 Gaps

- **Absence stated as fact inside an explicit/intended observation** (IMM-006 "There is no separate 'trash' or 'restore' permission"). `MUST NOT` is forbidden for a rule by omission (`controlled-language.md` §6.9, `ambiguity.md` §6.3). `IS OBSERVED TO` with `intent = intended` needs a `LIMITATION:` entry, and this is not a limitation. The non-guarantee has the wrong meaning. No form is left. I escaped by giving the statement its own status from the words "in the code I searched" in `conflicts` (stated → inferred/observed). Without those words I would have had to use `UNPATTERNED:`.
- **`intent = intended` on a whole observation forces `MUST` on mechanism sentences.** IMM-019.n1 "The retention sweep MUST select by deletedAt ONLY, not by status.", IMM-032.n1 "External-library scan and the trash MUST share the deletedAt column." Nobody requires these; they are how the code achieves the intended outcome. The rules give no way to say "intended outcome, observed mechanism" unless the text marks the clause.
- **"cannot" with `intent = intended`** (IMM-011.n1) gives `MUST NOT restore`, a prohibition, where the observation describes a silent no-op. The `MODALITY` flag records it; the text still reads wrong.
- **No keyword for "would"** (already in the pilot log). Used `IS OBSERVED TO` + `MODALITY` in IMM-013.n6, IMM-027.n5, IMM-031.n5. In each case nobody observed anything.
- **A doc's prediction of an unwanted effect** (IMM-023 FAQ "will re-appear in the main timeline"). Voice gives explicit/intended, `MUST re-appear` is forbidden as limitation → obligation, so the result is `IS OBSERVED TO "re-appear ..."` + `LIMITATION`. The keyword says "the implementation does this"; the source is a FAQ sentence and the observation says the mechanism was not found.
- **"the only way to X is Y"** (IMM-011.n5): no keyword. Written `CAN ... ONLY by ...`.
- **"can still fetch"** (IMM-001.n5): between `MAY` (permission) and `CAN` (possible outcome). I chose `MAY`; this is the only `MAY` in the repo.
- **`voice` for a code voice.** The `conflicts` field of IMM-019 says what the *code* does, against the docs. `status_basis = voice` is defined for doc / test / spec voices only (result explicit/intended). I used `stated` (inferred/observed) for IMM-019.n5 and n6.
- **`stated` gives epistemic, not intent.** "Mechanism (inferred)", "Consequence (inferred)", "(inferred from the handler)" state the epistemic status but say nothing about intent. I set intent to `unclear`, borrowing from `uncertainty-default` (IMM-011.n6/n7, IMM-016.n3, IMM-021.n4/n5, IMM-024.n3, IMM-029.n5). The rules do not say this.
- **Non-guarantee "written positively"** reads backwards for negative findings about things nobody wants: IMM-037.n2 "it is NOT GUARANTEED THAT a transition out of status "deleted" other than row removal exists", IMM-029.n4 "... THAT the album membership row is removed". A non-guarantee also inherits `intent`, which means nothing for it.
- **"regardless of <noun phrase>"** (IMM-016.n2 "regardless of the configured trash.days value"). The mapping `EVEN IF X` needs a condition; inventing one adds content. Kept verbatim, as the pilot did in IMM-020.n5.
- **"always" that means "unconditionally, unlike the next clause"** (IMM-022.n1). `MUST ALWAYS` would classify as `invariant`, which the rules define as holding across all operations. I kept the source's lowercase "always", so the word is in the text but is not a controlled word.
- **`ONLY IF` loses the asserted branch.** "only when count > 0 does it notify ..." (IMM-012), "decreases ... but only for assets that ..." (IMM-024), "is also queued ... but only if ..." (IMM-025), "only when deleteOnDisk was requested AND ..." (IMM-022). Each source asserts the effect and the necessary condition. `ONLY IF` alone states only the condition. I flagged `MODALITY` seven times; an `IF AND ONLY IF` form is missing.
- **Scope of "only" over a set of effects** (IMM-010 "only the resource-change notification is conditional on count > 0"): the statement that the *other* effects are unconditional exists only as the sum of n6 and n7.
- **Scope of one "unless" over two effects** (IMM-032): `UNLESS` cannot be written without choosing. One sibling carries the keyword, the other carries the source words in `[[ ]]`.
- **Race conditions without an outcome** (IMM-031 "(b) is a race with the AssetDelete job"): `CONCURRENTLY` needs two triggers and an outcome. Went to `uncertainty_notes`.
- **Hedged mechanism** (IMM-023 "presumably a later library scan re-imports the surviving file as a new asset"): not a statement (hedge), not a question in this observation. Went to `uncertainty_notes`.
- **Trigger-less noun-phrase subjects.** "Trashing ...", "Disabling trash ...", "File removal ...", "The re-upload ..." are events used as grammatical subjects. I sometimes rewrote them as `WHEN` clauses and sometimes kept them as subject, which changes the pattern between `event` and `ubiquitous` (47 of the 145 new statements are `ubiquitous`; perhaps 15 are of this kind). The rules do not say which to prefer.
- **Standalone-ness of the object.** Siblings repeat the leading clauses, but a later trigger in the same sentence does not: IMM-032.n6 to n8 say "WHEN the file comes back"; "the file" is the library file of n2. Read alone, the statement is underspecified. Repeating the earlier trigger would add words the source does not have.

### 4.3 Vocabulary rules

- **One identifier, two things.** `AssetDelete` is a job and an event (IMM-021). Guide 9.3 makes the slug the lowercased identifier for both. I kept the pilot's `immich/assetdelete` for the job and invented `immich/assetdelete-event`.
- **Identifier variants.** `deletedAt` and `asset.deletedAt` (IMM-029) are the same column. Rule 9.3 gives two slugs, rule 9.7 forbids merging because no observation equates them. Two concepts, "possibly the same". Same for `Permission.AssetDelete` and "API permission asset.delete".
- **Overloaded "trashed" and the one-surface-one-concept linter rule.** The pilot bound the bare surface `trashed` to `status=trashed`. IMM-008 says "trashed" also means "deletedAt set". Several observations use the word without saying which (IMM-011, 012, 015, 027, 028, 029, 030, 031). I created `immich/trashed-asset` ("an asset called trashed, sense not stated") and `immich/trashed-offline`, and left the bare word untagged elsewhere. The uncertainty is thereby moved into concept ids, where a comparison by concept id will not see that `trashed-asset` and `status=trashed` may be the same.
- **Words used as noun and verb.** `trash`, `restore`, `deleted`, `count`, `status` are concepts as nouns and ordinary words as verbs or in another sense ("status duplicate" in IMM-030, "the library is shared with" in IMM-028). The linter's surface rule is purely lexical. I tagged these bare words only by explicit opt-in per statement. This is invisible judgment (21 of the 145 new statements carry such an opt-in).
- **"Do not merge" produces many near-duplicates.** 28 of 156 definitions say "possibly the same": `owner` / `asset-owner`; `retention-period` / `retention-window`; `retention-sweep` / `deletion-check` / `assetdeletecheck`; `actual-removal` / `real-deletion` / `physical-removal` / `permanent-deletion`; `external-library-scan` / `library-scan`; `change-notification` / `resource-change-notification`; `count` / `returned-count`; `web` / `web-client`; `pending-deletion` / `pending-permanent-deletion` / `status=deleted`. I followed the rule. A reader of the repo would merge most of them.
- **Generic-word exclusion is soft.** "request", "id", "ids", "file", "the code", "path", "row", "timestamp" were not tagged. "user", "caller", "owner", "session" were. The boundary is mine.

### 4.4 `detail`

Not normalized, as the guide says. Behavior that exists only there and is lost: IMM-001 (event AssetTrashAll, resource-change notification), IMM-004 (admin non-owner: deny), IMM-007 (sixth transition, pilot), IMM-009 (`idempotent: true`, per-user scope), IMM-015 (`int >= 0`), IMM-025 (exact count condition), IMM-032 (five-row truth table). One `detail` string was used as a `source_spans` entry: IMM-015.n4 ("trash.days (int >= 0, default 30)") to support reading "with 30 days" as the default of `trash.days`.

## 5. What I could not normalize safely

Nothing went to `residual` or `UNPATTERNED:`. The following are in controlled form but I do not trust them to mean what the observation means:

| statement | problem |
|---|---|
| IMM-018.n5 | doc-voice reading constructed from the quote 'until the deletion date'; confidence low |
| IMM-014.n4 (pilot) | test title as `MUST`; confidence low |
| IMM-023.n6, n7 | FAQ sentences as `IS OBSERVED (NOT) TO`; nobody observed them |
| IMM-011.n1 | "cannot be restored" as `MUST NOT` |
| IMM-011.n5 | "the only way to restore ..." as `CAN ... ONLY` |
| IMM-013.n6, IMM-027.n5, IMM-031.n5, IMM-036.n3 to n5 (pilot) | "would" as `IS OBSERVED TO` |
| IMM-032.n6, IMM-010.n7, IMM-022.n1 | essential part inside `[[ ]]` |
| IMM-003.n4 | indistinguishability as a plain `MUST be indistinguishable` |
| IMM-037.n2, IMM-029.n4 | non-guarantees with a positive proposition nobody expects |
| IMM-019.n1, IMM-032.n1 | mechanism as `MUST` |

The four `partial` observations: IMM-035, 036, 037 are open questions with facts found while looking; IMM-034 is mainly about missing end-to-end verification (one behavioral rule, two source notes, one voice statement).

Content carried only in side fields, not in any statement: the evaluation "Harmless in effect because ..." (IMM-013), the test-title remark about "Immediately" (IMM-016), the docs' "move it to trash" versus "appears as trashed" (IMM-032), the two readings of the partner-sharing doc sentence (IMM-028), "clients may use the isTrashed hint - not examined" (IMM-030), the race remark (IMM-031), the presumed re-import mechanism (IMM-023). A consumer that reads only `text` loses all of these.

## 6. Effort

One agent session, one pass; I have no wall-clock measurement. Shares of the work, roughly: reading the five rule files, the linter and the pilot a quarter; writing the 145 new statements half; vocabulary and term review a quarter. The linter passed with 0 errors on the first run because pattern and modality are computed from the text; it found no semantic problem. All corrections after the first run came from my own re-reading: four cross-observation relations and `see_also` entries that the observation did not name, one wrong `partial`, six wrong or missing term tags.

No independent check of the statements against the observations was made by a second reader.
