# Change normalization notes: outline

Input: `input_changes.jsonl` (12 changes: 10 `add`, 2 `modify`, both on OUT-031).
Output: `statements_B.jsonl` (step 1, no glossary), `statements_C.jsonl` (step 2, glossary `heldout-v1`,
`outline.json` sha256 `404a2c7d...c525`). Each change was normalized on its own; no change was compared with
another change or checked against the specification.

Mechanical checks run (own script using `rules/lint.py` `classify`, `modality_of`, `check_text`): 0 errors,
0 warnings on the lines written here; every `source_spans`, `rationale` and `examples` string is an exact substring
of `new_claim`. The full `lint.py` CLI was not run (it needs observation and record files this task does not have).

## Counts

| change | op | statements | status of lines | assumptions + ambiguities (B) |
|---|---|---|---|---|
| K137.a.OUT-031 | modify | 9 | 3 modified, 2 unchanged, 4 carried | 5 |
| K024.b.OUT-X06 | add | 1 | new | 3 |
| K137.b.OUT-X04 | add | 1 | new | 3 |
| K110.a.OUT-X07 | add | 2 | new | 1 |
| K024.a.OUT-031 | modify | 9 | 3 modified, 2 unchanged, 4 carried | 5 |
| K025.a.OUT-X09 | add | 2 | new | 3 |
| K075.a.OUT-X05 | add | 1 | new | 3 |
| K002.a.OUT-X02 | add | 1 | new | 3 |
| K110.b.OUT-X08 | add | 1 | new | 3 |
| K045.a.OUT-X01 | add | 1 | new | 4 |
| K025.b.OUT-X10 | add | 1 | new | 0 |
| K126.a.OUT-X03 | add | 1 | new | 3 |

Total 30 statements, of which 22 are derived from a `new_claim` and 8 are carried lines (4 per OUT-031 edit).
Patterns: ubiquitous 11, formula 6, event 6, conditional 3, non-guarantee 2, ordering 1, authorization 1.
Modality: MUST 22; OBSERVED 4, OBSERVED NOT 2, NOT GUARANTEED 2 (all eight are the carried lines).
Confidence (B): high 12, medium 18; (C): high 4, medium 26 (lowered where a `related` or flagged `unmapped` mapping was added). No `residual`, no `UNPATTERNED:`.

## Mapping labels (step 2)

79 term mentions: exact 30 (38 %), alias 2 (3 %), subtype 8 (10 %), related 21 (27 %), unmapped 18 (23 %), ambiguous 0.
37 distinct surfaces: exact 12, alias 2, subtype 5, related 11, unmapped 7.
Mentions are inflated by the two OUT-031 edits (9 statements each with the same terms): `web client` / `client`
alone give 10 of the 18 unmapped mentions.

Text changed in step 2 (original in `text_b`, reason in `text_adjustment`), 2 statements:
- K024.b.OUT-X06.n1: `documents.empty_trash MUST ...` -> `The operation documents.empty_trash MUST ...` (R7.3: the bare
  name is the ambiguous entry `DocumentsEmptyTrash`, endpoint or event; the operation candidate was selected).
- K110.b.OUT-X08.n1: `the structure of the collection of ...` -> `the collection structure of the collection of ...`
  (R7.3: use the term name instead of my own paraphrase of "its collection's structure").

Unmapped (proposals, `new:` ids; nothing was added to the glossary):

| proposed id | kind | surfaces | candidate definition (claim only) | nearest terms rejected |
|---|---|---|---|---|
| new:outline:documents:WebClient | actor | web client, client | client application that shows the purge date and the "will be permanently deleted" message (OUT-031) | none |
| new:outline:documents:Server | actor | server | server side in which the number 30 is hard-coded (OUT-031 uncertainty, carried) | System (actor of time-triggered transitions) |
| new:outline:documents:ActualPurgeTime | quantity | actual purge time | time at which a trashed document is really destroyed (OUT-031 uncertainty, carried) | DisplayedPurgeDate, TrashRetentionDays |
| new:outline:documents:DocumentContent | attribute | content | content of a document, replaced from a revision by documents.restore (OUT-X07) | Revision |
| new:outline:documents:EventPublish | event | 'publish' event | event recorded when a draft is published, carrying the document title (OUT-X10) | OpPublish, EventDelete |
| new:outline:documents:DocumentTitle | attribute | document title | title of a document (OUT-X10) | none |

Related (each flagged in `ambiguities`): `Trash retention` -> TrashRetentionDays; `hourly background task`,
`hourly cleanup task`, `background cleanup` -> OpTrashCleanup; `per-run limit` -> CleanupPerRunLimit;
`documents.permanent_delete event` -> EventPermanentDelete; `permanent destruction` -> OpPermanentDelete;
`share link`, `public links` -> Share; `unpublished` -> ShareFlagPublished; `edit access` -> PermMembershipWrite.
Mapping to a `conflicting` term: `operation documents.empty_trash` -> OpEmptyTrash (CONFLICT ambiguity added, R7.2).

## Judgment calls

1. **Status of a change.** Claim-derived statements are `explicit` / `intended` (task rule). OUT-031 already was, so
   the modal keywords did not change.
2. **OUT-031 edits, claim part.** n1 (retention), n2 (task rule), n3 (client formula) are `modified`: the number
   appears three times in the claim and the edit changes all three. n4 and n5 are `unchanged`. The sentence
   "Documents deleted 60 days ago are kept; documents deleted 120 days ago are destroyed" (K137.a; 10 / 60 in K024.a)
   stays in `examples` of n2, as in the accepted set, and is not turned into two rules. Another reader could write
   two boundary statements; an example in `examples` is invisible to any comparison that reads only `text`.
3. **OUT-031 edits, lines from `uncertainty` (n6..n9).** The change input has `new_claim` only. The accepted n6..n9
   come from the observation's `uncertainty` field, which the change neither restates nor withdraws. I did not
   retire them (the change does not say they go) and did not rewrite them (that would be repair). They are copied
   verbatim with `change = "carried"`, their original statuses (inferred; unclear / observed), `source_spans = []`
   and the original spans in `carried_source_spans`, because their provenance is not inside `new_claim`.
   Effect, recorded and not fixed: after either edit the set still contains
   `The number 30 IS OBSERVED TO be hard-coded independently in server and client.` and
   `Actual purge time IS OBSERVED TO EQUAL [[30 days plus up to the next hourly run, ...]]` next to
   `Trash retention MUST EQUAL 90 days.` / `14 days`. A consumer that wants only what the change says should drop
   lines with `change = "carried"`. The accepted n7 has the term surface `actual purge time` while the text begins
   `Actual purge time` (case); left as it is.
4. **OUT-X06** written with `documents.empty_trash` as subject (the claim's own subject), not with the accepted
   `WHEN documents.empty_trash is called, the System ...` clause, because the claim does not use those words.
   "regardless of how long they have been in the trash" is not a yes/no condition, so `EVEN IF` was not used; the
   source words are kept, with `LESS THAN a day ago` as the only controlled comparator. "the qualifying documents"
   is not defined by the claim: REFERENT ambiguity, not filled from the specification.
5. **OUT-X04** is one instance ("deleted 45 days ago ... is eligible"). Written as one `MUST be eligible` statement;
   no threshold is derived. "eligible" is flagged (may be destroyed / is destroyed at the next run).
6. **OUT-X07** "first saves" split into the effect (n1) and an `ordering` statement (n2, `BEFORE the content is
   restored from the revision`), as the always-split list prescribes; "first" resolved by a REFERENT assumption.
7. **OUT-X09** split into two statements (stored with published = false; stays unpublished on later publish).
   "unpublished" is taken as published = false (SYNONYM assumption: the claim uses both in one sentence).
   "the draft" was written "the draft document" to repeat the noun.
8. **OUT-X05** "leaves alone until more than 720 hours have passed" written `MUST leave ... alone UNTIL MORE THAN
   720 hours have passed`; what happens afterwards is an ELSE ambiguity. Hours were not converted to days.
9. **OUT-X01** "once it has spent more than 336 hours" written as a leading `IF` (sufficient condition) with a TIME
   ambiguity on how soon; `WHEN` was the alternative.
10. **OUT-X03** "can turn it back into a draft" written in the `authorization` form (`MUST allow a guest who ... TO
    ...`) with a MODALITY ambiguity; `MAY` was the alternative.
11. **OUT-X08** "that has no parent document" written as `IF` after the `WHEN` trigger; "at the top" flagged BOUNDARY.
12. **OUT-X02** kept as one statement; "the public links that were switched off for it" flagged QUANTIFIER.
13. **New local concepts (step 1)**, not merged with accepted ones because no claim equates them:
    `outline/hourly-cleanup-task` and `outline/background-cleanup` (vs `hourly-background-task`),
    `outline/share-link` and `outline/public-link` (vs `share`, `public-share-link`), `outline/qualifying-document`,
    `outline/permanent-destruction`, `outline/content`, `outline/draft-document`, `outline/published=false`,
    `outline/publish-event`, `outline/document-title`, `outline/edit-access`. `local_vocabulary.jsonl` was not
    modified (not an output path).

## Where rules or glossary did not fit

- **The edit procedure assumes a full observation.** With `new_claim` only, the fate of statements that came from
  `uncertainty` is undefined by the guide (step 5 would retire a statement "with no new partner", which here would
  be an artefact of the input shape). See judgment call 3.
- **`sid` scheme.** The guide keeps old sids on a modify; the task asks `<change_id>.n<k>`. I kept the old `k` and
  added `base_sid`, `change`, `supersedes` (sha256 of the old text), `superseded_text`.
- **Many names for one task.** The claims say "hourly background task", "hourly cleanup task", "background cleanup";
  the glossary term `OpTrashCleanup` lists only `cleanup` and `CleanupDeletedDocumentsTask`. Its own definition
  starts "The hourly background task", and the definition of `System` says "the hourly cleanup task", yet neither
  is a listed alias, and section 7 forbids promoting an unlisted paraphrase. All three are `related`, which never
  licenses substitution: at concept level OUT-X01, OUT-X04, OUT-X05 and OUT-031.n2 are not about the same operation.
  Same for `share link` / `public links` versus `Share` (alias `public share link`), and `Trash retention` versus
  `TrashRetentionDays`. This is the main vocabulary problem of this set: 27 % of mentions are `related`.
- **Qualified term names.** States, operations and events are named `StateDraft`, `OpDocumentsRestore`,
  `EventPermanentDelete`. Rule 7.1 asks the surface to equal the name. I mapped `draft` -> StateDraft and
  `documents.restore` -> OpDocumentsRestore as `exact` (only the kind qualifier differs, no other candidate), but
  `documents.permanent_delete event` -> EventPermanentDelete as `related` (the identifier is not a listed alias).
  The line between these is my judgment, not a rule.
- **Entity-in-a-state phrases** (`trashed document`, `draft document`, `active document`, `published document`,
  `qualifying documents`): mapped `subtype` of `Document` with the state as narrowing condition. The state term
  (`StateDeleted` with alias `trashed`, etc.) is named only in the note. By section 7 a `subtype` narrowing seen in
  two or more observations "should probably be a term": `trashed document` occurs in OUT-X05 and OUT-X08.
- **Glossary definitions embed the value 30** (`TrashRetentionDays`, `DisplayedPurgeDate`, `OpTrashCleanup`,
  `DeletedAt`). An edit of the retention is a definition change of those terms under terminology section 9.2; the
  statements are still mapped to the pinned terms, with a note.
- **Operations that the claims name only by a verb phrase** have no term entry in the statements: "turn ... back
  into a draft" (`OpUnpublishApi`), "content is restored from a revision" (`OpRestoreFromRevision`), "is published"
  (`OpPublish`), "is restored" (`OpRestoreDeleted`). The step 1 rules link noun phrases only, so these mentions are
  not linked in C either; bare `published`, `restored`, `deleted` appear as verbs in the text, not as terms.
- **No `ambiguous` mapping occurred.** The one overloaded name used as a noun (`documents.empty_trash`) was decided
  by the claim's predicate; the selected candidate is a `conflicting` term.
- `guest` maps `exact` to `Guest`; the glossary definition of that term states what a guest may not do. The mapping
  is by identity of the actor only; nothing was judged about the claim.
