# Second-author glossary (discovery_second): notes

Built from `rules/terminology.md` (terminology-rules-v1), `FORMAT.md` sections 4-5 and the 37 PB-* and 38 IMM-*
observations only. The first author's glossary, notes and normalized statements were not read. The repository clones
were not needed: every term has observation evidence. Set label `discovery-second-v1`; linter: 0 errors, 0 warnings
(with `--observations`).

Aliases were checked mechanically (my own script) to occur, after R4.2 normalisation, in the text of that repo's
observations. `name` values are my own human-readable forms and are not all attested.

## Counts

| | pocketbase | immich | total |
|---|---|---|---|
| contexts | 4 (auth 77, otp 31, mfa 22, ratelimit 8) | 3 (trash 81, library 9, sharing 11) | 7 |
| terms | 138 | 101 | 239 |
| approved | 123 | 84 | 207 |
| ambiguous / overloaded (disambiguation entries) | 10 | 9 | 19 |
| ambiguous / undetermined | 4 | 5 | 9 |
| conflicting | 1 | 3 | 4 |
| aliases | 115 | 95 | 210 |

Kinds, both repos: actor 20, permission 13, entity 30, attribute 27, state 23, setting 29, constant 16, quantity 16,
operation 38, event 9, outcome 18.
Relations: distinct_from 125, may_mean 71, homonym 60, related 33, state_of 32, subtype_of 15, conflicts_with 2,
synonym 0. (Most `homonym` / `distinct_from` pairs between candidates of one disambiguation entry were generated
mechanically, in both directions.)

## Overloaded words found (R4.3 disambiguation entries)

PocketBase (10): `record` (auth record / OTP record / MFA record), `token` (any record token / auth token /
impersonation token), `password` (record password / OTP password), `email` (address on the record / OTP message /
alert message), `auth method` (built-in method / method-name label of the current step / method stored on the MFA
record), `duration` (auth token / impersonation input / OTP / OTP attempt window / MFA), `enabled` (password auth /
AuthAlert / OTP / MFA / rate limits), `expired` (OTP / MFA record / token), `rate limit` (configurable limiter /
hard-coded OTP attempt limiter), `401` (no or invalid token / MFA step required).

Immich (9): `trashed` (status / deletedAt-set predicate / API field), `deleted` (status / row removed / file removed),
`delete` (endpoint / soft / force / AssetDelete job), `permanent deletion` (force delete / empty trash / the job /
the end state), `restore` (restore all / restore by ids / restoring the original file of an offline asset),
`AssetDelete` (job / event / permission / e2e websocket name `assetDelete`), `count` (three endpoints, two meanings),
`duplicate` (upload checksum check / duplicate-resolution path), `library` (external library / the library shared
with a partner).

Undetermined: PB `client`, `user`, `login`, `OTP redemption`; IMM `trash`, `timeline`, `deletion date`, `excluded`,
`archived`. Conflicting: PB `AuthRule` (nil "disallows altogether" vs superuser bypass); IMM `asset restore access`,
`offline`, `documented offline retention`.

## Where terminology.md did not tell me what to do, and what I chose

Context boundaries
1. R3.1 gives three tests that several cuts satisfy. PocketBase: I cut `auth` / `otp` / `mfa` / `ratelimit`
   (homonym test on duration/record/password/expired; ownership test on the `collection.OTP`, `collection.MFA` and
   `Settings.RateLimits` setting sections). One context would also have been defensible; then the same words
   become same-context R4.3 cases instead of `homonym`s.
2. Immich: `trash` / `library` / `sharing` by the ownership test. I did not make contexts for nightly tasks, jobs,
   stacks or files, although `nightlyTasks.*` is its own setting section (only 2 settings + 1 operation evidenced).
3. R3.3 "defined in the context whose sources define it": cross-feature terms have sources in two areas
   (verified upgrade and random password reset: OTP handler acting on the auth record; `isOffline`: library field
   used by the delete job). I placed them by the code that triggers them (otp, library).
4. R4.3 "the context where the bare word is most used" is not countable for words like `duration` or `enabled`
   that are almost always qualified; I put them in the default context (`auth`), `expired` in `otp`.

Granularity
5. Enum values: token types are one attribute `TokenType`, not five entities; the three AuthRule values
   (nil / '' / expression) are not terms; but the per-token-type duration settings ARE five terms (2.1(3): different
   keys, different defaults), while `TokenSecret` is one term for five keys (no per-type evidence). Inconsistent by
   necessity; the rule only says "same configuration key".
6. Input length bounds (1-255, 1-71, <=255) are "numbers with a meaning" under 2.2, so I minted five constants even
   though they occur only in `detail` fields. Unclear whether `detail` counts as a mention.
7. Whether a bound is its own term or a member of `value` (min/max): I kept min/max inside the setting; a
   standalone limit only when no setting owns it.
8. A limiter as one term or three: I minted the check (`OtpAttemptLimiter`), its maximum, its window and its
   counter separately (section 8 requires the window to be distinct from OTP duration).
9. Cron schedules ("0 * * * *"): minted as constants with unit "cron expression"; the rule does not say whether a
   schedule is a number with a meaning.
10. Outcomes that occur once (403 "OTP disabled", 403 password auth disabled, 403 superuser IP, 403 wrong
    collection on refresh, validation errors) were NOT minted (2.2 floor does not list outcomes); the three MFA 400s
    were minted because they are confusable with each other. Pure author's call.
11. State names in `detail` state machines (PB-022 "no session", "first factor passed", "authenticated"; IMM
    "(removed)") were minted because 2.2 says every state name; IMM-032's truth-table "meaning" labels were not,
    except "user-trashed" (alias of status trashed).
12. Negated states: `non-refreshable` minted (it is the defining property of a token class); `unverified`,
    `non-expired`, `non-archived`, `unauthenticated` not minted (the last is an alias of Guest).
13. Single-observation entities needed only to define a constant or quantity (AuthOrigin, ClientFingerprint,
    SidecarFile, GeneratedFile) were minted; LivePhoto / motion asset, checksum, session, NightlyJobs lock, queue,
    integrity-report deletion, dummy password check, undo were left unglossed.
14. Absent things the observations discuss as absences (token revocation, logout, cap on MFA sessions, a restore
    permission) have no rule. I minted only `AssetRestoreAccess` (as `conflicting`, because a test title names it).

Kinds
15. No kind for request inputs (identity, identityField, force flag, impersonation duration, deleteOnDisk job
    parameter). I used `attribute`, and `setting` for the impersonation duration because it has numeric bounds and
    needs `value`.
16. Checks / gates / limiters (AuthRule check, MFA check, OTP attempt limiter, configurable rate limit, ownership
    check): `permission` by the letter of the section-5 test ("is it checked, and does failing it refuse the
    action?"), though `operation` fits too. R5.4 gives no order for permission vs operation.
17. actor vs entity for Superuser and User (a record/account that is also a subject of "may"): chose `actor`.
18. Derived booleans (MFA required, shown-as-trashed, effective deleteOnDisk, trash feature flag): state, state,
    quantity, attribute respectively. R5.4 does not cover state vs quantity.
19. Hooks (OnRecordRequestOTPRequest) as `event`; emails (OTP email) as `entity`, the login alert as `operation`.
20. Disambiguation entries must have a `kind` although their candidates have different kinds; I used the kind of
    the most frequent candidate.
21. `constant` terms whose evidence is a doc sentence rather than code (Immich "After 30 days"): minted as a
    `conflicting` constant; R5.1/R5.2 assume a code site.

Identity, synonym vs subtype vs alias
22. Outcome identity ("same result for the same class of causes") collides with non-disclosure requirements, where
    one response deliberately covers several cause classes (request-otp 200, "Invalid or expired OTP", "Failed to
    authenticate."). I minted ONE outcome per indistinguishable response, but split the same message when it comes
    from a different check that is reachable only after a correct credential (`MfaRuleFailure`).
23. Operation identity ("same entry point with the same admissible inputs"): DELETE /assets is one entry point with
    a flag. I minted the endpoint plus `SoftDelete` and `ForceDelete` as `subtype_of` it. "Trashing" as a
    transition reachable by other paths (integrity report) is folded into `SoftDelete` as an alias.
24. Principal split: `Superuser` (the record) vs `SuperuserCaller` (role in a request) vs `RecordCaller`; section 8
    lists Superuser once. `Guest`, `RecordCaller`, `SuperuserCaller` are `subtype_of Caller`.
25. Permission identity ("same grant checked by the same rule"): Immich `asset.delete` is checked twice (endpoint
    permission and ownership-based access check). Kept as one permission plus a separate `OwnershipCheck`.
26. 2.1(5) evidence of sameness: accepted "MFA session" = "MFA record" (PB-024/027 use both for one thing),
    "retention sweep" = "nightly sweep" = "deletion check" = AssetDeleteCheck, "user-trashed" = status trashed;
    refused "client" = "caller", "redemption" = "consumption", "login" = any one thing (minted as undetermined).
27. R4.4 (one stored field, two meanings): Immich `deletedAt` is written by two causes (user trash, file offline)
    but read uniformly; I kept ONE attribute and expressed the two meanings as states. The rule's test ("means two
    things for two kinds of owner") does not say whether two writers count.
28. Is a word that is always qualified in the text ("enabled", "duration") overloaded in the sense of R4.1? I said
    yes. Are HTTP status codes words (400/403/429 each have several meanings) or numbers (R7.4)? I made an entry
    only for `401`, which PB-022 itself calls overloaded.
29. Words that are ambiguous but fit no kind ("immediately" in IMM-016, "eventually", "best-effort") cannot be
    glossed; left out.
30. A term that is both a disambiguation target and itself ambiguous (`PermanentDeletion`, `Trash`): allowed by
    the linter, not addressed by the rules. `Trash` is `undetermined` (boundary not fixed) while `trashed` is
    `overloaded`; the difference between the two ambiguity values was a judgment.
31. `conflicting` on a setting: the AuthRule conflict is about the meaning of one value (nil), not the whole
    term; 6.8 does not say whether that makes the term conflicting. I marked it conflicting.

Relations and naming
32. `related` vs `state_of` vs `distinct_from` for a state and the attribute that reports it (isTrashed, isOffline,
    refreshable): `distinct_from` when the observations show them diverging, otherwise `state_of` to the entity.
33. Whether relations must be symmetric is not stated; hand-written ones are one-directional, generated ones both.
34. `homonym` between candidates of different kinds in different contexts (e.g. RecordEmail / OtpEmail): used, per
    the last sentence of 6.7.
35. Naming: "prefer the project's documentation word" vs R2.3 qualifier rule: states of the status enum are
    `StatusActive/StatusTrashed/StatusDeleted` (rule example), other states `State…`, visibility values
    `Visibility…`. Names of jobs/events sharing a word got a `Job` / `Event` suffix. Whether `name` (human form)
    must itself be attested is not stated; I did not require it.
36. Whether a term's `name` may contain a parenthetical qualifier ("authenticated (login state)") to avoid owning
    a bare surface: not stated; used once.
37. Evidence selection: whether `evidence` lists every observation that mentions the term or only those that define
    it. I listed those where the mention carries meaning; not exhaustive.

## Judgment calls

Counted as decisions where the rules allowed more than one answer and I had to pick:
- rule-gap classes above: 37;
- per-term instances: about 95 (context placement of cross-feature terms ~12; mint / do-not-mint decisions at the
  granularity floor ~30; kind choices under items 15-21 ~25; merge-vs-split and alias-vs-ambiguous decisions under
  items 22-27 ~18; status approved vs ambiguous vs conflicting ~10).

Total: roughly 130 judgment calls for 239 terms.
