# Glossary `discovery-v1`: notes of the glossary author

Built from the 153 discovery observations (actual 38, pocketbase 37, temporal 40, immich 38) under
`rules/terminology.md` (`terminology-rules-v1`). One author, one pass, no second reviewer, no domain owner.
`status: approved` means "approved by the author under the rules", nothing more.
Check: `python3 glossary/glossary_lint.py glossary/discovery --observations observations/_combined/discovery.jsonl`
gives 0 errors, 0 warnings. Counts below come from `--stats`.

## 1. Counts

| | actual | pocketbase | temporal | immich | total |
|---|---|---|---|---|---|
| contexts | 4 (budget, envelope, tracking, api) | 4 (auth, otp, mfa, ratelimit) | 3 (update, api, workflow) | 4 (asset, trash, library, access) | 15 |
| terms | 86 | 104 | 130 | 80 | 400 |
| aliases | 120 | 120 | 179 | 122 | 541 |
| approved | 72 | 96 | 115 | 66 | 349 |
| ambiguous, overloaded word | 7 | 6 | 7 | 6 | 26 |
| ambiguous, undetermined | 4 | 1 | 7 | 5 | 17 |
| conflicting | 3 | 1 | 1 | 3 | 8 |
| terms with one observation as evidence | 16 | 22 | 19 | 15 | 72 |
| terms whose definition leans on repo docs/code | 0 | 1 | 5 | 0 | 6 |
| observations cited at least once | 38/38 | 37/37 | 40/40 | 38/38 | 153/153 |

Terms per kind (all repos): operation 69, entity 61, state 52, setting 41, attribute 37, quantity 36, outcome 27,
actor 26, event 26, constant 18, permission 7.

Relations per kind: may_mean 86, distinct_from 48, subtype_of 39, state_of 29, homonym 5, related 3,
conflicts_with 2, synonym 0, alias_of 0. (`synonym` is 0 by construction: inside a context synonyms are merged
into aliases; `alias_of` only appears after a rename or merge.)

Every term has at least one observation id as evidence; the six repo-sourced definitions name the path in `notes`.

## 2. Overloaded words (26 disambiguation entries)

Each is a term with `status: ambiguous`, `ambiguity: overloaded` and `may_mean` relations.

### actual
| word | meanings | observations where they differ |
|---|---|---|
| budget | amount budgeted for a category / the whole budget of a file / the budget type | ACT-018 vs ACT-015 vs ACT-029 |
| carryover | stored per-month field / rollover-overspending meaning / auto-hold meaning / carried amount / the arithmetic | ACT-007 (one field, two meanings), ACT-001, ACT-015, ACT-038 |
| rollover | category leftover into next month / To Budget into next month (also negative) / the flag / tracking variant | ACT-001 vs ACT-005 vs ACT-003 vs ACT-034 |
| hold | manual hold / automatic hold / selected hold / the action | ACT-006, ACT-014 (API reports manual, arithmetic uses selected), ACT-010 |
| auto hold | flag on an income category / amount held | ACT-012 (flags set while amount is 0), ACT-007, ACT-014 |
| transfer | category to category / To Budget to category / re-homing a deleted category | ACT-019 vs ACT-018 vs ACT-030, ACT-031 |
| available | To Budget / source category balance / available funds | ACT-020, ACT-008 vs ACT-004 |

Also handled as a cross-context homonym, not a disambiguation entry: "Rollover overspending" and "category balance"
(envelope vs tracking, ACT-001/003 vs ACT-034).

### pocketbase
| word | meanings | observations |
|---|---|---|
| record | auth record / OTP record / MFA record | PB-012 vs PB-003 vs PB-024 ("an expired record is deleted" = MFA record) |
| password | the record's password / the OTP code | PB-014, PB-012 vs PB-003, PB-007 |
| expired | OTP / MFA session / token, each with its own rule | PB-008 vs PB-027 vs PB-031 |
| duration | token duration per type / OTP / MFA / impersonation parameter | PB-030 vs PB-006 vs PB-026 vs PB-034 |
| 401 | MFA step required / no or invalid token | PB-022 vs PB-032, PB-034 |
| rate limit | configurable rules / hard-coded OTP attempt limiter | PB-036 vs PB-009 (PB-007 calls the latter "rate-limit") |

### temporal
| word | meanings | observations |
|---|---|---|
| admitted | state Admitted / stage ADMITTED / UpdateAdmitted event / "received" | TMP-008 vs TMP-011, TMP-031 vs TMP-037 vs TMP-023 |
| accepted | state Accepted / "accepted or later" / stage ACCEPTED / Acceptance message / UpdateAccepted event | TMP-008 vs TMP-013, TMP-014 vs TMP-010 vs TMP-002 |
| completed | Update state / stage / event / Workflow closed any way / abort reason WorkflowCompleted / Workflow Task completed | TMP-018 vs TMP-031 vs TMP-006 vs TMP-014 vs TMP-016 |
| rejected | by the worker / by the server on the worker's behalf / refused at admission | TMP-001, TMP-004 vs TMP-021 vs TMP-023..025 |
| failed | failure outcome / Workflow Task failed / Workflow failed | TMP-002, TMP-014 vs TMP-016, TMP-017 |
| Workflow Task failed | while the server processes completion / explicitly by the worker | TMP-016 vs TMP-017 |
| retry | by caller or SDK / inside the server / worker's retry of a task | TMP-012 vs TMP-013, TMP-015, TMP-039 vs TMP-019 |

### immich
| word | meanings | observations |
|---|---|---|
| trashed | status 'trashed' / API `isTrashed` (deletedAt set) / docs "moved to trash" for offline assets | IMM-001 vs IMM-008 vs IMM-032; IMM-027 (test title says trashed, sets Deleted) |
| deleted | soft delete / force delete / status 'deleted' / row removed / file removed / "permanently deleted" | IMM-001 vs IMM-002 vs IMM-007 vs IMM-021 vs IMM-022 vs IMM-012 |
| restore | restore from trash / restore the original file | IMM-009, IMM-010 vs IMM-011 |
| count | rows changed / ids submitted | IMM-009, IMM-012 vs IMM-010 |
| AssetDelete | the job / the event | IMM-002, IMM-021 |
| user | caller / owner / person | IMM-013, IMM-024, IMM-037, IMM-038 |

Single odd words kept as `undetermined`: immich "immediately" (IMM-016: means "at the next nightly run"),
"deletion date" (IMM-018), "remaining" (IMM-026 vs IMM-027).

## 3. Conflicting terms (8)

| term | sources that disagree |
|---|---|
| actual:budget:SetCarryover | docs "for all future months" / "following 12 months" vs code "months existing at that moment" (ACT-011, ACT-015) |
| actual:envelope:AutoHoldDocumentedSpan | the 12 in the docs vs data-dependent span (ACT-011) |
| actual:envelope:HoldForNextMonth | docs read as "set the hold", code accumulates (ACT-008) |
| pocketbase:auth:AuthRuleNil | doc comment "disallow altogether" vs superuser short-circuit (PB-019, inferred) |
| temporal:api:InternalRetry | doc "caller will not notice" vs test and code comment (TMP-015, TMP-039) |
| immich:access:AssetRestoreAccess | test title vs permission actually checked (IMM-006) |
| immich:library:Offline | code comment "alias for excluded" vs scan behavior (IMM-022, IMM-032) |
| immich:library:OfflineRetention | docs "30 days" vs configurable `trash.days` (IMM-019) |

Several of these are conflicts about *behavior* that I attached to a term because the glossary has no other place
for them. Whether a behavioral conflict belongs in a vocabulary at all is doubtful (section 6).

## 4. Cases where I could not decide between synonym / subtype / related

1. **actual `ReceivedAmount` vs `Activity`**: "received" (ACT-007, ACT-034) is probably the activity of an income
   category (subtype) or simply the same cell (synonym). No observation says. Kept as two terms with `related`.
2. **actual `VisibleMonth` / existing / created month**: ACT-015 quotes "every visible month" and paraphrases it as
   "months that exist". Made "existing/created month" aliases of `BudgetMonth` and left "visible month" ambiguous. Inconsistent, on purpose: one is the observer's paraphrase, the other a source quote.
3. **actual `VisibleCategory` vs not `HiddenCategory`**: negation or separate notion (group hidden)? Left ambiguous.
4. **actual start / viewed / selected / target month**: four role names for "the month an action applies to".
   Merged two (`StartMonth`), left two unglossed. A second author could merge all four or none.
5. **actual `Overspending`**: state ("overspent") and amount in one term.
6. **pocketbase "static token" vs impersonation token**: PB-032 writes "static/impersonation". Made
   `ImpersonationToken subtype_of NonRefreshableToken` and dropped "static" (not separately attested).
7. **pocketbase `Caller` vs "client"**: "client" is the HTTP peer (PB-005), the IP source (PB-009) and the token
   bearer (PB-031). Made it an alias of `Caller`; that is the weakest alias in the file.
8. **pocketbase bare "token"**: alias of the general `RecordToken`, although most uses mean the auth token.
9. **pocketbase `Authentication` vs `CredentialCheck` vs `AuthResponse`**: the observations need the distinction
   (PB-010) but never name the three consistently; names are mine.
10. **temporal `ApiCaller` vs `ClientSdk`**: same principal or not? TMP-012 treats the client/SDK as a separate actor with
    obligations; TMP-015 turns on who retries. Kept apart with `distinct_from`.
11. **temporal "completed future" vs "outcome future"** (TMP-014 vs TMP-010): almost certainly the same; not stated;
    `CompletedFuture` is ambiguous with `may_mean`. The repo code would settle it; I did not read it.
12. **temporal `PreAccepted` / `AlreadyAccepted`**: group states whose member lists differ per passage
    (TMP-014 vs TMP-016). One approved, one ambiguous.
13. **temporal `InFlightUpdate`**: "admitted but not yet completed" vs "in the Registry" (which may include Aborted).
    Ambiguous rather than conflicting because the second reading is an unconfirmed inference.
14. **temporal `ClosedWithNewRun` vs "workflow is closing"**: the error text is used for a real close (TMP-015) and
    for a transient guard (TMP-030). Alias kept, flagged in `notes`.
15. **immich `Expiry` vs `RetentionSweep`**: effect vs mechanism; kept two terms with `related`. Could be one.
16. **immich `PermanentDeletion` vs `Removed` vs `FileRemoval`**: process, resulting row state, file effect. Three
    terms; the observations use "permanently deleted" for all three.
17. **immich `Duplicate`**: upload duplicate vs duplicate-resolution feature; one ambiguous term.
18. **immich `Offline`**: marked conflicting; it could equally be approved with definition B and a note.

## 5. Effort and judgment calls

- Reading: all 153 observations in full (claim, uncertainty, conflicts, hard_to_model, detail). Repo documentation
  was consulted for six passages only (Actual budgeting docs, Immich libraries and system-settings docs, Temporal
  workflow-update and speculative-workflow-task docs, PocketBase changelog and middlewares). No repo code was executed.
- I did not keep a tally while working. Lower bounds that can be counted afterwards: 400 mint decisions (each with a
  kind and a context choice), 26 decisions to split a word, 17 decisions that evidence was too thin, 8 that sources
  conflict, 48 explicit do-not-merge pairs, 39 subtype claims, 541 alias decisions. The 18 cases in section 4 are
  the ones I remember hesitating over; the real number of non-obvious calls is probably 60 to 100.
- **Invented aliases.** A mechanical check (does the alias string occur anywhere in that repo's observations?)
  found 36 aliases that I had written from my own head. All were removed. I would not have noticed without the
  check. An author without such a check will produce these.
- **Lexical grounding of evidence.** For 225 of roughly 1500 (term, observation) evidence links, neither the term's
  name nor any alias occurs literally in the observation: the link rests on my reading (the observation uses the bare
  word, a pronoun or a paraphrase). I spot-checked these and corrected three wrong evidence links; I did not re-verify all 225.
- **Where the evidence was too thin:**
  - actual `tracking` context (3 terms): ACT-034 is the only observation and says it was read "only as a contrast".
  - actual `BudgetFile`, `User`, `LiveTransaction`, `Undo`; defaults of `BudgetType`.
  - pocketbase: defaults of `PasswordAuthEnabled`, `MFAEnabled`, `AuthAlert`, `RateLimitsEnabled` are not in the evidence;
    `AuthWithOAuth2` is only listed; `User` is never defined.
  - temporal: `HeartbeatWorkflowTask`, `WorkflowPaused`, `MaxIdLength`, `WorkflowCacheSize` are named without definition
    or value; `TransientWorkflowTask` is defined from the repo doc, not from the observation.
  - immich: `Visibility` value set, `ElevatedPermission`, `Locked`, `Admin` (one or two mentions each).
- **Not covered** (one observation, not a setting/state/actor): Actual averaging window N, session, device/sync;
  PocketBase dummy password check, email visibility, expand; Temporal sequencing event ID, sticky task queue,
  history branch reconciliation, OptionsUpdated event; Immich live photo / motion asset, integrity report, NightlyJobs lock.
  A normalizer will hit these as `unmapped`.
- **Constants without a domain name.** 18 constants were named by me (`OTPIssuanceCap`, `MaxMonthsAfterCurrent`, ...).
  The sources name few of them. These names are the most likely to collide with what a normalizer invents.

## 6. What a second person would build differently

1. **Context cuts.** Actual could be one context with qualified names, or split by UI vs server. PocketBase's
   `ratelimit` could be folded into `auth`. Temporal's `api`/`update` split (stage vs state) is the one I would
   defend; `workflow` is a grab bag. Immich `asset` vs `trash` is arbitrary for about a third of the terms
   (`SoftDelete` is in `asset`, `EmptyTrash` in `trash`). Context is part of the id, so every different cut
   changes ids even where the concepts agree.
2. **Granularity.** I made a term of each of Temporal's 11 states, 4 abort reasons, 7 error types and each of PocketBase's
   5 token durations; someone else would make one term with an enumeration. Conversely I did not make terms of
   Immich's per-status transitions or of each HTTP status. This alone could change term counts by a factor of two.
3. **Names.** A large share of the names (not measured; my guess is a third) are minted (`BlankPriorMonth`, `CarriedInAmount`, `AdmissionRefusal`,
   `UnprocessedUpdateRejection`, `ChangedCount`, `NotFoundOrNoAccess`, ...). Rule 2.3 says "prefer the project's word"
   but the project often has none. Two authors will not mint the same names. The glossary removes that divergence for
   normalizers only after one author's names have been fixed.
4. **Disambiguation entries.** Which words deserve one is a judgment: I made 26. I did not make one for "month",
   "category", "token", "client", "method", "limit", "session", "event", "state", "retryable", though each has
   some spread of meaning. The threshold (does the substitution test fail on an actual observation?) depends on
   which observations the author happens to compare.
5. **Kind.** state vs attribute vs quantity (`Overspending`, `Offline`, `IsTrashed`, `Refreshable`); operation vs event
   (`OTPConsumption`, `Expiry`, `RegistryClear`); permission vs operation (`OTPAttemptLimiter`, `MustCategoryTransfer`);
   setting vs constant where configurability is not evidenced (Actual's month-range numbers).
6. **Status.** ambiguous vs conflicting vs approved-with-note (`Offline`, `InFlightUpdate`, `OTPIssuanceCap`).
   I marked `OTPIssuanceCap` approved although test names and code disagree loosely (PB-004).
7. **Behavior inside definitions.** Many definitions state rules ("... is refused with 403 unless ..."), because the
   observations define concepts by behavior. A stricter author would keep definitions to "what it is" and leave rules
   to statements; then definition changes (section 9 of the rules) would be rarer and versioning would look
   very different.
8. **`distinct_from`.** I recorded 48 pairs. The set of pairs someone thinks are confusable is open-ended.

## 7. Doubts about the hypothesis, from building this

- The glossary was built by one reader of the same observations that will be normalized. It encodes my reading.
  If normalizers agree more with it, that shows that a shared reference reduces identifier divergence, which is
  close to trivially true; it does not show that the *glossary itself* is reproducible. That needs a second,
  independent glossary and a comparison (ids will not match; compare extensions via evidence sets and aliases).
- The rules give tests for identity and relations, but the three steps that shape the result most (context cut,
  granularity, naming) are only bounded, not decided, by tests.
- 43 of 400 terms are ambiguous and 8 conflicting. Mapping to these is by rule an `ambiguous` or flagged mapping, so
  a share of statement terms cannot become "consistent" through the glossary; they become consistently *flagged*.
- The bare overloaded words are exactly the most frequent ones ("deleted", "completed", "hold", "record"). Whether
  normalizers choose the same candidate for the same mention is the real test; the glossary only makes the choice
  explicit.
- Heldout observations of the same repos will contain concepts outside these feature areas. Coverage there is
  unknown and I expect many `unmapped` mentions.
