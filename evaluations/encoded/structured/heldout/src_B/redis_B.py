from _dsl import *

# Redis key expiry (held-out sample B: 15 observations). Hand-encoded, frozen representation.
CMD = "call:command"                      # a client command is executed; the command is the condition cmd.name
LOOKUP = "event:key_lookup"               # a command looks a key up (lazy-expiry decision point)
CYCLE = "job:activeExpireCycle"           # background active-expire scan
EXPDEL = "event:key_expired_deletion"     # a key is physically deleted because of expiry (lazy or active)
TTL_ELAPSED = "time:key.ttl_elapsed"
EXPIRE_FAMILY = "cmd.name in ['EXPIRE', 'PEXPIRE', 'EXPIREAT', 'PEXPIREAT']"
PAST = "req.expire_at <= clock.command_snapshot"

# ---------------------------------------------------------------- RED-001
term("RED-001.ae", "debug.active_expire", "config", "bool", default=True,
     gloss="debug switch: DEBUG SET-ACTIVE-EXPIRE 0|1")
term("RED-001.stored", "key.stored", "predicate", "bool",
     gloss="physically present in the keyspace and counted by DBSIZE, whether or not logically expired",
     rel=[rel("contrasts", "RED-002.lazy")])
rule("RED-001.lazy", on=LOOKUP, actor="client", if_=["key.expired"],
     then=[delete("key"), emit(EXPDEL)], label="lazy expiry: reclaimed when accessed and found expired", ev=[0, 2])
rule("RED-001.active", on=CYCLE, actor="system", if_=["debug.active_expire == true", "key.expired"],
     then=[delete("key", timing="eventually"), emit(EXPDEL)],
     not_required=["key.accessed_by_client"], label="active expiry: background scan, no client access", ev=[0, 1, 3])
rule("RED-001.off", on=CYCLE, actor="system", if_=["debug.active_expire == false"],
     then=[delete("key", neg=True)], label="active expiry disabled: nothing reclaimed in background", ev=[2])
rule("RED-001.dbsize", on=CMD, if_=["cmd.name == 'DBSIZE'"],
     then=[respond(body="count_where(db.keys, key.stored)",
                   note="counts keys that are logically expired but not yet reclaimed")],
     label="DBSIZE counts stored keys, expired or not", ev=[2])
cons("RED-001.two", "ordering", mod="not_guaranteed", seq=[TTL_ELAPSED, EXPDEL],
     note="physical deletion time is decoupled from logical expiry time; two independent mechanisms reclaim")
example("RED-001.e1", of="RED-001.active",
        given={"debug.active_expire": True, "keys.count": 3, "key.ttl_ms": 500, "key.accessed_by_client": False},
        expect={"dbsize": 0}, ev=[1], note="test polls 20 x 100 ms; not a bound")
example("RED-001.e2", of="RED-001.off",
        given={"debug.active_expire": False, "keys.count": 3, "key.ttl_ms": 500, "elapsed_ms": 1000},
        expect={"dbsize": 3}, ev=[2])
example("RED-001.e3", of="RED-001.lazy",
        given={"debug.active_expire": False, "keys.count": 3, "key.ttl_ms": 500, "elapsed_ms": 1000,
               "cmd.name": "MGET"}, expect={"dbsize": 0}, ev=[2], note="after e2: the MGET read touches the 3 keys")

# ---------------------------------------------------------------- RED-002
term("RED-002.who", "expiry.evaluator", "entity", "enum", values=["lookup", "active_cycle", "command_time"],
     gloss="which code path decides 'is this expiry time already past'", obs=["RED-002", "RED-003", "RED-017"])
term("RED-002.snap", "clock.command_snapshot", "state", "number", unit="ms",
     gloss="per-command time snapshot (commandTimeSnapshot())", obs=["RED-002", "RED-009"])
term("RED-002.real", "clock.mstime", "state", "number", unit="ms",
     gloss="real clock read inside the active cycle (mstime())")
defn("RED-002.lazy", "key.expired", "clock.command_snapshot > key.expire_at", if_=["expiry.evaluator == 'lookup'"],
     label="lookup: strictly greater", ev=[0], obs=["RED-002", "RED-001"])
defn("RED-002.active", "key.expired", "clock.mstime >= key.expire_at", if_=["expiry.evaluator == 'active_cycle'"],
     rel=[rel("contrasts", "RED-002.lazy")], label="active cycle: at-or-after, real clock", ev=[1, 3],
     note="code form: not expired only if now < when")
defn("RED-002.cmd", "key.expired", "req.expire_at <= clock.command_snapshot",
     if_=["expiry.evaluator == 'command_time'"], rel=[rel("contrasts", "RED-002.lazy")],
     label="EXPIRE/SET/GETEX with past time: when <= snapshot", ev=[2],
     note="here the tested time is the requested expiry, not a stored one")
example("RED-002.e1", of="RED-002.lazy",
        given={"expiry.evaluator": "lookup", "clock.command_snapshot": 1000, "key.expire_at": 1000},
        expect={"key.expired": False}, note="at exactly now == when a lookup still treats the key as valid")
example("RED-002.e2", of="RED-002.active",
        given={"expiry.evaluator": "active_cycle", "clock.mstime": 1000, "key.expire_at": 1000},
        expect={"key.expired": True}, note="at exactly now == when the active cycle may delete the key")
example("RED-002.e3", of="RED-002.cmd",
        given={"expiry.evaluator": "command_time", "clock.command_snapshot": 1000, "req.expire_at": 1000},
        expect={"key.expired": True}, note="EXPIREAT to exactly now deletes the key")
sides("RED-002",
      side("code:keyIsExpired", "strict comparison on the command time snapshot", field="comparison",
           value="clock.command_snapshot > key.expire_at", ev=0),
      side("code:activeExpireCycleTryExpire", "non-strict comparison on the real clock", field="comparison",
           value="clock.mstime >= key.expire_at", ev=1),
      side("code:checkAlreadyExpired", "non-strict comparison on the command time snapshot", field="comparison",
           value="req.expire_at <= clock.command_snapshot", ev=2))

# ---------------------------------------------------------------- RED-003
term("RED-003.loading", "server.loading", "state", "bool", gloss="server is loading data")
term("RED-003.aae", "server.allow_access_expired", "state", "bool", gloss="global flag; who sets it was not traced")
defn("RED-003.sup", "key.expired", "false",
     if_=["expiry.evaluator == 'lookup'", "server.loading or server.allow_access_expired"],
     rel=[rel("exception_of", "RED-002.lazy")], label="nothing is expired while loading / flag set")
defn("RED-003.noexp", "key.expired", "false", if_=["expiry.evaluator == 'lookup'", "key.expire_at < 0"],
     rel=[rel("exception_of", "RED-002.lazy")], label="key without expire is never expired",
     note="a stored expire value < 0 means the key has no expire")

# ---------------------------------------------------------------- RED-009
term("RED-009.cmd", "cmd.name", "input", "string", gloss="name of the executed command",
     obs=["RED-009", "RED-001", "RED-012", "RED-014", "RED-029", "RED-031", "RED-035"])
term("RED-009.role", "server.role", "state", "enum", values=["master", "replica"],
     obs=["RED-009", "RED-015", "RED-017"])
defn("RED-009.abs", "req.expire_at", "clock.command_snapshot + req.ttl", if_=["cmd.name in ['EXPIRE', 'PEXPIRE']"],
     label="resulting absolute time of a relative TTL", note="for EXPIREAT/PEXPIREAT it is the given timestamp")
rule("RED-009.1", on=CMD, actor="client",
     if_=["server.role == 'master'", EXPIRE_FAMILY, "key.exists", PAST],
     not_required=["key.expire_at != null"],
     then=[delete("key", timing="sync"), set_("key.expire_at", "req.expire_at", neg=True), respond(body="1"),
           emit("event:keyspace.del", to="keyspace_subscribers", note="event name 'del', generic class"),
           emit("repl:DEL", to="replicas_and_aof", if_="config.lazyfree_lazy_expire == false"),
           emit("repl:UNLINK", to="replicas_and_aof", if_="config.lazyfree_lazy_expire == true"),
           emit("repl:EXPIRE", to="replicas_and_aof", neg=True, note="the client's command is not what is propagated")],
     rel=[rel("exception_of", "RED-014.expire")], label="EXPIRE with non-future time deletes the key now")
rule("RED-009.2", on=CMD, actor="client", if_=["cmd.name == 'TTL'", "not key.exists"], then=[respond(body="-2")],
     label="TTL after the deletion", ev=[0])
example("RED-009.e1", of="RED-009.1",
        given={"cmd.name": "EXPIRE", "req.ttl": -10, "req.flag": "LT", "key.expire_at": None},
        expect={"reply": 1, "ttl_after": -2}, ev=[0], note="key foo had no TTL (non-volatile)")
example("RED-009.e2", of="RED-009.1", given={"key": "foo3"}, expect={"replication_stream.entry": "del foo3"}, ev=[3])

# ---------------------------------------------------------------- RED-012
SETLIKE = "cmd.name in ['SETEX', 'PSETEX'] or (cmd.name in ['SET', 'GETEX'] and req.expire_option in ['EX', 'PX', 'EXAT', 'PXAT'])"
INVALID = "ERR invalid expire time in '<cmd>' command"
term("RED-012.max", "const.llong_max", "constant", "int", default=9223372036854775807)
rule("RED-012.1", on=CMD, actor="client", if_=[SETLIKE, "req.expire_value <= 0"],
     then=[respond(error="ERR", message=INVALID), set_("key.expire_at", "req.expire_at", neg=True)],
     rel=[rel("contrasts", "RED-012.4")], label="SET/SETEX/PSETEX/GETEX reject expire <= 0", ev=[0, 1, 2, 3])
rule("RED-012.2", on=CMD, actor="client",
     if_=[SETLIKE, "req.expire_unit == 's'", "req.expire_value > const.llong_max / 1000"],
     then=[respond(error="ERR", message=INVALID)], label="seconds value above LLONG_MAX/1000 rejected", ev=[0])
rule("RED-012.3", on=CMD, actor="client",
     if_=[SETLIKE, "req.expire_relative", "overflows(clock.command_snapshot + req.expire_value)"],
     then=[respond(error="ERR", message=INVALID)], label="relative value overflowing when added to now rejected")
rule("RED-012.4", on=CMD, actor="client", if_=[EXPIRE_FAMILY, "req.ttl <= 0"],
     then=[respond(error="any", neg=True)], rel=[rel("see", "RED-009.1")],
     label="EXPIRE family accepts zero and negative values", ev=[4],
     note="accepted and treated as 'delete now' (RED-009)")
example("RED-012.e1", of="RED-012.1",
        given={"cmd.name": "SET", "req.expire_option": "EX", "req.expire_value": -9223372036854775808},
        expect={"resp.message": "ERR invalid expire time in 'set' command"}, ev=[2], note="smallest integer")
example("RED-012.e2", of="RED-012.1",
        given={"cmd.name": "GETEX", "req.expire_value": -9223372036854775808},
        expect={"resp.message": "ERR invalid expire time in 'getex' command"}, ev=[3], note="smallest integer")
example("RED-012.e3", of="RED-012.1", given={"cmd.name": "SETEX"}, expect={"resp.message": "*invalid expire*"},
        ev=[1], note="wrong time parameter; test matches the glob pattern")

# ---------------------------------------------------------------- RED-014
REPL = "replicas_and_aof"
rule("RED-014.set", on=CMD,
     if_=["cmd.name in ['SETEX', 'PSETEX'] or (cmd.name == 'SET' and req.expire_option in ['EX', 'PX', 'EXAT'])"],
     then=[emit("repl:SET key value PXAT ms", to=REPL,
                note="ms = absolute millisecond timestamp; extra SET flags (NX, XX, GET...) are stripped (code-only)")],
     label="SET-with-TTL forms propagate as SET ... PXAT", ev=[0, 5])
rule("RED-014.expire", on=CMD, if_=["cmd.name in ['EXPIRE', 'PEXPIRE', 'EXPIREAT']"],
     then=[emit("repl:PEXPIREAT ms", to=REPL)], label="EXPIRE forms propagate as PEXPIREAT", ev=[0, 4])
rule("RED-014.getex", on=CMD,
     if_=["cmd.name == 'GETEX'", "req.expire_option in ['EX', 'PX', 'EXAT', 'PXAT']"],
     then=[emit("repl:PEXPIREAT ms", to=REPL)], label="GETEX with expiry propagates as PEXPIREAT")
rule("RED-014.restore", on=CMD, if_=["cmd.name == 'RESTORE'", "req.ttl_is_relative"],
     then=[emit("repl:RESTORE key ms data ABSTTL", to=REPL)], label="RESTORE with relative TTL propagates as ABSTTL",
     ev=[1])
rule("RED-014.verbatim", on=CMD,
     if_=["(cmd.name == 'SET' and req.expire_option == 'PXAT') or cmd.name == 'PEXPIREAT'"],
     then=[emit("repl:verbatim", to=REPL, note="not rewritten; test stream shows the client's lower-case 'pxat'")],
     label="client-supplied absolute ms form passes through")
cons("RED-014.inv", "invariant", holds="pexpiretime(primary, key) == pexpiretime(replica, key)",
     scope="all replicated TTL-related commands", label="absolute expiry identical on primary and replica", ev=[3],
     note="rationale: avoid replicas retaining data much longer than the primary due to replication lag")
cons("RED-014.aof", "invariant", holds="key.expire_at == key.expire_at_before", enforced=["event:aof_reload"],
     label="AOF reload does not shift TTLs into the future", ev=[2])
example("RED-014.e1", of="RED-014.aof", given={"aof_reload.after_s": 2},
        expect={"key.expire_at_unchanged": True, "key.ttl_decreased": True}, ev=[2])

# ---------------------------------------------------------------- RED-015
rule("RED-015.1", on=LOOKUP, actor="client", if_=["server.role == 'replica'", "key.expired"],
     then=[delete("key", neg=True), respond(body="key_absent", note="reads behave as if the key is absent")],
     rel=[rel("exception_of", "RED-001.lazy")], label="replica hides expired key from reads, keeps it stored",
     ev=[0, 1, 2])
rule("RED-015.2", on=CYCLE, actor="system", if_=["server.role == 'replica'"], then=[delete("key", neg=True)],
     rel=[rel("exception_of", "RED-001.active")], label="replica does not actively expire on its own", ev=[3])
rule("RED-015.3", on=EXPDEL, if_=["server.role == 'master'"],
     then=[emit("msg:DEL", to="replicas", note="synthesized DEL, or UNLINK (see RED-034)")],
     label="master drives expiry by sending DEL")
rule("RED-015.4", on="msg:DEL", actor="master", if_=["server.role == 'replica'"],
     then=[delete("key", timing="eventually")], label="replica deletes when the master's DEL arrives")
cons("RED-015.5", "invariant", mod="may", holds="key.expired and key.stored", if_=["server.role == 'replica'"],
     label="logical and physical state may diverge on a replica",
     note="holds until the master's DEL arrives (eventual, master-driven convergence)")
example("RED-015.e1", of="RED-015.1", given={"server.role": "replica", "key.expired": True, "master.del_arrived": False},
        expect={"exists": 0, "pfcount": 0, "dbsize": 1}, ev=[1])
cons("RED-015.6", "absence", of="evidence", expr="'stated rule for clock skew between master and replica'",
     note="the replica evaluates logical expiry against its own clock", ep="unknown")

# ---------------------------------------------------------------- RED-017
term("RED-017.cm", "client.is_master", "predicate", "bool",
     gloss="the executing client is the replication link from the master (CLIENT_MASTER)")
defn("RED-017.1", "key.expired", "false",
     if_=["expiry.evaluator == 'lookup'", "client.is_master", "server.role == 'replica' or server.cluster_enabled"],
     rel=[rel("exception_of", "RED-002.lazy")], label="replicated commands never see keys as expired", ev=[0, 2],
     note="role/cluster condition is from code; cluster uses a fake master client for slot import (path not read)")
rule("RED-017.2", on=CMD, actor="master", via="replication",
     if_=["client.is_master", "cmd.is_write", "replica.clock > key.expire_at"],
     then=[delete("key", neg=True), set_("key.value", "apply(cmd, key.value)", note="operates on the existing key")],
     rel=[rel("contrasts", "RED-015.1")], label="replicated write to a past-TTL key keeps the key")
example("RED-017.e1", of="RED-017.2",
        given={"master.cmd[1]": "SET k 1 PX t", "master.cmd[2]": "INCR k", "replica.delivered_after_ttl": True},
        expect={"replica.exists": 0, "replica.debug_object_ok": True}, ev=[1],
        note="EXISTS k = 0 (logically expired) yet DEBUG OBJECT k succeeds (still present); test retries with growing timeouts")

# ---------------------------------------------------------------- RED-021
term("RED-021.dur", "cycle.fast.duration", "config", "duration", unit="us", default=1000,
     gloss="fast-cycle duration; 1000 us is the value at default effort")
term("RED-021.acc", "cycle.acceptable_stale", "config", "number", unit="%", gloss="acceptable-stale threshold")
term("RED-021.est", "stat.expired_stale_perc", "state", "number",
     gloss="running estimate of the stale-key fraction (0..1)")
term("RED-021.chk", "const.cycle.timelimit_check_every", "constant", "int", default=16, unit="iterations")
rule("RED-021.1", on=CYCLE, actor="system",
     if_=["cycle.type == 'fast'", "not cycle.prev_timelimit_exit",
          "stat.expired_stale_perc * 100 < cycle.acceptable_stale"],
     then=[none(note="fast cycle skipped")], label="fast cycle skipped unless time-limit exit or stale estimate high",
     ev=[1])
rule("RED-021.2", on=CYCLE, actor="system",
     if_=["cycle.type == 'fast'", "cycle.start < cycle.fast.last_start + cycle.fast.duration * 2"],
     then=[none(note="fast cycle not started")], label="no fast cycle within 2x its duration of the last start",
     ev=[0])
defn("RED-021.limit", "cycle.time_limit", "cycle.fast.duration", if_=["cycle.type == 'fast'"])
defn("RED-021.ewma", "stat.expired_stale_perc",
     "0.05 * (cycle.expired / cycle.sampled) + 0.95 * stat.expired_stale_perc_before",
     label="stale estimate: exponentially weighted running average", ev=[2],
     note="expired/sampled are the counts of this call")
example("RED-021.e1", of="RED-021.2", given={"cycle.fast.duration_us": 1000}, expect={"min_gap_us": 2000},
        note="2 x 1000 us at default effort")
cons("RED-021.over", "invariant", mod="not_guaranteed", holds="cycle.elapsed <= cycle.time_limit",
     if_=["cycle.type == 'fast'"],
     note="time limit is checked only every const.cycle.timelimit_check_every iterations; overrun not bounded")
sides("RED-021",
      side("comment", "not repeated again before the same amount of time", field="min_gap",
           value="1 * cycle.fast.duration", ev=3),
      side("code", "start < last_fast_cycle + duration*2", field="min_gap", value="2 * cycle.fast.duration", ev=0),
      side("comment", "refuses to run if the latest slow cycle did not terminate because of a time limit",
           field="run_condition", value="cycle.prev_timelimit_exit"),
      side("code", "also runs when the stale estimate is high", field="run_condition",
           value="cycle.prev_timelimit_exit or stat.expired_stale_perc * 100 >= cycle.acceptable_stale", ev=1))

# ---------------------------------------------------------------- RED-024
term("RED-024.cfg", "config.lazyexpire_nested_arbitrary_keys", "config", "bool", default=True,
     gloss="config name lazyexpire-nested-arbitrary-keys; hidden, runtime-modifiable; not mentioned in redis.conf")
term("RED-024.mode", "exec.mode", "state", "enum", values=["direct", "multi", "lua"],
     gloss="how the command is executed: directly, inside MULTI/EXEC, inside a Lua script")
G24 = "red.lazyexpire_nested"
ARB = "cmd.touches_arbitrary_keys"
rule("RED-024.yes", on=LOOKUP, group=G24, if_=["config.lazyexpire_nested_arbitrary_keys == true", ARB, "key.expired"],
     then=[delete("key"), emit("repl:DEL", to=REPL)], label="yes: DEL propagated in direct, multi and lua",
     ev=[0, 3])
rule("RED-024.no_direct", on=LOOKUP, group=G24,
     if_=["config.lazyexpire_nested_arbitrary_keys == false", ARB, "key.expired", "exec.mode == 'direct'"],
     then=[delete("key"), emit("repl:DEL", to=REPL)], label="no + direct: still deletes and propagates", ev=[0])
rule("RED-024.no_nested", on=LOOKUP, group=G24,
     if_=["config.lazyexpire_nested_arbitrary_keys == false", ARB, "key.expired", "exec.mode in ['multi', 'lua']",
          "not lookup.force_delete"],
     then=[delete("key", neg=True), emit("repl:DEL", to=REPL, neg=True)],
     rel=[rel("exception_of", "RED-001.lazy")], label="no + nested: expired keys not deleted / propagated",
     ev=[0, 1, 2], note="e.g. SCAN; rationale: avoid cross-slot errors on a remote proxy (outside this system)")
rule("RED-024.force", on=LOOKUP, if_=["lookup.force_delete", "key.expired"],
     not_required=["config.lazyexpire_nested_arbitrary_keys == true"], then=[delete("key")],
     label="forced-delete lookups (write commands) ignore the config", ev=[2])

# ---------------------------------------------------------------- RED-025
defn("RED-025.susp", "pause.expire_suspended", "client.pause.mode in ['WRITE', 'ALL']", ev=[3],
     note="ALL is included by the pause action sets (code); the test covers WRITE only")
rule("RED-025.lazy", on=LOOKUP, actor="client", if_=["pause.expire_suspended", "key.expired"],
     then=[respond(body="nil", note="GET returns nil: reported as absent"), delete("key", neg=True),
           set_("stat.expired_keys", "stat.expired_keys + 1", neg=True)],
     rel=[rel("exception_of", "RED-001.lazy")], label="paused: expired key reads as absent, not deleted", ev=[0, 1],
     note="rationale: no deletion may be emitted so a failover target stays consistent")
rule("RED-025.active", on=CYCLE, actor="system", if_=["pause.expire_suspended"],
     then=[delete("key", neg=True), set_("stat.expired_keys", "stat.expired_keys + 1", neg=True)],
     rel=[rel("exception_of", "RED-001.active")], label="paused: active expiry suspended", ev=[0, 2])
rule("RED-025.after", on=LOOKUP, actor="client", if_=["not pause.expire_suspended", "key.expired"],
     then=[delete("key"), set_("stat.expired_keys", "stat.expired_keys + 1")],
     rel=[rel("derived_from", "RED-001.lazy")], label="after CLIENT UNPAUSE access expires the keys", ev=[0],
     note="expired_keys increases by the number of keys accessed")

# ---------------------------------------------------------------- RED-029
G29 = "red.getex_propagation"
GETEX = "cmd.name == 'GETEX'"
rule("RED-029.persist", on=CMD, group=G29, if_=[GETEX, "req.expire_option == 'PERSIST'", "key.expire_at != null"],
     then=[set_("key.expire_at", "null"), emit("repl:PERSIST", to=REPL)],
     label="GETEX PERSIST on a key with TTL propagates PERSIST", ev=[0, 2, 3])
rule("RED-029.persist0", on=CMD, group=G29, if_=[GETEX, "req.expire_option == 'PERSIST'", "key.expire_at == null"],
     then=[emit("repl:any", to=REPL, neg=True)], label="GETEX PERSIST on a key without TTL propagates nothing",
     ev=[0, 2])
rule("RED-029.noopt", on=CMD, group=G29, if_=[GETEX, "req.expire_option == null"],
     then=[emit("repl:any", to=REPL, neg=True)], label="plain GETEX propagates nothing", ev=[0])
rule("RED-029.elapsed", on=CMD, group=G29, if_=[GETEX, "req.expire_option in ['EXAT', 'PXAT']", PAST],
     then=[respond(body="key.value", note="the client receives the value of the key this command deletes"),
           delete("key"),
           emit("repl:DEL", to=REPL, if_="config.lazyfree_lazy_expire == false"),
           emit("repl:UNLINK", to=REPL, if_="config.lazyfree_lazy_expire == true")],
     rel=[rel("exception_of", "RED-014.getex")], label="GETEX with elapsed timestamp: value returned, key deleted",
     ev=[0, 1])
rule("RED-029.set", on=CMD, group=G29,
     if_=[GETEX, "req.expire_option in ['EX', 'PX', 'EXAT', 'PXAT']", "req.expire_at > clock.command_snapshot"],
     then=[set_("key.expire_at", "req.expire_at"), emit("repl:PEXPIREAT ms", to=REPL)],
     label="GETEX setting a new expiry propagates PEXPIREAT", ev=[1])
cons("RED-029.never", "absence", of="effect", on=CMD, if_=[GETEX], effect=emit("repl:GETEX", to=REPL),
     label="GETEX is never propagated verbatim", ev=[1])
cons("RED-029.ord", "ordering", seq=["respond key.value", "delete key"], strict=True, on=CMD,
     note="elapsed-timestamp case (RED-029.elapsed)")
example("RED-029.e1", of="RED-029.persist", given={"cmd.name": "GETEX", "req.expire_option": "PERSIST"},
        expect={"ttl": -1, "ttl_after_aof_reload": -1}, ev=[3])

# ---------------------------------------------------------------- RED-031
term("RED-031.w", "watch.expired_at_watch", "state", "bool", scope="per watched key",
     gloss="remembered at WATCH time: the key was already logically expired when WATCH was issued")
EXEC = "cmd.name == 'EXEC'"
ABORT = dict(body="nil", note="EXEC aborted")
rule("RED-031.a", on=CMD, actor="client", if_=[EXEC, "watch.expired_at_watch == false", "key.expired"],
     not_required=["not key.stored"], then=[respond(**ABORT)],
     label="watched key logically expired by EXEC time aborts EXEC", ev=[0, 1],
     note="holds even when the key is not physically deleted (active expiry disabled)")
rule("RED-031.b", on=CMD, actor="client",
     if_=[EXEC, "watch.expired_at_watch == true", "watch.key_lazily_deleted or watch.db_flushed"],
     then=[respond(neg=True, **ABORT)], label="key already expired at WATCH is ignored: EXEC runs", ev=[2, 3, 5])
rule("RED-031.c", on=CMD, actor="client", if_=[EXEC, "watch.key_touched_by == 'EXPIRE'"], then=[respond(**ABORT)],
     label="EXPIRE on a watched key counts as touching it", ev=[4])
rule("RED-031.d", on=CMD, actor="client", if_=[EXEC, "watch.key_removed_by == 'active_expire'"],
     then=[respond(**ABORT)], label="watched key removed by active expiry aborts EXEC")
example("RED-031.e1", of="RED-031.a", given={"debug.active_expire": False, "watch.expired_at_watch": False,
                                             "key.expired": True, "key.stored": True}, expect={"exec": None},
        ev=[0], note="test retries up to 10 times and passes if any attempt yields an aborted EXEC")

# ---------------------------------------------------------------- RED-034
term("RED-034.cfg", "config.lazyfree_lazy_expire", "config", "bool", default=False,
     obs=["RED-034", "RED-009", "RED-029"], gloss="redis.conf: lazyfree-lazy-expire no")
rule("RED-034.del", on=EXPDEL, if_=["config.lazyfree_lazy_expire == false"],
     then=[delete("key", timing="sync", note="blocking, as DEL"), emit("repl:DEL", to=REPL)],
     label="default: expiry deletion synchronous, propagated as DEL")
rule("RED-034.unlink", on=EXPDEL, if_=["config.lazyfree_lazy_expire == true"],
     then=[delete("key", timing="async", note="memory released in a non-blocking way"), emit("repl:UNLINK", to=REPL)],
     label="lazyfree-lazy-expire yes: non-blocking, propagated as UNLINK")

# ---------------------------------------------------------------- RED-035
rule("RED-035.1", on=EXPDEL, then=[emit("event:keyspace.expired", to="keyspace_subscribers",
                                        note="__keyevent@<db>__:expired, class x")],
     label="'expired' event generated when the key is actually deleted", ev=[0, 1, 2],
     note="deleted by lazy access or by the active cycle")
cons("RED-035.2", "absence", of="effect", on=TTL_ELAPSED, effect=emit("event:keyspace.expired"),
     label="no 'expired' event at the instant the TTL reaches zero",
     note="timing depends on when reclamation happens")
cons("RED-035.3", "ordering", seq=[TTL_ELAPSED, EXPDEL, "event:keyspace.expired"], strict=True)
rule("RED-035.4", on=CMD, if_=["cmd.name in ['EXPIRE', 'GETEX', 'SET']", PAST],
     then=[emit("event:keyspace.del", to="keyspace_subscribers"),
           emit("event:keyspace.expired", to="keyspace_subscribers", neg=True)],
     rel=[rel("see", "RED-009.1")], label="explicit past-time removal emits 'del', not 'expired'", ev=[4])
sides("RED-035",
      side("doc", "events generated every time a key expires", field="trigger", value=TTL_ELAPSED, ev=3),
      side("code", "event only on physical deletion; none for past-time EXPIRE (emits 'del')", field="trigger",
           value=EXPDEL, ev=1))
