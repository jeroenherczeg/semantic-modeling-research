# actual — extraction report (researcher A-actual)

Repo `actualbudget/actual` @ `20b629eb05a7dcecb9543621228fee1b93347bbf`. Status: completed extraction, 38 observations (25 explicit, 10 inferred, 3 unknown), 130 evidence entries, all quotes validated exact.

(Saved by the research lead from the researcher's final message; the agent harness blocked the subagent from writing report files.)

## Area and why

**Envelope-budget month arithmetic**: how a category balance, "To Budget", overspending, rollover and "hold for next month" are computed month to month, plus the actions that move budgeted money (transfer, cover, copy, average, zero) and the month range these rules run over.

Chosen because it is small in code (about 1,850 lines in `packages/loot-core/src/server/budget/{envelope,actions,base}.ts`), has user docs, tests and a public API, and is dense in real rules: recurrences across months, sign conventions, clamps, integer money, and a mode switch (envelope vs tracking).

## Boundaries

Covered: `envelope.ts`, `actions.ts`, `base.ts`, their tests, the budget parts of `api.ts` and `main.test.ts`, `docs/budgeting/index.md`, `docs/getting-started/tracking-budget.md`, the API reference entries, and three UI files that decide which hold actions are offered.

Excluded: goal templates/automations, schedule templates, end-of-month cleanup, reports, the sync/CRDT layer, undo internals, the spreadsheet engine, e2e tests. Tracking budget was read only as a contrast.

## Kinds of behavior found

- Derived-value formulas (balance, To Budget, from-last-month, overspent) — ACT-001..005.
- Precedence and flag semantics (manual vs auto hold; one `carryover` field with two meanings) — ACT-006, 007.
- Guarded, saturating actions and their unguarded siblings — ACT-008, 018..021.
- Entry-point differences (UI vs API) — ACT-009, 013, 014.
- Range/horizon and session-dependent state — ACT-015..017.
- Bulk-action scope rules — ACT-023..025, 028.
- Global invariants (integer money, mode separation, conservation on category delete) — ACT-026, 029, 030.
- Open questions — ACT-036..038.

## Hardest cases to represent

1. **Recurrences with a base case** (ACT-001, 032): a balance is defined by the previous month's balance; the rule has no single "state".
2. **Conservation split across two formulas** (ACT-003): a deficit must appear exactly once, in the category or in To Budget. Nothing states this; two formulas reading the same flag produce it.
3. **Rules by omission** (ACT-005, 019, 033): no floor on rolled-over To Budget, no overdraft check on category transfer, a hold never re-validated. The behavior is the missing guard.
4. **"Forever" as finite fan-out** (ACT-011, 015): a flag meant for all future months is written per existing month, so its duration depends on the horizon rule and on time passing.
5. **Zero as "absent"** (ACT-006, 010, 023): a manual hold of 0 falls back to auto hold; "no row last month" and "0 last month" are treated differently by two copies of the same feature.
6. **Silent partial fulfilment** (ACT-008, 018, 020, 021): the postcondition is "as much as allowed", with no error.

## Evidence quality

Tests are good for the newer actions (transfer-available, cover-overbudgeted, copy-until-year-end, averages, range, hidden categories, category delete). The core carryover/hold arithmetic has docs and code but no direct test that I found (ACT-038); it is corroborated only through fixtures. Hold, cover-overspending, category transfer and movement notes have no tests. Of 38 observations, 16 cite a test, 17 cite docs, and 8 rest on code or comments only.

## Docs/code conflicts

- Auto hold span: docs "following 12 months"; code "until the latest existing month" (ACT-011).
- Rollover overspending: docs "all future months"; code bounded the same way (ACT-015).
- API reference for `holdBudgetForNextMonth`: argument named `value`, returns `Promise<null>`; code takes `amount` and the action returns a boolean (ACT-009).
- API `forNextMonth` reports only the manual hold, so the reported fields do not add up under auto hold (ACT-014, inferred, not executed).
- Whole-month vs per-group "copy last month" differ on categories with nothing budgeted (ACT-023).

## Limitations

Nothing was executed; inferred behaviors come from reading formulas. Sync and undo were not read, so concurrency and atomicity are recorded as unknowns. UI coverage is limited to three files; other menus may add constraints (for example on transfer amounts).

## Coverage estimate

Roughly 70–80% of the envelope arithmetic and budget-moving actions: every cell in `envelope.ts` and every exported action in `actions.ts` except the weekly average and goal setters is reflected in an observation. Of the wider "budgeting" feature (templates, cleanup, tracking summaries, UI), perhaps 25%.
