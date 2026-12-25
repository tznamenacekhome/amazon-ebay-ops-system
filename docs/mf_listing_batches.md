# MF listing batches, phase 1

The existing `/fba` URL remains compatible. Its navigation and preparation heading are **List on Amazon**. Purchase review, receiving, ASIN matching and cached pricing remain separate workflows.

Choose FBA or MF before saving a draft/export. ASIN checkboxes control eligible purchase allocations; individual checkboxes and quantities retain source identity. New selections default to all eligible quantities. Reopening a saved draft restores its exact quantity map, including exclusions. Save draft explicitly before leaving. Export freezes that batch's selection; use New selection for another export.

MF references use `MF YYYY-MM-DD hh:mm AM/PM`, for example `MF 2026-01-17 05:42 PM`. The editable InventoryLab wall time uses the existing business timezone, `America/Los_Angeles`; the stable internal UUID is independent of this reference. Correct IL reference updates the external reference without regenerating the export. Each completion retains its reference at confirmation time.

Export uses the existing InventoryLab columns and backend weighted-cost rules. The exact CSV text and per-source allocation snapshots are persisted. Re-export downloads that text. It never creates inventory or consumes the Received queue.

The revised MF export SKU selection is included in the December 24 combined release:
reuse a matching MF identity; otherwise prefix the unique matching FBA SKU;
otherwise prefix the FBA SKU with the unique most recent recorded shipped sale;
otherwise use a deterministic numeric identifier of at most `MF-` plus ten digits.
Existing identities and saved CSVs retain their original values. FBA-derived
identifiers keep the full FBA SKU. See
[MF MSKU generation rules and validation](mf_msku_generation_2026-12-20.md).

FBA export creation is included in the same release: reuse an existing matching FBA
MSKU, or generate `FBA-` plus up to ten repeatable digits when none exists.
Unresolved multiple FBA mappings still require review. See
[FBA MSKU creation and saved-export handling](fba_msku_generation_2026-12-20.md).

After export, **Mark listed** opens the exported allocations. Pending quantities start checked. Uncheck unlisted allocations or reduce quantities, then confirm actual Amazon MSKUs. A unique MF mapping for the same ASIN and condition is prefilled when available; ambiguous/unknown mappings require operator capture from InventoryLab/Amazon. No synthetic MSKU is generated. Closing this panel never saves.

`mbop_complete_mf_listing` locks the batch and source rows in a stable order. In one PostgreSQL transaction it validates pending quantities, records completion, creates merchant-held cost lots, moves included purchase quantities to Listed, and leaves the remainder Received. Partial quantities clone all purchase/receipt fields into a listed child linked to the original; the original remains the actionable remainder. Original snapshots and purchase IDs remain in `amazon_listing_allocations`. Changed ASIN, condition, cost or stock requires reconciliation instead of consuming stale source data.

Request UUIDs and unique completion/allocation keys make retries idempotent. Concurrent submissions cannot create duplicate lots. Completed batches reject new completion attempts. Transaction errors roll back every allocation, including purchase changes.

Merchant lots have manual confirmation and no Amazon verification timestamp. The existing inventory projection uses `home_amazon_mfn_listed` for MF-marked listed items, rather than treating them as sold or outbound FBA. The scheduler's unchanged-source check includes merchant lot creation. This phase does not sync Amazon availability, sell through MF stock, handle returns, or transfer MF stock to FBA.

FBA saves retain the existing shipment API, row splitting, return-recovery routing and historical tables. New UI saves also record method/reference/selection history; old clients and historical shipment records remain compatible. Historical FBA records remain in the FBA Shipments tab. MF return-recovery intake is excluded from this phase.

## Database deployment

Migration: `supabase/migrations/20261108035549_mbop_amazon_listing_batches.sql`.
MBOP project: `amazon-ebay-ops` / `froeucjkcepuhgwisped`. All new objects belong to MBOP's `public` schema. RLS is enabled; only the server service role can access the new tables/functions. No College Planner object or applied migration is altered.

Use the repository's linked migration workflow, after verifying the target and reconciling **every** shared ledger entry:

```powershell
supabase migration list --linked
supabase db push --linked --dry-run
supabase migration list --linked
supabase db push --linked
```

## Focused checks

### Pending batch history expansion (December 18, 2026)

Implemented locally; deployment remains on hold with the other pending changes.
In **Batches Listed**, the Open action is replaced by a caret at the left of
every FBA/MF batch row. Expanding it leaves the current workspace in place and
shows the batch contents grouped by ASIN, with individual source orders beneath
each group. Orders with several cost allocations retain separate unit-cost,
condition and saved-MSKU lines. Matching invoice references on different purchase
IDs remain separate. ASIN titles link to the Amazon product page.

Exported and completed contents come from `amazon_listing_allocations.snapshot`,
including historical order references and prices. They remain visible after the
source stock leaves Received or is split. Units moved to recovery are displayed
separately and excluded from active unit/cost totals. Totals are calculated on
the server; unknown costs remain unknown. Saved drafts display their selected
quantities with explicitly labeled current source details, since their export
snapshot has not yet been created. Missing draft source details remain unresolved.

Details load only when a row is expanded. Collapsing cancels the detail request;
the response cannot reopen a collapsed row. Expansion performs read-only API
calls, does not restore the Prep Queue selection and does not write inventory or
call Amazon. Multiple rows can stay expanded. The Prep Queue's separate history
resume controls remain available for unfinished listing work. No schema change
is required for this feature.

Additional focused checks:

```powershell
cd web
node app/fba/batchContents.test.mjs
node app/fba/listingBatchApi.test.mjs
node app/fba/listingBatchForm.test.mjs
npx.cmd eslint app/fba/ListedBatches.tsx app/fba/BatchContents.tsx app/fba/page.tsx app/api/amazon-listing-batches
npm.cmd run build
```

These are local checks; authenticated production verification is pending the
combined release via `scripts/deploy-web.ps1` and `scripts/aws-web-status.ps1`.

### Existing listing workflow checks

```powershell
node web/app/fba/listingBatch.test.mjs
node web/app/fba/listingBatchApi.test.mjs
node web/app/fba/inventoryLabExport.test.mjs
.venv/Scripts/python.exe tests/test_mf_listing_batches.py
.venv/Scripts/python.exe -m unittest discover -s tests -p test_mf_inventory_projection.py
.venv/Scripts/python.exe -m unittest discover -s tests -p test_amazon_fba_shipment_inventory.py
cd web
npm.cmd run build
```

The transaction suite starts an isolated disposable PostgreSQL 17 Docker container, publishes no port, applies the real migration over minimal workflow fixtures, and removes the container. It tests partial/full completion, original cost/receipt preservation, concurrent retries, immutable re-export, rollback across allocations, stale competing batches, missing MSKUs, draft zeroes, and existing FBA history behavior. It never changes production inventory.

The API fixture checks validate selected allocation snapshots, exact CSV persistence, MF reference formatting, exclusion of FBA-only SKU mappings, draft zeroes, rejected stale/invalid selections, and immutable re-export without preparation reads.
