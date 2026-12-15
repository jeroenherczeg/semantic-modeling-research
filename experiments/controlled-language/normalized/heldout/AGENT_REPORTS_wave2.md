

---
## agent result: v2:6509e8aa74f69e324e2b98428f3a3356f279ff8f8a3bc30cf7ef22f71ee6ed37

Both repos are normalized: `statements_B.jsonl`, `statements_C.jsonl` and `CHANGE_NOTES.md` are written for calcom and outline. My own check (using `classify`, `modality_of`, `check_text` from `rules/lint.py`) gives 0 errors and 0 warnings; the full `lint.py` CLI was not run because it needs observation and record files this task does not have.

| | calcom | outline |
|---|---|---|
| Changes | 12 (10 add, 2 modify on CAL-018) | 12 (10 add, 2 modify on OUT-031) |
| Statements | 22 | 30 (22 from `new_claim`, 8 carried) |
| Term mentions | 56 | 79 |
| exact | 21 (38 %) | 30 (38 %) |
| alias | 14 (25 %) | 2 (3 %) |
| subtype | 7 (12 %) | 8 (10 %) |
| related | 8 (14 %) | 21 (27 %) |
| unmapped | 6 (11 %) | 18 (23 %) |
| ambiguous | 0 | 0 |
| Text adjusted in C (`text_b` kept) | 0 | 2 |

Glossary pinned in C: `heldout-v1`, calcom sha256 `71baee29…f643`, outline `404a2c7d…c525`. `local_vocabulary.jsonl`, rules and glossary were not touched; new concepts and `new:` proposals are listed in the notes.

**Judgment calls**

- **Status:** every claim-derived statement is explicit/intended. For CAL-018 (accepted intent `unclear`) this turns `IS OBSERVED TO EQUAL` into `MUST EQUAL`, so 3 of 4 statements count as modified by a one-token edit; only one of those is caused by the edited value.
- **Modify with `new_claim` only:** the input carries no `uncertainty` or `conflicts`. I treated those fields as neither restated nor withdrawn.
  - OUT-031.n6–n9 are copied verbatim with `change: "carried"`, `source_spans: []` and the originals in `carried_source_spans`.
  - For CAL-018, the side fields are renamed `carried_*`, and the two `conflicts-with` relations of n4 are kept with a "not re-evaluated" note.
- **Sids:** `<change_id>.n<k>` with the old `k` kept on modify, plus `base_sid`, `change`, `supersedes` (sha256 of the old text) and `superseded_text`.
- **Splits:** CAL-X02, CAL-X05, CAL-X08, CAL-X10, OUT-X07 and OUT-X09 are two statements each; the CAL-X05 split is debatable, since both halves are nearly the same rule.
- **Wording choices:**
  - "no later than 10 minutes after" is written `WITHIN`.
  - "300/900 seconds after" keeps the source words with a BOUNDARY ambiguity.
  - "can hold at most 10" is `MAY … AT MOST` with a MODALITY flag.
  - "can turn it back into a draft" uses the authorization form.
  - "once … more than 336 hours" is a leading `IF`.
  - "With …" setting conditions are `WHILE`.
- **Examples:** the "deleted N days ago are kept / destroyed" sentence of OUT-031 stays in `examples` of n2, as in the accepted set, so it is invisible to anything that reads only `text`.
- **Mapping:**
  - `draft` → StateDraft and `documents.restore` → OpDocumentsRestore are `exact` despite the kind-qualified names.
  - Entity-in-a-state phrases (`reserved slot`, `trashed document`, …) are `subtype` of the entity.
  - `documents.empty_trash` maps to the `conflicting` term OpEmptyTrash, with a CONFLICT ambiguity and the text adjusted per R7.3.

**Main problems**

1. **Stale carried lines:** after either OUT-031 edit the set still contains "The number 30 IS OBSERVED TO be hard-coded…" and "Actual purge time … 30 days…" next to "Trash retention MUST EQUAL 90 days / 14 days". Similarly, K131.a.CAL-018.n4 keeps a carried "conflicts-with" between the doc's 10 minutes and a default of "10". I recorded these and did not repair them; a consumer wanting only what the change says should drop `change == "carried"` lines.
2. **Paraphrases map only as `related`:** claims use spellings the glossary does not list even where its definitions use nearly the same words. Section 7 forbids promoting these to alias, and `related` does not license substitution, so at concept level these statements are not about the same thing as the accepted ones.
   - calcom: `slot hold` → Reservation, `release time` → ReleaseAt.
   - outline: `hourly background task`, `hourly cleanup task` and `background cleanup` → OpTrashCleanup; `share link` and `public links` → Share; `Trash retention` → TrashRetentionDays.
3. **Glossary definitions embed the edited values** (30 days in four outline terms; the 5-minute default in calcom's ReservationLifetime). The modify changes are definition changes of those terms under terminology §9.2; they are mapped by identity with a note.
4. **Verb-phrase operations are not linked:** "turn back into a draft", "is published", "content is restored from a revision" have glossary terms but no term entry, because only noun phrases are linked.
5. **Inflated outline shares:** the two OUT-031 edits repeat nine statements each; `web client`/`client` alone account for 10 of the 18 unmapped mentions.

Files are in `/home/jeroen/code/protoku/atlas/semantic-modeling-research/experiments/controlled-language/normalized/heldout/changes/`:
- `calcom/statements_B.jsonl`
- `calcom/statements_C.jsonl`
- `calcom/CHANGE_NOTES.md`
- `outline/statements_B.jsonl`
- `outline/statements_C.jsonl`
- `outline/CHANGE_NOTES.md`

Build scripts are in `/tmp/claude-1000/s/129898598010/scratchpad/hchg_calcom/` (`data.py`, `build_b.py`, `build_c.py`, `stats.py`).

---
## agent result: v2:10de022bfc878253811705471d2d9425004651c4e5ad71e3737ebe9f4203a91a

Both repos are normalized: `statements_B.jsonl`, `statements_C.jsonl` and `CHANGE_NOTES.md` are written for medusa and redis. `rules/lint.py` could not be run on these files because change sids and `MED-X09`-style obs ids do not match its regexes. Pattern and modality were computed with its `classify` / `modality_of`. Spans, term surfaces, modal count, relation targets and one-surface-one-concept were checked with my own script, which reported no errors.

## Counts

| | medusa | redis |
|---|---|---|
| changes | 12 (9 add, 3 modify) | 11 (8 add, 3 modify) |
| statements (same sids in B and C) | 35 | 39 |
| new (from adds) | 14 | 17 |
| modified | 9 (3 content, 6 status-only) | 7 (4 content, 3 status-only) |
| added in a modify | 1 | 1 |
| unchanged | 10 | 7 |
| carried | 1 | 7 |
| text differs between B and C (`text_b`) | 6 | 2 |

Mapping labels in C, as term occurrences:

| label | medusa (140) | redis (119) |
|---|---|---|
| exact | 84 | 54 |
| alias | 31 | 20 |
| subtype | 5 | 11 |
| related | 7 | 4 |
| ambiguous | 0 | 11 |
| unmapped | 13 | 19 |

Glossary pinned: `heldout-v1`, medusa `a8b44814…`, redis `e744988b…`.

## Judgment calls

1. **Modify covers the new claim plus carried statements.** The input has only `new_claim`. Old statements derived from the observation's `uncertainty` / `conflicts` (MED-025.n8; RED-014.n5, n6; RED-021.n5–n9) are carried verbatim with `change: "carried"`, `source_spans: []` and the old spans in `obs_source_spans`. Drop `change = carried` to get only what the claim says.
2. **Old numbering is kept.** For modify, `sid = <change_id>.n<old k>` with `old_sid` and `supersedes`; added statements take the next free number (MED-025.n9, RED-014.n7).
3. **Changes are written explicit/intended, as instructed.** For the formerly observed MED-025 and RED-021 this flips every modal from `IS OBSERVED TO` to `MUST`. All their claim statements are therefore `modified`, though only one each differs in content (3s→10s, 2x→4x); the rest carry `change_kind: "status-only"`.
4. **MED-025.n9 is a statement the edit did not ask for.** With intent now intended, "must run inside a database transaction" became writable as an obligation.
5. **RED-014 GETEX exception.** "except GETEX" became `UNLESS` on n1; the GETEX clause left the table (now 3 cases) and became n7 with `exception-of`.
6. **Ambiguous phrases kept verbatim.** `[[afterwards]]` (MED-X03.n3, so its pattern is ubiquitous, not ordering), `[[that cart]]` (MED-X07), `[[at the same moments]]` (RED-X05).
7. **No operator or unit conversion.** "capped at 3000 milliseconds", "two minutes" and "3 milliseconds after" stay as written, with BOUNDARY or SYNONYM flags.
8. **Modal choices.** "can be completed" and "is allowed to" became `MAY`; "as long as" became a leading `IF`; both are flagged MODALITY.
9. **Paraphrases get new concept ids in B, not merged ones.** Examples: "payment webhook workflow", "lock that … holds on the cart id", "server is still loading its dataset at startup", "scripts". 12 new ids in medusa, 10 in redis, listed in the notes.
10. **C surfaces were re-cut or text changed to reach a listed name or alias.** Examples: "registration" → "promotion usage registration", "the lock" → "the row locks", "DEL" → "DEL command", "inventory MUST be reserved" → "MUST reserve inventory", `SET` → `SET key value EX 0` as a subtype. Another normalizer could have used `related` for these.
11. **Two terms were added in C only.** `timeout` and `TTL` in MED-035.n4 map as `related` to `CartLockTimeout` / `CartLockTtl` (`added_in_c`).

## Main problems

- **No rule for uncertainty/conflict-derived statements on a modify.** The carried ones can be stale against the new claim: MED-025.n8 still says "3 s lock timeout", and RED-021's `source_conflict` still says the code enforces 2x. They were not repaired.
- **The explicit/intended rule inflates the diff.** A one-number edit to an observed observation rewrites every statement of it.
- **Glossary terms embed the behaviour or value under change.** Examples: `OpAuthorize` ("after the order exists"), `Getex` ("never propagated verbatim"), `StateLoading`, the default of `LazyexpireNestedArbitraryKeys`, and the lock constants (3 s / 30 s / 120 s). I mapped by identity and quoted the tension in term notes or `CHANGE_NOTES.md` without judging it.
- **Some constants have no surface in the text.** The conflicting `FastCycleMinInterval` is what RED-021.n2, RED-X03 and RED-X04 are about, and the cart-lock TTL is what MED-X02 is about, but the rule is stated as prose. A term-based join would miss these links.
- **Overloaded redis words stay `ambiguous`.** "expired key", "existing key" and "primary" account for the 11 ambiguous occurrences; each statement got an ambiguity entry, and confidence dropped from high to medium on six of them.
- **Missing glossary terms.** Redis: SCAN, PEXPIRE, PTTL, PEXPIRETIME, lookup, scripts, cycle time limit, TTL-setting command. Medusa: the order `payment_status` attribute, order status 'completed', database transaction, payment events. Proposals are in the notes.
- **No accepted C statements exist for the heldout repos.** Unchanged and carried statements were mapped here for the first time.
- **No `observations.jsonl` or `local_vocabulary.jsonl` lines were written.** They are not among the output paths.

Files are in `/home/jeroen/code/protoku/atlas/semantic-modeling-research/experiments/controlled-language/normalized/heldout/changes/`:
- `medusa/statements_B.jsonl`
- `medusa/statements_C.jsonl`
- `medusa/CHANGE_NOTES.md`
- `redis/statements_B.jsonl`
- `redis/statements_C.jsonl`
- `redis/CHANGE_NOTES.md`

Generator scripts are in `/tmp/claude-1000/s/129898598010/scratchpad/hchg_medusa/` (`build_b.py`, `build_c.py`, `notes.py`).

---
## agent result: v2:673e63232460a828e1f2c86e569608cf561bdb13559318c4194b2caa83b8a56d

Both repos are mapped; `statements_C.jsonl`, `mapping_report.json` and `MAPPING_NOTES.md` are written for fastapi and sentry. Sids, count, order, modality, pattern and spans are unchanged from `statements.jsonl`. The B linter reports no pattern or modality errors on the C files, only the expected concept-id-format and one-surface-many-concepts errors.

| | fastapi | sentry |
|---|---|---|
| statements | 72 | 121 |
| term mentions | 325 | 556 |
| exact | 137 | 293 |
| alias | 97 | 175 |
| subtype | 4 | 10 |
| related | 7 | 14 |
| ambiguous | 23 | 13 |
| unmapped mentions | 57 | 51 |
| unmapped concepts (distinct `new:` ids) | 31 | 37 |
| rewritten statements | 23 | 43 |
| candidate selections | 31 | 48 |
| entries added by mapper | 42 | 50 |
| dropped term entries | 0 | 3 |
| statements with an ambiguous mapping | 21 | 13 |
| glossary problems | 12 | 16 |
| decisions (distinct / instances) | 89 / 180 | 128 / 240 |

`glossary_version` is `heldout-v1@sha256:40021f2a…` for fastapi and `heldout-v1@sha256:db67f4cf…` for sentry; both hashes match `VERSION.json`.

**Unmapped concepts**
- **fastapi:** mostly implementation words the normalizer tagged (`Parameter`, `Application`, `Dependant`, `StreamingResponse`, `AssertionError`, `FastApiMarker`, `ConcurrencySlot` and similar). Two are flagged kinds: `LifespanParameterCondition` (permission) and `EarlyExit` (state).
- **sentry:** `PreSaveHook`, `LifecycleTransition`, `TimeSeriesStore`, `AutoResolveInterval`, `Escalation` and similar. Ten are flagged kinds: `StatusSubstatusConsistencyRule`, `RequestValidator`, `ZeroValuedCondition`, `SnoozeCountCondition`, `StoredState`, `StatusUpdateChoices`, `AutoResolveBookkeepingOption`, `ProjectOption`, `AutoResolveCandidate`, `OppositeState`.

**Main glossary problems**
- **fastapi `Dependency`:** the callable/declaration split cannot be applied in 20 statements, where one "dependency" has both a scope and exit code or parameters; all 23 ambiguous mentions in fastapi are either this, bare `scope`, `cache key`, `declaration time` or `application startup`.
- **fastapi aliases that point at the wrong thing:** `request scope` sits on the ambiguous `AsgiScope` but is used for the scope value; `application startup` sits on `ApplicationLifespan` but denotes the `Startup` operation; `saved value`, `limited dependency` and `override` have a kind mismatch with their terms.
- **fastapi `PathOperation`:** two statements say it "returns" or "is called", which is true of `PathOperationFunction`; mapped exact by rule and flagged.
- **sentry upper-case enum words:** `RESOLVED`, `UNRESOLVED`, `IGNORED`, `REGRESSED`, `NEW` collide with the bare overloaded entries under case-insensitive comparison, which forces most of the 43 rewrites. `StatusIgnored` has no enum alias, so its rewrite reads "IGNORED status/FOREVER".
- **sentry aliases containing overloaded words:** `reopened as UNRESOLVED/REGRESSED` and `inferred from the PREVIOUS status` are destroyed by the R7.3 rewrite; the first was left unrewritten in SEN-026.n1.
- **sentry `System`:** its name collides with the controlled-language placeholder "the System", which I did not link. The fastapi placeholder was likewise not linked to `Framework`.
- **sentry `New` and `Resolved`:** the "fresh object" meaning of `new` and the verb use of `resolved` have no candidate term.
- **sentry conflicting terms in use:** `forecast`, `hourly event count` and `status=resolvedInNextRelease`; each mapping carries a `TERM-CONFLICT:` line in `ambiguities`.

**Conventions I had to invent (recorded in `MAPPING_NOTES.md`)**
- Value literals of constants (versions, 422, 7 days, 24 hours, 60 s, 5 seconds, 10 minutes, 1000 per run) are labelled `alias` with a note, because the rules have no label for them.
- `text_b` is present only on rewritten statements; rewritten term entries keep the original in `surface_b`, and every normalizer entry keeps its old id in `b_concept`.
- The three sentry entries for the verb "count … as" were dropped under R7.4 and listed in the report, so those statements have fewer term entries than the original.
- `ambiguous` and conflicting mappings are in each statement's `ambiguities`; `related`, `subtype` and flagged unmapped kinds are tables in the notes.
- "decisions" counts distinct (surface, concept, mapping) triples that carry a judgment note, plus distinct dropped surfaces.

This was one mapper in one pass with no second reader.

Files are in `/home/jeroen/code/protoku/atlas/semantic-modeling-research/experiments/controlled-language/normalized/heldout/`:
- `fastapi/statements_C.jsonl`
- `fastapi/mapping_report.json`
- `fastapi/MAPPING_NOTES.md`
- `sentry/statements_C.jsonl`
- `sentry/mapping_report.json`
- `sentry/MAPPING_NOTES.md`

The generating scripts are in `/tmp/claude-1000/s/129898598010/scratchpad/hmap_fastapi/` (`engine.py`, `fa.py`, `se.py`, `write.py`, `notes.py`).

---
## agent result: v2:79dbb6dfe984f22c6e39f170e261947f3b275fa90366fe13e7575be17d2336f1

**Both repos are normalized: fastapi 12 changes → 33 statements, sentry 12 changes → 53 statements, with B, C and notes written for each.** Step 1 was written in full before `terminology.md` and the glossary were opened. `rules/lint.py` cannot run on these files as a whole (sid shape, no observation records), so I checked with its `classify` / `modality_of` / `check_text` functions plus my own span, surface and relation checks: no errors.

| | fastapi | sentry |
|---|---|---|
| changes (add / modify) | 12 (9 / 3) | 12 (8 / 4) |
| statements | 33 | 53 |
| modality | MUST 28, MUST NOT 4, CAN 1 | MUST 50, MUST NOT 3 |
| confidence (high / medium) | 10 / 23 | 7 / 46 |
| assumptions / ambiguities in B | 30 / 22 | 44 / 29 |
| ambiguities added by mapping in C | 25 | 27 |
| text changed in C | 0 | 15 |
| term mappings | 155 | 223 |
| exact | 70 (45.2%) | 126 (56.5%) |
| alias | 33 (21.3%) | 54 (24.2%) |
| ambiguous | 19 (12.3%) | 7 (3.1%) |
| unmapped | 25 (16.1%) | 17 (7.6%) |
| related | 6 (3.9%) | 19 (8.5%) |
| subtype | 2 (1.3%) | 0 |

Glossary version is `heldout-v1` (fastapi sha `40021f2a…`, sentry sha `db67f4cf…`).

**Statements per change, fastapi**
- K160.a.FA-035: 7 (modify; 0 unchanged / 7 modified / 0 added)
- K064.a.FA-027: 8 (modify; 2 / 2 / 4)
- K087.a.FA-008: 2 (modify; 0 / 2 / 0)
- K096.b.FA-X07: 3
- K017.a.FA-X05, K094.a.FA-X08, K011.a.FA-X01, K096.a.FA-X06, K064.b.FA-X03: 2 each
- K060.a.FA-X04, K160.b.FA-X02, K094.b.FA-X09: 1 each

**Statements per change, sentry**
- K032.a.SEN-030: 14 (modify; 13 / 1 / 0)
- K089.a.SEN-030: 14 (modify; 12 / 2 / 0)
- K054.a.SEN-015: 7 (modify; 1 / 6 / 0)
- K054.b.SEN-005: 3 (modify; 1 / 2 / 0)
- K114.a.SEN-X07, K004.a.SEN-X01: 3 each
- K032.b.SEN-X08, K071.b.SEN-X05, K084.a.SEN-X02: 2 each
- K089.b.SEN-X03, K049.a.SEN-X06, K071.a.SEN-X04: 1 each

**Judgment calls**
- **Status forced to explicit/intended.** Following the task rule, every statement is MUST / MUST NOT / CAN. This flips accepted observed statements even where the sentence is word-for-word unchanged: all 7 of FA-035, FA-008.n2 and SEN-005.n3. Each carries a `STATUS:` assumption.
- **Uncertainty/conflict-derived statements not restated.** A change supplies only `new_claim` and spans must be substrings of it, so FA-035.n8, SEN-030.n15–17 (both SEN-030 changes) and SEN-015.n8–12 have no new partner. They are listed in `old_sids_without_new_partner` on the first statement of each change, neither retired nor judged.
- **Alignment in extra fields.** Because sids are `<change_id>.n<k>`, alignment with the accepted set is in `aligned_old_sid`, `change` (unchanged / modified / added) and `supersedes`.
- **Splits and merges.**
  - FA-027: "logged and discarded" is split, and "This holds for…" is repeated for all four rules, giving 8 statements against 4 accepted.
  - FA-X07: the "because" clause is its own formula statement rather than a rationale; the rationale rule and the atomicity rule conflict here.
  - FA-X01: "kept and handed" stays one statement.
- **Wording choices.** FA-X03 "can" → CAN with a MODALITY flag; "once …" → AFTER (FA-X04) or a WHEN trigger (SEN-X04); "cannot be saved" → MUST NOT with a MODALITY flag; "only if" kept as ONLY IF. Numbers are never converted (144 per day, 600 seconds, 720 hours).
- **Sentry text rewrites in C.** The glossary makes resolved / ignored / unresolved / new / regressed / status / count disambiguation entries, compared case-insensitively. Where the claim selects the stored state I replaced the bare word with the term name (`RESOLVED status`, `IGNORED status`, `NEW substatus`, `issue status`, `hourly event count`, …); the original is in `text_b`. Lower-case "ignored" / "unresolved" (SEN-X02) and "regression" (SEN-X04) were left `ambiguous`.
- **Doubtful aliases.** `generator dependency` → YieldDependency and `auto-resolve work` → AutoResolve are mapped `alias` (a listed name or alias plus a head noun) and flagged.
- **Related-only links.** Unlisted paraphrases got `related`: code after yield, handler, callable, per-project work, sub-state, main state, previous run.

**Main problems**
1. The guide's edit procedure assumes the full observation fields and stable sids; with only `new_claim`, a `modify` cannot carry the uncertainty/conflict-derived statements or side fields.
2. A one-number edit changes most of an observation when the number sits in a shared clause (SEN-015: 6 of 7) or when the status rule flips modality (FA-035: 7 of 7).
3. Term-name rewriting in sentry produces clumsy text ("IGNORED status/UNTIL_ESCALATING", "MUST become NEW substatus"), collides with "literals are copied exactly" and verbatim table cells, and makes unchanged accepted statements differ in `text`.
4. In fastapi, "dependency" is a disambiguation entry, which accounts for 14 of the 19 ambiguous mappings and adds an ambiguity to most statements.
5. Glossary definitions embed values that some changes alter (422, "request", every 10 minutes, 7 days, 24 hours). The constants holding those values have no surface in any claim, so no statement links to them; I mapped by name only and did not judge.
6. `related` mappings hide likely identities (code after yield = exit code, sub-state = substatus) from any tool that ignores `related`.
7. The bare word "request" in fastapi ("once PER request") was left unlinked, although the glossary has `HttpRequest` for exactly that.
8. There is no place for `dropped` / `residual` or new vocabulary lines; new concepts and unmapped proposals are tabled in the notes instead.

Files are in `/home/jeroen/code/protoku/atlas/semantic-modeling-research/experiments/controlled-language/normalized/heldout/changes/`:
- `fastapi/statements_B.jsonl`
- `fastapi/statements_C.jsonl`
- `fastapi/CHANGE_NOTES.md`
- `sentry/statements_B.jsonl`
- `sentry/statements_C.jsonl`
- `sentry/CHANGE_NOTES.md`

---
## agent result: v2:3f95292d1d2ec2b10af9753b1a5679298dab5960ff02aef14cf37f975db70c3b

Both repos are mapped and written: `statements_C.jsonl`, `mapping_report.json` and `MAPPING_NOTES.md` for medusa and redis (the `.md` writes were not refused). Checks passed: same sids, count and order; untouched fields identical; numbers preserved in every rewritten text; `text_b` present exactly where text changed.

| | medusa | redis |
|---|---|---|
| statements | 95 | 91 |
| term mentions (input → output) | 383 → 425 | 298 → 384 |
| added by mapper | 42 | 86 |
| exact | 210 | 169 |
| alias | 84 | 113 |
| subtype | 20 | 4 |
| related | 37 | 33 |
| ambiguous | 20 | 14 |
| unmapped mentions | 54 | 51 |
| unmapped concepts (distinct `new:` ids) | 39 | 23 |
| rewritten statements | 12 | 31 |
| glossary problems | 13 | 10 |
| decisions | 244 | 297 |
| ambiguity entries added | 24 | 28 |

`glossary_version` is `heldout-v1@sha256:<hash>`; both hashes match `VERSION.json` (medusa `a8b44814…`, redis `e744988b…`).

**Rewrites (bare overloaded word → qualified name)**
- **medusa:** `pending` → "order status 'pending'"; `pending_authorization` → "session status pending_authorization" (MED-027.n2–n8); `requires_more` → "session status requires_more" (MED-029.n4); the six webhook actions in MED-037.n2 → "action '…'"; `lock_timeout` / "lock timeout" → "promotion lock timeout" (MED-025.n4, n8).
- **redis:** "expired" → "logically expired" (12 statements); `TTL` → "relative TTL", "expire time", "TTL command" or "non-volatile" depending on what the observation selects; `DEL` → "DEL command"; `EXPIRE` → "EXPIRE command"; "expiry" → "expire time" or "expired-key deletion"; "existing key" → "physically present key" (RED-017 only); the verb "expire" → "reclaim" (RED-025.n5).

**Unmapped concepts**
- **medusa (39):** mostly one-observation attributes and code artefacts (MED-015 field list, `location_id`, `errors[0]`). Flagged for a human by kind: `Caller`, `MinimumPaymentAmount`, `StateWorkflowCompleted`, `ProviderStatus`. Others that keep recurring: `PaymentStatus` (the attribute), `StockLocationPrecondition`, `AuthorizedOrCapturedAmount`, `SpecialErrorType`, `MedusaError` / `NonMedusaError`, `OpCreateOrder`.
- **redis (23):** `ExpireArgument` (seven local surfaces), `LogicalExpiryCheck` (keyIsExpired), `ReadCommand`, `Lookup`, `TtlSettingCommand`, `CycleTimeLimit`, `ReplicaClock`. Flagged by kind: `Masterhost`, `ClusterMode`, `SuppressingServerState`, `ExecutionMode`.
- Section-10 proposal records for all of them are in each `MAPPING_NOTES.md`.

**Glossary problems (main ones)**
- **medusa:**
  - Bare "the workflow" denotes two workflows but is a surface of neither and has no disambiguation entry.
  - `Completed` and `Captured` name a meaning in their definition that has no candidate term (workflow finished; provider-returned status).
  - `SessionStatusAuthorized` is named with the bare word "authorized".
  - `CampaignBudget` folds "usage budget" and "spend budget" into one term although they count differently.
  - "The stock-location precondition" is used in two definitions but has no term.
  - The `payment_status` attribute has no term, only its values.
  - `lock_timeout` is both an alias of the ambiguous entry and the value key of `PromotionLockTimeout`.
  - `StatePaymentNotRequired` has no usable surface.
- **redis:**
  - `Ttl` and `Expire` each name a meaning with no candidate ("has an expire at all"; "command argument").
  - The only logical candidate for "expired" is the conflicting `StateLogicallyExpired`, so every resolved "expired key" inherits an R7.2 flag.
  - There is no term for the logical expiry check although definitions refer to it.
  - `PastExpireDelete` carries aliases that name the check, not the deletion.
  - "active expiry" is a prefix of the switch's aliases, so "active expiry is on" matches two terms.
  - Constants and reply outcomes are only ever mentioned by value, with no value-like alias.
  - There is no slow-cycle term.

**Things to know when reading the counts**
- **`related` is inflated by a gap in the rules.** Section 7(2) forbids calling an unlisted paraphrase an alias, so mentions the term clearly denotes under an unlisted spelling are `related` with a note starting `unlisted-surface:`. That is about 23 of 37 `related` in medusa and 15 of 33 in redis.
- **Inflection was read liberally.** Verb forms of operation names ("complete a cart" for alias `completion`), word-order variants and non-narrowing modifiers ("created order") count as exact/alias, each with a note. Another mapper may draw this line differently.
- **Some surfaces were changed.** Where the normalizer's surface cut through a glossary surface I widened or narrowed it and kept the original in `surface_b`; compound surfaces ("replicas/AOF", "GETEX PERSIST") were split.
- **Three kinds of resolved bare word were not rewritten:** quoted literals ('not expired' in RED-003.n2), formulas that define the word themselves ("now = the per-command time snapshot"), and verbs resolving to a term that is not a candidate of the entry ("a cart is completed").
- **Added entries are not exhaustive.** They cover the glossary concepts I noticed; redis got more because of propagation, `when`/`now` and constants mentioned by value.
- **Flagging:** every `ambiguous` mapping has an `ambiguities` entry, and every exact/alias mapping to a conflicting term has an R7.2 entry unless the statement states the reading. `related` mappings and flagged-kind unmapped mentions are listed as rows in `MAPPING_NOTES.md`.
- **One pass, no second reader.**

Files are in `/home/jeroen/code/protoku/atlas/semantic-modeling-research/experiments/controlled-language/normalized/heldout/`:
- `medusa/statements_C.jsonl`
- `medusa/mapping_report.json`
- `medusa/MAPPING_NOTES.md`
- `redis/statements_C.jsonl`
- `redis/mapping_report.json`
- `redis/MAPPING_NOTES.md`

The decision tables that generated them are in `/tmp/claude-1000/s/129898598010/scratchpad/hmap_medusa/` (`engine.py`, `d_medusa.py`, `d_redis.py`, `gp.py`, `final.py`).

---
## agent result: v2:73acb118e524e5e4e158f43c9f58768ea09c9d251a8844ef29bae7193ae05dba

Both repos are mapped; all three output files per repo were written (the `.md` writes were not refused).

| | calcom | outline |
|---|---|---|
| statements (same sids, count, order) | 76 | 109 |
| term mentions | 255 | 511 |
| exact | 124 | 345 |
| alias | 50 | 56 |
| subtype | 17 | 6 |
| related | 20 | 46 |
| ambiguous | 13 (in 13 statements) | 17 (in 11 statements) |
| unmapped mentions | 31 | 41 |
| unmapped concepts (`new:` ids) | 24 | 25 |
| rewritten statements (`text_b` kept) | 6 | 62 |
| added-by-mapper entries | 23 | 140 |
| glossary problems recorded | 15 | 20 |
| decisions, distinct (instances) | 56 (78) | 132 (343) |

`glossary_version` is `heldout-v1:<sha256>`, checked against `VERSION.json`:
- calcom `heldout-v1:71baee296037a755eed79c69984ab9d7a31594429a1d6951621e757ff0d3f643`
- outline `heldout-v1:404a2c7d2b497ec2d6bb9658b30ef53d71d5302e191a6acba4df97cf5cd0c525`

Checks: only `text`, `terms` and `ambiguities` differ from the input, and original ambiguities are kept with `TERM:` / `TERM-CONFLICT:` entries appended. `rules/lint.py` on the output reports no pattern, modality, span or surface error after the rewrites. Its remaining errors are the variant-B concept-id format check on every term entry, plus, for outline, ten one-concept-per-surface errors on `share`, `trash`, `endpoint`, `30 days` and `number 30`.

**Things that differ from what you might assume**
- `decisions` in the report is the distinct count; `decision_instances` is the per-entry count. I added that split because repeats of one choice (for example the same rewrite in 12 statements) inflated the number.
- Extra fields beyond the requested schema: per term `rev`; per statement `glossary_label` and `glossary_sha256`; in the report `proposals`, `flags`, `flags_by_type`, `unmapped_concepts`, `added_by_mapper` and a few more.
- Compound normalizer surfaces were split (for example "archived document" into archived + document), which is most of outline's 140 added entries.
- Flags for `related`, `subtype`, conflicting-term and unmapped actor/permission mentions are rows in `MAPPING_NOTES.md` and `mapping_report.json`, not `ambiguities` entries. Only `ambiguous` mappings and three conflict cases got statement-level entries.

**calcom**
- Rewrites: `period` to "limit period" and `limit` to "booking-count limit" in CAL-034.n2–n4; `limit` to "future limit" in CAL-033.n3 and n5; "the rolling window" to "the window of period type ROLLING" in CAL-029.n5.
- Left ambiguous: `ROLLING_WINDOW` (4 statements), `time zone` in CAL-028.n3/n4, "Yearly limits", `interval` in CAL-036.n3, and every mention of the undetermined terms `frequency`, `showOptimizedSlots`, `full` and `duration limit`.
- Main glossary problems:
  - `Interval` has no candidate for "time span of a booking", although its definition cites that use.
  - `RollingWindow` candidates are states while the mention is a time window, and one candidate is itself undetermined, so the identifier can never map exact.
  - Elliptical wordings ("booker's zone", "restriction schedule's zone", bare "intersection") are not listed surfaces, so they could only be `related`.
  - Alias "first host timeZone" is narrower than its term.
  - `reservation lifetime` (conflicting) is named in no statement, so the conflict flag cannot fire by matching.
- Unmapped mention needing a human decision by kind: "ownership check" (permission).

**outline**
- Rewrites (62 of 109) come almost entirely from four overloaded entries:
  - `deleted` became "soft-deleted", or "the delete operation is applied to" in the WHEN-clauses of OUT-018 and OUT-035.
  - `restored` became "restored from trash".
  - `published` became "published document" or "share published flag".
  - `documents.empty_trash` became "the empty trash operation" / "empty trash event" (12 statements).
- Left ambiguous: `restore`, `unarchive`, `delete` and `update` in permission statements (OUT-013, OUT-015.n4, OUT-020), where the glossary splits operation from ability and the observations do not; `member` (3 times); "delete attachments" and "restore the pins" (no candidate); "restored" inside a verbatim UI string.
- Main glossary problems:
  - Surfaces collide across terms: "soft-deleted" (state) vs alias "soft delete" (operation); "trash" (entity) vs alias "trashed"; "publish" (operation) vs the overloaded "published"; "share" (entity) vs the share ability.
  - Abilities with no operation term do not own their bare verb, so the ability matrix of OUT-013 yields `related` for some verbs and `ambiguous` for others in one sentence.
  - The real endpoint name `documents.empty_trash` belongs to the disambiguation entry, so the identifier disappears from the rewritten text.
  - The observation's own wording "hourly background task" is not a surface of the trash cleanup task.
  - Aliases narrower or of another kind than their term: "public share link", "children", "revisionId", "permanently destroys".
- Unmapped mentions needing a human decision by kind: web client and server (actors), "policy" (permission).

**Judgment calls another mapper could make differently**
- A mention that clearly denotes a term through an unlisted wording was mapped `related`, not alias, per section 7(2). This is the largest source of `related` in both repos and loses substitutability where identity is not in doubt.
- Pure word-order or apposition variants of a name ("intersection of the two ranges", "restore CONTENT") were labelled exact with a note; the rules do not list word order.
- In OUT-007, `deleted` was resolved to soft-deleted on the argument that a permanently deleted document has no row to reject with 403. A stricter mapper would leave it ambiguous.
- In OUT-014, "delete request" was treated as the bare overloaded word and rewritten to "delete operation request".

Files are in `/home/jeroen/code/protoku/atlas/semantic-modeling-research/experiments/controlled-language/normalized/heldout/`:
- `calcom/statements_C.jsonl`
- `calcom/mapping_report.json`
- `calcom/MAPPING_NOTES.md`
- `outline/statements_C.jsonl`
- `outline/mapping_report.json`
- `outline/MAPPING_NOTES.md`

Scratch scripts that hold every decision: `/tmp/claude-1000/s/129898598010/scratchpad/hmap_calcom/core.py`, `/tmp/claude-1000/s/129898598010/scratchpad/hmap_calcom/calcom.py`, `/tmp/claude-1000/s/129898598010/scratchpad/hmap_calcom/outline.py`.