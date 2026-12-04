# Catalog quota efficiency investigation - December 3, 2026

Read-only investigation of the two December 3 catalog child runs under scheduler
task `bdb48fd22ceb447290a779118b35020c`. No application implementation, deployment,
provider listing lookup, production reevaluation, schedule or quota change occurred.
Sources were bounded production queries, existing source and retained text/structured
evidence, plus filtered CloudWatch chunk counters. No listing photographs were used.

## Findings

There are actionable opportunities beyond the misleading 270-ASIN comparison.
The largest are inconsistent early/final matching policy, redundant shipping
evidence acquisition and immediate repeat coverage passes. High-volume titles
also consume a disproportionate share of enrichment capacity.

| December 3 run, PST | Completed ASIN processing records | Browse searches | Browse details | Trading GetItem | Trading GetItemShipping | Total calls |
|---|---:|---:|---:|---:|---:|---:|
| 12:15-3:06 a.m. | 1,634 | 1,633 | 1,810 | 2,675 | 1,812 | 7,930 |
| 3:10-3:47 a.m. | 270 | 273 | 1,033 | 0 | 0 | 1,306 |
| Total | 1,904 across passes | 1,906 | 2,843 | 2,675 | 1,812 | 9,236 |

The two runs queued 1,940 seed records for **1,640 distinct ASINs**. A queued seed
is not necessarily completed; processing counts across passes are not unique
catalog coverage. The first pass attempted 1,640 seeds and recorded 1,634 completed.
The second queued 300 repeat ASINs, with 270 completed. Today's throughput is not
270 unique ASINs for the full daily quota.

### 1. Early screening does not use the final identity policy

`sourcing_catalog_recovery.run_chunk` loads `fetch_matching_context` and calls
`ebay_sourcing_search.candidate_decision`. That context contains match memory and
seller intelligence, but does not set the Phase 3 identity policy/scoped reviews.
`matching_diagnostics_for_candidate` therefore defaults to `legacy`.

Final scoring's `score_candidate_batches`, when `MBOP_SOURCING_PHASE3=1`, separately
sets `offline_identity_policy='phase3_shadow'` and loads scoped operator reviews.
Consequently a listing can survive initial enrichment viability checks, consume
a shipping request, and then be rejected using a different identity interpretation.

Offline reproduction using retained listing `165014201733` / ASIN `B003O6C0V4`:
legacy returned Review with no hard blocks; Phase 3 returned Blocked for
`EA Sports Active 2` versus `EA Sports Active 2: Personal Trainer`. Stored final
production diagnostics agree with the latter. This establishes stage inconsistency;
it does **not** establish the business correctness of this product-name rejection
or authorize a new alias/matching-policy change.

Across both runs, 750 opportunity records are currently rejected primarily for
game-name conflict. In the first run's retained Trading calculated-shipping
candidates, 255 rejected pairs / 248 distinct listings have that reason. They are
a useful validation cohort, not 248 proven avoidable requests: exact early evidence,
operator scope and whether shipping affected the decision must be checked.

Recommended correction: share the *existing* deployed identity context between
early filtering and final scoring, including scoped decisions/cutoff. Stop before
shipping only for an already established, shipping-independent hard exclusion.
Preserve Review/unknown evidence, operator overrides, all contents/condition rules
and the complete purchasing pipeline. Validate final-outcome parity offline first.

### 2. Search shipping evidence is discarded before Trading quotes

`ListingRouter._get` receives the search summary but normalizes a fresh GetItem
response independently. For Calculated shipping, the normalized payload has no
shipping option, so GetItemShipping is called even if the fresh search summary
already supplied usable shipping evidence for the same item and buyer context.

Of 547 retained first-run Trading Calculated candidate pairs, **176 pairs / 170
distinct listings** have both a search shipping cost of zero and a subsequent
normalized quote of zero. All 176 search options have type FIXED. Representative
retained item IDs: 298103025537, 317552394752, 373140811872. Search calls already pass
the configured US destination ZIP in X-EBAY-C-ENDUSERCTX. Search response options
do not themselves echo the ZIP in these captures; request provenance needs to be
retained explicitly before safe reuse, rather than inferring context from price.

Recommended correction: reuse a fresh shipping observation only with established
same item/variation, marketplace, destination, quantity, currency, price/condition
and applicability scope; contradictory or unknown evidence must trigger normal
quote/fallback behavior. Do not replace calculated shipping with zero by default.
The 170-listing cohort identifies potential savings, not a guaranteed call reduction.

GetItemShipping consumed **1,812 calls**, 40.4% of catalog Trading usage. Many are
necessary: eBay documents it as destination-specific calculated-shipping retrieval.
It should remain for genuinely missing quotes. Official references:
[GetItemShipping](https://developer.ebay.com/DevZone/XML/Docs/Reference/ebay/GetItemShipping.html),
[Buy requirements and destination context](https://developer.ebay.com/api-docs/buy/static/buy-requirements.html).

### 3. Immediate repeat passes consume capacity on recently checked ASINs

`run_daily_catalog_sourcing` prevents revisits within one child run. The outer
`run_daily_sourcing_discovery` starts another child when quota remains, but its
new child begins with empty searched/attempted sets. The new cycle can therefore
repeat ASINs just processed earlier in the same scheduled job.

Saved work for the two runs contains 5,416 cycle/listing pairs, 4,369 distinct
ASIN/listing pairs and 4,214 distinct listing IDs: **1,047 extra cycle pairs**,
versus **155 extra cross-ASIN pairs**. These are work records, not an exact count
of duplicate HTTP submissions; resolved checkpoints clear their summary payloads.

The second pass consumed **1,306 Browse calls**, 27.5% of catalog Browse usage and
14.1% of total catalog calls. Deferring that immediate repeat pass would have saved
those calls on this day, but also delayed detection of genuinely changed/new
listings. It does not prove every second-pass call was unnecessary.

Recommendation: carry visit scope across child passes of the same orchestration,
or use an explicit revisit cadence after unique-ASIN coverage and unresolved work.
Never discard listing continuations or silently mark a deferred ASIN fully searched.
The original request to spend remaining quota explains the current repeated-pass
behavior. Broader unique coverage is bounded by today's eligible catalog size;
repeated cycle counts should not be presented as additional distinct coverage.

### 4. A small number of titles dominate consumption

The first pass has complete per-seed counters in retained CloudWatch chunks:
median 1 call, 90th percentile 12, maximum 111. 830/1,640 seeds used at most one
call. The most expensive 100 seeds (6.1%) consumed **3,117 calls / 39.3%** of usage.

| Actual ASIN/title | Search | Browse detail | GetItem | GetItemShipping | Total |
|---|---:|---:|---:|---:|---:|
| B003O6C0V4 - EA Sports Active 2 | 1 | 5 | 64 | 41 | 111 |
| B0050SYYEK - Dance Central 2, Xbox 360 | 1 | 3 | 49 | 35 | 88 |
| B072QF7G4M - Just Dance 2018, Xbox One | 1 | 4 | 47 | 30 | 82 |
| B000ZKBJYG - Lego Batman, Wii | 1 | 0 | 43 | 33 | 77 |
| B000UQSRMC - Bejeweled, PC | 1 | 7 | 49 | 20 | 77 |

One search returns up to 200 listings. Each survivor can require identity detail
plus a shipping quote; some also need Browse fallback. This is fan-out rather
than repeated search-query variants. A durable round-based enrichment budget per
ASIN could improve breadth before processing the remainder. It must preserve all
saved listings and explicitly represent incomplete ASIN coverage. It must not
truncate results and call them completed or weaken purchasing evidence.

### 5. Existing optimizations work; telemetry has a gap

- Of 56,769 returned search-result rows, 51,417 (90.6%) were excluded by existing
  summary matching/economic checks before detail lookup. Removing validation or
  broadly tightening exclusions is not supported by these findings.
- Recorded HTTP retries were zero in both runs. Capacity-fallback events are
  failed admission checks, not thousands of additional eBay calls.
- Only 49 duplicate-detail/cache savings were recorded. Cross-ASIN sharing exists,
  but repeated cycles are the larger observed overlap. Cache TTL is capped at
  900 seconds; a several-hour repeat pass cannot reuse expired commercial evidence.
  Do not extend TTL or treat stale purchase evidence as current to save quota.
- The durable recovery path does not call `update_detail_outcome_metrics` or
  `append_detail_record`, although the older search path does. As a result,
  reason/outcome counters are zero/empty despite thousands of detail calls.
  Per-ASIN Browse calls persist in cycle items, while Trading per-ASIN counters
  are primarily in chunk logs. Wire bounded reason/provider/outcome counters into
  the active path before claiming comprehensive avoidable-call percentages.
- One second-pass chunk (offset148, 201 calls) was absent from the filtered chunk
  log results. The persisted parent summary includes it and reconciles to the
  authoritative daily operation totals. Second-pass per-seed log statistics are
  incomplete; first-pass statistics above reconcile exactly.

## Recommended implementation order

1. Add bounded active-path call-reason/outcome instrumentation and align the early
   identity context with final deployed scoring. Shadow-test unchanged final
   dispositions, scoped decisions and review behavior before rollout.
2. Add provenance-aware reuse of fresh search shipping evidence; regress free,
   fixed/calculated, conflicting costs, ZIP/country/quantity, variation, exclusions,
   currency, unknown shipping and freshness cases. Keep quote fallback mandatory
   where evidence is insufficient.
3. Address same-orchestration repeat coverage using explicit continuation/revisit
   semantics; measure unique-ASIN coverage, not just cumulative cycle counts.
4. Consider durable round-based listing enrichment for high-volume ASINs after
   measuring the earlier changes. Avoid a blanket result cap that loses candidates.

The shipping cohorts and repeat-pass observations overlap; their estimates must
not be added into a promised savings figure. The strongest measured opportunity
is the 1,306-call repeat pass. Shipping and early-policy consistency require an
offline parity run to establish exact savings. No paid service, reserve change,
longer TTL, lower validation threshold, dependency or new infrastructure is needed
for these proposals. No production outcomes or manual decisions were changed.
