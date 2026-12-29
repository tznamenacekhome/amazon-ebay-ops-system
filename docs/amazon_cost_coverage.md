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

## User-authorized sale cost evidence

`amazon_user_sale_cost_evidence` stores exact sale identity, shipped quantity,
unit/line cost, currency, authorization reference and private source provenance.
`documented_user_purchase_cost` distinguishes a user-supplied purchase record from
`user_comparable_estimate`, which remains an estimate even when positive. Neither
creates purchases, physical lots, source supply or inventory consumption. Source
MSKU may differ from the sale MSKU; explicit ASIN evidence does not imply lot lineage.

The profitability trigger validates the exact raw sale and US scope, rejecting
replacements, canceled/pending and Non-Amazon orders. Legacy missing MarketplaceId
requires explicit Amazon.com canonical/raw channels and the retained Amazon order
report source; contradictory currency is rejected. Existing positive costs are
preserved. Refund status and incomplete fees/fulfillment remain visible; positive
COGS alone does not certify net profit. Canonical calculation supplies missing
profitability rows. Its CLI date floor excludes older exact order IDs, so a bounded
review may use the same builder with independently verified stored historical rows.

Synthetic disposable PostgreSQL regression: `tests/test_user_sale_cost_evidence.py`
covers nine rows, provenance labels, exact identity/quantity, replay, refunds, US
and legacy-US scope, BRL/replacement/pending rejection, the actual cost-source
constraint, positive manual/FIFO preservation and consistent profit calculations.
Private screenshots, authorizations, order manifests and receipts stay outside Git.

## User-authorized sale cost evidence

`amazon_user_sale_cost_evidence` stores exact sale identity, shipped quantity,
unit/line cost, currency, authorization reference and private source provenance.
`documented_user_purchase_cost` distinguishes user purchase records from
`user_comparable_estimate`. Estimates remain estimates even when positive.
Neither creates purchases, physical lots, acquisition supply or consumption.
Source MSKU can differ from sale MSKU; ASIN proof does not certify lot lineage.

The profitability trigger validates exact identity, quantity and US scope. It
rejects replacements, pending/canceled and Non-Amazon orders. Missing legacy
MarketplaceId requires explicit Amazon.com canonical/raw channels and the exact
retained Amazon order-report source; contradictory currency is rejected. Existing
positive costs survive. Refunds and incomplete fees/fulfillment remain visible.
Canonical calculation supplies missing profitability rows. Its CLI date floor
excludes older exact order IDs; bounded historical recovery uses the same builder
with independently verified stored orders, without changing that global floor.

`tests/test_user_sale_cost_evidence.py` uses synthetic disposable PostgreSQL
fixtures for nine rows, replay, refunds, legacy US scope, BRL/identity/quantity/
replacement/pending rejection, the actual source-label constraint, positive
manual/FIFO preservation and consistent profit calculation. Private screenshots,
order manifests, financial records and application receipts stay outside Git.

## Known acquisition cost with unresolved sale currency

`amazon_sale_currency_cost_evidence` and
`vw_amazon_sale_currency_cost_coverage` retain documented unit/line cost and its
currency separately from the raw sale currency. The detached path validates an
existing acquisition source, supplier order reference, exact sale identity and
quantity, and presale acquisition date. It does not allocate that source's stock
or claim physical lineage. Evidence is immutable and replay-safe.

`documented_cost_known_conversion_pending` means acquisition cost is known but
canonical financial currency remains unresolved. It must not be included in
positive canonical COGS or net-profit coverage as though FX were complete. No
profitability trigger, exchange rate, currency conversion, purchase creation or
consumption is attached to this table. Missing profit rows remain missing; BRL
revenue cannot be reduced by a USD amount without a verified conversion basis.
Synthetic PostgreSQL tests in `tests/test_detached_currency_cost_evidence.py`
verify exact identity, source/cost/date guards, immutability, replay and unchanged
profitability. Private receipts and source references remain outside Git.

## Manual existing-inventory intake estimates

An explicitly user-approved comparable estimate can supply an effective cost on
a manual existing-inventory intake without changing any real acquisition. Use
the existing manual unit-cost override, visible estimate notes and structured
`effective_cost_evidence` plus append-only `manual_cost_adjustments` metadata.
Record currency, authorization, prior value and the estimate basis. Preserve
original unknown purchase-cost/date flags, source SKU, quantity, condition,
status and receipt date. No purchase/lot reference, source capacity or sold COGS
is created. Existing source-update timestamp triggers may advance normally.

Guard the exact prior-null manual intake identity and expected physical fields;
preview with rollback, verify unchanged real acquisitions and financial/stock
records, and require replay to skip rather than append duplicate audit entries.
Received coverage must distinguish recorded positive costs from user estimates;
a positive effective amount is not documentary acquisition proof.

## Documented zero incremental recovery costs

`amazon_documented_recovery_zero_costs` records an exact resale and original
refunded sale whose acquisition expense remains recognized. The source label
`documented_return_recovery_zero` means zero incremental recovery cost under
the documented provider treatment; it does not mean free acquisition. Require
exact single-unit identity, currency, chronology, provider accounting and recovery
ledger evidence. The original expense is protected conditionally by a database
constraint trigger. Evidence is immutable; conflicting positive costs are rejected.

The profitability trigger preserves this documented zero on recalculation while
retaining cash/fee fields. Count it separately from positive-cost coverage and
missing costs. No additional purchase, lot allocation or consumption is created.
Original refund fee discrepancies remain separate and do not certify original
net profit. Synthetic PostgreSQL regression in
`tests/test_documented_recovery_zero.py` uses the actual source-label constraint
and covers positive INSERT/UPDATE conflicts, original-basis preservation, raw
identity drift, evidence immutability and idempotent replay. Private unit/order
proof and ledger transcripts remain outside Git.

## Closed recovery pools without serial resale assignments

A narrowly scoped two-unit pool can support documented zero incremental recovery
cost when both original expenses remain recognized and both recovered receipts
and exact resale debits close the pool. `amazon_recovery_zero_pools`, its source
and sale members retain immutable provider refund evidence, real shipment-source
references, LPNs and exact sale identities. They create no serial mapping between
individual original units and resales. Original canonical refund statuses are
preserved: direct provider expense evidence must not be replaced by a fabricated
refunded flag. Original net-profit discrepancies remain separate.

The database checks exact receipt identity/received quantity, original retained
basis, original-before-resale chronology and source/resale capacity. Order placement
may precede FBA receipt; provider ledger posting dates never replace canonical
sale dates. Shared single-proof/pool guards reject source reuse; incomplete pools,
conflicting positive costs and original-basis removal cannot resolve zero costs.

The atomic application records the pool and both members before updating only
its missing COGS rows. Cash, fees, original expenses/statuses, stock and consumption
remain unchanged. `tests/test_closed_recovery_zero_pool.py` covers actual source
constraints, partial-pool rejection, positive/reuse/drift guards, unchanged original
statuses, replay and coexistence with the prior single-unit recovery proof.

## Owner-approved comparable costs with uncertain item identity

A user may explicitly choose a comparable retail price when actual source or
mislabel identity is unproven. Store it as `user_comparable_estimate`, never as
a documented acquisition, source allocation or verified item identity. Retain
the original provider zero/missing-cost fact, owner authorization, comparable
retailer reference, identity hypothesis and confidence limitations in private
evidence. Ordered, shipped, canceled and unverified units are separate facts;
they do not prove received or unused acquisition capacity.

An exact-reference duplicate audit checks known retained claims, not the absence
of every possible prior business expense. Do not create purchase IDs, change
ASIN/SKU identity, consume sources or alter stock for a price-only estimate.
Guard exact order-item targets and preserve existing positive costs, including
other items in the same order. Differences from an already-costed sibling remain
a separate review unless the owner explicitly authorizes changing that item.
Use rollback preview, current-schema acceptance, readback and no-op replay;
reporting source labels must continue to distinguish estimates from actual costs.
