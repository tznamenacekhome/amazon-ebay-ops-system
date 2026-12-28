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
