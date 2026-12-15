# Heldout normalization: medusa (no-glossary variant, frozen rules)

Input: the 15 `medusa` observations of `observations/_heldout/sample.jsonl`.
Output: 95 statements, 15 records, 152 local concepts, 21 failure records. Linter: 0 errors, 0 warnings.
Normalizable: full 14, partial 1 (MED-029), none 0.

## How the files were produced

Every statement text, span, flag, status and vocabulary line was written by hand from the observation's `claim`,
`uncertainty` and `conflicts`. A small scratch script only did bookkeeping: sid numbering, `pattern` / `modality`
computed from the text with the linter's own `classify` / `modality_of`, checking that spans are exact substrings,
and tagging `terms` by matching the hand-written vocabulary surfaces in the statement text (longest surface first,
double-quoted messages excluded). The tags of short surfaces were reviewed and corrected by hand
(e.g. the verb "lock", the literal `{ type: 'order', order }`).

## Judgment calls that another normalizer could make differently

- **Status of code-only parts.** Where the observation is explicit/intended but calls one clause "code-only"
  (MED-008 wider predicate, MED-010 region_id guard, MED-013 undefined profile, MED-016 group membership, MED-028
  errors[0]), that clause got its own `IS OBSERVED TO` statement with `status_basis = stated`. Where the clause could
  not be separated (MED-008 n1-n4, MED-010 n1/n2) the MUST statement carries a `STATUS` ambiguity.
- **MED-011** (documented negative requirement): `IS OBSERVED NOT TO` + `LIMITATION` for the absent checks, `MUST`
  for the documented positive mechanics. Both choices are debatable; see failures.
- **MED-015**: the copied-field list is one statement; test-asserted members were not upgraded to MUST.
- **MED-016**: the five parallel operations are one statement; only members with a parameter were split off.
  `WHEN the order is created` is used for the members although the source says "After the order is created".
- **MED-027 n8**: "is created later by" written `MUST EVENTUALLY` with a MODALITY ambiguity.
- **MED-028**: the three responses of the route are one `table` statement.
- **MED-029**: marked `partial` because its core (what a provider answer of requires_more or error surfaces as)
  is a hedged derivation and two open questions. The step-comment voice is second-hand and qualified
  ("Possible conflict"), so `inferred` / `intended`, confidence low.
- **MED-035**: the general property is lowered to `inferred` (the observation says "exactly one order" is inferred
  from MED-001); the two tested scenarios keep their literal values. MED-001 is not in the sample, so it is only in
  `see_also`.
- **Confidence**: `high` when the statement has no ambiguity and only clear REFERENT / SYNONYM / LIMITATION
  assumptions; `medium` otherwise; `low` set by hand (MED-029 n8, n11).
- **Decisions** = assumptions + ambiguities + non-inherited statuses + residual + dropped + hand-counted
  split/merge/pattern choices (`decisions_breakdown`). Total 167, mean 11.1 per observation.

## Vocabulary

Concept ids follow guide step 9. Different surface forms were not merged unless the same observation equates them
or one is a shortened form in the same observation. Deliberately separate, "possibly the same":
`session` / `payment-session` / `processable-payment-session`; `total` / `cart-total`; `completion` /
`cart-completion` / `first-time-completion` / `explicit-completion`; `cart-item` / `line-item` / `item`;
`workflow` / `completecartworkflow` / `complete-cart`; `webhook-workflow` / `processpaymentworkflow`;
`variant` / `product-variant`; `store-route` / `route`; `provider-webhook` / `payment-webhook` / `webhook`.
Generic words (email, locale, metadata, message, error, amount) are not tagged.

## Where the rules were unclear or did not fit (details in failures.jsonl)

1. A clause-level status cannot be attached to part of a predicate or to an `UNLESS` clause (MED-008, MED-010).
2. "Documented absence of a check" has no modal (MED-011).
3. Mapping / projection tables (MED-015) and partial orders with a parallel group (MED-016) only fit as long list
   sentences; per-member status is lost in the text.
4. Source "must" with intent = observed cannot be written (MED-025).
5. Properties over all interleavings ("serialized", "converge on one order") are kept as opaque predicates
   (MED-025, MED-035).
6. An eventual effect that depends on an external event has no fitting modality (MED-027).
7. A hedged derivation ("read literally, means") has no modal (MED-029).
8. A rule that is the composition of two layers and holds for one entry path only (MED-037): each layer is stated,
   the composed rule is not, because the observation does not state it.
9. `ANY` is defined as "at least one"; free-choice "any" ("with any action", "not stocked at any location") had to
   stay lowercase (MED-022, MED-037).
10. Rule tension: test-coverage sentences go to a SOURCE NOTE (guide step 2) or to `uncertainty_notes`
    (ambiguity.md §4); and a SOURCE NOTE makes an observation partial in controlled-language.md §6 but not in guide
    step 10. `uncertainty_notes` was used; no SOURCE NOTE statement was written.
11. The linter's concept-id pattern rejects `[`/`]` (`errors[0]`), and "one concept per surface per repo" prevents
    the two senses of `requires_more` (session status, webhook action) from getting two concepts.

`detail` was not normalized (guide step 1); what was left there is listed per record in `detail_left`.
No residual text. One heading was dropped (MED-029 "has an asymmetry"); other headings were used
as an `IN` clause (MED-013) or as a subject (MED-022).
