# Amazon cost coverage and inventory reconciliation

The primary practical review is supported sale COGS and acquisition cost for owned
inventory. Exact physical purchase-to-sale lineage is a separate evidence measure.
Do not use a lineage-unlinked count as a missing-dollar count, or a positive-dollar
count as proof that every amount is correct.

## Cost presence and source quality

Keep canonical sales, provider-reported-only history, refunds, replacement orders
and MCF distinct. Match provider sale evidence by exact reviewed order/SKU/ASIN,
quantity, channel and date semantics; Buy Cost is a line total. Preserve currency
and original amounts. A later valuation proxy, actual acquisition FIFO amount and
provider order-line cost are different bases. Material disagreement requires a
bounded cost-basis review; do not blindly overwrite valid positives or silently
change the accounting method. Supported reported cost evidence need not pretend
to establish a serial physical identity or original condition.

Blank and zero are different. An operator-documented genuine zero remains covered
cost evidence even though it is not positive. A returned/recovered item's zero
may describe no new payment rather than establish the retained inventory basis;
review its original cost and existing reversal treatment. Neither current active
cost nor an ASIN average automatically resolves it. Ask for new amounts only
where retained source evidence is actually missing.

## On-hand inventory and separate buckets

Use the latest authoritative FBA snapshot and MF balances. Match source identity,
condition, quantity, status and timestamps before applying an inventory cost.
Existing positive cost layers remain intact. A layer associated by current state
and identity can still have an old snapshot stamp and need movement review.

Provider-reported remaining value can be useful cost evidence independently of
purchase identity. Keep the original source file, raw rows, timestamp meaning,
quantity and currency limitations. A saved-file time is not automatically provider
observation time. An assessment against a newer matching quantity does not rewrite
the old source's snapshot or make a new provider report. Mixed-cost full-SKU values
cannot be allocated to an uncovered state subset by an invented blend. Never add
full provider values to overlapping existing cost layers.

Receiving, unassigned stock, prep reservation, outbound, Amazon inbound, FBA on-hand
and MF on-hand can be successive states of the same units. Review source IDs and
recorded transfers before summing. Marketplace assignment does not establish that
an item is exclusively listed there or prove physical location. Report eBay and
other non-Amazon stock separately; do not add historical supplier receipts or
closed shipment shortages as current owned inventory. Missing disposition evidence
remains a reconciliation gap, not an invented asset or loss.

## Historical endpoints and perishable evidence

Preserve raw inventory events and daily/year-end quantity-and-cost snapshots.
Report actual row-date coverage separately from requested dates and filenames.
An intentional extraction overlap is a consistency check, not extra movement;
identical-looking rows can also be legitimate distinct events.

Amazon's [FBA report definitions](https://developer-docs.amazon/sp-api/docs/report-type-values-fba)
document Detailed Ledger's rolling history and Summary aggregation. Keep all event
classes and the source timezone when closing a cutoff; a monthly request needs
month boundaries, while a daily anchor needs daily aggregation.

InventoryLab's [Inventory Valuation documentation](https://inventorylab.threecolts.support/en/articles/10415881-inventory-valuation)
describes original daily snapshots and Status All. Preserve the then-entered cost,
fulfillment, inbound/on-hand/unlisted quantities and valuation separately from any
later correction schedule. A current corrected cost does not recreate an old
snapshot. Endpoint and movement gaps must remain explicit; this review does not
certify a tax-ready roll-forward or prescribe a different accounting method.

## Verification and changes

Check unique keys and independently reconcile current server-side quantities with
canonical/provider overlap removed. Preserve the source, observed date and cost
basis in private coverage/exception queues. Only apply evidence-supported bounded
corrections using expected-old-value guards, rollback preview, independent
quantity/money reconciliation and no-op replay. Private financial/order details
stay outside Git. Do not force reports or retry denied browser/access actions.
