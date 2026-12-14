# FastAPI — extraction report (researcher A-fastapi)

Repo `fastapi/fastapi` @ `37949d8ed5ff3be17e3ef776e8dd41f991707001`. Status: **completed extraction**, 40 observations. IDs run FA-001..FA-046 with six gaps (FA-013, 021, 031, 036, 038, 042), dropped as marginal to stay within the 20–40 budget; IDs are not reused.

## Area and why
**Dependency injection lifecycle**: per-request caching and its identity rule, `use_cache`, scopes (`function` / `request` / `lifespan`), `yield` dependencies (setup/teardown order, exception propagation, timing relative to response and background tasks), `dependency_overrides`, execution order across declaration levels, and `max_concurrency`. Chosen because it is dense with real rules (ordering, lifetimes, identity, definition-time validity checks), has dedicated docs, about 25 focused test files, and a documented history of behaviour reversals.

## Boundaries
- **In:** `fastapi/dependencies/{utils,models}.py` (`get_dependant`, `solve_dependencies`, cache key), `fastapi/params.py` (`Depends`), `fastapi/concurrency.py`, the exit-stack parts of `fastapi/routing.py`, the docs/en dependency chapters, release notes, `tests/test_dependency_*`, `tests/test_security_scopes*`.
- **Out:** parameter/body inference, response serialization, OpenAPI generation for dependencies, security scheme classes, frontend/static route groups, form handling. Security scopes are included only where they affect caching or overrides.

## Kinds of behaviour found
- Identity/equivalence rules (cache key triple; "uses scopes" is recursive): FA-004..007.
- Ordering and temporal guarantees (LIFO teardown, two nested stacks, response vs background tasks vs cleanup): FA-009, 010, 023, 030.
- Definition-time well-formedness rules with distinct error types (DependencyScopeError, AssertionError, TypeError): FA-011, 012, 037.
- Exception flow through suspended user code: FA-024..028.
- Lifecycle-bound state (lifespan dependencies, binding time of overrides): FA-014..017.
- Concurrency bounds and a documented un-prevented deadlock: FA-039..041.
- Version-indexed behaviour: FA-028, 029.
- Decision table by callable kind: FA-032.

## Hardest cases to represent
1. **FA-029:** exit-code timing flipped in 0.106, 0.118 and 0.121; truth needs a version interval, and one interval is only "very similar" to another.
2. **FA-026/027:** identical code yields client 200 plus server error, or client 503, depending on a declaration parameter that orders teardown relative to an irreversible event.
3. **FA-003/007/040:** outcomes depend on sibling declaration order or on object identity of a `Depends` instance, so they are properties of a configuration, not of one requirement.
4. **FA-016 vs FA-020:** one mechanism (overrides) with two binding times, selected by scope.
5. **FA-041:** a documented non-guarantee whose outcome is non-termination.
6. **FA-033/045:** cancellation and thread-capacity properties delegated to AnyIO.

## Evidence quality
129 evidence entries, all exact per the validator. 32 explicit (doc and/or test), 6 inferred (code-only: FA-003, 007, 033, 035, 045, and FA-020's inheritance list), 2 unknown (FA-022 overrides across mounted apps; FA-046 function-scope exit failure with background tasks). Tests are strong evidence here: several assert full event sequences. Mixed claims flag the code-only clause in `uncertainty`.

## Docs/code conflicts
- **FA-010:** the 0.106 release notes and the advanced docs say using yielded resources in background tasks is unsupported; current ordering (post-0.118) and a test show background tasks run while resources are still open.
- **FA-028:** docs say the server has no "indication" when a dependency swallows an exception; the code raises a diagnostic `FastAPIError`.
- **FA-011:** docs state the scope matrix generally; the code enforces it only for generator parents and explicit `scope="function"` children.
- **FA-001 vs FA-004..007:** "called once per request" is unqualified in docs; real identity includes OAuth scopes and computed scope.

## Limitations
No code was executed; inferred claims come from reading. Not fully read: the callable classification helpers (`models.py` 143–237), `tests/test_async_dependency_cleanup.py`, most of the 948-line concurrency test file, the partial/wrapped-callable tests, and the included-router context plumbing. The pinned tree contains recent features (lifespan scope, `max_concurrency`) whose docs are young, so intent may still be moving.

## Coverage estimate
Roughly 65–75% of the rule-bearing behaviour in the chosen area. All documented sections of the five dependency doc pages plus the lifespan and testing pages are represented, and I read 14 of about 25 relevant test files in whole or targeted part. Known gaps: cancellation semantics, wrapped/partial/class-instance callables, PEP 695 and stringified annotations, OpenAPI effects of dependencies, and lifespan dependencies with included FastAPI routers beyond two tests.

_(Saved by the research lead from the researcher's final message.)_
