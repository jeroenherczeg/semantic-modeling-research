# Outline — extraction report (researcher A-outline)

Repo `outline/outline` @ `832c90ee0cf695d2d46ff49509eb002229df0d7a`. 37 observations (30 explicit, 5 inferred, 2 unknown), 143 evidence entries, all quote-exact per the validator.

## Area and why

**Document lifecycle**: draft → publish → unpublish, archive/unarchive, soft delete (trash), restore, permanent delete (manual, empty-trash, 30-day purge), together with the policy rules that gate each transition.

Chosen because it is bounded (one policy file, a handful of model methods, three commands, two tasks, six endpoints), densely tested, and combines the kinds of behaviour the study is after: state-dependent permission composition, cascades over the document tree and across features, time-triggered behaviour, races and idempotency.

## Boundaries

In: `server/policies/document.ts`, lifecycle methods of `server/models/Document.ts`, `documentRestorer`, `documentPermanentDeleter`, `documentUpdater` (reason only), `CleanupDeletedDocumentsTask`, `EmptyTrashTask`, the lifecycle routes, and the collection-delete cascade where it touches documents.

Out: collection policies in depth (only `updateDocument` was read), document membership management, sharing rules beyond the unpublish cascade, revisions (except that `documents.restore` doubles as revision rollback), collaborative editing, templates, search, notifications, the client beyond two strings and the purge-date computation, `plugins/`.

## Kinds of behaviour found

- Derived state (three timestamps, no status enum) and a per-state ability matrix.
- Permission composition: draft visibility switching off collection inheritance; role vetoes (guest/viewer) over document memberships; personal-collection exceptions where admin is not enough; entitlement- and preference-gated clauses.
- Cascades: archive/unarchive down the tree, delete down the tree, collection → documents, unpublish → public shares, delete → pins, permanent delete → attachments (reference-counted via text search) and child detachment.
- Temporal: 30-day retention with an hourly purge; asynchronous empty-trash.
- Idempotency and races: publish-on-published as save; restore-vs-purge race; forced clearing of the deprecation reason.
- Request-shape-dependent authorisation (`deprecatedReason`-only updates); one endpoint with three state-selected meanings (`documents.restore`).

## Hardest to represent

1. **Non-inverse inverses** (OUT-025): unarchive is recursive and provenance-blind, un-delete is not recursive. Needs cascade provenance the system does not store.
2. **Emergent behaviour of an ambient default scope** (OUT-002, 012, 019, 026): "drafts are invisible by default" leaks into cascades, so draft children are skipped by archive/delete. No source states this; intent is unclear.
3. **Emergent irreversibility per actor class** (OUT-021): guests/viewers with edit membership can delete but not restore — a property of four rules jointly.
4. **Policy vs. model disagreement** (OUT-005, 007): publish/unpublish are idempotent in the model but forbidden or differently authorised at the policy/endpoint layer.
5. **Time-based promise** (OUT-031): lower bound of 30 days, best-effort upper bound, number duplicated in client and server.
6. **Vacuous condition** (OUT-037): `isTeamMutable` is in many rules and always true.

## Evidence quality

Strong for transitions and authorisation outcomes: API tests assert status codes and messages, policy tests assert ability matrices, command/task tests assert races and retention. Weaker for cascade internals and their exclusions (code and comments only). There is no product/user documentation in the repository; "intended" therefore rests on tests, docstrings, comments and UI strings. Some tests are cited by title only where bodies were not read in full; this is stated in `uncertainty`.

## Conflicts

- UI text for empty trash ("all the documents", "immediate") vs. server behaviour (caller-permitted subset, asynchronous) — OUT-032.
- Model-level idempotent unpublish vs. policy 403 for drafts — OUT-007.
- Dead clause in the unarchive policy (`isDraft && creator` under `!isDraft`) — OUT-020.

## Limitations

Read-only static reading; nothing executed. Scope words were checked against callees for the policy helpers, `findAllChildDocumentIds`, `unsafeFindAll` and `Collection.deleteDocument`. They were not checked for `documentLoader`, the collection `delete`/`readDocument` policies, or Sequelize's own scope semantics for bulk `update` (assumed to apply the default scope). MCP/tool entry points and plugins that may call the same commands were not examined.

## Coverage estimate

Roughly 60–70% of the lifecycle rules in the chosen area. Reasoning: all 13 lifecycle-related abilities in the document policy, all six lifecycle endpoints and both background tasks are represented. Not covered: move/duplicate/templatize interactions with state, events/notifications/webhooks emitted per transition, search and listing filters by status beyond the two bins, trial-import documents, and the collection archive/restore cascade (read but not recorded as an observation).

_(Saved by the research lead from the researcher's final message.)_
