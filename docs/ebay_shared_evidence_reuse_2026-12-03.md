# Shared eBay evidence reuse - December 3, 2026

Implemented at the operator's request. The separate release receipt records
commit, push and deployment status. This document describes the implementation
and pre-deployment verification.
Preserves the pending price-boundary patch and earlier investigation documents.
No migration, production database mutation, marketplace listing request, source
import/replay, deployment, quota allocation, cache TTL or schedule change occurred.

## What is saved and reused

MBOP already has `ebay_listing_detail_cache`, keyed by application, marketplace,
exact eBay item/variation ID and buyer context (destination and quantity). ASIN
and source are deliberately absent from that observation key. Catalog and
Flipmine therefore share evidence but evaluate each proposed ASIN separately.
Candidate rows, evaluations and listing snapshots provide longer-lived audit
history; history does not certify that a listing is currently purchasable.

MBOP does **not** fetch/store full details for every listing returned by search.
Most search results are rejected using their summaries before detail retrieval.
This patch does not create a full marketplace index or persist every discarded
search result. It improves reuse of successful detail observations already paid
for, including early exclusions, terminal listings, incomplete provider evidence
and completed GetItem data preceding a shipping-capacity pause. Invalid/mismatched
listing identities are never cached as the requested listing.

The existing maximum reuse window remains **900 seconds (15 minutes)**. Cache
reads and reuse by another worker do not restart the observation's age. Missing,
expired, future-dated, differently scoped or contradicted evidence requires
normal refresh. Equivalent decimal price formatting does not force a refresh;
changed price/bid, condition, seller, buying options, quantity/availability,
shipping cost or end date can invalidate the observation.

Price-only refresh is not sufficient to certify New condition and exact contents:
seller disclosures, variants, quantity/status and shipping can change too. A
smaller response also still costs a provider call. This patch does not extend old
identity evidence indefinitely or merge old descriptions into a fresh price and
call the result newly verified. eBay's agreement separately limits displayed
listing age to six hours; MBOP retains its stricter existing operational window:
[API License Agreement](https://developer.ebay.com/join/api-license-agreement).

## Corrections

1. **Cache observations independently of outcome.** Previously normal successful
   completion was persisted, but several early exits retained evidence only in
   process memory. A different worker could pay for the same GetItem again.
   Those observations now use the same persisted cache. No ASIN-specific rejected
   verdict is shared: a listing rejected for ASIN A can still require shipping
   and full normal evaluation for ASIN B.
2. **Preserve original freshness.** Both memory and database reuse honor the
   original fetched-at time. Completing a quote using cached details does not
   renew the details. A reused older search quote bounds the combined evidence's
   age as well. Invalid timestamps fail closed to normal refresh.
3. **Reuse request-scoped search shipping.** Search responses now carry their
   actual fetch time, marketplace, destination and default quantity. Fresh,
   explicit fixed USD shipping can supplement a matching Trading observation,
   avoiding GetItemShipping. Item/variation, title, condition, price, seller,
   buying options, destination/quantity and applicability must agree. Unknown
   prices, currency conflicts, restrictions, pickup, import charges, stale quotes
   and ambiguous variations retain normal quote/fallback behavior. No unknown
   shipping is converted to free shipping.
4. **Try reuse before quota admission.** In the shared-router Flipmine path,
   a tab-level API preflight no longer prevents cached evidence or provenance-only
   exact-pair reuse when provider capacity is protected. Real provider requests
   still require atomic shared admission. Saved API retry waits remain respected.
   A missing/stale observation still pauses normally; this does not bypass quotas.
5. **Use final identity policy before paying for shipping.** A shared helper loads
   the same deployed identity policy, scoped operator reviews and cutoff for the
   detail viability callback and final scoring. Existing search-summary screening
   remains unchanged. Required identity fields must be complete before applying
   the callback; an incomplete Trading response goes through normal fallback,
   rather than becoming a new early exclusion. This changes the stage at which an
   existing exclusion is detected, not the identity policy or alias allowlist.
6. **Populate active-path efficiency telemetry.** Durable catalog recovery now
   records bounded detail reasons, fields populated, changed decisions and final
   candidate disposition using the existing counter/record helpers and limits.

The catalog continuation/revisit scheduler is unchanged. The earlier 1,306-call
repeat-pass finding is not claimed as fixed by this narrower shared-evidence patch.
No production savings total is claimed before deployment and observation.

## Verification

**200 offline Python tests passed** across evidence/router, search, durable
catalog recovery, Flipmine import/context, catalog retry, Phase 3, scoped operator
reviews, matching feedback, refresh, seal/shrink-wrap and exact-package suites.
Negative-path logs for mocked exhausted quota, Viewer denial and database retry
are expected fixtures; they are not production failures.

**24 disposable PostgreSQL acceptance tests passed** for shared cache, atomic
quota and Flipmine persistence/provenance/idempotency. Following the final timestamp
validation change, all **three cache PostgreSQL tests were rerun and passed**;
these are included in the 24, not additional unique tests. Containers publish no
ports, use isolated test credentials, and are stopped by test cleanup.

New cases prove:

- Catalog retrieval followed by Flipmine retrieval uses one persisted observation,
  with zero further listing calls even when quota is protected.
- A real Flipmine tab can reach its cached row without a quota preflight blocking it.
- Rejected/partial evidence is shared independently of the ASIN's evaluation;
  a different ASIN still obtains missing shipping when needed.
- A shipping pause retains the completed GetItem observation for another worker.
- Resaving a cache hit does not extend database expiration; expired/future/over-TTL
  observations refresh. Destination contexts remain separate and replay creates
  no duplicate cache rows.
- A legacy worker advancing a cache-row timestamp cannot rejuvenate its older
  embedded observation. Browse fallback bypasses transport-cache reuse after the
  router rejects cached evidence, so it cannot consume its own partial Trading
  observation or ignore a newer contradictory search result.
- Fresh search shipping avoids a second quote; mismatched/stale/unknown shipping
  evidence does not. Incomplete identity evidence falls back before exclusion.
- A retained EA Sports Active 2 fixture reproduces the old legacy/Phase 3 staging
  difference. This is a pipeline-parity control, not a conclusion that its current
  identity rejection is business-correct or an approved product-title alias change.

Commands:

```powershell
$env:CLOUD_DEPLOYMENT='false'
$env:MBOP_EBAY_QUOTA_GUARD='false'
$env:MBOP_SOURCING_PHASE3='0'
$env:PYTHONPATH='integrations;tests'
.venv\Scripts\python.exe -m unittest test_ebay_evidence_reuse test_ebay_listing_evidence test_ebay_sourcing_search test_catalog_listing_recovery test_flipmine_import test_flipmine_context test_daily_catalog_sourcing_retry test_sourcing_phase3 test_sourcing_review_v3 test_matching_feedback test_sourcing_phase3_refresh test_sourcing_wrap_condition test_exact_asin_packages -q
$env:MBOP_POSTGRES_TESTS='1'
.venv\Scripts\python.exe -m unittest test_ebay_evidence_cache_postgres.CachePersistenceTests test_ebay_shared_quota_postgres.SharedQuotaTests test_flipmine_postgres.FlipmineTransactions -q
```

Changed implementation: `ebay_browse_budget.py`, `ebay_listing_evidence.py`,
`ebay_sourcing_search.py`, `sourcing_catalog_recovery.py`, `import_flipmine.py`,
`score_sourcing_opportunities.py`. New reuse tests, disposable-DB tests and a bounded
retained text/structured fixture accompany the existing price-search regressions.

## Release checks

No production verification is claimed by these offline tests. The price-search
patch's separate live mixed-auction/BIN gate is documented in its
[receipt](sourcing_search_price_boundary_2026-12-03.md).
That comparison passed using four explicitly approved and accounted
calls from the operational reserve. The price filter now defaults on, with an
explicit off switch for rollback. The comparison also resolved the invalid
single-country filter syntax. See the separate release receipt for deployment.
After an authorized deployment, inspect cache-hit/search-shipping-reused events,
actual provider operation counters and unchanged final purchasing safeguards in a
normal catalog/Flipmine cycle. Do not manufacture an import, historical replay or
purchase solely to measure savings. Shared cache does not provide an atomic
single-flight lock for two simultaneous first-time misses; both can still fetch
before either persists its response. No new locking infrastructure was introduced.
