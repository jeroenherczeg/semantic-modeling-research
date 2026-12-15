# Typed assertions (variant D) - fastapi

## Counts

- Specification: 66 / 72 statements typed, 71 assertions (postcondition 3, quantity 68)
- Changes: 33 / 33 statements typed, 37 assertions (quantity 37)
- Registry: 91 (subject, attr, unit) entries (16 first used by a change), 0 (entity, event), 2 actions

## Untyped statements by category

### spec (6 untyped)

- obligation on the application developer / permission (MAY) without a fixed value: 2 (FA-016.n2, FA-016.n4)
- value passing / procedural step without a checkable value: 1 (FA-001.n2)
- value is a disjunction or relative reference, not a fixed value: 1 (FA-007.n1)
- observation about rejection with no named outcome: 1 (FA-012.n3)
- unresolved referent ([[...]]): 1 (FA-037.n5)

### changes (0 untyped)


## Conventions used in this repository

- `subject` is the full glossary concept id wherever the glossary has the concept. Local subjects (no concept): `connection`, `response`, `annotated_parameter`, `dependencies_list_item`, `assertion_error_checks`, `python_interpreter`, `dependency_value`, `validation_error_response`.
- "yield dependency / generator dependency / uses yield" in a condition is always `DependencyCallable.is_generator = true`, "not a generator / without yield" is `false` (glossary: a yield dependency is one whose callable is a generator).
- "scope not specified / no scope argument / no explicit scope" is `DependencyScope.specified = false`; an explicit scope is `DependencyScope.value = "function" | "request" | "lifespan"`.
- Ordering statements (X runs BEFORE/AFTER Y) are quantities with a symbolic value `before` / `after` on an attribute `runs_relative_to_<reference point>`; the schema has no ordering kind.
- `IN HTTP` / `IN WebSockets` is the condition `connection.protocol`; `IN versions ...` is the condition `Framework.version` with the range text as a symbol.
- Status is carried as `"status": "<epistemic>/<intent>"` on every assertion of a statement that is not explicit/intended.
- Statements of a change that repeat a specification statement family (FA-035, FA-027, FA-008) were typed with the same template as the specification, with the values of their own text.

## Schema gaps

- No ordering / temporal relation: FA-009.n1-n3, n5-n8, FA-014.n3-n4, FA-023.n1, n3, n4, FA-029.n1-n5, FA-041.n3, K060.a.FA-X04.n1 are encoded as symbolic `before`/`after` quantities. Transitive contradictions (A before B, B before C, C before A) cannot be found.
- No version ranges: `Framework.version` values are symbols ("before 0.106.0", "0.106.0-0.117.x", "0.118.0", "0.121.0"); "from version X onward" cannot be compared with a range (FA-029.n1-n6).
- No disjunctive or relative value: FA-007.n1 ("the explicit scope or nothing") left untyped; FA-027.n3/n4 and the K064.a copies fold "include_router or the FastAPI app" into one boolean condition.
- No negated-exception form: the UNLESS clause of FA-001.n1 ("unless the declarations do not produce the same cache key") is folded into the attribute name `calls_per_http_request_per_distinct_cache_key`.
- No "replaces" relation between outcomes: FA-027.n1/n3 ("error response instead of the result") is two boolean quantities; a response status that is only named by reference ("the 400 of the HTTPException", "the error response of the HTTPException") has no number to type.
- Error outcomes of a check: a precondition plus a postcondition of the same action that describes the error case would be reported as a conflict by the precondition/postcondition rule, so rules with a stated error (FA-012.n1/n2, FA-037.n3/n4) are typed as quantity (the rule) plus postcondition (the error), never as precondition.

## Doubts about shared subject / attr

- `ValidationErrorStatus.value`: used for FA-035.n4 ("RequestValidationError (HTTP 422 by default)", modality default), FA-035.n8 ("respond with 422" for a missing parameter, modality always; the statement maps 422 to this concept) and K160.b.FA-X02.n1 ("answer the request with status 422" under default error handling, modality default). K160.b does not name RequestValidationError; it was put on this entry because the glossary definition (status with which a validation failure is reported by default) fits the sentence. It could also be read as `Client.response_status`.
- `Client.response_status` (FA-027.n2/n4 "the 200 result", K094.a "the 200 response", K094.b "a 500 response", K064.b "a 403") versus `ValidationErrorStatus.value`: both are HTTP statuses of a response, kept apart because the glossary has a dedicated constant for validation.
- `ComputedScope.value` for FA-008.n1 and K087.a.FA-008.n1: the text says "the scope of the dependency" and the mapping marks "scope" ambiguous. Read as the computed (effective) scope because the scope is stated for the case that none is specified. FA-009.n4 ("the default of scope") is on `DependencyScope.value` with modality default instead; the two are not compared by the method.
- `DependencyCallable.called_again_for_later_http_request`: FA-001.n4 ("a second HTTP request ... call again") and K011.a.FA-X01.n2 ("MUST NOT run the dependency function again for the following requests"); judged the same attribute. K011.a.FA-X01.n1 ("keep the value and hand the value to the following requests") does not name the dependency cache, so it is on a local subject `dependency_value` and not on `DependencyCache.spans_http_requests`.
- `ExitCode.runs_relative_to_send_response`: K060.a.FA-X04.n1 says "the code after yield" (mapped `related` to ExitCode); treated as the exit code.
- `DependencyCallable.calls_per_http_request_per_distinct_cache_key` (FA-001.n1, FA-007.n3) versus `calls_per_http_request_per_distinct_scope_list` (K096.a.FA-X06.n2) versus `YieldDependency.setups_per_http_request` (K096.b.FA-X07.n3): three spellings for "how often is it called per request", kept apart because each sentence counts per a different unit.
- `CacheKey.same_for_unscoped_and_request_scoped_declaration`: FA-007.n2 (non-generator, value false) and K096.b.FA-X07.n2 (yield dependency, value true) share the attribute and are separated only by the `is_generator` condition.

## Judgment calls

- FA-001.n1 "ONLY once" typed as `eq 1` (the statement lists "at most once or exactly once" as an ambiguity).
- FA-007.n2 was split into two assertions (function / request) because the sentence names both explicit scopes.
- FA-012.n1 (MAY have ONLY) typed as a fixed-value fact with condition scope = lifespan.
- FA-024.n1-n5: effects of an exception raised by the path operation function are boolean quantities under the condition `PathOperationFunction.raises_exception`; no action concept exists for "raises".
- FA-029.n6 and FA-041.n1 and K064.b.FA-X03.n1 (MAY / CAN) use modality `possible`.
- FA-035.n4: "one RequestValidationError" also typed as a count of 1.
- FA-037.n1/n4: "AT declaration time" uses the glossary operation RouteDeclaration although the term is marked ambiguous.
- FA-037.n6 typed on local subjects (python -O strips the asserts); FA-037.n5 not typed because its subject is an unresolved referent.
- K064.b.FA-X03.n2 and K094.a.FA-X08: the status in `HTTPException(403)` / `HTTPException(503)` is a condition `ExitCode.raised_http_exception_status`; "a 403 in place of the handler's result" gives `response_status = 403` and `receives_path_operation_result = false`.
- K064.a.FA-027.n3: the EVEN IF clause ("even if the exit code runs before the response is sent") is not typed.
- K160.b.FA-X02.n1: "WHILE default error handling is in effect" is expressed as modality `default`, not as a condition.
