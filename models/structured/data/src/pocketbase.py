from _dsl import *

# PocketBase record authentication (PB-001..PB-037). Hand-encoded.
REQ_OTP = "http:POST /api/collections/{collection}/request-otp"
AUTH_OTP = "http:POST /api/collections/{collection}/auth-with-otp"
AUTH_PW = "http:POST /api/collections/{collection}/auth-with-password"
AUTH_OAUTH2 = "http:POST /api/collections/{collection}/auth-with-oauth2"
REFRESH = "http:POST /api/collections/{collection}/auth-refresh"
IMPERSONATE = "http:POST /api/collections/{collection}/impersonate/{id}"
AUTH_METHODS = "http:GET /api/collections/{collection}/auth-methods"
GATE = "event:auth_response"          # shared gate reached after a successful credential check
HOURLY = "schedule:0 * * * *"
NOT_AUTH = "not collection.exists or collection.type != 'auth'"
OTP_ID_BODY = {"otpId": "string"}


def eif(effect, cond):
    """Effect-level condition (works around _dsl._clean turning an effect's if_ string into a list)."""
    e = dict(effect)
    e["if"] = cond
    return e


# ---------------------------------------------------------------- PB-001
rule("PB-001.1", on=REQ_OTP, actor="anyone", group="pb.request_otp", seq=1, if_=NOT_AUTH, then=[respond(404)],
     label="request-otp: missing or non-auth collection")
rule("PB-001.2", on=REQ_OTP, actor="anyone", group="pb.request_otp", seq=2, if_="config.otp.enabled == false",
     then=[respond(403)], label="request-otp: OTP disabled")
rule("PB-001.3", on=REQ_OTP, actor="anyone", group="pb.request_otp", seq=3,
     if_="'request body unparsable' or req.email == '' or not is_email(req.email) or len(req.email) > 255",
     then=[respond(400)], label="request-otp: invalid body")
cons("PB-001.4", "ordering", seq=["PB-001.1", "PB-001.2", "body_bind", "PB-001.3"], strict=True,
     label="collection and OTP-enabled checks precede reading the body")

# ---------------------------------------------------------------- PB-002
rule("PB-002.1", on=REQ_OTP, actor="anyone", group="pb.request_otp", seq=4, if_="not record.exists",
     then=[respond(200, body=OTP_ID_BODY, note="otpId is a freshly generated random fake id"),
           create("otp", neg=True), emit("email:otp_code", neg=True),
           emit("hook:OnRecordRequestOTPRequest", note="triggered once, with a nil record")],
     label="request-otp: unknown email still answers 200")
term("PB-002.rec", "record.exists", "predicate", "bool", gloss="an auth record of the path collection matches req.email")
cons("PB-002.2", "equivalence", mod="must", cases=["record.exists", "not record.exists"],
     observable=["status", "body"], rules=["PB-002.1", "PB-003.1"],
     label="request-otp must not reveal whether the email exists")
cons("PB-002.3", "equivalence", mod="not_guaranteed", cases=["record.exists", "not record.exists"],
     observable=["timing", "hook_visible_outcome", "log"],
     note="source calls the protection 'very rudimentary'; handler returns an internal error after writing the 200")

# ---------------------------------------------------------------- PB-003
rule("PB-003.1", on=REQ_OTP, actor="anyone", group="pb.request_otp", seq=5,
     if_=["record.exists", "otp.non_expired_count <= const.otp.reuse_threshold or app.is_dev"],
     then=[create("otp"), set_("otp.record_ref", "record.id"), set_("otp.collection_ref", "collection.id"),
           set_("otp.password", "random_digits(config.otp.length)"),
           respond(200, body=OTP_ID_BODY, note="otpId is the id of the new OTP"),
           emit("email:otp_code", to="record.email", timing="async", note="not awaited by the response")],
     label="request-otp: create OTP and mail it in the background")
term("PB-003.alpha", "otp.password", "entity", "string", values=["0", "1", "2", "3", "4", "5", "6", "7", "8", "9"],
     gloss="random numeric code; alphabet is the listed digits; length = config.otp.length")
cons("PB-003.2", "ordering", mod="not_guaranteed", seq=["respond 200", "email:otp_code sent"],
     note="no ordering guarantee between response and mail; decoupled for timing equivalence with PB-002")

# ---------------------------------------------------------------- PB-004
term("PB-004.thr", "const.otp.reuse_threshold", "constant", "int", default=9, scope="per auth record",
     gloss="a new OTP is refused when the count of non-expired OTPs is > this (i.e. 10 or more)")
term("PB-004.cnt", "otp.non_expired_count", "state", "int", scope="per auth record",
     gloss="OTPs of the record that are not expired (window = config.otp.duration)")
rule("PB-004.1", on=REQ_OTP, actor="anyone", group="pb.request_otp", seq=5,
     if_=["record.exists", "otp.non_expired_count > const.otp.reuse_threshold", "not app.is_dev"],
     then=[create("otp", neg=True), emit("email:otp_code", neg=True),
           respond(200, body=OTP_ID_BODY, note="otpId of the most recently issued existing OTP"),
           emit("log:warn", note="Too many OTP requests - reusing the last issued")],
     label="request-otp: issuance cap reuses last OTP")
cons("PB-004.2", "equivalence", cases=["otp.non_expired_count > const.otp.reuse_threshold",
                                       "otp.non_expired_count <= const.otp.reuse_threshold"],
     observable=["status", "body"], rules=["PB-004.1", "PB-003.1"], ep="inferred",
     label="over-limit response looks like the normal one")
example("PB-004.e1", of="PB-003.1", given={"record.exists": True, "otp.non_expired_count": 8, "app.is_dev": False},
        expect={"otp.created": True, "resp.status": 200}, ev=[3])
example("PB-004.e2", of="PB-004.1", given={"record.exists": True, "otp.non_expired_count": 10, "app.is_dev": False},
        expect={"otp.created": False, "resp.status": 200}, ev=[4])
example("PB-004.e3", of="PB-003.1", given={"record.exists": True, "otp.non_expired_count": 9, "app.is_dev": False},
        expect={"otp.created": True}, ep="inferred", note="boundary untested; from code condition")
sides("PB-004", side("test", "scenario names '< 9 non-expired' / '> 9 non-expired'", field="threshold", value="9"),
      side("test", "fixtures insert 8 and 10 non-expired OTPs", field="tested_counts", value="[8, 10]"),
      side("code", "running count of non-expired > 9", field="condition", value="otp.non_expired_count > 9"))

# ---------------------------------------------------------------- PB-005
rule("PB-005.1", on="event:otp_email_send_failed", then=[delete("otp", note="the just-created OTP"), emit("log:error"),
     respond(neg=True, status=200, note="client already received 200 with that otpId; learns nothing")],
     ep="inferred", intent="observed", label="OTP mail failure deletes the OTP after the 200")
rule("PB-005.2", on="event:otp_email_sent", if_="otp.sent_to == ''", then=[set_("otp.sent_to", "email.to[0]")],
     ep="explicit", label="sentTo filled only after a successful send")
rule("PB-005.3", on="event:otp_email_sent", if_="otp.sent_to != ''", then=[set_("otp.sent_to", "email.to[0]", neg=True)],
     ep="explicit")
rule("PB-005.4", on="event:otp_email_suppressed_by_hook", then=[set_("otp.sent_to", "email.to[0]", neg=True)],
     ep="explicit", label="suppressed mail leaves sentTo empty")
cons("PB-005.5", "ordering", seq=["PB-003.1", "PB-005.1"], strict=True,
     note="success response can later be invalidated by the asynchronous failure")

# ---------------------------------------------------------------- PB-006
term("PB-006.en", "config.otp.enabled", "config", "bool", default=False, scope="per auth collection")
term("PB-006.dur", "config.otp.duration", "config", "duration", unit="s", default=180, min=10, max=86400,
     when="config.otp.enabled", scope="per auth collection", gloss="required when OTP is enabled")
term("PB-006.len", "config.otp.length", "config", "int", unit="chars", default=8, min=4,
     when="config.otp.enabled", scope="per auth collection", gloss="required when OTP is enabled; no upper bound")
cons("PB-006.1", "absence", of="limit", expr="config.otp.length <= req.password.max_len", ep="inferred",
     note="a configured length above the auth-with-otp password maximum yields codes that can never be submitted",
     rel=[rel("see", "PB-007.pw")])
cons("PB-006.2", "absence", of="guard", on="event:collection_validation",
     expr="config.otp.enabled == false and (config.otp.duration < 10 or config.otp.length < 4)",
     label="bounds are not validated while OTP is disabled")

# ---------------------------------------------------------------- PB-007
term("PB-007.id", "req.otp_id", "input", "string", unit="chars", min=1, max=255, gloss="required")
term("PB-007.pw", "req.password", "input", "string", unit="chars", min=1, max=71, scope="auth-with-otp",
     gloss="required")
INVALID_OTP = "Invalid or expired OTP"
_causes = [("1", 1, "not otp.exists", "unknown otpId"),
           ("2", 2, "otp.collection_ref != collection.id", "OTP of a different collection than the path"),
           ("3", 3, "otp.expired", "expired OTP"),
           ("4", 4, "not otp.record.exists", "auth record of the OTP no longer exists"),
           ("5", 6, "req.password != otp.password", "wrong password")]
for _l, _s, _c, _lab in _causes:
    rule("PB-007." + _l, on=AUTH_OTP, group="pb.auth_otp", seq=_s, if_=_c,
         then=[respond(400, message=INVALID_OTP), emit("hook:any", neg=True)], label="auth-with-otp: " + _lab)
cons("PB-007.6", "equivalence", cases=[c for _, _, c, _ in _causes], observable=["status", "message"],
     rules=["PB-007." + l for l, _, _, _ in _causes], label="all OTP-specific failures are one generic 400")

# ---------------------------------------------------------------- PB-008
defn("PB-008.exp", "otp.expired", "now - otp.created > config.otp.duration", intent="observed",
     note="evaluated at use time against the collection's current duration; nothing is stored on the OTP")
rule("PB-008.1", on=HOURLY, then=[delete("otp", where="otp.expired")], ep="explicit", intent="observed",
     label="hourly cron deletes expired OTPs")
cons("PB-008.2", "absence", of="guard", on=HOURLY, expr="config.otp.enabled == true", ep="explicit",
     note="cleanup covers all auth collections, even those with OTP disabled")
rule("PB-008.3", on="change:config.otp.duration", mod="may",
     then=[set_("otp.expired", "now - otp.created > config.otp.duration",
                note="already issued OTPs are retroactively shortened/extended")], ep="inferred")

# ---------------------------------------------------------------- PB-009
term("PB-009.max", "const.otp_attempts.max", "constant", "int", default=5, scope="per (auth record, client IP)")
term("PB-009.win", "const.otp_attempts.window", "constant", "duration", unit="s", default=180,
     gloss="fixed window, in-memory")
term("PB-009.cnt", "otp_attempts.count", "state", "int", scope="per (auth record, client IP)",
     gloss="auth-with-otp attempts that reached the limiter in the current fixed window, including this one; "
           "shared by all OTPs of the record")
RL_MSG = "Too many attempts, please try again later with a new OTP."
rule("PB-009.1", on=AUTH_OTP, group="pb.auth_otp", seq=5,
     if_=["otp.exists", "otp.collection_ref == collection.id", "not otp.expired", "otp.record.exists",
          "client.ip != ''"],
     then=[set_("otp_attempts.count", "otp_attempts.count + 1")], not_required=["req.password != otp.password"],
     label="every attempt reaching the limiter is counted, also successful ones")
rule("PB-009.2", on=AUTH_OTP, group="pb.auth_otp", seq=5.5,
     if_=["otp_attempts.count > const.otp_attempts.max"], then=[respond(429, message=RL_MSG)],
     not_required=["req.password != otp.password"], rel=[rel("exception_of", "PB-007.6",
     why="429 reveals that the otpId exists and is not expired")], label="auth-with-otp: brute-force guard")
for _l in ("1", "2", "3", "4"):
    cons("PB-009.n" + _l, "absence", of="effect", on=AUTH_OTP, if_=[_causes[int(_l) - 1][2]],
         effect=set_("otp_attempts.count", "otp_attempts.count + 1"), label="early failure consumes no attempt budget")
rule("PB-009.3", on=AUTH_OTP, group="pb.auth_otp", seq=4.5, if_="client.ip == ''",
     then=[set_("otp_attempts.count", "otp_attempts.count + 1", neg=True), emit("log:warn")], ep="inferred",
     label="limiter skipped when client IP is empty")
cons("PB-009.4", "absence", of="guard", on=AUTH_OTP,
     expr="config.rate_limits.enabled == true and not caller.is_superuser", ep="inferred",
     note="hard-coded limiter appears to apply regardless of the configurable rate-limit switches",
     rel=[rel("contrasts", "PB-036")])
cons("PB-009.5", "ordering", strict=True,
     seq=["PB-007.1", "PB-007.2", "PB-007.3", "PB-007.4", "PB-009.2", "PB-007.5"],
     label="auth-with-otp check order")
_seq = [("A", False, 400), ("A", False, 400), ("B", False, 400), ("B", False, 400), ("B", False, 400),
        ("A", False, 429), ("A", True, 429), ("A", True, 429), ("B", True, 429)]
for _i, (_o, _ok, _st) in enumerate(_seq, 1):
    example("PB-009.e%d" % _i, of=["PB-009.2"], when=AUTH_OTP,
            given={"otp_attempts.count": _i, "req.otp_id": _o, "password_correct": _ok, "const.otp_attempts.max": 5},
            expect={"resp.status": _st}, ev=[2])
sides("PB-009", side("code", "429 message: retry 'with a new OTP'", field="message"),
      side("test", "a different OTP of the same record is rejected until the 180 s window resets",
           field="counter_key", value="[record.id, client.ip]"))

# ---------------------------------------------------------------- PB-010
rule("PB-010.1", on=AUTH_OTP, group="pb.auth_otp", seq=7, if_="req.password == otp.password",
     then=[delete("otp", best_effort=True, note="a failed deletion is only logged"), emit(GATE)],
     ep="explicit", label="correct OTP is deleted before the auth outcome is known")
cons("PB-010.2", "idempotency", guarantee="at_most_once", on=AUTH_OTP, key=["otp.id"],
     scope="successful validation of one OTP", mod="must", ep="explicit",
     note="barring delete failure")
cons("PB-010.3", "invariant", holds="otp.deleted", if_=["req.password == otp.password", "resp.status in [200, 401]"],
     ep="explicit", label="OTP consumed on 200 and on MFA 401")
cons("PB-010.4", "invariant", holds="otp.deleted", if_=["req.password == otp.password", "resp.status == 403"],
     ep="inferred", label="OTP consumed even when AuthRule rejects")
cons("PB-010.5", "invariant", holds="not otp.deleted", if_=["resp.status in [400, 429]"], scope=AUTH_OTP,
     ep="explicit", label="OTP not consumed on 400 / 429")
cons("PB-010.6", "ordering", seq=["delete otp", GATE], strict=True)

# ---------------------------------------------------------------- PB-011
caveat("PB-011.q", "open_question",
       "Is OTP redemption atomic under concurrent requests? Can two simultaneous auth-with-otp requests with the "
       "same otpId and correct code both succeed? No lock, transaction or compare-and-delete was found in the "
       "handler; the delete result is only logged. Whether it is prevented elsewhere (e.g. DB serialization) "
       "could not be established.",
       topic=[AUTH_OTP, "otp.id"], about=["PB-011.1", "PB-010.2"],
       looked_at=["apis/record_auth_with_otp.go", "core/otp_model.go", "core/otp_query.go"])
cons("PB-011.1", "absence", of="guard", on=AUTH_OTP, expr="'lock, transaction or compare-and-delete around redemption'",
     searched=["apis/record_auth_with_otp.go", "core/otp_model.go", "core/otp_query.go"])

# ---------------------------------------------------------------- PB-012
UPG = ["req.password == otp.password", "record.verified == false", "otp.sent_to != ''", "otp.sent_to == record.email"]
rule("PB-012.1", on=AUTH_OTP, if_=UPG,
     then=[set_("record.verified", "true", best_effort=True, note="save failure only logged"),
           eif(set_("record.password", "random_string(30)", best_effort=True,
                    note="~30 chars; comment: hardening against pre-hijacking, 'technically not required'"),
               "config.mfa.enabled == false")],
     not_required=["resp.status == 200"], label="OTP login marks record verified")
rule("PB-012.2", on=AUTH_OTP,
     if_=["req.password == otp.password", "otp.sent_to == '' or otp.sent_to != record.email"],
     then=[set_("record.verified", "true", neg=True), set_("record.password", "random_string(30)", neg=True)],
     label="no upgrade when sentTo is empty or differs from email")
cons("PB-012.3", "ordering", seq=["PB-012.1", GATE], strict=True,
     note="upgrade happens before and regardless of login completion (e.g. MFA pending)")

# ---------------------------------------------------------------- PB-013
rule("PB-013.2", on="change:record.token_key", then=[delete("otp", where="otp.record_ref == record.id")],
     label="tokenKey rotation deletes all OTPs of the record")
rule("PB-013.3", on="change:record.verified", if_="record.verified == true",
     then=[delete("external_auth", where="external_auth.record_ref == record.id")],
     label="verified upgrade deletes OAuth2 external-auth links")
rule("PB-013.1", on=AUTH_OTP, if_=UPG + ["config.mfa.enabled == false"],
     then=[set_("record.token_key", "random()"), set_("token.valid", "false", note="every previously issued token"),
           delete("otp", where="otp.record_ref == record.id"),
           delete("external_auth", where="external_auth.record_ref == record.id")],
     rel=[rel("derived_from", "PB-012.1"), rel("derived_from", "PB-029.3"), rel("derived_from", "PB-029.1"),
          rel("derived_from", "PB-013.2"), rel("derived_from", "PB-013.3")],
     label="cascade of verified upgrade without MFA")
rule("PB-013.4", on=AUTH_OTP, if_=["req.password == otp.password", "otp.sent_to == ''"],
     then=[delete("external_auth", neg=True)], label="without upgrade external auths are kept")
cons("PB-013.5", "ordering", seq=["save record", "issue 200 token"], ep="inferred",
     note="so the returned token is signed with the new key")

# ---------------------------------------------------------------- PB-014
term("PB-014.id", "req.identity", "input", "string", unit="chars", min=1, max=255, gloss="required")
term("PB-014.pw", "req.password", "input", "string", unit="chars", min=1, max=255, scope="auth-with-password",
     gloss="required", rel=[rel("contrasts", "PB-007.pw")])
term("PB-014.if", "req.identity_field", "input", "string",
     gloss="optional; must be one of config.password_auth.identity_fields")
term("PB-014.en", "config.password_auth.enabled", "config", "bool", scope="per auth collection")
term("PB-026.oauth", "config.oauth2.enabled", "config", "bool", scope="per auth collection")
term("PB-018.rule", "config.auth_rule", "config", "other", scope="per auth collection", default="",
     gloss="collection AuthRule: nil, empty string, or a user-authored filter expression")
FAIL_AUTH = "Failed to authenticate."
rule("PB-014.1", on=AUTH_PW, group="pb.auth_pw", seq=1, if_=NOT_AUTH, then=[respond(404)])
rule("PB-014.2", on=AUTH_PW, group="pb.auth_pw", seq=2, if_="config.password_auth.enabled == false",
     then=[respond(403)])
rule("PB-014.3", on=AUTH_PW, group="pb.auth_pw", seq=3,
     if_="len(req.identity) < 1 or len(req.identity) > 255 or len(req.password) < 1 or len(req.password) > 255",
     then=[respond(400)], label="auth-with-password: validation error")
rule("PB-014.4", on=AUTH_PW, group="pb.auth_pw", seq=4, if_="not record.found",
     then=[respond(400, message=FAIL_AUTH, body={})], label="auth-with-password: unknown identity")
rule("PB-014.5", on=AUTH_PW, group="pb.auth_pw", seq=5, if_=["record.found", "not password.matches"],
     then=[respond(400, message=FAIL_AUTH, body={})], label="auth-with-password: wrong password")
rule("PB-014.6", on=AUTH_PW, group="pb.auth_pw", seq=6, if_=["record.found", "password.matches"],
     then=[emit(GATE, note="outcome 200 token+record or 401 mfaId")])
cons("PB-014.7", "equivalence", cases=["not record.found", "record.found and not password.matches"],
     observable=["status", "message", "body"], rules=["PB-014.4", "PB-014.5"],
     label="unknown identity == wrong password")

# ---------------------------------------------------------------- PB-015
rule("PB-015.1", on=AUTH_PW, if_=["not record.found", "collection.record_count > 0"],
     then=[emit("call:dummy_password_hash_check", note="ValidatePassword('') against an arbitrary existing record, "
                                                       "before returning the generic failure")],
     label="dummy hash check on the not-found path")
rule("PB-015.2", on=AUTH_PW, if_=["not record.found", "collection.record_count == 0"],
     then=[emit("call:dummy_password_hash_check", neg=True)], label="empty collection: no dummy check")
cons("PB-015.3", "equivalence", cases=["not record.found", "record.found and not password.matches"],
     observable=["timing"], rules=["PB-014.4", "PB-014.5"], note="approximate cost equality; no test asserts timing",
     label="timing side-channel mitigation")
cons("PB-015.4", "absence", of="guard", on="call:dummy_password_hash_check", expr="registrations.disabled")
sides("PB-015", side("changelog", "motivation scoped to 'when registrations are disabled'", field="condition",
                     value="registrations.disabled"),
      side("code", "applied unconditionally on the not-found path", field="condition", value="true"))

# ---------------------------------------------------------------- PB-016
term("PB-016.fields", "config.password_auth.identity_fields", "config", "set", scope="per auth collection",
     gloss="ordered list of identity field names")
rule("PB-016.1", on=AUTH_PW, group="pb.auth_pw", seq=3,
     if_=["req.identity_field != ''", "req.identity_field not in config.password_auth.identity_fields"],
     then=[respond(400)], label="identityField must be a configured identity field")
defn("PB-016.2", "identity.search_fields",
     "if(req.identity_field != '', [req.identity_field], email_first(config.password_auth.identity_fields))",
     note="email_first: configured order with 'email' moved to the front (carries a @todo to possibly remove)")
defn("PB-016.3", "identity.field_searched", "f in identity.search_fields and (f != 'email' or is_email(req.identity))",
     if_="req.identity_field == ''", label="email field skipped for a non-email identity")
defn("PB-016.4", "record.found", "first_match(identity.search_fields, req.identity) != null",
     note="first field that yields a record wins; password is then validated on that single record")
cons("PB-016.5", "absence", of="effect", on=AUTH_PW, if_=["record.found", "not password.matches"],
     effect=emit("call:search_remaining_identity_fields"), ep="inferred",
     label="later fields are not tried after a wrong password")
rule("PB-016.6", on=AUTH_PW,
     if_=["req.identity_field != ''", "'credential is valid under a different identity field than req.identity_field'"],
     then=[respond(400, message=FAIL_AUTH)], label="mismatched explicit identityField fails generically")

# ---------------------------------------------------------------- PB-017
defn("PB-017.1", "identity.match_case_insensitive", "identity_field.unique_index.collation == 'NOCASE'",
     note="otherwise the match is exact; governed by the collation of the field's single-column unique index")
cons("PB-017.2", "invariant", holds="identity_field.has_single_column_unique_index", scope=AUTH_PW,
     label="identity field needs a single-column unique index")
rule("PB-017.3", on=AUTH_PW, if_="not identity_field.has_single_column_unique_index", then=[respond(500)],
     ep="inferred", note="lookup errors; untested, collection validation may make the state unreachable")
example("PB-017.e1", of="PB-017.1", given={"identity_field.unique_index.collation": "NOCASE"},
        expect={"identity.match_case_insensitive": True})

# ---------------------------------------------------------------- PB-018
term("PB-018.kind", "auth_rule.kind", "config", "enum", values=["nil", "empty", "filter"], default="empty",
     scope="per auth collection", gloss="AuthRule value: nil / empty string / filter expression")
AUTHRULE_MSG = "The request doesn't satisfy the collection requirements to authenticate."
for _l, _ev in (("pw", AUTH_PW), ("otp", AUTH_OTP), ("oauth2", AUTH_OAUTH2), ("refresh", REFRESH),
                ("imp", IMPERSONATE)):
    rule("PB-018.via_" + _l, on=_ev, if_="credential.valid", then=[emit(GATE)],
         label="passes through the shared auth gate")
rule("PB-018.1", on=GATE, group="pb.gate", seq=2, if_="auth_rule.kind == 'nil'",
     then=[respond(403, message=AUTHRULE_MSG)], label="nil AuthRule disallows authentication")
rule("PB-018.2", on=GATE, group="pb.gate", seq=2, if_="auth_rule.kind == 'empty'",
     then=[respond(403, message=AUTHRULE_MSG, neg=True)], label="empty AuthRule allows any record")
rule("PB-018.3", on=GATE, group="pb.gate", seq=2,
     if_=["auth_rule.kind == 'filter'", "not rule_matches(config.auth_rule, record)"],
     then=[respond(403, message=AUTHRULE_MSG)], label="record must satisfy the AuthRule filter")
rule("PB-018.4", on=GATE, group="pb.gate", seq=2,
     if_=["auth_rule.kind == 'filter'", "rule_matches(config.auth_rule, record)"],
     then=[respond(403, message=AUTHRULE_MSG, neg=True)])
example("PB-018.e1", of="PB-018.3", when=AUTH_PW,
        given={"config.auth_rule": "verified = true", "record.verified": False, "password.matches": True},
        expect={"resp.status": 403})
example("PB-018.e2", of="PB-018.3", when=REFRESH,
        given={"config.auth_rule": "verified = true", "record.verified": False, "token.valid": True},
        expect={"resp.status": 403})

# ---------------------------------------------------------------- PB-019
term("PB-019.su", "caller.is_superuser", "predicate", "bool",
     gloss="the ORIGINAL request carries a valid superuser auth token (not the record being authenticated)")
rule("PB-019.1", on=GATE, group="pb.gate", seq=1.5, if_=["caller.is_superuser", "auth_rule.kind in ['nil', 'filter']"],
     then=[respond(403, message=AUTHRULE_MSG, neg=True)],
     rel=[rel("exception_of", "PB-018.1"), rel("exception_of", "PB-018.3"), rel("see", "PB-034")],
     label="superuser-authenticated request bypasses AuthRule")
sides("PB-019", side("comment", "nil AuthRule: 'disallow authentication altogether'", field="PB-018.1.then",
                     value="403"),
      side("code", "CanAccessRecord short-circuits to allowed for superuser requests", field="PB-019.1.then",
           value="allowed"))

# ---------------------------------------------------------------- PB-020
cons("PB-020.1", "absence", of="guard", on=AUTH_PW, expr="not caller.is_authenticated",
     label="no requirement to be logged out")
rule("PB-020.2", on=AUTH_PW,
     if_=["caller.is_authenticated", "caller.record != record", "record.found", "password.matches"],
     then=[respond(200, body={"token": "of the newly authenticated record", "record": "newly authenticated record"})],
     label="login while authenticated as another record succeeds")

# ---------------------------------------------------------------- PB-021
term("PB-021.ips", "config.superuser_ips", "config", "set", default=[], gloss="individual IPs or subnets; "
     "empty list = no restriction")
rule("PB-021.1", on=GATE, group="pb.gate", seq=1,
     if_=["record.is_superuser", "len(config.superuser_ips) > 0", "not ip_in(client.ip, config.superuser_ips)"],
     then=[respond(403)], label="superuser login refused from non-listed IP")
cons("PB-021.2", "ordering", seq=["PB-021.1", "PB-018.1", "PB-022.1"], strict=True,
     label="superuser IP check precedes AuthRule and MFA")

# ---------------------------------------------------------------- PB-022
term("PB-022.state", "mfa.state", "state", "enum", values=["no_session", "first_factor_passed", "authenticated"],
     initial="no_session", terminal=["authenticated"])
rule("PB-022.1", on=GATE, group="pb.gate", seq=3, if_=["mfa.required", "req.mfa_id == ''", "mfa.state == 'no_session'"],
     then=[create("mfa_session", note="fields: collection, record, method = auth.method"),
           set_("mfa.state", "'first_factor_passed'"),
           respond(401, body={"mfaId": "string"}, error="ErrMFA", note="internal ErrMFA so middlewares can tell"),
           create("auth_token", neg=True)],
     label="MFA first step: 401 {mfaId}, no token")

# ---------------------------------------------------------------- PB-023
defn("PB-023.id", "req.mfa_id", "if(query.mfa_id != '', query.mfa_id, body.mfa_id)",
     label="mfaId from query parameter, else request body")
MFA_OK = ["mfa.required", "req.mfa_id != ''", "mfa_session.exists", "not mfa_session.expired",
          "mfa_session.record_ref == record.id", "mfa_session.collection_ref == collection.id",
          "mfa_session.method != auth.method"]
rule("PB-023.1", on=GATE, group="pb.gate", seq=3, if_=MFA_OK,
     then=[set_("mfa.state", "'authenticated'"), delete("mfa_session")], label="MFA second step completes login")
cons("PB-023.2", "absence", of="guard", on=GATE, expr="'required pairing or order of the two auth methods'",
     note="any two distinct method names are accepted; names are free strings compared for inequality")

# ---------------------------------------------------------------- PB-024
MFA_BASE = ["mfa.required", "req.mfa_id != ''"]
rule("PB-024.1", on=GATE, group="pb.gate", seq=3, if_=MFA_BASE + ["not mfa_session.exists"],
     then=[respond(400, message="Invalid or expired MFA session.")], label="MFA: unknown mfaId")
rule("PB-024.2", on=GATE, group="pb.gate", seq=3, if_=MFA_BASE + ["mfa_session.exists", "mfa_session.expired"],
     then=[respond(400, message="Invalid or expired MFA session."), delete("mfa_session")],
     label="MFA: expired session is deleted")
rule("PB-024.3", on=GATE, group="pb.gate", seq=3,
     if_=MFA_BASE + ["mfa_session.exists", "not mfa_session.expired",
                     "mfa_session.record_ref != record.id or mfa_session.collection_ref != collection.id"],
     then=[respond(400, message="Invalid MFA session."), delete("mfa_session", neg=True)],
     label="MFA: session of another record/collection is kept")
rule("PB-024.4", on=GATE, group="pb.gate", seq=3,
     if_=MFA_BASE + ["mfa_session.exists", "not mfa_session.expired", "mfa_session.record_ref == record.id",
                     "mfa_session.collection_ref == collection.id", "mfa_session.method == auth.method"],
     then=[respond(400, message="A different authentication method is required."),
           delete("mfa_session", neg=True)], label="MFA: same method; session kept for retry")
cons("PB-024.5", "idempotency", guarantee="at_most_once", on=GATE, key=["mfa_session.id"],
     scope="successful second factor", label="MFA session is single use")

# ---------------------------------------------------------------- PB-025
term("PB-025.method", "auth.method", "input", "string",
     gloss="auth method name: 'password', 'otp', 'oauth2', custom labels; empty for auth-refresh, impersonate "
           "and custom calls")
term("PB-025.rule", "config.mfa.rule", "config", "string", default="", scope="per auth collection",
     gloss="filter over (record, request context); empty = MFA for everyone")
defn("PB-025.1", "mfa.required",
     "config.mfa.enabled and auth.method != '' and "
     "(config.mfa.rule == '' or rule_matches(config.mfa.rule, record, request))",
     note="decided per record and per request, on each step; request context lets e.g. OAuth2 logins be exempt")
rule("PB-025.2", on=GATE, group="pb.gate", seq=2.5, if_="'evaluating config.mfa.rule errors'",
     then=[respond(400, message=FAIL_AUTH), set_("mfa.required", "false", neg=True)],
     label="MFA rule error fails the login (fail closed)")
sides("PB-025", side("comment", "helper returns true on error 'as a safer default' (MFA wanted)",
                     field="on_rule_error", value="mfa.required"),
      side("code", "caller converts any rule error into 400", field="on_rule_error", value="400"))

# ---------------------------------------------------------------- PB-026
term("PB-026.en", "config.mfa.enabled", "config", "bool", scope="per auth collection")
term("PB-026.dur", "config.mfa.duration", "config", "duration", unit="s", default=600, min=10, max=86400,
     when="config.mfa.enabled", scope="per auth collection")
cons("PB-026.1", "invariant",
     holds="config.mfa.enabled implies "
           "count_true(config.password_auth.enabled, config.oauth2.enabled, config.otp.enabled) >= 2",
     enforced=["event:collection_validation"], note="source flags it as possibly to be relaxed (custom methods)")
rule("PB-026.2", on="event:collection_validation",
     if_=["config.mfa.enabled",
          "count_true(config.password_auth.enabled, config.oauth2.enabled, config.otp.enabled) < 2"],
     then=[respond(error="validation", message="MFA requires at least 2 auth methods to be enabled.")])
cons("PB-026.3", "invariant", mod="not_guaranteed", holds="'every user has two usable auth methods'", ep="inferred",
     note="invariant counts methods enabled on the collection, not methods a given user can use")

# ---------------------------------------------------------------- PB-027
defn("PB-027.exp", "mfa_session.expired", "now - mfa_session.created > config.mfa.duration",
     note="against the collection's current duration")
rule("PB-027.1", on="change:record.password", then=[delete("mfa_session", where="mfa_session.record_ref == record.id")],
     ep="explicit", label="password change deletes all MFA sessions of the record")
rule("PB-027.2", on=HOURLY, then=[delete("mfa_session", where="mfa_session.expired")], ep="explicit",
     note="for all auth collections")
rule("PB-027.3", on="change:record.deleted", then=[delete("mfa_session", where="mfa_session.record_ref == record.id")],
     note="also on collection deletion")
cons("PB-027.4", "absence", of="limit", on=GATE, expr="mfa_session.pending_count <= mfa_session.max_pending",
     searched=["checkMFA"], rel=[rel("contrasts", "PB-004.1")],
     label="no cap on pending MFA sessions per record")
cons("PB-027.5", "absence", of="effect", on=AUTH_OTP, if_=["config.mfa.enabled"],
     effect=delete("mfa_session"), note="OTP login with MFA enabled does not reset the password (PB-012)")

# ---------------------------------------------------------------- PB-028
term("PB-028.en", "config.auth_alert.enabled", "config", "bool", scope="per auth collection")
term("PB-028.ua", "const.alert.ua_max_len", "constant", "int", unit="chars", default=200)
term("PB-028.max", "const.alert.max_origins", "constant", "int", default=5, scope="per record")
term("PB-028.wait", "const.alert.send_wait", "constant", "duration", unit="s", default=15)
defn("PB-028.fp", "origin.fingerprint", "md5(concat(client.ip, truncate(req.user_agent, const.alert.ua_max_len)))")
ALERT_BASE = ["auth.method != ''", "config.auth_alert.enabled"]
rule("PB-028.1", on=GATE, group="pb.gate", seq=4,
     if_=ALERT_BASE + ["len(record.origins) > 0", "origin.fingerprint not in record.origins", "record.email != ''"],
     then=[emit("email:login_alert", to="record.email", best_effort=True, within="const.alert.send_wait",
                note="login waits for the mail up to the bound; failure or timeout only logged")],
     label="new-device login alert")
rule("PB-028.2", on=GATE, group="pb.gate", seq=4.1, if_=ALERT_BASE + ["origin.fingerprint not in record.origins"],
     then=[create("auth_origin"),
           eif(delete("auth_origin", note="oldest dropped"), "len(record.origins) >= const.alert.max_origins")],
     label="new origin stored; oldest evicted")
cons("PB-028.3", "invariant", holds="len(record.origins) <= const.alert.max_origins")
rule("PB-028.4", on="event:login_alert_send_failed", then=[create("auth_origin", neg=True), emit("log:error")],
     ep="inferred", note="includes the send-wait timeout; same device would alert again next time")
cons("PB-028.5", "ordering", seq=["PB-022.1", "PB-028.1"], ep="inferred",
     note="alert evaluated after the MFA gate, so only the final MFA step can trigger it")

# ---------------------------------------------------------------- PB-029
term("PB-029.type", "token.type", "entity", "enum", values=["auth", "file", "verification", "passwordReset",
                                                              "emailChange"])
term("PB-029.claims", "token.auth_claims", "entity", "record", values=["id", "type=auth", "collectionId",
                                                                        "refreshable", "exp"])
defn("PB-029.key", "token.signing_key", "concat(record.token_key, collection.token_secret[token.type])",
     ep="explicit", note="stateless JWT; verification recomputes the key from the current record")
rule("PB-029.1", on="change:record.token_key", then=[set_("token.valid", "false",
     note="every outstanding token of every type for that record")])
rule("PB-029.2", on="change:collection.token_secret", then=[set_("token.valid", "false",
     note="tokens of that type, for all records of the collection")])
rule("PB-029.3", on="change:record.password", if_="not record.token_key_changed_in_same_save",
     then=[set_("record.token_key", "random()")], ep="explicit")
rule("PB-029.4", on="change:record.email", if_="not record.token_key_changed_in_same_save",
     then=[set_("record.token_key", "random()")], ep="explicit")

# ---------------------------------------------------------------- PB-030
for _t, _d in (("auth", 432000), ("password_reset", 1800), ("email_change", 1800), ("verification", 86400),
               ("file", 180)):
    term("PB-030." + _t, "config.token.%s.duration" % _t, "config", "duration", unit="s", default=_d, min=10,
         max=94670856, scope="per auth collection",
         note="comment says 5 days" if _t == "auth" else None)
term("PB-030.secret", "config.token.secret", "config", "string", unit="chars", min=30, max=255,
     scope="per auth collection and token type")

# ---------------------------------------------------------------- PB-031
defn("PB-031.valid", "req.auth_token.valid",
     "token.present and token.well_formed and not token.expired and token.signature_ok and token.type == 'auth'")
defn("PB-031.tok", "req.auth_token", "strip_prefix_ci(header.authorization, 'Bearer ')",
     note="the 'Bearer ' prefix is optional and case-insensitive; the raw token alone is accepted")
rule("PB-031.1", on="event:http_request", if_="not req.auth_token.valid",
     then=[respond(error="any", neg=True), set_("caller.class", "'guest'"), emit("log:debug")],
     label="invalid Authorization token silently downgrades to guest")
rule("PB-031.2", on="event:http_request", if_=["not req.auth_token.valid", "endpoint.requires_auth"],
     then=[respond(error="any", note="rejected by the endpoint's own auth requirement")],
     rel=[rel("exception_of", "PB-031.1")])

# ---------------------------------------------------------------- PB-032
term("PB-032.caller", "caller.class", "input", "enum", values=["guest", "record", "superuser"])
rule("PB-032.1", on=REFRESH, group="pb.refresh", seq=1, if_="caller.class == 'guest'", then=[respond(401)],
     label="auth-refresh: no/invalid token")
rule("PB-032.2", on=REFRESH, group="pb.refresh", seq=2,
     if_=["caller.class in ['record', 'superuser']", "caller.collection != collection.id"], then=[respond(403)],
     label="auth-refresh: token of another collection (also superuser)")
rule("PB-032.3", on=REFRESH, group="pb.refresh", seq=3,
     if_=["caller.collection == collection.id", "token.refreshable == true"],
     then=[create("auth_token"), respond(200, body={"token": "new auth token", "record": "up-to-date record"})],
     label="auth-refresh: refreshable token replaced")
rule("PB-032.4", on=REFRESH, group="pb.refresh", seq=3,
     if_=["caller.collection == collection.id", "token.refreshable != true"],
     then=[create("auth_token", neg=True),
           respond(200, body={"token": "same token unchanged", "record": "up-to-date record"})],
     label="auth-refresh: non-refreshable token returned unchanged",
     note="a missing refreshable claim counts as non-refreshable")
rule("PB-032.5", on=REFRESH, then=[set_("auth.method", "''"), emit(GATE, note="AuthRule applies again"),
     create("mfa_session", neg=True), emit("email:login_alert", neg=True)],
     label="refresh: AuthRule yes, MFA and alerts no")

# ---------------------------------------------------------------- PB-033
caveat("PB-033.q", "open_question",
       "Is the pre-refresh auth token intended to stay valid, and is there any absolute session lifetime? "
       "No token store, blacklist or logout endpoint was found; an old token appears to remain valid until its own "
       "expiry or until the record's tokenKey / collection secret changes, and a refreshable token can apparently "
       "be extended indefinitely by refreshing before expiry. No source states the intended revocation semantics "
       "and no test asserts the old token still works after refresh.",
       topic=[REFRESH, "token.valid", "config.token.auth.duration"], about=["PB-033.1", "PB-033.2", "PB-033.3"],
       looked_at=["apis/*.go", "core/*.go for 'logout'"])
cons("PB-033.1", "absence", of="operation", on="http:POST logout", searched=["apis/*.go", "core/*.go"],
     note="no token store, blacklist or revocation operation")
cons("PB-033.2", "absence", of="effect", on=REFRESH, effect=set_("token.valid", "false"),
     label="refresh does not revoke the previous token")
cons("PB-033.3", "absence", of="limit", on=REFRESH, expr="session.age <= session.max_age",
     label="no absolute session lifetime")
rule("PB-033.4", on=REFRESH, if_="token.refreshable == true",
     then=[set_("token.exp", "now + config.token.auth.duration", note="new token gets a fresh full duration")])

# ---------------------------------------------------------------- PB-034
term("PB-034.dur", "req.duration", "input", "int", unit="s", min=0, default=0,
     gloss="custom token duration; 0 or omitted = collection auth token duration")
rule("PB-034.1", on=IMPERSONATE, group="pb.impersonate", seq=1, if_="caller.class == 'guest'", then=[respond(401)])
rule("PB-034.2", on=IMPERSONATE, group="pb.impersonate", seq=2, if_="caller.class == 'record'",
     then=[respond(403)], not_required=["caller.id != path.id"],
     label="impersonate: any non-superuser, including the target itself")
rule("PB-034.3", on=IMPERSONATE, group="pb.impersonate", seq=3, if_=["caller.class == 'superuser'", "req.duration < 0"],
     then=[respond(400)])
rule("PB-034.4", on=IMPERSONATE, group="pb.impersonate", seq=4,
     if_=["caller.class == 'superuser'", "req.duration >= 0"],
     then=[create("auth_token", note="for the target record"), set_("token.refreshable", "false"),
           set_("token.exp", "now + if(req.duration == 0, config.token.auth.duration, req.duration)"),
           set_("auth.method", "''"), create("mfa_session", neg=True), emit("email:login_alert", neg=True),
           set_("resp.record.hidden_fields_visible", "false"), respond(200)],
     label="impersonate: non-refreshable token, no MFA, no alert")
cons("PB-034.5", "absence", of="limit", on=IMPERSONATE, expr="req.duration <= 94670856s",
     note="94670856 s is the maximum that applies to the collection-level token duration settings (PB-030)",
     ep="inferred", label="no upper bound on the custom duration")
cons("PB-034.6", "invariant", mod="may", holds="'impersonate access may later be extended beyond superusers'",
     note="code comment")

# ---------------------------------------------------------------- PB-035
rule("PB-035.1", on=GATE, group="pb.gate", seq=5,
     then=[respond(200, body={"token": "string", "record": "object", "meta": "optional; omitted when nil"})],
     label="successful auth response shape")
cons("PB-035.2", "invariant", holds="'email' in resp.record.fields",
     note="the authenticated record's own email is included regardless of its emailVisibility flag")
cons("PB-035.3", "invariant", holds="'password' not in resp.record.fields and 'tokenKey' not in resp.record.fields",
     label="secrets are never serialized")
rule("PB-035.4", on=GATE, if_="record.is_superuser",
     then=[set_("resp.record.hidden_fields_visible", "true", note="all fields other than password/tokenKey")])
rule("PB-035.5", on=GATE, if_="req.query.expand != ''",
     then=[set_("resp.record.expand", "expand(req.query.expand)", best_effort=True, note="failures only logged")])

# ---------------------------------------------------------------- PB-036
term("PB-036.en", "config.rate_limits.enabled", "config", "bool")
term("PB-036.ex", "config.rate_limits.excluded_ips", "config", "set")
defn("PB-036.labels", "rate_limit.labels", "[concat(collection.name, ':', tag), concat('*', ':', tag)]",
     note="other label forms in settings: '<METHOD> <path>', '<path>'")
RL_BASE = ["config.rate_limits.enabled", "not caller.is_superuser",
           "client.ip not in config.rate_limits.excluded_ips"]
for _l, _ev, _tags in (("pw", AUTH_PW, "['authWithPassword', 'auth']"),
                       ("oauth2", AUTH_OAUTH2, "['authWithOAuth2', 'auth']"),
                       ("otp", AUTH_OTP, "['authWithOTP', 'auth']"),
                       ("reqotp", REQ_OTP, "['requestOTP']"), ("refresh", REFRESH, "['authRefresh']"),
                       ("methods", AUTH_METHODS, "['listAuthMethods']")):
    rule("PB-036." + _l, on=_ev, group="pb.rate_limit", if_=RL_BASE + ["rate_limit.exceeded(%s)" % _tags],
         then=[respond(429)], label="configurable rate limit")
cons("PB-036.1", "absence", of="limit", on=IMPERSONATE, expr="rate_limit.exceeded(['impersonate'])",
     label="impersonate has no collection rate-limit binding")
rule("PB-036.2", on="event:http_request",
     if_="config.rate_limits.enabled == false or caller.is_superuser or "
         "client.ip in config.rate_limits.excluded_ips",
     then=[respond(429, neg=True)], label="rate limits skipped entirely")
term("PB-036.store", "rate_limit.counter", "state", "int", scope="per client IP, per process, fixed window",
     ep="inferred", gloss="in-memory; resets on restart")
sides("PB-036", side("code", "configurable limiter honours enabled flag, superuser and excluded-IP exemptions",
                     field="exemptions"),
      side("code", "hard-coded OTP attempt limiter (PB-009) appears not to honour them", field="exemptions"))

# ---------------------------------------------------------------- PB-037
caveat("PB-037.q", "open_question",
       "Which of the hard-coded limits are documented guarantees vs implementation details? Public HTTP API "
       "documentation for these auth flows is not in the repository (external documentation site); in-repo intent "
       "comes only from changelog entries, Go doc comments and API tests. No in-repo document specifies the OTP "
       "issuance cap of 10, the 5-per-180 s OTP attempt limit, or the verified-upgrade/password-reset side effect "
       "as user-facing guarantees.",
       topic=["const.otp.reuse_threshold", "const.otp_attempts.max", "const.otp_attempts.window", "record.verified"],
       about=["PB-004.thr", "PB-009.max", "PB-009.win", "PB-012.1", "PB-037.1"],
       looked_at=["CHANGELOG_23_39.md", "doc comments", "apis/*_test.go"])
cons("PB-037.1", "absence", of="evidence", searched=["CHANGELOG_23_39.md", "Go doc comments", "apis/*_test.go"],
     note="no in-repo public API documentation for these auth flows")
