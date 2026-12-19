# MF sales COGS repair — December 4, 2026

Release update, December 18: the worker patch and canonical migration were committed
and pushed in `ca28449`. The worker is deployed in scheduler task 203; the existing
applied migration matches the shared ledger. See
[the combined release receipt](aws/RELEASE_2026-12-18_COMBINED_WORKFLOWS.md).
The uncommitted/undeployed status below describes the original December 4 checkpoint.

The checkout was clean at the start. No marketplace requests, orders, returns,
stock allocations, credentials, permissions, schedules or deployed images were
changed. The database migration and bounded financial-data repair described
below were applied. The worker patch remains uncommitted and undeployed.

## Cause and correction

Profitability preserved previously assigned `mbop_fifo` costs, but its fallback
cost lookup only supports historical FBA InventoryLab sources. That FBA scope
is intentional. MF's own immutable shipment allocations already identify the
actual lots and their costs; profitability never read them.

`integrations/amazon_sales_profitability.py` now resolves otherwise unassigned
MF COGS from those existing allocations. It requires one configured account for
the sales marketplace, exact order/item IDs, SKU, ASIN and condition, adequate
shipped quantity, no operational anomaly, complete allocation coverage and a
known finite nonnegative cost for every allocated lot. No FBA or ASIN-only cost
fallback is allowed. Missing/partial/ambiguous evidence remains missing.

A durable shipment allocation remains authoritative if its lot's SKU was later
reconciled; order/item SKU identity must still agree. Two real historical sales
have this retained pre-prefix order SKU / subsequently reconciled MF lot SKU
relationship. The resolver does not discover a lot by stripping SKU prefixes.

The financial consumption ledger retains each MF lot ID under
`cost_source=mbop_fifo`, `source_reference_type=amazon_mf_lot`. These are cost
projections, not new inventory consumption. Existing purchase-item FIFO
assignments retain their prior behavior. MF projections are revalidated during
the patched normal profitability calculation. Existing deployed profitability
workers also preserve these rows through their existing `mbop_fifo` path.

Migration `20261204185015_mbop_mf_sales_cogs_reference.sql` extends only the
accepted reference-type check, retaining all existing accepted values. All 59
previously applied shared migrations matched before the canonical CLI dry run
and push; all 60 match afterward. No applied migration was edited.

## Verified production repair

Bounded cohort: 34 MF sale lines since November 4 at 18:00 UTC, matching the
recent-sales investigation window. The corrected Python resolver first produced
a read-only manifest. One guarded SQL transaction then revalidated the exact
operational allocations and unchanged financial rows before inserting the cost
references and updating only COGS, net profit, ROI, status and update timestamp.
Stored revenue, Amazon fees and shipping charges were preserved.

| Result | Before | After |
|---|---:|---:|
| Complete MF sale lines | 0 | 27 |
| Missing-COGS status | 28 | 1 |
| Missing-fees status, unshipped | 6 | 6 |
| Recorded COGS on completed lines | — | $541.70 |
| Net profit on completed lines | — | $305.00 |

All 27 recovered lines have positive recorded net profit. These totals use
existing backend fee/shipping evidence; no estimates were supplied for missing
components. An identical second application was a verified no-op: 27 cost
reference rows, 27 units and zero duplicate order/item/lot references.

Local audit artifacts, excluded from Git, retain the read-only manifest,
generated guarded repair SQL and reconciled migration ledgers under
`tmp/mf-cogs-*20261204*` and `tmp/mf-cogs-ledger-*.json`. Durable cost provenance
is in `amazon_sales_cogs_consumption` and the existing MF shipment tables.

## Remaining evidence exception

Order `114-9346409-5185004`, item `177490025807241`, ASIN `B071Y1RXHG`,
SKU `MF-1064185802` has no MF shipment allocation. Its only registered MF lot
was already consumed by an earlier shipment, so its $15.96 cost cannot be reused.

A separate unit was manually marked listed in the November 29 MF batch
`6696b201-d14f-4ed1-b8f1-9abd49f45b1c`, allocation
`e1c45725-8f10-45ca-9640-a637768a4a92`. Its immutable export records the exact
MF SKU, ASIN and $11.67 landed cost, sourced from eBay order `12-15456-30962`,
purchase item `6f0bfd18-b73d-4101-931f-63de01762b37`.

However, merchant lot `14ea1515-c33f-4021-8e7b-f94a23ecfc92` retains a null SKU
and unknown condition and has not become an operational MF lot. The operator
was asked to confirm that this was the New unit actually shipped. No condition,
SKU, stock or allocation changes were inferred solely to complete profitability.
The six unshipped orders also remain incomplete pending actual shipment and
financial evidence.

## Tests and release boundary

- 12 MF COGS Python regression tests passed.
- 6 fee-selection tests, 5 fulfillment/SKU identity tests and 21 shipping
  reconciliation tests passed: 44 targeted Python tests total.
- 2 explicit PostgreSQL acceptance tests passed in a disposable PostgreSQL 17
  Docker container, with no published ports or production connections.
- Coverage includes exact multi-lot costs, zero versus unknown costs, invalid
  costs, account/marketplace/SKU/ASIN/condition conflicts, partial/duplicate
  allocations, unshipped rows, preserved existing FIFO, unchanged FBA behavior,
  fee/shipping preservation, revalidation and duplicate-free persistent replay.
- Production readback and duplicate-free no-op replay passed.
- Three representative stored orders also passed the complete corrected Python
  profitability pipeline in read-only mode: an ordinary recovered sale, a
  historical lot-SKU reconciliation case and the unresolved sale. Costs, fees,
  shipping, profit, ROI and status exactly matched the verified stored results.

The normal worker must still be released with this Python patch to resolve
future eligible MF shipments automatically. No web change is needed; the
existing sales UI reads the repaired profitability projection. After release,
verify a newly shipped MF line with complete exact allocation coverage receives
COGS and profit, and a second ordinary refresh preserves one cost reference per
order/item/lot. Unresolved inventory metadata must remain visible rather than
being assigned an inferred cost.
