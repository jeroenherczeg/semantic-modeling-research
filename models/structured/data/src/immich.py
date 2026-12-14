from _dsl import *

DEL = "http:DELETE /assets"
EMPTY = "http:POST /trash/empty"
RESTORE = "http:POST /trash/restore"
RESTORE_IDS = "http:POST /trash/restore/assets"
GET = "http:GET /assets/{id}"
J_EMPTY = "job:AssetEmptyTrash"
J_DEL = "job:AssetDelete"
J_CHECK = "job:AssetDeleteCheck"
J_FILE = "job:FileDelete"
NIGHTLY = "schedule:nightly"
SCAN = "event:library_scan"
ACCESS = "call:access.check asset.delete"
SOFT = "req.force == null or req.force == false"
MSG = "Not found or no asset.delete access"


def eif(effect, cond):
    """Effect-level condition. Workaround: _dsl._clean turns an effect's if_ string into a list (schema wants str)."""
    effect["if"] = cond
    return effect

# ---------------------------------------------------------------- IMM-001 soft delete
term("IMM-001.status", "asset.status", "state", "enum", values=["active", "trashed", "deleted"], initial="active",
     obs=["IMM-001", "IMM-002", "IMM-007"], gloss="lifecycle status of an asset row; physical removal is delete(asset)")
term("IMM-001.force", "req.force", "input", "bool", obs=["IMM-001", "IMM-002"], gloss="optional body flag of DELETE /assets")
term("IMM-001.ids", "req.ids", "input", "set", gloss="list of asset uuids", obs=["IMM-001", "IMM-003", "IMM-010"])
rule("IMM-001.1", on=DEL, actor="asset_owner", if_=[SOFT],
     then=[set_("asset.deleted_at", "now"), set_("asset.status", "'trashed'"),
           respond(204, body="empty"), emit(J_DEL, neg=True), emit(J_EMPTY, neg=True),
           emit("event:AssetTrashAll"), emit("notify:resource_change", to="acting_user")],
     label="soft delete: listed assets go to trash")
rule("IMM-001.2", on=GET, actor="asset_owner", if_=["asset.status == 'trashed'"],
     then=[respond(200, body={"isTrashed": "true"})], label="owner can still fetch a trashed asset")

# ---------------------------------------------------------------- IMM-002 force delete
rule("IMM-002.1", on=DEL, actor="asset_owner", if_=["req.force == true"],
     then=[set_("asset.status", "'deleted'"), set_("asset.deleted_at", "now"), respond(204),
           emit("event:AssetDeleteAll"), delete("asset", timing="eventually")],
     label="force delete: marked deleted now, removed later")
rule("IMM-002.2", on="event:AssetDeleteAll", then=[emit(J_EMPTY, timing="async", note="BackgroundTask queue")])
rule("IMM-002.3", on=GET, if_=["not asset.exists"], then=[respond(400)],
     label="fetching a removed asset fails with 400", note="400 comes from the generic access check")
cons("IMM-002.4", "ordering", strict=True,
     seq=[DEL, "IMM-002.1", "event:AssetDeleteAll", J_EMPTY, J_DEL, "IMM-021.2", "ws:on_asset_delete", J_FILE],
     label="force delete chain; response precedes removal", note="no time bound stated")

# ---------------------------------------------------------------- IMM-003 all-or-nothing authorization
rule("IMM-003.1", on=DEL, if_=["any_id(req.ids, not asset.exists)"],
     then=[respond(400, message=MSG), set_("asset.status", "'trashed'", neg=True, note="no listed asset is changed")],
     label="bulk delete: any unknown id fails the whole request")
rule("IMM-003.2", on=DEL, if_=["any_id(req.ids, asset.exists and asset.owner_id != caller.id)"],
     then=[respond(400, message=MSG), set_("asset.status", "'trashed'", neg=True, note="no listed asset is changed")],
     label="bulk delete: any non-owned id fails the whole request")
cons("IMM-003.3", "equivalence", cases=["not asset.exists", "asset.exists and asset.owner_id != caller.id"],
     observable=["status", "message"], rules=["IMM-003.1", "IMM-003.2"],
     label="not found and no access are indistinguishable")
cons("IMM-003.4", "ordering", seq=["access check of the full id set", "any update"], strict=True)
cons("IMM-003.5", "absence", of="operation", on=DEL, expr="'partial success mode (per-id results)'")
term("IMM-003.any", "any_id", "predicate", "bool", gloss="any_id(ids, p): predicate p holds for at least one listed id")

# ---------------------------------------------------------------- IMM-004 owner only
term("IMM-004.rel", "caller.relation", "input", "enum",
     values=["owner", "partner", "album_member", "album_editor", "shared_link", "admin_non_owner"],
     gloss="relationship of the caller to the asset")
rule("IMM-004.1", on=ACCESS, group="imm.asset_delete.access", if_=["caller.relation == 'owner'"],
     then=[set_("access.granted", "true")], label="owner may trash, force-delete, restore")
rule("IMM-004.2", on=ACCESS, group="imm.asset_delete.access",
     if_=["caller.relation in ['partner', 'album_member', 'album_editor', 'shared_link']"],
     then=[set_("access.granted", "false")], label="sharing relationships grant no delete/restore")
rule("IMM-004.3", on=ACCESS, group="imm.asset_delete.access", if_=["caller.relation == 'admin_non_owner'"],
     then=[set_("access.granted", "false")], note="no admin branch found in the access switch")
defn("IMM-004.4", "permission.asset_delete", "asset.owner_id == caller.id", label="asset.delete is an ownership check")

# ---------------------------------------------------------------- IMM-005 locked visibility
rule("IMM-005.1", on=ACCESS, group="imm.asset_delete.access",
     if_=["caller.relation == 'owner'", "asset.visibility == 'locked'", "not session.elevated"],
     then=[set_("access.granted", "false")], rel=[rel("exception_of", "IMM-004.1")],
     label="locked asset needs an elevated session")
rule("IMM-005.2", on=DEL,
     if_=["any_id(req.ids, asset.owner_id == caller.id and asset.visibility == 'locked' and not session.elevated)"],
     then=[respond(400, message=MSG), set_("asset.status", "'trashed'", neg=True)],
     rel=[rel("derived_from", "IMM-005.1"), rel("derived_from", "IMM-003.2")],
     label="one locked id fails the whole bulk request")

# ---------------------------------------------------------------- IMM-006 one permission
cons("IMM-006.1", "invariant", holds="endpoint.required_permission == 'asset.delete'",
     if_=["endpoint in ['DELETE /assets', 'POST /trash/empty', 'POST /trash/restore', 'POST /trash/restore/assets']"],
     label="all trash endpoints require asset.delete")
cons("IMM-006.2", "absence", of="operation", expr="permission in ['asset.trash', 'asset.restore']",
     label="no separate trash or restore permission")
sides("IMM-006", side("test", "unit test title speaks of 'asset restore access'", field="permission", value="asset.restore"),
      side("code", "permission checked is asset.delete", field="permission", value="asset.delete"))

# ---------------------------------------------------------------- IMM-007 lifecycle
rule("IMM-007.1", on=DEL, if_=["asset.status == 'active'", SOFT], then=[set_("asset.status", "'trashed'")],
     rel=[rel("derived_from", "IMM-001.1")], label="transition active -> trashed")
rule("IMM-007.2", on=DEL, if_=["asset.status in ['active', 'trashed']", "req.force == true"],
     then=[set_("asset.status", "'deleted'")], rel=[rel("derived_from", "IMM-002.1")],
     label="transition active|trashed -> deleted")
cons("IMM-007.3", "absence", of="transition", target="asset.status", from_="deleted", to="active",
     searched=["trash repository restore queries (match only status 'trashed')"],
     label="no API transition from deleted back to active")
cons("IMM-007.4", "absence", of="evidence", expr="'document or test stating the lifecycle state machine as a whole'")

# ---------------------------------------------------------------- IMM-008 three predicates of "trashed"
defn("IMM-008.1", "asset.is_trashed", "asset.deleted_at != null", label="API field isTrashed",
     rel=[rel("contrasts", "IMM-008.2"), rel("contrasts", "IMM-008.3")])
defn("IMM-008.2", "asset.in_trash", "asset.status == 'trashed'", label="restorable / emptied by trash endpoints",
     rel=[rel("contrasts", "IMM-008.1"), rel("contrasts", "IMM-008.3")])
defn("IMM-008.3", "asset.trash_expired", "asset.deleted_at <= now - trash.retention",
     label="expired by the nightly check", rel=[rel("contrasts", "IMM-008.1"), rel("contrasts", "IMM-008.2")])
example("IMM-008.e1", of=["IMM-008.1", "IMM-008.2"], label="offline external-library asset",
        given={"asset.deleted_at": "2024-01-01", "asset.status": "active", "asset.is_offline": True},
        expect={"asset.is_trashed": True, "asset.in_trash": False})

# ---------------------------------------------------------------- IMM-009 restore all
rule("IMM-009.1", on=RESTORE, actor="asset_owner", if_=["asset.owner_id == caller.id", "asset.status == 'trashed'"],
     then=[set_("asset.status", "'active'"), set_("asset.deleted_at", "null")], obs=["IMM-009", "IMM-007"],
     label="restore all: transition trashed -> active")
rule("IMM-009.2", on=RESTORE, then=[respond(200, body={"count": "restored_rows"})],
     label="restore all reports rows actually restored")
rule("IMM-009.3", on=RESTORE, if_=["restored_rows == 0"],
     then=[respond(200, body={"count": 0}), emit("notify:resource_change", neg=True)])
rule("IMM-009.4", on=RESTORE, if_=["restored_rows > 0"], then=[emit("notify:resource_change", to="acting_user")],
     obs=["IMM-009", "IMM-038"])
cons("IMM-009.5", "idempotency", guarantee="idempotent", on=RESTORE, scope="per_user", key="asset.owner_id")

# ---------------------------------------------------------------- IMM-010 restore by ids
rule("IMM-010.1", on=RESTORE_IDS, group="imm.restore_ids", seq=1, if_=["len(req.ids) == 0"],
     then=[respond(200, body={"count": 0}), emit(ACCESS, neg=True)], label="empty id list: no access check")
rule("IMM-010.2", on=RESTORE_IDS, group="imm.restore_ids", seq=2, if_=["any_id(req.ids, asset.owner_id != caller.id)"],
     then=[respond(400)], label="all ids must be owned")
rule("IMM-010.3", on=RESTORE_IDS, group="imm.restore_ids", seq=3,
     then=[eif(set_("asset.status", "'active'"), "asset.status == 'trashed'"),
           eif(set_("asset.deleted_at", "null"), "asset.status == 'trashed'"),
           respond(200, body={"count": "len(req.ids)"}),
           emit("event:AssetRestoreAll", note="emitted even when zero rows changed"),
           emit("ws:on_asset_restore", to="acting_user", note="payload: all submitted ids"),
           eif(emit("notify:resource_change", to="acting_user"), "restored_rows > 0")],
     obs=["IMM-010", "IMM-007", "IMM-038"], rel=[rel("contrasts", "IMM-009.2")],
     label="restore by ids: count = ids submitted")
cons("IMM-010.4", "absence", of="guard", on=RESTORE_IDS, expr="restored_rows > 0",
     note="guard missing on the AssetRestoreAll event and on the count; present only on the resource-change notification")

# ---------------------------------------------------------------- IMM-011 offline assets not restorable
rule("IMM-011.1", on=RESTORE, if_=["asset.is_offline == true", "asset.library.external == true"],
     then=[respond(200), set_("asset.deleted_at", "null", neg=True), set_("asset.is_offline", "false", neg=True)],
     label="restore all: offline asset silently untouched")
rule("IMM-011.2", on=RESTORE_IDS, if_=["asset.is_offline == true", "asset.library.external == true"],
     then=[respond(200), set_("asset.deleted_at", "null", neg=True), set_("asset.is_offline", "false", neg=True),
           respond(error="any", neg=True)],
     label="restore by ids: offline asset silently untouched")
rule("IMM-011.3", on=SCAN, if_=["asset.is_offline == true", "file.present == true"], then=[set_("asset.is_offline", "false")],
     ev=[2], rel=[rel("see", "IMM-032.2")], label="only restoring the original file restores an offline asset")
cons("IMM-011.4", "invariant", holds="asset.status == 'active'", if_=["asset.is_offline == true", "not asset.in_trash"],
     ep="inferred", intent="observed", rel=[rel("derived_from", "IMM-008.2")],
     note="inferred mechanism: restore matches only status 'trashed'")

# ---------------------------------------------------------------- IMM-012 empty trash
rule("IMM-012.1", on=EMPTY, actor="asset_owner", if_=["asset.owner_id == caller.id", "asset.status == 'trashed'"],
     then=[set_("asset.status", "'deleted'"), delete("asset", timing="eventually"),
           delete("file:original", timing="eventually")],
     obs=["IMM-012", "IMM-007"], label="empty trash: transition trashed -> deleted")
rule("IMM-012.2", on=EMPTY, then=[respond(200, body={"count": "emptied_rows"})])
rule("IMM-012.3", on=EMPTY, if_=["emptied_rows > 0"],
     then=[emit("notify:resource_change", to="acting_user"), emit(J_EMPTY, timing="async")])
rule("IMM-012.4", on=EMPTY, if_=["emptied_rows == 0"],
     then=[emit("notify:resource_change", neg=True), emit(J_EMPTY, neg=True)])

# ---------------------------------------------------------------- IMM-013 global empty-trash job
rule("IMM-013.1", on=J_EMPTY, if_=["asset.status == 'deleted'"],
     then=[emit(J_DEL, note="one per asset, deleteOnDisk: true")], not_required=["asset.owner_id == trigger.user_id"],
     label="job handles deleted assets of every owner")
cons("IMM-013.2", "absence", of="guard", on=J_EMPTY, expr="asset.owner_id == trigger.user_id")
rule("IMM-013.3", on=J_EMPTY, mod="may", if_=["'job triggered again before earlier AssetDelete jobs ran'"],
     then=[emit(J_DEL, note="duplicate job for the same asset id")], ep="inferred",
     rel=[rel("see", "IMM-021.1")], label="repeated triggers can queue duplicate delete jobs")

# ---------------------------------------------------------------- IMM-014 empty does not remove offline assets
rule("IMM-014.1", on=EMPTY, if_=["asset.is_offline == true", "asset.library.external == true"],
     then=[delete("asset", neg=True, timing="eventually"), set_("asset.status", "'deleted'", neg=True)],
     label="empty trash leaves offline library assets")
example("IMM-014.e1", of=["IMM-014.1"], when=EMPTY, given={"asset.is_offline": True, "background_queue": "drained"},
        expect={"asset.exists": True, "asset.is_trashed": True, "asset.is_offline": True})
sides("IMM-014", side("test", "e2e title: 'should remove offline assets'", field="asset.exists", value=False),
      side("test", "same test's assertions: asset still present, isTrashed true, isOffline true",
           field="asset.exists", value=True))

# ---------------------------------------------------------------- IMM-015 retention
term("IMM-015.days", "config.trash.days", "config", "int", unit="d", default=30, min=0,
     obs=["IMM-015", "IMM-016", "IMM-018", "IMM-036"])
term("IMM-015.enabled", "config.trash.enabled", "config", "bool", default=True,
     obs=["IMM-015", "IMM-016", "IMM-020", "IMM-036"])
defn("IMM-015.ret", "trash.retention", "config.trash.days * 1d", if_=["config.trash.enabled == true"])
rule("IMM-015.1", on=J_CHECK, if_=["asset.deleted_at <= now - trash.retention"],
     then=[emit(J_DEL, note="deleteOnDisk: true")], label="expired trashed assets are queued for deletion")

# ---------------------------------------------------------------- IMM-016 trash disabled
defn("IMM-016.ret", "trash.retention", "0d", if_=["config.trash.enabled == false"],
     rel=[rel("contrasts", "IMM-015.ret")], note="configured config.trash.days is ignored")
rule("IMM-016.1", on=J_CHECK, if_=["config.trash.enabled == false", "asset.deleted_at < now"], then=[emit(J_DEL)],
     label="trash disabled: every past deletedAt is queued")
rule("IMM-016.2", on=J_CHECK, if_=["config.trash.enabled == false", "'asset was trashed while trash was enabled'"],
     then=[emit(J_DEL)], ep="inferred", rel=[rel("derived_from", "IMM-016.1")])
example("IMM-016.e1", of=["IMM-016.ret"], given={"config.trash.enabled": False, "config.trash.days": 30},
        expect={"trash.retention": 0})

# ---------------------------------------------------------------- IMM-017 nightly schedule
term("IMM-017.start", "config.nightlyTasks.startTime", "config", "string", default="00:00",
     gloss="daily time of the nightly cron: '<min> <hour> * * *'")
term("IMM-017.cleanup", "config.nightlyTasks.databaseCleanup", "config", "bool", default=True)
rule("IMM-017.1", on=NIGHTLY, if_=["config.nightlyTasks.databaseCleanup == true"], then=[emit(J_CHECK)],
     label="nightly run includes the retention sweep")
rule("IMM-017.2", on=NIGHTLY, if_=["config.nightlyTasks.databaseCleanup == false"], then=[emit(J_CHECK, neg=True)],
     label="cleanup off: no automatic expiry")
rule("IMM-017.3", on="event:worker_start", if_=["worker.type != 'microservices'", "worker.holds_lock.nightly_jobs"],
     then=[create("cron:nightly", note="fires daily at config.nightlyTasks.startTime")],
     label="only the lock-holding non-microservices worker schedules")
cons("IMM-017.4", "invariant", ep="inferred", intent="observed",
     holds="asset.removal_delay >= trash.retention and asset.removal_delay <= trash.retention + 1d + queue.latency",
     if_=["config.nightlyTasks.databaseCleanup == true"], rel=[rel("derived_from", "IMM-015.1"), rel("derived_from", "IMM-017.1")],
     label="effective retention is an interval", note="upper bound is approximate ('roughly days + 1 day')")
cons("IMM-017.5", "absence", of="evidence", expr="'documentation linking databaseCleanup to trash expiry'")

# ---------------------------------------------------------------- IMM-018 cutoff computed at sweep time
defn("IMM-018.1", "trash.cutoff", "now - trash.retention",
     note="computed at each sweep from the current, uncached configuration")
cons("IMM-018.2", "absence", of="effect", on=DEL, effect=set_("asset.expires_at", "now + trash.retention"),
     label="no expiry date is stored on the asset")
rule("IMM-018.3", on="change:config.trash", if_=["asset.deleted_at != null"],
     then=[set_("asset.effective_expiry", "asset.deleted_at + trash.retention")], ep="inferred",
     rel=[rel("derived_from", "IMM-018.1")], label="config change applies retroactively to trashed assets")

# ---------------------------------------------------------------- IMM-019 sweep selects by deletedAt only
cons("IMM-019.1", "absence", of="guard", on=J_CHECK, expr="asset.status == 'trashed'",
     label="sweep does not filter by status")
rule("IMM-019.2", on=J_CHECK, if_=["asset.is_offline == true", "asset.status == 'active'",
                                   "asset.deleted_at <= now - trash.retention"],
     then=[emit(J_DEL)], ep="inferred", label="offline library assets expire too")
rule("IMM-019.3", on=J_CHECK, if_=["asset.status == 'deleted'", "asset.deleted_at <= now - trash.retention"],
     then=[emit(J_DEL)], ep="inferred", label="assets left in status deleted expire too")
sides("IMM-019", side("doc", "docs/features/libraries.md: 'After 30 days'", field="trash.retention", value="30d"),
      side("code", "admin-configurable trash.days, 0 when trash disabled", field="trash.retention",
           value="config.trash.days"))

# ---------------------------------------------------------------- IMM-020 who decides trash vs permanent
cons("IMM-020.1", "absence", of="guard", on=DEL, expr="config.trash.enabled == true",
     label="server does not consult trash.enabled on DELETE /assets")
rule("IMM-020.2", on="ui:delete asset", via="web", actor="web_client",
     then=[set_("req.force", "ui.force_requested or not features.trash")],
     label="web client derives force from the feature flag")
rule("IMM-020.3", on="call:duplicates.resolve", via="server", if_=["config.trash.enabled == false"],
     then=[set_("asset.status", "'deleted'")], label="duplicate resolution reads the setting server-side")
rule("IMM-020.4", on="call:integrity_report.delete", via="server", then=[set_("asset.status", "'trashed'")],
     not_required=["config.trash.enabled == true"], label="integrity-report deletion always trashes")
rule("IMM-020.5", on=DEL, via="api", if_=["req.force == false", "config.trash.enabled == false"],
     then=[set_("asset.status", "'trashed'"), delete("asset", timing="scheduled", note="at the next nightly run")],
     ep="inferred", rel=[rel("derived_from", "IMM-001.1"), rel("derived_from", "IMM-016.1")],
     label="API soft delete with trash disabled")
sides("IMM-020", side("doc", "admin doc: with trash disabled deleted files 'will be permanently deleted'",
                      field="asset.status", value="deleted"),
      side("code", "server obeys client force flag; force=false gives a soft delete purged at the next nightly run",
           field="asset.status", value="trashed"))

# ---------------------------------------------------------------- IMM-021 AssetDelete job
rule("IMM-021.1", on=J_DEL, if_=["not asset.exists"], then=[respond(error="JobStatus.Failed")],
     label="delete job fails when the asset is gone")
rule("IMM-021.2", on=J_DEL, if_=["asset.exists"],
     then=[delete("asset"), emit("event:AssetDelete"), emit("ws:on_asset_delete", to="owner", note="single id")],
     obs=["IMM-021", "IMM-007", "IMM-002", "IMM-038"], label="delete job removes the row and notifies")
cons("IMM-021.3", "absence", of="guard", on=J_DEL, expr="asset.status == 'deleted' and asset.deleted_at != null",
     ep="inferred", intent="observed")
cons("IMM-021.4", "idempotency", guarantee="not_idempotent", on=J_DEL, key="asset.id",
     note="not idempotent in its reported result: a duplicate job reports Failed although the end state holds")

# ---------------------------------------------------------------- IMM-022 files on permanent deletion
rule("IMM-022.1", on=J_DEL,
     then=[delete("file:thumbnail", timing="async"), delete("file:preview", timing="async"),
           delete("file:fullsize", timing="async"), delete("file:edited_variants", timing="async"),
           delete("file:encoded_video", timing="async")], label="generated files are always queued for deletion")
rule("IMM-022.2", on=J_DEL, if_=["job.delete_on_disk == true", "asset.is_offline == false"],
     then=[delete("file:original", timing="async"), delete("file:sidecar", timing="async")])
rule("IMM-022.3", on=J_DEL, if_=["asset.is_offline == true"],
     then=[delete("file:original", neg=True), delete("file:sidecar", neg=True)],
     label="offline asset: original and sidecar stay on disk")
rule("IMM-022.4", on=J_DEL, if_=["job.delete_on_disk == false"],
     then=[delete("file:original", neg=True), delete("file:sidecar", neg=True)])

# ---------------------------------------------------------------- IMM-023 best-effort file removal
cons("IMM-023.1", "ordering", seq=["IMM-021.2", J_FILE], strict=True, label="row removed before files are unlinked")
rule("IMM-023.2", on=J_FILE, then=[delete("file:path", best_effort=True, note="each path unlinked")])
rule("IMM-023.3", on=J_FILE, if_=["unlink.failed"], then=[emit("log:warn"), respond(error="JobStatus.Success")],
     note="respond.error carries the job result; the job reports success")
rule("IMM-023.4", on=EMPTY, mod="may", if_=["asset.library.external == true", "asset.library.read_only == true"],
     then=[delete("file:original", neg=True), create("asset", timing="eventually", note="'will re-appear in the main timeline'")],
     ev=[2, 3], rel=[rel("see", "IMM-035")], label="read-only library: file survives and re-appears")

# ---------------------------------------------------------------- IMM-024 storage usage
defn("IMM-024.size", "asset.file_size", "if(exif.file_size_in_byte == null, 0, exif.file_size_in_byte)")
rule("IMM-024.1", on=J_DEL, if_=["asset.library_id == null"], then=[set_("owner.usage", "owner.usage - asset.file_size")],
     label="permanent deletion decreases owner usage")
rule("IMM-024.2", on=J_DEL, if_=["asset.library_id != null"], then=[set_("owner.usage", "owner.usage", neg=True)],
     ep="explicit", intent="observed", label="library assets do not change usage")
cons("IMM-024.3", "absence", of="effect", on=DEL, effect=set_("owner.usage", "owner.usage - asset.file_size"),
     ep="inferred", label="trashed assets still count against usage")

# ---------------------------------------------------------------- IMM-025 live photo cascade
rule("IMM-025.1", on=J_DEL, if_=["asset.live_photo_video_id != null", "live_photo_count(asset.live_photo_video_id) == 0"],
     then=[emit(J_DEL, note="for the motion asset; inherits the effective deleteOnDisk")],
     note="count evaluated after the still asset row is removed", label="live photo: motion asset deleted too")
rule("IMM-025.2", on=J_DEL, if_=["asset.live_photo_video_id != null", "live_photo_count(asset.live_photo_video_id) > 0"],
     then=[emit(J_DEL, neg=True)], label="shared motion asset survives")

# ---------------------------------------------------------------- IMM-026 stack repair
rule("IMM-026.1", on=J_DEL, group="imm.stack_repair", if_=["asset.stack_id != null", "stack.remaining_count < 2"],
     then=[delete("stack")], label="stack dissolved")
rule("IMM-026.2", on=J_DEL, group="imm.stack_repair",
     if_=["asset.stack_id != null", "stack.remaining_count >= 2", "asset.id == stack.primary_asset_id"],
     then=[set_("stack.primary_asset_id", "stack.remaining_ids[0]")], label="first remaining asset promoted")
rule("IMM-026.3", on=J_DEL, group="imm.stack_repair",
     if_=["asset.stack_id != null", "stack.remaining_count >= 2", "asset.id != stack.primary_asset_id"],
     then=[none()], label="stack untouched")

# ---------------------------------------------------------------- IMM-027 what counts as remaining
defn("IMM-027.1", "stack.remaining_count",
     "count_where(stack.assets, member.id != stack.primary_asset_id and member.visibility == 'timeline' and member.status != 'deleted')",
     label="trashed members count as remaining, deleted do not")
term("IMM-027.cw", "count_where", "predicate", "int", gloss="count_where(set, p): number of members satisfying p")
example("IMM-027.e1", of=["IMM-026.1"], label="primary deleted, other members all pending deletion",
        given={"asset.id == stack.primary_asset_id": True, "member.status": "deleted", "stack.remaining_count": 0},
        expect={"stack.exists": False})
sides("IMM-027", side("test", "medium test title: '(3 trashed assets)'", field="member.status", value="trashed"),
      side("test", "the same test sets status Deleted", field="member.status", value="deleted"))

# ---------------------------------------------------------------- IMM-028 partners
rule("IMM-028.1", on=GET, actor="partner", if_=["caller.relation == 'partner'", "asset.deleted_at != null"],
     then=[respond(400)], label="partner cannot view owner's trashed asset")
rule("IMM-028.2", on="http:GET /timeline", if_=["req.with_other_users == true", "req.is_trashed != null"],
     then=[respond(400)], label="timeline with other users rejects isTrashed")
sides("IMM-028", side("doc", "'Access to all non-archived and trashed photos and videos' read as non-archived, and also trashed",
                      field="partner_sees_trashed", value=True),
      side("doc", "same sentence read as non-(archived or trashed)", field="partner_sees_trashed", value=False),
      side("test", "tests and code: trashed is excluded", field="partner_sees_trashed", value=False))

# ---------------------------------------------------------------- IMM-029 albums and shared links
rule("IMM-029.1", on="call:access.check asset.read", if_=["caller.relation in ['album_member', 'album_editor', 'shared_link']",
                                                          "asset.deleted_at != null"],
     then=[set_("access.granted", "false")], intent="observed", ep="inferred",
     label="album / shared-link access requires deletedAt null")
defn("IMM-029.2", "album.asset_count", "count_where(album.assets, asset.deleted_at == null)", ep="explicit",
     note="per-contributor counts exclude trashed assets the same way")
cons("IMM-029.3", "absence", of="effect", on=DEL, effect=delete("album_asset_membership"), ep="inferred")
rule("IMM-029.4", on=RESTORE, if_=["asset.album_membership.exists"], then=[set_("album.asset_visible", "true")],
     ep="inferred", rel=[rel("derived_from", "IMM-029.3")], label="restore implicitly restores album sharing")

# ---------------------------------------------------------------- IMM-030 upload dedup vs trash
rule("IMM-030.1", on="http:POST /assets/bulk-upload-check", if_=["upload.checksum == existing.checksum"],
     then=[respond(body={"action": "REJECT", "reason": "duplicate", "isTrashed": "existing.is_trashed"})],
     not_required=["existing.deleted_at == null"], label="bulk check reports trashed match as duplicate")
rule("IMM-030.2", on="http:POST /assets", if_=["upload.checksum == existing.checksum"],
     then=[respond(body={"status": "duplicate", "id": "existing.id"}),
           set_("existing.status", "'active'", neg=True, note="trashed asset is not restored (inferred)")],
     label="upload hitting the checksum constraint")
cons("IMM-030.3", "absence", of="guard", on="http:POST /assets", expr="existing.deleted_at == null",
     label="dedup does not exclude trashed assets")
cons("IMM-030.4", "invariant", ep="inferred", holds="upload.blocked == true",
     if_=["upload.checksum == existing.checksum", "existing.is_trashed", "existing.exists"],
     note="blocking lasts until the retention sweep physically removes the trashed asset",
     rel=[rel("depends_on", "IMM-015.1")])

# ---------------------------------------------------------------- IMM-031 trashing is unguarded
cons("IMM-031.1", "absence", of="guard", on=DEL, expr="asset.status == 'active'",
     rel=[rel("contrasts", "IMM-007.1", why="IMM-007.1 uses the status condition as the from-state of a transition, not as an enforced guard")],
     label="soft delete is applied regardless of current state")
rule("IMM-031.2", on=DEL, if_=["asset.status == 'trashed'", SOFT], then=[set_("asset.deleted_at", "now")],
     ep="inferred", label="re-trashing restarts the retention window")
rule("IMM-031.3", on=DEL, if_=["asset.status == 'deleted'", SOFT], then=[set_("asset.status", "'trashed'")],
     ep="inferred", mod="may", note="race with the AssetDelete job, which removes the row irrespective of status",
     obs=["IMM-031", "IMM-037"], label="possible regression deleted -> trashed")
cons("IMM-031.4", "idempotency", guarantee="not_idempotent", on=DEL, key="asset.id", ep="inferred",
     note="idempotent in state (trashed) but not in its temporal side effect (deadline extension)")

# ---------------------------------------------------------------- IMM-032 library scan shares deletedAt
rule("IMM-032.1", on=SCAN, if_=["file.missing or file.excluded"],
     then=[set_("asset.is_offline", "true"),
           set_("asset.deleted_at", "if(asset.deleted_at != null, asset.deleted_at, scan.started_at)"),
           set_("asset.status", "asset.status", neg=True, note="status is not changed"),
           emit("job:any", neg=True), emit("event:any", neg=True)],
     label="file disappears: asset goes offline, shown as trashed")
rule("IMM-032.2", on=SCAN, if_=["asset.is_offline == true", "file.present == true", "asset.status == 'active'"],
     then=[set_("asset.is_offline", "false"), set_("asset.deleted_at", "null")],
     label="file comes back: asset online again")
rule("IMM-032.3", on=SCAN, if_=["asset.is_offline == true", "file.present == true", "asset.status == 'trashed'"],
     then=[set_("asset.is_offline", "false"), set_("asset.deleted_at", "null", neg=True),
           set_("asset.status", "'active'", neg=True)],
     rel=[rel("exception_of", "IMM-032.2")], label="user-trashed state and timestamp are preserved")
example("IMM-032.e1", of=["IMM-008.1", "IMM-008.2"], label="normal",
        given={"asset.status": "active", "asset.is_offline": False, "asset.deleted_at": None},
        expect={"asset.is_trashed": False, "asset.in_trash": False})
example("IMM-032.e2", of=["IMM-008.1", "IMM-008.2"], label="offline, shown in trash, not restorable via API",
        given={"asset.status": "active", "asset.is_offline": True, "asset.deleted_at": "set"},
        expect={"asset.is_trashed": True, "asset.in_trash": False})
example("IMM-032.e3", of=["IMM-008.1", "IMM-008.2"], label="user-trashed",
        given={"asset.status": "trashed", "asset.is_offline": False, "asset.deleted_at": "set"},
        expect={"asset.is_trashed": True, "asset.in_trash": True})
example("IMM-032.e4", of=["IMM-008.1", "IMM-008.2"], label="user-trashed and offline (original timestamp kept)",
        given={"asset.status": "trashed", "asset.is_offline": True, "asset.deleted_at": "set"},
        expect={"asset.is_trashed": True, "asset.in_trash": True})
example("IMM-032.e5", of=["IMM-033.1"], label="pending deletion; scan ignores it",
        given={"asset.status": "deleted", "asset.is_offline": True}, expect={"asset.is_offline": True})

# ---------------------------------------------------------------- IMM-033 scan ignores pending deletions
rule("IMM-033.1", on=SCAN, if_=["asset.is_offline == true", "asset.status == 'deleted'"],
     then=[set_("asset.is_offline", "false", neg=True)], not_required=["file.present == false"],
     label="pending-deletion asset is not brought back online")

# ---------------------------------------------------------------- IMM-034 no working e2e verification
cons("IMM-034.1", "absence", of="evidence",
     expr="'working end-to-end test that emptying the trash or expiry leaves an offline asset original file on disk'",
     searched=["e2e test (skipped; stated reason: time cannot be forwarded)", "medium/unit tests of the AssetDelete job (cover it)"],
     rel=[rel("see", "IMM-022.3"), rel("see", "IMM-014.1")])
sides("IMM-034", side("test", "IMM-014 active test: offline asset remains after empty", field="trashed_total", value=1),
      side("test", "skipped test body asserts trashed total is 0 (not authoritative)", field="trashed_total", value=0))

# ---------------------------------------------------------------- IMM-035..037 open questions
caveat("IMM-035.q", "open_question",
       "What makes a file from a read-only external library 're-appear in the main timeline' after the trash is "
       "emptied, as the FAQ claims? In the trash/delete code the asset row is removed and the failed unlink is only "
       "logged; not established whether (and when) the asset is re-created, e.g. by a later library scan, or whether "
       "edits/album membership of the old asset are lost.",
       topic=[EMPTY, J_FILE, SCAN, "asset.library.read_only"], about=["IMM-023.4", "IMM-023.3"],
       looked_at=["trash/delete code", "FAQ"])
caveat("IMM-036.q", "open_question",
       "Is trash.days = 0 with trash.enabled = true intended to be equivalent to disabling the trash? No doc or test "
       "addresses this combination.",
       topic=["config.trash.days", "config.trash.enabled", "features.trash"], about=["IMM-036.1", "IMM-036.2"],
       looked_at=["docs/docs/administration/system-settings.md", "config.dto.ts", "asset service specs"])
rule("IMM-036.1", on=J_CHECK, if_=["config.trash.days == 0", "config.trash.enabled == true", "asset.deleted_at <= now"],
     then=[emit(J_DEL)], ep="inferred", label="days = 0: everything expires at the next nightly run")
rule("IMM-036.2", on="ui:delete asset", actor="client", if_=["config.trash.days == 0", "config.trash.enabled == true"],
     then=[set_("req.force", "false"), set_("features.trash", "true")], ep="inferred",
     label="clients still soft-delete and show a trash")
caveat("IMM-037.q", "open_question",
       "Can a user cancel a permanent deletion between the request and the background job? Whether 'no undo once "
       "force-deleted or emptied' is an intended guarantee is not stated.",
       topic=["asset.status", DEL, EMPTY, J_DEL], about=["IMM-007.3", "IMM-037.1", "IMM-031.3"],
       looked_at=["trash repository", "asset service", "web client undo"])
rule("IMM-037.1", on="ui:undo delete", via="web", if_=["req.force == true"], then=[none()], mod="must_not",
     ep="explicit", intent="observed", label="web offers undo only for non-force deletes",
     note="the undo action is not offered at all for force deletes")

# ---------------------------------------------------------------- IMM-038 notifications
rule("IMM-038.1", on=DEL, if_=[SOFT],
     then=[emit("ws:on_asset_trash", to="acting_user", note="payload: array of ids"),
           emit("notify:resource_change", to="acting_user", note="assets and visibility-dependent resources")],
     label="soft delete notifications")
rule("IMM-038.2", on=RESTORE, then=[emit("event:AssetRestoreAll", neg=True), emit("ws:on_asset_restore", neg=True)],
     rel=[rel("contrasts", "IMM-010.3")], label="restore all emits no AssetRestoreAll event")
cons("IMM-038.3", "absence", of="effect", on=DEL, effect=emit("ws:on_asset_trash", to="partners_and_album_members"),
     label="non-acting users are not notified")
cons("IMM-038.4", "ordering", seq=[J_DEL, "ws:on_asset_delete"], strict=True,
     note="on_asset_delete is sent once per asset, only after the background job removed it")
