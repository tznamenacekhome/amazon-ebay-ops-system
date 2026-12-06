# December 6, 2026: Separate supplier returns per purchase item

Order 08-15431-10959 contains Goosebumps and Harvest Moon. Both had independent eBay returns and labels, but the sync selected an item using workflow priority and then reused an open case anywhere on the order. Both artifacts repeatedly overwrote one episode; Harvest Moon retained its receiving Return Needed episode.

The sync now resolves creationInfo.item.itemId + transactionId against supplier_sku / original transaction identity before applying split-item and workflow preferences. Missing or ambiguous multi-item identity is skipped. Inquiry/case purchase-line indexes use the same line matching. Provider artifact matching is scoped to the correct item, then the open item episode; there is no supplier-order case fallback. A distinct existing return/inquiry artifact cannot be overwritten. Terminal artifact lookup precedes an unrelated open episode. Manual split children remain eligible only within the matched parent line.

The Order Problems API suppresses derived candidates by purchase item rather than supplier order, preserving other items' independent problems. Existing one-open-episode-per-item storage supports this use case; no schema migration is needed.

Recovery helper: scripts/repair_order_problem_return_items.py reads only saved case/event snapshots for a specified order. It checks the expected purchase UUID and project reference, validates all mappings before writes, and defaults to dry run. It makes no eBay requests. Both original snapshots remain available in order_problem_events.

Validation: eight Python regression tests cover independent returns and labels, repeated syncs, ambiguous/contradictory identity, terminal episodes, split matching and inquiry indexes. itemScope.test.mjs verifies per-item API suppression. TypeScript no-emit check passed.

Dry-run recovery confirmed Harvest Moon return 5335158680 / tracking 9302011085400000955624 maps to bd687385-0e7e-4ea9-840b-6392971d3c34, while Goosebumps return 5335158778 / tracking 9302011085500000679671 maps to e50ef452-654f-487f-9a4a-23fd6e33e453. Both saved provider states are ITEM_SHIPPED.

Deployment and recovery receipts will follow after verification. Scheduler deployment must use a clean committed build context so unrelated Amazon COGS work is excluded, and must update only the returns-order-problems schedules using their current task definition as the base.
