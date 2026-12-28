# Database Schema Overview

December 26 FBA age candidate: no schema migration is required. Existing
nullable `amazon_inventory_planning_snapshots` age columns distinguish unknown
from observed zero, and `raw_planning_json` preserves both US split values.
The historical `inv_age_365_plus_days` name holds the verified US 366+ sum.
The proposed saved-report repair is bounded DML, not a shared migration-ledger
change. See [plan and approval status](fba_inventory_age_normalization_2026-12-26.md).

December 24, 2026: migration `20261221213944_mbop_keep_problem_item_for_ebay.sql`
adds `public.mbop_keep_problem_item_for_ebay(uuid,text)`, a service-role-only,
security-invoker transaction for local return disposition. It atomically updates
the selected purchase item, local problem episode, unverified return links and
operator event while preserving cost, quantity and receipt evidence. No new
table or automatic item disposition is introduced. See the
[release receipt](aws/RELEASE_2026-12-24_REMAINING_WORKFLOWS.md).

Last updated: 2026-12-24

This document is a high-level map of MBOP's schema. SQL migrations remain the source of exact column definitions.

## Shared Supabase Project Boundary

MBOP currently shares the same Supabase project with a separate
`college_planner` application. MBOP is the canonical migration authority for the
shared project, so `supabase/migrations` in this repository contains the full
project migration history, including College Planner migrations.

The projects are separated by schema and naming: MBOP operational objects live
in the `public` schema unless specifically documented otherwise, while College
Planner owns the `college_planner` schema. College Planner runtime code may use
the database, but College Planner migrations are authored and deployed through
this MBOP repository with `college_planner_` migration filenames.

The current ownership inventory is maintained in
`docs/shared_supabase_migration_ownership.md`.

## Wholesale Supplier History

Wholesale Phase 1 (deployed to production):
`wholesale_suppliers`, `wholesale_imports`, `wholesale_supplier_products`, and
`wholesale_supplier_observations` form a separate supplier quote/history domain.
Service-only transactional import and invoker read views preserve dated evidence
and explicit corrections. They do not represent purchases or owned inventory.
See [Phase 1 schema and runbook](WHOLESALE_PHASE1.md).

## Core Purchase Workflow

- `purchases`: supplier/eBay buyer order-level records.
- `purchase_items`: item/unit-level resale purchase records, current workflow status, ASIN, Amazon title, system, target sell price, reporting exclusion flags, received date, marketplace, operator notes, and manual override flags.
- `inbound_shipments`: inbound tracking and carrier enrichment records linked to purchases/items.
- `manual_item_matches`: reusable title/system ASIN and sell-price corrections.

Authoritative cost for dashboards and purchase reporting comes through `vw_purchases_dashboard.unit_cost`.

## Receiving And FBA Workflow

- `fba_shipments`: operator-entered Amazon shipment batches, enriched with Amazon inbound status, fulfillment center, carrier/tracking fields, milestone timestamps, FBA availability metrics, and outbound remaining value.
- `fba_shipment_items`: item-level links between purchase items and FBA shipments, enriched with Amazon expected/received/available quantities and remaining outbound cost.
- `fba_shipment_source_items`: non-purchase FBA shipment source links, currently
  for Amazon Return Recovery items routed back to FBA. This lets Amazon-return
  units join FBA shipment detail and InventoryLab export without pretending
  they are eBay purchase items.
- `fba_shipment_events`: milestone history for FBA shipment pickup, delivery, check-in, receiving, closure, and all-units-available events.

Receiving state is stored on `purchase_items`; shipment prep links included quantities to FBA shipment rows and moves those included quantities to `listed`.

Current non-historical `fba_shipment_items` links are projected into `inventory_positions.inventory_state = outbound_to_amazon` for inventory valuation. Historical links using `legacy_listed_no_shipment_id` remain historical markers and are not valued as current outbound inventory.

## Order Problems And Return Workflow

- `order_problem_cases`: persistent workflow cases for purchase-item problems,
  including late/stale shipment candidates, return-needed items, eBay return/case
  metadata, cancelled/refund follow-up, missing-item/replacement follow-up, local
  workflow state, refund amounts, escalation/action dates, replacement tracking,
  buyer return-label tracking, return EasyPost tracker enrichment, episode
  metadata, supersession links, notes, and raw eBay JSON.
- `order_problem_events`: append-only timeline for system, operator, eBay API,
  and tracking events tied to an order problem case.

There is at most one open `order_problem_cases` row per purchase item. Resolved
history remains queryable through closed case rows and the event timeline.
Episode fields (`episode_kind`, `episode_sequence`, `opened_reason`,
`resolved_reason`, `source_artifact_type`, `superseded_by_case_id`) let the same
purchase item move through separate delivery-delay, INR, damaged-item,
incomplete-item, cancellation, and refund-follow-up episodes over time.

## Amazon Snapshot Tables

- `amazon_skus`: seller SKU/MSKU traceability, ASIN, FNSKU, fulfillment
  channel, listing/pricing fields, active and inactive merchant-listing
  coverage where imported, and raw listing/pricing payloads.
- `amazon_fba_inventory_snapshots`: point-in-time FBA inventory summaries, including fulfillable, inbound, reserved, FC transfer, FC processing, researching, and unfulfillable breakdowns.
- `amazon_listing_snapshots`: point-in-time Listings Items status/issues/fulfillment availability.
- `amazon_report_runs`: audit metadata for Amazon report requests/imports.
- `amazon_inventory_planning_snapshots`: `GET_FBA_INVENTORY_PLANNING_DATA` rows for Amazon-native age buckets and inventory-health context.
- `amazon_finance_balance_snapshots`: Amazon-held cash, available/open
  balance, deferred/reserved cash, and Amazon-to-bank in-transit cash from
  Amazon Finance source data. MBOP no longer reconciles these rows against
  MBOP-owned YNAB data.
- `amazon_account_health_snapshots`: manual Seller Central Account Health Rating snapshots for dashboard history.
- `amazon_seller_feedback_snapshots`: manual Seller Central Feedback Manager star-rating/count snapshots.
- `amazon_seller_feedback_items`: Seller Central / SP-API seller feedback rows with date, rating, order ID, and comment; dashboard alerts focus on 1-3 star feedback.
- `amazon_fee_estimates`: cached read-only SP-API Product Fees estimates keyed by ASIN, marketplace, fulfillment channel, listing price, shipping price, and currency. MBOP stores total, referral, FBA, variable closing, raw breakdown, and status fields for FBA prep pricing/ROI review.
- `amazon_return_recovery_cases`: Amazon-specific workflow cases for customer
  returns/removals returned to the business, including normalized return
  evidence, manual inspection/disposition, reimbursement review, and FBA
  routing state.
- `amazon_return_recovery_events`: append-only event timeline for Amazon Return
  Recovery inspection, decision, case-review, and FBA routing actions.
- `amazon_fba_customer_return_rows`: raw and normalized
  `GET_FBA_FULFILLMENT_CUSTOMER_RETURNS_DATA` rows, preserving return reason,
  customer comments, disposition, LPN, order identifiers, ASIN/SKU/FNSKU, and
  raw row JSON.
- `amazon_fba_reimbursement_rows`: raw and normalized
  `GET_FBA_REIMBURSEMENTS_DATA` rows, preserving reimbursement IDs, case/order
  identifiers, ASIN/SKU/FNSKU, reason, approval date, quantity, amount,
  currency, and raw row JSON.
- `amazon_fba_removal_order_detail_rows` and
  `amazon_fba_removal_shipment_detail_rows`: foundation tables for Amazon
  removal reports. The reports remain unreliable from Amazon as of 2026-06-28,
  so these tables are present but not a dependable data source yet.

Amazon seller/FBA data stays in Amazon-specific tables and must not be written into purchases or purchase_items.

## Catalog And Repricing Intelligence

- `keepa_product_snapshots`: point-in-time Keepa product snapshots, normalized summary metrics, and raw Keepa payloads.
- `keepa_product_history_points`: optional normalized Keepa history points.
- `informed_report_runs`: Informed report request/download/import audit rows.
- `informed_listing_snapshots`: read-only Informed listing/pricing/repricing report rows.
- `informed_rule_snapshots`: reserved for read-only rule report rows when available.
- `informed_rule_name_overrides`: manual display-name mapping for Informed numeric strategy/rule IDs.
- `amazon_repricing_advisor_snoozes`: page-specific snooze state for aged inventory recommendations.

Keepa and Informed data are advisory intelligence only.

## Sourcing Workspace

Presentation cardinality: multiple qualifying eBay listing/variation options
may share one ASIN. The ASIN-unique coverage queue below is discovery work,
not a uniqueness rule for sourcing opportunities. Exact repeated evaluations
are deduplicated for display by ASIN/listing/variation. The December 24 change
requires no schema migration and preserves historical actions and row IDs.

- `sourcing_settings`: operator-configurable sourcing thresholds, buyer ZIP,
  allowed item-location countries, Best Offer threshold, and excluded keywords.
- `sourcing_coverage_cycles`: durable daily catalog coverage-cycle headers,
  including total eligible ASINs, priority bucket counts, searched/remaining
  counts, completion percentage, last run, last stop reason, and quota reset
  context.
- `sourcing_coverage_cycle_items`: one row per ASIN in a coverage cycle,
  including priority bucket, queue position, processing status, source evidence,
  last eBay check, Browse calls used, candidate counts, qualifying opportunity
  counts, and retry/error context.
- `sourcing_runs`: one row per sourcing scan, including mode, counts, status,
  settings snapshot, API call count, errors, optional coverage-cycle link, stop
  reason, Browse quota snapshots, per-priority coverage metrics, and
  `raw_summary_json.ebay_search` call-type/detail diagnostics.
- `sourcing_seed_asins`: ASINs selected for a sourcing run from the coverage
  queue, recent Amazon sales, purchased-not-sent Amazon-bound items, or active
  listings, including Amazon title/image, target sale context, velocity,
  inventory need, queue position, and warning flags. `source_mode` accepts
  `wholesale_catalog` when the primary discovery source is an eligible wholesale
  selection. Duplicate-source provenance is retained in
  `raw_context_json.source_modes` and `raw_context_json.wholesale_catalog`; the
  existing priority and economics fields remain authoritative.
- `sourcing_blocked_asins`: operator-maintained product-level blacklist for
  ASINs that should be excluded from future sourcing seed generation.
- `sourcing_ebay_candidates`: eBay Browse candidate listings with raw payload,
  buying options, item location, shipping quote state, price, landed cost,
  quantity, auction, and Best Offer metadata.
- `sourcing_opportunities`: scored candidate rows shown to the operator with
  opportunity type, workflow status, profit/ROI context, offer/bid guidance,
  flags, and score.
- `sourcing_opportunity_batches`: durable sourcing batches for the
  Replenishment queue, including requested/current counts, cumulative seed
  cursor, eBay Browse API-call count, stop reason, quota diagnostics, and
  funnel diagnostics. Unified coverage-cycle runs use
  `requested_opportunity_count = 0` to mean "spend available daily Browse
  quota" rather than "stop after N opportunities"; quota stops are recorded as
  `ebay_out_of_quota`, `ebay_rate_limited`, or `quota_reserve_reached` and
  displayed as "Out of quota".
- `sourcing_opportunity_batch_items`: stable membership of opportunities
  presented in each progressive sourcing batch so later batches do not repeat
  rows already shown to the operator. Coverage Cycle `Opportunities Presented`
  is derived from unique opportunity IDs in these rows for completed batches
  associated with the cycle's sourcing runs.
- `sourcing_actions`: operator action history for dismiss, watch, ROI snooze,
  and purchased/offer-made workflows.
- `sourcing_purchase_matches`: links sourced opportunities to imported eBay
  buyer purchases after the purchase exists in MBOP.
- `sourcing_listing_snapshots`: point-in-time eBay/Amazon evidence snapshots
  for opportunities, sourcing actions, and best-effort historical/manual
  purchase backfill.
- `matching_intelligence_examples`: rebuildable labeled examples for match,
  non-match, condition, business, availability, and review evidence.
- `matching_intelligence_receiving_outcomes`: receiving-owned verification
  outcomes for correct item, wrong item, wrong condition, packaging issue,
  incomplete item, listed successfully, structured image clues, and notes.
- `sourcing_seller_intelligence`: derived advisory seller metrics and seller
  status used by sourcing diagnostics.

Sourcing remains advisory until a matched eBay buyer purchase is imported.
Only the purchase matcher may enrich matched `purchase_items` rows with sourced
ASIN, Amazon title, and target sell price.

## Inventory Reconciliation And Valuation

- `inventory_positions`: derived current inventory positions with separate physical location, marketplace intent, listing channel, operational status, condition/disposition, and explicit inventory state.
- `inventory_movements`: reserved append-only inventory transition audit table.
- `inventory_reconciliation_events`: reconciliation run summaries.
- `inventory_reconciliation_event_items`: item-level reconciliation findings.
- `inventorylab_active_inventory_backfill`: historical InventoryLab active-inventory cost/date context.
- `inventorylab_inventory_valuation_snapshots`: InventoryLab valuation opening-balance snapshots for legacy Amazon FBA inventory.
- Legacy retired objects pending retention-approved cleanup:
  `ynab_category_balance_snapshots`, `ynab_business_transactions`, and
  `business_value_snapshots`. These are no longer active MBOP sources after ZFI
  verification; see `sql/2026-07-14_retire_mbop_financial_legacy.sql`.

ZFI is a separate application/repo with separate auth and its own Supabase
database. MBOP does not store ZFI personal finance data. The manual
`integrations/push_zfi_business_summary.py` job writes summarized
business-operational payloads into a ZFI-owned table documented in
`docs/ZFI_INTEGRATION.md`.

Legacy `business_value_snapshots.raw_rollup_json.amazon_outbound_value`
included MBOP outbound FBA shipment cost plus Amazon inbound cost not already
covered by a saved MBOP outbound shipment ASIN. That table is historical
migration/audit context only.

Inventory reconciliation tables are derived and additive. Workflow corrections must route through the workflow that owns the underlying state.

## Frontend Support APIs

- `/api/screen-data-freshness`: backend-only freshness map used by MBOP screens
  to display screen-specific `Last updated` timestamps near refresh controls.
  The route reads lightweight timestamp signals from source tables and local
  sync files; it does not create schema objects.
- `/api/order-problems`: backend-owned unified problem/return queue with
  candidate detection, stage filtering, sorting, pagination, and summary counts.
- `/api/order-problems/[id]/actions`: MBOP-local order-problem workflow actions.
- `/api/wholesale/products/[productId]/matching`: service-role wholesale candidate evidence and protected manual-selection/rematch actions.

## Wholesale Amazon matching

- `wholesale_catalog_searches`: cached identifier and title/platform result sets plus human-auditable query context.
- `wholesale_amazon_candidates`: per-product ASIN compatibility, prior sales, Keepa velocity, eligibility, rank, and reasons.
- `amazon_listing_eligibility_evidence`: seller/marketplace/ASIN/condition eligibility cache shared by wholesale matching.
- `wholesale_match_states`: selected candidate, manual/automatic source, identity signature, and workflow status.
- `wholesale_enrichment_runs` and `wholesale_enrichment_work_items`: bounded resumable worker state.
- `vw_wholesale_matching_products`: selected-match list projection.

## Wholesale opportunity evaluation

- `wholesale_opportunities`: one current lifecycle row per supplier product and marketplace.
- `wholesale_evaluations`: immutable versioned economic, inventory, supplier-history, and risk snapshots.
- `wholesale_decisions`: append-only temporary/hard pass, reversal, resurfacing, and draft action history.
- `wholesale_order_candidates`: active/released draft buying intentions; never owned inventory or a submitted order.
- `wholesale_order_candidate_requests`: durable Add to Order idempotency results.
- `wholesale_product_classifications`: persistent, reversible product-level exclusions such as confirmed non-NA versions.
- `wholesale_decisions.decision_context`: list identity, selected ASIN, and reason-specific evidence at pass time for conditional resurfacing.

## Important Views

- `vw_purchases_dashboard`: authoritative purchase dashboard/list view including `unit_cost`.
- `vw_latest_amazon_fba_inventory_snapshot`
- `vw_latest_amazon_listing_snapshot`
- `vw_latest_amazon_inventory_planning_snapshot`
- `vw_latest_keepa_product_snapshot`
- `vw_latest_informed_listing_snapshot`
- `vw_latest_inventorylab_inventory_valuation`
- `vw_latest_amazon_finance_balance_snapshot`
- `vw_inventory_position_summary`
- `vw_open_inventory_reconciliation_items`

Retired pending cleanup:

- `vw_latest_ynab_category_balance_snapshot`

## Purchase delivery backlog (2026-09-15)

The service-only, read-only `purchase_delivery_stats()` RPC (migration `20260915145955_mbop_purchase_delivery_stats.sql`) aggregates deduplicated purchase-view quantities and authoritative unit costs for inbound and delivered-not-received backlog. It excludes reporting-excluded and completed/return/cancelled lifecycle rows; no source data or indexes are added.

## Sourcing cache metadata (2026-09-14)

Additive MBOP migrations 20260914193000 and 20260914193100 add sourcing_cache_dirty (per-backend transactional dirty marker), sourcing_cache_state (cache revision), sourcing_cache_version(), statement invalidation triggers on the documented 27 read dependencies, sourcing_list_diagnostics_json()/sourcing_list_diagnostics() and sourcing_keepa_has_offers(). Metadata is RLS protected, and cache/projection RPC execution is service-role only. They do not change operational rows or matching decisions. See [source coverage, concurrency tests and recovery](sourcing_run_cache_2026-09-14.md).
