# Keep an Order Problems item for eBay resale

Implemented on December 21 and included in the December 24 combined release.
See the [combined release receipt](aws/RELEASE_2026-12-24_REMAINING_WORKFLOWS.md)
for the actual migration and deployment status. The motivating order's
disposition is left for the operator to choose through the new action.

Order **04-15588-38828** has one local Receiving return-needed episode for
Lego Harry Potter Years 5-7, Nintendo 3DS (ASIN `B0051TLC9I`). A scoped production
read confirmed `return_pending`, no saved marketplace, and no external eBay
return, inquiry or case identifiers. Its problem case is
`5b3068c1-16c0-4d46-adea-a6ebd637fdb9` and purchase item is
`85686f12-56b4-4638-8bde-75842647c143`.

## Operator behavior

The Order Problems detail drawer has **List on eBay instead of return**. Clicking
it closes the local episode, records an operator timeline entry, selects eBay
as the item's marketplace and returns the item to Receiving (`delivered`).
It applies to the selected purchase item, including its quantity, rather than
all lines in the supplier order. The optional workflow note is included.

Receiving preserves the saved eBay destination when opening the detail and when
initializing or updating a draft. The operator still verifies receipt and
quantity there. The action does not create an eBay listing, mark an item Received
or Listed, change purchase cost, or cancel an external eBay return.

The choice is available for open local Return Needed episodes whose item is
Return Pending. Existing provider cases, return shipping/labels, replacements,
refund activity, excluded purchase items and another open episode block the
transaction. The drawer explains unavailable choices; the backend rechecks the
current records when saving. Dismissing the drawer records no decision.

## Implementation and release

- `web/app/purchases/KeepForEbayAction.tsx` owns the explicit action and busy state.
- The Order Problems GET decorates each row with backend eligibility and reason.
- The authenticated actions API calls `mbop_keep_problem_item_for_ebay`.
- Migration `20261221213944_mbop_keep_problem_item_for_ebay.sql` adds a
  service-role-only, security-invoker RPC. Item, case, unverified return-package
  links and event are updated in one transaction. Receipt observations and
  quantities are preserved. A repeated request returns the recorded result
  without resetting later Received or Listed inventory.
- The terminal event uses existing `close_no_refund` semantics, with
  `raw_json.action = keep_for_ebay` and `resolved_reason = kept_for_ebay_resale`.
  Existing eBay problem syncs recognize this operator closure. No scheduler
  change is required.

Before releasing the web change, verify the linked Supabase project is
`froeucjkcepuhgwisped`, run `supabase.cmd migration list --linked`, reconcile the
complete shared history and run `supabase.cmd db push --linked --dry-run`.
Run migration list again before the actual documented `db push`. Apply only the
reviewed pending migration; do not rewrite previously applied migrations.
Then use the normal committed-source AWS web deployment and stable-task checks.
Verify the authenticated production drawer and Receiving destination in the
browser. Local checks do not establish deployed behavior.

## Validation

- Six real PostgreSQL transaction tests in an isolated Docker PostgreSQL 17
  container passed: item scope, cost/quantity/receipt preservation, receiving
  destination, terminal audit entry, retries after receipt/listing, stale/external
  conflicts, rollback when event insertion fails and server-only access.
- Node action tests passed: authenticated RPC, request scope, eligibility,
  conflict/error propagation, explicit click and duplicate-click busy state.
- Receiving interaction regression passed: eBay defaults without Amazon-only
  validation, dismissal with no writes, draft discard and existing reference
  loading behavior. Existing Order Problems item-scope regression passed.
- Eight existing Python eBay problem item-identity tests passed.
- TypeScript check and local production build passed. Focused lint passes for the new helper/component,
  actions route and edited drawer. Full-file lint of the GET route and Receiving
  page still reports six pre-existing errors, reproduced against HEAD: four
  explicit-any errors and two set-state-in-effect errors. Those sections were
  not changed.
