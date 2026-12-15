# CHANGE_NOTES: immich change normalization (variants B and C)

Input: `input_changes.jsonl`, 46 changes (27 `add`, 19 `modify`, 0 `remove`). Every line was normalized independently; several lines carry an identical `new_claim` under different `case_id`s (IMM-024 x2, IMM-006 x2, IMM-025 x2, IMM-026 with '3' x2) and received identical statements.

Outputs: `statements_B.jsonl` (step 1, no glossary), `statements_C.jsonl` (step 2, glossary `discovery-v1`, sha256 `0b79641548149569a2f3e60563535956d29a0f4f01043d4ba25419f1e31d34bc`). The glossary and `terminology.md` were read only after step 1 was written.

## 1. Counts

| | value |
|---|---|
| changes | 46 (add 27, modify 19, remove 0) |
| statements | 124 (from add: 47, from modify: 77) |
| statements per change | mean 2.70, min 1, max 8 |
| patterns | event 61, ubiquitous 31, state 11, formula 7, invariant 4, authorization 4, table 3, ordering 2, conditional 1 |
| modalities | MUST 99, MUST NOT 24, MAY 1 |
| confidence | high 71, medium 53, low 0 |
| assumptions / ambiguities entries (B) | 42 / 74; 2 statements with an ambiguous segment `[[...]]` |
| modify: new statements vs accepted statements of the same observations | 77 new vs 84 accepted (summed over the 19 modify lines) |
| modify: `change` field | unchanged 18, modified 41, added 18 |
| modify: accepted statements without a partner in the new claim | 25 (listed per change below) |
| judgment calls, step 1 (self-reported) | 199 (116 recorded assumptions/ambiguities + 83 split / pattern / alignment choices), mean 4.3 per change |
| judgment calls, step 2 (mapping) | about 62 distinct surface decisions (see section 4) |
| lint (`rules/lint.py`, run on a scratch copy with change ids as observation ids) | 0 errors, 1 warning (no terms on `K008.a.IMM-009.n6`) |

## 2. Statements per change

| change_id | op | n | change field (modify) | accepted statements without partner | judgment calls (step 1) | mapping labels (C) |
|---|---|---|---|---|---|---|
| K135.a.IMM-017 | modify | 5 | modified 1, added 4 | n2, n3, n4, n5, n6, n7, n8 | 8 | exact 9, alias 3, subtype 1, unmapped 2 |
| K112.a.IMM-X12 | add | 2 |  |  | 4 | exact 3, ambiguous 1, unmapped 3 |
| K065.b.IMM-X15 | add | 1 |  |  | 1 | exact 1, alias 1, subtype 1, ambiguous 1, unmapped 1 |
| K065.a.IMM-025 | modify | 1 | modified 1 | n2 | 4 | exact 2, alias 1, subtype 2, ambiguous 1 |
| K104.b.IMM-N03 | add | 3 |  |  | 6 | exact 10, related 2, unmapped 2 |
| K150.a.IMM-N53 | add | 2 |  |  | 6 | exact 4, alias 1, related 1, unmapped 1 |
| K159.a.IMM-006 | modify | 4 | modified 3, added 1 | none | 7 | exact 2, alias 5, unmapped 2 |
| K117.a.IMM-024 | modify | 4 | added 2, modified 2 | n3 | 10 | exact 8, alias 6, ambiguous 1, unmapped 4 |
| K014.b.IMM-X13 | add | 1 |  |  | 2 | exact 1, alias 2, subtype 2 |
| K159.b.IMM-X16 | add | 2 |  |  | 3 | exact 4, alias 1, unmapped 2 |
| K033.b.IMM-X07 | add | 2 |  |  | 4 | alias 2, subtype 4, unmapped 3 |
| K162.a.IMM-X02 | add | 2 |  |  | 3 | exact 2, subtype 1, ambiguous 2, unmapped 5 |
| K095.a.IMM-X10 | add | 2 |  |  | 3 | exact 2, ambiguous 4, unmapped 5 |
| K104.a.IMM-032 | modify | 8 | unchanged 5, modified 2, added 1 | n8 | 5 | exact 7, alias 15, ambiguous 6, unmapped 5 |
| K105.a.IMM-X01 | add | 1 |  |  | 4 | exact 1, alias 1, related 1, ambiguous 1, unmapped 2 |
| K155.a.IMM-X06 | add | 2 |  |  | 4 | exact 3, alias 2, ambiguous 3, unmapped 1 |
| K040.a.IMM-N56 | add | 1 |  |  | 3 | exact 5, alias 1 |
| K009.b.IMM-X05 | add | 1 |  |  | 2 | exact 1, alias 2, subtype 2 |
| K008.b.IMM-010 | modify | 6 | modified 6 | n5 | 4 | exact 3, alias 6, related 1, ambiguous 3, unmapped 4 |
| K069.a.IMM-X09 | add | 1 |  |  | 3 | exact 3, related 1, unmapped 1 |
| K037.a.IMM-024 | modify | 4 | added 2, modified 2 | n3 | 10 | exact 8, alias 6, ambiguous 1, unmapped 4 |
| K010.a.IMM-016 | modify | 3 | unchanged 1, added 1, modified 1 | n3 | 6 | exact 4, alias 10 |
| K014.a.IMM-026 | modify | 1 | modified 1 | none | 2 | exact 3, alias 1, subtype 1, ambiguous 2 |
| K037.b.IMM-X14 | add | 1 |  |  | 1 | exact 2, alias 3 |
| K010.b.IMM-016 | modify | 3 | modified 1, added 2 | n1, n3 | 5 | exact 6, alias 6 |
| K119.a.IMM-014 | modify | 3 | modified 2, added 1 | n3, n4, n5 | 5 | exact 3, alias 6, unmapped 1 |
| K008.a.IMM-009 | modify | 6 | unchanged 4, added 2 | none | 3 | exact 4, alias 9, ambiguous 2 |
| K119.b.IMM-N01 | add | 2 |  |  | 7 | exact 5, alias 4, unmapped 2 |
| K061.b.IMM-X08 | add | 2 |  |  | 5 | exact 6, unmapped 2 |
| K135.a.IMM-015 | modify | 4 | modified 2, unchanged 2 | none | 5 | exact 5, alias 5, ambiguous 1, unmapped 1 |
| K061.a.IMM-006 | modify | 4 | modified 3, added 1 | none | 7 | exact 2, alias 5, unmapped 2 |
| K081.b.IMM-015 | modify | 4 | unchanged 3, modified 1 | none | 3 | exact 4, alias 6, ambiguous 1 |
| K135.b.IMM-N04 | add | 2 |  |  | 4 | exact 1, alias 1, subtype 1, ambiguous 1, unmapped 2 |
| K109.b.IMM-026 | modify | 1 | modified 1 | none | 1 | exact 3, alias 1, subtype 1, ambiguous 2 |
| K081.a.IMM-N02 | add | 1 |  |  | 3 | alias 1, unmapped 1 |
| K013.a.IMM-008 | modify | 4 | modified 3, added 1 | n3 | 3 | exact 8, alias 5 |
| K033.a.IMM-025 | modify | 1 | modified 1 | n2 | 4 | exact 2, alias 1, subtype 2, ambiguous 1 |
| K009.a.IMM-026 | modify | 1 | modified 1 | none | 2 | exact 3, alias 1, subtype 1, ambiguous 2 |
| K046.a.IMM-N52 | add | 1 |  |  | 3 | exact 3, alias 2 |
| K109.a.IMM-015 | modify | 4 | unchanged 3, modified 1 | none | 3 | exact 4, alias 6, ambiguous 1 |
| K008.a.IMM-038 | modify | 6 | modified 6 | n7, n8, n9, n10, n11 | 5 | exact 9, alias 2, unmapped 6 |
| K117.b.IMM-X04 | add | 2 |  |  | 7 | exact 2, alias 2, subtype 2, ambiguous 1 |
| K152.a.IMM-N54 | add | 3 |  |  | 5 | exact 3, unmapped 6 |
| K078.a.IMM-X11 | add | 4 |  |  | 6 | exact 9, alias 2, ambiguous 1, unmapped 1 |
| K051.a.IMM-N55 | add | 2 |  |  | 3 | exact 2, alias 2, ambiguous 2, unmapped 5 |
| K136.a.IMM-N51 | add | 4 |  |  | 5 | exact 7, alias 1, unmapped 2 |

Per-change remarks (what was awkward):

- `K135.a.IMM-017`: 'any more' / 'no longer' (reference to the previous version) cannot be carried; absence written as MUST NOT because a change is a decided requirement. Old n2..n8 (cron, defaults, lock, timing bound) have no partner in the new claim.
- `K112.a.IMM-X12`: Two not-done effects split. 'offline' names two things in one sentence (service, asset flag).
- `K065.b.IMM-X15`: Relative clause 'whose motion video is referenced by no other asset' written as IF.
- `K065.a.IMM-025`: 'always ... whether or not' written as EVEN IF, not as an invariant (MUST ALWAYS). Old n2 ('a shared motion asset MUST survive') has no partner.
- `K104.b.IMM-N03`: 'Once ...' written as WHEN (could be WHILE the asset is in the trash). 'can be stopped only by' has no exact keyword. 'takes out of the trash or restarts' split into two prohibitions.
- `K150.a.IMM-N53`: 'need not send' written as MAY omit. 'when the administrator has disabled the trash' written as WHILE with the claim's own words, not with the accepted 'trash is disabled'.
- `K159.a.IMM-006`: The endpoint list of old n2 is now two requirements (n2, n3). Old n1 (absence of a permission, observed) becomes an existence requirement. The old source_conflict text (test title) is outside the new claim and is not carried.
- `K117.a.IMM-024`: Trigger moved from permanent deletion to trashing; new restore rule. 'This applies only to' distributed over n1 and n2 as ONLY IF. Old n3 (from uncertainty: trashed assets still count against usage/quota) has no partner and is not carried.
- `K014.b.IMM-X13`: A concrete scenario (fixed stack size); written as given, not generalized. 'stay stacked' and 'same primary' kept together.
- `K159.b.IMM-X16`: Two permitted actions split into two authorization statements (each verifiable alone); the pilot kept such lists in one statement in places, so this is a judgment call.
- `K033.b.IMM-X07`: 'If ... share' is the claim's leading condition but the skeleton forces WHEN before IF. General property (complete) and concrete meaning (motion part still there) split.
- `K162.a.IMM-X02`: Effect and the consequence the claim derives ('so') split.
- `K095.a.IMM-X10`: Response and the not-done effect split.
- `K104.a.IMM-032`: n1..n5 identical to the accepted statements. The UNLESS exception is gone: n6, n7 change, old n8 (preserve the user's trashed state) has no partner, n8 is new. The old uncertainty note is outside the new claim and is not carried.
- `K105.a.IMM-X01`: A concrete scenario (two weeks, default configuration); written as given. The claim's words 'item', 'permanently removed' are kept, not renamed to asset / permanently deleted.
- `K155.a.IMM-X06`: General rule written as an invariant (MUST ALWAYS); the concrete case after the colon as a separate statement using REPEATED.
- `K040.a.IMM-N56`: 'that is not offline' written as IF; 'with deleteOnDisk requested' kept inside the WHEN clause. One statement: 'together with' makes the two removals a joint effect.
- `K009.b.IMM-X05`: A concrete scenario (fixed stack size); written as given, not generalized. 'stay stacked' and 'same primary' kept together.
- `K008.b.IMM-010`: Status changes from inferred/unclear to explicit/intended, so every statement changes its modal keyword (IS OBSERVED TO -> MUST). Old n5 (count is not the number actually restored) has no partner. Old uncertainty_notes / source_conflict are outside the new claim and are not carried.
- `K069.a.IMM-X09`: '720 hours or more' kept as written (not converted to days).
- `K037.a.IMM-024`: Trigger moved from permanent deletion to trashing; new restore rule. 'This applies only to' distributed over n1 and n2 as ONLY IF. Old n3 (from uncertainty: trashed assets still count against usage/quota) has no partner and is not carried.
- `K010.a.IMM-016`: n1 identical to the accepted statement. The queuing rule (old n2) loses its subject 'the deletion check' and its added trigger, and becomes a consequence ('so') of n1 and n2. Old n3 (from uncertainty) has no partner.
- `K014.a.IMM-026`: Same decision table as the accepted statement, with changed numbers.
- `K037.b.IMM-X14`: Two triggers with one identical outcome kept in one statement (WHEN a OR b).
- `K010.b.IMM-016`: Old n1 (retention window treated as 0 days) and old n3 have no partner. Old n2 (deletion check queues every asset) aligned with n1 (deletion check does nothing): same state and subject, opposite effect. 'after which' written as a WHEN trigger, not as an ordering statement.
- `K119.a.IMM-014`: Polarity of the accepted n1/n2 is reversed. Old n3 (still reported as trashed and offline), old n4 (test-title voice, from conflicts) and old n5 (from uncertainty) have no partner; the test-title voice now agrees with the claim but is outside the new claim and is not carried.
- `K008.a.IMM-009`: Four accepted statements unchanged; n3 (event when at least one row restored) and n6 (no event when nothing to restore) are new. New statements are numbered in reading order, so the old n3, n4 are now n4, n5.
- `K119.b.IMM-N01`: 'in only two ways: a, or b' kept as one statement (ONLY IF (a) OR b): the completeness claim is the rule. 'restored' is used for a file here, not for the trash restore; the surface is bound to the restore event in the accepted vocabulary, so it is not listed as a term.
- `K061.b.IMM-X08`: Two permitted actions split into two authorization statements. 'bring it back out again' kept in the claim's words; not renamed to 'restore'.
- `K135.a.IMM-015`: Trigger of the queuing rule changes from the recurring job to the owner opening the trash view; 'automatically' is replaced by 'but only on demand'. Aligned n2 with the accepted n2 (same effect, different trigger and subject). Defaults unchanged.
- `K061.a.IMM-006`: The endpoint list of old n2 is now two requirements (n2, n3). Old n1 (absence of a permission, observed) becomes an existence requirement. The old source_conflict text (test title) is outside the new claim and is not carried.
- `K081.b.IMM-015`: Only the default of trash.days changes; n1..n3 identical to the accepted statements.
- `K135.b.IMM-N04`: General property and concrete bound split. The soft bound 'at the latest about one day after' has no keyword: ambiguous segment.
- `K109.b.IMM-026`: Same decision table as the accepted statement, with changed numbers and a changed promotion rule.
- `K081.a.IMM-N02`: 'rejected ... unless' written as MUST reject ..., UNLESS. Two triggers (save, startup) with one outcome kept in one statement.
- `K013.a.IMM-008`: Derivation of isTrashed switches from deletedAt to status. Old n3 ('isTrashed and status "trashed" CAN disagree') has no partner. n4 is a new consequence.
- `K033.a.IMM-025`: 'always ... whether or not' written as EVEN IF, not as an invariant (MUST ALWAYS). Old n2 ('a shared motion asset MUST survive') has no partner.
- `K009.a.IMM-026`: Same decision table as the accepted statement, with changed numbers.
- `K046.a.IMM-N52`: 'always ..., including for X' written as EVEN IF X.
- `K109.a.IMM-015`: Only the default of trash.days changes; n1..n3 identical to the accepted statements.
- `K008.a.IMM-038`: Status changes from inferred/observed to explicit/intended, so every statement changes its modal keyword (IS OBSERVED TO -> MUST). The sentence about 'Restore all' is gone: old n7, n8 have no partner; 'restore all' joins the trigger of n4. Old n9..n11 (from uncertainty) have no partner and are not carried.
- `K117.b.IMM-X04`: 'As long as' written as WHILE. 'storage quota' and 'the space' kept in the claim's words, not renamed to storage usage.
- `K152.a.IMM-N54`: Limit, rejection and the explicit order ('before any access check') are three statements.
- `K078.a.IMM-X11`: Two not-done effects and two positive effects after the colon: four statements. 'never' written as MUST NEVER (pattern invariant, although there is a trigger). The verb 'trash' is not listed as a term: the surface is bound to the entity 'trash'.
- `K051.a.IMM-N55`: Display rule and the formula of the displayed value split (formula never split further). 'today plus trash.days' kept as written.
- `K136.a.IMM-N51`: General property ('best-effort') and its three concrete means split. The verb 'trashed' is not listed as a term (surface bound to status 'trashed' in the accepted vocabulary; here it names the action).

## 3. Term mentions by mapping label (variant C)

462 term mentions in C (B has 406; C adds 56 mentions that the glossary makes linkable and B's guide excludes or that B bound to another surface: endpoint paths, bare `deletion` / `deleted` / `remain` / `in the trash`, the verbs `trash`, `expire`).

| mapping | mentions | share |
|---|---|---|
| exact | 179 | 38.7% |
| alias | 137 | 29.7% |
| subtype | 21 | 4.5% |
| related | 6 | 1.3% |
| ambiguous | 41 | 8.9% |
| unmapped | 78 | 16.9% |

`text` differs from `text_b` in 11 statements (R7.3: a selected candidate of an overloaded word must be named). 48 `ambiguities` entries were added in C for ambiguous / conflicting glossary terms; 15 statements that had no ambiguity in B have one in C. `confidence` was NOT changed between B and C, so some C statements are `high` with a glossary-level ambiguity: the confidence rule of `ambiguity.md` and the mandatory flag of `terminology.md` section 7 pull in different directions.

Text changes: bare `restore`/`restoring`/`restored` -> `trash restore` (IMM-006.n4, IMM-024.n2, IMM-N03.n1, IMM-N01.n2) or `(file restoration)` (IMM-N01.n1); `AssetDelete` -> `the job AssetDelete` (IMM-015.n2, three changes); `"deleted"` -> `status "deleted"` (IMM-014.n2); `empty` -> `empty trash` (IMM-N01.n2).

### New concepts (unmapped, `new:` ids): 37 ids

These are the proposal records of terminology.md section 10 (definition from the claim only; nearest terms in the note).

| proposed id | surfaces | change observations | note |
|---|---|---|---|
| `new:immich:access:AccessCheck` | access check | IMM-010, IMM-N54 | candidate permission: A check on whether the caller may act on the submitted ids. Nearest: access:AssetDeletePermission (the grant, not the act of checking), access:NotFoundOrNoAccess (the outcome). |
| `new:immich:access:ApiKey` | API key | IMM-X08, IMM-X16 | candidate entity: A credential that can be limited to named permissions. Nearest: access:Caller (the principal, not the credential). |
| `new:immich:access:AssetRestorePermission` | API permission asset.restore; restore permission | IMM-006 | candidate permission: 'a separate restore permission', equated by the claim with the API permission asset.restore. Nearest: access:AssetRestoreAccess (conflicting). |
| `new:immich:asset:AssetId` | asset ids | IMM-N54 | candidate attribute: Identifier of an asset as listed in a request. Nearest: asset:Asset (the entity, not its id). |
| `new:immich:asset:BackgroundJob` | background job | IMM-038 | candidate operation: The background job that actually removes an asset. Nearest: asset:AssetDeleteJob (likely the same; the claim does not name the job). |
| `new:immich:asset:BackgroundProcess` | background process | IMM-N03 | candidate actor: Any process acting without a user request. Nearest: trash:RetentionSweep, library:LibraryScan (instances, not the class). |
| `new:immich:asset:BackgroundQueue` | background queue | IMM-014 | candidate entity: The queue of background jobs that drains after POST /trash/empty. Nearest: asset:AssetEmptyTrashJob, asset:AssetDeleteJob (jobs in the queue). |
| `new:immich:asset:BestEffortDelete` | best-effort | IMM-N51 | candidate state: Property of DELETE /assets: ids not owned are skipped, the rest is processed. Nearest: asset:DeleteAssets (defined as all-or-nothing), asset:FileRemoval (also called best-effort, different thing). |
| `new:immich:asset:DiskSpace` | disk space | IMM-N04 | candidate quantity: Disk space held by the files of trashed assets. Nearest: asset:StorageUsage (per-owner accounting, not disk). |
| `new:immich:asset:IdenticalCopy` | identical copy; trashed copy | IMM-X02, IMM-X10 | candidate entity: An existing asset that is an identical copy of an uploaded file. Nearest: asset:Asset (possibly a subtype; the claim says 'copy', not 'asset'), asset:Duplicate (ambiguous). |
| `new:immich:asset:MotionPart` | motion part | IMM-X07 | candidate entity: The motion part of a live photo. Nearest: none in the glossary; possibly the same as the motion video / motion-video asset. |
| `new:immich:asset:MotionVideo` | motion video | IMM-X07, IMM-X15 | candidate entity: The motion video of a live photo. Nearest: none in the glossary; possibly the same as the motion-video asset. |
| `new:immich:asset:NotificationChannel` | channels | IMM-038 | candidate entity: A channel through which clients are told about trash state changes. Nearest: asset:ResourceChangeNotification, asset:OnAssetTrash (what is sent, not the channel). |
| `new:immich:asset:RecordedFileSize` | recorded file size | IMM-024 | candidate quantity: The asset's recorded file size: exif fileSizeInByte, 0 if unknown. Nearest: asset:StorageUsage (the sum it changes). |
| `new:immich:asset:RequestValidation` | request validation | IMM-N54 | candidate operation: Validation of the request body before any access check. Nearest: none. |
| `new:immich:asset:Server` | server | IMM-N53 | candidate actor: The server, as opposed to the client that decides the force flag. Nearest: access:Client (the other side). |
| `new:immich:asset:SkippedId` | skipped ids | IMM-N51 | candidate entity: An id that DELETE /assets skipped because the caller does not own it. Nearest: access:NotFoundOrNoAccess (the outcome it replaces). |
| `new:immich:asset:Timeline` | timeline; timelines | IMM-X02, IMM-X11 | candidate entity: The timeline in which a user's assets are shown. Nearest: asset:Visibility (ambiguous; alias 'timeline visibility'). |
| `new:immich:asset:Upload` | uploaded | IMM-X02, IMM-X10 | candidate operation: Upload of a file. Nearest: asset:Duplicate (ambiguous; an outcome of upload). |
| `new:immich:asset:VisibilityDependentResource` | visibility-dependent resources | IMM-038 | candidate entity: Resources whose content depends on asset visibility and that are notified on trash/restore. Nearest: asset:Visibility (ambiguous). |
| `new:immich:library:LibraryFile` | library file | IMM-032 | candidate entity: A file of an external library, before or without an asset. Nearest: asset:OriginalFile (the asset's file). |
| `new:immich:library:LibraryId` | libraryId | IMM-024 | candidate attribute: Asset field libraryId; null when the asset does not belong to a library. Nearest: library:LibraryAsset (defined by libraryId not null). |
| `new:immich:library:ScanStart` | scan start | IMM-032 | candidate quantity: Start time of the library scan, used for deletedAt. Nearest: library:LibraryScan. |
| `new:immich:system:MachineLearningOutage` | outage | IMM-X12 | candidate event: The machine-learning service being offline. No glossary context fits. |
| `new:immich:system:MachineLearningService` | machine-learning service | IMM-X12 | candidate actor: The machine-learning service, which can be offline. No glossary context fits (asset, trash, library, access); context 'system' is invented. |
| `new:immich:trash:AdminPage` | admin page | IMM-N55 | candidate entity: The admin page that shows the trash.days setting. Nearest: none (UI elements are not a glossary kind, R5.3). |
| `new:immich:trash:AutomaticDeletion` | automatic deletion | IMM-N55 | candidate operation: Automatic deletion of a trashed asset once it is eligible. Nearest: trash:RetentionSweep, trash:Expiry, asset:PermanentDeletion; the claim does not say which step is meant. |
| `new:immich:trash:AutomaticPurging` | automatic purging | IMM-X06 | candidate operation: Automatic purging of an asset in the trash at the end of the retention period. Nearest: trash:RetentionSweep, trash:Expiry, asset:PermanentDeletion; no source links the word 'purging' to any of them. |
| `new:immich:trash:DefaultConfiguration` | default configuration | IMM-X01, IMM-X09 | candidate setting: The configuration with every setting at its default. Nearest: trash:TrashDays, trash:TrashEnabled, trash:NightlyDatabaseCleanup (single settings). |
| `new:immich:trash:EarliestAutomaticDeletionDate` | earliest date on which an asset trashed today becomes eligible for automatic deletion | IMM-N55 | candidate quantity: Earliest date on which an asset trashed today becomes eligible for automatic deletion; today plus trash.days. Nearest: trash:DeletionDate (ambiguous docs phrase), trash:RetentionCutoff (now minus the window, the inverse). |
| `new:immich:trash:IdList` | id list | IMM-010 | candidate entity: The list of explicit ids submitted to POST /trash/restore/assets. Nearest: trash:SubmittedCount (its length). |
| `new:immich:trash:SystemConfiguration` | system configuration | IMM-N02 | candidate setting: The whole system configuration that is validated on save and on startup. Nearest: trash:TrashDays (one key of it). |
| `new:immich:trash:TrashItem` | item | IMM-X01 | candidate entity: An item in the trash. Nearest: asset:Asset (likely the same; no source links 'item' to it). |
| `new:immich:trash:TrashStateChange` | trash state change; trash state changes | IMM-038 | candidate event: A change of the trash state of assets (soft delete, restore, removal). Nearest: asset:SoftDelete, trash:TrashRestore, asset:PermanentDeletion (the single changes). |
| `new:immich:trash:TrashView` | trash view | IMM-015, IMM-017, IMM-N01 | candidate entity: The view of the trash that an owner opens. Nearest: trash:Trash (the feature and place, not the view). |
| `new:immich:trash:UserAction` | user action | IMM-N01 | candidate operation: An action a user takes in the trash (restore or empty). Nearest: trash:TrashRestore, trash:EmptyTrash (the two named instances). |
| `new:immich:trash:UserInteraction` | user interaction | IMM-N04 | candidate operation: Any interaction of a user with the system. Nearest: none. |

Must be flagged for a human (terminology.md section 7): every `ambiguous` mapping and every mapping to the conflicting `library:Offline` has an `ambiguities` entry in the statement. The `related` mappings (`administrator` -> access:Admin, `retention countdown` -> trash:RetentionWindow, `permanently remove` -> asset:PermanentDeletion, `number of assets actually restored` -> trash:ChangedCount, `nightly retention check` -> trash:RetentionSweep) and the unmapped ids of kind setting / state / actor / permission (DefaultConfiguration, SystemConfiguration, BestEffortDelete, MachineLearningService, BackgroundProcess, Server, AssetRestorePermission, AccessCheck) are flagged here and in the term `note`, not in `ambiguities`. `subtype` of asset:Asset occurs for the narrowing 'expired' and 'photo' in two or more changes: both should probably be terms.

## 4. Where the rules or the glossary did not fit

- **sid and the edit procedure.** The task fixes `sid = <change_id>.n<k>` and asks for the complete new statement set; NORMALIZER_GUIDE's edit procedure keeps old sids, never renumbers and keeps retired lines. I numbered in reading order of the new claim, wrote no `retired` lines, and recorded the alignment in extra fields: `aligns_with` (accepted sid), `change` (unchanged / modified / added) and `supersedes` (sha256 of the accepted text). Accepted statements without a partner are listed in section 2 only.
- **A modify line carries only `new_claim`.** 9 of the 25 partner-less accepted statements were derived from the accepted observation's `uncertainty` or `conflicts` fields (e.g. IMM-014.n4 test-title voice, IMM-016.n3, IMM-024.n3, IMM-038.n9..n11) and not from the claim; `source_spans` must be substrings of `new_claim`, so these could not be carried. Whether a claim edit is meant to delete them is not decidable from the input. The accepted `uncertainty_notes` / `source_conflict` side fields were dropped for the same reason.
- **Status of a change.** All statements are explicit / intended as instructed, so everything is MUST / MUST NOT. For observations whose accepted status was inferred/observed or inferred/unclear (IMM-008, IMM-010, IMM-017, IMM-038) every statement therefore changes its modal keyword even where the claim wording is identical (counted as `modified`). `status_basis` is set to `inherited` although there is no observation status to inherit.
- **Absence and negative claims.** 'There is no scheduled retention sweep any more', 'no background process ...', 'no asset is flagged' had to be written as MUST NOT; controlled-language 6.9 forbids MUST NOT for a rule by omission, but that rule assumes observed code, not a decided change. 'any more' / 'no longer' (reference to a previous version) has no construct and is not carried.
- **No keyword for sufficiency / possibility-with-necessity.** 'is enough to' (API key claims) was written as authorization `MUST allow ... TO`; 'can be stopped only by' and 'leaves ... in only two ways' as ONLY IF; 'need not send' as MAY omit. Each has a MODALITY flag.
- **'always ... whether or not / including' versus invariant.** Written as EVEN IF (IMM-025, IMM-N52); 'never' with a trigger (IMM-X11, IMM-017.n5) classifies as `invariant` because MUST NEVER takes precedence over the leading clause, although the rule is a response to one trigger.
- **Clause order.** IMM-X07's claim leads with 'If two live photos share ...' but the skeleton forces WHEN before IF; a relative clause ('whose motion video is referenced by no other asset', 'that is not offline') had to be turned into IF.
- **Scenario claims.** IMM-X13, IMM-X05, IMM-X01, IMM-X09 are concrete scenarios (a four-photo stack, two weeks, 720 hours). The rules send examples to an `examples` field of the rule they illustrate, but here the scenario is the whole claim, so it was written as a statement and not generalized.
- **List of actions: split or not.** atomicity section 2 (different effects) and section 3 (a list with one identical outcome) both apply to 'move to the trash and empty the trash' (IMM-X16, IMM-X08) and 'trashes or deletes' (IMM-X11). I split; the accepted IMM-006.n2 kept a comparable list in one statement, and I kept 'trashing nor permanently deleting' (IMM-X14) and 'on save and on startup' (IMM-N02) as one statement because they are triggers.
- **'This applies only to ...' (IMM-024).** The scope of 'This' over three preceding rules is not stated; distributed as ONLY IF over the trashing and restoring rules with a REFERENT ambiguity on all three.
- **One surface, one concept (step 1 linter rule).** The accepted vocabulary binds `trashed` to status 'trashed', `restored` to the trash restore and `trash` to the entity. Claims use `trashed` / `trash` as verbs and `restored` for a file coming back (IMM-N01); in B these mentions could not be listed as terms without breaking the rule. C links them (verb `trash` -> asset:SoftDelete, `(file restoration)`).
- **Glossary: bare response field `count`.** trash:Count is the disambiguation entry and also the only term for the raw field. IMM-010 (K008.b) redefines the count of restore-by-ids as the number actually restored, the opposite of the glossary's SubmittedCount reading. The statement that states the formula cannot use the selected candidate without becoming a tautology, so `count` / `returned count` stay mapped `ambiguous` to trash:Count with a note. R7.3 does not cover a statement that is itself the selecting rule.
- **Glossary definitions encode the accepted behavior.** Several terms define the very behavior a change alters (AssetDeletePermission 'required by ... all three trash endpoints', DeleteAssets 'all-or-nothing', StorageUsage 'decreased on permanent deletion', RetentionSweep 'recurring AssetDeleteCheck job', IsTrashed 'derived from deletedAt', AssetRestoreAllEvent 'not by restore all', Stack 'never fewer than 2'). I mapped by name/alias as the rules say (identity of the thing, not truth of the definition), but under 2.1(4) a reviewer could argue that the changed thing is no longer the same term. Most of the 19 modify lines touch such a term (not counted exactly).
- **access:AssetRestoreAccess (conflicting) versus a new asset.restore permission.** The change introduces exactly the permission whose non-existence is reading B of the conflicting term. Mapped `unmapped` (new:immich:access:AssetRestorePermission) with the nearest term in the note; mapping to the conflicting term would have resolved a conflict.
- **library:Offline has entity phrases as aliases of a state** ('offline asset', 'offline external-library asset'); mapping an entity mention to a state is what the glossary prescribes (label `alias`) but it loses the entity. The term is conflicting; a CONFLICT ambiguity was added except where the claim itself describes reading B (IMM-032, IMM-008).
- **Unlisted but obvious spellings.** `administrator` (name is 'Admin'), `nightly retention check` (aliases 'nightly check', 'deletion check'), `permanently remove`, `number of assets actually restored` had to be `related`, which forbids substitution, although each almost certainly denotes the term. `asset.delete` (bare identifier), `the check` (anaphor) and `DELETE /assets` (endpoint of DeleteAssets) were mapped alias / exact by judgment; a stricter reader would make them `related` too.
- **subtype used for qualified nouns.** Section 7 step 4 makes every qualified asset phrase (`expired asset`, `live photo`, `photo`, `uploaded photo`, `stacked asset`, `motion-video asset`, `non-primary photo`) a `subtype` of asset:Asset (21 mentions). This is correct by the rule but hides seven different concepts behind one id. `motion video`, `motion part`, `identical copy`, `item` were left `unmapped` because the claims do not call them assets.
- **No context for the machine-learning service.** None of the four contexts fits; the `new:` ids use an invented context `system`.
- **Overloaded `in the trash` / `trashed asset`.** trash:Trashed lists both as aliases of the ambiguous entry, so every claim that says an asset is 'in the trash' (5 statements) or speaks of 'trashed assets' (7 mentions) maps `ambiguous`, even where a product reader would not hesitate. Verb inflections of `restore` inside statements whose trigger already is a restore endpoint (IMM-009, IMM-010) were not linked separately.

## 5. Judgment calls

- Step 1: 199 (116 recorded `assumptions` / `ambiguities` entries; 83 split, merge, WHILE/WHEN/IF, pattern and old-new alignment choices, counted per change in section 2).
- Step 2: about 62 distinct surface decisions: 37 new ids (incl. choice of context and kind), 9 surfaces mapped `subtype`, 5 mapped `related`, 6 candidate selections for overloaded words (trash restore, file restoration, job AssetDelete, status "deleted", noun/verb `trash`, keeping `count` ambiguous), 5 lenient exact/alias calls (`asset.delete`, `asset.delete permission`, `the check`, `DELETE /assets`, `storage quota` via the weak alias 'quota').
- Alignment of modified statements with accepted ones is the least reliable part: the guide's criterion (same leading clauses, subject and kind of effect) fails whenever the change is precisely a new trigger (IMM-015.n2 K135.a, IMM-016 both branches, IMM-024.n3, IMM-014.n1).
