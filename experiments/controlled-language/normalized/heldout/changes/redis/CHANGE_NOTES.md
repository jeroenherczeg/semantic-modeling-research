# Change normalization notes: redis

Inputs: `input_changes.jsonl` (11 changes: 8 add, 3 modify). Outputs: `statements_B.jsonl` (no glossary), `statements_C.jsonl` (glossary `heldout-v1`, sha256 `e744988bc405fea29eeb9a72238a4527c7c3921ea3de048fdf77b8fa4f935beb`).

## Counts

- changes: 11; statements: 39 (same sids in B and C)
- by change status: new (add) 17, modified 7, unchanged 7, carried 7, added 1
- modified statements by kind: content 4, status-only 3
- patterns: ubiquitous 12, event 11, state 7, formula 3, conditional 2, invariant 2, table 1, non-guarantee 1
- modality: MUST 27, MUST NOT 5, OBSERVED 3, MAY 1, CAN 1, NOT GUARANTEED 1, OBSERVED NOT 1
- confidence B: {'high': 19, 'medium': 20}; C: {'high': 13, 'medium': 26}
- assumptions: 25; ambiguities: 26 in B, 36 in C; statements with `[[ ]]`: 1
- statements whose text differs between B and C (`text_b` present): 2

## Statements per change

| change_id | op | statements | new/modified/added | unchanged | carried |
|---|---|---|---|---|---|
| K163.a.RED-X01 | add | 4 | new 4 | 0 | 0 |
| K016.a.RED-X05 | add | 3 | new 3 | 0 | 0 |
| K151.a.RED-014 | modify | 7 | modified 2, added 1 | 2 | 2 |
| K050.a.RED-X04 | add | 1 | new 1 | 0 | 0 |
| K012.b.RED-X03 | add | 1 | new 1 | 0 | 0 |
| K029.a.RED-X06 | add | 2 | new 2 | 0 | 0 |
| K034.b.RED-X08 | add | 2 | new 2 | 0 | 0 |
| K012.a.RED-021 | modify | 9 | modified 4 | 0 | 5 |
| K034.a.RED-024 | modify | 6 | modified 1 | 5 | 0 |
| K029.b.RED-X07 | add | 3 | new 3 | 0 | 0 |
| K158.a.RED-X02 | add | 1 | new 1 | 0 | 0 |

## Mapping labels (C)

| label | term occurrences | share | occurrences in new/modified/added statements only | share | distinct (surface, concept) |
|---|---|---|---|---|---|
| exact | 54 | 45.4% | 40 | 49.4% | 19 |
| alias | 20 | 16.8% | 10 | 12.3% | 10 |
| subtype | 11 | 9.2% | 11 | 13.6% | 5 |
| related | 4 | 3.4% | 1 | 1.2% | 3 |
| ambiguous | 11 | 9.2% | 8 | 9.9% | 4 |
| unmapped | 19 | 16.0% | 11 | 13.6% | 13 |
| total | 119 | | 81 | | 54 |

**subtype** (to be confirmed by a human):

- `PEXPIRE` -> `redis:expiry:ExpireFamily`: narrowing: the PEXPIRE command, one member of the EXPIRE family (the glossary has terms for EXPIRE and PEXPIREAT but none for PEXPIRE)
- `SET key value EX 0` -> `redis:expiry:SetWithExpire`: narrowing: SET with the option and value 'EX 0' (one input of 'SET with expire option')
- `SET key value PX 0` -> `redis:expiry:SetWithExpire`: narrowing: SET with the option and value 'PX 0' (one input of 'SET with expire option')
- `previous cycle` -> `redis:expiry:ActiveExpireCycle`: narrowing: the 'previous' cycle; whether a fast or a slow cycle is not stated
- `server is still loading the dataset of the server at startup` -> `redis:expiry:StateLoading`: narrowing: loading 'at startup'; 'loading its dataset' is an unlisted paraphrase of the alias 'loading data'. The term's definition says nothing is logically expired by lookups in this state, which is the behavior this claim is about (not judged here)

**related** (to be confirmed by a human):

- `PEXPIRETIME` -> `redis:expiry:ExpireTime`: PEXPIRETIME is the command that reports the expire time (term notes); the statement compares the reported value; the command has no term
- `access` -> `redis:expiry:LazyExpire`: 'removed on access' is the trigger of lazy expiry ('reclamation on access'); bare 'access' has no term
- `nominal duration` -> `redis:expiry:FastCycleDuration`: 'nominal duration of the fast cycle'; the term is defined as 'the nominal time limit of one fast expire cycle'; unlisted phrase, sameness not stated

**ambiguous** (to be confirmed by a human):

- `existing key` -> `redis:expiry:Exists`: 'existing' is the ambiguous word redis:expiry:Exists; candidates: redis:expiry:StateValid, redis:expiry:StatePhysicallyPresent. The key itself is redis:expiry:Key
- `expired key` -> `redis:expiry:Expired`: bare 'expired'; candidates: redis:expiry:StateLogicallyExpired (most likely; itself a conflicting term: strict versus non-strict comparison), redis:expiry:ExpiredKeyDeletion, redis:expiry:ExpiredEvent, redis:expiry:WatchExpiredFlag, redis:expiry:ExpiredKeysStat
- `expired keys` -> `redis:expiry:Expired`: bare 'expired'; candidates: redis:expiry:StateLogicallyExpired (most likely; itself a conflicting term: strict versus non-strict comparison), redis:expiry:ExpiredKeyDeletion, redis:expiry:ExpiredEvent, redis:expiry:WatchExpiredFlag, redis:expiry:ExpiredKeysStat
- `primary` -> `redis:expiry:Primary`: term status ambiguous; candidate: redis:expiry:Master

## Proposals for unmapped mentions (terminology.md section 10)

- `new:redis:expiry:ClientSuppliedAbsoluteExpire` | surfaces: "client-supplied PXAT/PEXPIREAT" | evidence: RED-014 | Candidate definition: an absolute expire given by the client as PXAT or PEXPIREAT. Nearest: redis:expiry:Pexpireat (the command only), redis:expiry:SetWithExpire
- `new:redis:expiry:CycleTimeLimit` | surfaces: "time limit" | evidence: RED-021 | Candidate definition: the time limit of one expire cycle run, on which the run may exit. Nearest: redis:expiry:FastCycleDuration (what the fast cycle's limit equals), redis:expiry:TimeLimitCheckInterval
- `new:redis:expiry:ExecutionMode` | surfaces: "three modes" | evidence: RED-024 | Candidate definition: the three ways a command runs: directly, inside MULTI/EXEC, inside a Lua script. Nearest: redis:expiry:StateNestedExecution (covers two of the three). Kind state: needs human clarification
- `new:redis:expiry:KeyMemory` | surfaces: "memory" | evidence: RED-X05 | Candidate definition: the memory held by an expired key, whose release may be non-blocking. Nearest: redis:expiry:LazyfreeLazyExpire (the setting that decides it)
- `new:redis:expiry:Lookup` | surfaces: "lookup" | evidence: RED-X02 | Candidate definition: a lookup of a key by a command, which reports the key as present or missing. Nearest: redis:expiry:ForceDeleteExpired ('forced-delete lookup', one kind of lookup), redis:expiry:LazyExpire
- `new:redis:expiry:LuaScript` | surfaces: "Lua script" | evidence: RED-024 | Candidate definition: a Lua script inside which commands run (one form of nested execution). Nearest: redis:expiry:StateNestedExecution. Kind state/mode: needs human clarification
- `new:redis:expiry:PttlCommand` | surfaces: "PTTL" | evidence: RED-X07 | Candidate definition: the command PTTL, which returns -2 after the key was removed. Nearest: redis:expiry:TtlCommand, redis:expiry:TtlReplyNoKey (defined for TTL, not PTTL)
- `new:redis:expiry:ScanCommand` | surfaces: "SCAN" | evidence: RED-X08 | Candidate definition: the SCAN command, which encounters keys the caller did not name. Nearest: redis:expiry:TouchesArbitraryKeys (the flag SCAN carries)
- `new:redis:expiry:Script` | surfaces: "scripts" | evidence: RED-X08 | Candidate definition: scripts inside which commands run, as opposed to running directly. Possibly the same as new:redis:expiry:LuaScript ('Lua script' of RED-024); not equated by the claim. Nearest: redis:expiry:StateNestedExecution. Kind state/mode: needs human clarification
- `new:redis:expiry:SetExtraFlag` | surfaces: "extra flags" | evidence: RED-014 | Candidate definition: flags of SET other than the expire option (NX, XX, GET...). Nearest: redis:expiry:SetWithExpire
- `new:redis:expiry:SlowExpireCycle` | surfaces: "latest slow cycle" | evidence: RED-021 | Candidate definition: the slow (non-fast) run of the active expire cycle, whose latest termination reason the header comment refers to. Nearest: redis:expiry:ActiveExpireCycle; the glossary notes say the slow cycle was not minted
- `new:redis:expiry:TtlSettingCommand` | surfaces: "TTL-setting command" | evidence: RED-014 | Candidate definition: any command that sets a key's expire (SET with expire option, SETEX/PSETEX, EXPIRE family, GETEX, RESTORE with a TTL). Nearest: redis:expiry:ExpireFamily, redis:expiry:SetWithExpire, redis:expiry:Setex, redis:expiry:Getex (each a member, none the group)
- `new:redis:expiry:WriteCommand` | surfaces: "write commands" | evidence: RED-024 | Candidate definition: commands whose lookups force deletion of an expired key. Nearest: redis:expiry:ForceDeleteExpired

## New local concept ids in B (not in the accepted `local_vocabulary.jsonl`; that file was not modified)

- `redis/access`: "access"
- `redis/default-effort`: "default effort"
- `redis/expiry-time`: "expiry time"
- `redis/invalid-expire-time-error`: "invalid expire time error"
- `redis/pexpire`: "PEXPIRE"
- `redis/pttl`: "PTTL"
- `redis/scan`: "SCAN"
- `redis/script`: "scripts"
- `redis/server-loading-dataset-at-startup`: "server is still loading the dataset of the server at startup"
- `redis/set`: "SET"

## Judgment calls

1. **Modify = statement set of the new claim plus carried statements.** Statements of the old observation that come from `uncertainty` / `conflicts` (RED-014.n5, n6; RED-021.n5-n9) are carried verbatim with `change: "carried"`, `source_spans: []` and the old spans in `obs_source_spans`. RED-024.n6 has one span in the claim and one in `uncertainty` (its `stated`/observed status); kept `unchanged` with the second span in `obs_source_spans`.
2. **Old numbering kept** (`old_sid`); added statements take the next free number (RED-014.n7).
3. **Status of a modified observation.** RED-021 was inferred/observed; as a proposed change the claim is written explicit/intended (`MUST`, `MUST NEVER`, `MUST EQUAL`). All 4 claim statements are `modified`; only n2 (2x -> 4x) by content, n1, n3, n4 `status-only`. Their `uncertainty_notes` ("Derived from code.") and `source_conflict` were copied unchanged.
4. **RED-021 carried conflict statements.** n8 (header comment: 1x) and n9 keep `conflicts-with` relations to n2 / n1; the carried `source_conflict` text still says "the code enforces 2x the duration" while n2 now says 4x. Not repaired; the CONFLICT ambiguity on n2 says so.
5. **RED-014:** "except GETEX" -> `UNLESS the TTL-setting command is GETEX` on n1; the GETEX clause left the decision table (now 3 cases) and became its own statement n7 with `exception-of` n1, as the exception rule prescribes. Alternative cut: keep a 4-case table with a "verbatim" cell. n7 does not repeat "to replicas and to the AOF" (the clause does not say it). The carried n6 ("client-supplied PXAT/PEXPIREAT without rewriting") and the ELSE ambiguity of n2 were left as they are.
6. **RED-024:** only n2 (`default ... EQUAL no`) is modified; n1's text is identical but its span contains "(default no)" and was updated (`span_updated`).
7. **RED-X01:** four statements (accepted / written / removed at once / reply OK); "at once" kept as wording with TIME and QUANTIFIER flags.
8. **RED-X05:** "at the same moments" has no stated comparison -> `[[at the same moments]]`; "only the release of its memory" split into the negative (n1: timing unchanged) and the positive effect (n3).
9. **RED-X03:** "is allowed to" -> `MAY`; "as long as" -> leading `IF` with MODALITY flag (could be `ONLY IF`); "3 milliseconds after" kept verbatim with BOUNDARY flag.
10. **RED-X04:** `MUST NEVER ... LESS THAN 2 milliseconds after ...` (invariant); "At default effort" written as `WHILE the effort is the default effort` (also in RED-X03).
11. **RED-X08:** "whatever the value of" written as lowercase "regardless of the value of" (precedent MED-025.n7) and read as applying to both effects; two statements (delete, propagate).
12. **RED-X07:** `IN a master,` copied from the accepted RED-009 wording; three statements; "a following PTTL" read as on the same key.
13. **RED-X02:** new concept for "server is still loading its dataset at startup" (not equated with `server is loading data (server.loading)`), SYNONYM flagged.
14. **RED-X06:** two statements (refusal with error; previous value untouched).

## Where the glossary or the terminology rules did not fit

- **Overloaded bare words.** `expired key(s)` -> `ambiguous` (`Expired`; the likely candidate `StateLogicallyExpired` is itself `conflicting`), `existing key` -> `ambiguous` (`Exists`), `primary` -> `ambiguous` (`Primary`). 11 term occurrences; each statement got an `ambiguities` entry (`ambiguities_added_in_c`) and confidence high -> medium where it had been high.
- **`DEL`** is the ambiguous `Del`; "propagate" / "in the replication stream" select `DelCommand`, so the text of the unchanged RED-024.n3 and n5 was changed to "DEL command" (R7.3). This edits a verbatim parenthesis of the accepted statement.
- **Surfaces re-cut:** `SET` -> `SET key value EX 0` / `SET key value PX 0` as `subtype` of `SetWithExpire`; `replicas and to the AOF` split into `Replica` + `Aof`; `command flagged as touching arbitrary keys` narrowed to the alias `touching arbitrary keys` (the flag, not the command); `running estimate of the stale-key fraction` narrowed to the alias `stale-key fraction`.
- **Definitions that embed the behavior under change.** `Getex` ("never propagated verbatim"), `StateLoading` ("nothing is logically expired by lookups in this state"), `LazyexpireNestedArbitraryKeys` (value.default yes), `MinExpireValue` / `SetWithExpire` ("rejects an expire value <= 0"), `LazyfreeLazyExpire`. Mapped by identity, not judged; the tension is quoted in the term note for `Getex` (RED-014.n7), `StateLoading` (RED-X02) and the default of `LazyexpireNestedArbitraryKeys` (RED-024.n2), and only here for `SetWithExpire` / `MinExpireValue` (RED-X01, RED-X06) and `LazyfreeLazyExpire` (RED-X05).
- **`FastCycleMinInterval`** (status `conflicting`, value 2x) is the constant RED-021.n2, RED-X04 and RED-X03 are about, but none of the three texts contains a surface for it (the rule is stated as prose: "within 4x the fast-cycle duration", "2 milliseconds after the start"). It is therefore not linked; only a note on RED-021.n2. A tool that joins statements by term would miss this link.
- **`default effort`** is a listed alias of the setting `ActiveExpireEffort`; the alias means the setting at its default, so the WHILE clause "the effort is the default effort" maps to the setting only.
- **No term for:** SCAN, PEXPIRE (mapped `subtype` of `ExpireFamily`), PTTL (`TtlCommand` / `TtlReplyNoKey` are defined for TTL), PEXPIRETIME (`related` to `ExpireTime`), lookup, Lua script / scripts (two `new:` ids, possibly one concept), the three execution modes, the time limit of a cycle, the slow cycle, TTL-setting command, write commands, extra flags, memory.

## Problems

- Same structural problems as in medusa: no rule for uncertainty/conflict-derived statements on a modify; the explicit/intended status of a change rewrites every modal of a formerly observed observation (RED-021); `lint.py` not runnable on change sids (pattern and modality computed with its `classify` / `modality_of`; other checks by own script); no `observations.jsonl` / `local_vocabulary.jsonl` written.
- The carried statements of RED-021 and RED-014 keep text that the new claim may no longer fit (2x in `source_conflict`; n6 on GETEX-independent pass-through). The normalizer is told not to repair, so the statement set of a modified observation can be internally stale.
- Rules for quantities stated as prose (minimum interval between fast cycles, "removed at once", "at the same moments") give no keyword; three `[[ ]]` / verbatim phrases in the adds.

## Extra fields used

`change_id`, `case_id`, `branch`, `op`; for modify: `change` (modified / added / unchanged / carried), `change_kind` (content / status-only), `old_sid`, `supersedes` (sha256 of the old text), `obs_source_spans` (old spans that are not in `new_claim`), `span_updated`. In C: `text_b`, per term `mapping`, `note`, `concept_b`, `surface_b`, `added_in_c`; `ambiguities_added_in_c`, `confidence_b`, `glossary_version`, `glossary_label`.
