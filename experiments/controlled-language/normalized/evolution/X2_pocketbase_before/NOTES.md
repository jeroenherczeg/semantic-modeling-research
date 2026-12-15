# NOTES: X2_pocketbase_before (project pocketbase)

Normalizer run `evonorm_n3`. Step 1 (no glossary) was written and linted for both input files before `terminology.md` and the glossary were opened.

## Counts

- observations: 19 (normalizable: full=18, partial=1)
- statements: 124 (mean 6.53 per observation, min 1, max 11)
- patterns: ubiquitous=52, event=28, conditional=15, state=13, ordering=6, formula=3, table=2, open-question=2, invariant=1, authorization=1, definition=1
- modalities: MUST=73, OBSERVED=22, MUST NOT=19, OBSERVED NOT=5, UNKNOWN=2, CAN=1, DEFINITION=1, MAY=1
- epistemic: explicit=105, inferred=17, unknown=2; intent: intended=95, unclear=18, observed=11; status_basis: inherited=105, uncertainty-default=14, stated=5; confidence: high=101, medium=23
- statements with assumptions: 30; with ambiguities: 23; with an ambiguous segment: 3
- relations: refines=10, consequence-of=5, depends-on=5, alternative-of=3, exception-of=1
- residual items: 1; dropped items: 3; self-reported judgment calls: 130 (mean 6.8 per observation)
- local vocabulary: 97 concepts, 448 term occurrences

## Linter

Command: `.venv/bin/python experiments/controlled-language/rules/lint.py statements.jsonl observations.jsonl <input> --vocab local_vocabulary.jsonl --subset`.

- **Frozen linter: 124 + 24 errors, all of one cause, not fixable by the normalizer.** `SID_RE = ^([A-Z]+-\d+)\.n(\d+)$` and `OBS_RE = ^[A-Z]+-\d+$` do not accept the observation ids of this input (`X1-ACT-01`, `X2-PB-01`: a digit in the first segment and two hyphens). Every statement gets `sid must be <obs_id>.n<k>` (124 errors) and every relation that points to a sibling gets `relation target must be a sid or an observation id` (24 errors). No other error, no warning. Side effect: for these ids the linter's check that sids are numbered n1..nk is silently skipped.
- **Same linter with only those two regexes widened** (wrapper kept in the scratch folder, `lint.py` itself untouched): 0 errors, 0 warnings, verbatim coverage of claim + uncertainty + conflicts mean 98 %, min 97 %.
- Because of the same id format, a relation to another observation (`to: "X1-ACT-07"`) cannot pass the frozen linter. Pointers of the form '(see X1-ACT-07)' were put in `see_also` on the record; none of them was more than 'see'.
- `statements_C.jsonl` cannot be linted with `lint.py` (glossary ids do not match `<repo>/<slug>`). Checked by script instead: every non-`new:` concept exists in the glossary file, every label is one of the six, pattern and modality recomputed from the (possibly changed) text equal the declared ones.

## Step 2: glossary mapping (`statements_C.jsonl`)

Glossary set `discovery-v1`, `glossary_version` = `56ed0bfcda0741d9e8840f2c4c2b267e0c854c4a432ea7d8695c0113b8e8c931` (sha256 of `pocketbase.json`, checked against the file).

Term occurrences: 442. Labels: exact=190 (43%), alias=68 (15%), subtype=24 (5%), related=73 (17%), ambiguous=2 (0%), unmapped=85 (19%).
Distinct (surface, concept) pairs: exact=27, alias=20, subtype=9, related=31, ambiguous=1, unmapped=38. Proposed new ids: 32.
Statements whose `text` was changed for terminology (original in `text_b`): 21: X2-PB-04.n4, X2-PB-07.n4, X2-PB-07.n5, X2-PB-07.n6, X2-PB-07.n7, X2-PB-07.n8, X2-PB-09.n1, X2-PB-09.n2, X2-PB-09.n4, X2-PB-09.n8, X2-PB-14.n3, X2-PB-14.n5, X2-PB-14.n9, X2-PB-15.n1, X2-PB-15.n2, X2-PB-15.n3, X2-PB-15.n4, X2-PB-15.n5, X2-PB-15.n7, X2-PB-15.n8, X2-PB-16.n7.

How the labels were decided (in addition to section 7 of terminology.md):
- `exact` / `alias` only for a surface that is the name or a listed alias after normalization, or a listed surface of an ambiguous entry where the observation selects a candidate.
- An unlisted paraphrase is `related` even when the definition clearly agrees ('attempts limit' / OTPAttemptLimiter, 'one-time password' / OTPCode, 'cron job' / OTPCleanup); see rule problem 7.
- Named hooks (OnRecordRequestOTPRequest, ...) are `subtype` of `pocketbase:auth:Hook`.
- Text changes (R7.3): bare 'record' became 'auth record' (or 'OTP record' in X2-PB-09.n1/n2) where the observation says which record is meant; bare 'password' became 'OTP password' where it is the submitted or compared code and not a field name. Bare 'record' stayed, mapped `ambiguous`, in X2-PB-06.n7 and X2-PB-19.n3, where the observation does not say which record.

### Mappings that need a human (terminology.md section 7, 'must be flagged')

`ambiguous` mappings also carry an `ambiguities` entry on the statement. `related` mappings and mappings to non-approved terms are listed here only.

| surface | mapping | concept | statements | note |
|---|---|---|---|---|
| hooks/events | related | pocketbase:auth:Hook | PB-01.n4, PB-01.n5 (2) | 'hooks/events' as a pair; the glossary has Hook but no term for events |
| `email` | related | pocketbase:auth:Email | PB-02.n1, PB-02.n2 (2) | the submitted body field `email`, not the stored attribute of the auth record |
| valid email format | related | pocketbase:auth:Email | PB-02.n2 (1) | the submitted body field `email`, not the stored attribute of the auth record |
| missing email | related | pocketbase:auth:Email | PB-02.n3, PB-02.n4 (2) | the submitted body field `email`, not the stored attribute of the auth record |
| invalid email | related | pocketbase:auth:Email | PB-02.n3, PB-02.n4 (2) | the submitted body field `email`, not the stored attribute of the auth record |
| submitted email | related | pocketbase:auth:Email | PB-03.n1, PB-03.n2, PB-03.n3, PB-03.n4 ... (6) | the email value submitted to request-otp, used to look up the auth record |
| one-time password | related | pocketbase:otp:OTPCode | PB-04.n1 (1) | unlisted paraphrase; the generated random digit string; glossary names it OTPCode / 'OTP password'. Proposal: add alias |
| generated password | related | pocketbase:otp:OTPCode | PB-04.n2, PB-04.n3 (2) | the code at generation time, as carried by the hook event (a hook may replace it) |
| event's password | related | pocketbase:otp:OTPCode | PB-04.n4 (1) | the code as carried by the hook event |
| plain password | related | pocketbase:otp:OTPCode | PB-04.n6, PB-06.n1 (2) | the code in plain form, as opposed to its stored hash |
| auth attempt | related | pocketbase:otp:AuthWithOTP | PB-05.n7 (1) | a later call of auth-with-otp with the otpId; not pocketbase:otp:OTPAttempt, which only covers requests that reach the limiter |
| record | ambiguous | pocketbase:auth:Record | PB-06.n7, PB-19.n3 (2) | Candidates: pocketbase:auth:AuthRecord, pocketbase:otp:OTP (OTP record), pocketbase:mfa:MFASession (MFA record). |
| otp creation | related | pocketbase:otp:RequestOTP | PB-07.n1, PB-07.n2, PB-07.n9 (3) | the creation of an OTP inside request-otp; the glossary speaks of 'issuance' (pocketbase:otp:OTPIssuanceCap) |
| superuser-only access | related | pocketbase:auth:Superuser | PB-08.n6 (1) | an access level defined by the actor |
| allowed duration | related | pocketbase:otp:OTPDuration | PB-10.n1, PB-10.n2 (2) | unlisted paraphrase; the observation equates it with the auth collection's `OTP.Duration` in seconds. Contains the bare word 'duration' (ambiguous pocketbase:auth:Duration) |
| password length | related | pocketbase:otp:OTPLength | PB-10.n5, PB-10.n6 (2) | unlisted paraphrase; probably the setting `collection.OTP.Length`; this observation does not say so. Proposal: add alias if confirmed |
| otp | related | pocketbase:otp:OTPEnabled | PB-10.n7 (1) | 'OTP is disabled by default' is the default of this setting; the bare word OTP is the feature, not an OTP entity |
| cron job | related | pocketbase:otp:OTPCleanup | PB-11.n1, PB-11.n2, PB-11.n3, PB-11.n4 (4) | glossary alias is 'hourly cron job'; 'cron job' alone is not listed |
| `_otps` records | related | pocketbase:otp:OTP | PB-11.n3 (1) | unlisted paraphrase; records of the `_otps` collection are OTP records. Proposal: add alias |
| submitted password | related | pocketbase:otp:OTPCode | PB-13.n1, PB-13.n2, PB-13.n3, PB-13.n4 (4) | the value submitted as `password` to auth-with-otp, compared with the code |
| stored password | related | pocketbase:otp:OTPCode | PB-13.n1, PB-13.n2, PB-13.n3, PB-13.n4 (4) | the OTP's stored (hashed) code |
| password attempt | related | pocketbase:otp:OTPAttempt | PB-13.n5, PB-13.n6 (2) | an attempt whose password comparison failed; OTPAttempt is any request reaching the limiter |
| attempts limit | related | pocketbase:otp:OTPAttemptLimiter | PB-13.n6, PB-14.n2, PB-14.n3, PB-14.n4 ... (8) | unlisted paraphrase; listed aliases are 'OTP attempt limit', 'brute-force guard', 'hard-coded OTP attempt limiter'; definition agrees (keyed by auth record and client IP, 429 even with a correct code). Proposal: add alias 'attempts limit' |
| extra built-in rate limit | related | pocketbase:otp:OTPAttemptLimiter | PB-14.n1 (1) | unlisted paraphrase; listed aliases are 'OTP attempt limit', 'brute-force guard', 'hard-coded OTP attempt limiter'; definition agrees (keyed by auth record and client IP, 429 even with a correct code). Proposal: add alias 'attempts limit' |
| configurable limiter | related | pocketbase:ratelimit:RateLimitRule | PB-14.n6 (1) | 'limiter' is listed under the ambiguous pocketbase:ratelimit:RateLimit; the qualifier 'configurable' selects the configurable rules, but the phrase is not a listed surface of RateLimitRule |
| rate limits | related | pocketbase:ratelimit:RateLimitsEnabled | PB-14.n6, PB-18.n1, PB-18.n2, PB-18.n3 ... (5) | 'rate limits / rate limiting ... disabled in settings' is the off state of this setting. The bare phrase is the ambiguous pocketbase:ratelimit:RateLimit; the observation means the configurable limits |
| rate limiting | related | pocketbase:ratelimit:RateLimitsEnabled | PB-14.n7 (1) | 'rate limiting is disabled in settings' is the off state of this setting; phrase not listed |
| mfa | related | pocketbase:mfa:MFAEnabled | PB-15.n2 (1) | bare 'MFA' is listed as an alias of the setting MFAEnabled, but 'for MFA purposes' means the MFA protocol; alias would be wrong (R7.1) |
| otp | related | pocketbase:otp:OTP | PB-15.n6, PB-19.n1, PB-19.n2 (3) | 'OTP' here is the OTP feature / auth method of a collection, not an OTP entity |
| requester | related | pocketbase:auth:Caller | PB-18.n1, PB-18.n2, PB-18.n3, PB-18.n4 (4) | unlisted paraphrase; 'the requester is a superuser': the principal the request is authenticated as. Proposal: add alias |
| extension hooks | related | pocketbase:auth:Hook | PB-19.n1, PB-19.n2 (2) | unlisted paraphrase; 'extension hooks'; the glossary defines Hook as 'an extension point fired by the server'. Proposal: add alias |
| unknown emails | related | pocketbase:auth:Email | PB-19.n7 (1) | a submitted email that matches no auth record |

Subtype narrowings that occur in two or more observations (should probably become terms): 'request hook' under pocketbase:auth:Hook (3 observations); 'onrecordrequestotprequest' under pocketbase:auth:Hook (2 observations); 'onmailerrecordotpsend' under pocketbase:auth:Hook (2 observations); 'non-auth collection' under pocketbase:auth:Collection (2 observations); 'onrecordauthwithotprequest' under pocketbase:auth:Hook (3 observations).

### Proposals for unmapped mentions (terminology.md section 10)

Kinds setting, constant, state, actor and permission need a human decision by rule.

| proposed id | kind | surfaces | evidence | candidate definition (from the observations only) | nearest terms considered |
|---|---|---|---|---|---|
| new:pocketbase:otp:RequestOTPBody | entity | request-otp body | PB-02 | Body of a request-otp call, single field `email` (X2-PB-02). | - |
| new:pocketbase:auth:Event | event | events | PB-02, PB-12 | Events that fire, or the event object of a hook (X2-PB-02, -04, -06, -12, -15). | pocketbase:auth:Hook: the extension point; 'hooks/events' are named together in X2-PB-01 |
| new:pocketbase:otp:EmailMessage | entity | email | PB-03, PB-05, PB-07 | An email sent by the system (X2-PB-03, -05, -07). | pocketbase:auth:Email: the auth record's address attribute |
| new:pocketbase:auth:Handler | actor (flag) | handler | PB-03, PB-14 | The request handler (X2-PB-03, -14). | pocketbase:otp:RequestOTP / pocketbase:otp:AuthWithOTP: the operations the handlers implement |
| new:pocketbase:auth:HookEvent | entity | event | PB-04, PB-06, PB-15 | Events that fire, or the event object of a hook (X2-PB-02, -04, -06, -12, -15). | - |
| new:pocketbase:auth:DefaultAction | operation | default action | PB-04, PB-06, PB-15 | Default action of a hook (X2-PB-04, -06, -15). | - |
| new:pocketbase:otp:CollectionRef | attribute | collectionRef; `collectionRef` | PB-04, PB-08, PB-09 | Field `collectionRef` of an OTP record (X2-PB-04, -08, -09). | - |
| new:pocketbase:otp:RecordRef | attribute | recordRef; `recordRef` | PB-04, PB-08, PB-09 | Field `recordRef` of an OTP record (X2-PB-04, -08, -09). | - |
| new:pocketbase:otp:OTPEmail | entity | OTP email | PB-05, PB-06, PB-19 | The email that carries the OTP (X2-PB-05, -06, -19). | pocketbase:otp:RequestOTP: 'emails the code in the background'; pocketbase:otp:SentTo: the address it was sent to |
| new:pocketbase:auth:HTTPResponse | outcome | HTTP response | PB-05 | The HTTP response of request-otp (X2-PB-05). | - |
| new:pocketbase:otp:OTPEmailTemplate | setting (flag) | `OTP.EmailTemplate`; OTP email template | PB-06 | The collection's OTP email template, `OTP.EmailTemplate` (X2-PB-06). | - |
| new:pocketbase:otp:DefaultOTPEmailTemplate | constant (flag) | default template subject; default template body | PB-06 | Default OTP email template: its subject and body (X2-PB-06). | - |
| new:pocketbase:otp:SenderNameAddress | attribute | Sender name/address | PB-06 | Sender name/address of the OTP email (X2-PB-06). | - |
| new:pocketbase:auth:AppMetaSettings | setting (flag) | app meta settings | PB-06 | The app meta settings (X2-PB-06). | - |
| new:pocketbase:auth:App | actor (flag) | app | PB-07, PB-19 | The app (X2-PB-07, -19). | - |
| new:pocketbase:otp:OTPsCollection | entity | system collection `_otps`; `_otps` collection | PB-08, PB-09 | System collection `_otps` (X2-PB-08, -09, -11); slug without '_' because the linter forbids it. | pocketbase:otp:OTP: a record of this collection |
| new:pocketbase:auth:PasswordFieldType | entity | password field | PB-08 | Field type 'password field' of the `password` field of `_otps` (X2-PB-08). | pocketbase:auth:Password: ambiguous bare word |
| new:pocketbase:otp:Created | attribute | `created`; `created` timestamp | PB-08, PB-10 | Field / timestamp `created` of an OTP record (X2-PB-08, -10). | pocketbase:otp:OTP: 'creation time' in its definition |
| new:pocketbase:otp:Updated | attribute | `updated` | PB-08 | Field `updated` of an OTP record (X2-PB-08). | - |
| new:pocketbase:otp:OTPRefIndex | entity | non-unique index | PB-08 | Non-unique index on (collectionRef, recordRef) (X2-PB-08). | - |
| new:pocketbase:auth:ListViewApiRule | permission (flag) | list and view API rules | PB-08 | List and view API rules of a collection (X2-PB-08). | pocketbase:auth:AuthRule: a different collection rule |
| new:pocketbase:otp:AuthenticatedOwner | actor (flag) | authenticated owner | PB-08 | The authenticated owner of an OTP record: recordRef = auth id and collectionRef = auth collection id (X2-PB-08). | pocketbase:auth:Caller: the principal of the request; the owner is the caller whose id and collection equal the OTP's refs |
| new:pocketbase:auth:CreateUpdateDeleteRule | permission (flag) | create/update/delete rules | PB-08 | Create/update/delete rules of a collection (X2-PB-08). | - |
| new:pocketbase:otp:OTPProxy | entity | proxy | PB-09 | The proxy that wraps an OTP record (X2-PB-09). | - |
| new:pocketbase:ratelimit:CheckRateLimit | operation | checkRateLimit | PB-14 | Function checkRateLimit called by the handler (X2-PB-14 uncertainty). | - |
| new:pocketbase:ratelimit:SkipCheck | permission (flag) | skip check | PB-14 | The skip check used by the configurable limiter (X2-PB-14 uncertainty). | pocketbase:ratelimit:RateLimitsEnabled and pocketbase:auth:Superuser: the two conditions the skip check tests |
| new:pocketbase:auth:HookCollectionTag | attribute | collection id/name tags | PB-19 | Collection id/name tags by which a hook can be scoped (X2-PB-19). | - |
| new:pocketbase:otp:FindAllOTPsByCollection | operation | FindAllOTPsByCollection | PB-19 | App function FindAllOTPsByCollection (X2-PB-19). | - |
| new:pocketbase:otp:DeleteAllOTPsByRecord | operation | DeleteAllOTPsByRecord | PB-19 | App function DeleteAllOTPsByRecord (X2-PB-19). | - |
| new:pocketbase:otp:FindAllOTPsByRecord | operation | FindAllOTPsByRecord | PB-19 | App function FindAllOTPsByRecord (X2-PB-19). | - |
| new:pocketbase:otp:DeleteExpiredOTPs | operation | DeleteExpiredOTPs | PB-19 | App function DeleteExpiredOTPs (X2-PB-19). | pocketbase:otp:OTPCleanup: the hourly job, which may call DeleteExpiredOTPs; not stated |
| new:pocketbase:otp:FindOTPById | operation | FindOTPById | PB-19 | App function FindOTPById (X2-PB-19). | - |

## Rule problems

1. **Observation id format versus linter** (see Linter). FORMAT.md says `sid` is `<obs_id>.n<k>`; the linter additionally assumes `<PREFIX>-<nnn>` with a letters-only prefix.
2. **Messages in double quotes (controlled-language.md principle 5) versus exact substrings.** The observations quote messages in single quotes; the statements use double quotes, the spans keep the original. Double-quoted literals are not searched for terms, which is why a name that the source puts in quotes ("To Budget", 'blank') was either unquoted or left in single quotes.
3. **Concept slug charset.** The linter's `CONCEPT_RE` has no underscore, so the guide's rule 'the slug is the identifier, lowercased' cannot be followed for `zero_budget_months`, `is_income`, `_otps`; '-' was used and the vocabulary definition says so.
4. **Negative findings.** ambiguity.md maps 'I found no X' to a non-guarantee. It gives no guidance for which positive proposition is 'not guaranteed' when X is an entry point rather than a safeguard (X1-ACT-07.n13 'no UI path that sends a negative amount was found'), and no guidance when the claim states the absence as fact while the uncertainty field calls the whole observation a negative finding (X1-ACT-20).
5. **Version-dependent truth** ('at this commit', controlled-language.md section 6 item 10) has no construct; 'IN the observed commit,' was used.
6. **WHILE versus IF for a named setting combined with a request property.** 'In both cases no hooks/events fire' (X2-PB-01) covers one case that is a property of the request (IF) and one that is a setting value (WHILE); the clause rules force two statements where the source has one sentence.
7. **Terminology rule gap: unlisted spelling of a term that clearly denotes the mention.** Section 7 has `alias` only for listed surfaces, and `subtype` / `related` only when 'no term denotes the mention'. A mention that the observation itself equates with a listed identifier ('the amount held for next month (`buffered`)', 'Money carried from last month (`from-last-month`)', 'allowed duration' = `OTP.Duration`) fits none. The sentence 'an unlisted paraphrase is ... `related` or `unmapped` plus a proposal' was followed: such mentions are `related`, which understates what the observation says and inflates the `related` count.
8. **R7.3 versus literals.** R7.3 forbids the bare overloaded word in `text` once a candidate is selected; controlled-language.md principle 5 says identifiers and field names are copied exactly. Where the bare word is a code literal or sits in a verbatim parenthesis (`carryover`, `hold`, `password`, `record`, 'no source budget is reduced') the literal was kept and the term note says so.
9. **R7.3 is costly for words like 'record' and 'password'.** See the count of changed texts above; every change makes the statement differ from its glossary-free version, which a diff between variants will show as a modification although the observation did not change.
10. **Glossary from a later version.** Several approved definitions describe a later state of the product than the observation. Section 7 decides `exact` by surface, status and context, not by comparing the definition, so these are `exact`/`alias` with the difference in the term note. Whether a definition mismatch should block `exact` is not stated in the rules.
11. For this file: `pocketbase:otp:OTP` is defined with a `sentTo` attribute and `pocketbase:otp:OTPConsumption` as deletion 'as soon as its code matches, before the outcome of the authentication is known'; X2-PB-16 says the OTP record is deleted after the auth response has been produced without error. 'single-use' is a listed alias of OTPConsumption, but the word is inside the predicate of X2-PB-16.n1 and was not extracted as a term in step 1, so no mapping to OTPConsumption exists; a human should look at this pair. The glossary's `pocketbase:otp:VerifiedUpgrade` contradicts X2-PB-17 (OTP login does not mark the record verified); no term of X2-PB-17 maps to it.
12. The numbers of X2-PB-07 and X2-PB-14 ('exceeds 9', '10 or more', 'at most 5 requests per 180 seconds') correspond to the constants `pocketbase:otp:OTPIssuanceCap`, `OTPAttemptMax`, `OTPAttemptWindow`. Numbers are not terms under the step-1 guide, so these constants are not referenced by any statement; a tool that looks for statements affected by a change of such a constant will not find them through `terms`.
13. `pocketbase:mfa:MFAEnabled` lists the bare alias 'MFA', and `pocketbase:otp:OTPExpired` lists the negation 'non-expired OTP'. Following the alias literally maps 'for MFA purposes' to a setting (mapped `related` instead, R7.1) and maps 'non-expired OTPs' to the state it negates (mapped `alias` as listed, with the negation in the note).
14. 'email' is the name of `pocketbase:auth:Email` (an attribute) and in these observations also an email message that is sent; the glossary has no disambiguation entry. The message sense is `unmapped` (`new:pocketbase:otp:EmailMessage`).

## Judgment calls

Across the file:
- intent=intended for 17 of 19 observations: MUST / MUST NOT. Internal mechanics that the observation reports under an intended status (X2-PB-03.n5: the handler returns an internal error after the response) are therefore MUST; this may overstate them, but status is inherited, not judged.
- Named settings (OTP enabled, MFA enabled, dev mode, rate limiting disabled) are WHILE; request properties are IF.
- X2-PB-02 and X2-PB-12: the three 400 cases are tables; in X2-PB-09 the three failure cases are separate statements because they are not exclusive.
- X2-PB-07: dev-mode UNLESS repeated on the five statements under the limit condition; both forms of the threshold kept ('exceeds 9 (i.e. ... 10 or more ...)').
- X2-PB-13: the five conditions are one OR list repeated in four siblings; 'without revealing the reason' is a prohibition with a QUANTIFIER flag, not an indistinguishability claim.
- X2-PB-14: 'Attempts limit' taken as the name of the extra built-in rate limit; the claim does not name the endpoint (SCOPE flag); 'appears to apply' kept in an ambiguous segment.
- X2-PB-15: the test-comment sentence in the uncertainty field was written as inferred observed behavior, not as a test voice with MUST.
- X2-PB-17: '(unlike password-reset confirmation)' is residual, so the observation is partial.
- X2-PB-19: the doc-comment wording is kept as `source_conflict` (the observation resolves it), no doc-voice statement; `conflicts` only says 'see', so `see_also`.
- 'password' is one local concept for the field of the OTP record, the field of the request body and the compared value; 'record' is one local concept wherever the observation does not write 'auth record' or 'OTP record'. Step 2 separates them.

### Per observation

- X2-PB-01 (5 statements, full, 4 decisions): 'An OTP is requested with POST ...' names the endpoint; written as a ubiquitous MUST with a MODALITY flag. 'OTP enabled' is a named setting, so WHILE; 'not an auth collection' is a property of the request, so IF. Because of that the sentence 'In both cases no hooks/events fire' became two statements (one per case) instead of one with OR.
- X2-PB-02 (4 statements, full, 7 decisions): Field constraints (required, 1 to 255 characters, valid email format) kept in one statement; could be three. The three validation failures are mutually exclusive cases of one decision (which 400), so a table; no OTHERWISE in the source (ELSE flagged). 'No events fire.' is read as covering the three failure cases.
- X2-PB-03 (6 statements, full, 4 decisions): Different effects of one condition split. The rationale ('as a rudimentary protection against user-email enumeration') is kept verbatim in `rationale`, not written as a must-not-reveal statement, because the observation gives it as a reason. 'after the response was written' is an explicit order (ordering pattern).
- X2-PB-04 (7 statements, full, 8 decisions): 'For an existing auth record' made into the WHEN clause. The hook trigger and what its event carries are one statement (effect with parameters); '(so a hook can read or replace it)' is a separate CAN statement. 'once' kept in lowercase, not upgraded to EXACTLY ONCE. 'never returned' written as invariant (MUST NEVER).
- X2-PB-05 (7 statements, full, 7 decisions): 'After ... is saved' is an explicit order (ordering pattern); 'in the background (fire-and-forget)' mapped to EVENTUALLY with an IMPLIED assumption. The parenthesized reason is `rationale`. The uncertainty sentence gives two derived behaviors (inferred, intent unclear).
- X2-PB-06 (8 statements, full, 4 decisions): One statement per property of the email. The default subject is given approximately ("'OTP for {APP_NAME}'-style"): kept as an ambiguous segment.
- X2-PB-07 (11 statements, full, 11 decisions): The exception (dev mode) only switches the rule off, so UNLESS was appended to every sibling under the limit condition, plus one statement for 'where no limit applies'. Both forms of the threshold ('exceeds 9', '10 or more') are kept, not converted. Load-and-count before creating is an ordering statement; whether dev mode also skips the loading is not stated (flagged). The boundary case of exactly 9 comes from the uncertainty text with its own status (derived from code). 'tests cover only 8 and 10' is a caveat (uncertainty_notes).
- X2-PB-08 (6 statements, full, 8 decisions): The field list is one statement (one schema); could be one per field. The list/view rule is the authorization pattern; 'TO list and view OTP records' is supplied from the rule names. The uncertainty sentence about unset rules is a general claim the researcher did not verify: written as inferred OBSERVED with a STATUS ambiguity.
- X2-PB-09 (8 statements, full, 4 decisions): 'Validation of an OTP record:' is a heading used as the IN clause. 'required and must be ...' kept per field in one statement. The three failure examples are written as statements (they are test-like rules), not as a table: the cases are not exclusive.
- X2-PB-10 (7 statements, full, 8 decisions): 'An OTP is expired when ...' is a definition. Each default and each range is its own statement. 'strictly greater' kept in words. 'between 10 and 86400' kept in lowercase with a BOUNDARY flag (no INCLUSIVE/EXCLUSIVE in the source). 'when OTP is enabled' is a named setting: WHILE.
- X2-PB-11 (5 statements, full, 4 decisions): intent=observed: IS OBSERVED TO. Schedule, sweep and failure handling split. '- even those with OTP disabled -' written with EVEN IF. Cascade delete is one statement with two triggers (identical outcome).
- X2-PB-12 (6 statements, full, 8 decisions): Parallel to X2-PB-01. The three 400 cases are a table. 'No events fire in these cases' does not say which cases (the three 400s, or also 404 and 403): kept as an ambiguous segment.
- X2-PB-13 (6 statements, full, 7 decisions): Five triggers with one identical outcome: one statement per effect, the five conditions joined with OR and repeated in every sibling (about 60 words of shared prefix). 'without revealing the reason' written as a prohibition with a QUANTIFIER flag (indistinguishability, controlled-language §6 item 2); 'as basic OTP-enumeration protection' is rationale.
- X2-PB-14 (9 statements, full, 13 decisions): 'Attempts limit:' is the observation's label; used as the name of the limit in the siblings (SYNONYM assumption on n1). The limit with its number, window, key and tracking is one statement (never split). The two order constraints (after the checks, before the password comparison) are two ordering statements. The scenario 'after 5 wrong attempts ...' is an example of n5. The uncertainty text is inferred ('appears to apply ... inferred, not stated'): hedge kept in an ambiguous segment.
- X2-PB-15 (8 statements, full, 11 decisions): 'On a valid OTP and password' written as IF. MFA disabled / enabled are named settings (WHILE), two branches with alternative-of. 'i.e. OTP counts as only the first factor' is its own statement. The test-comment sentence in uncertainty was written as two inferred OBSERVED statements (uncertainty-default) rather than as a test voice with MUST: the cautious reading.
- X2-PB-16 (7 statements, full, 4 decisions): 'single-use' is the general property, the delete-after-response its means (refines). 'after ... has been produced without error' is an ordering statement.
- X2-PB-17 (1 statements, partial, 3 decisions): One statement: 'the code explicitly leaves the verified state untouched' restates the prohibition and is carried in its span. The reason goes to `rationale`. '(unlike password-reset confirmation)' is a comparison with another rule that the observation does not state: residual, so the observation is partial. The comment's 'at the moment' is a caveat (uncertainty_notes).
- X2-PB-18 (5 statements, full, 4 decisions): The skip condition only switches the rules off: UNLESS on every sibling, no separate statement. '(e.g. MaxRequests 0)' kept in the parenthesis as an open example. The uncertainty sentence is an open question.
- X2-PB-19 (8 statements, full, 11 decisions): The parentheses after each hook say when it fires: one statement per hook, with 'fire on' supplied. 'can be scoped' written with MAY and a MODALITY flag. The doc-comment wording ('each ... API request') is loose wording that the observation itself resolves (ambiguity.md §5 case 2): kept as source_conflict on n3 and n4, no doc-voice statement; the handler behavior in the same sentence gives n7 and n8. '(see X2-PB-03, X2-PB-13)' went to see_also.
