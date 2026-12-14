from _dsl import *

# FastAPI dependency injection (held-out sample B: 15 observations). Hand-encoded, frozen representation.
REQ = "event:request"                         # one HTTP request / WebSocket connection handled by a path operation
RESOLVE = "event:dependency_resolution"       # the framework resolves one declared dependency during a request
DECL = "event:route_declaration"              # import/declaration time
REGISTER = "event:dependency_registration"
STARTUP = "event:lifespan_startup"
SHUTDOWN = "event:lifespan_shutdown"
RAISED = "event:path_operation_raised"
AT_YIELD = "event:exception_at_yield"
EXIT_RAISED = "event:dep_exit_raised"
CALL = "call:dependency"

# ---------------------------------------------------------------- FA-001
cons("FA-001.once", "idempotency", guarantee="at_most_once", on=RESOLVE, key="dep.cache_key",
     scope="per request (HTTP request or WebSocket connection handler invocation)", if_=["dep.use_cache == true"],
     label="same dependency is called only once per request", rel=[rel("see", "FA-007")],
     note="'the same dependency' means the same cache key")
rule("FA-001.1", on=RESOLVE, actor="framework", if_=["dep.use_cache == true", "dep.cache_key in request.dep_cache"],
     then=[emit(CALL, neg=True), set_("dependant.param", "request.dep_cache[dep.cache_key]",
                                      note="the saved value is passed to every dependant in that request")],
     label="repeated declaration reuses the saved value", ev=[0, 2])
rule("FA-001.2", on=RESOLVE, actor="framework", if_=["dep.cache_key not in request.dep_cache"],
     then=[emit(CALL), set_("request.dep_cache[dep.cache_key]", "dep.result")],
     label="first declaration calls the dependency and saves the value")
rule("FA-001.3", on=REQ, actor="client", then=[set_("request.dep_cache", "[]")],
     label="cache does not span requests", note="a second request calls the dependency again")
example("FA-001.e1", of="FA-001.1", given={"dep.declarations": 2, "request.index": 1},
        expect={"counter": 1, "subcounter": 1}, ev=[1],
        note="declared directly and as a shared sub-dependency (test_sub_counter)")

# ---------------------------------------------------------------- FA-002
term("FA-002.uc", "dep.use_cache", "input", "bool", default=True, gloss="Depends(dep, use_cache=...)",
     obs=["FA-002", "FA-001", "FA-023", "FA-041"])
rule("FA-002.1", on=RESOLVE, actor="framework", if_=["dep.use_cache == false"],
     not_required=["dep.cache_key not in request.dep_cache"], then=[emit(CALL)],
     label="use_cache=False: called again for that declaration",
     note="instead of using the value cached earlier in the same request")
example("FA-002.e1", of="FA-002.1", given={"cached_declaration.order": 1, "uncached_declaration.order": 2},
        expect={"counter": 2, "subcounter": 1}, ev=[1],
        note="cached declaration resolved first (value 1), uncached declaration second (value 2)")

# ---------------------------------------------------------------- FA-008 (defined before FA-007, which uses it)
term("FA-008.scope", "dep.scope", "input", "enum", values=["function", "request", "lifespan"],
     gloss="Depends(..., scope=...); null = not specified",
     obs=["FA-008", "FA-007", "FA-009", "FA-012", "FA-014", "FA-016", "FA-027", "FA-029"])
term("FA-008.gen", "dep.is_generator", "predicate", "bool",
     gloss="the dependency callable is a generator or async generator (uses yield)", obs=["FA-008", "FA-007"])
defn("FA-008.explicit", "dep.computed_scope", "dep.scope", if_=["dep.scope != null"], label="explicit scope: as given")
defn("FA-008.yield", "dep.computed_scope", "'request'", if_=["dep.scope == null", "dep.is_generator == true"],
     label="yield dependency without scope: request", ev=[0, 1])
defn("FA-008.none", "dep.computed_scope", "null", if_=["dep.scope == null", "dep.is_generator == false"],
     label="non-yield dependency without scope: no computed scope", note="code only", ev=[1])

# ---------------------------------------------------------------- FA-007
defn("FA-007.key", "dep.cache_key.scope_part", "if(dep.computed_scope == null, '', dep.computed_scope)",
     label="scope component of the cache key", ev=[1])
example("FA-007.e1", of="FA-007.key", given={"dep.computed_scope": None}, expect={"dep.cache_key.scope_part": ""},
        note="Depends(f)")
example("FA-007.e2", of="FA-007.key", given={"dep.computed_scope": "function"},
        expect={"dep.cache_key.scope_part": "function"}, note="Depends(f, scope='function')")
example("FA-007.e3", of="FA-007.key", given={"dep.computed_scope": "request"},
        expect={"dep.cache_key.scope_part": "request"}, note="Depends(f, scope='request')")
cons("FA-007.calls", "invariant", mod="may",
     holds="dep.calls_per_request == count_distinct(dep.declarations, dep.cache_key)",
     if_=["dep.is_generator == false", "dep.use_cache == true"], scope="one request",
     rel=[rel("derived_from", "FA-007.key"), rel("derived_from", "FA-008.none"), rel("see", "FA-001.once")],
     label="non-yield f declared with differing scopes: once per key",
     note="would be called once per distinct key; may be unintended")
cons("FA-007.noeffect", "absence", of="effect", on=RESOLVE, if_=["dep.is_generator == false"],
     effect=set_("dep.lifetime", "dep.scope"), label="scope has no lifetime effect on a non-yield dependency")
cons("FA-007.noev", "absence", of="evidence",
     expr="'test or doc covering a non-yield dependency declared with differing scopes in one request'",
     searched=["tests", "docs"], ep="unknown", intent="unclear")

# ---------------------------------------------------------------- FA-009
SEQ_FN = ["dep.setup", "path_operation", "dep.cleanup", "response.send", "background_tasks"]
SEQ_REQ = ["dep.setup", "path_operation", "response.send", "background_tasks", "dep.cleanup"]
cons("FA-009.fn", "ordering", seq=SEQ_FN, strict=True, if_=["dep.computed_scope == 'function'"], scope="HTTP",
     label="function scope: exit code before the response is sent", ev=[0, 1, 3, 4],
     note="after the path operation function returns; response.send includes streaming the body")
cons("FA-009.req", "ordering", seq=SEQ_REQ, strict=True, if_=["dep.computed_scope == 'request'"], scope="HTTP",
     label="request scope (default): exit code after the response is sent", ev=[2, 4],
     note="mechanism: two nested AsyncExitStacks; the response is sent after the inner (function) stack closes "
          "and before the outer (request) stack closes")
example("FA-009.e1", of="FA-009.fn", given={"dep.scope": "function", "response.kind": "StreamingResponse"},
        expect={"order[0]": "cleanup", "order[1]": "stream", "order[2]": "background"}, ev=[1])
example("FA-009.e2", of="FA-009.req", given={"dep.scope": "request", "response.kind": "StreamingResponse"},
        expect={"order[0]": "stream", "order[1]": "background", "order[2]": "cleanup"}, ev=[2])
example("FA-009.e3", of="FA-009.fn", given={"dep.scope": "function"}, expect={"data.is_open": False}, ev=[3],
        note="the resource is already closed when the response body is produced (test_function_scope)")

# ---------------------------------------------------------------- FA-012
BAD_PARAM = "any_param(dep.params, param.depends == null or param.depends.scope != 'lifespan')"
rule("FA-012.1", on=REGISTER, actor="developer", if_=["dep.scope == 'lifespan'", BAD_PARAM],
     then=[respond(error="DependencyScopeError", note="test matches 'requires \"{param}\"'")],
     label="lifespan dependency with a non-lifespan parameter is rejected",
     note="any parameter without Depends (Request, query/header/body) or a Depends without lifespan scope")
cons("FA-012.2", "invariant", holds="param.depends != null and param.depends.scope == 'lifespan'",
     if_=["dep.scope == 'lifespan'"], scope="every parameter of the dependency", enforced=[REGISTER],
     label="lifespan dependencies may only use lifespan dependencies", ev=[0, 2])
example("FA-012.e1", of="FA-012.1", given={"dep.scope": "lifespan", "param.kind": "Request"},
        expect={"resp.error": "DependencyScopeError"}, ev=[1])
example("FA-012.e2", of="FA-012.1", given={"dep.scope": "lifespan", "param.kind": "Depends", "param.depends.scope": None},
        expect={"resp.error": "DependencyScopeError"}, ev=[1], note="a Depends without lifespan scope")

# ---------------------------------------------------------------- FA-014
rule("FA-014.1", on=STARTUP, actor="framework", if_=["dep.scope == 'lifespan'"],
     then=[emit(CALL), set_("lifespan.state[dep.cache_key]", "dep.result")],
     label="lifespan dependency is called at application startup", ev=[0, 3])
cons("FA-014.once", "idempotency", guarantee="exactly_once", on=STARTUP, key="dep.cache_key",
     scope="per run of the application lifespan", if_=["dep.scope == 'lifespan'"],
     label="called once per lifespan run")
rule("FA-014.2", on=RESOLVE, actor="framework", if_=["dep.scope == 'lifespan'"],
     then=[emit(CALL, neg=True), set_("dependant.param", "lifespan.state[dep.cache_key]")],
     label="value shared by all requests during that lifespan", note="HTTP and WebSocket requests")
rule("FA-014.3", on=SHUTDOWN, actor="framework", if_=["dep.scope == 'lifespan'", "dep.is_generator == true"],
     then=[emit("call:dependency.exit_code")], label="exit code runs at shutdown")
cons("FA-014.rev", "ordering", seq=["dep.exit[k]", "dep.exit[k-1]"], key="startup.order", on=SHUTDOWN, strict=True,
     label="shutdown cleanup in reverse order of startup", note="k = position in startup order (free index)")
cons("FA-014.iso", "invariant", holds="not shares_values(lifespan.run_a, lifespan.run_b)",
     if_=["lifespan.run_a != lifespan.run_b"], scope="concurrently active lifespans of the same app",
     label="each lifespan run creates its own instances", ev=[1, 2])
example("FA-014.e1", of="FA-014.iso", given={"outer.lifespan.active": True},
        expect={"nested.count": 1, "outer.count_final": 6}, ev=[2],
        note="a nested TestClient sees count 1 while the outer one continues to 6")
example("FA-014.e2", of="FA-014.rev", given={"lifespan.runs": 2},
        expect={"shutdown.order[0]": "close websocket", "shutdown.order[1]": "close db"}, ev=[1],
        note="events == startup * 2 + ['close websocket', 'close db'] * 2")

# ---------------------------------------------------------------- FA-016
OVR = "dep.call in app.dependency_overrides"
rule("FA-016.1", on=STARTUP, actor="framework", if_=["dep.scope == 'lifespan'", OVR],
     then=[emit("call:override"), emit(CALL, neg=True, note="the overridden original is not called")],
     rel=[rel("exception_of", "FA-014.1")], label="lifespan overrides are looked up at startup", ev=[0, 1])
rule("FA-016.2", on=STARTUP, actor="framework", mod="may",
     if_=["override.sub_dep.scope == 'lifespan'", "override.sub_dep.call in app.dependency_overrides"],
     then=[emit("call:override", note="of the sub-dependency declared by the override")],
     label="an override may declare lifespan sub-dependencies, also overridden")
cons("FA-016.before", "ordering", seq=["change:app.dependency_overrides", STARTUP], strict=True,
     label="overrides must be set before the lifespan starts", ev=[0])
cons("FA-016.noguard", "absence", of="guard", on=RESOLVE, expr=OVR, if_=["dep.scope == 'lifespan'"],
     label="request time: lifespan value read without consulting overrides", ev=[2],
     rel=[rel("see", "FA-014.2")])
rule("FA-016.late", on="change:app.dependency_overrides", if_=["lifespan.started", "dep.scope == 'lifespan'"],
     then=[none(note="no effect on the lifespan dependency")], ep="inferred",
     label="override installed after startup has no effect",
     note="inferred from the code path: the lifespan branch continues before the override lookup")
example("FA-016.e1", of="FA-016.1", given={"override.set_before_startup": True}, expect={"events[0]": "override"},
        ev=[1], note="events == ['override']")
sides("FA-016",
      side("FA-016", "lifespan dependencies: overrides bound at startup", field="override.binding_time",
           value="lifespan_startup"),
      side("FA-020", "request/function-scoped dependencies: overrides read at each resolution, even mid-request",
           field="override.binding_time", value="each_resolution"))

# ---------------------------------------------------------------- FA-023
cons("FA-023.lifo", "ordering", seq=["dep.exit[k]", "dep.exit[k-1]"], key="setup.order", strict=True,
     scope="within one scope stack", label="yield dependencies torn down in reverse order of setup (LIFO)",
     ev=[1, 2, 3], note="k = position in setup order (free index); docs only say 'the correct order'")
cons("FA-023.avail", "invariant", holds="sub_dep.value.available", scope="while the dependent's exit code runs",
     label="sub-dependency value still available during dependent's exit", ev=[0, 1])
cons("FA-023.uncached", "ordering", seq=["dep.exit[k]", "dep.exit[k-1]"], key="setup.order", strict=True,
     if_=["dep.use_cache == false"], scope="two uncached executions of the same dependency in one request",
     rel=[rel("derived_from", "FA-023.lifo")], ev=[2])
cons("FA-023.cross", "ordering", seq=["function_scope.teardowns", "request_scope.teardowns"], strict=True,
     rel=[rel("derived_from", "FA-009.fn"), rel("derived_from", "FA-009.req")],
     label="across scopes: all function-scoped teardowns first",
     note="regardless of setup order; the actual order is a composition of two LIFO stacks")
example("FA-023.e1", of="FA-023.avail", expect={"state.context_b": "finished b with a: started a"}, ev=[1])
example("FA-023.e2", of="FA-023.uncached", given={"dep.use_cache": False, "dep.executions": 2},
        expect={"exited_equals_reversed_entered": True}, ev=[2], note="assert exited == list(reversed(entered))")

# ---------------------------------------------------------------- FA-024
rule("FA-024.1", on=RAISED, actor="framework",
     then=[emit("exception:thrown_at_yield", to="each entered yield dependency")],
     label="path operation exception is thrown into yield dependencies", ev=[0],
     note="including HTTPException; same semantics as Python context managers")
rule("FA-024.2", on=AT_YIELD, if_=["dep.except_clause.matches"], then=[emit("call:dep.except_block")],
     label="matching except block runs", ev=[1])
rule("FA-024.3", on=AT_YIELD, if_=["not dep.except_clause.matches"], then=[emit("call:dep.except_block", neg=True)],
     label="non-matching except block does not run", ev=[2])
rule("FA-024.4", on=AT_YIELD, not_required=["dep.except_clause.matches"], then=[emit("call:dep.finally_block")],
     label="finally always runs")
rule("FA-024.5", on=AT_YIELD, if_=["dep.reraises"],
     then=[respond(body="normal_handling(exc)", note="the client still gets the normal handling of the original exception")],
     label="re-raise: client gets the original exception's handling")
cons("FA-024.path", "ordering",
     seq=[RAISED, "function_scope.deps (LIFO)", "request_scope.deps (LIFO)", "exception_handlers", "client"],
     label="propagation path of the exception")
example("FA-024.e1", of="FA-024.5", given={"exc.type": "HTTPException", "exc.status_code": 400, "dep.reraises": True},
        expect={"response.status_code": 400})
example("FA-024.e2", of="FA-024.2", given={"dep.except_clause.matches": True}, expect={"state.except": True}, ev=[1])
example("FA-024.e3", of="FA-024.3", given={"path": "/async_raise", "dep.except_clause.matches": False},
        expect={"path_in_errors": False}, ev=[2], note="assert '/async_raise' not in errors")

# ---------------------------------------------------------------- FA-027
term("FA-027.where", "dep.declared_on", "input", "enum", values=["path_operation", "router", "app"],
     gloss="where the dependency is declared; router = include_router(dependencies=...), app = FastAPI(dependencies=...)")
G27 = "fa.exit_raises_http_exception"
rule("FA-027.fn", on=EXIT_RAISED, group=G27, if_=["dep.computed_scope == 'function'", "exc.type == 'HTTPException'"],
     then=[respond(body="exc.response", note="that error response instead of the path operation's result")],
     rel=[rel("derived_from", "FA-009.fn", why="the exit code runs before the response is sent")],
     label="function scope: client receives the exit code's error", ev=[0, 2])
rule("FA-027.req", on=EXIT_RAISED, group=G27, if_=["dep.computed_scope == 'request'", "exc.type == 'HTTPException'"],
     then=[respond(200, body="path_operation.result")],
     rel=[rel("derived_from", "FA-009.req")], label="request scope: client keeps the 200 result", ev=[1])
cons("FA-027.where_eq", "equivalence", cases=["dep.declared_on == 'router'", "dep.declared_on == 'app'"],
     observable=["status", "body"], label="holds for router-level and app-level dependencies", ev=[0, 1, 2, 3],
     note="changelog: fix for top level (parameterless) dependencies with scope='function'")
example("FA-027.e1", of="FA-027.fn", given={"dep.scope": "function", "dep.declared_on": "router", "exc.status_code": 503},
        expect={"response.status_code": 503}, ev=[0])
example("FA-027.e2", of="FA-027.fn", given={"dep.scope": "function", "dep.declared_on": "app"},
        expect={"response.json.detail": "Exception after yield"}, ev=[2])
example("FA-027.e3", of="FA-027.req", given={"dep.scope": "request", "dep.declared_on": "router", "exc.status_code": 503},
        expect={"response.json.status": "ok"}, ev=[1])

# ---------------------------------------------------------------- FA-029
term("FA-029.ver", "fastapi.version", "input", "string", gloss="framework version")
V = "fastapi.version"
_d = [("v1", "'after_response_and_background_tasks'", [f"version_lt({V}, '0.106.0')"], [0]),
      ("v2", "'after_path_operation_before_response'", [f"version_ge({V}, '0.106.0')", f"version_lt({V}, '0.118.0')"], [0, 1]),
      ("v3", "'after_response'", [f"version_ge({V}, '0.118.0')", f"version_lt({V}, '0.121.0')"], [1, 3]),
      ("v4", "if(dep.scope == 'function', 'after_path_operation_before_response', 'after_response')",
       [f"version_ge({V}, '0.121.0')"], [2])]
for _i, (_l, _e, _c, _ev) in enumerate(_d):
    defn("FA-029." + _l, "dep.exit.timing", _e, if_=_c, ev=_ev,
         rel=[rel("contrasts", "FA-029." + o[0]) for o in _d[:_i]] or None)
cons("FA-029.similar", "equivalence", mod="not_guaranteed",
     cases=[f"version_lt({V}, '0.106.0')", f"version_ge({V}, '0.118.0')"], observable=["timing"],
     label="post-0.118 behaviour only 'very similar' to pre-0.106",
     note="docs: 'with several improvements and bug fixes for corner cases', differences not enumerated")

# ---------------------------------------------------------------- FA-035
ERRS = "request.validation_errors.count > 0"
rule("FA-035.1", on=REQ, actor="framework", if_=["dep.params.invalid or dep.sub_deps.params.invalid"],
     then=[emit(CALL, neg=True)], label="dependency with invalid request-derived params is not invoked")
rule("FA-035.2", on=REQ, actor="framework", via="http", if_=[ERRS],
     then=[emit("call:path_operation", neg=True),
           respond(422, error="RequestValidationError",
                   note="one error reporting the errors accumulated from all dependencies and from the path "
                        "operation's own parameters; 422 is the default status")],
     ep="explicit", label="validation errors: one 422, path operation not called", ev=[0, 1, 2])
rule("FA-035.3", on=REQ, actor="framework", if_=[ERRS, "sibling.params.valid"],
     then=[emit(CALL, note="sibling dependency is still executed although the request will be rejected"),
           emit("call:dependency.exit_code", timing="eventually", if_="dep.is_generator == true",
                note="yield siblings are entered and later torn down")],
     label="valid sibling dependencies still run on a rejected request")
cons("FA-035.noshort", "absence", of="guard", on=REQ, expr="request.validation_errors.count == 0",
     label="no short-circuit: errors are accumulated across dependencies", ev=[0])
rule("FA-035.ws", on=REQ, actor="framework", via="websocket", if_=[ERRS],
     then=[respond(error="WebSocketRequestValidationError")], ep="explicit",
     label="WebSocket: analogous validation error", ev=[3])
example("FA-035.e1", of="FA-035.2", given={"dep.param.q": None},
        expect={"resp.status": 422, "error.loc[0]": "query", "error.loc[1]": "q"}, ep="explicit", ev=[2],
        note="missing dependency parameter q")

# ---------------------------------------------------------------- FA-037
rule("FA-037.a", on=DECL, actor="developer", if_=["param.annotated.has_depends", "param.default.is_depends"],
     then=[respond(error="AssertionError", message="Cannot specify `Depends` in `Annotated` and default value",
                   note="raised by an assert statement: would be stripped under python -O (code-only observation)")],
     label="Depends both in Annotated and as default value", ev=[0])
defn("FA-037.b", "param.effective_marker", "last(param.annotated.fastapi_markers)",
     label="several FastAPI markers in Annotated: the LAST one decides", ev=[1],
     note="code iterates reversed(metadata)")
example("FA-037.b1", of="FA-037.b", given={"param.annotation": "Annotated[str, Depends(), Query()]"},
        expect={"param.effective_marker": "Query"}, ev=[2], note="a Query parameter, not a dependency")
rule("FA-037.c", on=DECL, actor="developer",
     if_=["any_item(route.dependencies, not item.is_depends and item.effective_marker != 'Depends')"],
     then=[respond(error="TypeError",
                   message="Items in `dependencies` must be Depends() or Annotated types with Depends().")],
     label="dependencies= items must be Depends or Annotated-with-Depends", ev=[2, 3])
for _n, _item in enumerate(["str", "Annotated[str, 'metadata']", "Annotated[str, Depends(), Query()]"], 1):
    example(f"FA-037.c{_n}", of="FA-037.c", given={"route.dependencies[0]": _item}, expect={"resp.error": "TypeError"},
            ev=[2])

# ---------------------------------------------------------------- FA-041
DEADLOCK_IF = ["dep.max_concurrency == 1", "dep.use_cache == false", "request.dep_uses >= 2",
               "dep.slot.released_at == 'request_end'"]
rule("FA-041.1", on=REQ, mod="may", if_=DEADLOCK_IF,
     then=[respond(status="any", neg=True, timing="eventually",
                   note="self-deadlock: the request never completes; the second call waits for a slot that is "
                        "only released when the request finishes")],
     label="request can deadlock itself on a limited dependency", ev=[0])
cons("FA-041.live", "invariant", mod="not_guaranteed", holds="request.completes", if_=DEADLOCK_IF,
     label="liveness is the developer's responsibility",
     note="avoiding the deadlock is the application developer's responsibility; the framework gives no guarantee")
cons("FA-041.nodetect", "absence", of="operation", expr="'framework detects or breaks such a self-deadlock'",
     label="documented hazard, not prevented by the framework")
cons("FA-041.order", "ordering", seq=["dep.sub_dependencies.resolve", "dep.limit.apply"], strict=True,
     label="sub-dependencies resolved before the dependency's own limit", ev=[1])
cons("FA-041.noreserve", "absence", of="operation",
     expr="'reserve in advance all limited resources a request will need'",
     label="each limit applied separately, nothing reserved in advance", ev=[2])
example("FA-041.e1", of="FA-041.1",
        given={"dep.call": "get_session", "dep.max_concurrency": 1, "dep.use_cache": False, "request.dep_uses": 2},
        expect={"request.completes": False}, ev=[0],
        note="shared Depends(get_session, max_concurrency=1, use_cache=False) used twice in the same request")
