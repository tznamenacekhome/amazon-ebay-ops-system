# Exact unsold FBA acquisition-cost recovery

The FBA cost reconciliation entry point now displays actual MBOP acquisition-cost layers separately from InventoryLab remaining-value evidence. Exact purchase costs remain separate underlying layers, including different costs within the same receipt. The report shows the verified snapshot and explicitly marks older coverage as needing movement revalidation. Provider-reported values remain separate and must not be added to inventory totals.

A bounded data-only recovery uses existing purchase items linked through saved FBA shipment items to exact Amazon ledger receipt reference, SKU, ASIN and FNSKU. The initial batch required no opening units, no outbound sales, customer/vendor returns or adjustments, balanced warehouse transfers, and net receipts matching both received source quantities and authoritative snapshot quantity. Negative receipt corrections are retained, not deduplicated or mistaken for additional acquisitions. All included source units remain unsold, so no speculative FIFO selection or consumption is required. Source purchase condition remains unchanged; Amazon snapshot condition is a separate observation. Existing canonical cost basis is retained without currency conversion or using provider averages.

The guarded transaction verifies exact current source/cost/quantity rows by indexed identity, current snapshot, absence of prior source consumption and absence of existing active target costs. It inserts deterministic cost-layer identities only. It does not create inventory, change physical balances, assign source condition, alter purchases or sales financials, or mutate Amazon. Existing positive cost amounts, quantities and source references are never overwritten. A separately tested metadata-only revalidation may correct a stale cost-layer state to the authoritative snapshot when the complete unsold receipt population and per-cost quantities match exact current purchase sources. This does not change the physical inventory state or balance. Manual split ownership remains excluded without separate proof. Partial replay, changed cost/source, intervening snapshot or conflicting ownership requires renewed review. Short lock and statement timeouts roll back rather than wait indefinitely.

Private manifests, source files, previews, rollback/replay evidence and line-item residuals remain local. No private source or financial receipt is published. The canonical cost-layer table's existing polymorphic-reference limitation is respected: the recovery uses its supported manual-adjustment reference with exact purchase/shipment lineage retained in raw allocation evidence; it does not invent a source UUID or consumption event.

Validation includes disposable PostgreSQL rollback/apply/no-op replay and rejection of source changes, prior consumption and modified existing costs. Display regressions cover distinct actual purchase costs, exact identity, stale snapshot, duplicate and invalid evidence. The production Next.js build and actual GET handler are verified separately from AWS deployment. A locally executed handler against production data does not verify authenticated production HTTP/browser behavior.

The supplied ledger ends before the latest inventory snapshot. Rows identical in all displayed columns are not automatically deduplicated: they can represent distinct movements. Quantity roll-forward agreement alone does not establish acquisition lineage, FIFO cost or report completeness. Opening balances, partial sold lots, returns/dispositions, negative provider histories and unexplained gaps remain pending where exact proof is unavailable. No provider report is forced.

## Release checkpoint

Web281 serves source `8b097fb76eab`, pinned to image `sha256:4050f9168dbc4172a4cf0ded598ae34f835ecd8c87da9c81f7ee104eb25a46d4`. ECS reported PRIMARY/COMPLETED with one running task and zero pending; ALB reported the new target healthy. Structural comparison with web280 allowed only image and the two build-SHA fields; scheduler/manual group pins, IAM, secrets and resource configuration were preserved. Temporary registry authentication was removed. No schema migration, scheduler deployment, provider report or job invocation was needed.

Both bounded data batches passed disposable PostgreSQL acceptance, production rollback previews, guarded apply, no-op replay and independent post-state checks. All prior financial amounts, quantities and source references were preserved. Source purchases/conditions and MF balance were independently unchanged. Generic display tests and the Next.js build passed. The actual report GET handler was executed locally against production data and verified the exact cost subset while retaining all provider evidence. Authenticated production HTTP/browser behavior was not verified because browser permission remained unavailable; it was not retried. Detailed counts, amounts and residuals are in the private Downloads receipts, not this repository.

## Shipment-specific receipt corrections

A bounded subset can include positive and negative receipt corrections that
change the net source population. Sum every raw receipt row by exact shipment
reference. Retain zero-net shipments as excluded evidence, and never deduplicate
a compensating correction. Only positive net receipts matching saved source
quantities and the current snapshot support layers. Check source shipments, prior
consumption, active cost associations and MF lots/held listing allocations.

Distinct purchase costs remain separate layers; reports total the layers rather
than multiplying a rounded average. Preserve canonical source costs without FX
conversion or independent currency recertification where original attributes were
not retained; record that limitation in allocation provenance. Private acceptance
tests cover rollback/apply/no-op replay, source drift, consumed/held ownership,
cost conflicts and newer snapshots. Verify the actual report GET handler for
the target subset rather than assuming old global counts. Local handler execution
against retained production data is not authenticated browser verification.

## Unspent selected receipts after older stock closes

A source-specific exact receipt may remain provably unspent despite older SKU
sales or returns. Require closure of the earlier physical population, no shipment
of the selected later receipt, and exact source/receipt/current-state identity.
Separate an older damaged return/removal from the newer sellable unit. Preserve
complete ledger time boundaries privately and source condition independently of
the snapshot observation. This is not dated FIFO or an ASIN-average valuation.
Only the selected actual receipt cost is projected, with the same capacity,
positive-cost, snapshot, rollback and replay guards. Verify the actual report GET
handler for the subset; do not assume old global counts or authenticated browser
verification from local handler execution.
