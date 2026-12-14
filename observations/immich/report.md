# immich — extraction report (researcher A-immich)

Pinned SHA `b7f4c807a1bd94d3569484bc5a6d0265df8631b0`. 38 observations (19 explicit, 16 inferred, 3 unknown). Status: completed extraction; no repository code was executed.

## Area and why
**Asset trash / delete / restore lifecycle**: soft delete, force delete, restore, empty trash, time-based expiry, and the physical cleanup job, plus the points where other features touch that lifecycle. Chosen because it is small in code (two services, one repository, three endpoints) yet concentrates the behaviour kinds the project asks about: a state machine, asynchronous multi-hop jobs, a retention window, config dependence, ownership-only permissions, and several cross-feature couplings (external libraries, stacks, live photos, partners, albums, upload dedup, quota).

## Boundaries
Covered: `DELETE /assets`, `POST /trash/{empty,restore,restore/assets}`, `AssetDeleteCheck`/`AssetEmptyTrash`/`AssetDelete`/`FileDelete` jobs, nightly scheduling, trash config, access checks for `asset.delete`, the offline/online library transitions that write `deletedAt`, stack/live-photo/usage effects of deletion, visibility of trashed assets to partners/albums/shared links, upload duplicate check versus trashed assets, websocket notifications.
Excluded: user account deletion, library deletion, album deletion, mobile client and sync protocol, local-device trash ("free up space"), memories/search filtering of trashed assets, the web UI beyond the two `force` call sites, duplicate-resolution logic other than its trash step.

## Kinds of behaviour found
- Lifecycle state machine (active / trashed / deleted / removed) — never stated as a whole anywhere.
- "Eventually" behaviour: HTTP success precedes the effect by an event plus two job hops.
- Time-based retention enforced by a nightly sweep, gated by an unrelated-looking toggle.
- Permission matrix reduced to "owner only", plus locked-folder elevation.
- All-or-nothing bulk authorization; over-reporting `count`; non-idempotent job result.
- Config-dependent behaviour enforced differently per code path.
- Cross-feature invariants (stack repair, shared motion video, usage accounting).

## Hardest cases to represent
1. **"Trashed" is three predicates** (`deletedAt` set, `status = trashed`, `deletedAt <= cutoff`) used by display, restore/empty, and expiry respectively. Offline library assets satisfy the first and third but not the second (IMM-008, 011, 014, 019, 032).
2. **Retention as an interval, not a number**: effective delay depends on `trash.days`, `trash.enabled`, `nightlyTasks.startTime`, `nightlyTasks.databaseCleanup`, a DB lock, and is retroactive on config change (IMM-015–018).
3. **"Trash disabled means permanent delete"** is an emergent property of client `force` flag + server sweep, not a server rule (IMM-020).
4. **Negative results reported as success** (restore of offline asset returns 200; restore count = ids submitted).
5. **Irreversibility evidenced only by absence of code** (IMM-037).

## Evidence quality
Roughly half the observations have a test assertion (unit, medium, or e2e) behind them; docs contribute six short passages (FAQ, system settings, libraries, partner sharing); OpenAPI contributes permission and description only. The inferred observations (state machine, global job scope, retroactive cutoff, unconditional re-trash, access exclusions) are code-only. Citation check: 122/122 quotes exact. Whether each quote supports its claim was not independently verified.

## Conflicts found
- e2e test titled "should remove offline assets" asserts the asset remains (IMM-014); a skipped test asserts the opposite (IMM-034).
- Medium test titled "(3 trashed assets)" uses status `Deleted` (IMM-027).
- Unit test title mentions "asset restore access"; the permission is `asset.delete` (IMM-006).
- `libraries.md` hard-codes "30 days"; code uses configurable `trash.days` (IMM-019).
- `partner-sharing.md` "non-archived and trashed" is ambiguous against test/code (IMM-028).
- Admin doc on disabled trash vs server not enforcing it on `DELETE /assets` (IMM-020).

## Limitations
Static reading only; inferred consequences (e.g. re-trash restarts the window, deleted→trashed regression, duplicate jobs) were not run. Mobile behaviour, sync streams and the database unique-checksum constraint definition were not read. Line ranges include a few lines of context around each quote.

## Coverage estimate
About 80–85% of server-side behaviour in the bounded area: every branch of `trash.service.ts`, `trash.repository.ts`, and the deletion handlers in `asset.service.ts` is represented, as are all trash e2e cases. Lower (perhaps 40%) for cross-feature edges, where I sampled the couplings that surfaced in tests or docs rather than enumerating every reader of `deletedAt`/`status`.
