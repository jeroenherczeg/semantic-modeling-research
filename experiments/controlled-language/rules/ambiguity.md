# Ambiguity, assumptions, status and forbidden transformations

The normalizer rewrites form, never meaning. Wherever the controlled form needs something the observation does not give,
the normalizer **records** instead of deciding.

## 1. Three places to record

| field | use when | effect on `text` |
|---|---|---|
| `assumptions` | You made an interpretation in order to write the sentence, and you are fairly sure of it. | The text contains your reading. |
| `ambiguities` | Two or more readings are plausible and a human must choose. | The text must not choose: keep the source wording, if necessary inside `[[ ... ]]`. |
| `confidence` | `high`: the statement is a re-arrangement of the source words. `medium`: at least one assumption or ambiguity touches what the statement requires. `low`: the statement could mean something the observation does not (always for a doc-voice reading that the observation itself qualifies with "reads as"). | |

Every entry is `CODE: free text`. The codes are closed (the linter checks the shape, not the list):

| code | flag it when | pilot count |
|---|---|---|
| `ACTOR` | The observation names several components (server, client, UI, worker, job) and does not say which one performs this behavior. (No flag when no actor is named at all: the subject is then `the System`.) | 0 |
| `MODALITY` | The source uses "should" for system behavior, or "can / may / will / would / cannot" where obligation, permission, possibility and prediction are different statements. Also "only if" where sufficiency matters. | 10 |
| `QUANTIFIER` | Scope of "all / every / any / each / only / both", of a parenthesis, or of a modifier ("truncated to 200 chars" applies to what?). | 7 |
| `BOUNDARY` | Inclusive or exclusive bound not stated; "between"; "floored at"; "first"/"last" without an order; approximate bounds. | 3 |
| `ELSE` | A condition decides a **value or a response** and the other branch is not stated; or a table has no `OTHERWISE` and the cases are not evidently exhaustive. Not flagged for "side effect happens only if X" (the other branch is then "no effect", by convention). | 3 |
| `SYNONYM` | Two different words may name the same thing (`the amount already held` / `the existing manual hold`), or one word names two things (`trashed`). As an assumption only if the observation itself equates them. | 16 |
| `REFERENT` | A pronoun or "that / the same / such / beyond that / as for X" had to be resolved to write a standalone sentence. Assumption if clear, ambiguity if not. | 9 |
| `SCOPE` | Which interface, mode or product variant the rule holds for is not stated; a limit or dedup rule has no stated scope. | 3 |
| `TIME` | When a condition is evaluated, or what "immediately / afterwards / next" is measured from, is not stated. | 0 |
| `UNIT` | A number has no unit. | 0 |
| `STATUS` | The observation's status cannot be assigned to this clause with certainty (see §4). | 2 |
| `CONFLICT` | Sources disagree and the observation does not say which is authoritative. | 8 |
| `IMPLIED` | Content that is implied but not stated was needed (assumption), or you refrained from adding it (ambiguity). | 15 |
| `LIMITATION` | (assumption only) `IS OBSERVED TO` used with `intent = intended` because the behavior is an acknowledged limitation. | 5 |

Do **not** flag: missing information that the statement does not need; things another observation answers (add a relation instead);
your doubts about whether the behavior is sensible.

## 2. The ambiguous segment

If choosing a reading would change what a test of the statement checks, the disputed words stay verbatim in `[[ ... ]]`
and the statement gets an `ambiguities` entry (linter-enforced) and `confidence` at most `medium`.

ACT-016.n1 `The first budget month MUST EQUAL [[3 months before the earliest transaction's month (or the current month if there are no transactions)]].`
with `REFERENT: with no transactions, is the first month 'the current month' or '3 months before the current month'?`

## 3. Mapping of source wording (what you may do without a flag, and what needs one)

| source says | write | flag |
|---|---|---|
| "must", "is required", "always X" in a doc/test/spec | `MUST` (if intent = intended) | none |
| "does X", "returns X" with intent = observed / unclear | `IS OBSERVED TO` | none |
| "must not", "never", "cannot", "is not allowed" | `MUST NOT` / `MUST NEVER` or `IS OBSERVED NOT TO`, by intent | `MODALITY` if "cannot" might mean inability rather than prohibition |
| "should" about the client, user, SDK | `SHOULD` | none |
| "should" about the system | `SHOULD` | `MODALITY: obligation or recommendation?` |
| "can", "may", "might", "is possible" | `CAN` if a possible outcome; `MAY` if a permission | `MODALITY` when both readings are plausible |
| "will", "would" (prediction, hypothetical) | `IS OBSERVED TO`, `epistemic` not above `inferred`; a doc's or test title's "will/should" in a conflict → `MUST` with `source_voice` | `MODALITY` always |
| "only if", "only when" | `ONLY IF` | `MODALITY` if the observation may also mean "if" |
| "if" | leading `IF` or `WHILE` | none |
| "unless", "except when", "is skipped when" | `UNLESS` | none |
| "e.g.", "for example", "such as" | keep the list in parentheses as written, or `examples` field | never make the list exhaustive |
| "at least / at most / more than / N or more / >=" | same words or same operator | never convert (`> 9` is not rewritten to `AT LEAST 10`) |
| "asynchronously", "in the background", "afterwards" | `EVENTUALLY` | `IMPLIED` assumption |
| "I found no X", "no X exists in the code I read" | `non-guarantee`, scoped with `IN <what was read>` | `IMPLIED` assumption |
| "could not establish whether X" | `UNKNOWN: ...?` | none |
| "regardless of X", "even if X" | `EVEN IF X` | none |

## 4. Status per statement

Every statement has its own `epistemic` and `intent`, plus `status_basis` saying where they come from.

| `status_basis` | meaning | allowed result |
|---|---|---|
| `inherited` (default) | Copied from the observation. | identical to the observation |
| `stated` | The observation's text gives this clause its own status ("(inferred)", "untested", "code-only", "read from the ternary", "the stated intent is", "whether intended is not stated", "the test shows"). The words that say so must be inside `source_spans`. | whatever the text says, up or down |
| `uncertainty-default` | The statement is a behavior claim taken from the `uncertainty` field and the text gives no status. | `epistemic` = the weaker of `inferred` and the observation's; `intent` = `unclear` unless the observation's is `observed` |
| `voice` | The statement is what one **source** says, taken from `conflicts` (or from the claim when it attributes a sentence to "docs", "the test title", "a comment"). `source_voice` names the source. | doc / test / spec voice: `explicit`, `intended`; if the observation qualifies the reading ("reads as", "could be read as"): `inferred`, `intended` |
| `unknown-obs-fact` | A fact that an `unknown` observation reports as found while looking (in claim or uncertainty). | `inferred`, intent inherited |

Hard limits (linter-enforced):

- `epistemic` is never stronger than the observation's unless the basis is `stated`, `voice` or `unknown-obs-fact`.
- `epistemic = unknown` appears only on `open-question`, `source-note` and `unpatterned` statements. An `open-question` is always `unknown`.
- `MUST`, `MUST NOT`, `SHOULD`, `SHOULD NOT` require `intent = intended`.
- `IS OBSERVED TO` with `intent = intended` requires a `LIMITATION:` assumption.

When the `uncertainty` text weakens **part** of an explicit claim ("Per-IP keying is inferred from ...") and the part cannot be split off
without breaking a "never split" rule, keep one statement with the observation's status, put the note in `uncertainty_notes`, and add a `STATUS` ambiguity (PB-009.n1).

### Where the observation's `uncertainty` text goes

| kind of sentence | destination |
|---|---|
| a behavior claim ("With exactly 9 ... the code creates a 10th") | its own statement (`uncertainty-default` or `stated`) |
| a caveat about one or several statements ("No test asserts timing", "docs do not say whether ...") | `uncertainty_notes` (verbatim) on those statements |
| a method note about what was or was not read | `uncertainty_notes` of the statements it limits, or `dropped` with reason "method note" |
| a comparison or derivation you cannot put in controlled form | `residual` |

## 5. Source conflicts

The `conflicts` field is never summarized away.

1. If it attributes a **different behavior** to another source ("Docs say X; code does Y"): write the other source's behavior as its own statement
   (`status_basis = voice`, `source_voice`), and link the two with `conflicts-with`. Both get a `CONFLICT` ambiguity unless the observation says which one is right.
2. If it reports loose or misleading **wording** in a source that the observation itself resolves (PB-004: test names say "< 9" while the rule is "more than 9"):
   put the text verbatim in `source_conflict` on the statements concerned; no extra statement.
3. If it points to another observation ("Tension with TMP-005"): relation `conflicts-with` (or `exception-of`, if the text says "qualifies / exception") to the observation id, with the sentence as `note`, and the text in `source_conflict`.
4. Never write the statement the way the "better" source has it and drop the other. Never merge the two into one sentence with "or".

## 6. Forbidden transformations

1. **Observed → required.** Never `MUST` for behavior whose intent is `observed` or `unclear`.
2. **Limitation → obligation.** Never `MUST` for a documented shortcoming ("MUST be lost").
3. **Absence of evidence → prohibition.** "No guard was found" is never `MUST NOT` and never `IS OBSERVED NOT TO` unless the observation states the absence as a fact of the code it read.
4. **Unknown → non-guarantee.** "Could not be established" stays `UNKNOWN:` (pilot error on TMP-040, corrected).
5. **Possibility → rule**, and rule → possibility. "can" is not "does".
6. **Example → rule.** "e.g." lists stay open; fixtures and scenarios stay in `examples`.
7. **Necessary → sufficient.** `ONLY IF` is not `IF`.
8. **Changing a number, operator, unit, bound or default**, including "equivalent" rewrites (`> 9` → `>= 10`, 180 s → 3 min).
9. **Renaming or merging terms.** Two surface forms get one concept only if the observation equates them.
10. **Resolving a conflict or an ambiguity**, including by choosing the more plausible reading.
11. **Adding the missing branch, actor, scope or trigger** as fact. If the sentence needs one, use the default subject, or record an `IMPLIED` assumption, or leave it out and flag `ELSE` / `SCOPE`.
12. **Upgrading status** (inferred → explicit, unknown → inferred) outside the bases of §4.
13. **Dropping silently.** Every sentence of `claim`, `uncertainty` and `conflicts` ends up in a `source_spans`, a verbatim side field
    (`uncertainty_notes`, `source_conflict`, `rationale`, `examples`), `residual` or `dropped`. The linter reports the share of characters carried.
14. **Strengthening "roughly / about / appears"** into an exact bound, or dropping the hedge.
