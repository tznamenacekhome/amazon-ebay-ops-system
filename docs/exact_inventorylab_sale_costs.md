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
