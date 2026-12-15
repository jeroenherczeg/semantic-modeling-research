# NOTES: X1_pocketbase_after

Input: `evaluations/evolution/extractions/X1_pocketbase_after.jsonl` (project pocketbase). Only this file and the frozen rules were read for step 1; the glossary and `terminology.md` were read after step 1 was written for both files.

## Counts (step 1, without glossary)

| item | value |
|---|---|
| observations | 19 |
| statements | 129 (per observation: 5, 5, 6, 5, 9, 11, 7, 6, 8, 8, 8, 4, 4, 12, 6, 6, 7, 7, 5) |
| normalizable | full 19, partial 0, none 0 |
| patterns | ubiquitous 45, conditional 37, event 19, state 10, ordering 8, open-question 3, formula 2, definition 2, invariant 1, authorization 1, table 1 |
| modalities | MUST 86, MUST NOT 23, OBSERVED 8, MAY 3, UNKNOWN 3, OBSERVED NOT 3, DEFINITION 2, CAN 1 |
| status_basis | inherited 114, uncertainty-default 9, stated 6 |
| confidence | high 115, medium 14 |
| relations | consequence-of 9, refines 4, exception-of 4, depends-on 3, alternative-of 3 |
| assumptions / ambiguities | 14 / 14 (REFERENT 10, IMPLIED 5, MODALITY 4, BOUNDARY 2, QUANTIFIER 2, STATUS 2, SCOPE 1, ELSE 1, SYNONYM 1) |
| residual / dropped | 0 / 3 |
| local concepts | 83, term occurrences 378 |
| self-reported judgment calls | 88 (mean 4.6 per observation) |

## Linter

Frozen `rules/lint.py --subset --vocab`: **152 errors, 0 warnings**. All 152 errors are of two kinds, both caused by the observation id format (see rule problems): 129 x "sid must be <obs_id>.n<k>" and 23 x "relation target must be a sid or an observation id". No other error and no warning is reported.

As a cross-check only, a scratch copy of the linter with the two id regexes widened (nothing else changed, rules folder untouched) reports **0 errors, 0 warnings**; verbatim coverage of claim + uncertainty + conflicts is 96% or more for every observation. `statements_C.jsonl` was not linted: the linter requires `<repo>/<slug>` concept ids.

## Rule problems

- **Linter id format.** `lint.py` accepts only ids of the form `[A-Z]+-\d+`. The ids of this file (`X1-PB-01`) do not match, so the frozen linter reports "sid must be <obs_id>.n<k>" for every statement and "relation target must be a sid or an observation id" for every relation. These cannot be fixed without changing the observation ids.
- **Concept id syntax** forbids a leading `_`: `_otps` and `__otpsCleanup__` could not be used as slugs.
- **Everything intended becomes MUST**, including implementation details (internal error return, load order, "OTP counts as one factor"). The rules give no way to say "intended as a whole, this clause is mechanics".
- **Ordered lists of checks** have no pattern.
- **Hedges inside a verb phrase** ("appears to apply") do not fit `IS OBSERVED TO [[...]]`.
- **Authorization pattern** expects an actor; the API rule of `_otps` is a rule expression. It was forced into the pattern (X1-PB-10.n5) with an IMPLIED assumption.
- **`IN <interface>` for a feature** ("IN OTP authentication") stretches the clause; no endpoint is named in that observation.

## Judgment calls (step 1)

1. **Route statements.** "An OTP is requested with POST ..." and "Authentication with an OTP: POST ..." name no actor; written as `The System MUST expose ...` with an IMPLIED assumption.
2. **Labels as context.** "Normal case (record found, limit not reached):" became an IF condition; "Built-in attempt limit on OTP authentication:" became `IN OTP authentication,`; three other labels were dropped as headings.
3. **Dev-mode exception** (X1-PB-06) only switches the rule off: `UNLESS the app runs in dev mode` on all seven siblings. "exceeds 9 (i.e. 10 or more ...)" keeps both forms.
4. **Exceptions with outcomes** (X1-PB-09): the general statements carry a three-part UNLESS; "nothing is written" was read as governing all three listed conditions (QUANTIFIER ambiguity).
5. **"if and only if"** (X1-PB-15) has no keyword: leading IF (n1) plus the negative branch (n6).
6. **Rejections.** X1-PB-12: four early rejections as one `table`. X1-PB-13: five causes with one identical outcome as one conditional with `OR`; the long condition is repeated in three siblings. "In these cases" may or may not include the attempt-limit rejection (REFERENT ambiguity).
7. **Check order** "a, b, c, d, [attempt limit], e" is a list, not a BEFORE/AFTER pair; it classifies as `ubiquitous`.
8. **Hedge.** "appears to apply ... - inferred" (X1-PB-14.n10, n11) is kept as `[[appears to apply]]`, which makes the sentence ungrammatical; status is `stated` inferred / unclear.
9. **Permissions for other actors.** "so that hook handlers may ..." and "a hook may read or replace it" are `MAY`; "handlers can intercept" is `CAN` with a MODALITY ambiguity. "replace" was split off because only it is marked inferred.
10. **Field list of `_otps`** is one statement; the three constraints on `email` are one statement. A stricter reader would split both.
11. **Internal error return** (X1-PB-04.n4) is `MUST` because the observation is intended; flagged STATUS.
12. **`sentTo` "is documented as"** (X1-PB-11.n6) is a `definition`, not a SOURCE NOTE; flagged STATUS.
13. **"in the background (fire-and-forget)"** is `EVENTUALLY` with an IMPLIED assumption.
14. **Bare words.** "record", "password", "limit", "handler", "endpoint" were kept as the observation uses them; "password" was not tagged where it is the auth record's hidden field (X1-PB-16.n2) or a quoted key.

Per-observation notes are in `observations.jsonl` (`notes`, `decisions_breakdown`).

## Step 2: mapping to glossary `discovery-v1` (pocketbase.json sha256 `56ed0bfcda0741d9e8840f2c4c2b267e0c854c4a432ea7d8695c0113b8e8c931`)

| label | term occurrences | distinct (label, target) |
|---|---|---|
| exact | 149 | 15 |
| alias | 44 | 14 |
| subtype | 32 | 3 |
| related | 75 | 15 |
| ambiguous | 21 | 3 |
| unmapped | 57 | 19 |
| total | 378 | 69 |

Texts changed under the terminology rules: X1-PB-05.n9, X1-PB-14.n5. Ambiguity entries: 14 in `statements.jsonl`, 35 in `statements_C.jsonl` (added for every `ambiguous` mapping and for links to `conflicting` terms where the observation does not state the reading). Each term keeps its step-1 concept in `concept_b`.


- `record`, `password` and `limiter` are overloaded entries; bare uses are `ambiguous` with a SYNONYM ambiguity. Two texts were changed under R7.3 because the observation itself selects the candidate: X1-PB-14.n5 ("the record" -> "the auth record", selected by the id `@pb_otp_<auth record id>`) and X1-PB-05.n9 ("the password itself" -> "the OTP password itself"). The original is in `text_b`.
- Hook names (`OnRecordRequestOTPRequest`, `OnMailerRecordOTPSend`, `OnRecordAuthWithOTPRequest`, `OnRecordAuthRequest`, `OnMailerSend`, `recordRefHooks`) are `subtype` of auth:Hook. The narrowing recurs in seven observations (X1-PB-03, -08, -11, -13, -15, -16, -19), so by section 7 they should probably be terms.
- Unlisted spellings of a term that fits by definition are `related` plus an alias proposal (`__otpsCleanup__`, "extra rate-limit rule", "per-record limit", "app rate limiting", "OTP validation").
- Name or alias plus a generic kind word ("OTP duration setting", "request-OTP endpoint", "verified state") is `alias`.
- `client` is a listed alias of auth:Caller and was mapped `alias`, although in request-otp the sender is usually unauthenticated.
- **Glossary and observations disagree in content** (the glossary is from a later version): otp:OTPConsumption says the OTP is deleted as soon as its code matches, before the outcome is known; X1-PB-17 says it is deleted after the auth response was produced without error, and not on error. otp:RandomPasswordReset has no counterpart in this file. "single-use" was not linked to OTPConsumption for that reason. Nothing in the statements was adjusted to the glossary.
- otp:OTPAttemptLimiter is defined as keyed by (auth record, client IP); X1-PB-14 says keyed by the record and counted per client IP. Mapped `related` (spelling), not flagged as a definition conflict.

### Rows that need a human (terminology section 7)

**ambiguous**

- `pocketbase:auth:Password` <- "password"
- `pocketbase:auth:Record` <- "record"
- `pocketbase:ratelimit:RateLimit` <- "limiter"

**related**

- `pocketbase:auth:AuthCollection` <- "non-auth collection"
- `pocketbase:auth:AuthResponse` <- "standard record auth response"
- `pocketbase:auth:Caller` <- "requester"
- `pocketbase:auth:Email` <- "field `email`", "submitted email"
- `pocketbase:auth:Hook` <- "hook chain"
- `pocketbase:otp:AuthWithOTP` <- "OTP authentication", "OTP validation"
- `pocketbase:otp:OTP` <- "OTP model"
- `pocketbase:otp:OTPAttemptLimiter` <- "attempt limit", "extra rate-limit rule"
- `pocketbase:otp:OTPCleanup` <- "__otpsCleanup__", "cron job"
- `pocketbase:otp:OTPCode` <- "event's password", "pre-generated password"
- `pocketbase:otp:OTPDuration` <- "allowed duration"
- `pocketbase:otp:OTPIssuanceCap` <- "limit", "per-record limit", "per-record limit on new OTPs"
- `pocketbase:otp:RequestOTP` <- "endpoint"
- `pocketbase:ratelimit:RateLimitRule` <- "Path-based labels", "collection-specific labels", "rules", "wildcard labels"
- `pocketbase:ratelimit:RateLimitsEnabled` <- "app rate limiting", "app-level rate-limit setting"

**subtype**

- `pocketbase:auth:Collection` <- "_otps", "system collection"
- `pocketbase:auth:Hook` <- "OnMailerRecordOTPSend", "OnMailerSend", "OnRecordAuthRequest", "OnRecordAuthWithOTPRequest", "OnRecordRequestOTPRequest", "generic record-reference hooks", "recordRefHooks"
- `pocketbase:otp:OTP` <- "reused OTP"

**unmapped with kind setting / constant / state / actor / permission**

- `new:pocketbase:auth:HookHandler` (actor)
- `new:pocketbase:auth:RequestHandler` (actor)
- `new:pocketbase:otp:OTPEmailTemplate` (setting)
- `new:pocketbase:otp:MailSender` (setting)
- `new:pocketbase:auth:ApiRule` (permission)
- `new:pocketbase:otp:AuthenticatedOwner` (actor)
- `new:pocketbase:auth:HookCollectionTag` (setting)

### Proposals for unmapped mentions

19 proposals, full records in `proposals_C.jsonl` (proposed_id, kind, definition from the observation only, surfaces, evidence, nearest_terms).

- `new:pocketbase:otp:RequestOTPBody` (entity): request-OTP body
- `new:pocketbase:auth:HookHandler` (actor): handlers, hook handler, hook handlers
- `new:pocketbase:auth:RequestHandler` (actor): handler
- `new:pocketbase:otp:OTPEmail` (entity): OTP email
- `new:pocketbase:otp:HttpResponse` (entity): HTTP response
- `new:pocketbase:otp:OTPEmailTemplate` (setting): OTP email template
- `new:pocketbase:otp:MailSender` (setting): configured sender name/address, sender
- `new:pocketbase:otp:MailRecipient` (attribute): first recipient, recipient, single recipient
- `new:pocketbase:otp:MailMessage` (entity): message
- `new:pocketbase:otp:Mailer` (entity): mailer
- `new:pocketbase:otp:OTPCreated` (attribute): `created`
- `new:pocketbase:auth:SystemField` (attribute): system fields
- `new:pocketbase:otp:OTPRefIndex` (entity): non-unique index
- `new:pocketbase:auth:ApiRule` (permission): create/update/delete API rules, list and view API rules
- `new:pocketbase:otp:AuthenticatedOwner` (actor): authenticated owner
- `new:pocketbase:otp:SentToMigration` (operation): system migration
- `new:pocketbase:otp:AttemptAllowance` (quantity): allowance
- `new:pocketbase:ratelimit:LimiterStore` (entity): limiter store
- `new:pocketbase:auth:HookCollectionTag` (setting): collection id/name tags
