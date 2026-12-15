# Change normalization notes: fastapi

Inputs: `input_changes.jsonl` (12 changes: 9 add, 3 modify). Outputs: `statements_B.jsonl` (step 1, no glossary), `statements_C.jsonl` (step 2, glossary `heldout-v1`, sha256 `40021f2a2e43573265587e5436fd41df9d1c3da1516f209a16bfe2580b4d249a`). Step 1 was written completely before `terminology.md` and the glossary were opened.

## Counts

- changes: 12; statements: 33 (same 33 in C)
- patterns: {'event': 12, 'ordering': 2, 'state': 1, 'ubiquitous': 3, 'conditional': 13, 'formula': 2}
- modality: {'MUST NOT': 4, 'MUST': 28, 'CAN': 1}; all explicit / intended
- confidence: {'high': 10, 'medium': 23}
- recorded assumptions: 30; ambiguities in B: 22; ambiguities added in C by the mapping: 25
- statements whose text changed in C: 0
- term mappings in C: 155 -> exact 70 (45.2%), alias 33 (21.3%), unmapped 25 (16.1%), ambiguous 19 (12.3%), related 6 (3.9%), subtype 2 (1.3%)

## Statements per change

| change_id | op | statements | vs accepted (unchanged / modified / added) | accepted sids without new partner | assumptions | ambiguities B | + in C | text changed in C | mappings |
|---|---|---|---|---|---|---|---|---|---|
| K160.a.FA-035 | modify | 7 | 0 / 7 / 0 | FA-035.n8 | 12 | 0 | 7 | 0 | exact 20, ambiguous 8, alias 7, unmapped 3, subtype 1 |
| K060.a.FA-X04 | add | 1 | - | - | 1 | 2 | 2 | 0 | alias 3, related 1 |
| K160.b.FA-X02 | add | 1 | - | - | 1 | 0 | 1 | 0 | unmapped 2, ambiguous 1, subtype 1 |
| K094.b.FA-X09 | add | 1 | - | - | 0 | 0 | 0 | 0 | exact 4, alias 1, unmapped 1 |
| K017.a.FA-X05 | add | 2 | - | - | 0 | 1 | 2 | 0 | unmapped 2, ambiguous 2, alias 2 |
| K064.a.FA-027 | modify | 8 | 2 / 2 / 4 | - | 8 | 6 | 0 | 0 | exact 28, unmapped 10, alias 8 |
| K094.a.FA-X08 | add | 2 | - | - | 1 | 2 | 0 | 0 | exact 7, alias 2, unmapped 1 |
| K011.a.FA-X01 | add | 2 | - | - | 3 | 2 | 2 | 0 | alias 3, ambiguous 2, exact 2 |
| K096.a.FA-X06 | add | 2 | - | - | 0 | 2 | 3 | 0 | unmapped 4, ambiguous 2, related 1 |
| K087.a.FA-008 | modify | 2 | 0 / 2 / 0 | - | 1 | 1 | 5 | 0 | ambiguous 3, related 2, exact 1, alias 1 |
| K064.b.FA-X03 | add | 2 | - | - | 1 | 3 | 2 | 0 | exact 4, alias 2, unmapped 2, related 2 |
| K096.b.FA-X07 | add | 3 | - | - | 2 | 3 | 1 | 0 | exact 4, alias 4, ambiguous 1 |

## Judgment calls (step 1, no glossary)

1. **Status of every change is explicit / intended** (task rule: a proposed change is a decided requirement). For `modify` this overrides the status the accepted statements had:
   - FA-035: all 7 accepted claim statements were inferred / observed (`IS OBSERVED TO`); the new set is `MUST` / `MUST NOT`. Every statement of this change is therefore `modified`, although the claim differs from the accepted one in one number only (422 -> 400). The edit to the number touches only n4.
   - FA-008.n2: accepted as observed (the observation's uncertainty field said "code only"); the change carries no such qualifier, so `MUST have no computed scope`. The sentence itself is word-for-word unchanged.
   Each such statement carries a `STATUS:` assumption. `status_basis` is `inherited` (from the change), no basis of ambiguity.md section 4 fits a change.
2. **Statements of the accepted observation that come from its `uncertainty` field are not restated.** A change supplies only `new_claim`, and `source_spans` must be substrings of it. FA-035.n8 ("IF a dependency parameter is missing, the System MUST respond with 422", from the uncertainty text) has no new partner; listed under `old_sids_without_new_partner` on the first statement of the change. Not retired, not judged.
3. FA-027 (modify): "the exception is logged and discarded" split into two statements (log entry and discard are separately checkable); "This holds for dependencies declared on include_router and on the FastAPI app" repeated for all four preceding rules (accepted set repeated it for its two rules). Result 8 statements against 4 accepted: 2 unchanged, 2 modified, 4 added. "even though the exit code runs before the response is sent" written as `EVEN IF`; the fact it presupposes is not a statement of its own (IMPLIED ambiguity). The accepted set had the same words under "because" as `rationale`.
4. FA-X07: the "because the computed scope is "request" in both declarations" clause is written as a statement of its own (formula) with `consequence-of` from the cache-key statement, not as `rationale`. Rule conflict: controlled-language.md 6.7 says rationale is not a statement; atomicity.md section 2 says a rule and the base it is derived from are split. Chosen: split, because the clause is a checkable value.
5. FA-X01: "is kept and handed to the following requests" kept as ONE statement (keeping is not observable apart from handing on). FA-X06, FA-X01: the "so ..." clause is its own statement with `consequence-of`.
6. FA-X03: "can replace the outcome" written with `CAN` plus a MODALITY ambiguity (possible outcome, permission or required capability). The part after the colon is a second statement (`refines`), not an example.
7. FA-X04: "once the response has been sent" written as `AFTER` (pattern ordering), TIME ambiguity. FA-X02: "With default error handling" written as `WHILE default error handling is in effect` (words "is in effect" added, IMPLIED assumption).
8. Literal status codes in FA-X08 (503, 200) and FA-X03 (403) kept as stated; QUANTIFIER ambiguity whether the number is the rule or an instance.
9. New local concepts (not merged with accepted ones, guide step 9.7): generator-dependency, scope-argument, code-after-yield, default-error-handling, query-parameter, json-body, registered-handler, request.scope, server, connection, server-log, http-request, dependency-function, oauth2-scope, security, callable, scope-list, handler, handler-result, outcome-of-request. Several are probably the accepted concepts under another name (code after yield / exit code; generator dependency / yield dependency; handler / path operation function; dependency function / dependency callable); SYNONYM ambiguities say so. No `local_vocabulary.jsonl` was written for them (not an assigned output); definitions are in the table below.

## Where the rules did not fit

- The edit procedure of NORMALIZER_GUIDE expects `uncertainty`, `conflicts`, `epistemic`, `intent` with the change and keeps `sid`s. Here only `new_claim` arrives and `sid` is `<change_id>.n<k>`, so alignment is recorded in extra fields: `aligned_old_sid`, `change` (unchanged / modified / added), `supersedes` (sha256 of the old text), `old_sids_without_new_partner`.
- `rules/lint.py` cannot run on these files (its sid pattern is `<OBS>.n<k>`, and it needs an observation record). Checked instead with its `classify`, `modality_of` and `check_text` functions plus own checks: spans are substrings of `new_claim`, one concept per surface (also against the accepted vocabulary), relation targets exist. No errors, no warnings.
- No `observations.jsonl` record exists for a change, so `dropped` / `residual` have no home: nothing was residual; dropped: none in fastapi.
- A `modify` whose only edit is a number forces every statement to change when the accepted status was observed (FA-035: 7 of 7). This is an artefact of the status rule, not of the edit.

## Judgment calls (step 2, glossary heldout-v1)

- `dependency` (13 statements) is the glossary's disambiguation entry (callable or declaration): mapped `ambiguous` everywhere, never selected. This alone is 14 of the 19 ambiguous mappings and adds a SYNONYM ambiguity to those statements. Confidence was not lowered for it.
- `cache key` and `ASGI scope dictionary` map to terms whose status is `ambiguous` (undetermined): label `ambiguous`. `scope` in FA-008.n1 is used for the specified and for the resulting scope in one sentence: `ambiguous`, not selected, text unchanged.
- `scope argument` -> `DependencyScope` (name "scope parameter") as `alias`: the qualifier selects the candidate (terminology 7.3), although the phrase is not a listed alias.
- `generator dependency` -> `YieldDependency` as `alias` (listed alias "generator" plus head noun). Doubtful under "an unlisted paraphrase is not an alias"; flagged.
- `code after yield` -> `ExitCode`, `handler` -> `PathOperationFunction`, `callable` -> `DependencyCallable`, `yield` -> `YieldDependency`: `related` only (unlisted paraphrases). A tool that ignores `related` will not see that FA-X03 / FA-X04 speak about exit code.
- Glossary definitions contain values that some changes contradict (`RequestValidationError`: "HTTP 422 by default"; `ComputedScope`: "request" for generators; `ScopeFunction` / `ScopeRequest`: when exit code runs). Mapped by name only; the claim's own values stay in the text. Not judged.
- The bare word `request` ("once PER request", "the following requests") was not a term in step 1 and was left unlinked (generic word, R7.4), although the glossary has `HttpRequest` as "the unit of once per request".
- No text was changed in step 2 (`text` = `text_b` for all 33): wherever a bare overloaded word occurs it was mapped `ambiguous`, so R7.3 did not apply.

## New local concepts of step 1 (would be `local_vocabulary.jsonl` lines)

| concept | kind | definition | surfaces |
|---|---|---|---|
| `fastapi/generator-dependency` | entity | Dependency written as a generator (FA-X04). Possibly the same as yield dependency / generator. | generator dependency |
| `fastapi/scope-argument` | setting | The scope argument given to Depends (FA-X04, FA-X05). Possibly the same as scope. | scope argument |
| `fastapi/code-after-yield` | entity | Code of a dependency after yield (FA-X04, FA-X03). Possibly the same as exit code. | code after yield |
| `fastapi/default-error-handling` | state | Error handling when no custom handling is installed (FA-X02). | default error handling |
| `fastapi/query-parameter` | entity | Query parameter received by a dependency (FA-X02). | query parameter |
| `fastapi/json-body` | entity | JSON body of the 422 answer listing errors under "detail" (FA-X02). | JSON body |
| `fastapi/registered-handler` | entity | Handler registered for an exception type (FA-X09). | registered handler |
| `fastapi/request.scope` | entity | The ASGI scope dictionary exposed as request.scope (FA-X05). | ASGI scope dictionary |
| `fastapi/server` | actor | The component that builds the ASGI scope dictionary for each connection (FA-X05). | server |
| `fastapi/connection` | entity | Connection for which the ASGI scope dictionary is built (FA-X05). | connection |
| `fastapi/server-log` | entity | Log of the server, where an exception raised by exit code appears (FA-X08). | server log |
| `fastapi/http-request` | entity | One HTTP request being handled (FA-X01). | HTTP request |
| `fastapi/dependency-function` | entity | The function of a dependency (FA-X01). Possibly the same as dependency callable. | dependency function |
| `fastapi/oauth2-scope` | entity | OAuth2 scopes passed with Security(dep, scopes=[...]) (FA-X06). | OAuth2 scopes |
| `fastapi/security` | entity | Marker Security(dep, scopes=[...]) with which a dependency is required with OAuth2 scopes (FA-X06). | Security |
| `fastapi/callable` | entity | The callable required as a dependency (FA-X06). Possibly the same as dependency callable / dependency. | callable |
| `fastapi/scope-list` | entity | List of scopes with which a callable is required (FA-X06). Possibly the same as OAuth2 scopes. | distinct list, scope lists |
| `fastapi/handler` | entity | The handler of a request (FA-X03). Possibly the same as path operation function. | handler |
| `fastapi/handler-result` | entity | The handler's result that the client would otherwise get (FA-X03). Possibly the same as path operation's result. | handler's result |
| `fastapi/outcome-of-request` | entity | What the client gets for a request (FA-X03). | outcome of a request |

## Proposals for unmapped mentions (terminology.md section 10)

| proposed_id | kind | definition (from the claim only) | surfaces | nearest terms considered |
|---|---|---|---|---|
| `new:fastapi:dependencies:Parameter` | entity | Parameter of a path operation or dependency, request-derived or not. | parameters | fastapi:dependencies:RequestDerivedParameter (narrower) |
| `new:fastapi:dependencies:SiblingDependency` | entity | Another dependency of the same request whose own inputs are valid. | sibling dependencies | fastapi:dependencies:Dependency (ambiguous bare word) |
| `new:fastapi:dependencies:WebSocket` | entity | WebSocket connection, as opposed to an HTTP request. | WebSockets | fastapi:dependencies:HttpRequest (alias 'requests (HTTP and WebSocket)' covers both) |
| `new:fastapi:dependencies:DefaultErrorHandling` | state | Error handling in effect when the application installs none of its own. | default error handling | fastapi:dependencies:ValidationErrorStatus (the default status, a constant; not the mode) |
| `new:fastapi:dependencies:ValidationErrorBody` | outcome | JSON body of the answer to an invalid request, listing the errors under "detail". | JSON body | fastapi:dependencies:RequestValidationError (the error, not its body) |
| `new:fastapi:dependencies:ExceptionHandler` | entity | A handler registered with the application for an exception. | registered handler | - |
| `new:fastapi:dependencies:Server` | actor | The component that builds the ASGI scope dictionary for each connection. | server | fastapi:dependencies:Framework (FastAPI itself; the claim says the server) |
| `new:fastapi:dependencies:Connection` | entity | What the server builds one ASGI scope dictionary for. | connection | fastapi:dependencies:HttpRequest (a request, not said to be the same as a connection) |
| `new:fastapi:dependencies:PathOperationResult` | outcome | The result of the path operation that the client receives. | path operation's result | fastapi:dependencies:PathOperation; fastapi:dependencies:PathOperationFunction |
| `new:fastapi:dependencies:IncludeRouter` | entity | Declaration site include_router for dependencies. | include_router | fastapi:dependencies:DependencyDeclaration |
| `new:fastapi:dependencies:FastApiApp` | entity | The FastAPI app as a declaration site for dependencies. | FastAPI app | fastapi:dependencies:Framework (alias 'FastAPI' is the framework as actor, not the app object) |
| `new:fastapi:dependencies:ServerLog` | entity | Log of the server. | server log | - |
| `new:fastapi:dependencies:OAuth2Scope` | entity | OAuth2 scopes passed with Security(dep, scopes=[...]). | OAuth2 scopes | fastapi:dependencies:Scope (overloaded; no OAuth2 candidate); fastapi:dependencies:DependencyScope (distinct: the lifetime scope) |
| `new:fastapi:dependencies:Security` | entity | Marker Security(dep, scopes=[...]). | Security | fastapi:dependencies:DependencyDeclaration (Depends) |
| `new:fastapi:dependencies:ScopeList` | entity | A list of OAuth2 scopes with which a callable is required. | distinct list, scope lists | new:fastapi:dependencies:OAuth2Scope |
| `new:fastapi:dependencies:RequestOutcome` | outcome | What the client gets for a request. | outcome of a request | new:fastapi:dependencies:PathOperationResult |
| `new:fastapi:dependencies:HandlerResult` | outcome | The result of the handler. | handler's result | new:fastapi:dependencies:PathOperationResult |

Unmapped mentions whose kind would be setting, state or actor (must be flagged, terminology.md section 7): `new:fastapi:dependencies:DefaultErrorHandling`, `new:fastapi:dependencies:Server`.

## Related / ambiguous / subtype mappings (all flagged)

| surface | concept | mapping | uses |
|---|---|---|---|
| ASGI scope dictionary | `fastapi:dependencies:AsgiScope` | ambiguous | 2 |
| cache key | `fastapi:dependencies:CacheKey` | ambiguous | 2 |
| dependencies | `fastapi:dependencies:Dependency` | ambiguous | 1 |
| dependency | `fastapi:dependencies:Dependency` | ambiguous | 13 |
| scope | `fastapi:dependencies:Scope` | ambiguous | 1 |
| callable | `fastapi:dependencies:DependencyCallable` | related | 1 |
| code after yield | `fastapi:dependencies:ExitCode` | related | 2 |
| handler | `fastapi:dependencies:PathOperationFunction` | related | 1 |
| yield | `fastapi:dependencies:YieldDependency` | related | 2 |
| query parameter | `fastapi:dependencies:RequestDerivedParameter` | subtype | 1 |
| sibling yield dependencies | `fastapi:dependencies:YieldDependency` | subtype | 1 |
