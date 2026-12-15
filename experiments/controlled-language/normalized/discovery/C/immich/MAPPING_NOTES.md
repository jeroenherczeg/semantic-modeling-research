# Mapping notes — team C, repo immich (glossary discovery-v1)

Input: `statements.jsonl` of team C's normalizer (186 statements, written without glossary). Output: `statements_C.jsonl`, `mapping_report.json`.
Glossary pin: `discovery-v1`, sha256 `0b79641548149569a2f3e60563535956d29a0f4f01043d4ba25419f1e31d34bc`. `glossary_version` is an object `{version, sha256}`.
Method, script checks and the general policies are the same as for temporal (see `../temporal/MAPPING_NOTES.md`, sections "How the mapping was made" and "Policies"). Mechanical additions here: the four endpoint spellings (`DELETE /assets`, `POST /trash/...`), `permanently delete(d)`, `expire/expiry`, `file comes back`. 12 observations were re-read.
`decisions` (173) = distinct (surface, concept, mapping) triples that needed a note, plus the 28 rewrite edits.

## Policies specific to this repo
1. **Status values.** Names are `Status trashed`, `Status deleted`, `Status active`. `status "trashed"` (adjacent, double quotes) was mapped `alias` as a quote-style variant of the listed `status 'trashed'` and left unchanged. A bare or quoted `trashed` / `deleted` used as a status value was rewritten to `status trashed` / `status "trashed"`; `active` has a bare alias and stayed. Result: `FROM status trashed TO active`, and the redundant `the status of the asset is status "deleted"` (same non-adjacent-qualifier problem as in temporal).
2. **`trash` verb vs noun.** `trash` is an alias of asset:SoftDelete and the name of trash:Trash, in two contexts. Rule 3(b) would make the bare word ambiguous unless "the observation says which context applies"; I let grammar decide (verb -> SoftDelete, noun -> Trash) and noted it on each mention. No rewrite, because the bare word is a listed surface of both.
3. **`count`.** Where the statement itself defines the meaning (IMM-009.n2, IMM-010.n4) I selected ChangedCount / SubmittedCount but did NOT rewrite, because `count` is the literal response field. R7.3 has no exception for literals. In IMM-012 nothing in the observation says what count is, so it is `ambiguous` even though the glossary definition of EmptyTrash would settle it (the observation outranks the glossary, R9.6).
4. **`user`.** Rewritten to `caller` in IMM-012.n3 and IMM-013.n1, where the same sentence of the observation identifies the user with the caller. This is the most interpretive rewrite in the run; it is flagged in `ambiguities` for IMM-012.n3. All other `user` mentions are `ambiguous`.
5. **`deletion` of files vs of an asset.** `queue ... files for deletion` -> rewritten to `for file removal` (IMM-022.n1/n2); `queue the motion-video asset ... for deletion (inheriting deleteOnDisk)` -> `for permanent deletion` (IMM-025.n1). The same word in the same pattern goes to two terms because of its object.
6. **`restore`.** Selected trash:TrashRestore wherever the statement ties restore to status 'trashed', to the delete permission, or lists it next to trash / force-delete; rewritten only where it is a noun (IMM-006.n3, IMM-007.n6, IMM-011.n6). `ambiguous` for an offline asset (IMM-011.n4).
7. **Bulk delete.** `Deleting assets` / `assets are deleted` in IMM-003 mapped to asset:DeleteAssets (the observation calls it "the bulk delete"), although DeleteAssets is not a candidate of asset:Deleted.

## Where the glossary did not fit
See `glossary_problems` in `mapping_report.json` (11 entries with sids). Most consequential:
- **library:Offline is `conflicting`**, so R7.2 puts an `ambiguities` entry on every statement that says "offline" (22 statements). None of them depends on reading A (a code comment). A conflict recorded on a frequent term swamps the review queue; the rules have no way to say "conflict noted, irrelevant here".
- **`trashed asset` / `in the trash` are surfaces of the disambiguation entry**: 12 statements ambiguous by construction. For several (IMM-029 album access requires deletedAt null; IMM-030 isTrashed: true) a reader would lean to isTrashed, but the observation does not say it for the noun phrase, so I did not select.
- **Removed / PermanentDeletion / StatusDeleted share near-identical aliases** (`physical removal`, `physical deletion`, `pending physical deletion`); IMM-012.n5 follows the alias to Removed against its own content. Five paraphrases of "really gone" (`actual removal`, `real deletion`, `stop existing`, `no longer exists`, `record removal`) hit no term and are `related`.
- **Aliases of another kind**: `album membership` on Album, `shared link` on SharedLinkHolder, `timeline visibility` / `non-archived` on Visibility, `trash is disabled` on TrashEnabled (the value is lost: `WHILE trash is disabled (trash.enabled = false)` is one term twice).
- **access:User** has only Caller and Owner as candidates; partner / other user / person are not covered.
- **Missing terms**: asset id, asset row, server (actor), stack member, ownership check (permission), main timeline, websocket event, upload.

## Things a human must look at
- All `ambiguous` mappings (48 mentions) and the uses of the conflicting terms (Offline; OfflineRetention in IMM-019.n4; AssetRestoreAccess in IMM-006.n1): `[mapper]` lines in `ambiguities`.
- All `related` mappings (39 mentions, table below).
- Unmapped mentions of a flag-worthy kind: actors `new:immich:access:Server`, `new:immich:trash:NonMicroservicesWorker`; permissions `new:immich:access:OwnershipCheck`, `new:immich:access:AssetAccessCheck`.
- Unmapped mentions that are probably not domain concepts and should be rejected: `code`, `database`, `background queue`, `config schema`.
- No `subtype` mapping was used in this repo: every narrower mention either had its own term or no broader term.
- Not mapped, deliberately: `204` / `400` / `200` status codes, `GET /assets/:id` (no term; occurs in IMM-002 and IMM-028 and probably should be one), `JobStatus.Failed`, `photos and videos` (IMM-028.n4), `bring ... back online` by a scan (not the same as library:FileRestoration, which is the user putting the file back).

## Honest limits
- `related` was used for definitional paraphrases (e.g. `number of ids submitted` for SubmittedCount) because section 7 forbids promoting an unlisted paraphrase to alias; a maintainer would probably just add the alias.
- The verb policy was applied by hand; `delete` as a verb was tagged only where it carries the statement (IMM-003, IMM-005, IMM-021.n5, IMM-023.n6, IMM-026/027).

## Table: related and subtype mappings

| mapping | surface | concept | statements |
|---|---|---|---|
| related | `"not found" and "no access"` | `immich:access:NotFoundOrNoAccess` | IMM-003.n4 (1) |
| related | `'restore' permission` | `immich:access:AssetRestoreAccess` | IMM-006.n1 (1) |
| related | `30 days` | `immich:trash:TrashDays` | IMM-015.n3 (1) |
| related | `Album statistics` | `immich:asset:Album` | IMM-029.n3 (1) |
| related | `Real deletion` | `immich:asset:PermanentDeletion` | IMM-017.n7 (1) |
| related | `a fixed 30 days` | `immich:library:OfflineRetention` | IMM-019.n4 (1) |
| related | `access check` | `immich:access:AssetDeletePermission` | IMM-010.n2 (1) |
| related | `actual removal` | `immich:asset:PermanentDeletion` | IMM-002.n3 (1) |
| related | `assetCount` | `immich:asset:Album` | IMM-029.n3 (1) |
| related | `background job` | `immich:asset:AssetDeleteJob` | IMM-037.n1, IMM-038.n4 (2) |
| related | `cron` | `immich:trash:NightlyJobs` | IMM-017.n2, IMM-017.n4, IMM-017.n6 (3) |
| related | `delete or restore right` | `immich:access:AssetDeletePermission` | IMM-004.n3 (1) |
| related | `deletion job` | `immich:asset:PermanentDeletion` | IMM-001.n4 (1) |
| related | `expiry date` | `immich:trash:DeletionDate` | IMM-018.n3 (1) |
| related | `failed unlink` | `immich:asset:FileRemoval` | IMM-035.n3 (1) |
| related | `library file` | `immich:library:LibraryAsset` | IMM-032.n2, IMM-032.n3, IMM-032.n4 (3) |
| related | `no longer exists` | `immich:asset:Removed` | IMM-021.n1 (1) |
| related | `number actually restored` | `immich:trash:ChangedCount` | IMM-010.n4 (1) |
| related | `number of ids submitted` | `immich:trash:SubmittedCount` | IMM-010.n4 (1) |
| related | `per-contributor counts` | `immich:asset:Album` | IMM-029.n3 (1) |
| related | `real deletion` | `immich:asset:PermanentDeletion` | IMM-017.n8 (1) |
| related | `record removal` | `immich:asset:Removed` | IMM-023.n1 (1) |
| related | `restore queries` | `immich:trash:TrashRestore` | IMM-007.n9, IMM-037.n3 (2) |
| related | `stop existing` | `immich:asset:Removed` | IMM-002.n6 (1) |
| related | `stopped existing` | `immich:asset:Removed` | IMM-002.n7 (1) |
| related | `the setting` | `immich:trash:TrashEnabled` | IMM-020.n4, IMM-020.n6 (2) |
| related | `trash` | `immich:trash:Trash` | IMM-035.n4 (1) |
| related | `trash endpoints` | `immich:trash:Trash` | IMM-006.n2 (1) |
| related | `trash state changes` | `immich:trash:Trash` | IMM-038.n1 (1) |
| related | `trash/delete code` | `immich:trash:Trash` | IMM-035.n2, IMM-035.n3 (2) |
| related | `unlink failure` | `immich:asset:FileRemoval` | IMM-023.n4 (1) |

## Table: proposals (unmapped)

| proposed id | kind | surfaces | statements | candidate definition (from the observation) |
|---|---|---|---|---|
| `new:immich:access:AssetAccessCheck` | permission | asset access checks | 1 | The album-based and shared-link-based asset access checks, which require deletedAt to be null (IMM-029). |
| `new:immich:access:OwnershipCheck` | permission | ownership check | 2 | The check that the caller owns the asset; the only thing Permission.AssetDelete evaluates; does not return ids of locked assets without elevated permission (IMM-004, IMM-005). |
| `new:immich:access:Server` | actor | server | 4 | The Immich server as the party that decides or obeys in DELETE /assets (IMM-020). |
| `new:immich:access:Session` | entity | session | 3 | The caller's session, which may or may not have elevated permission (IMM-005). |
| `new:immich:asset:AssetId` | attribute | asset id, asset ids, id, id list, ids | 22 | The id of an asset, as submitted in requests (lists of ids) and carried by jobs and events (IMM-001, IMM-003, IMM-010, IMM-013, IMM-021, IMM-031, IMM-038). |
| `new:immich:asset:AssetRow` | entity | DB row, asset row, row | 5 | The database row of an asset; removed by the AssetDelete job before files are unlinked (IMM-012, IMM-021, IMM-023, IMM-031, IMM-035). |
| `new:immich:asset:BackgroundQueue` | entity | background queue | 2 | The background job queue that must drain before deletions are complete (IMM-014). Generic infrastructure word; probably not a domain concept. |
| `new:immich:asset:BulkUploadCheck` | operation | bulk upload check | 1 | The bulk upload check that reports per file whether it would be accepted or rejected as duplicate (IMM-030). |
| `new:immich:asset:ChecksumConstraint` | entity | checksum constraint | 1 | The uniqueness constraint on asset checksum that an upload of an existing file hits (IMM-030). |
| `new:immich:asset:Code` | entity | code | 2 | 'The code' as the observed implementation (IMM-019, IMM-027). Not a domain concept; reject (R10.5d). |
| `new:immich:asset:Database` | entity | database | 3 | The database holding asset rows (IMM-013, IMM-021). Generic infrastructure word; probably not a domain concept (R10.5d). |
| `new:immich:asset:IntegrityReportDeletion` | operation | integrity-report deletion | 1 | Deletion triggered from the integrity report; always trashes regardless of trash.enabled (IMM-020). |
| `new:immich:asset:LivePhoto` | entity | live photo | 2 | A live photo: an asset with an associated motion-video asset (IMM-025). |
| `new:immich:asset:MainTimeline` | entity | main timeline | 2 | The main timeline in which, per the FAQ, a file from a read-only external library re-appears (IMM-023, IMM-035). |
| `new:immich:asset:MotionVideoAsset` | entity | motion asset, motion-video asset | 2 | The motion-video asset of a live photo; deleted with it unless another asset still references it (IMM-025). |
| `new:immich:asset:NonPrimaryStackMember` | entity | non-primary, non-primary members | 2 | A stack member that is not the primary (IMM-026, IMM-027). |
| `new:immich:asset:RecordedFileSize` | attribute | exif fileSizeInByte, recorded file size | 1 | The asset's recorded file size (exif fileSizeInByte, 0 if unknown) by which storage usage is decreased (IMM-024). |
| `new:immich:asset:StackMember` | entity | members, stacked asset | 5 | An asset that is a member of a stack (IMM-026, IMM-027). |
| `new:immich:asset:TimelineRequest` | operation | timeline request | 1 | A timeline request, which may include other users and may request isTrashed (IMM-028). |
| `new:immich:asset:Upload` | operation | re-upload, upload | 3 | Uploading a file; hits the checksum constraint when the file matches an existing asset (IMM-030). |
| `new:immich:asset:WebsocketEvent` | event | websocket event | 3 | A websocket event sent to a client; supertype of on_asset_trash, on_asset_restore, on_asset_delete (IMM-038). |
| `new:immich:library:LibraryId` | attribute | libraryId | 1 | Asset field libraryId; null means the asset does not belong to a library (IMM-024). |
| `new:immich:trash:ConfigSchema` | entity | config schema | 1 | The config schema, which allows trash.days = 0 (IMM-036). Probably not a domain concept. |
| `new:immich:trash:NightlyJobsLock` | entity | NightlyJobs database lock | 1 | The NightlyJobs database lock that decides which worker schedules the nightly cron (IMM-017). |
| `new:immich:trash:NonMicroservicesWorker` | actor | non-microservices worker | 1 | The non-microservices worker process; only the one holding the NightlyJobs database lock schedules the cron (IMM-017). |
| `new:immich:trash:SystemConfiguration` | entity | configuration | 2 | The system configuration from which trash settings are read, uncached, at sweep time (IMM-015, IMM-018). |
| `new:immich:trash:Undo` | operation | undo | 2 | The web client's undo action, offered only for non-force deletes (IMM-037). |
