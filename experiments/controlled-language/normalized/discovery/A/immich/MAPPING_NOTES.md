# Mapping notes: immich, team A (term mapper)

Glossary `discovery-v1`, `immich.json` sha256 `0b79641548149569a2f3e60563535956d29a0f4f01043d4ba25419f1e31d34bc`,
rules `terminology-rules-v1`. Input: 193 statements written without a glossary. Output: `statements_C.jsonl`,
`mapping_report.json`.

Result: 648 term mentions: exact 238, alias 267, subtype 6, related 25, ambiguous 51, unmapped 61
(38 proposed concepts). 21 statements rewritten. 57 statements carry a `TERM-AMBIGUOUS` / `TERM-CONFLICTING`
entry in `ambiguities`; 37 carry `term_flags`.

## How it was done

Same procedure as for temporal: every (local concept, surface) pair was decided by hand against the definition and the
observation and written into a table; a script applied the table. The normalizer had not tagged endpoints
(`DELETE /assets`, `POST /trash/...`), the `force` flag and most verbs; those entries are `added-by-mapper`.
Extra fields: `rev`, `local_concept`, `proposed_kind`, `term_flags`. `glossary_version` is `{"version", "sha256"}`.
`decisions` = distinct (concept, mapping, note) triples that needed a justification + rewrite rules (177).

Selection standard for overloaded words (R4.5): a candidate was chosen only when the same observation has an explicit
qualifier: a status literal, an endpoint, a job parameter, "trash restore endpoint", a transition between status
values. Context that "makes it likely" (a permission observation talking about "restore") was not enough: `ambiguous`.

## Where the glossary did not fit

1. **`Offline` is `conflicting`** and it is the main library term: all 23 "offline asset" / `isOffline` mentions get an
   R7.2 ambiguity, although nearly all use reading B. Reading A is one code comment (IMM-022). The conflict floods the
   output; a separate term for the comment's reading would avoid that.
2. **`trashed asset`, `in the trash` are surfaces of the disambiguation entry `Trashed`.** By rule every "trashed
   asset(s)" is `ambiguous` (IMM-015, 028, 029, 030, 031), also where the observation cites the code condition next to
   it without defining the word. Only literal status values (`status "trashed"`, `"trashed" assets ... to status
   "deleted"`) were mapped to `StatusTrashed`.
3. **`trash` is a verb alias of asset:SoftDelete and the name of trash:Trash.** No `homonym` relation, no
   disambiguation entry. I decided by grammar (noun -> Trash, verb -> SoftDelete). "assets that were trashed" (verb,
   the act) vs "trashed assets" (bare overloaded word) differ only by inflection.
4. **`physical removal` is an alias of the state `Removed`**, but IMM-012 uses it for the whole operation including the
   file. Mapped `related` to PermanentDeletion. PermanentDeletion is also what "actual removal", "real deletion" and
   "record removal"-plus-file mean; none of these is a surface (all `related`).
5. **`count`.** For `POST /trash/restore` and `/trash/restore/assets` the observation says what count means
   (ChangedCount / SubmittedCount). For `POST /trash/empty` only the glossary says it, the observation (IMM-012) does
   not, so 012.n2-n4 are `ambiguous` by R4.5. The text keeps `{ count }`: see rule gaps.
6. **`User` has only caller and owner as candidates.** Generic uses ("other users", "a user delete", "user the library
   is shared with", "can a user cancel") fit neither; all `ambiguous`. One use was resolved and rewritten: "the user
   who triggered" -> "the caller who triggered" (013.n1).
7. **`library` (alias of ExternalLibrary) also means a user's whole collection** in partner sharing (IMM-028). Left
   unlinked in 028.n1; a mechanical lookup would link it.
8. **`album membership` is an alias of Album**; the mention is the membership row.
9. **Quotes.** Aliases are `status 'trashed'`; statements have `status "trashed"` or `status Trashed`. Treated as the
   same surface; R4.2 does not mention quote characters.
10. **`AssetRestoreAccess` (conflicting)**: its reading B is "does not exist". The statement "no separate trash or
    restore permission" can only be `related`.
11. **`retention period` is an alias of RetentionWindow** (the effective value), while IMM-015 uses it for the configured
    period. Setting vs effective value is a standing `distinct_from` in section 8; mapped `alias` as listed and flagged.
12. `Asset` is defined as a "record"; "asset row" is no surface, while IMM-021/023 separate row removal from file
    removal. Mapped `related`.
13. `cron` and the `NightlyJobs` lock are used in the definition of NightlyJobs but are not surfaces / terms.
14. Undetermined terms without candidates: `RemainingStackAssets` (IMM-027 statements describe reading B explicitly and
    are still `ambiguous`), `Duplicate`, `Visibility`, `DeletionDate`.

## Unmapped (38 proposals; full records in `mapping_report.json` -> `unmapped`)

Flag kinds (must be clarified by a human): actors `Server`, `NonMicroservicesWorker`; permissions / checks
`OwnershipCheck`, `AccessCheck`, `SharedAccessCheck`, `SharedLinkAndAlbumAccess`.
Others: `AssetId`, `IdList`, `Session`, `PartialSuccess`, `JobStatusFailed`, `UnlinkFailure`, `RecordedFileSize`,
`LivePhoto`, `MotionVideoAsset`, `VisibilityDependentResource`, `NotificationChannel`, `AlbumStatistics`,
`AlbumAssetCount`, `Upload`, `ReUpload`, `BulkUploadCheck`, `ChecksumConstraint`, `IntegrityReportDeletion`,
`TimelineRequest`, `LibraryFile`, `LibraryId`, `ScanStart`, `TrashEndpoint`, `TrashStateChange`, `ExpiryDate`,
`SweepTime`, `SystemConfiguration`, `ConfigSchema`, `NightlyJobsLock`, `Undo`.
Not domain concepts (R7.4), kept only because the normalizer tagged them: `CodeSite`, `TrashDeleteCode`.

## Subtype and related

Subtype (6): stacked asset / stack members -> Asset.
Related (25 mentions, 19 distinct), e.g. `deletion job` and `background job` -> AssetDeleteJob (could be the
AssetEmptyTrash job), `ownership`-type words -> AssetDeletePermission, `cron` -> NightlyJobs, `"30 days"` ->
OfflineRetention (reading A of a conflicting term), `number of ids submitted` -> SubmittedCount (the definition text,
but not a surface).

## Rule gaps

- **R7.3 and API literals.** `{ count }` and `{ count: 0 }` are response fields. Replacing them with "Changed count"
  would falsify what the API returns, and "the returned count EQUALS the number of ids submitted" would become a
  tautology. I mapped to the candidate and kept the literal. R7.3 needs an exception for identifiers, or the
  candidates need the field name as a qualified alias.
- **R7.3 on defining statements.** 007.n1 "three values: active, trashed, deleted" became `active, status "trashed",
  status "deleted"`: correct by the rule, clumsy to read. `active` is a plain alias and stays bare, so the list is
  now uneven.
- **Rewrites that touch more than the word.** "the user's trashed state" -> "the user-trashed state" (listed alias);
  "Trashed-but-not-yet-deleted assets" -> "Trashed-but-not-yet-permanently-deleted assets" (one half resolved, the
  other half still ambiguous in the same compound); "queue ... for deletion" -> "for file removal" (022.n1/n2, the
  objects are files). These are judgment calls another mapper may not make.
- **Verbs of overloaded words** as in temporal: "trash/delete/restore the asset" was tagged (SoftDelete alias,
  `Deleted` ambiguous, `Restore` ambiguous); "delete the file", "delete whatever id" were not.
- **Selection by another observation.** IMM-004 "restore an asset" is clearly trash restore given IMM-006, but R4.5
  says "the observation itself". Mapped `ambiguous`. The rule produces ambiguities that the corpus as a whole resolves.
- **Unlisted paraphrase vs definition match.** A phrase identical to a term's definition ("number of ids submitted") is
  still not an alias; `related` loses the link for tools (related never licenses substitution).
- **Negated mentions** ("status other than deleted", "asset does not belong to a library", "not offline") were linked
  to the positive term with a note; the rules have no label for negation.
- `decisions` has no definition in the task; mine is stated above and in the report.

## Not tagged on purpose

"duplicate AssetDelete jobs" (generic adjective, not asset:Duplicate; flagged on 013.n5/n6); `GET /assets/:id` (no
term); "library" in 028.n1; "is removed" said of the album membership row (029.n4); "Immediately" does not occur in
the statements.
