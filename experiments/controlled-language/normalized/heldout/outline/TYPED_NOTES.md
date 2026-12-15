# Typed assertions (variant D): outline

Schema: `evaluations/conflicts/TYPED_SCHEMA.md` (frozen). Text of every statement is unchanged; `typed` was added to each line.
Subjects, entities and actions are full glossary concept ids (`outline:documents:<Name>`); mapper-coined local ids are used where the glossary has none (`SharesInfo`, `RequestBody`, `UpdatedAt`, `UpdatedBy`, `ReasonEditCommand`, `DestroyWithCtx`, `EmptyTrashBackgroundTask`, `EventPublish`). One action has no id at all: `share_create`.

## Counts

| | statements | typed | assertions | quantity | transition | precondition | postcondition |
|---|---|---|---|---|---|---|---|
| specification | 109 | 82 | 108 | 53 | 3 | 15 | 37 |
| changes | 30 | 21 | 25 | 10 | 0 | 3 | 12 |

Registry: 110 (subject, attr, unit) entries, 3 (entity, event), 14 actions.

## Untyped statements

Specification (27):

| category | n | sids |
|---|---|---|
| structural / descriptive statement without a checkable value | 5 | OUT-001.n2, OUT-001.n6, OUT-013.n1, OUT-015.n2, OUT-031.n4 |
| reachability or possibility ("CAN") | 2 | OUT-001.n7, OUT-030.n6 |
| optional input ("MAY include") | 1 | OUT-014.n1 |
| definition of one ability by other abilities | 1 | OUT-015.n4 |
| implementation remark (which check is consulted, how a query is built, hard-coding) | 4 | OUT-007.n3, OUT-030.n3, OUT-031.n6, OUT-036.n2 |
| model-level behaviour hedged with SHOULD | 1 | OUT-007.n4 |
| ordering | 3 | OUT-007.n5, OUT-030.n5, OUT-035.n3 |
| value given only as bracketed unresolved text | 1 | OUT-031.n7 |
| non-guarantee | 2 | OUT-031.n8, OUT-032.n3 |
| selection / filtering steps and "eventually" | 4 | OUT-032.n4, OUT-032.n5, OUT-032.n8, OUT-032.n10 |
| source note | 1 | OUT-020.n5 |
| open question | 1 | OUT-036.n1 |
| restates a neighbour without a new property | 1 | OUT-036.n5 |

Changes (9): message text 2 (K137.a.OUT-031.n4, K024.a.OUT-031.n4), implementation remark 2 (`.n6` of both), bracketed formula 2 (`.n7` of both), non-guarantee 2 (`.n8` of both), ordering 1 (K110.a.OUT-X07.n2).

## Schema gaps

- `requires` and `when` are conjunctions. The disjunctive part of the authorization rules is dropped from the precondition: OUT-020.n1 (membership OR collection updateDocument OR creator of a draft) and OUT-020.n2 (membership OR collection updateDocument). Disjunctive situations were split into one assertion per branch: OUT-007.n2, OUT-014.n6, OUT-018.n4 to n7, OUT-020.n4.
- Orthogonal state dimensions do not fit one `from`/`to` value. Document state is therefore expressed in conditions as booleans (`is_draft`, `is_archived`, `is_soft_deleted`, `is_active`), and only three statements use `transition` (OUT-001.n8, OUT-001.n9, OUT-018.n1).
- No kind for a refusal with a specific outcome. Encoded as `quantity` on `<operation>.response` with the outcome concept id (OUT-007.n2, OUT-010.n3, OUT-013.n4, OUT-014.n6, OUT-015.n7, OUT-015.n9, OUT-022.n5, OUT-032.n11), and as `<operation>.allowed = false` when no outcome is named (OUT-020.n3, OUT-020.n4). A postcondition was avoided on purpose: the detector would read it as the action having an outcome.
- Ordering (OUT-007.n5, OUT-014.n7 partly, OUT-030.n5, OUT-035.n3, K110.a.OUT-X07.n2), non-guarantees (OUT-031.n8, OUT-032.n3), "eventually" (OUT-032.n8) and reachability (OUT-001.n7) have no kind.
- Rates have no unit: "10 requests PER hour" is `EmptyTrashRateLimit.requests_per_hour le 10 requests` (OUT-032.n2).
- A date computed from another attribute (`deletedAt + 30 days`) is encoded as an offset quantity (OUT-031.n3 and copies).
- Role ordering ("AT LEAST the Member role") is a boolean (OUT-022.n10).
- "Eligible for" an action is not the action happening; encoded as its own attr (K137.b.OUT-X04.n1).

## Doubts about shared subject / attr

- `DeletedAt.age` carries "deletedAt is MORE THAN N days old" (OUT-031.n2 and copies), "deleted 45 days ago" (K137.b), "MORE THAN 720 hours have passed since the trashed document was deleted" (K075.a), "spent MORE THAN 336 hours in the trash" (K045.a) and "deleted LESS THAN a day ago" (K024.b). Time in the trash is taken to equal the age of deletedAt, from the glossary definition of the deleted state.
- `TrashRetentionDays.value` (the constant) and the `DeletedAt.age` threshold of the cleanup task are separate spellings; the retention statement and the cleanup statement only meet through the latter.
- `DisplayedPurgeDate.offset_from_deleted_at` stands for the glossary constant "displayed purge delay"; the statement's own subject is the displayed purge date, so that subject was used.
- `Share.public_link_enabled` (OUT-010.n1, OUT-010.n4, K002.a "public links ... start working again") versus `ShareFlagPublished.value` (OUT-010.n2, K025.a "published = false", "stay unpublished"): two spellings for closely related facts, each chosen from the wording of its statement. They are never matched with each other.
- `Share.disabled_by_unpublish` is the shared situation of OUT-010.n3, OUT-010.n4 and K002.a ("links that were switched off for the document" after it was turned back into a draft).
- `OpUnpublishApi` is the action of K126.a.OUT-X03.n1 ("turn the published document back into a draft"), by the glossary definition of documents.unpublish, although the statement does not name the endpoint.
- `OpPublish` is used for "published again" (OUT-010.n4, K002.a) and "the draft document is later published" (K025.a.n2, K025.b); the glossary definition speaks of publishing a draft.
- `Document.placed_at_collection_root` (OUT-006.n2) and `Document.placed_at_top_of_collection_structure` (K110.b) are deliberately different: "top" may mean first position or root level.
- `Document.is_active = false` is used for "archived or soft-deleted" (OUT-015, OUT-022.n12), by the definition of active.
- `OpDocumentsRestore` with a state condition is used instead of the mode operations `OpRestoreFromRevision` in OUT-022 and K110.a; `OpRestoreDeleted` / `OpUnarchive` are used where the statement names restoring from trash or unarchiving (OUT-020, OUT-035.n6, OUT-036, K110.b). Assertions on the endpoint and on its modes do not meet.

## Judgment calls

- Cleanup sentence shape ("task MUST permanently destroy documents whose deletedAt is MORE THAN N days old ... without a policy check") is typed three ways at once: a precondition (`DeletedAt.age gt N days`, the selection criterion), a postcondition (when older than N days, the document is permanently deleted) and `policy_check_performed = false`. The same rule is applied to every statement of that shape. The precondition reads "whose" as the task's selection criterion; this is the one place where a lower bound is read from a positive sentence.
- "leave a trashed document alone UNTIL MORE THAN 720 hours have passed" (K075.a) is a precondition only; "IF more than 336 hours in the trash, MUST permanently remove" (K045.a) is a postcondition only.
- The adjective "hourly" is not typed anywhere (no `CleanupInterval` assertion); the per-run limit has no value.
- Authorization: "allow ONLY IF" is a precondition; a positive "MUST allow ... TO <action>" is a postcondition whose `when` is the stated situation (K126.a); abilities on an archived document are `Ability*.granted` quantities (OUT-013.n2, OUT-013.n3); "MUST NOT allow" is `<operation>.allowed = false`.
- OUT-032.n13 and n14 (UI confirmation text side of the documented conflict) are typed as stated, next to OUT-032.n6, n7 that state the server behaviour.
- Reason limit: `DeprecatedReason.length le 2000 chars`; the glossary constant `ReasonMaxLength` is not used as subject.
- OUT-018.n1 has both a transition (`*` to deleted on the delete operation) and a postcondition (row kept, deletedAt set).
- Statements with status other than explicit/intended carry `status` on each assertion.
- No change statement was compared with another change or with the specification; identical sentences get identical assertions because the same rules were applied to each text.
