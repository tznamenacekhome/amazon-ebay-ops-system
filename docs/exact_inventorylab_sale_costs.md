# Exact InventoryLab sale-cost evidence

Order-level imports are financial cost evidence, separate from physical inventory.
Require unique order/item and order/SKU identity, exact ASIN/channel, shipped quantity,
reviewed date compatibility and positive exported line-total Buy Cost. Preserve
existing positive costs; reject duplicate/conflicting/zero evidence. Retain source
file SHA256, row number and original export row locally/in the protected MBOP table.
No source-purchase consumption or marketplace mutation is created.

The additive MBOP migration stores this evidence and preserves it during ordinary
profitability recalculation. Deliberate positive manual/MBOP FIFO costs retain
priority. Identity or quantity drift fails closed. Incomplete/refunded financial
cohorts retain unknown net profit. Historical cost-only rows do not fabricate
revenue, fees or shipping. Exact guarded imports must pass a rolled-back preview
and replay verification; detailed order/financial manifests remain local.

Legacy scope: when MarketplaceId is absent, only the explicit retained Amazon.com sales channel establishes US scope. Unknown and Non-Amazon channels fail closed; source orders are not rewritten.

Explicit missing-fee and missing-fulfillment flags remain incomplete even when numeric placeholders are present; importing cost does not certify those financial components.

## Historical date basis and complete groups

`integrations/inventorylab_sale_cost_evidence.py` is a read-only evidence matcher,
not a sync or automatic importer. It requires exact order/SKU/ASIN/channel and
complete shipped quantity groups. A zero-quantity canceled sibling is excluded
only when both ordered and shipped quantities are zero and the retained item
status explicitly says canceled. Quantity-specific split lines may match only
when all raw and exported quantity partitions agree. Indistinguishable equal
quantity lines require equal costs; conflicting amounts remain pending.

InventoryLab documents its sales page's default date as the accounting posted
date, distinct from purchase and shipment dates, and supports order/shipped/posted
date displays: [Sales Pages - FBA and Merchant](https://inventorylab.threecolts.support/en/articles/10415859-sales-pages-fba-and-merchant).
Some retained historical exports collapse all three date columns to the same
accounting timestamp. This is evidence of a different date basis, not proof that
a purchase occurred at that timestamp or that the exact shipment time is known.
An export-specific review must establish Pacific representation with exact
purchase-time controls and inspect raw Amazon report purchase timestamps and
shipment/update context before enabling the collapsed-date matcher. It is off by
default. The matcher requires all three fields equal, canonical purchase time
identical to the retained raw report purchase time, and the Pacific accounting
event between purchase and export. Unexplained unequal fields, unreviewed basis,
future/pre-purchase events, and raw timestamp conflicts fail closed. A date gap
alone never authorizes a cost assignment. Canonical Amazon order dates remain
unchanged; original source dates, timezone/basis and review are preserved in the
local manifest and source evidence. CSV timestamps have no explicit UTC offset;
the export-specific timezone review is mandatory, not inferred by the helper.

Execute only the reviewed manifest through guarded atomic SQL, with a rolled-back
production preview followed by apply and replay. Recheck current raw identities,
all group members, positive costs, source row uniqueness and original financial
values. The helper itself does not deploy a worker or consume inventory.

## Reviewed leading-zero quote wrappers

The read-only matcher can accept exactly one additional surrounding quote pair
only after export-specific review proves a leading-zero representation artifact.
It is disabled by default. Require an exact canonical SKU beginning with zero,
no internal quotes, no retained quoted canonical SKU variant, complete unique
order/item/ASIN/channel/quantity controls, and independent inventory/raw order
SKU evidence. Inspect the raw CSV separately from CSV parser output: escaped
literal quote characters must be explicitly reviewed, not silently discarded.
The canonical SKU and complete original export row remain unchanged. Case changes,
whitespace, nested quotes, arbitrary quoted names and conflicting quoted variants
fail closed. Tests also preserve legitimate quoted canonical SKU identities.

Non-Amazon fulfillment rows are not automatically evidence of a commercial sale.
Legacy report quantities, placeholder item identifiers or raw unshipped item
statuses need independent fulfillment and external-order proof before changing
sale metrics or posting cost. Foreign-marketplace records require the correct
marketplace/currency source; a US cost export is not a cross-marketplace fallback.
