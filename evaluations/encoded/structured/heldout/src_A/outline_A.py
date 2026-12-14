from _dsl import *

# Outline document lifecycle (15 held-out observations, sample A). Hand-encoded.
UNPUB = "http:POST /api/documents.unpublish"
UPDATE = "http:POST /api/documents.update"
ARCHIVE = "http:POST /api/documents.archive"
DELETE = "http:POST /api/documents.delete"
RESTORE = "http:POST /api/documents.restore"
EMPTY = "http:POST /api/documents.empty_trash"
M_PUBLISH = "call:Document.publish"
M_UNPUB = "call:Document.unpublishWithCtx"
M_DESTROY = "call:Document.destroyWithCtx"
M_RESTORE = "call:Document.restoreTo"
POLICY = "call:policy.document"            # ability check: can(actor, req.ability, document)
CLEANUP = "schedule:hourly CleanupDeletedDocumentsTask"
PERM = "call:documentPermanentDeleter"
ARCHIVED = "document.archived_at != null"

# ---------------------------------------------------------------- OUT-001 state is derived from three timestamps
for _l, _n in (("pub", "document.published_at"), ("arch", "document.archived_at"), ("del", "document.deleted_at")):
    term("OUT-001." + _l, _n, "state", "other", gloss="nullable timestamp")
defn("OUT-001.1", "document.is_draft", "document.published_at == null", ev=[1], label="draft = publishedAt is empty")
defn("OUT-001.2", "document.is_deleted", "document.deleted_at != null", ev=[2], label="deleted = deletedAt is set")
defn("OUT-001.3", "document.is_active", "document.archived_at == null and document.deleted_at == null", ev=[0],
     label="active = neither archived nor deleted")
cons("OUT-001.4", "absence", of="effect", effect=set_("document.lifecycle_status", "lifecycle.state"),
     label="no lifecycle status is stored on a document")
for _l, _h, _lab in (("5", "document.is_deleted and document.is_draft", "deleted draft"),
                     ("6", "document.archived_at != null and document.is_deleted", "archived and deleted"),
                     ("7", "document.archived_at != null and collection.archived_at != null",
                      "archived inside an archived collection")):
    cons("OUT-001." + _l, "invariant", mod="may", holds=_h, ep="inferred",
         rel=[rel("derived_from", "OUT-001.1"), rel("derived_from", "OUT-001.2"), rel("derived_from", "OUT-001.3")],
         note="the three timestamps are independent, so this combination is reachable",
         label="reachable combination: " + _lab)

# ---------------------------------------------------------------- OUT-006 publishing a draft with a parent
rule("OUT-006.1", on=M_PUBLISH,
     if_=["document.is_draft", "document.parent_id != null", "parent.collection_id != req.collection_id"],
     then=[set_("document.parent_id", "null", note="stale parent link dropped"),
           create("collection_structure_entry", where="structure_entry.parent_id == null",
                  note="root of the destination collection; inserted at an index, default 0")],
     ev=[0, 2], label="parent outside the destination collection: publish at root")
rule("OUT-006.2", on=M_PUBLISH,
     if_=["document.is_draft", "document.parent_id != null", "parent.collection_id == req.collection_id"],
     then=[create("user_membership", note="copied from the parent document to the newly published document"),
           create("group_membership", note="copied from the parent document to the newly published document")],
     ev=[1], intent="observed", label="kept parent: its memberships are copied")

# ---------------------------------------------------------------- OUT-007 unpublish policy
term("OUT-007.can", "can", "predicate", "bool", obs=["OUT-007", "OUT-015", "OUT-020", "OUT-022"],
     gloss="can(actor, ability, resource): the policy grants the actor that ability on the resource")
defn("OUT-007.1", "policy.unpublish",
     "not actor.is_guest and not actor.is_viewer and document.is_active and not document.is_draft and "
     "not collection.is_personal and can(actor, 'updateDocument', collection) and actor.team_id == document.team_id",
     ev=[0], note="a direct document membership is not consulted, only the collection-level ability",
     label="all conditions for unpublishing")
rule("OUT-007.2", on=UNPUB, if_=["not policy.unpublish"], then=[respond(403)], label="unpublish refused")
for _l, _c, _e, _lab in (("3", "document.is_draft", 1, "draft"), ("4", "document.is_deleted", 2, "deleted document"),
                         ("5", ARCHIVED, 3, "archived document")):
    rule("OUT-007." + _l, on=UNPUB, if_=[_c], then=[respond(403)], ev=[_e],
         rel=[rel("derived_from", "OUT-007.2")], label="unpublish of a " + _lab + " is rejected")
rule("OUT-007.6", on=M_UNPUB, via="internal", if_=["document.is_draft"], then=[none(note="acts like save")],
     intent="unclear", label="model: unpublish of a draft acts like save")
cons("OUT-007.7", "idempotency", guarantee="idempotent", on=M_UNPUB, if_="document.is_draft", intent="unclear",
     scope="model method only; not reachable through the API because the policy rejects drafts first",
     rel=[rel("contrasts", "OUT-007.3")])
sides("OUT-007",
      side("code", "Document.unpublishWithCtx: 'If the document is already a draft then calling unpublish should act "
                   "like save' (Document.ts 1474-1477)", field="unpublish of a draft", value="idempotent no-op"),
      side("code", "policy rejects drafts before that branch can be reached through the API",
           field="unpublish of a draft", value=403, ev=0))

# ---------------------------------------------------------------- OUT-010 unpublish disables public shares
rule("OUT-010.1", on=M_UNPUB,
     then=[set_("share.published", "false",
                if_="share.document_id == document.id and share.published == true and share.revoked_at == null",
                note="for each share of the document")],
     ev=[0, 1], label="unpublishing disables the document's public share links")
rule("OUT-010.2", on="http:POST /api/shares.info", if_=["share.published == false"], then=[respond(404)], ev=[1],
     label="shares.info of a disabled share")
cons("OUT-010.3", "absence", of="effect", on=M_PUBLISH, effect=set_("share.published", "true"), ep="inferred",
     searched=["Document.publish() (Document.ts 1360-1447)"],
     note="publishing again does not re-enable the shares: unpublish then publish does not restore the prior state",
     label="publish does not re-enable shares")

# ---------------------------------------------------------------- OUT-013 abilities on an archived document
term("OUT-013.ab", "req.ability", "input", "enum",
     values=["read", "download", "delete", "unarchive", "unsubscribe", "manageUsers", "update", "createChildDocument",
             "archive", "share", "move", "comment"], gloss="abilities named by this observation")
rule("OUT-013.1", on=POLICY, group="out.archived_abilities",
     if_=[ARCHIVED, "actor.has_collection_write",
          "req.ability in ['read', 'download', 'delete', 'unarchive', 'unsubscribe', 'manageUsers']"],
     then=[respond(body="true")], ev=[0], label="archived document: abilities that remain")
rule("OUT-013.2", on=POLICY, group="out.archived_abilities",
     if_=[ARCHIVED, "actor.has_collection_write",
          "req.ability in ['update', 'createChildDocument', 'archive', 'share', 'move', 'comment']"],
     then=[respond(body="false")], ev=[1, 3], label="archived document: abilities that are denied")
rule("OUT-013.3", on=UPDATE, if_=[ARCHIVED, "req.title != null or req.text != null"], then=[respond(403)], ev=[2],
     label="documents.update on an archived document")

# ---------------------------------------------------------------- OUT-014 reason on archive / delete
term("OUT-014.max", "const.deprecation.max_reason_length", "constant", "int", unit="chars", default=2000, ev=[1])
term("OUT-014.reason", "req.reason", "input", "string", unit="chars", max=2000, ev=[0],
     gloss="optional; string, null or absent; trimmed")
for _p, _ev, _tgt in (("a", ARCHIVE, "document.archived_at"), ("d", DELETE, "document.deleted_at")):
    rule(f"OUT-014.{_p}1", on=_ev, if_=["req.reason != null", "len(req.reason) > const.deprecation.max_reason_length"],
         then=[respond(400), set_(_tgt, "now", neg=True), set_("document.deprecated_reason", "trim(req.reason)", neg=True)],
         ev=[0, 3], label="oversized reason is rejected before any state change")
    rule(f"OUT-014.{_p}2", on=_ev, if_=["not has_field(req, 'reason')"],
         then=[set_("document.deprecated_reason", "trim(req.reason)", neg=True)], ev=[2],
         note="absent (undefined) reason leaves the stored reason untouched",
         label="no reason given: stored reason untouched")
    rule(f"OUT-014.{_p}3", on=_ev, if_=["has_field(req, 'reason')", "req.reason == null or trim(req.reason) == ''"],
         then=[set_("document.deprecated_reason", "null")], ev=[2],
         label="null, empty or whitespace-only reason stores null")
    rule(f"OUT-014.{_p}4", on=_ev,
         if_=["req.reason != null", "trim(req.reason) != ''", "len(req.reason) <= const.deprecation.max_reason_length"],
         then=[set_("document.deprecated_reason", "trim(req.reason)")], ev=[2, 4], label="reason is stored trimmed")
example("OUT-014.e1", of=["OUT-014.a1"], ev=[3], given={"len(req.reason) > const.deprecation.max_reason_length": True},
        expect={"resp.status": 400, "document.is_active": True, "document.deprecated_reason": None})
example("OUT-014.e2", of=["OUT-014.d4"], ev=[4], given={"req.reason": "No longer needed"},
        expect={"document.deprecated_reason": "No longer needed"})

# ---------------------------------------------------------------- OUT-015 editing the reason later
ONLY = "req.deprecated_reason_only"
defn("OUT-015.1", ONLY, "has_field(req, 'deprecatedReason') and subset(keys(req), ['id', 'deprecatedReason'])",
     label="request body contains nothing except id and deprecatedReason")
defn("OUT-015.2", "policy.update_deprecated_reason", "can(actor, 'unarchive', document) or can(actor, 'restore', document)",
     ev=[1], label="updateDeprecatedReason = could unarchive or restore")
defn("OUT-015.3", "update.required_ability", "'updateDeprecatedReason'", if_=[ONLY + " == true"], ev=[0])
defn("OUT-015.4", "update.required_ability", "'update'", if_=[ONLY + " == false"], ev=[0],
     rel=[rel("contrasts", "OUT-015.3")])
rule("OUT-015.5", on=UPDATE,
     if_=[ONLY + " == true", "document.archived_at != null or document.deleted_at != null",
          "policy.update_deprecated_reason"],
     then=[set_("document.deprecated_reason", "if(trim(req.deprecated_reason) == '', null, trim(req.deprecated_reason))"),
           set_("document.updated_at", "now", neg=True), set_("document.updated_by_id", "actor.id", neg=True)],
     ev=[0, 2], note="the document is loaded including soft-deleted rows; the save is silent",
     label="reason edited in place; updatedAt and updatedBy unchanged")
for _l, _s in (("6", 403), ("7", 404)):
    rule("OUT-015." + _l, on=UPDATE, mod="may",
         if_=[ONLY + " == false", "has_field(req, 'deprecatedReason')",
              "document.archived_at != null or document.deleted_at != null"],
         then=[respond(_s), set_("document.deprecated_reason", "trim(req.deprecated_reason)", neg=True)], ev=[3],
         rel=[rel("contrasts", "OUT-015.6" if _l == "7" else "OUT-015.7")],
         note="the request fails with 403 or 404; which of the two is not fixed by the source",
         label="reason combined with other fields is refused (%d)" % _s)
rule("OUT-015.8", on="call:documentUpdater", if_=["has_field(req, 'deprecatedReason')", "document.is_active"],
     then=[respond(error="ValidationError", message="The document must be archived or deleted")], ev=[4],
     intent="observed", label="reason on an active document is rejected")

# ---------------------------------------------------------------- OUT-018 soft delete and cascade
rule("OUT-018.1", on=M_DESTROY,
     then=[delete("document_row", neg=True, note="soft delete: the row is kept"),
           set_("document.deleted_at", "now"), set_("document.last_modified_by_id", "actor.id"),
           set_("document.deleted_by_id", "actor.id"),
           emit("event:delete", note="payload carries the document title")],
     ev=[1, 2], label="delete is a soft delete attributed to the actor")
defn("OUT-018.2", "document.cascade_delete",
     "document.collection_id != null and (document.archived_at == null or collection.archived_at != null)", ev=[0],
     label="when the delete cascades")
rule("OUT-018.3", on=M_DESTROY, if_=["document.cascade_delete"],
     then=[delete("collection_structure_entry"),
           set_("descendant.deleted_at", "now", note="for each descendant, deepest first"),
           set_("descendant.deleted_by_id", "actor.id"),
           set_("descendant.last_modified_by_id", "actor.id", neg=True)],
     ev=[0, 1, 3, 4], label="removed from structure; descendants soft-deleted too")
cons("OUT-018.4", "ordering", key="document.depth", strict=True, on=M_DESTROY,
     seq=["deepest descendant", "shallower descendant"], label="cascade deletes deepest descendants first")
rule("OUT-018.5", on=M_DESTROY, if_=["not document.cascade_delete"],
     then=[set_("descendant.deleted_at", "now", neg=True)], ev=[0], ep="inferred",
     note="covers a document archived inside a non-archived collection and a document without a collection: only the "
          "document itself is destroyed",
     label="no descendant cascade otherwise")
example("OUT-018.e1", of=["OUT-018.3"], ev=[3],
        given={"document.archived_at != null": True, "collection.archived_at != null": True},
        expect={"len(collection.document_structure)": 0})
example("OUT-018.e2", of=["OUT-018.3"], ev=[4], given={"actor.id": "user", "descendant.last_modified_by_id": "other"},
        expect={"descendant.last_modified_by_id": "other", "descendant.deleted_by_id": "user"},
        note="child keeps its previous last modifier; the deleting user is recorded as deletedById")

# ---------------------------------------------------------------- OUT-020 restore / unarchive policy
defn("OUT-020.1", "policy.restore",
     "not actor.is_guest and not actor.is_viewer and document.is_deleted and actor.team_id == document.team_id and "
     "(document_membership.permission in ['read_write', 'admin'] or "
     "(not document.is_draft and can(actor, 'updateDocument', collection)) or "
     "(document.is_draft and actor.id == document.created_by_id))", ev=[0], label="who may restore a deleted document")
defn("OUT-020.2", "policy.unarchive",
     "not actor.is_guest and not actor.is_viewer and not document.is_draft and not document.is_deleted and "
     "document.archived_at != null and can(actor, 'read', document) and "
     "(document_membership.permission in ['read_write', 'admin'] or can(actor, 'updateDocument', collection))",
     ev=[1], label="who may unarchive")
rule("OUT-020.3", on=POLICY,
     if_=["req.ability == 'restore'", "document.is_deleted", "document.is_draft", "actor.id != document.created_by_id",
          "actor.is_collection_member"],
     then=[respond(body="false")], ev=[2], rel=[rel("derived_from", "OUT-020.1")],
     label="another collection member cannot restore someone's trashed draft")
rule("OUT-020.4", on=RESTORE, if_=["document.is_deleted", "document.is_draft", "actor.id != document.created_by_id"],
     then=[respond(403)], ev=[4], rel=[rel("derived_from", "OUT-020.1")])
rule("OUT-020.5", on=POLICY,
     if_=["req.ability in ['restore', 'unarchive']", "actor.is_viewer or actor.is_guest",
          "document_membership.permission == 'read_write'"],
     then=[respond(body="false")], ev=[3], rel=[rel("derived_from", "OUT-020.1"), rel("derived_from", "OUT-020.2")],
     label="viewer or guest: no restore/unarchive despite read_write membership")

# ---------------------------------------------------------------- OUT-022 documents.restore: three behaviours
G = "out.documents_restore"
rule("OUT-022.1", on=RESTORE, group=G, seq=1, if_=["not actor.is_member_or_above"], then=[respond(error="unspecified")],
     label="endpoint requires at least the Member role")
rule("OUT-022.2", on=RESTORE, group=G, seq=2, if_=["not can(actor, 'read', document)"],
     then=[respond(error="unspecified")], ev=[3], label="caller must first have read access")
rule("OUT-022.3", on=RESTORE, group=G, seq=3, if_=["document.is_active", "req.revision_id == null"],
     then=[respond(error="ParamRequiredError", message="revisionId is required")], ev=[1])
rule("OUT-022.4", on=RESTORE, group=G, seq=3, if_=["document.is_active", "not can(actor, 'update', document)"],
     then=[respond(error="unspecified")], ev=[1])
rule("OUT-022.5", on=RESTORE, group=G, seq=3, if_=["document.is_active", "revision.document_id != document.id"],
     then=[respond(error="unspecified")], ev=[4], label="revision of another document is refused")
rule("OUT-022.6", on=RESTORE, group=G, seq=4,
     if_=["document.is_active", "req.revision_id != null", "revision.document_id == document.id",
          "can(actor, 'update', document)"],
     then=[set_("document.content", "revision.content"),
           set_("document.collection_id", "req.collection_id", neg=True, note="a collectionId passed here is ignored")],
     ev=[0, 1], label="active document: content restored from a revision")
rule("OUT-022.7", on=RESTORE, group=G, seq=3, if_=["document.deleted_at != null", "not can(actor, 'restore', document)"],
     then=[respond(error="unspecified")], ev=[2])
rule("OUT-022.8", on=RESTORE, group=G, seq=4, if_=["document.deleted_at != null", "can(actor, 'restore', document)"],
     then=[set_("document.deleted_at", "null")], ev=[0, 2], not_required=["req.revision_id != null"],
     note="also the branch for a document that is both deleted and archived: the restore ability is the one checked; "
          "a revisionId passed in this mode is silently ignored (inferred)",
     label="deleted document: un-deleted")
rule("OUT-022.9", on=RESTORE, group=G, seq=3,
     if_=["document.archived_at != null", "document.deleted_at == null", "not can(actor, 'unarchive', document)"],
     then=[respond(error="unspecified")], ev=[2])
rule("OUT-022.10", on=RESTORE, group=G, seq=4,
     if_=["document.archived_at != null", "document.deleted_at == null", "can(actor, 'unarchive', document)"],
     then=[set_("document.archived_at", "null")], ev=[0, 2], not_required=["req.revision_id != null"],
     label="archived (not deleted) document: unarchived")

# ---------------------------------------------------------------- OUT-030 attachments on permanent delete
defn("OUT-030.1", "attachment.is_candidate",
     "(attachment.document_id in batch.document_ids or references(document.content, attachment.id)) and "
     "attachment.team_id == document.team_id", ev=[0, 3],
     label="uploaded to or referenced by a deleted document, same team")
defn("OUT-030.2", "attachment.referenced_elsewhere",
     "count_where(team.documents, document.id not in batch.document_ids and "
     "matches(document.search_vector, attachment.id)) > 0", ev=[0],
     note="full-text search-vector match on the attachment id over all rows of the team's documents; no deletedAt "
          "filter, so a reference from another trashed document also counts (inferred from the SQL)")
rule("OUT-030.3", on=PERM, if_=["attachment.is_candidate", "not attachment.referenced_elsewhere"],
     then=[emit("job:DeleteAttachmentTask", timing="scheduled")], ev=[0, 2],
     note="includes attachments referenced only by documents within the same batch",
     label="unreferenced attachments are scheduled for deletion")
rule("OUT-030.4", on=PERM, if_=["attachment.is_candidate", "attachment.referenced_elsewhere"],
     then=[emit("job:DeleteAttachmentTask", neg=True)], ev=[1],
     label="attachments still referenced by other documents are kept")
rule("OUT-030.5", on=PERM, if_=["attachment.team_id != document.team_id"],
     then=[emit("job:DeleteAttachmentTask", neg=True)], ev=[3])
cons("OUT-030.6", "ordering", seq=["attachment_scheduling", "deleted_at_recheck"], strict=True, on=PERM, ep="inferred")
rule("OUT-030.7", on=PERM, mod="may", if_=["document.deleted_at == null", "'the document was restored just before the run'"],
     then=[emit("job:DeleteAttachmentTask")], ep="inferred", intent="observed",
     rel=[rel("derived_from", "OUT-030.6")], label="attachments of a just-restored document could still be scheduled")

# ---------------------------------------------------------------- OUT-031 trash retention
term("OUT-031.srv", "const.trash.retention_server", "constant", "duration", unit="d", default=30, ev=[0],
     gloss="hard-coded in the server cleanup task")
term("OUT-031.cli", "const.trash.retention_client", "constant", "duration", unit="d", default=30, ev=[4],
     gloss="hard-coded separately in the web client; no shared constant or configuration")
term("OUT-031.lim", "task.cleanup.run_limit", "constant", "int", gloss="per-run limit; value not stated")
term("OUT-031.pw", "task.cleanup.partition_window", "constant", "duration", unit="min", default=15)
term("OUT-031.int", "task.cleanup.interval", "constant", "duration", unit="h", default=1, ev=[1],
     gloss="TaskInterval.Hour")
term("OUT-031.ra", "task.cleanup.retry_attempts", "constant", "int", default=3)
term("OUT-031.rb", "task.cleanup.retry_backoff", "constant", "duration", unit="min", default=15, gloss="exponential")
rule("OUT-031.1", on=CLEANUP, actor="system", if_=["document.deleted_at < now - const.trash.retention_server"],
     then=[delete("document", timing="eventually", if_="task.destroyed_count < task.cleanup.run_limit",
                  note="permanent destroy")],
     not_required=["document.published_at != null", "'any user action'"], ev=[0, 1, 3],
     label="hourly task permanently destroys documents trashed over 30 days ago")
cons("OUT-031.2", "absence", of="guard", on=CLEANUP, expr="can(actor, 'permanentDelete', document)",
     label="cleanup runs without a policy check")
example("OUT-031.e1", of=["OUT-031.1"], ev=[2], given={"document.days_in_trash": 25}, expect={"document.destroyed": False})
example("OUT-031.e2", of=["OUT-031.1"], ev=[3], given={"document.days_in_trash": 60},
        expect={"document.destroyed": True}, note="also asserted for a draft (publishedAt undefined)")
defn("OUT-031.3", "document.purge_date", "document.deleted_at + const.trash.retention_client", ev=[4],
     label="web client: displayed purge date")
defn("OUT-031.4", "ui.purge_date_shown", "if(document.purge_date < now, now, document.purge_date)", ev=[4, 5],
     note="past date shows the current date because the cleanup happens 'at the next run'")
rule("OUT-031.5", on="ui:view deleted document", actor="client",
     then=[respond(message="will be permanently deleted in <N days> unless restored")], ev=[5],
     label="notice shown for a trashed document")
cons("OUT-031.6", "invariant", holds="document.destroyed_at > document.deleted_at + const.trash.retention_server",
     scope=CLEANUP, label="lower bound: never destroyed before 30 days")
cons("OUT-031.7", "invariant", mod="not_guaranteed",
     holds="document.destroyed_at <= document.deleted_at + const.trash.retention_server + task.cleanup.interval", scope=CLEANUP,
     ep="inferred", note="next hourly run plus stagger/partition delay plus the per-run limit: no upper bound",
     label="no guaranteed upper bound on the purge time")
cons("OUT-031.8", "absence", of="effect", on=CLEANUP, effect=emit("event:documents.permanent_delete"), ep="inferred",
     searched=["CleanupDeletedDocumentsTask"], note="unlike the API path; other audit hooks were not checked")

# ---------------------------------------------------------------- OUT-032 empty trash
term("OUT-032.rl", "const.empty_trash.rate_limit", "constant", "int", unit="requests/h", default=10, ev=[1])
rule("OUT-032.1", on=EMPTY, group="out.empty_trash", seq=1, if_=["not actor.is_admin"], then=[respond(403)], ev=[4],
     label="empty_trash is restricted to workspace admins")
cons("OUT-032.2", "invariant", holds="endpoint.accepted_per_hour <= const.empty_trash.rate_limit", scope=EMPTY, ev=[1],
     label="rate limit: 10 requests per hour")
defn("OUT-032.3", "trash.purge_set",
     "filter(filter(team.deleted_documents, can(actor, 'read', document)), can(actor, 'permanentDelete', document))",
     ev=[0], note="read access alone does not suffice; evaluated for the calling admin",
     label="deleted documents the admin can access and may permanently delete")
rule("OUT-032.4", on=EMPTY, group="out.empty_trash", seq=2, if_=["actor.is_admin"],
     then=[respond(error="any", neg=True, note="the endpoint returns success, even when nothing qualifies"),
           emit("job:EmptyTrashTask", timing="async", note="documentIds = trash.purge_set"),
           emit("event:documents.empty_trash", note="recorded even when nothing qualifies")],
     ev=[0, 2, 3], label="deletion is delegated to a background task")
rule("OUT-032.5", on=EMPTY, if_=["actor.is_admin", "document.is_deleted", "document.is_draft",
                                 "document.created_by_id != actor.id"],
     then=[delete("document", neg=True)], ev=[2], rel=[rel("derived_from", "OUT-032.3")],
     label="other members' trashed drafts stay in the trash")
rule("OUT-032.6", on=EMPTY, if_=["actor.is_admin", "document.is_deleted", "collection.is_personal",
                                 "collection.owner_id != actor.id"],
     then=[delete("document", neg=True)], ev=[3], not_required=["not collection.shared_with_actor"],
     rel=[rel("derived_from", "OUT-032.3")], label="trashed documents in another user's personal collection stay")
rule("OUT-032.7", on="job:EmptyTrashTask",
     then=[delete("document", where="document.id in job.document_ids and document.deleted_at != null"),
           delete("document", neg=True, if_="document.deleted_at == null",
                  note="ids of non-deleted documents are kept")],
     ev=[5, 6], label="task only destroys rows that are soft-deleted")
cons("OUT-032.8", "absence", of="guard", on="job:EmptyTrashTask", expr="can(actor, 'permanentDelete', document)", ev=[0],
     label="the task deletes without a policy check")
sides("OUT-032",
      side("ui", "'permanently delete all the documents in Trash' (translation.json 1699)", field="scope", value="all"),
      side("code", "only the subset the admin is permitted to purge", field="scope", value="trash.purge_set", ev=0),
      side("ui", "'This action is immediate'", field="timing", value="immediate"),
      side("code", "background task", field="timing", value="async", ev=5))

# ---------------------------------------------------------------- OUT-035 pins
rule("OUT-035.1", on="event:Document.BeforeDestroy",
     then=[delete("pin", where="pin.document_id == document.id"), emit("event:pin_removed", note="one event per pin")],
     ev=[0], label="deleting a document removes its pins")
cons("OUT-035.2", "ordering", seq=["OUT-035.1", "OUT-018.1"], strict=True,
     label="pins are removed before the row is soft-deleted")
rule("OUT-035.3", on="call:Collection.destroy",
     then=[set_("document.deleted_at", "now", note="bulk update over the collection's documents"),
           emit("event:Document.BeforeDestroy", neg=True, note="the bulk update skips the document destroy hook"),
           delete("pin", where="pin.document_id in collection.published_document_ids")],
     ev=[1], label="collection delete removes pins of its published documents itself")
cons("OUT-035.4", "invariant", holds="document.is_deleted implies document.pin_count == 0", ep="inferred",
     rel=[rel("derived_from", "OUT-035.1"), rel("derived_from", "OUT-035.3")],
     note="maintained by two unrelated code paths", label="a trashed document has no pins")
cons("OUT-035.5", "absence", of="effect", on=M_RESTORE, effect=create("pin"), ep="inferred",
     searched=["restoreTo"], label="restore does not bring pins back")
cons("OUT-035.6", "absence", of="effect", on="call:Document.archive", effect=delete("pin"), ep="inferred",
     note="as far as the code read shows; not verified elsewhere", label="archiving does not remove pins")

# ---------------------------------------------------------------- OUT-036 open question: descendants on restore
rule("OUT-036.1", on=M_RESTORE,
     then=[set_("document.deleted_at", "null"), set_("descendant.deleted_at", "null", neg=True)],
     ep="inferred", intent="unclear", rel=[rel("contrasts", "OUT-018.3")],
     label="restore un-deletes only the requested document")
cons("OUT-036.2", "invariant", mod="may",
     holds="child.is_deleted and child.parent_id == document.id and document.is_active", ep="inferred",
     rel=[rel("derived_from", "OUT-036.1"), rel("derived_from", "OUT-018.3")],
     label="children stay trashed under a parent that is active again")
cons("OUT-036.3", "absence", of="operation", on=M_RESTORE, expr="restore_descendants(document)", ep="inferred",
     note="each child must be restored individually; per OUT-024 an active published parent in the same collection "
          "would then be kept")
cons("OUT-036.4", "absence", of="evidence",
     expr="'doc, test or comment stating whether leaving descendants in the trash on restore is intended'",
     searched=["server/routes/api/documents/documents.test.ts (#documents.restore)",
               "server/models/Document.test.ts (#restoreTo)", "docs/"])
caveat("OUT-036.q", "open_question",
       "What is the intended fate of descendants when a trashed parent document is restored? The delete cascade "
       "soft-deletes published descendants, but restore un-deletes only the requested document; the children stay in "
       "the trash with a parentDocumentId that now points to an active document, and each must be restored "
       "individually. No doc, test or comment was found stating whether this is intended.",
       topic=[M_RESTORE, "descendant.deleted_at", "document.parent_id"],
       about=["OUT-036.1", "OUT-036.2", "OUT-036.3", "OUT-036.4"],
       looked_at=["server/routes/api/documents/documents.test.ts (#documents.restore)",
                  "server/models/Document.test.ts (#restoreTo)", "docs/"])
