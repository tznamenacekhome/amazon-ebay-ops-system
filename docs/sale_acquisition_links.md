# Durable MF sale-to-acquisition accounting links

The bounded maintenance RPC records existing immutable MF shipment-to-lot-to-purchase relationships in a separate lineage table. It does not add consumption, assign serial identities, change recognized costs, alter source condition or move physical stock. Historical renamed lot SKUs remain valid only through an exact original order/item shipment allocation with matching account, marketplace, ASIN and accounting condition. An ASIN-only fallback is never allowed.

Purchase condition and accounting-lot condition are separate facts. Unknown purchase condition remains unknown. Exact retained listing/complete-offer evidence and immutable order shipments can establish the accounting condition without asserting original physical purchase condition. Known condition mismatch fails closed. Documented opening lots are explicitly not original purchase invoices. Genuine zero needs explicit manual source provenance or a documented opening balance.

Every bounded link checks acquisition/stock dates, exact shipment quantities, recognized line cost, source purchase identity and total allocated/owned source quantity. Allocation-capacity conflicts are recorded separately without inventing receipt quantities or deleting unique sale allocations. Existing links replay as no-ops; changed business identities/amounts fail closed. The table references stable sale/lot/source identities, not replaceable consumption row UUIDs, so ordinary profitability recalculation is not blocked. A read-only view indicates whether current consumption still agrees.

Use the MBOP canonical migration ledger and the service-role-only RPCs with explicit private UUID manifests. Run a dry-run and rollback preview before apply, then replay and independently verify original consumption, profitability, purchases and stock are unchanged. Private source manifests and financial receipts stay local. No provider refresh, listing mutation, credentials, scheduler or web deployment is needed for this additive data-only release. It does not certify full purchase-condition, historical acquisition or tax-reporting completeness.


## FBA existing-purchase corroboration

The bounded `mbop_link_fba_purchase_lots` workflow adds accounting evidence to
existing purchase-item consumption. It never creates consumption, purchase
quantities, physical stock, order identities or recognized costs. Provider lot
reports retain their file SHA and physical CSV row, including invalid, zero and
negative observations; those observations are not silently dropped to manufacture
uniqueness. Listed and Archived sources are checked together. A provider row is
not a newly invented canonical purchase.

The first tranche requires an explicit New acquisition, a globally unique
ASIN/date/unit-cost/supplier/initial-quantity fingerprint in both all canonical
purchase sources and complete provider lot exports, exact sale SKU/ASIN/channel,
exact recognized line cost and unique exported sale, purchase and listing before
both canonical Pacific and provider sale dates, and sale before archive. Missing
sale condition remains missing; it is not a condition contradiction or inferred
physical inspection. Manual splits and conflicting source identities are held.

Before RPC preview the private matcher counts every all-year eligible sale against
every qualifying lot (worst-case multi-lot demand), deduplicating overlapping
exports only when complete sale signatures agree. Demand must fit depletion.
The database then rechecks all recorded source consumption, same SKU/cost/channel,
chronology, closing consumed plus provider remaining equals original quantity,
held stock and absence of MF use. Existing positive costs are never overwritten.
A regenerated consumption UUID does not invalidate the semantic accounting link.

These links document acquisition-lot accounting evidence, not item-specific
serial identity, a certified pre-sale FBA receipt, physical-return disposition or
tax-report completeness. Older reported-only sales and source-condition-unknown
prep-center pools require separate evidence policies; this function cannot
silently promote them. Provider expense Buy Cost parentheses mean a positive
line expense, not a negative acquisition; actual negative/zero source lots remain
separate observations and are excluded from this positive-cost tranche.

Run `python tests/test_fba_purchase_lot_links_postgres.py` for synthetic isolated
PostgreSQL guards. Private actual-cohort previews, source exports and receipts
stay outside Git. Production requires the canonical migration ledger/dry-run,
rollback preview, bounded apply, no-op replay and independent unchanged financial
and physical-state comparison. No worker or web deployment is needed for this
additive data-only evidence path.


## Provider-reported dated acquisition lots

`mbop_link_reported_sale_lots` keeps a separate evidence class for dated provider
lots that lack a fully verified canonical purchase/receipt link. It can attach
an existing canonical sale or a currently non-overlapping reported-only sale to
a unique acquisition-lot row, without creating a canonical purchase, order item,
consumption, physical movement or financial amount. Original purchase condition
remains explicitly unknown; recorded sale condition is separate. This is not
promoted to certified physical lineage, return disposition or tax completeness.

The complete deduplicated all-year sales-demand set retains both input file
hashes, physical source rows and within-file multiplicity. Overlapping export
signatures count once only when identity, quantity, expense, supplier and dates
agree. Conflicts/partial rows cannot be selected, but their eligible demand is
still charged conservatively to every matching lot. The database derives this
worst-case demand and rejects any pool exceeding initial less remaining units.
The dated-lot tranche excludes acquisition/listing dates before 2024 because the
retained lifetime sales history does not cover earlier consumption.

Exact SKU/ASIN/supplier, pre-sale purchase/listing and pre-archive dates, positive
line cost, unique eligible lot and complete source populations are mandatory.
Matching actual purchase sources remain protected: global source consumption and
owned stock must fit, MF use is excluded, and every recorded source consumption
must have matching provider-demand evidence. A conflicting existing actual
purchase reference is never reassigned. A future stronger canonical purchase link
or canonical order backfill automatically takes precedence in the active evidence
view; the original provider evidence remains retained, without double counting.

Historical Amazon Orders reports sometimes retain `Amazon.com` and the exact
SP-API Orders report source with a null marketplace ID. Those explicit retained
US-channel facts can establish the reporting scope, without writing an invented
marketplace ID or currency. Other null/foreign-channel cases remain blocked.
Provider reporting dates and canonical Pacific purchase dates remain separate;
chronology uses the earlier day. Gross shipped demand includes refunded sales;
refund cash evidence never manufactures physical returned units.

Synthetic PostgreSQL regressions: `python tests/test_reported_sale_lot_links_postgres.py`.
Private source populations and actual-cohort acceptance files remain local.


## Corroborating an existing source record without new consumption

`mbop_match_reported_lot_sources` can connect a previously validated provider lot
to one real purchase item or one non-eBay source with a known received, undamaged quantity. Its
fingerprint must be unique across every canonical source and every Listed/Archived
lot. All-year observed demand plus provider remaining must equal original source
quantity exactly. It reuses the reported-sale guards for every attached sale,
including source capacity, owned stock, chronology, recognized cost, ambiguity
and existing-reference conflicts. The match is a foreign-key relationship to a
real retained source, not a synthetic purchase or an additional allocation.

Known condition conflicts and manual splits stay pending. Unknown original
condition remains unknown; matching an observed listing never rewrites it.
A received quantity without a historical timestamp does not certify a pre-sale
physical receipt. This path does not modify old recognized cost or consumption,
reserve supplier units, move stock or claim physical serial identity. The source
match view adds provenance to existing sale evidence, and cannot be added to the
same sale again when calculating coverage. Stronger original purchase links and
future canonical-history overlap continue to take precedence.

Run `python tests/test_reported_lot_source_matches_postgres.py` for isolated
foreign-key, unknown/known condition, received-quantity, global uniqueness, closing,
preview/apply/no-op replay and unchanged-consumption regressions.


## Verification and source-reading cautions

The additive migrations passed isolated synthetic and retained-cohort acceptance,
production rollback previews, bounded apply, guarded no-op replay and independent
before/after comparisons. Protected source, order, financial, consumption and
physical-stock facts remain unchanged. No web/worker release or provider job is
needed for these accounting-evidence tables. Exact source exports, identifiers,
receipts, coverage and remaining-cost queues remain local, outside Git.

A retained non-eBay source can store **received** quantity instead of ordered
quantity. Compare the original ordered and received cells separately; a fully
accounted received subset does not mean the entire supplier order was received.
Do not inflate available supply by replacing received quantity with ordered
quantity. Raw damaged/notes evidence still needs its own interpretation.

Native source spreadsheets require actual dates, not the tab's year label.
Two-digit displayed dates and scientific displayed order numbers must be checked
against unformatted values before declaring records missing. Preserve numeric
identifiers exactly. Time-formatted supplier cells require explicit representation
evidence, not a guessed global vendor alias. A supplier/date discrepancy or
undated provider lot cannot be relaxed merely because ASIN, price or quantity
matches. Read-only source comparison does not authorize importing new capacity
into the financial FIFO pipeline.

Exact SKU reuse across fulfillment channels is reviewed against real acquisition
IDs and dates. A documented later purchase cannot supply an earlier sale; such
separate acquisition cycles must not be collapsed into one supplier-unit pool.
Unknown original condition, documented opening, provider-only history, physical
returns and fully corroborated purchase records remain distinct evidence classes.


## Exact sale identity and historical valuation-proxy correction

Sale identity is order ID, reviewed exact MSKU, ASIN and shipped quantity.
Price is a separate comparison, never part of that identity key. Distinct
quantity siblings require the complete canonical/export quantity multiset;
repeated identical quantities stay ambiguous. One-cent differences remain
visible and are not automatically treated as rounding.

The legacy profitability fallback can use a later opening valuation, or an
active-inventory backfill under the same legacy label. Neither proves the
acquisition cost of an earlier sale. A competing purchase allocation is also
not automatically wrong: the historical purchase FIFO utility pooled by ASIN,
so a genuine purchase price and an exact provider sale can refer to different
lots. Preserve both amounts and review capacity and chronology separately.

Migration `20261228160000_mbop_proven_legacy_proxy_cost_recovery.sql` provides a
bounded, explicit exception for an exact **pre-snapshot opening-valuation proxy**.
It never replaces a manual or existing purchase-linked cost. It requires a real
unmodified New purchase record, original cost-log order reference, quantity,
unit and total cost, supplier and date; one globally unique source/lot fingerprint;
an exact USD US FBA sale/export; complete retained gross purchase-date FIFO and
per-lot closing quantities; all prior actual and verified allocations consistent;
and whole-source capacity including remaining stock and MF claims. Missing,
zero, pre-2024, same-day-ordered, returned or otherwise unexplained lot movements
fail closed. This is documented acquisition-lot accounting evidence, not an
assertion of a supplier payment receipt, serial identity or physical receipt.

Preview does not write. Apply records immutable before-profitability and
before-consumption evidence, replaces the same consumption quantity with the
proven purchase reference/cost, and corrects COGS. Only already-complete financial
projections have net profit and ROI recomputed from unchanged revenue and fees;
incomplete/refunded projections retain their prior values. Sources, stock,
orders, quantities, revenue, fees and refund facts are unchanged. Source-whole
batches and expected-old-cost guards prevent partial or stale application.
Replay verifies the corrected state and remains a no-op even if the normal
profitability pipeline regenerates consumption UUIDs. Normal profitability
recalculation preserves the corrected `mbop_fifo` source. This workflow is not
a tax-completeness certification and does not resolve other competing costs.

Checks: `python -m unittest tests.test_sale_cost_identity_review` and
`python tests/test_proven_proxy_cost_recovery_postgres.py`. The latter uses a
disposable PostgreSQL database and also tests the real profitability calculation
entry point. Retained-cohort acceptance, production rollback preview, independent
before/after evidence and no-op replay are required before claiming recovery.
Private manifests and financial receipts remain outside Git. No provider job,
web image or scheduler release is needed for this database-only correction.


## Complete retained FIFO provider-only links

Migration `20261228161000_mbop_closed_fifo_reported_sale_links.sql` adds a
separate metadata-only path for a bounded single-unit canonical FBA sale whose
price has multiple feasible provider lots. It requires exact unchanged
recognized/export/lot money and supplier, ordinary US fulfillment identity,
complete retained gross demand, unique chronological FIFO selection, exact
per-lot closing, prior-claim consistency, current source capacity and held/MF
stock checks. Earlier unknown supply, pre-2024 lots, same-purchase-day ordering,
same-sale-day allocations crossing lot boundaries, non-listing Edited origins,
invalid quantities, orphan demand or unexplained closing fail closed. Existing
source-matched lots stay on their established path. Original source condition
remains unknown unless separately proven; no canonical purchase ID is invented.

This function inserts only provider evidence in the existing active link view.
It changes no consumption, recognized cost, financial projection, source or
physical quantity. Preview, rollback, apply, replay and independent unchanged-fact
verification are required. Run `python tests/test_closed_fifo_sale_lot_links_postgres.py`
for disposable PostgreSQL regressions. This is accounting-lot provenance, not a
certified supplier payment, pre-sale physical receipt or tax-completeness claim.


The two guarded paths passed production rollback previews, bounded application,
independent current-view/source readback, preserved-fact hashes and no-op replay.
The normal profitability entry-point regression confirms corrected actual-source
costs survive recalculation. Use small read-only RPC batches for operational
verification: a large retained-FIFO manifest can exceed the normal REST statement
timeout. Do not increase permissions/timeouts or retry an uncertain write; verify
the destination first. Canonical transactional SQL previews retain their explicit
rollback and protected-fact assertions. Exact private receipts remain local.


## Recorded condition versus independently sourced condition

A normalized purchase condition is a stored fact, not automatic evidence of how
that condition was established. Original acquisition logs that contain quantity,
ASIN, supplier, date and unit/total costs can establish accounting provenance
without independently documenting condition or receipt. Keep the normalized
value, original raw condition evidence, receiving overrides and listing condition
as separate concepts. A later exact SKU/FNSKU Amazon condition observation is
continuity evidence; it must not be presented as a purchase-time observation.
Historical report dates also require capture-time and boundary validation before
certifying a contemporaneous listing condition. Never fill unknown acquisition
condition from title, category, price or a later offer.

Negative provider remaining quantity is an unresolved accounting movement, not
permission to erase stock or invent an opening. Amazon movements over a partial
period and sales refunds without provider sequence identifiers cannot establish
the lifetime debit/credit balance of a replenishment. Source-fingerprint matches
or later receipt rows remain candidates until identity, chronology and capacity
close. Multiple date-omitted provider rows can point to the same acquisition;
per-row uniqueness does not make their combined capacity valid.

The smallest useful additional evidence is the affected replenishment sequence's
transaction ledger and original acquisition bridge. InventoryLab documents the
Remaining Qty information ledger and Find Order, while Origin can reflect either
creation or editing. Creation/listing date cannot substitute for purchase date.
See the official [FBA replenishment guide](https://inventorylab.threecolts.support/en/articles/10415834-fba-replenishments-page)
and [archived inventory guide](https://inventorylab.threecolts.support/en/articles/10415847-archived-inventory).
Neither guide establishes a ledger CSV export control. Do not promise one,
request another broad export already retained, or restore/import a batch merely
to inspect its evidence. Private affected-row and pilot queues stay local.


A missing timestamp inside a downloaded listing file does not exhaust retained
provenance. Check existing `amazon_listing_snapshots` and `amazon_report_runs`
without requesting another provider report. Correlate exact SKU/ASIN, listing ID,
open-date, marketplace and fulfillment, then validate the captured snapshot
against one completed/imported run's raw report ID, marketplace, processing end
and import-update interval. Capture time is an import timestamp, not the exact
API processing-completion time. Verify both sides of the sale and every retained
observation between them. This can establish independently dated historical
listing-condition evidence even when file names alone cannot.

Keep this result separate from original acquisition/receiving condition, item-
specific canonical sale condition and physical lot identity. Matching daily
observations do not prove that no intraday change occurred. Do not overwrite an
unknown purchase or order condition, or upgrade a valuation proxy to a purchase,
solely because a historically observed listing condition is known. Preserve the
existing provider snapshots and private exact-row provenance receipt.
