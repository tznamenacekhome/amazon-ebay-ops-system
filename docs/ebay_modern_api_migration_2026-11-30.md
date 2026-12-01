# eBay modern API migration and operational routing

Assessment date: November 30, 2026, Pacific. Target: **May 31, 2027**.
This report distinguishes observed production behavior, inspected contracts,
implemented safeguards, and migration work that still requires acceptance.

## Executive findings

- Keep Trading sourcing and the working Trading purchase writer. Modern buyer
  GraphQL reads are blocked by missing buyer OAuth scopes, despite observable
  application quotas. No consent, credentials, permissions or marketplace actions
  were changed.
- Route compatible operational evidence through Browse first, with supported
  Trading fallback. Optional image metadata remains background work and cannot
  interrupt order persistence. Images themselves are never retrieved or analyzed.
- Replace repeated startup offer downloads with a fenced, demand-only Pacific
  daily refresh. An incomplete fetch never becomes successful empty evidence.
- Change Browse protection from 500 operational + 1,000 discovery to **250
  operational + 0 fixed discovery**. Coordinate saved detail work and searches.
  Keep Trading's existing **500** protected calls until essential migrations pass.
- Preserve the original 558 source pairs and current recovery. At the baseline,
  Sheet4 already contained 45 saved pending rows; this release does not import tabs.

Final runtime **42fd55ea8258**, worker **195**, web **246**, deployment verification
and bounded production results are in the [release receipt](ebay_modern_api_release_2026-11-30.md).

## 1. Dependency inventory

`integrations/` is abbreviated below. All active Trading calls share **one
5,000-call application allowance**, not a pool per method. Trading authentication
uses an OAuth refresh grant and IAF token header; the XML element named
`eBayAuthToken` does not establish Auth'n'Auth use. Post-Order uses the existing
OAuth token with `Authorization: IAF`. Production timings and revisions were
read from AWS, not inferred from historical documentation.

| Operation / calling code | Execution and business purpose | Required evidence | Quota / priority / migration |
|---|---|---|---|
| GetOrders — `ebay_sync_buyer_purchases.py` | Two purchase-ingestion schedules; supported on-demand ingestion | OrderID, OrderLineItemID, TransactionID, ItemID, dates, quantity, seller, currency, costs, shipping/tax, status, tracking | Essential, shared ledger; 17 calls Nov 30, 18 Nov 29, observed maximum 36/day in this sample. P0: buyer GraphQL Order shadow, retain writer |
| GetOrders — `ebay_sync_buyer_tracking.py` | Supported manual tracking refresh; current scheduled tracking group uses EasyPost | Order/line identity, shipped/delivered signals, tracking/carrier | Shared Trading transport; no separately identifiable recent scheduled consumption. P0 with Order migration |
| GetOrders — `ebay_sync_order_problem_returns.py` | Two returns/order-problem schedules; buyer refund reconciliation | Order IDs, refund/payment adjustments, item identities/status | Essential, ledger; 12 calls Nov 30, normally 15/day. P0 Order parity |
| GetMyeBayBuying / BestOfferList — `sync_ebay_buying_offers.py` | Previously unconditional purchase/catalog/Flipmine startup; now shared scorer demand and explicit manual command | Listing ID, USD item offer, status or explicit status omission, variation identity, complete pagination | 74 calls Nov 30, 132 Nov 29. P1 optimized Trading now; modern Offer only after authorization and parity |
| GetItem — `ebay_listing_evidence.py` | Catalog sourcing, Flipmine and shared evidence consumers | Text/structured identity, condition, contents, price, buying options, seller, quantity, availability, image URLs | Sourcing stays Trading-first; operational router Browse-first. Sourcing job total 4,493 Trading calls Nov 30 includes shipping, not just GetItem |
| GetItemShipping — shared listing router | Viable calculated-shipping candidates | Destination country/postcode, purchased quantity, service/currency/cost | Same Trading pool and caller sourcing class; preserve verified contextual quote. Browse supplies operational shipping where sufficient |
| GetItem image metadata — `ebay_listing_images.py` | Optional purchase/receiving image URL enrichment | Exact listing identity and HTTPS image URLs | Background; 21 Trading metadata calls Nov 28, five Nov 27. Browse-first now; recently ended listings may still need Trading |
| GetItem — `refresh_sourcing_listing_availability_trading_fallback.py` | Supported manual fallback; scheduled legacy path exits as superseded when shared router enabled | Exact listing status, end date, quantity/quantity sold, buying options | Background shared ledger. Scheduled availability used 45–58 Trading calls/day Nov 24–29; shared router now Browse-first |
| `return/search`, `return/{id}` — `ebay_sync_order_problem_returns.py` | Buyer return discovery and known-case enrichment | Case/return and order IDs, lifecycle, refunds, return tracking | Legacy Post-Order REST; no reliable operation quota ledger. P0 discovery gap; known return detail has GraphQL candidate |
| `inquiry/search`, `inquiry/{id}` — same | Buyer inquiry discovery and detail | Inquiry/order IDs, status, dates, outcome | Legacy Post-Order; quota consumption unmetered. P0 discovery gap; known inquiry detail candidate |
| `casemanagement/search` — same | Escalated buyer case discovery | Case/order IDs, state and refund outcome | No demonstrated buyer list replacement; P0 gap, keep functioning path |
| `return/search` — `ebay_sync_supplier_returns.py` | Older supported manual supplier-return importer | Return/order/item linkage, refund and return status | Legacy manual path, not current scheduler target; usage unknown. Keep separate from canonical Order Problems migration |
| `return/search` — `ebay_returns_discovery.py`, `ebay_returns_sample.py`, `ebay_returns_history_sample.py` | Manual diagnostic/read tools | Search members, identifiers and response coverage | Unmetered legacy Post-Order; migrate or retire explicitly after operational replacement |
| GetOrders — `inspect_trading_buyer_orders.py`, `inspect_trading_order_structure.py`, `ebay_test_order_costs.py` | Supported manual diagnostics | Raw order structure and cost reconciliation | Direct `requests.post`, outside shared admission; recent usage cannot be established from the ledger. Do not reduce reserves assuming zero use |
| Shared router consumers — `import_flipmine.py`, `ebay_sourcing_search.py`, `sourcing_catalog_recovery.py`, targeted replay scripts | Saved imports, normal discovery and approved targeted evaluation | Same complete evidence and purchasing safeguards | Indirect dependencies; no separate API allowances. Replay scripts were inventoried, not executed |
| Whitelisted but unused Trading reads — `ebay_trading.py` | GetItemTransactions, GetOrderTransactions, GetUser, GetUserDisputes, GetDispute | No active caller found | Allowlist entries are not evidence of production use; no attributed calls. Verify before future use, do not invent dependencies |

Repository searches found no active Auth'n'Auth token-acquisition/revocation
consumer, legacy platform-notification subscription implementation, Shopping or
Finding API consumer, or Trading selling mutation. Existing eBay draft CSV/manual
seller workflows do not justify introducing an API selling writer. Modern seller
Fulfillment/Inventory reads and EasyPost tracking remain separate workflows.

## 2. Deadlines

The operator supplied the November 30 mandatory retirement announcement, including
the June 30, 2027 deadline and no extensions. The live [deprecation status](https://developer.ebay.com/develop/get-started/api-deprecation-status)
specifically lists **GetOrders: deprecated November 6, 2026; decommission June 30,
2027**. GetItem, GetItemShipping and GetMyeBayBuying did not have independently
confirmed method-wide deprecation dates on the inspected pages. Their migration
deadline follows the supplied umbrella notice; do not label November 6 as their
individual deprecation date.

The old Return Management API's separate deprecated/TBD entry is not the same
thing as MBOP's Post-Order v2 consumers. No individual Post-Order deprecation date
was established. This uncertainty must not delay the May 31 target. Unused API
entries such as CompleteSale and already-retired UploadSiteHostedPictures are not
active MBOP dependencies.

## 3. Modern replacement map

The [migration guide](https://developer.ebay.com/develop/guides/sell/modern-apis-migration-guide)
maps public listing and calculated-shipping reads to Browse, BestOfferList to
`buyerNegotiationHistory`, paid buyer orders to GraphQL Order, and unpaid
commitments to Item Commitment. Known return, cancellation and inquiry detail
queries exist; buyer discovery/search and case capabilities require separate gap
resolution. Seller Fulfillment API order retrieval is **not proof** of buyer
purchase-history coverage.

## 4. OAuth, access and Sandbox

Read-only probes used the existing production application and refresh token.
Initially the normal base-scope token was inspected; a second refresh **omitted
the scope parameter**, retaining the original grant rather than requesting new
permissions. Introspection showed an active token with existing seller/commerce
scopes and **none of the new buyer read scopes**. Refresh-token introspection
returned inactive while the refresh grant itself succeeded; that introspection
result alone does not prove the refresh token is revoked.

| Query family | Minimum buyer read scope suffix | Production finding |
|---|---|---|
| orders, ordersByIds, orderLineItemsByIds | `buy.order.read` | HTTP 200 with GraphQL `FORBIDDEN`; ID queries used retained real order/line IDs |
| buyerNegotiationHistory | `buy.offer.read` | HTTP 200 / `FORBIDDEN`; no evidence parity established |
| itemCommitments / itemCommitmentsByIds | `buy.commitment.read` | Bounded list query denied; by-ID contract inspected, not exercised |
| orderReturn | `buy.return.read` | Known saved return ID denied |
| orderInquiry | `buy.inquiry.read` | Known saved inquiry ID denied; a non-null GraphQL `data` object did not make the error successful |
| contractCancellation | `buy.cancellation.read` | Required scope absent; no known cancellation ID, so no invented-ID probe |
| applicationApiRateLimits | Base scope | Production quota metadata succeeded |

Scope prefix: `https://api.ebay.com/oauth/api_scope/`. The published schema also
allows corresponding broader write-capable scopes, which this migration does
not need. No mutations were invoked. A quota entry proves configured allowance,
not buyer authorization or complete production entitlement.

Use the [authorization guidance](https://developer.ebay.com/develop/guides/sell/authorization)
and developer keyset scope availability before a separately approved read-scope
reauthorization. If those scopes are unavailable for the keyset, ask eBay Developer
Support about enablement. A separate mandatory application approval was not
established by these denied reads; do not claim that consent alone guarantees access.

The [Sandbox overview](https://developer.ebay.com/develop/tools/sandbox) describes
separate Sandbox users and keysets. No configured MBOP Sandbox buyer grant was
verified. The inspected GraphQL pages did not establish API-specific Sandbox
support or a Sandbox endpoint. Do not reuse production tokens in Sandbox, invent
an endpoint, create test purchases, or treat a navigation link as support proof.
Confirm support with eBay before the ingestion shadow acceptance work.

## 5. Actual modern quotas and contract constraints

At **9:05 p.m. Pacific, November 30**, production `applicationApiRateLimits`
reported these independent operation quotas, all in 86,400-second windows with
reset **December 1, 2026, midnight PST**:

| Operations | Limit each | Count / remaining at observation |
|---|---:|---:|
| orders; ordersByIds; orderLineItemsByIds | 5,000 | 0 / 5,000 each |
| itemCommitments; itemCommitmentsByIds | 5,000 | 0 / 5,000 each |
| orderReturn; contractCancellation; orderInquiry | 5,000 | 0 / 5,000 each |
| buyerNegotiationHistory | 4,000,000 | 0 / 4,000,000 |
| applicationApiRateLimits | 5,000 | 0 / 5,000 before this observation was reflected |

These are observation-time balances, not a claim that subsequent denied probes
consume nothing. No 429 or Retry-After header was observed in the bounded GraphQL
probes. Errors were authorization errors in HTTP 200 responses, never empty orders.

The [call-limit documentation](https://developer.ebay.com/develop/api/buy/api_call_limits)
specifies per-operation GraphQL limits and complexity limits: depth 15, 2,000
fields, 11 non-aliased root fields, no root aliases; complexity violations can
return 422 and rate errors can occur in GraphQL error extensions. Future clients
must account for each requested operation and parse envelopes/unions, not HTTP
status alone. No active modern buyer writer is enabled, so no fictitious GraphQL
capacity is added to the Browse or Trading pools or advertised as authorized work.

## 6. Operational Browse routing

Shared operational routers prefer Browse while sourcing keeps Trading first.
Availability, contextual shipping and image URL metadata reuse existing adapters,
cache keys, exact variation rules, buyer destination/quantity and 15-minute maximum
evidence freshness. Optional work uses nonessential operational admission, outside
sourcing class shares; it cannot consume the protected reserve. The post-migration
probe confirmed that the old shared background class was incorrectly blocked by
catalog fair-share despite available provider headroom. Ended purchase image
metadata can fall back to Trading even when Browse says the listing is unavailable;
that exception cannot authorize an available purchasing recommendation.

Required operational evidence remains title/condition, seller, USD price,
buying options, availability/quantity and verified shipping where needed. Cached
evidence is reused only in the correct marketplace/buyer/quantity context.
Missing evidence stays unresolved; a transport or permission problem is not an
unavailable product. Individual malformed optional metadata does not poison other
listings. Capacity pauses stop that optional lookup family without blocking orders.

The initial protected probe made zero listing calls under the old policy. A
post-migration probe established that catalog fair-share also blocked operational
background reads. After separating operational admission from sourcing shares,
one live Browse call succeeded with zero Trading calls, retries or rate events:
title, condition, seller, USD price, buying options, in-stock quantity, contextual
shipping and image URL metadata were present. This is operational field coverage,
not modern account-history parity. The release receipt records the bounded sample.

## 7. Buyer offer history

The shared scorer first completes the normal independent identity, condition,
shipping, profitability, demand, eligibility, seller/history and hold checks.
Only an otherwise Open **Best Offer** recommendation demands account history.
Buy Now opportunities, independently rejected candidates and active holds do not.

`ebay_offer_history_refresh` serializes app-wide demand using a Pacific-day claim,
owner UUID and bounded lease. There is at most one automatic attempt per day.
Fresh/busy/failed claims do not download history again. Success atomically writes
the retained maximum declined and status-omitted offers and completes the claim.
Warnings, pagination failures, partial results and failed persistence do not mark
success. Existing declined/unresolved evidence is never erased by an empty result.
Failed or interrupted attempts retain a visible retry for the next Pacific day;
a busy concurrent reader may check the saved state again without another fetch.

All unconditional startup downloads are removed. The explicit manual command uses
the same durable gate. Offer work inherits the caller's sourcing admission class,
rather than consuming the essential ingestion reserve. The modern Offer API remains
disabled because production access and semantic parity have not passed.

Rollout adopts a positively successful same-day legacy `--apply` job only when
there is exactly one verified application. The observed November 30 9:00–9:01 p.m.
job completed the strict full fetch and persistence, so another download is not
needed merely to initialize the gate. Ambiguous installations infer no success.

An unverified candidate cannot become a purchasing recommendation. Flipmine keeps
it pending; catalog leaves durable listing work unresolved and its parent Partial.
Provenance-only reuse cannot misclassify an unresolved evaluation as a duplicate.
A small presentation guard also hides older actionable Best Offer rows after a
failed/in-progress account refresh, with an explicit warning; Buy Now and operator
holds remain intact. State changes invalidate the existing sourcing read cache.
Offline identity captures remain pure and do not retrieve account history.

Inspected [Offer schema](https://developer.ebay.com/develop/api/spec/buy_offer.graphqls):
buyer history has activity-date, role and status filters and item-bucket cursor
pagination; no listing-ID filter was found. Default scope is recent 90-day
activity, BUYER creator and ACTIONABLE status, with ten item buckets per page.
For parity, request the needed statuses explicitly, distinguish auto-declines,
counters/pending/expired offers, and retain historical unknown evidence. A default
90-day range is not proof of a hard retention maximum. The schema exposes latest
offers/threads; it does not prove that all historical declined price evidence is
recoverable. Production denial prevents that acceptance test today.

## 8. Purchase-ingestion assessment and shadow design

The [Order schema](https://developer.ebay.com/develop/api/spec/buy_order.graphqls)
has order and line IDs, contract listing item/quantity, seller, monetary totals,
logistics, refunds and adjustments. `orders.buyerOrders` uses first-page date/sort
inputs and cursor pages; maximum page size is 200. Date modes include UPDATED and
CONFIRMED, with cancellation/confirmation state filters. ID queries are bounded to
100 IDs. Published schemas were inspected instead of unsupported introspection.

| Existing dependency | Modern contract candidate | Required acceptance evidence |
|---|---|---|
| OrderID / OrderLineItemID / ItemID / TransactionID | orderId, orderLineItemId, ContractListingItem.item | Establish exact legacy-to-modern correspondence; denied ID probes do not validate conversion |
| Purchase dates and modified-order rescans | confirmedAt, placedAt, createdAt, updatedAt | Reconcile business purchase date, timezone and late update boundaries |
| Quantity and seller | ContractListingItem.quantity, OrderLineItem.seller | Exact per-line quantities and seller identity; no cross-seller or cross-variation association |
| Landed cost, shipping, tax | order and line totals, currency-aware AmountSet / monetary execution | Decimal reconciliation to existing backend unit_cost, allocation/rounding and multi-line totals |
| Refunds and adjustments | refunds, paymentAdjustments | Partial/full refund amount, status, cancellation and adjustment timing |
| Status and tracking | typed order state, fulfillmentExecution, ShippingStep plan/execution | Actual carrier/tracking coverage, multiple shipments, no-tracking and delivered semantics |
| Receiving/inventory/manual associations | Existing MBOP primary and supplier keys | Preserve item IDs, splits, manual overrides, Received/Listed/Cancelled, shipment links and quantity ownership |

The presence of a schema field is not production parity. Do not request shipping
addresses or other unnecessary customer PII to assess these requirements.

After authorization: capture at most 20 retained real orders representing single/
multi-line, quantity >1, combined shipping/tax, refunds/cancellations, missing and
multiple tracking, manual splits and received/listed stock. Read their exact modern
IDs plus a tightly overlapping modified-date page; store a sanitized discrepancy
report outside purchase writers. Reconcile every required identity/cost/status
field. Then run the proposed adapter against a disposable database containing
retained relational fixtures: unchanged replay writes zero duplicates and cannot
change manual decisions or workflow-owned stock. Only a separately approved
writer cutover follows successful parity and duplicate-free acceptance. Until then,
the current Trading writer continues normally.

## 9. Returns and order-problem gaps

Known-ID detail can eventually use `orderReturn(returnId)`,
`orderInquiry(inquiryId)` and `contractCancellation(cancellationId)` after access
and field parity. MBOP already retains return and inquiry IDs. No cancellation
identifier was found for a safe production test.

The inspected buyer mapping does **not** replace MBOP's `return/search`,
`inquiry/search` or `casemanagement/search` discovery. Known-ID detail cannot
discover cases whose IDs are unknown. Order line returns/refunds/inquiries may
provide partial discovery, but coverage, historical windows, escalations and
timeliness remain unverified. Modern order-status changes are evidence, not an
invented full buyer case-search API. No subscriptions were created or legacy
functions disabled. The smallest approach is known-ID adapters plus a bounded
order-derived identifier shadow; unresolved discovery gaps require eBay guidance
or an explicitly designed operator workflow before retirement.

## 10. Interim and target quota policy

| Resource | Before | This release | Target after essential migrations |
|---|---|---|---|
| Browse, shared 5,000 | 500 operational; 1,000 additional fixed detail/discovery protection | Fixed 250 operational; fixed discovery 0; up to 4,750 sourcing calls in the shared pool | Same allocation unless measured demand supports another approved policy |
| Trading, shared 5,000 | 500 protected | Keep 500; keep Trading sourcing and essential readers | Zero operational reserve only after required migrations and acceptance |

At the November 30 9:28 p.m. snapshot: Browse provider 1,570 remaining versus
ledger 1,500; Trading provider 460 versus ledger 404. Observation age matters.
The differences are conservative local reservations/provider reporting delay,
not extra independent capacity. Reset is midnight Pacific, not UTC midnight.

Search admission now protects dynamic due detail backlog and at least the next
detail call. Per-query discovery checkpoints prevent paying for completed searches
again after a capacity pause. A paused discovery loop drains saved detail work;
it can visit other due ASINs rather than deadlocking behind its own headroom.
Unknown results remain durable when concurrent consumption prevents enrichment.
There is no fixed discovery pool and no guarantee that every search yields an
enrichable candidate before a daily reset.

Fair-share remains 50/50 only while a manually initiated import is active/paused;
otherwise unused class allocation is released. The live 45-row import makes that
condition relevant. A catalog class that already spent its share can be paused
while Flipmine still has capacity. Operational background admission is outside
sourcing class caps, while retaining the same nonessential reserve floor. It is
not essential priority or another quota pool. UI reports these separately rather than calling
the provider exhausted. Do not add class capacities as if they were separate quotas.
Revisit idle capacity with observed runnable-work/lease evidence, rather than
removing protection for the current import speculatively.

Essential metered buyer/order-problem demand was at most 51 calls/day in this
seven-day sample, before manual diagnostics and abnormal retry/catchup demand.
Offer refreshes now use sourcing admission and optional images remain background.
The three direct manual GetOrders diagnostics are unmetered. **Proposed interim
reserve: retain 500**, not 100, until those callers and abnormal demand are bounded
and essential modern ingestion passes. The observed mean is insufficient to make
100 or zero safe merely because some capacity is idle tonight.

## 11. Expected capacity improvement

- Browse detail-accessible headroom rises from 3,500 to at most 4,750 calls, a
  **1,250-call / 35.7%** increase relative to the old detail ceiling. The net change
  in the shared provider's operational reserve is 250 calls; removing the extra
  1,000 protection does not create another provider allowance. Workload, cache,
  headroom and concurrent import shares determine realized throughput.
- A typical 580-record history requires six Trading pages. Compared with 74/132
  observed daily calls, one successful daily refresh would remove roughly
  **68/126 calls**, or 92–95%. No otherwise actionable Best Offer means zero calls.
  These are workload-dependent estimates, not post-deployment measurements.
- Browse-first availability can shift the observed 45–58 daily Trading availability
  calls, plus some optional image calls, subject to cache and fallback needs.
  Moving a read between providers does not itself reduce total requests.
- Trading savings can remain inside the protected reserve until essential migrations
  allow a smaller floor. Do not promise every saved call as additional sourcing.

## 12. Actual consumption and baseline

The sanitized [baseline JSON](ebay_modern_api_baseline_2026-11-30.json) contains
provider/ledger observations, seven days of job totals and initial status. It is
not raw marketplace payload or a final live count.

Nov 30 sourcing: **3,500 Browse; 4,493 Trading**. Buyer ingestion: 17 Trading;
order problems: 12; offer history: 74. Nov 29: offer history 132, buyer ingestion 18,
order problems 15, availability 92 Browse +45 Trading. The largest provider
consumer is sourcing, while repeated offer startup is the largest avoidable
operational Trading consumer. Post-Order and direct manual diagnostics are not
fully represented in this ledger, and were not silently assigned zero use.

The later operation counters reconcile the sourcing totals: **1,574 Browse
searches +1,926 Browse details =3,500**, and **2,662 Trading GetItem +1,831
GetItemShipping =4,493**. Shipping is required contextual evidence, not an assumed
redundant call. After the successful 10 p.m. ingestion, buyer GetOrders was 18
for the day, order-problem GetOrders 15, and GetMyeBayBuying remained 74.

Assessment probes used only token/authorization metadata, one App Insights query,
seven bounded buyer GraphQL queries and three admission-protected listing attempts.
The first two made no listing HTTP call; the final attempt made one Browse call.
Automatic stale-quota observations used the normal Developer Analytics reader. Denied GraphQL
responses had no Retry-After. Final bounded post-deployment request totals are in
the release receipt; no broad sourcing run or historical replay is part of validation.

## 13. Regression and verification

Pre-release: 244 executed targeted Python tests passed, plus 34 deliberately
skipped database tests in that run. The existing 44 distinct PostgreSQL acceptance
cases passed; 12 new disposable cases cover daily/concurrent claims, UTC/Pacific
boundaries, lease fencing, atomic evidence, empty history, cache invalidation,
verified rollout seeding and shared reserve/headroom. Actual CLI subprocess tests
distinguish expected availability pauses from software failures. TypeScript checking
and quota/offer-history presentation tests passed. Later edits are rerun before release.

Availability pauses emit completed/remaining, provider reason and retry time, exit
successfully as expected capacity deferral, and are persisted as a skipped job with
Paused metadata. Their scheduler group is degraded/partial, not fully successful.
Genuine API or persistence errors still fail. System Health and Coverage Cycle
share provider observations, ledger balances, age, reserve, operation/class
availability and reset reporting. GraphQL quotas in this assessment are informational;
no unauthorized buyer operation is exposed as usable sourcing capacity.

## 14. Deployment and rollback

Build from the isolated clean checkout after committing and pushing. Reconcile the
entire shared Supabase migration ledger, verify project `froeucjkcepuhgwisped`,
run a capacity preflight and `db push --dry-run`, then apply the exact committed
non-destructive migration through the documented workflow. OAuth/IAM permissions
and credentials are unchanged. New table/RPC grants follow existing service-only MBOP RLS.

Use worker revision 193's verified configuration as the build base, updating only
the two purchase-ingestion schedules, catalog sourcing and saved-checkpoint recovery
target, plus appropriate web on-demand worker references. Preserve schedule commands,
timing and permissions. Leave unrelated schedules and dirty root checkout work alone.
No running task is stopped. Deploy web normally and verify stable ECS/ALB health and
the authenticated pages; local compile is not production verification.

Rollback should retain the additive schema and saved unresolved work. Prefer fixing
forward if an older worker cannot coordinate dynamic discovery headroom. If emergency
runtime rollback is required, restore the old Browse protection by an explicitly
reviewed non-destructive policy update before using old catalog discovery. Do not
delete migration history, offer evidence, candidate checkpoints or source rows.

## 15. Operator actions still required

1. Separately authorize the listed modern buyer **read** scopes after confirming
   keyset availability with eBay. Do not grant mutation scopes simply for convenience.
2. Obtain API-specific Sandbox support/keyset guidance where needed; current
   production metadata access is not proof of Sandbox or buyer entitlement.
3. Resolve unsupported buyer return/inquiry/case discovery with eBay early. Do not
   wait until the writer cutover or silently abandon cases without identifiers.
4. Consider an Application Growth Check for Browse capacity/bulk access as Trading
   retirement approaches. Deduplication, contextual caching, preliminary filtering,
   durable pauses and daily offer demand are supporting efficiency evidence. No
   application, new paid service or infrastructure was submitted/provisioned here.

## 16. Phased migration roadmap

| Target | Work and acceptance gate |
|---|---|
| December 2026 | Finish this operational routing release; verify daily offer demand and actual savings; obtain buyer scope/entitlement and Sandbox answers; inventory outstanding buyer case discovery gaps with eBay |
| January 2027 | Read-only Offer parity with retained declines/unknowns and full pagination; operation-aware GraphQL accounting and error handling; bounded Order shadow adapter and identity mapping |
| February 2027 | Reconcile retained real orders, shipping/tax/cost/status/refund/tracking fields and modified-date boundaries; disposable duplicate-free replay including manual splits/receiving/stock |
| March 2027 | Separately approved narrow Order writer pilot only after exact acceptance; dual-read discrepancy monitoring with one authoritative writer; preserve legacy fallback during the observation window |
| April 2027 | Known-case detail migration and validated discovery alternative/operator workflow; retire or route manual diagnostic callers; verify notification requirements and no unaccounted legacy dependencies |
| By May 31, 2027 | Complete accepted essential migrations and listing fallback replacement; remove Trading reserve only after essentials leave it; prove sourcing capacity/coverage with Browse/bulk or separately approved feed access; complete legacy removal and rollback rehearsal |
| June 2027 buffer | Monitor, reconcile late cases/orders, fix gaps and confirm no legacy calls remain before June 30; do not depend on an extension |

No purchase writer cutover, matching-policy change, platform-preference change,
profit/fee/demand/rank change, cache TTL change, schedule timing change, broad
reevaluation, new import, purchase, bid, offer or photo analysis is authorized by
this release.
