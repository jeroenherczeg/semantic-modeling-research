# medusa — extraction report (researcher A-medusa)

Pinned SHA `3408788c4e86f59b30dbd342075aed84d71edd95`. Status: completed extraction; read-only, no upstream code executed.

## Area and why
**Cart completion → order placement** (`completeCartWorkflow`, the `POST /store/carts/:id/complete` route, and the payment-webhook path that triggers the same workflow). It is one bounded workflow (742 lines, about ten steps) where most of the system's hard rules meet:
- idempotency and per-cart locking;
- a saga with compensation across six modules (cart, order, inventory, promotion, payment, event bus);
- money (authorize, capture, cancel, refund) and stock (reservation, oversell);
- a racing second actor (the provider webhook).

It also has rich in-source documentation and dedicated integration tests, so intended and observed behavior can be separated.

## Boundaries
- **In:** validations at completion, order construction from the cart, reservation creation and location choice, promotion-usage registration and revert, payment authorization and its compensation, the route response contract, webhook-triggered completion.
- **Out:** how cart totals, taxes and promotions are computed before completion; add-to-cart stock checks; fulfilment, returns, order edits; payment-provider implementations; workflow orchestrator internals; locking providers other than in-memory.

## Kinds of behavior found (38: 26 explicit, 9 inferred, 3 unknown)
- Preconditions with exact errors (empty cart, payment sessions, region provider, shipping profiles, tax country).
- Idempotency and concurrency (`order_cart` link as key, cart lock 30 s wait / 120 s TTL, lock skipped when run as a sub-workflow).
- Quantitative rules (reservation = required_quantity × quantity; fractional stock; budget caps; 3 s row-lock timeout).
- Saga and compensation (order deleted, usage reverted, events cleared, payment cancelled or refunded, new session recreated).
- Documented negative requirements (no payment-amount validation; hooks must not mutate the cart; never act on an unrelated cart).
- Cross-actor confluence (storefront vs webhook).

## Hardest to represent
1. **Conditional idempotency** (MED-001/002): "same order on retry" holds only if the re-run validations still pass; what is re-run is determined by step position.
2. **Create-then-undo rules** (MED-020, 024): "cannot oversell" and "inactive promotion" are enforced after the order exists; the requirement is absence of residue after partial failure.
3. **Cross-execution compensation** (MED-032): run A's refund must be skipped if run B succeeded.
4. **Documented non-invariants** (MED-011): order total equal to paid amount is explicitly not guaranteed.
5. **Layered rules** (MED-037): subscriber filter plus workflow condition; neither alone states the rule.
6. **Failure as a 200 tagged union** (MED-028), and an error class that depends on the exception type two layers down (MED-029).
7. **Timing constants hiding safety assumptions** (MED-038).

## Evidence quality
All 142 evidence entries are exact per the validator. Most cite tests or code; a minority cite docs or comments. Core flows are test-backed. Several important branches are code-only and marked `observed`: insufficient stock at completion, the requires_more mapping, the revertUsage asymmetry, and the lock constants. A few test citations rest on titles only, stated in `uncertainty`.

## Conflicts noted
- The test titled "…and fail on concurrent complete" asserts zero failures; the route has an untested CONFLICT path (MED-005).
- `idempotent: false` in config vs "logic is idempotent" in the doc (MED-006).
- The step TSDoc lists four processable statuses, the code five (MED-009).
- Doc "zero total covered by credit lines" vs predicate `total <= 0 && credit_line_total >= 0` (MED-008).
- Doc "no orphaned payment" vs swallowed cancel/refund errors (MED-031).
- Inventory doc "one reservation per variant" vs one per inventory item (MED-017).
- Step comments vs the module's `not_allowed` throw for requires_more (MED-029, unresolved).

## Limitations
- Orchestrator semantics (parallelize, compensation order, `idempotent`/retention, `hasFinished`) were not read, so three items are `unknown` and some inferences depend on them.
- `concurrent-promotions.spec.ts`, the unit tests of `prepareConfirmInventoryInput`, and non-in-memory locking providers were not read.
- No runtime verification.

## Coverage estimate
- **Completion workflow itself:** roughly 75–80% of distinct branches captured. All steps and both hooks' positions were read in full; the order-field mapping is only summarised, and the line-item and tax-line preparation helpers were not opened.
- **Surrounding area** (webhook processing, payment module, promotion usage): perhaps 35–45%, since only the paths that touch completion were read.
- **Platform as a whole:** a small slice, well under 2%.

_(Saved by the research lead from the researcher's final message.)_
