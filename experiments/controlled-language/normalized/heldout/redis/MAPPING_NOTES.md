# Mapping notes: redis (variant C, term mapper)

Glossary pinned: `heldout-v1@sha256:e744988bc405fea29eeb9a72238a4527c7c3921ea3de048fdf77b8fa4f935beb` (frozen; not edited). Rules: `rules/terminology.md` (terminology-rules-v1), FORMAT.md section 3.

Input: 91 statements, 298 term mentions (variant B, no glossary). Output: 91 statements, 384 term mentions (86 added by the mapper).

| mapping | count |
|---|---|
| exact | 169 |
| alias | 113 |
| subtype | 4 |
| related | 33 |
| ambiguous | 14 |
| unmapped | 51 |

Rewritten statements: 31. Unmapped concepts (distinct `new:` ids): 23. Glossary problems: 10. Decisions (judgment calls: every non-automatic label, surface change, split, added entry, text replacement, unmapped): 297. Ambiguity entries added: 28.

## How the rules were applied (decisions of this mapper, not rules)

1. `exact` / `alias` were computed mechanically: surface equals the term's name / a listed alias after lower-casing, dropping quotes, collapsing hyphen/underscore/space and a naive plural strip. Everything else was decided by reading statement, observation and definition.
2. **Unlisted surface, term clearly denotes the mention.** Section 7(2) forbids calling an unlisted paraphrase an alias and says it is "`related` or `unmapped` plus a proposal". Such mentions are mapped `related` with a note starting `unlisted-surface:`. This makes `related` carry two different things (a neighbouring concept, and the same concept under an unlisted spelling); the note prefix separates them. Rule 7(5) says "no term denotes the mention", which is false for these rows: the rules have no label for "same concept, unattested-in-glossary spelling". Recorded as a problem of the rules.
3. Treated as "inflection" (so `exact`/`alias` with a note): verb forms of a nominalised operation name or alias ("complete a cart" for alias `completion`, "reclaim" for alias `reclaimed`), possessive and word-order variants ("quantity of each reservation"), and a name or alias preceded by a modifier that does not narrow the extension ("created order", "individual payment providers"). Two mappers may draw this line differently.
4. Surfaces were widened or narrowed where the normalizer's surface cut through a glossary surface ("status 'pending'" -> "order status 'pending'"); the original is kept in `surface_b`. Compound surfaces naming two terms ("replicas/AOF", "GETEX PERSIST", "active and lazy expiration") were split; the second entry is marked `added-by-mapper`.
5. Text was rewritten only where a bare overloaded word (surface of a disambiguation entry) was resolved to a candidate (R7.3); original in `text_b`. Not rewritten although a candidate was selected: quoted literals ('not expired' in RED-003.n2), formulas that define the word themselves ("now = the per-command time snapshot"), and verb uses that resolve to a term which is not a candidate of the entry.
6. A bare overloaded word was resolved only when the observation's own wording decides (qualifier, value, parallel clause, example). Otherwise `ambiguous` plus an `ambiguities` entry starting `TERM:`.
7. Every `exact`/`alias` mapping to a `conflicting` term got an `ambiguities` entry starting `CONFLICTING-TERM (R7.2)` unless the statement itself states the reading.
8. Unmapped mentions got one `new:` id per concept across the repo; proposals are below. Many are one-observation attributes or code artefacts that 2.2 would leave unglossed.

## Rewritten statements

| sid | before | after |
|---|---|---|
| RED-001.n1 | expired keys | logically expired keys |
| RED-001.n2 | found expired | found logically expired |
| RED-001.n3 | expired keys | logically expired keys |
| RED-001.n4 | 500 ms TTL | 500 ms relative TTL |
| RED-001.n5 | 500 ms TTL | 500 ms relative TTL |
| RED-002.n2 | decide expired ONLY IF | decide logically expired ONLY IF |
| RED-002.n3 | decide not expired ONLY IF now < when, i.e. expired when | decide not logically expired ONLY IF now < when, i.e. logically expired when |
| RED-003.n3 | NEVER be expired | NEVER be logically expired |
| RED-009.n2 | store an expiry | store an expire time |
| RED-009.n4 | a subsequent TTL MUST | a subsequent TTL command MUST |
| RED-009.n6 | as DEL, | as DEL command, |
| RED-009.n8 | the key had no TTL | the key was non-volatile |
| RED-015.n1 | expired keys | logically expired keys |
| RED-015.n2 | drive key expiry | drive expired-key deletion |
| RED-015.n4 | the master's DEL arrives | the master's DEL command arrives |
| RED-017.n1 | consider keys expired | consider keys logically expired |
| RED-017.n2 | past the TTL of the key | past the expire time of the key |
| RED-017.n2 | the existing key | the physically present key |
| RED-017.n3 | past the TTL of the key | past the expire time of the key |
| RED-017.n3 | the existing key | the physically present key |
| RED-024.n3 | expired keys | logically expired keys |
| RED-024.n3 | (no DEL in the replication stream) | (no DEL command in the replication stream) |
| RED-024.n4 | expired keys | logically expired keys |
| RED-024.n5 | propagate DEL in | propagate the DEL command in |
| RED-025.n5 | MUST expire the keys | MUST reclaim the keys |
| RED-029.n2 | only if a TTL was actually removed | only if an expire time was actually removed |
| RED-029.n2 | => DEL or UNLINK | => DEL command or UNLINK |
| RED-029.n2 | a new expiry was set | a new expire time was set |
| RED-029.n4 | remove the TTL (TTL -1) | remove the expire time (TTL command -1) |
| RED-031.n1 | was not expired at WATCH time | was not logically expired at WATCH time |
| RED-031.n4 | WHEN EXPIRE is called | WHEN the EXPIRE command is called |
| RED-031.n5 | WHEN EXPIRE is called | WHEN the EXPIRE command is called |
| RED-034.n1 | (as DEL) | (as DEL command) |
| RED-034.n2 | as DEL. | as DEL command. |
| RED-035.n2 | the TTL of a key reaches zero | the relative TTL of a key reaches zero |
| RED-035.n6 | expired keys | logically expired keys |

## Flagged for human clarification (section 7)

Every `ambiguous` mapping, every mapping to a `conflicting` term, every `related` mapping, and every `unmapped` mention of kind setting/constant/state/actor/permission. Grouped by (label, concept, surface, reason).

| label | concept | surface | sids | reason |
|---|---|---|---|---|
| alias | `redis:expiry:StateLogicallyExpired` | logically expired keys | RED-001.n1, RED-001.n3, RED-015.n1, RED-024.n3, RED-024.n4, RED-035.n6 | maps to conflicting term |
| alias | `redis:expiry:StateLogicallyExpired` | expired | RED-003.n2 | maps to conflicting term (reading stated by the statement) |
| alias | `redis:expiry:StateLogicallyExpired` | logically expired key | RED-015.n3, RED-015.n4 | maps to conflicting term |
| alias | `redis:expiry:StateLogicallyExpired` | logical expiry | RED-015.n5 | maps to conflicting term |
| ambiguous | `redis:expiry:Exists` | existing key | RED-002.n7 | bare overloaded 'existing' (redis:expiry:Exists): candidates redis:expiry:StatePhysicallyPresent (most likely: stored, and treated as valid by the lookup) and redis:expiry:StateValid; RED-002 itself does not say |
| ambiguous | `redis:expiry:Expire` | explicit EXPIRE/GETEX/SET | RED-035.n4, RED-035.n5 | compound 'explicit EXPIRE/GETEX/SET'; bare overloaded 'EXPIRE': candidates redis:expiry:ExpireCommand and redis:expiry:ExpireFamily (the definition of the del keyspace event says 'EXPIRE-family'); GETEX and SET are tagged separately |
| ambiguous | `redis:expiry:Expire` | expires | RED-035.n8 | bare overloaded verb 'expires' in the documentation quote: candidates redis:expiry:StateLogicallyExpired (TTL elapsed; reached via redis:expiry:Expired) and redis:expiry:ExpiredKeyDeletion (key reclaimed) |
| ambiguous | `redis:expiry:FastCycleDuration` | nominal duration | RED-021.n6, RED-021.n7 | 'nominal duration of the fast cycle' is not a listed surface; candidates: redis:expiry:FastCycleDuration (its definition says 'nominal time limit') or a distinct unglossed quantity |
| ambiguous | `redis:expiry:Now` | now | RED-002.n5, RED-002.n6, RED-002.n7 | bare overloaded 'now' in 'now == when exactly': candidates redis:expiry:CommandTimeSnapshot and redis:expiry:RealTime; the clock differs per code path |
| ambiguous | `redis:expiry:Primary` | primary | RED-014.n3 | surface equals the name of an ambiguous (undetermined) term; candidate redis:expiry:Master |
| ambiguous | `redis:expiry:Ttl` | TTL | RED-025.n2, RED-025.n3, RED-025.n5, RED-025.n6 | bare overloaded 'TTL' in 'TTL elapses/elapsed': candidates redis:expiry:RelativeTtl (remaining time reaches zero) and redis:expiry:ExpireTime (the expire time passes); the corpus also says timestamps 'elapse' (RED-029), so the verb does not select |
| exact | `redis:expiry:StateLogicallyExpired` | logically expired | RED-001.n2, RED-017.n1, RED-031.n1, RED-031.n2, RED-031.n3 | maps to conflicting term |
| exact | `redis:expiry:StateLogicallyExpired` | logically expired | RED-002.n2, RED-002.n3, RED-003.n3 | maps to conflicting term (reading stated by the statement) |
| related | `redis:expiry:ActiveExpireCycle` | active and lazy expiration | RED-025.n1 | unlisted-surface: 'active ... expiration' is not a listed surface (aliases are 'active expire', 'active expiry', 'active cycle'); the definition fits ('returns immediately while expire actions are paused') |
| related | `redis:expiry:Aof` | AOF reload | RED-029.n4 | 'AOF reload': replaying the AOF; an operation on the term's entity (the definition says 'replayed on reload') |
| related | `redis:expiry:ClientPause` | CLIENT UNPAUSE | RED-025.n5, RED-025.n6 | CLIENT UNPAUSE is the command that ends the pause; named in the definition of CLIENT PAUSE but a different command |
| related | `redis:expiry:ExpireTime` | resulting absolute time | RED-009.n1, RED-009.n2, RED-009.n3, RED-009.n4, RED-009.n5, RED-009.n6, RED-009.n7, RED-009.n8, RED-009.n9 | unlisted-surface: 'resulting absolute time' is not a listed surface; it is the expire time the command would set ('when'), which is not stored because the key is deleted |
| related | `redis:expiry:ExpireTime` | PEXPIRETIME | RED-014.n3 | PEXPIRETIME is the command that reports a key's absolute expire time; a command, not the attribute, and not a listed surface |
| related | `redis:expiry:ExpiredKeyDeletion` | actually deleted because of expiry | RED-035.n1 | unlisted-surface: 'actually deleted because of expiry' is not a listed surface (alias: 'deletion of a key due to expiry'); the definition fits. The bare word 'expiry' inside it is left as written |
| related | `redis:expiry:FastCycleMinInterval` | 2x the fast-cycle duration | RED-021.n2 | unlisted-surface: '2x the fast-cycle duration' is reading A (code) of the conflicting term 'fast-cycle minimum interval'; not a listed surface |
| related | `redis:expiry:FastCycleMinInterval` | the same amount of time (1x duration) | RED-021.n8 | unlisted-surface: 'the same amount of time (1x duration)' is reading B (header comment) of the conflicting term 'fast-cycle minimum interval'; not a listed surface |
| related | `redis:expiry:LazyExpire` | lazy access | RED-035.n1 | unlisted-surface: 'lazy access' is not a listed surface; the definition ('reclamation on access') fits |
| related | `redis:expiry:MasterClient` | CLIENT_MASTER exemption | RED-017.n4 | 'the CLIENT_MASTER exemption' is the rule stated in the term's definition (keys are never considered expired while a master-client command executes); a rule, not the actor |
| related | `redis:expiry:MaxExpireSeconds` | LLONG_MAX/1000 | RED-012.n1 | unlisted-surface: 'LLONG_MAX/1000' is the constant's value; not a listed surface |
| related | `redis:expiry:MinExpireValue` | <= 0 | RED-012.n1 | unlisted-surface: '<= 0' is the bound the constant defines (values <= 0 rejected); not a listed surface |
| related | `redis:expiry:PastExpireDelete` | delete the key immediately | RED-009.n1, RED-009.n8 | unlisted-surface: 'delete the key immediately' is not a listed surface (alias: 'delete now'); the WHEN clause plus this action is the term's definition |
| related | `redis:expiry:PastExpireDelete` | delete the key | RED-029.n3 | unlisted-surface: 'delete the key' after an elapsed EXAT/PXAT timestamp is the GETEX case of the term's definition; not a listed surface |
| related | `redis:expiry:Pexpireat` | client-supplied PXAT/PEXPIREAT | RED-014.n6 | 'client-supplied PXAT/PEXPIREAT' covers both a SET ... PXAT option and a PEXPIREAT command sent by the client; the term is only the PEXPIREAT command |
| related | `redis:expiry:SetWithExpire` | SET | RED-035.n4, RED-035.n5 | unlisted-surface: bare 'SET' with an already-past time is not a listed surface of 'SET with expire option' |
| related | `redis:expiry:StaleEstimateWeight` | 0.05 | RED-021.n4 | unlisted-surface: '0.05' is the constant's value in the formula; not a listed surface |
| related | `redis:expiry:StateClientsPaused` | pause check | RED-025.n7 | the check in expireIfNeeded for the pause; a code branch, not the state (cf. redis:expiry:PauseActionExpire, the action it tests) |
| related | `redis:expiry:TimeLimitCheckInterval` | EVERY 16 iterations | RED-021.n5 | unlisted-surface: 'EVERY 16 iterations' is the constant's value; not a listed surface |
| related | `redis:expiry:TtlReplyNoExpire` | -1 | RED-029.n4 | unlisted-surface: '-1' is the reply the term defines (TTL command returns -1 after GETEX PERSIST); not a listed surface |
| related | `redis:expiry:TtlReplyNoKey` | return -2 | RED-009.n4 | unlisted-surface: 'return -2' is not a listed surface; the definition is 'the TTL command returns -2' |
| related | `redis:expiry:Watch` | WATCH time | RED-031.n1 | 'WATCH time': the moment WATCH was issued; a point in time, not the operation |
| unmapped | `new:redis:expiry:ClusterMode` | cluster mode | RED-017.n4 | unmapped setting: needs a human decision whether to mint |
| unmapped | `new:redis:expiry:ExecutionMode` | three modes | RED-024.n5 | unmapped state: needs a human decision whether to mint |
| unmapped | `new:redis:expiry:Masterhost` | server.masterhost | RED-017.n4 | unmapped setting: needs a human decision whether to mint |
| unmapped | `new:redis:expiry:SuppressingServerState` | two server states | RED-003.n1 | unmapped state: needs a human decision whether to mint |

Subtype narrowings that occur in two or more observations: none.

Cases where two terms matched one surface: see notes containing "two terms matched" in `statements_C.jsonl` (RED-001.n4, RED-001.n5, RED-017.n1, RED-029.n4).

## Proposals for unmapped concepts (section 10)

- `{"proposed_id": "new:redis:expiry:ReclamationMechanism", "kind": "operation", "definition": "One of the two independent mechanisms by which expired keys are reclaimed: lazily on access, or by the background active expire scan (RED-001).", "surfaces": ["two independent mechanisms"], "evidence": ["RED-001"], "nearest_terms": "nearest: LazyExpire and ActiveExpireCycle (the two members), ExpiredKeyDeletion (what both perform)", "question": "mint only if 2.2 is met (occurs in 1 observation(s))"}`
- `{"proposed_id": "new:redis:expiry:KeyAccess", "kind": "operation", "definition": "An access to a key by a client; the active expire scan runs without any (RED-001).", "surfaces": ["client access"], "evidence": ["RED-001"], "nearest_terms": "nearest: Client (the actor), LazyExpire (what an access may trigger)", "question": "mint only if 2.2 is met (occurs in 1 observation(s))"}`
- `{"proposed_id": "new:redis:expiry:ReadCommand", "kind": "operation", "definition": "A read / read command (MGET, GET, EXISTS, PFCOUNT) that touches a key and treats a logically expired key as absent (RED-001, RED-015, RED-025).", "surfaces": ["read", "read commands", "reads"], "evidence": ["RED-001", "RED-015", "RED-025"], "nearest_terms": "nearest: LazyExpire (triggered by access), Client", "question": "mint only if 2.2 is met (occurs in 3 observation(s))"}`
- `{"proposed_id": "new:redis:expiry:BoundaryComparison", "kind": "operation", "definition": "The comparison (strict or non-strict) by which a code path decides whether an expire time is already past (RED-002).", "surfaces": ["boundary comparisons"], "evidence": ["RED-002"], "nearest_terms": "nearest: StateLogicallyExpired (whose two readings are these comparisons)", "question": "mint only if 2.2 is met (occurs in 1 observation(s))"}`
- `{"proposed_id": "new:redis:expiry:ExpiryDecisionSite", "kind": "entity", "definition": "One of the three places in the code that decide 'is this expiry time already past': the lazy/logical check, the active cycle, the command-time check (RED-002).", "surfaces": ["three places"], "evidence": ["RED-002"], "nearest_terms": "nearest: LazyExpire, ActiveExpireCycle, PastExpireDelete", "question": "mint only if 2.2 is met (occurs in 1 observation(s))"}`
- `{"proposed_id": "new:redis:expiry:LogicalExpiryCheck", "kind": "operation", "definition": "The lazy/logical expiry check (keyIsExpired): decides expired only if now > when on the per-command time snapshot; returns 'not expired' for every key while loading or while allow_access_expired is set (RED-002, RED-003).", "surfaces": ["keyIsExpired", "lazy/logical check (keyIsExpired)", "logical expiry checks"], "evidence": ["RED-002", "RED-003"], "nearest_terms": "nearest: StateLogicallyExpired (the state the check decides; alias 'logical expiry'; different kind), LazyExpire (alias expireIfNeeded is a different function); AllowAccessExpired's definition says 'the logical expiry check'", "question": "mint only if 2.2 is met (occurs in 2 observation(s))"}`
- `{"proposed_id": "new:redis:expiry:Lookup", "kind": "operation", "definition": "A key lookup performed by a command, which applies the expiry check (RED-002; also 'lookups that force deletion' in RED-024/025).", "surfaces": ["lookup"], "evidence": ["RED-002"], "nearest_terms": "nearest: ForceDeleteExpired (name 'forced-delete lookup' is a kind of lookup), StateValid", "question": "mint only if 2.2 is met (occurs in 1 observation(s))"}`
- `{"proposed_id": "new:redis:expiry:SuppressingServerState", "kind": "state", "definition": "One of the two server states in which logical expiry checks are suppressed: loading data, or allow_access_expired set (RED-003).", "surfaces": ["two server states"], "evidence": ["RED-003"], "nearest_terms": "nearest: StateLoading (a state) and AllowAccessExpired (classed as attribute)", "question": "must be decided by a human (kind state)"}`
- `{"proposed_id": "new:redis:expiry:ExpireArgument", "kind": "quantity", "definition": "The expire value a client supplies to a command (relative or absolute, seconds or milliseconds), before it is stored as an expire time (RED-009, RED-012, RED-029, RED-035).", "surfaces": ["EXAT/PXAT timestamp", "EXPIREAT/PEXPIREAT timestamp", "already-past time", "expire value", "second-unit value", "zero and negative values"], "evidence": ["RED-009", "RED-012", "RED-029", "RED-035"], "nearest_terms": "nearest: RelativeTtl (covers supplied relative durations only), ExpireTime (the stored result), MinExpireValue and MaxExpireSeconds (its bounds); Expire names 'a command argument' as a meaning without a candidate", "question": "mint only if 2.2 is met (occurs in 4 observation(s))"}`
- `{"proposed_id": "new:redis:expiry:ExpireGenericCommand", "kind": "operation", "definition": "expireGenericCommand: the code path of an EXPIRE-family command (RED-009).", "surfaces": ["expireGenericCommand"], "evidence": ["RED-009"], "nearest_terms": "nearest: ExpireFamily (the commands it implements)", "question": "mint only if 2.2 is met (occurs in 1 observation(s))"}`
- `{"proposed_id": "new:redis:expiry:TtlSettingCommand", "kind": "operation", "definition": "Any command that sets a TTL (SET with an expire option, SETEX/PSETEX, EXPIRE family, GETEX with an expire option, RESTORE with a TTL); propagated with an absolute millisecond timestamp (RED-014).", "surfaces": ["TTL-setting command"], "evidence": ["RED-014"], "nearest_terms": "nearest: ExpireFamily, SetWithExpire, Setex, Getex (members)", "question": "mint only if 2.2 is met (occurs in 1 observation(s))"}`
- `{"proposed_id": "new:redis:expiry:SetExtraFlag", "kind": "attribute", "definition": "Extra flags of SET (NX, XX, GET...) that are stripped when the command is rewritten for propagation (RED-014).", "surfaces": ["extra flags"], "evidence": ["RED-014"], "nearest_terms": "nearest: SetWithExpire", "question": "mint only if 2.2 is met (occurs in 1 observation(s))"}`
- `{"proposed_id": "new:redis:expiry:ReplicaClock", "kind": "quantity", "definition": "The replica's own clock, against which the replica evaluates logical expiry (RED-015, RED-017).", "surfaces": ["clock of the replica", "replica's clock"], "evidence": ["RED-015", "RED-017"], "nearest_terms": "nearest: CommandTimeSnapshot, RealTime (not stated which the replica's clock is)", "question": "mint only if 2.2 is met (occurs in 2 observation(s))"}`
- `{"proposed_id": "new:redis:expiry:ClockSkew", "kind": "quantity", "definition": "Clock skew between master and replica; no stated rule was found (RED-015).", "surfaces": ["clock skew"], "evidence": ["RED-015"], "nearest_terms": "nearest: ReplicaClock (new: proposal)", "question": "mint only if 2.2 is met (occurs in 1 observation(s))"}`
- `{"proposed_id": "new:redis:expiry:ReplicatedWrite", "kind": "operation", "definition": "A write command delivered from the master to a replica over the replication link (RED-017).", "surfaces": ["replicated write"], "evidence": ["RED-017"], "nearest_terms": "nearest: MasterClient (its source), ReplicationStream", "question": "mint only if 2.2 is met (occurs in 1 observation(s))"}`
- `{"proposed_id": "new:redis:expiry:Masterhost", "kind": "setting", "definition": "server.masterhost: when set, the CLIENT_MASTER exemption applies (RED-017).", "surfaces": ["server.masterhost"], "evidence": ["RED-017"], "nearest_terms": "nearest: Replica (a server with masterhost set, not stated)", "question": "must be decided by a human (kind setting)"}`
- `{"proposed_id": "new:redis:expiry:ClusterMode", "kind": "setting", "definition": "Cluster mode enabled: the other condition under which the CLIENT_MASTER exemption applies (RED-017).", "surfaces": ["cluster mode"], "evidence": ["RED-017"], "nearest_terms": "nearest: none (the context lists cluster slot import as outside)", "question": "must be decided by a human (kind setting)"}`
- `{"proposed_id": "new:redis:expiry:CycleTimeLimit", "kind": "quantity", "definition": "The time limit of an expire cycle; for a fast cycle it equals the fast-cycle duration and is checked only every 16 iterations (RED-021).", "surfaces": ["time limit"], "evidence": ["RED-021"], "nearest_terms": "nearest: FastCycleDuration (the fast cycle's limit value; the time limit of 'the previous cycle' may be another cycle's), TimeLimitCheckInterval", "question": "mint only if 2.2 is met (occurs in 1 observation(s))"}`
- `{"proposed_id": "new:redis:expiry:LuaScript", "kind": "entity", "definition": "A Lua script inside which a command runs (one form of nested execution) (RED-024).", "surfaces": ["Lua script"], "evidence": ["RED-024"], "nearest_terms": "nearest: StateNestedExecution", "question": "mint only if 2.2 is met (occurs in 1 observation(s))"}`
- `{"proposed_id": "new:redis:expiry:ExecutionMode", "kind": "state", "definition": "One of the 'three modes' in which a command runs: inside MULTI/EXEC, inside a Lua script, or directly (RED-024).", "surfaces": ["three modes"], "evidence": ["RED-024"], "nearest_terms": "nearest: StateNestedExecution (covers two of the three)", "question": "must be decided by a human (kind state)"}`
- `{"proposed_id": "new:redis:expiry:WriteCommand", "kind": "operation", "definition": "A write command; its lookups force deletion of a logically expired key (RED-024, RED-025).", "surfaces": ["write commands"], "evidence": ["RED-024"], "nearest_terms": "nearest: ForceDeleteExpired (the lookup flag associated with write commands)", "question": "mint only if 2.2 is met (occurs in 1 observation(s))"}`
- `{"proposed_id": "new:redis:expiry:Flushdb", "kind": "operation", "definition": "The FLUSHDB command; does not abort EXEC for a watched key that was already logically expired at WATCH time (RED-031).", "surfaces": ["FLUSHDB"], "evidence": ["RED-031"], "nearest_terms": "nearest: Watch, ExecAborted", "question": "mint only if 2.2 is met (occurs in 1 observation(s))"}`
- `{"proposed_id": "new:redis:expiry:KeyMemory", "kind": "entity", "definition": "The memory of a key deleted because of expiry, released in a non-blocking way when lazyfree-lazy-expire is yes (RED-034).", "surfaces": ["memory"], "evidence": ["RED-034"], "nearest_terms": "nearest: LazyfreeLazyExpire", "question": "mint only if 2.2 is met (occurs in 1 observation(s))"}`

## Glossary problems found while mapping

- `redis:expiry:Ttl`: Definition names the meaning 'the key has an expire at all' ('had no TTL', 'removes the TTL') but no may_mean candidate carries it (StateNonVolatile is not a candidate). Resolved to StateNonVolatile (RED-009.n8, equated by the observation) and to ExpireTime (RED-029). (sids: RED-009.n8, RED-029.n2, RED-029.n4)
- `redis:expiry:Expire`: Definition names the meaning 'a command argument (an expire value <= 0)' but has no candidate, and no term exists for the value a client supplies; seven local surfaces map to the proposal new:redis:expiry:ExpireArgument. (sids: RED-012.n1, RED-012.n2, RED-012.n3, RED-009.n1, RED-029.n2, RED-035.n4)
- `redis:expiry:StateLogicallyExpired`: The only logical-state candidate of bare 'expired' is a conflicting term, so every disambiguated 'expired key' inherits an R7.2 flag even where the boundary millisecond is irrelevant. No separate term exists for the logical expiry check (keyIsExpired), although AllowAccessExpired, StateLoading and this term's definition refer to it. (sids: RED-001.n1, RED-001.n2, RED-001.n3, RED-015.n1, RED-015.n5, RED-017.n1, RED-024.n3, RED-024.n4, RED-031.n1, RED-031.n2, RED-031.n3, RED-035.n6, RED-002.n2, RED-003.n1, RED-003.n2)
- `redis:expiry:PastExpireDelete`: Aliases 'checkAlreadyExpired' and 'already expired' name the check and its verdict, not the deletion operation the term defines (kind mismatch; StateLoading's definition treats the check as separate). (sids: RED-002.n4)
- `redis:expiry:ActiveExpireCycle`: Alias 'active expiry' is a prefix of ActiveExpireEnabled's aliases 'active expiry on' / 'active expiry disabled': 'active expiry is on' matches both terms. 'active expiration' (RED-025 claim) is attested but not an alias. (sids: RED-001.n4, RED-001.n5, RED-031.n1, RED-025.n1)
- `redis:expiry:StaleKeyEstimate`: Alias 'stale-key fraction' names the measured fraction, the term the running estimate of it; RED-021 says 'running estimate of the stale-key fraction'. (sids: RED-021.n1)
- `redis:expiry:FastExpireCycle`: No term for the slow cycle or for a generic 'cycle time limit'; 'the previous cycle' and 'the latest slow cycle' can only be mapped as subtypes of ActiveExpireCycle. (sids: RED-021.n1, RED-021.n9, RED-021.n3, RED-021.n5)
- `redis:expiry:MasterClient`: 'client flagged CLIENT_MASTER' contains the name of redis:expiry:Client, which is distinct_from MasterClient; a tool matching surfaces would tag both. (sids: RED-017.n1)
- `redis:expiry:Exists`: 'existing key' in RED-002 is not covered by evidence of the entry; RED-002 does not select a candidate. (sids: RED-002.n7)
- `redis:expiry:MinExpireValue`: Constants are mentioned by value, never by name, and have no value-like alias: MinExpireValue ('<= 0'), MaxExpireSeconds ('LLONG_MAX/1000'), StaleEstimateWeight ('0.05'), TimeLimitCheckInterval ('every 16 iterations'), FastCycleMinInterval ('2x' / '1x'), TtlReplyNoKey ('-2'), TtlReplyNoExpire ('-1'). All forced to `related`. Other attested surfaces missing: LazyExpire ('lazy access'), PastExpireDelete ('deletes the key immediately'), ExpiredKeyDeletion ('actually deleted because of expiry'), SetWithExpire (bare 'SET'). (sids: RED-012.n1, RED-021.n2, RED-021.n4, RED-021.n5, RED-021.n8, RED-009.n1, RED-009.n4, RED-009.n8, RED-029.n3, RED-029.n4, RED-035.n1, RED-035.n4, RED-035.n5)

## Honest limits

- One mapper, one pass; no second reader checked the non-exact decisions.
- Added entries (`added-by-mapper`) cover the glossary concepts I noticed; coverage is not exhaustive (for example recurring verbs like "is created", "delete") and not every statement of an observation got the same additions.
- Rewrites that replace a bare word by a qualified name make sentences heavier ("in session status pending_authorization"); modality, conditions, numbers and structure were kept (checked mechanically for numbers and upper-case keywords).
- Where the disambiguation entry lists a meaning without a candidate, I either picked the term the observation equates it with or minted a `new:` id; both are recorded above.

