# Backend Architecture

## December 24 export and local-disposition release

Server-owned `amazonSkuIdentity.ts` resolves FBA/MF export identities and checks
exact proposed SKUs against known marketplace listings/offers. Ambiguous MF
derivation uses bounded exact-SKU imported-sales reads, with at most four in
parallel. The selected-export preview and batch-save routes use the same
resolvers/validation; frozen re-exports bypass regeneration.

The authenticated Order Problems action calls service-role-only
`mbop_keep_problem_item_for_ebay`, which rechecks local eligibility under locks
and atomically records the item disposition and operator history. Receiving
preserves backend marketplace values. No scheduler or Amazon API write is
added. See [release receipt](aws/RELEASE_2026-12-24_REMAINING_WORKFLOWS.md).

## ZFI Buying backend contract (2026-09-07)

public.zfi_ebay_purchase_facts aggregates item quantities/current costs at logical eBay-order grain. Fixed server routes under /api/integrations/zfi/buying provide bounded reads and purchase-ingestion request/status through the existing ECS launcher. API and updated scheduled workers share an atomic database reservation. Implementation is local; activation requires migration and coordinated worker rollout, with cadence unchanged. [Details](ZFI_BUYING_INTEGRATION.md).


Last updated: 2026-12-24

## Wholesale Supplier History

Wholesale Phase 1 is a separate, offline-first Python importer with an atomic
service-role RPC and bounded Python repository reads. Its source-of-truth tables
store supplier products and dated quotes, with no eBay sourcing, purchase,
receiving or marketplace behavior. Implementation is local and production
migration is pending. See [wholesale Phase 1](WHOLESALE_PHASE1.md).

## Core Flow

MBOP follows one primary architecture:

Python integrations -> Supabase PostgreSQL -> Next.js API routes -> React frontend

Supabase is the operational source of truth. The frontend never talks directly to Supabase and must render backend/API-provided values rather than rebuilding business logic in React.

## Ownership Boundaries

Purchases, receiving, order problems/returns, Amazon Return Recovery, Amazon
FBA shipment prep, inventory reconciliation, sourcing, repricing advice, and
external intelligence are separate domains.

- `purchases` and `purchase_items` own acquired eBay buyer purchase inventory.
- Sourcing owns advisory replenishment opportunities, eBay candidate discovery,
  operator sourcing actions, and links to imported purchases only after the
  eBay buyer purchase exists in MBOP.
- Matching Intelligence owns reusable sourcing evidence, listing snapshots,
  labeled match/non-match examples, and advisory seller intelligence. It is a
  foundation for improving Amazon-to-eBay replenishment matching and must not
  launch eBay-to-Amazon sourcing by itself.
- Receiving owns physical verification, received quantities, return-pending decisions, marketplace assignment, received dates, and the transition to `received`.
- Multi-package eBay orders use `inbound_shipments` plus
  `inbound_shipment_items` as package-level receiving rows. A package row can
  be received independently of the purchase item as a whole. If only some units
  are received while other package links remain open, MBOP splits the received
  quantity into a `received` purchase item and keeps the remaining quantity on
  a separate in-transit/delivered package row instead of opening a missing-item
  problem.
- If a seller attaches extra tracking numbers but all ordered units are later
  received, MBOP closes the remaining open package links as
  `closed_fully_received_elsewhere` and removes open missing-item problem cases
  for that purchase.
- When one eBay order contains multiple different games and multiple tracking
  numbers, package links are intentionally treated as ambiguous until
  receiving. MBOP does not infer which game was in which package from tracking
  alone; the operator verifies quantities per package row.
- Order Problems owns return/refund follow-up, eBay return/case metadata,
  cancelled-refund follow-up, missing-item/replacement follow-up, and local
  operator action history in `order_problem_cases` and `order_problem_events`.
- Amazon FBA shipment prep owns grouping received Amazon-bound items for export, shipment ID assignment, and moving included units to `listed`.
- Send to Amazon only sees `received` Amazon-bound purchase item quantities.
  Units still in transit, partially delivered, or tied to unresolved package
  links remain in Receiving/Order Problems and do not enter FBA prep until
  verified.
- Amazon Return Recovery owns Amazon customer returns/removals returned to the
  business, reimbursement-review evidence, manual inspection/disposition, and
  non-purchase routing back into FBA through `fba_shipment_source_items`.
- Non-historical FBA shipment item links remain workflow-owned by FBA prep and are projected into inventory value as outbound to Amazon only for quantities Amazon has not yet received or made available.
- Amazon FBA shipment sync reads Amazon inbound shipment status and shipment-item quantities, stores fulfillment center, carrier ETA/tracking context, FBA availability metrics, and milestone timestamps on FBA shipment workflow tables.
- Amazon FBA shipment sync also attempts a cached Fulfillment Inbound v2024
  identity bridge from Amazon shipment confirmation ID to inbound plan/internal
  shipment IDs. The bridge stores raw payload context and any tracking details
  returned, but missing v2024 identity/tracking does not fail status or item
  quantity refreshes.
- Amazon SP-API snapshot tables own read-only Amazon inventory, listing, planning, and finance data.
- Keepa tables own read-only catalog, offer, price-history, sales-rank, and competition intelligence.
- Informed tables own read-only repricer report snapshots and advisory rule/price context.
- ZFI owns personal finance, household/business net worth, cash-flow planning,
  tax classification, owner draws/contributions, YNAB integration, business
  cash, long-range financial planning, and ongoing business value history. MBOP
  may push summarized business-operational finance payloads to ZFI Supabase,
  but MBOP must not query ZFI or import ZFI personal finance data. Legacy MBOP
  YNAB tables are audit/comparison history only until cleanup.
- eBay draft search-link sheet support is a spreadsheet utility, not a marketplace
  write workflow. See `docs/subsystems/ebay_draft_pricing.md`.
- `inventory_positions` and reconciliation tables are derived and rebuildable; they do not replace workflow ownership.

## Integration Orchestration

`run_all_syncs.py` is the scheduler orchestrator. In production, AWS
EventBridge Scheduler launches ECS/Fargate `mbop-scheduler-task` runs using
explicit group names. Local Windows Task Scheduler jobs are retired and should
not be recreated unless a local disaster-recovery fallback is intentionally
designed.

- `core`: eBay buyer purchases, sourcing purchase matching for opportunities
  marked Purchased / Offer Made, EasyPost tracking, RevSeller enrichment with
  optional AI same-system review, guarded Keepa missing-purchase-title repair,
  recent Amazon sales orders, new MF Veeqo label costs, recent sales
  profitability, and inventory reconciliation. This group is intended for
  2x/day runs.
- `daily`: Amazon FBA inventory, Amazon FBA shipments, Amazon listing status,
  Amazon inventory planning, Amazon finance balances, 60-day Amazon sales
  finance refresh, daily sales profitability, Amazon Return Recovery customer
  return/reimbursement reports, Informed Repricer reports, sourcing listing
  availability cleanup, and Matching Intelligence refresh.
  YNAB sync and daily business-value snapshot jobs are retired from MBOP. This
  group is intended for 1x/day runs.
- `catalog`: sourcing listing availability cleanup, scheduled Trading
  availability fallback, guarded Keepa active-Amazon stale refresh, and
  Matching Intelligence refresh. Keepa work is token-aware and can run daily or
  less often.
- `amazon-return-recovery`: Amazon FBA customer return report and reimbursement
  report import for the Return Recovery queue. Removal order/shipment reports
  remain manual until Amazon report payloads consistently include useful item
  identity and LPN fields.
- AWS production schedules use the cloud-specific groups documented in
  `docs/aws/MBOP_AWS_SCHEDULER_PLAN.md`. System Health reads Supabase
  `scheduler_runs` and `scheduler_run_jobs` telemetry for those groups,
  including detail-drawer history and parsed per-job metrics from scheduler
  output.

Sourcing Workspace opportunity discovery uses a unified daily catalog coverage
cycle. The web API and the daily `sourcing-catalog` scheduler group both launch
`integrations/run_daily_catalog_sourcing.py` through
`integrations/run_daily_sourcing_discovery.py` for backward-compatible
orchestration. The runner builds one durable ASIN queue per coverage cycle:
recently sold ASINs first, purchased-but-not-sent-to-Amazon ASINs second, and
the remaining eligible catalog third. It reads eBay Developer Analytics for the
`buy.browse` daily quota, searches queue chunks until usable quota is spent or
the cycle is complete, and stores every qualifying opportunity it finds in
`sourcing_opportunity_batches` for operator review. A coverage cycle prevents
re-searching the same ASIN during the same pass and adds newly eligible ASINs to
the end of the active cycle. The queue is restricted to video game catalog ASINs
using backend category/product-group/platform evidence before persistence; the
frontend only reads the saved queue state. Coverage-cycle API routes page
through the full queue when summarizing buckets so the UI totals match durable
cycle metrics. If eBay Browse quota is exhausted or the configured reserve is
reached, the runner refreshes live eBay quota before stopping when eligible
ASINs remain; if usable quota still exists, it extends the effective run budget
and continues the cycle. True quota stops complete with an "Out of quota" stop
reason instead of being treated as failed jobs. The frontend renders saved
backend cycle/batch/quota
diagnostics and does not calculate matching, profitability, or queue eligibility
in React.

Wholesale matching is an additive discovery input to this queue. Compatible
selected ASINs with fresh shared New-condition eligibility join catalog priority,
and duplicate ASINs merge supplier/import/product provenance without changing
the stronger source's priority or economics. The runner reads the shared
eligibility cache centrally: fresh restrictions exclude all seed sources, mark
pending cycle items ineligible, and dismiss only unpurchased open opportunities
with action history retained. This adds no scheduler or provider loop.

Sourcing displays every distinct eBay listing/variation that passes matching
and business rules, grouped by ASIN even when sorting. It collapses repeated
evaluations only for the same ASIN/listing/variation. ASIN-level compaction was
retired on December 24, 2026; its compatibility command makes no changes.
Historical `duplicate_open_asin_opportunity` actions remain audit evidence,
not operator exclusions. Previously hidden rows must pass normal guarded
re-evaluation before returning; operator decisions and holds remain protected.

Normal sourcing listing availability cleanup uses eBay Browse evidence. The
daily `sourcing-catalog` group also runs the Trading API `GetItem` fallback
after the Browse cleanup so open/unreviewed opportunities can still be cleaned
when Browse quota is exhausted. It uses the legacy item ID from Browse IDs,
classifies ambiguous/error states as unknown, and only dismisses
`no_longer_available` when Trading fields reliably show the exact listing is no
longer purchasable.

The 2026-07-12 eBay Browse call-efficiency audit lives at
`docs/ebay_browse_call_efficiency_audit_2026-07-12.md`. In the monitored
production ECS run, daily catalog sourcing searched 248 ASINs with 1,498
counted Browse calls, or 6.04 calls per ASIN. The measured split was 666 search
query calls and 832 inferred item-detail shipping-enrichment calls. Future
optimization should prioritize lazy/bounded detail enrichment, adaptive alias
stopping, and detail-call dedupe/cache diagnostics before requesting a larger
eBay quota.

The first optimization pass is documented in
`docs/ebay_browse_call_optimization_implementation_2026-07-13.md`. It keeps
the existing schema and stores exact call-type counters, detail reasons, and
compact detail-call outcomes in `sourcing_runs.raw_summary_json.ebay_search`.
The daily coverage runner aggregates chunk summaries into the completed run so
Coverage Cycle diagnostics can display search calls, detail calls, retries, and
detail usefulness without treating rounded per-cycle-item calls as
authoritative.

The legacy eBay supplier returns sync has been removed from active
orchestration and System Health. The Order Problems return workflow uses
`integrations/ebay_sync_order_problem_returns.py` as a scheduled, read-only eBay
Post-Order importer for returns, INR inquiries, inquiry detail records, and
open cases. It writes only to `order_problem_cases` and `order_problem_events`.
Inquiry detail enrichment is required because seller make-it-right/escalation
dates and replacement tracking are not present in the inquiry search summary.
When replacement tracking for an item-not-received inquiry shows progress, MBOP
keeps the case in replacement follow-up; when the replacement tracking is
delivered, MBOP closes the case as `resolved_received_item` and moves the
purchase item back to `delivered` for Receiving verification.
Order Problems is episode-based: a single purchase item can have multiple
closed historical episodes and at most one open episode. Closed late-delivery or
INR episodes do not suppress future episodes for the same item. Receiving
exceptions can open a new return-needed episode, and later eBay return syncs
enrich that active episode instead of being treated as a continuation of an old
closed inquiry.
Cancellation/refund exceptions can be represented locally as
`ebay_cancellation_sync` rows while first-class cancellation search automation
is evaluated.

`integrations/inventory_source_balance_audit.py` is a secondary control, not a
freshness sync. It should run after FIFO allocator runs, after large purchase or
sales backfills, and as a monthly close check. It verifies that purchase source
units reconcile to sales COGS consumption, active inventory COGS layers,
opening-history boundary adjustments, and other explicit adjustments. It is
manual/on-demand after the AWS scheduler migration; the legacy local monthly
Windows task has been removed.

`integrations/inventory_reconcile.py` refreshes the derived current
`inventory_positions` snapshot through the Supabase RPC
`replace_inventory_positions_current`. The RPC inserts a new snapshot token,
marks the new rows current, and retires older current rows instead of deleting
them. Consumers must filter to `inventory_positions.is_current = true` unless
they are intentionally auditing historical snapshots. This avoids fragile
PostgREST chunked delete loops and foreign-key cleanup under Supabase IO
pressure.

Independent integration failures are collected and reported while later syncs continue running. This prevents one external API failure from blocking unrelated freshness work.

`integrations/push_zfi_business_summary.py` is an outbound-only export to ZFI
Supabase. It defaults to dry run for manual use, and production scheduler
groups that refresh Amazon/SP-API sales, finance, inventory, or shipment source
data run it with `--apply` as a nonblocking final push.

The orchestrator writes the latest per-job state to Supabase scheduler
telemetry in cloud runs and to `logs/sync_health.json` for local/manual runs,
appends run history to `logs/sync_runs.jsonl`, uses a lock to prevent
overlapping scheduled runs, and performs a tiny Supabase read before launching
work. Each job writes a `running` health record when it starts and replaces it
with `ok` or `failed` at completion. If a scheduled wake-up causes multiple
groups to start at once, lock losers write `blocked` health records so System
Health shows the missed work instead of appearing stale or silently successful.

## UI Data Freshness

Each MBOP screen with a refresh control shows a nearby `Last updated` indicator.
The frontend reads these values through `/api/screen-data-freshness`; it does
not query Supabase directly. Most screens display the newest relevant source
timestamp for that screen. Dashboard is now operational-only. Its freshness
indicators are based on MBOP operational source timestamps such as purchases,
inventory, Amazon sales, Amazon finance, sourcing, and system-health telemetry;
it no longer depends on MBOP-owned YNAB or business-value snapshots.

Purchases freshness includes eBay purchase import batches, tracking updates,
Order Problems case/event updates, and RevSeller enrichment diagnostics because
the Purchases workspace now contains both the editable purchases table and the
Order Problems queue.

Roadmap:

- Add a resumable Keepa backfill runner, similar to the Amazon sales history
  backfill, for controlled capture of Keepa data for out-of-stock inventory
  items without spending tokens from frontend page loads.
- Add a non-eBay purchases workspace as the go-forward source for supplier,
  prep-center, and direct-to-Amazon purchase cost entry. InventoryLab imports
  should be treated as completed legacy bridge/backfill data; future purchase
  costs should come from either the eBay purchase sync or MBOP-entered non-eBay
  purchases. The future direction for the TIM spreadsheet is MBOP -> TIM export
  or update, not scheduled TIM -> MBOP sync.
- Complete Sales Orders COGS handling:
  - eBay purchase FIFO allocation has been implemented in
    `integrations/apply_ebay_purchase_fifo_cogs.py` and run after the 2025
    Amazon sales-order backfill. It can include explicitly Listed legacy
    purchase-item lots from non-eBay suppliers when those lots have ASIN,
    quantity, and cost.
  - non-eBay FIFO allocation and targeted rebalancing have been implemented in
    `integrations/apply_non_ebay_fifo_cogs.py`.
  - rerun the missing COGS review export and manually review only the remaining
    no-match or quantity-short exceptions.
  - track legacy InventoryLab/opening inventory drawdown separately from MBOP
    FIFO-owned inventory.
  - prevent cost-layer over-consumption and preserve separate
    `amazon_sales_cogs_consumption` records.
- Expand Sales Orders refund handling beyond basic canceled/refunded exclusion,
  including full versus partial refund classification from Amazon finance
  events.
- Add Sales Orders order-level drilldown/rollup views on top of the current
  item-level profitability rows.
- Add manual adjustment workflows for exceptional fulfillment cost and COGS
  corrections using the existing `manual` source values.
- Continue Amazon order and inventory missing-data cleanup until remaining
  Sales Orders COGS/fee exceptions and open inventory reconciliation findings
  are either resolved or explicitly classified.
- Extend Order Problems return handling with full case/event drawer timelines,
  scheduled cancellation search import if more refund-follow-up cancellations
  appear, and controlled partial refund cost adjustment when the item is kept.
- Continue Amazon Return Recovery/removals work after the operational first
  slice: resolve or work around unreliable Amazon removal reports, add manual
  removal order creation, expand reimbursement case prep, add eBay/disposal
  closeout paths, and project states into inventory/dashboard summaries.
- Add an Amazon Inventory Discrepancy workflow for Amazon receiving shortages,
  lost inventory, warehouse-damaged inventory, and customer returns that do not
  come back to the business. This should be separate from Purchases, Receiving,
  and FBA shipment prep because Amazon-side discrepancies have different
  evidence and resolution paths.
- Add future eBay seller-order ingestion in separate seller-sales tables without
  writing to `purchases` or `purchase_items`.
- Mature the Sourcing workspace with UI-run orchestration, AI image/title
  observations, expired listing detection, ROI snooze reactivation, and API
  quota/cache cadence for dismissed and snoozed listings.

## External API Safety

All external API integrations are read-only unless explicitly documented otherwise.

- Amazon SP-API uses LWA auth and an explicit read-only path allow-list.
- Amazon write endpoints, restricted PII flows, and seller order/customer PII are not used.
- Amazon Catalog Items v2022-04-01 is used only by offline/cache integrations,
  not page rendering. `integrations/amazon_sync_catalog_items.py` requests
  attributes, summaries, relationships, product types, classifications, images,
  and identifiers, then stores normalized exact-ASIN identity evidence in
  `amazon_catalog_item_identity_snapshots`.
- Amazon Seller Central account-health and feedback observations stay in
  Amazon-specific dashboard tables. `GET_SELLER_FEEDBACK_DATA` is allowed only
  as a read-only Reports API source for 1-3 star feedback alerts.
- Keepa token-spending calls are never triggered by frontend page loads.
- Wholesale matching always executes independent identifier and title Amazon Catalog branches, merges candidates by ASIN, and preserves human-auditable query evidence. Title discovery reuses shared title decomposition and tries up to three versioned variants: cleaned title plus platform, compact core plus platform, and core only. Its worker reuses Catalog, Keepa, and `new_new` Listings Restrictions caches and persists bounded resume state; the wholesale API only reads stored evidence or applies protected operator selections/rematch requests.
- Wholesale Phase 3 economics run in the bounded backend evaluator and persist immutable inputs/results. The `/wholesale` frontend renders API DTOs. Product Fees are cached at each explicit price basis, draft commitments are separate soft exposure, and informational risk JSON is excluded from ROI, qualification, and capacity calculations. Pass decisions capture reason-specific evidence, and the evaluator clears them only when the relevant condition materially changes and all readiness gates pass.
- `GET /api/wholesale/full-import` reads one selected supplier import, derives explicit current business reasons on the server, and returns a filtered, paginated audit view. The supplier effective date remains distinct from the import timestamp.
- Informed Listings Management upload/write paths are not used.
- YNAB data belongs in ZFI. MBOP must not add new YNAB integrations or import
  ZFI-owned YNAB data.
- Sourcing marketplace integrations are read-only; MBOP does not purchase,
  bid, submit Best Offers, or create eBay actions automatically.

## Backend-Owned Business Logic

Backend/API layers own:

- landed cost and dashboard cost totals
- purchase status filtering and pagination
- receiving validation
- FBA grouping and cost aggregation
- inventory value rollups
- repricing recommendation tiers, buckets, target prices, and reasons
- ZFI summary export payloads

Inventory value rollups treat saved current FBA shipment links as MBOP outbound-to-Amazon cost only while the shipment item has remaining outbound quantity. Once Amazon shipment sync shows units received or available, the received quantity is no longer projected as MBOP outbound inventory. InventoryLab snapshots remain audit context only and do not replace MBOP/Amazon source-of-truth tables.

Frontend components render API-provided values and manage UI workflow state only.

## Sales Orders Operating Cutoff

Amazon Sales Orders is a 2025-forward MBOP operating dataset. The sales sync and
backfill scripts enforce a 2025-01-01 purchase-date cutoff because Amazon can
surface old orders through recent `LastUpdatedAfter` activity. The Sales Orders
API also clamps requested start dates to 2025-01-01.

`missing_fees` remains the stored profitability status for compatibility. The
Sales Orders API uses Amazon `order_status` to split display status: unfulfilled
orders show `Pending`, while shipped/fulfilled orders show `Missing Fees`.

Amazon sales finance sync uses the legacy order-specific financial-events
endpoint first. It also stores newer `/finances/2024-06-19/transactions` rows in
`amazon_sales_finance_transactions` and derives normalized fee rows from the
transaction `AmazonFees` breakdown only when the legacy endpoint is empty for
that order. This covers Seller Central `DEFERRED` transactions whose fee
breakdown is visible before the older endpoint returns order events.

Fulfillment cost for Sales Orders is backend-owned. Active manual overrides in
`amazon_sales_fulfillment_cost_overrides` are applied first for external label
purchases. Otherwise, AFN/FBA orders use Amazon FBA fulfillment fee rows, and
MFN orders prefer Veeqo label costs before falling back to Amazon Seller Central
shipping-label adjustment events when Veeqo is missing. Sales Orders displays
no-charge Amazon replacements as
`Replacement`, while fully refunded rows are classified as `refunded` from
refund principal events even if the Amazon order status still says `Shipped`.

## Amazon Cash Source Value

Amazon cash valuation uses two Amazon Finance concepts:

- Amazon-held cash: deferred transactions plus open financial event groups.
- Amazon-to-bank in-transit cash: fund transfers still marked `Processing`.

MBOP no longer reconciles completed Amazon transfers against MBOP-owned YNAB
Business deposit history. Completed transfer IDs and amounts may remain in the
raw Amazon Finance snapshot for audit/reference, but they are not counted as
in-transit once Amazon reports them completed/succeeded.

## Sourcing read cache

Sourcing list GETs validate a committed-data revision through the server-only sourcing_cache_version RPC. Database statements on the 27 sourcing/list-annotation sources mark their backend dirty transactionally; freshness reads drain committed markers without waiting on operational writers. Lists use compact computed SQL fields, bounded server/browser caches, Buy List first and serial background tab preloading. Full review evidence loads from the exact-opportunity evidence API; frontend counts remain API-owned. See [implementation and validation](sourcing_run_cache_2026-09-14.md).
