# Mapping notes: fastapi (variant C, mapper pass)

Glossary: `heldout-v1@sha256:40021f2a2e43573265587e5436fd41df9d1c3da1516f209a16bfe2580b4d249a`. Rules: terminology-rules-v1. Statements: 72 (same sids, order, modality, pattern, spans as `statements.jsonl`).

| label | mentions |
|---|---|
| exact | 137 |
| alias | 97 |
| subtype | 4 |
| related | 7 |
| ambiguous | 23 |
| unmapped | 57 |

Term mentions 325; rewritten statements 23; candidate selections 31; entries added by the mapper 42; dropped entries 0; statements with at least one `ambiguous` mapping 21; decisions 89 distinct (180 instances).

## How the bare overloaded words were decided (R4.5 / R7.3)

- `dependency` (entry `fastapi:dependencies:Dependency`, candidates callable / declaration). Criterion applied per statement: if the statement attributes only callable properties to it (is called, executed, is or is not a generator, has parameters) -> `dependency callable`, text rewritten (16 statements: FA-001.n1/n2/n4, FA-002.n1, FA-007.n2/n3, FA-023.n3, FA-035.n1-n7 ...); only declaration properties -> `dependency declaration` (FA-029.n6, "PER dependency" opted in with `Depends(scope="function")`); both kinds of property on the same word (has a scope AND its exit code runs; declared with scope="lifespan" AND has parameters; sub-dependencies resolved before its own limit) -> `ambiguous`, text untouched, `ambiguities` entry (FA-007.n1, FA-008, FA-009, FA-012, FA-041.n3). In FA-014 the qualifier "lifespan-scoped" makes the phrase the listed alias of `LifespanDependency`, no ambiguity.
- `request`: every lower-case countable "request" (per request, a second request, the same request, the request will be rejected, a request deadlocks itself) -> `HTTP request`, text rewritten. Not rewritten: `scope="request"`, the key component `'request'`, "request-derived", "request time" (unmapped phase), and "requests (HTTP and WebSocket)" which is itself a listed alias. Capitalised `Request` in FA-012.n2 is the parameter class -> `subtype` of `RequestDerivedParameter`.
- `cache` (FA-001.n3) -> `dependency cache`: the observation explains it as per-request.
- `lifespan` (FA-014.n2, FA-014.n6, FA-016.n2) -> `application lifespan`: it runs in time. "lifespan scope" is the name of `ScopeLifespan` (exact).
- `scope` bare (FA-007.n4, FA-008.n1, FA-009.n4) -> `ambiguous`: parameter vs computed scope is exactly the open SYNONYM question the normalizer recorded.
- `request scope` (FA-009.n7/n8): literal alias of the ambiguous `AsgiScope`; the observation means the dependency scope value; rewritten to the alias `scope="request"`.

## Conventions I had to invent (rule gaps)

1. Value literals of constants (0.106.0, 0.118.0, 0.121.0, 422) are linked to the constant with label `alias` and a note; section 7 has no label for "the surface is the term's value". R7.4 says numbers are not linked, yet section 5 makes constants terms.
2. A rewritten term entry carries the new `surface` and keeps the original in `surface_b`; the statement keeps the original text in `text_b` (only when rewritten). `b_concept` keeps the normalizer's local concept id.
3. "the System" (controlled-language placeholder subject) is not linked to `Framework`: no source equates the spellings.
4. Flags required by section 7: `ambiguous` and conflicting mappings are in each statement's `ambiguities` (prefix `TERM:` / `TERM-CONFLICT:`); `related`, `subtype` and flagged `unmapped` kinds are the tables below.
5. Glossary-status check: a surface that matches a term with status `ambiguous (undetermined)` (cache key, declaration time) is always `ambiguous`, there being no candidate to select.

## Flagged for a human: `related` mappings

| surface | term | why | sids |
|---|---|---|---|
| distinct key | `fastapi:dependencies:CacheKey` | 'distinct key' is presumably the cache key of the preceding sentence (normalizer's SYNONYM question); the observation does not equate them and the surface is not listed | FA-007.n3 |
| yield | `fastapi:dependencies:YieldDependency` | the mention is the keyword yield ('uses yield' / 'without yield'), which defines a yield dependency but is not itself the term | FA-008.n1, FA-008.n2 |
| overridden originals | `fastapi:dependencies:DependencyOverrides` | the mention is the original dependency (a key of the overrides mapping) that has a replacement; the term is the mapping | FA-016.n3 |
| override | `fastapi:dependencies:DependencyOverrides` | here 'an override' is one replacement callable that itself declares sub-dependencies, not the mapping app.dependency_overrides that the term defines; alias 'override' is listed but substitution gives nonsense | FA-016.n4 |
| uncached executions | `fastapi:dependencies:UseCache` | executions that did not use the dependency cache (use_cache=False is the documented way to get them); the mention is the execution, the term is the setting | FA-023.n3 |
| setup order | `fastapi:dependencies:Setup` | the mention is the order in which setups happened, not the setup operation | FA-023.n4 |

## Flagged for a human: `subtype` mappings

| surface | term | why | sids |
|---|---|---|---|
| lifespan sub-dependencies | `fastapi:dependencies:SubDependency` | narrowing: 'lifespan' sub-dependencies (sub-dependencies that are lifespan dependencies); fastapi:dependencies:LifespanDependency also matches as broader term | FA-016.n4 |
| sibling dependencies | `fastapi:dependencies:DependencyCallable` | narrowing: 'sibling dependencies whose own inputs are valid' (they are 'executed', so callables) | FA-035.n5 |
| sibling yield dependencies | `fastapi:dependencies:YieldDependency` | narrowing: 'sibling' yield dependencies 'whose own inputs are valid' | FA-035.n6 |
| dependency parameter | `fastapi:dependencies:RequestDerivedParameter` | narrowing: a parameter of a dependency (that can be 'missing' from the request), as opposed to one of the path operation function | FA-035.n8 |

## Unmapped mentions = proposals (section 10)

Definition from the observation only. Kinds setting / constant / state / actor / permission are **flagged** for human clarification.

| proposed id | kind | surfaces | definition | sids |
|---|---|---|---|---|
| `new:fastapi:dependencies:Dependant` | entity | dependant / dependent | Whatever declares a dependency and receives its value (a path operation or another dependency). | FA-001.n2, FA-023.n2 |
| `new:fastapi:dependencies:CacheKeyComponent` | quantity | key component | One part of a cache key; for scope it is '' / 'function' / 'request'. | FA-007.n2 |
| `new:fastapi:dependencies:LifetimeEffect` | quantity | lifetime effect | The effect a scope has on when a dependency's exit code runs. | FA-007.n4 |
| `new:fastapi:dependencies:StreamingResponse` | entity | StreamingResponse | A response whose body is streamed. | FA-009.n5, FA-009.n6, FA-009.n7, FA-009.n8 |
| `new:fastapi:dependencies:StreamBody` | operation | stream body | Sending the body of a streaming response. | FA-009.n5, FA-009.n6, FA-009.n7 |
| `new:fastapi:dependencies:Parameter` | entity | parameter / parameters | A parameter of a dependency callable or of a path operation function, of any kind. | FA-012.n1, FA-012.n2, FA-012.n3, FA-012.n3, FA-035.n2, FA-037.n1 |
| `new:fastapi:dependencies:LifespanParameterCondition` | **permission** | condition | The check at registration that rejects every parameter of a lifespan-scoped dependency for which no Depends is found. | FA-012.n3 |
| `new:fastapi:dependencies:LifespanDependencyInstance` | entity | instances | What one run of the application lifespan creates for itself (not said of what). | FA-014.n5 |
| `new:fastapi:dependencies:Application` | entity | FastAPI app / app | The FastAPI app object, on which dependencies can be declared and which has lifespans. | FA-014.n6, FA-027.n3, FA-027.n4 |
| `new:fastapi:dependencies:LifespanValue` | entity | lifespan value | The value of a lifespan dependency, read at request time from the startup cache. | FA-016.n5 |
| `new:fastapi:dependencies:RequestTime` | operation | request time | The time at which a request is handled, as opposed to startup. | FA-016.n5 |
| `new:fastapi:dependencies:YieldPoint` | entity | yield point | The place in a yield dependency where it yields and into which an exception is thrown. | FA-024.n1 |
| `new:fastapi:dependencies:ExceptBlock` | entity | `except` blocks | An except block of a yield dependency around its yield. | FA-024.n2, FA-024.n3 |
| `new:fastapi:dependencies:FinallyBlock` | entity | `finally` | The finally block of a yield dependency around its yield. | FA-024.n4 |
| `new:fastapi:dependencies:OriginalException` | outcome | original exception | The exception the path operation function raised, as re-raised by a yield dependency. | FA-024.n5 |
| `new:fastapi:dependencies:NormalExceptionHandling` | outcome | normal handling | What the client gets for an exception when it is handled as usual (e.g. the 400 of an HTTPException). | FA-024.n5 |
| `new:fastapi:dependencies:PathOperationResult` | outcome | path operation's result | The result the path operation would have returned to the client. | FA-027.n1, FA-027.n3 |
| `new:fastapi:dependencies:ErrorResponse` | outcome | error response | The error response the client receives for an HTTPException. | FA-027.n1, FA-027.n3 |
| `new:fastapi:dependencies:IncludeRouter` | operation | include_router | include_router, one of the sites on which dependencies can be declared. | FA-027.n3, FA-027.n4 |
| `new:fastapi:dependencies:EarlyExit` | **state** | early exit | Exit code running early; opted into per dependency with Depends(scope="function"). | FA-029.n6 |
| `new:fastapi:dependencies:WebSocket` | entity | WebSockets | The WebSocket protocol / a WebSocket connection, as opposed to HTTP. | FA-035.n7 |
| `new:fastapi:dependencies:AssertionError` | outcome | AssertionError | The error raised at declaration time when Depends is both inside Annotated and the default value of one parameter. | FA-037.n1, FA-037.n5, FA-037.n6 |
| `new:fastapi:dependencies:ParameterDefaultValue` | attribute | default value | The default value of a parameter, one place where Depends can be written. | FA-037.n1 |
| `new:fastapi:dependencies:Annotated` | entity | Annotated / Annotated type | An Annotated type annotation that can carry FastAPI markers. | FA-037.n1, FA-037.n2, FA-037.n3, FA-037.n4 |
| `new:fastapi:dependencies:FastApiMarker` | entity | FastAPI marker / FastAPI markers | A marker such as Depends() or Query() carried by Annotated; the last one decides. | FA-037.n2, FA-037.n2 |
| `new:fastapi:dependencies:DependenciesList` | entity | `dependencies=` list | A dependencies= list, each item of which must be a Depends() or an Annotated type whose effective marker is Depends. | FA-037.n3, FA-037.n4 |
| `new:fastapi:dependencies:EffectiveMarker` | entity | effective marker | The marker of an Annotated type that decides what the parameter is. | FA-037.n3, FA-037.n4 |
| `new:fastapi:dependencies:TypeError` | outcome | TypeError | The error raised at declaration time for an invalid item of a dependencies= list. | FA-037.n4 |
| `new:fastapi:dependencies:AssertStatement` | entity | assert statements | The assert statements that raise AssertionError and are stripped under python -O. | FA-037.n5, FA-037.n6 |
| `new:fastapi:dependencies:ConcurrencySlot` | entity | slot | One unit of a limited dependency that a request holds until the end of the request. | FA-041.n1 |
| `new:fastapi:dependencies:Resource` | entity | resources | What is not reserved in advance when limits are applied. | FA-041.n5 |

## Glossary problems met while mapping (glossary NOT changed)

- `fastapi:dependencies:Dependency`: Disambiguation entry offers callable vs declaration, but most statements attribute properties of both to one 'dependency' (it has a scope AND its exit code runs; it is declared with scope=lifespan AND has parameters). 22 mentions stay `ambiguous`; the split cannot be applied without splitting the statement. The entry's definition also names a third meaning (the value) without a candidate. (FA-007.n1, FA-008.n1, FA-008.n2, FA-009.n1, FA-009.n2, FA-009.n3, FA-009.n5, FA-009.n6 ...)
- `fastapi:dependencies:AsgiScope`: Alias 'request scope' of this ambiguous (undetermined) term is the natural spelling of the dependency scope value (ScopeRequest, name 'request scope (dependency)'). FA-009 uses 'request scope' for the scope value; a mechanical matcher would map it to AsgiScope. (FA-009.n7, FA-009.n8)
- `fastapi:dependencies:ApplicationLifespan`: Alias 'application startup' denotes a point in time (the operation Startup), not a lifespan run; FA-014.n1 'called once AT application startup' had to be mapped `ambiguous` between Startup and ApplicationLifespan. (FA-014.n1)
- `fastapi:dependencies:DependencyCache`: Alias 'saved value' names the value held, the term is the store (kind mismatch inside one term). (FA-001.n2)
- `fastapi:dependencies:MaxConcurrency`: Alias 'limited dependency' names a dependency that has the setting, the term is the setting (kind mismatch); followed as `alias` per rule 7.2. (FA-041.n1)
- `fastapi:dependencies:DependencyOverrides`: Aliases 'override' / 'overrides' cover both the mapping app.dependency_overrides and one replacement callable ('an override MAY declare lifespan sub-dependencies'); the latter had to be `related`. (FA-016.n4, FA-016.n3)
- `fastapi:dependencies:PathOperation`: FA-029/FA-035 say the 'path operation' returns / is called, which is true of PathOperationFunction (distinct_from). Surface equals the name so rule 7.1 gives `exact`; the glossary's own definition of ExitBeforeResponseVersion repeats the loose wording. (FA-029.n3, FA-035.n3)
- `fastapi:dependencies:ScopeLifespan`: No alias 'lifespan-scoped' although the sibling terms list 'function-scoped' and 'request-scoped'; the adjective is only reachable through LifespanDependency's alias 'lifespan-scoped dependency'. (FA-014.n1, FA-014.n2, FA-014.n3, FA-014.n4)
- `fastapi:dependencies:CacheKey`: Status ambiguous (undetermined), so every mention of 'cache key' is `ambiguous` although the observations use the word consistently. (FA-001.n1, FA-007.n2)
- `fastapi:dependencies:Framework`: Alias 'FastAPI' collides with 'FastAPI app' / 'FastAPI markers' (the app object and marker classes, not the actor). The controlled-language subject 'the System' is not a surface of Framework, so 30+ statements with 'the System' carry no actor term. (FA-027.n3, FA-027.n4, FA-037.n2)
- `fastapi:dependencies:ExitBeforeResponseVersion`: Constants (three versions, status 422) have descriptive names that never occur in statements; statements use the value literal. Rules section 7 has no label for a value literal; mapped `alias` with a note. (FA-029.n1, FA-029.n3, FA-029.n5, FA-029.n6, FA-035.n4, FA-035.n8)
- `fastapi:dependencies:HttpRequest`: Name 'HTTP request' while its definition includes WebSocket handler invocations; rewriting 'per request' to 'per HTTP request' (required by R7.3) reads narrower than the observation. (FA-001.n1)

## Honest limits

- One mapper, one pass; no second reader. The callable/declaration and stored/request selections are my reading of each statement against the observation and the definition.
- Rewrites make some sentences clumsier (e.g. enum aliases or a parenthesised term name in running text); structure, modality, conditions and numbers are unchanged, and the B linter reports no pattern or modality error on the C file (only the expected concept-id-format errors).
- Many `unmapped` entries are implementation words the normalizer tagged (hooks, blocks, error classes); whether they deserve terms is the maintainer's call under 2.2.
