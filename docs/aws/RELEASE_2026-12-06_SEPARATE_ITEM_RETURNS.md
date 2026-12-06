# December 6, 2026: Separate supplier returns per purchase item

Order 08-15431-10959 contains Goosebumps and Harvest Moon. Both had independent eBay returns and labels, but the sync selected an item using workflow priority and then reused an open case anywhere on the order. Both artifacts repeatedly overwrote one episode; Harvest Moon retained its receiving Return Needed episode.

The sync now resolves creationInfo.item.itemId + transactionId against supplier_sku / original transaction identity before applying split-item and workflow preferences. Missing or ambiguous multi-item identity is skipped. Inquiry/case purchase-line indexes use the same line matching. Provider artifact matching is scoped to the correct item, then the open item episode; there is no supplier-order case fallback. A distinct existing return/inquiry artifact cannot be overwritten. Terminal artifact lookup precedes an unrelated open episode. Manual split children remain eligible only within the matched parent line.

The Order Problems API suppresses derived candidates by purchase item rather than supplier order, preserving other items' independent problems. Existing one-open-episode-per-item storage supports this use case; no schema migration is needed.

Recovery helper: scripts/repair_order_problem_return_items.py reads only saved case/event snapshots for a specified order. It checks the expected purchase UUID and project reference, validates all mappings before writes, and defaults to dry run. It makes no eBay requests. Both original snapshots remain available in order_problem_events.

Validation: eight Python regression tests cover independent returns and labels, repeated syncs, ambiguous/contradictory identity, terminal episodes, split matching and inquiry indexes. itemScope.test.mjs verifies per-item API suppression. TypeScript no-emit check passed.

Dry-run recovery confirmed Harvest Moon return 5335158680 / tracking 9302011085400000955624 maps to bd687385-0e7e-4ea9-840b-6392971d3c34, while Goosebumps return 5335158778 / tracking 9302011085500000679671 maps to e50ef452-654f-487f-9a4a-23fd6e33e453. Both saved provider states are ITEM_SHIPPED.

Deployment and recovery receipts will follow after verification. Scheduler deployment must use a clean committed build context so unrelated Amazon COGS work is excluded, and must update only the returns-order-problems schedules using their current task definition as the base.

## Recovery and scheduler receipt

Application commit `ae8f3e46a907` is pushed to origin/main. Deployment uses the clean detached checkout at tmp/return-item-release; unrelated Amazon COGS modifications are excluded.

- Scheduler image: sha256:ebc472efb149926be75d4377a0e083a7d09093a14a6a5df19152c82a17e05e33, task revision `mbop-scheduler-task:200`.
- Both returns-order-problems schedules now reference revision 200, retaining their existing commands/timing, state and networking. Base was their actual previous revision 176. No other schedule changed. CLOUD_DEPLOYMENT=true and LOCAL_SYNC_ENABLED=false remain inherited from the scheduler image.
- A network-free smoke test inside the exact scheduler image passed line identity matching and rejected contradictory transaction identity. No full sync or provider API call was launched.
- The repair helper was first dry-run, then applied with expected project `froeucjkcepuhgwisped` and expected purchase `d249eae6-4dad-4a0e-a099-ccfe452bf6ea`. No old returns job was running; the only running scheduler task was unrelated wholesale ingestion.
- Existing case `678f2c49-cd87-4aa6-b5fd-0735c7426053` now belongs to Harvest Moon return 5335158680, tracking 9302011085400000955624; case `8090885f-dffe-4a9d-a514-5c2bdaa71fa3` retains Goosebumps return 5335158778, tracking 9302011085500000679671. Both are open, Return Shipped, with separate eBay links and next action Wait for seller to receive return. Both purchase items are return_opened. Database readback confirmed these fields. Original events remain preserved.
- Web revision `mbop-web-task:249` deployed successfully with digest sha256:b862f93ecdc2fa0e7a1859515760ad49cc1648c5ee39afb205b5c52df0851d19. aws-web-status.ps1 confirmed COMPLETED, desired/running 1, pending 0, and build variables ae8f3e46a907. The Docker production build compiled and passed TypeScript.
- Authenticated browser verification was attempted but deferred: Windows computer use twice detected active user input in Chrome. No further browser inputs were sent. Production database readback and stable AWS rollout are verified; the updated screen was not visually verified. Refresh the existing Order Problems screen to load the repaired records.
- No schema change, broad sync, new eBay return, message, label purchase or refund action was performed. Temporary Docker registry credentials were removed by the deployment wrapper. Existing event histories remain intact, including the original provider snapshots used for repair.
