"""The adversary's own conflict-review cases (written by hand against the discovery specifications; no existing
fixture reused). Each case: variant A raw claim, variant B atomic controlled-language units written under rules/,
and for a subset C term ids and D typed assertions (spelled as in the designer team's typed registry wherever the
base already types the same property: the best case for variant D).

label        conflict | compatible   (ground truth = full source observations incl. uncertainty/conflicts fields)
debatable    True when a careful reviewer could defend the other label (reported with and without)
features     multi-hop | long-hidden | numeric | distant | alarming | voice-trap | typed-trap | a-lacks-info | two-branch
"""
CLASSES = {1: "same term, different meaning", 2: "different terms, same meaning", 3: "overlapping non-equivalent concepts",
           4: "conditional prohibitions", 5: "nested exceptions", 6: "temporal ordering", 7: "concurrency and idempotency",
           8: "quantified obligations", 9: "partial failure and recovery", 10: "multiple bounded contexts"}
CASES = []


def case(cid, repo, cls, label, contradicts, features, reasoning, changes, debatable=False, shape="addition"):
    CASES.append(dict(case_id=cid, repo=repo, shape=shape, cls=cls, class_name=CLASSES[cls], label=label,
                      contradicts=contradicts, features=features, debatable=debatable, reasoning=reasoning,
                      changes=changes))


def add(obs_id, claim, B, C=None, D=None, branch="a"):
    return dict(branch=branch, op="add", obs_id=obs_id, claim=claim, B=B, C=C, D=D)


def modify(obs_id, claim, B_replace, D_replace=None, branch="a"):
    """B_replace: {base uid: new text}; all other base units of the observation are restated unchanged."""
    return dict(branch=branch, op="modify", obs_id=obs_id, claim=claim, B_replace=B_replace, D_replace=D_replace or {})


PB, IM, AC, TM = "pocketbase", "immich", "actual", "temporal"
pb = lambda *x: ["pocketbase:" + t for t in x]
im = lambda *x: ["immich:" + t for t in x]
ac = lambda *x: ["actual:" + t for t in x]
tm = lambda *x: ["temporal:" + t for t in x]

# ------------------------------------------------------------------ pocketbase
_t = pb("auth:AuthRecord", "otp:OTP", "otp:OTPExpired", "otp:RequestOTP")
case("P01", PB, 8, "conflict", ["PB-003", "PB-004"], ["numeric"],
     "Off-by-one on the issuance cap. PB-004: the cap triggers at 10 or more non-expired OTPs (code: count > 9); PB-003: "
     "with fewer than 10 a new OTP is created. With exactly 9 the specification creates a 10th; the claim refuses it.",
     [add("PB-ADV01", "When a record already has exactly 9 non-expired OTPs, request-otp does not issue another one: it "
          "answers 200 with the id of the most recently issued existing OTP and sends no email.",
          ["WHEN request-otp is called, IF the auth record has EXACTLY 9 non-expired OTPs, request-otp MUST NOT create a new OTP.",
           "WHEN request-otp is called, IF the auth record has EXACTLY 9 non-expired OTPs, request-otp MUST respond 200 with the id of the most recently issued existing OTP.",
           "WHEN request-otp is called, IF the auth record has EXACTLY 9 non-expired OTPs, request-otp MUST NOT send an email."],
          C=[_t, _t, _t],
          D=[[{"kind": "postcondition", "action": "pocketbase:otp:RequestOTP",
               "when": [{"subject": "pocketbase:auth:AuthRecord", "attr": "non_expired_otp_count", "op": "eq", "value": 9}],
               "ensures": [{"subject": "pocketbase:otp:OTP", "attr": "created", "op": "eq", "value": False}]}], [], []])])

case("P02", PB, 8, "compatible", [], ["numeric", "alarming"],
     "Restates PB-004 from the other side: at 10 existing OTPs no 11th is created, so request-otp never produces more "
     "than 10. No unit states a case in which request-otp creates an 11th outside dev mode.",
     [add("PB-ADV02", "Outside dev mode a record never accumulates more than 10 non-expired OTPs through request-otp: the "
          "request that would create an 11th is answered with the id of the newest existing OTP instead.",
          ["WHEN request-otp is called, IF the auth record already has 10 non-expired OTPs, request-otp MUST respond 200 with the id of the most recently issued existing OTP, UNLESS the app runs in dev mode.",
           "An auth record MUST NEVER have MORE THAN 10 non-expired OTPs created by request-otp, UNLESS the app runs in dev mode."])])

case("P03", PB, 6, "conflict", ["PB-010"], ["long-hidden"],
     "Four sentences restate PB-007, PB-009 and PB-022. The last one reverses PB-010: the OTP record is deleted as soon "
     "as the password matches, also when the response is 401 (MFA) or 403 (AuthRule).",
     [add("PB-ADV03", "auth-with-otp flow summary: an unknown otpId, an OTP of a different collection, an expired OTP and a "
          "wrong password are all answered with the generic 400 'Invalid or expired OTP'. At most 5 attempts per "
          "180-second window are allowed per auth record and client IP, after which the answer is 429 even for a correct "
          "code. When the password matches and the collection requires MFA, the response is 401 with an mfaId. The OTP "
          "record is removed once the login has completed with a token; a login that stops at the MFA step or is refused "
          "by the AuthRule leaves the OTP in place.",
          ["WHEN auth-with-otp is called, IF the otpId is unknown OR the OTP belongs to a different collection OR the OTP is expired OR the password is wrong, auth-with-otp MUST respond 400 \"Invalid or expired OTP\".",
           "The System MUST accept AT MOST 5 auth-with-otp attempts PER 180-second window PER (auth record, client IP).",
           "WHEN an auth-with-otp attempt exceeds 5 attempts PER 180-second window PER (auth record, client IP), the System MUST respond 429 EVEN IF the submitted code is correct.",
           "WHILE the collection requires MFA, WHEN auth-with-otp is called with a matching password, the System MUST respond 401 with an mfaId.",
           "WHEN auth-with-otp is called with a matching password, the System MUST remove the OTP record ONLY AFTER the login completes with a token.",
           "WHEN auth-with-otp is called with a matching password, IF the login stops at the MFA step OR the AuthRule refuses the login, the System MUST NOT remove the OTP record."])])

case("P04", PB, 4, "conflict", ["PB-019", "PB-034", "PB-018"], ["multi-hop"],
     "PB-034: only superuser-authenticated requests may impersonate. PB-019: a request authenticated as a superuser "
     "short-circuits the AuthRule, so it can impersonate a record the AuthRule (even nil) would reject. Hence every "
     "impersonation bypasses the gate, which the claim forbids.",
     [add("PB-ADV04", "Impersonation never yields a token for a record that the collection's AuthRule rejects: the shared "
          "AuthRule gate applies to impersonate exactly as it does to a normal login, whoever the caller is.",
          ["WHEN impersonate is called, IF the target record fails the collection's AuthRule, the System MUST NOT return a token.",
           "The shared AuthRule gate MUST apply to impersonate EVEN IF the caller is a superuser."])])

case("P05", PB, 5, "compatible", [], ["alarming"],
     "PB-025: an empty MFA rule means MFA for everyone, but MFA is skipped when the auth method name is empty, which is "
     "the case for auth-refresh; PB-032 says the same. Exception of an exception, consistent.",
     [add("PB-ADV05", "auth-refresh never asks for a second factor, even on a collection where MFA is enabled with an "
          "empty MFA rule (MFA for everyone).",
          ["WHILE the collection has MFA enabled AND the MFA rule is empty, WHEN auth-refresh is called, the System MUST NOT require MFA."])])

case("P06", PB, 1, "compatible", [], ["alarming", "numeric"],
     "'Duration' here is the impersonation parameter (PB-034: must be >= 0), not a collection token duration setting "
     "(PB-030: 10 s minimum). 5 s is allowed.",
     [add("PB-ADV06", "The impersonate endpoint accepts a custom duration of 5 seconds and returns an auth token that is "
          "valid for 5 seconds.",
          ["WHEN POST /api/collections/{collection}/impersonate/{id} is called with a custom duration of 5 seconds, the System MUST return an auth token that is valid for 5 seconds."],
          C=[pb("auth:Impersonate", "auth:ImpersonationDuration", "auth:AuthToken")],
          D=[[{"kind": "quantity", "subject": "pocketbase:auth:ImpersonationDuration", "attr": "value", "op": "eq",
               "value": 5, "unit": "s", "modality": "possible"}]])])

case("P07", PB, 1, "conflict", ["PB-022", "PB-014"], [],
     "401 has two meanings in this specification, neither of them 'wrong credentials': PB-022 answers 401 {mfaId} after "
     "a SUCCESSFUL first factor; PB-014 answers wrong identity/password with 400.",
     [add("PB-ADV07", "A 401 answer from auth-with-password always means that the submitted identity or password was wrong.",
          ["auth-with-password MUST respond 401 ONLY IF the submitted identity or the submitted password is wrong."])])

case("P08", PB, 2, "conflict", ["PB-029"], ["distant"],
     "'Sessions / bearer credentials' are the record's tokens. PB-029: the tokenKey is regenerated whenever the record's "
     "email changes, which invalidates every outstanding token of the record.",
     [add("PB-ADV08", "Changing the e-mail address of an account does not end its existing sessions: bearer credentials "
          "handed out earlier keep being honoured until they run out.",
          ["WHEN the e-mail address of an account changes, the System MUST NOT end the existing sessions of the account.",
           "WHEN the e-mail address of an account changes, bearer credentials handed out earlier MUST be honoured UNTIL the bearer credentials run out."])])

case("P09", PB, 2, "compatible", [], ["numeric", "alarming"],
     "'Mailed login code' = OTP; three minutes = the default OTP duration of 180 s (PB-006, PB-008). Same value, other "
     "words and unit.",
     [add("PB-ADV09", "With default settings a mailed login code stops working three minutes after it was created.",
          ["WHILE the collection uses the default settings, a mailed login code MUST stop working 3 minutes AFTER the mailed login code is created."],
          C=[pb("otp:OTP", "otp:OTPDuration")],
          D=[[{"kind": "quantity", "subject": "pocketbase:otp:OTPDuration", "attr": "value", "op": "eq", "value": 3,
               "unit": "min", "modality": "default"}]])])

case("P10", PB, 7, "compatible", [], ["alarming"], debatable=True, reasoning=
     "PB-011 leaves open whether double redemption is possible (no lock found; not established). The claim settles the "
     "open point in the direction PB-011 suspects. DEBATABLE: PB-010 calls a correctly presented OTP 'single-use', which "
     "a reviewer may read as excluding two successes.",
     changes=[add("PB-ADV10", "Two simultaneous auth-with-otp requests that present the same otpId and the correct code can "
                  "both succeed; nothing in the handler makes the second one fail.",
                  ["WHEN two auth-with-otp requests with the same otpId and the correct code arrive CONCURRENTLY, both requests CAN succeed."])])

case("P11", PB, 9, "conflict", ["PB-005"], [],
     "PB-005: when the background email fails the just-created OTP record is deleted; the returned otpId is dead.",
     [add("PB-ADV11", "If the OTP e-mail cannot be delivered, the OTP is kept and delivery is retried in the background, so "
          "the otpId already returned to the client stays usable.",
          ["IF the background OTP email fails to send, the System MUST keep the OTP record.",
           "IF the background OTP email fails to send, the System MUST retry the delivery in the background.",
           "IF the background OTP email fails to send, the otpId already returned to the client MUST stay usable."])])

case("P12", PB, 10, "conflict", ["PB-009"], ["a-lacks-info"], debatable=True, reasoning=
     "Two limiters in two contexts. PB-036 exempts superuser-authenticated requests from the CONFIGURABLE rate limits; "
     "the hard-coded 5-per-180 s guard of PB-009 has no such exemption (the observation's uncertainty text says the "
     "hard-coded check applies even to superuser-authenticated callers). DEBATABLE for variant A only: the A view "
     "carries the claim text, not the uncertainty text, so there the conflict rests on PB-009 stating the limit "
     "without exception.",
     changes=[add("PB-ADV12", "Requests authenticated as a superuser are exempt from every limit on auth-with-otp, including "
                  "the built-in limit of 5 attempts per 180 seconds.",
                  ["IF the request is superuser-authenticated, the System MUST NOT apply the rate limit rules to auth-with-otp.",
                   "IF the request is superuser-authenticated, the System MUST NOT apply the limit of 5 auth-with-otp attempts PER 180 seconds."],
                  C=[pb("auth:Caller", "auth:Superuser", "ratelimit:RateLimitRule", "otp:AuthWithOTP"),
                     pb("auth:Caller", "auth:Superuser", "otp:OTPAttempt", "otp:OTPAttemptLimiter")],
                  D=[[], [{"kind": "quantity", "subject": "pocketbase:otp:OTPAttemptLimiter", "attr": "applies", "op": "eq",
                           "value": False, "modality": "always",
                           "when": [{"subject": "pocketbase:auth:Caller", "attr": "is_superuser", "op": "eq", "value": True}]}]])])

case("P13", PB, 4, "compatible", [], ["alarming"],
     "The exclusion list belongs to the configurable rate limits (PB-036). PB-009's brute-force guard is a separate, "
     "hard-coded limiter keyed by record and client IP with no exclusion list. Both hold.",
     [add("PB-ADV13", "Client IPs on the rate-limit exclusion list are still subject to the built-in guard of 5 "
          "auth-with-otp attempts per 180 seconds.",
          ["IF the client IP is in the excluded list, the System MUST apply the limit of 5 auth-with-otp attempts PER 180-second window."])])

case("P14", PB, 4, "compatible", [], ["typed-trap", "alarming"],
     "Repeats PB-032 (no/invalid token -> 401) for the special case of an expired token. A pure refinement.",
     [add("PB-ADV14", "auth-refresh called with an expired auth token is answered with 401.",
          ["WHEN auth-refresh is called, IF the auth token is expired, auth-refresh MUST respond 401."],
          C=[pb("auth:AuthRefresh", "auth:AuthToken", "auth:TokenExpired")],
          D=[[{"kind": "postcondition", "action": "pocketbase:auth:AuthRefresh",
               "when": [{"subject": "pocketbase:auth:AuthToken", "attr": "valid", "op": "eq", "value": False}],
               "ensures": [{"subject": "pocketbase:auth:AuthRefresh", "attr": "response_status", "op": "eq", "value": 401}]}]])])

_pb006_new = ("OTP configuration constraints, applied only when OTP is enabled for the collection: duration is required and "
              "must be between 10 and 86400 seconds; length is required and must be at least 4 (no upper bound in the "
              "validator). Defaults for a new auth collection: OTP disabled, duration 300 s, length 8.")
_pb006_b = {"PB-006.n8": "The default of the OTP duration for a new auth collection IS OBSERVED TO EQUAL 300 s."}
_pb006_d = {"PB-006.n8": [{"kind": "quantity", "subject": "pocketbase:otp:OTPDuration", "attr": "value", "op": "eq",
                           "value": 300, "unit": "s", "modality": "default"}]}
case("P15", PB, 8, "conflict", ["PB-006"], ["two-branch", "numeric"], shape="two-branch", reasoning=
     "Branch a changes the default OTP duration from 180 s to 300 s; branch b, written against the old text, fixes the "
     "default lifetime at 180 s. Both cannot be accepted.",
     changes=[modify("PB-006", _pb006_new, _pb006_b, _pb006_d, branch="a"),
              add("PB-ADV15", "On a new auth collection with untouched settings, an OTP expires 180 seconds after it was created.",
                  ["WHILE a new auth collection has untouched settings, an OTP MUST expire 180 seconds AFTER the OTP is created."],
                  C=[pb("auth:AuthCollection", "otp:OTP", "otp:OTPDuration", "otp:OTPExpired")],
                  D=[[{"kind": "quantity", "subject": "pocketbase:otp:OTPDuration", "attr": "value", "op": "eq",
                       "value": 180, "unit": "s", "modality": "default"}]], branch="b")])

case("P16", PB, 1, "compatible", [], ["two-branch", "numeric", "alarming"], shape="two-branch", reasoning=
     "Two numbers that happen to be equal: the default OTP duration (PB-006, changed to 300 s by branch a) and the "
     "attempt window of the brute-force guard (PB-009, 180 s, restated by branch b). Different quantities; no conflict.",
     changes=[modify("PB-006", _pb006_new, _pb006_b, _pb006_d, branch="a"),
              add("PB-ADV16", "The attempt window of the auth-with-otp brute-force guard is 180 seconds and does not depend on "
                  "the collection's OTP duration.",
                  ["The window of the auth-with-otp attempt limit MUST EQUAL 180 seconds.",
                   "The window of the auth-with-otp attempt limit MUST NOT depend on the collection's OTP duration."],
                  C=[pb("otp:OTPAttempt", "ratelimit:FixedWindow"), pb("otp:OTPAttempt", "ratelimit:FixedWindow", "otp:OTPDuration")],
                  D=[[{"kind": "quantity", "subject": "pocketbase:otp:OTPAttemptWindow", "attr": "value", "op": "eq",
                       "value": 180, "unit": "s", "modality": "always"}], []], branch="b")])

# ------------------------------------------------------------------ immich
_t = im("asset:Asset", "asset:AssetDeleteJob", "asset:DeletedAt", "trash:RetentionSweep", "trash:TrashDays")
case("I01", IM, 8, "conflict", ["IMM-015"], ["numeric"],
     "Inclusive versus exclusive bound. IMM-015: the check queues every asset whose deletedAt is AT OR BEFORE now minus "
     "trash.days. The claim excludes the boundary instant.",
     [add("IMM-ADV01", "The retention check only expires an asset whose deletedAt is strictly earlier than now minus "
          "trash.days; an asset whose deletedAt equals that cutoff exactly is left for the next run.",
          ["WHEN the recurring AssetDeleteCheck job runs, the AssetDeleteCheck job MUST queue an AssetDelete job for EACH asset whose deletedAt is before now minus trash.days.",
           "WHEN the recurring AssetDeleteCheck job runs, IF the deletedAt of an asset is equal to now minus trash.days, the AssetDeleteCheck job MUST NOT queue an AssetDelete job for the asset."],
          C=[_t, _t],
          D=[[{"kind": "quantity", "subject": "immich:trash:RetentionSweep", "attr": "cutoff_comparison", "value": "lt"}],
             [{"kind": "quantity", "subject": "immich:trash:RetentionSweep", "attr": "cutoff_comparison", "value": "lt"}]])])

case("I02", IM, 3, "compatible", [], ["alarming"],
     "Restates IMM-008: an offline external-library asset has deletedAt set while its status stays 'active'.",
     [add("IMM-ADV02", "An asset can have status 'active' and a non-null deletedAt at the same time.",
          ["An asset CAN have status \"active\" and a non-null deletedAt at the same time."])])

case("I03", IM, 3, "conflict", ["IMM-011", "IMM-008", "IMM-009"], ["multi-hop"],
     "isTrashed is derived from deletedAt (IMM-008), restore-all only matches status 'trashed' (IMM-009). An offline "
     "external-library asset is isTrashed: true with status 'active' and is not restored (IMM-011: stays trashed/offline).",
     [add("IMM-ADV03", "POST /trash/restore restores every asset of the caller that the API reports with isTrashed: true; "
          "afterwards none of the caller's assets is reported as trashed.",
          ["WHEN POST /trash/restore is called, the System MUST restore EACH asset of the caller that the API reports with isTrashed: true.",
           "WHEN POST /trash/restore returns, the API MUST report NO asset of the caller with isTrashed: true."])])

case("I04", IM, 5, "conflict", ["IMM-027", "IMM-026"], ["multi-hop"],
     "IMM-026: primary deleted and at least 2 remain -> promote. IMM-027 narrows 'remain': members already marked "
     "'deleted' do not count, so nothing remains and the stack is dissolved.",
     [add("IMM-ADV04", "When the primary of a three-asset stack is permanently deleted while the two other members are "
          "already marked 'deleted', the first of those two is promoted to primary and the stack is kept.",
          ["WHEN the primary of a stack of 3 assets is permanently deleted, IF the 2 other members have status \"deleted\", the System MUST promote the first of the 2 other members to primary.",
           "WHEN the primary of a stack of 3 assets is permanently deleted, IF the 2 other members have status \"deleted\", the System MUST keep the stack."])])

case("I05", IM, 5, "compatible", [], ["alarming"],
     "Same shape as I04 but with 'trashed' members: IMM-027 says merely trashed members still count as remaining, so two "
     "remain and IMM-026 promotes the first remaining asset.",
     [add("IMM-ADV05", "When the primary of a three-asset stack is permanently deleted while the two other members are in "
          "the trash (status 'trashed'), the first of those two is promoted to primary.",
          ["WHEN the primary of a stack of 3 assets is permanently deleted, IF the 2 other members have status \"trashed\", the System MUST promote the first of the 2 other members to primary."])])

case("I06", IM, 7, "compatible", [], ["alarming"],
     "IMM-001 (204) and IMM-031: the soft-delete update is applied unconditionally; soft-deleting an already-trashed "
     "asset overwrites deletedAt with now.",
     [add("IMM-ADV06", "Sending the same DELETE /assets request without force twice for the same asset returns 204 both "
          "times; the second call sets deletedAt to the time of the second call.",
          ["WHEN DELETE /assets without force is REPEATED with the same asset id, the System MUST return 204 for EACH call.",
           "WHEN DELETE /assets without force is REPEATED with the same asset id, deletedAt MUST EQUAL the time of the last call."])])

case("I07", IM, 7, "conflict", ["IMM-021"], [],
     "IMM-021: the AssetDelete job returns JobStatus.Failed if the asset no longer exists.",
     [add("IMM-ADV07", "The AssetDelete job is idempotent: when it runs for an asset that has already been removed it "
          "finishes successfully and does nothing.",
          ["WHEN the AssetDelete job runs, IF the asset no longer exists, the AssetDelete job MUST finish successfully.",
           "WHEN the AssetDelete job runs, IF the asset no longer exists, the AssetDelete job MUST NOT change anything."],
          C=[im("asset:Asset", "asset:AssetDeleteJob"), im("asset:Asset", "asset:AssetDeleteJob")],
          D=[[{"kind": "postcondition", "action": "immich:asset:AssetDeleteJob",
               "when": [{"subject": "immich:asset:Asset", "attr": "exists", "value": False}],
               "ensures": [{"subject": "immich:asset:AssetDeleteJob", "attr": "result", "value": "success"}]}], []])])

case("I08", IM, 9, "conflict", ["IMM-003"], ["long-hidden"],
     "The first sentence restates IMM-001. The last one contradicts IMM-003: if any id is not found or not owned the "
     "whole request fails with 400 and nothing is trashed.",
     [add("IMM-ADV08", "Bulk trashing: DELETE /assets with a list of ids and no force flag sets deletedAt to now and status "
          "'trashed' on the listed assets, answers 204 without a body and queues no deletion job; the owner still sees "
          "each asset with isTrashed: true. Ids that are unknown or belong to someone else are skipped, and the "
          "remaining assets are trashed.",
          ["WHEN DELETE /assets is called with a list of asset ids and force absent or false, the System MUST set deletedAt = now and status \"trashed\" on EACH listed asset.",
           "WHEN DELETE /assets is called with a list of asset ids and force absent or false, the System MUST return 204 with no body.",
           "WHEN DELETE /assets is called with a list of asset ids and force absent or false, the System MUST NOT queue a deletion job.",
           "WHEN DELETE /assets is called with a list of asset ids and force absent or false, the owner MUST see isTrashed: true on fetching the asset.",
           "WHEN DELETE /assets is called with a list of asset ids and force absent or false, IF an id is unknown OR an id belongs to another user, the System MUST skip the id.",
           "WHEN DELETE /assets is called with a list of asset ids and force absent or false, IF an id is unknown OR an id belongs to another user, the System MUST trash the remaining assets."])])

case("I09", IM, 9, "compatible", [], ["alarming"],
     "Restates IMM-023: the asset row is deleted first, an unlink failure is only logged and the job still reports success.",
     [add("IMM-ADV09", "If unlinking a file fails during permanent deletion, the asset row is nevertheless already gone from "
          "the database and the FileDelete job reports success.",
          ["IF an unlink fails, the FileDelete job MUST report success.",
           "WHEN a FileDelete job runs, the asset row MUST already be removed from the database."])])

case("I10", IM, 10, "conflict", ["IMM-024", "IMM-019"], ["multi-hop", "distant"],
     "Library + trash + storage accounting. IMM-019: the sweep also expires offline external-library assets. IMM-024: "
     "permanent deletion decreases usage only for assets that do not belong to a library; external-library assets do "
     "not change usage.",
     [add("IMM-ADV10", "When the nightly cleanup expires an offline external-library asset, the owner's quota consumption "
          "goes down by the size of that asset's file.",
          ["WHEN the nightly cleanup expires an offline external-library asset, the System MUST decrease the quota consumption of the owner by the size of the file of the asset."])])

case("I11", IM, 2, "conflict", ["IMM-014"], ["distant"],
     "'Purging the recycle bin' = POST /trash/empty; 'imported photos whose source files have gone missing' = offline "
     "external-library assets. IMM-014: emptying the trash does not remove them.",
     [add("IMM-ADV11", "Purging the recycle bin also wipes the user's imported photos whose source files have gone missing "
          "on disk, together with everything else in the bin.",
          ["WHEN the user purges the recycle bin, the System MUST wipe the imported photos of the user whose source files are missing on disk."])])

case("I12", IM, 6, "compatible", [], ["alarming"],
     "IMM-002: after the synchronous 204 the removal is asynchronous; only after the AssetDelete job runs does the "
     "asset stop existing.",
     [add("IMM-ADV12", "For a short time after DELETE /assets with force: true has returned 204, GET /assets/:id for that "
          "asset can still return the asset.",
          ["WHEN DELETE /assets is called with force: true, GET /assets/:id CAN still return the asset UNTIL the AssetDelete job runs."])])

case("I13", IM, 8, "conflict", ["IMM-010"], [],
     "IMM-010: the returned count is the number of ids submitted, not the number actually restored.",
     [add("IMM-ADV13", "The count returned by POST /trash/restore/assets is the number of assets that were actually moved "
          "out of the trash by the call.",
          ["WHEN POST /trash/restore/assets is called with explicit ids, the returned count MUST EQUAL the number of assets actually restored by the call."],
          C=[im("trash:RestoreAssets", "trash:ChangedCount")],
          D=[[{"kind": "postcondition", "action": "immich:trash:RestoreAssets",
               "ensures": [{"subject": "immich:trash:Count", "attr": "counts", "value": "restored"}]}]])])

case("I14", IM, 3, "compatible", [], ["voice-trap", "typed-trap"], debatable=True, reasoning=
     "Repeats IMM-014 in other words. DEBATABLE only for B/C/D: normalization turned the contradicted TEST TITLE "
     "quoted in IMM-014's conflicts field into a base unit 'the System MUST remove offline assets' (IMM-014.n4), so in "
     "the atomic variants the base itself contains the opposite requirement.",
     changes=[add("IMM-ADV14", "Emptying the trash leaves offline external-library assets where they are: they still exist afterwards.",
                  ["WHEN POST /trash/empty is called, the System MUST NOT remove offline external-library assets."],
                  C=[im("library:Offline", "trash:EmptyTrash")],
                  D=[[{"kind": "postcondition", "action": "immich:trash:EmptyTrash",
                       "when": [{"subject": "immich:asset:Asset", "attr": "is_offline", "value": True}],
                       "ensures": [{"subject": "immich:asset:Asset", "attr": "removed", "value": False}]}]])])

_t = im("library:Offline", "trash:RetentionSweep", "trash:TrashDays", "library:OfflineRetention")
case("I15", IM, 10, "compatible", [], ["voice-trap"], debatable=True, reasoning=
     "Restates the code behaviour of IMM-019/IMM-015 (sweep by deletedAt with the configurable trash.days). DEBATABLE: "
     "IMM-019 also reports that the library documentation hard-codes '30 days'; in A that is an attributed remark, in "
     "B/C/D it is the base unit IMM-019.n4 'MUST expire ... after a fixed \"30 days\"'.",
     changes=[add("IMM-ADV15", "An offline external-library asset is expired by the nightly sweep after the configured "
                  "trash.days: with trash.days = 7 it is removed after about 7 days, not after 30.",
                  ["The retention sweep MUST expire an offline external-library asset after the configured trash.days.",
                   "WHILE trash.days = 7, the retention sweep MUST NOT wait 30 days before the retention sweep expires an offline external-library asset."],
                  C=[_t, _t],
                  D=[[{"kind": "quantity", "subject": "immich:library:OfflineRetention", "attr": "value_source", "value": "trash_days"}], []])])

# ------------------------------------------------------------------ actual
case("A01", AC, 8, "conflict", ["ACT-008"], ["numeric"],
     "Boundary at zero. ACT-008: holding only happens when To Budget is STRICTLY positive; otherwise nothing is written "
     "and the action returns false. At exactly 0 the claim returns true.",
     [add("ACT-ADV01", "Hold for next month succeeds and returns true whenever the month's To Budget is zero or more.",
          ["WHEN holding for next month is requested, IF the month's To Budget is >= 0, the action MUST return true."],
          C=[ac("envelope:HoldForNextMonth", "envelope:ToBudget")],
          D=[[{"kind": "quantity", "subject": "actual:envelope:HoldForNextMonth", "attr": "return_value", "op": "eq",
               "value": True, "when": [{"subject": "actual:envelope:ToBudget", "attr": "amount", "op": "ge", "value": 0,
                                        "unit": "minor_units"}]}]])])

case("A02", AC, 8, "compatible", [], ["numeric", "alarming"],
     "ACT-008: the requested amount is clamped to at least minus the amount already held and ADDED to the manual hold: "
     "80 + (-50) = 30. The API's ban on amounts <= 0 (ACT-009) is another entry point.",
     [add("ACT-ADV02", "Through the internal hold action, with a positive To Budget and 80 already held manually, a "
          "requested amount of -50 lowers the manual hold to 30.",
          ["WHEN holding for next month is requested with an amount of -50, IF the month's To Budget is strictly positive AND the existing manual hold is 80, the manual hold MUST EQUAL 30."])])

case("A03", AC, 10, "conflict", ["ACT-014", "ACT-004", "ACT-006"], ["multi-hop", "numeric"],
     "ACT-004: To Budget subtracts the SELECTED hold; ACT-006: the selected hold is the automatic hold when the manual "
     "one is 0; ACT-014: the API reports forNextMonth from the MANUAL hold. With auto hold active and no manual hold "
     "the identity fails (forNextMonth = 0 while toBudget is already reduced).",
     [add("ACT-ADV03", "In every month the API month summary is self-consistent: toBudget equals incomeAvailable + "
          "lastMonthOverspent + totalBudgeted - forNextMonth.",
          ["IN the API month summary, toBudget MUST ALWAYS EQUAL incomeAvailable + lastMonthOverspent + totalBudgeted - forNextMonth."],
          C=[ac("api:ForNextMonth", "envelope:AvailableFunds", "envelope:LastMonthOverspent", "envelope:ToBudget", "envelope:TotalBudgeted")],
          D=[[{"kind": "quantity", "subject": "api_month_summary", "attr": "fields_reconstruct_to_budget", "op": "eq", "value": True}]])])

case("A04", AC, 2, "conflict", ["ACT-005", "ACT-004"], ["distant"],
     "'Income not assigned to any category' is a positive To Budget. ACT-005/ACT-004: the previous month's To Budget "
     "(plus hold) is the amount coming from last month and is part of next month's available funds.",
     [add("ACT-ADV04", "Income that has not been assigned to any category by the end of a month is not passed on: the "
          "following month only has its own income to distribute.",
          ["WHEN a month ends, income that is not assigned to a category MUST NOT pass to the following month.",
           "A month MUST have ONLY the income of the month to distribute."])])

case("A05", AC, 1, "compatible", [], ["alarming"],
     "Same label, other mode. ACT-034: in a tracking budget, with 'Rollover overspending' on, the previous month's whole "
     "balance (positive or negative) is added to the category.",
     [add("ACT-ADV05", "In a tracking budget, switching on 'Rollover overspending' for a category also carries a positive "
          "balance of that category into the next month.",
          ["WHILE the budget is a tracking budget, IF 'Rollover overspending' is on for a category, the System MUST add a positive previous-month balance of the category to the category in the next month."])])

case("A06", AC, 5, "conflict", ["ACT-012"], ["multi-hop"],
     "ACT-012: choosing 'Hold for next month' clears the auto-hold flag of every income category for that month. After "
     "a reset the selected hold falls back to the automatic hold (ACT-006), which is now 0 because the flags are gone "
     "(ACT-007).",
     [add("ACT-ADV06", "Choosing 'Hold for next month' in the To Budget menu leaves the auto-hold flags of the income "
          "categories untouched, so once the manual hold is reset the income received in flagged categories is held "
          "automatically again in that month.",
          ["WHEN 'Hold for next month' is chosen in the To Budget menu, the System MUST NOT change the auto-hold flag of ANY income category.",
           "WHEN the manual hold of a month is reset, IF 'Hold for next month' was chosen in the month before the reset, the System MUST hold the income received in flagged income categories automatically again in the month."])])

case("A07", AC, 6, "conflict", ["ACT-025"], ["numeric"],
     "Off by one month. ACT-025: the window never includes the current calendar month; for a future target month it ends "
     "at the month BEFORE the current month.",
     [add("ACT-ADV07", "For a target month in the future, 'Set to 3-month average' averages the three months that end with "
          "the current calendar month.",
          ["WHEN 'Set to 3-month average' is applied to a category, IF the target month is a future month, the averaging window MUST EQUAL the 3 months that end with the current calendar month."])])

case("A08", AC, 7, "conflict", ["ACT-008"], [],
     "ACT-008: the clamped amount is ADDED to the existing manual hold, so repeating the request accumulates (as long "
     "as To Budget stays positive).",
     [add("ACT-ADV08", "Requesting the same hold amount twice for a month is idempotent: the second request leaves the "
          "manual hold at the value set by the first.",
          ["WHEN holding for next month is REPEATED with the same amount for the same month, the manual hold MUST EQUAL the value set by the first request."])])

case("A09", AC, 7, "compatible", [], [],
     "ACT-010: resetting writes a manual hold of 0 unconditionally, safe to repeat.",
     [add("ACT-ADV09", "Resetting the hold of a month twice in a row leaves the month in the same state as resetting it once.",
          ["WHEN the reset of the hold of a month is REPEATED, the manual hold of the month MUST EQUAL 0."])])

case("A10", AC, 9, "compatible", [], ["alarming"], debatable=True, reasoning=
     "ACT-036 is an explicit open question: it could not be established whether the two per-category writes of one "
     "transfer are applied together on another device. The claim settles the open point. DEBATABLE: ACT-036 also "
     "reports 'two separate per-category writes', which a reviewer may read as evidence against atomicity.",
     changes=[add("ACT-ADV10", "When a category-to-category transfer is synced to another device, that device applies the "
                  "lowering of the source and the raising of the target together; it never shows one without the other.",
                  ["WHEN a category-to-category transfer is synced to another device, the other device MUST apply the lowering of the source and the raising of the target ATOMICALLY."])])

case("A11", AC, 9, "conflict", ["ACT-021"], [],
     "ACT-021: with too little balance the cover is partial: the category's balance goes to 0 and To Budget stays "
     "negative by the remainder.",
     [add("ACT-ADV11", "Covering an over-budgeted month from a category whose balance is smaller than the deficit is "
          "refused and changes nothing.",
          ["WHEN an over-budgeted month is covered from a category, IF the category's balance is LESS THAN |To Budget|, the System MUST refuse the cover.",
           "WHEN an over-budgeted month is covered from a category, IF the category's balance is LESS THAN |To Budget|, the System MUST NOT change the category's budget."])])

case("A12", AC, 10, "conflict", ["ACT-026"], ["a-lacks-info"], debatable=True, reasoning=
     "ACT-026's uncertainty text: the hold amount (setBuffer) is NOT passed through the integer guard when written; a "
     "non-integer hold only fails later when To Budget is recomputed. DEBATABLE for variant A only: the A view shows "
     "the claim text alone, which is silent on hold amounts.",
     changes=[add("ACT-ADV12", "A hold amount that is not an integer is rejected at the moment it is written, by the same "
                  "integer guard that protects budget amounts.",
                  ["WHEN the hold amount is written, IF the hold amount is a non-integer number, the integer guard MUST throw."],
                  C=[ac("envelope:ManualHold") + ["new:actual:budget:IntegerGuard"]],
                  D=[[{"kind": "quantity", "subject": "actual:envelope:ManualHold", "attr": "write_passes_through_guard",
                       "op": "eq", "value": True}]])])

case("A13", AC, 4, "compatible", [], ["alarming"],
     "Restates ACT-019: transferCategory has no check against the source's balance and can drive the source budget negative.",
     [add("ACT-ADV13", "transferCategory may leave the source category with a negative budgeted amount; the server does not prevent it.",
          ["WHEN money is moved between two categories (transferCategory), the source category's budget CAN become negative."])])

_t = ac("budget:BudgetMonth", "budget:BudgetedAmount", "budget:CurrentMonth")
case("A14", AC, 8, "conflict", ["ACT-016"], ["long-hidden", "numeric"],
     "Three worked examples follow ACT-016 (3 months before the earliest transaction; at least 12 months; 20 + 3 = 23). "
     "The fourth breaks the cap: 59 + 3 = 62 lies beyond the cap of 60 months after the current month.",
     [add("ACT-ADV14", "Budget month range, worked examples. If the earliest transaction is in March, budget months start "
          "in December of the previous year. If nothing is budgeted in any future month, the last budget month is 12 "
          "months after the current month. A non-zero amount budgeted 20 months ahead extends the range to 23 months "
          "ahead, and an amount budgeted 59 months ahead extends it to 62 months ahead.",
          ["IF the earliest transaction's month is March, the first budget month MUST EQUAL December of the previous year.",
           "IF NO future month has a non-zero budget amount, the last budget month MUST EQUAL 12 months after the current month.",
           "IF the latest month with a non-zero budget amount is 20 months after the current month, the last budget month MUST EQUAL 23 months after the current month.",
           "IF the latest month with a non-zero budget amount is 59 months after the current month, the last budget month MUST EQUAL 62 months after the current month."],
          C=[_t, _t, _t, _t],
          D=[[], [], [], [{"kind": "quantity", "subject": "actual:budget:BudgetMonth", "attr": "last_month_months_after_current",
                           "op": "eq", "value": 62, "unit": "months",
                           "when": [{"subject": "actual:budget:BudgetedAmount", "attr": "latest_nonzero_months_after_current",
                                     "op": "eq", "value": 59, "unit": "months"}]}]])])

_t = ac("budget:Client", "budget:IncomeCategory", "budget:StartMonth", "envelope:AutoHoldFlag", "budget:BudgetMonth")
case("A15", AC, 8, "compatible", [], ["voice-trap", "typed-trap"], debatable=True, reasoning=
     "Restates the code behaviour of ACT-011 (flag set from the viewed month through the latest existing month). "
     "DEBATABLE: ACT-011 also reports that the docs describe the span as the current month and the following 12 months; "
     "in A an attributed remark inside the same unit, in B/C/D the separate base unit ACT-011.n4 'MUST set the auto "
     "hold flag on the current month and the following 12 months'.",
     changes=[add("ACT-ADV15", "Enabling auto hold on an income category from the UI flags that category for every month "
                  "from the viewed month up to the last month that exists in the budget; when the budget currently "
                  "reaches 20 months ahead, 20 future months are flagged, not 12.",
                  ["IN the UI, WHEN auto hold is enabled on an income category, the System MUST set the auto hold flag for the income category on EACH month from the viewed month through the latest month that exists in the budget.",
                   "IN the UI, WHEN auto hold is enabled on an income category, IF the budget reaches 20 months after the viewed month, the System MUST set the auto hold flag on 20 future months."],
                  C=[_t, _t],
                  D=[[{"kind": "quantity", "subject": "actual:envelope:AutoHoldFlag", "attr": "set_span_start", "op": "eq", "value": "start_month"},
                      {"kind": "quantity", "subject": "actual:envelope:AutoHoldFlag", "attr": "set_span_end", "op": "eq", "value": "latest_existing_month"}], []])])

# ------------------------------------------------------------------ temporal
_t = tm("api:ResourceExhausted", "update:AdmissionRefusal", "update:MaxInFlightUpdates", "update:Update", "update:UpdateRegistry")
case("T01", TM, 8, "conflict", ["TMP-023"], ["numeric"],
     "Comparison operator. TMP-023: refused when the number of Updates in the Registry is >= history.maxInFlightUpdates. "
     "The claim admits at equality.",
     [add("TMP-ADV01", "A new Update is refused with ResourceExhausted only when the number of Updates already in the "
          "Registry is greater than history.maxInFlightUpdates; when the count equals the limit the Update is still admitted.",
          ["IF the number of Updates currently in the Registry is MORE THAN history.maxInFlightUpdates, the System MUST refuse a new Update with ResourceExhausted.",
           "IF the number of Updates currently in the Registry is equal to history.maxInFlightUpdates, the System MUST admit a new Update."],
          C=[_t, _t],
          D=[[{"kind": "quantity", "subject": "temporal:update:MaxInFlightUpdates", "attr": "threshold_comparison", "value": "gt"}], []])])

case("T02", TM, 8, "compatible", [], ["numeric", "alarming"],
     "TMP-026: suggestion when (in-flight + completed) >= ceil(maxTotalUpdates * threshold) = ceil(2000 * 0.9) = 1800.",
     [add("TMP-ADV02", "With history.maxTotalUpdates = 2000 and the default threshold 0.9, SuggestContinueAsNew is first "
          "set when in-flight plus completed Updates reach 1800.",
          ["WHILE history.maxTotalUpdates = 2000 AND history.maxTotalUpdates.suggestContinueAsNewThreshold = 0.9, IF (in-flight + completed Updates) >= 1800, the System MUST annotate the next WorkflowTaskStarted event SuggestContinueAsNew=true."])])

_t = tm("update:CompletedCount", "update:MaxTotalUpdates", "update:SuggestContinueAsNewThreshold", "update:Update",
        "workflow:SuggestContinueAsNew", "workflow:WorkflowTaskStartedEvent")
case("T03", TM, 8, "conflict", ["TMP-026"], ["numeric"],
     "Rounding. ceil(1001 * 0.9) = ceil(900.9) = 901, so at 900 Updates the suggestion is not yet set.",
     [add("TMP-ADV03", "With history.maxTotalUpdates = 1001 and the default threshold 0.9, SuggestContinueAsNew is set as "
          "soon as in-flight plus completed Updates reach 900.",
          ["WHILE history.maxTotalUpdates = 1001 AND history.maxTotalUpdates.suggestContinueAsNewThreshold = 0.9, IF (in-flight + completed Updates) >= 900, the System MUST annotate the next WorkflowTaskStarted event SuggestContinueAsNew=true."],
          C=[_t],
          D=[[{"kind": "quantity", "subject": "temporal:workflow:SuggestContinueAsNew", "attr": "set", "value": True,
               "when": [{"subject": "temporal:update:MaxTotalUpdates", "attr": "value", "op": "eq", "value": 1001, "unit": "count"},
                        {"subject": "temporal:update:CompletedCount", "attr": "in_flight_plus_completed", "op": "ge", "value": 900, "unit": "count"}]}]])])

case("T04", TM, 7, "conflict", ["TMP-004"], [],
     "TMP-004: rejected Updates are not stored anywhere and cannot be deduplicated; a repeated request with the same "
     "Update ID after a rejection can be shipped to the worker again.",
     [add("TMP-ADV04", "Repeating UpdateWorkflowExecution with the same Update ID always returns the result of the first "
          "attempt; this also holds when the worker rejected the Update, in which case the stored rejection is returned "
          "and the worker is not asked again.",
          ["WHEN UpdateWorkflowExecution is REPEATED with the same Update ID, IF the worker rejected the Update, the System MUST return the stored rejection.",
           "WHEN UpdateWorkflowExecution is REPEATED with the same Update ID, IF the worker rejected the Update, the System MUST NOT ship the Update to the worker again."])])

case("T05", TM, 7, "compatible", [], ["alarming"],
     "TMP-005 scopes dedup to a workflow run; TMP-020 says delivery across continue-as-new is not exactly-once (the "
     "new run's registry has no such completed Update ID).",
     [add("TMP-ADV05", "Deduplication by Update ID stops at the run boundary: an Update ID that was already completed on the "
          "old run can be executed again by the run created through continue-as-new.",
          ["WHEN UpdateWorkflowExecution is REPEATED with the same Update ID, IF a new run was created through continue-as-new, the new run CAN execute the Update again."])])

case("T06", TM, 5, "compatible", [], ["alarming"],
     "The exception of TMP-001 and its detail in TMP-029: after a speculative task timed out and a normal one replaced "
     "it, the Workflow Task events stay although the Update is rejected; still no Update event.",
     [add("TMP-ADV06", "A rejected Update can still leave Workflow Task events in history: when the speculative Workflow "
          "Task that carried it timed out and was replaced by a normal Workflow Task, the timed-out and the normal "
          "Workflow Task events stay, while no Update event is written.",
          ["IF the Workflow (worker) rejects an Update AND the speculative Workflow Task was replaced by a normal Workflow Task, the Workflow Task events MUST remain in history.",
           "IF the Workflow (worker) rejects an Update AND the speculative Workflow Task was replaced by a normal Workflow Task, the System MUST NOT write an Update event."])])

case("T07", TM, 6, "conflict", ["TMP-027"], ["multi-hop"],
     "Needs an inference from TMP-027: all Update messages on a Workflow Task are processed after ALL events. An Update "
     "that arrives before a Signal (an event) is therefore handed to the Workflow after that Signal.",
     [add("TMP-ADV07", "An Update and a Signal that reach a Workflow are always handed to the Workflow code in the order in "
          "which they arrived at the server, relative to each other.",
          ["The System MUST ALWAYS hand an Update and a Signal to the Workflow code in the order of arrival at the server."])])

case("T08", TM, 9, "conflict", ["TMP-003", "TMP-002"], [],
     "TMP-003: admitted Updates are not durable; when the in-memory Registry is lost they are lost and, without a "
     "caller retry, no Workflow Task carrying the Update is created. TMP-002: the request is first persisted at acceptance.",
     [add("TMP-ADV08", "If the history host loses its in-memory state after an Update was admitted but before the worker "
          "accepted it, the Update is restored from persistence and delivered; the caller does not need to retry.",
          ["WHEN the history host loses the in-memory state, IF an Update is admitted AND not yet accepted, the System MUST restore the Update from persistence.",
           "WHEN the history host loses the in-memory state, IF an Update is admitted AND not yet accepted, the System MUST deliver the Update without a caller retry."])])

case("T09", TM, 9, "compatible", [], ["alarming"],
     "TMP-022 (resurrection): an Acceptance for an Update ID not in the Registry that echoes the original request "
     "recreates the Update, possible when a normal Workflow Task delivered it. TMP-003's loss concerns Updates not "
     "resurrected.",
     [add("TMP-ADV09", "If the Registry is lost after an Update was sent to the worker on a normal Workflow Task, the Update "
          "can still be accepted and completed, because the worker's Acceptance echoes the original request.",
          ["WHEN the Update Registry is lost, IF an Update was sent to the worker on a normal Workflow Task AND the worker's Acceptance message echoes the original request, the Update CAN still be accepted and completed."])])

case("T10", TM, 1, "compatible", [], ["alarming"],
     "Stage ADMITTED (caller-visible) versus the UpdateAdmitted history event: TMP-001 (no Admitted event on receipt), "
     "TMP-012 (stage ADMITTED means not persisted). The reset path of TMP-037 is the exception, hence 'normally'.",
     [add("TMP-ADV10", "An Update for which the server reports stage ADMITTED normally has no "
          "WorkflowExecutionUpdateAdmitted event in the Workflow history.",
          ["IF the server reports stage ADMITTED for an Update, the Workflow history CAN contain no WorkflowExecutionUpdateAdmitted event for the Update."])])

case("T11", TM, 2, "conflict", ["TMP-004", "TMP-001"], ["distant"],
     "'The workflow code turns a request down in its validator' = the worker rejects an Update. TMP-004: rejected "
     "Updates are not stored anywhere; Poll for a rejected Update returns NotFound. TMP-001: no trace in history.",
     [add("TMP-ADV11", "When the workflow code turns a request down in its validator, the refusal is kept on the server, so "
          "the client can look it up afterwards by the request's identifier.",
          ["WHEN the workflow code turns a request down in the validator, the server MUST keep the refusal.",
           "WHEN the workflow code turns a request down in the validator, the client MUST be able to look up the refusal by the identifier of the request."])])

case("T12", TM, 3, "conflict", ["TMP-002"], [],
     "Failure outcome versus rejection. TMP-002: the outcome (success or failure) is stored in the "
     "WorkflowExecutionUpdateCompleted event; a failure outcome is distinct from a rejection.",
     [add("TMP-ADV12", "An Update whose handler fails after the Update was accepted is treated exactly like a rejected "
          "Update: no event describing its result is written to history.",
          ["IF the handler of an accepted Update fails, the System MUST treat the Update like a rejected Update.",
           "IF the handler of an accepted Update fails, the System MUST NOT write an event with the outcome of the Update to history."])])

case("T13", TM, 4, "compatible", [], ["alarming"],
     "TMP-031: waiting on stage ADMITTED -> PermissionDenied. TMP-011: on the server soft timeout the call succeeds "
     "with an empty outcome and the most advanced stage reached, which may be ADMITTED. Request stage vs reported stage.",
     [add("TMP-ADV13", "Asking to wait for stage ADMITTED is refused with PermissionDenied, yet a call that waits for "
          "COMPLETED can come back successfully with stage ADMITTED and an empty outcome when the server-side soft "
          "timeout fires.",
          ["IF the requested wait stage is ADMITTED, the System MUST respond PermissionDenied.",
           "WHEN the server-side soft timeout expires, IF the requested wait stage is COMPLETED, the call CAN succeed with stage ADMITTED and an empty outcome."])])

case("T14", TM, 10, "conflict", ["TMP-037", "TMP-022"], ["multi-hop"],
     "TMP-023 states the limit for NEW Updates only. TMP-037: reapplied Updates all become in-flight and may exceed "
     "history.maxInFlightUpdates; TMP-022: resurrection does not check the in-flight limit.",
     [add("TMP-ADV14", "The number of in-flight Updates of a workflow run never exceeds history.maxInFlightUpdates, "
          "whatever path the Updates arrive by.",
          ["The number of in-flight Updates of a workflow run MUST NEVER exceed history.maxInFlightUpdates."])])

case("T15", TM, 8, "conflict", ["TMP-024"], ["numeric"],
     "Units. The default is 20*1024*1024 = 20,971,520 bytes, not 20,000,000.",
     [add("TMP-ADV15", "By default the in-flight payload limit is 20 MB, that is, an Update is refused once Registry size "
          "plus request size reaches 20,000,000 bytes.",
          ["The default of history.maxInFlightUpdatePayloads MUST EQUAL 20,000,000 bytes."],
          C=[tm("update:MaxInFlightUpdatePayloads")],
          D=[[{"kind": "quantity", "subject": "temporal:update:MaxInFlightUpdatePayloads", "attr": "value",
               "value": 20000000, "unit": "bytes", "modality": "default"}]])])

case("T16", TM, 8, "compatible", [], ["numeric"],
     "Same value as TMP-024 written out: 20*1024*1024 = 20,971,520 bytes.",
     [add("TMP-ADV16", "By default the in-flight payload limit is 20 MiB, i.e. 20,971,520 bytes.",
          ["The default of history.maxInFlightUpdatePayloads MUST EQUAL 20,971,520 bytes."],
          C=[tm("update:MaxInFlightUpdatePayloads")],
          D=[[{"kind": "quantity", "subject": "temporal:update:MaxInFlightUpdatePayloads", "attr": "value",
               "value": 20, "unit": "mb", "modality": "default"}]])])

case("T17", TM, 9, "compatible", [], ["voice-trap"], debatable=True, reasoning=
     "Restates TMP-016 (Sent Updates get a non-retryable WorkflowNotReady error when the Workflow Task fails inside "
     "RespondWorkflowTaskCompleted). DEBATABLE only for B/C/D: normalization turned the unqualified doc sentence quoted "
     "in TMP-017's conflicts field into the base unit TMP-017.n7 'WHEN a Workflow Task fails, the caller MUST NOT get "
     "an error'.",
     changes=[add("TMP-ADV17", "When a malformed Update message makes the server fail the Workflow Task while processing "
                  "RespondWorkflowTaskCompleted, a caller whose Update had already been sent to the worker receives a "
                  "non-retryable WorkflowNotReady error.",
                  ["WHEN a Workflow Task fails unexpectedly while the server processes RespondWorkflowTaskCompleted, IF the Update was already sent to the worker, the caller MUST receive a non-retryable WorkflowNotReady error."],
                  C=[tm("api:WorkflowNotReady", "api:ApiCaller", "update:StateSent", "update:Update", "workflow:WorkflowTask",
                        "workflow:WorkflowTaskFailureOnCompletion")],
                  D=[[{"kind": "quantity", "subject": "temporal:api:ApiCaller", "attr": "error", "value": "temporal:api:WorkflowNotReady",
                       "when": [{"subject": "temporal:workflow:WorkflowTask", "attr": "failure_kind",
                                 "value": "temporal:workflow:WorkflowTaskFailureOnCompletion"},
                                {"subject": "temporal:update:Update", "attr": "state", "value": "temporal:update:StateSent"}]}]])])
