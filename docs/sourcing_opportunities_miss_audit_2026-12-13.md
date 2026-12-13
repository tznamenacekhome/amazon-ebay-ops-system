# Opportunities miss audit — December 13, 2026

## Conclusion and scope

Valid sourcing opportunities are being lost. This is supported by current
provider responses and offline replays, not just low dashboard counts. The
largest confirmed defect in the supplied examples is cross-listing condition
memory: an issue with one physical copy blocks other listings sharing a cleaned
title. Discovery query construction, unconditional used-condition phrases,
permanent duplicate dismissals and narrow Closest Excluded visibility compound it.

This was a read-only operational review. No eligibility thresholds, histories,
provider quotas, schedules, application code or deployments were changed.
Normal quota observation/reservation telemetry was written for the diagnostic
calls the operator explicitly authorized. Eight Browse reads were charged to
`essential:opportunity_audit_2026_12_13.py`: three item reads and five searches.
No provider retries, broad sync or candidate reprocessing was run.

Supabase project `froeucjkcepuhgwisped` reported ACTIVE_HEALTHY; bounded reads
succeeded. Raw snapshots were not scanned. The production catalog schedule is
enabled at 00:10 America/Los_Angeles, running `python run_all_syncs.py --group
sourcing-catalog` on `mbop-scheduler-task:199`, image tag
`scheduler-f4e96aa47a7c`, digest
`sha256:9b740e1e23a49b661c17a1b92250c9522b9e31b0e9f155340a41fac390cd1a32`.
It sets MBOP_SOURCING_PHASE3=1 and MBOP_EBAY_TRADING_ENRICHMENT=true. Reviewed
discovery, matching, scoring, recovery and duplicate-cleanup sources have no
differences between that image's source commit and current HEAD. Unrelated
local profitability/VIP Outlet work was left untouched.

Database observations are retained in the companion JSON. Captured eBay payloads
and replay fixtures are local under `tmp/opportunity-audit-20261213/`.

## Supplied listings

All three direct Browse responses were HTTP 200, category 139973, Brand New,
US-located, and IN_STOCK with one remaining unit. Shipping was quoted to the
configured destination. These are current observations, not proof of what eBay
returned on every earlier search.

| Listing / ASIN | Current economics under existing rules | Confirmed failure |
| --- | --- | --- |
| [840217712935](https://www.ebay.com/itm/840217712935) / B0051TLAZ4 | $9.99 + $5 shipping; $8.43 estimated profit, 56.2% ROI | Blocked by unrelated condition memory and by the phrase “great shape” describing the sealed box/wrap. It was created Dec 13 at 7:37 AM Pacific, after the daily job, so it is not evidence of an earlier discovery miss today. |
| [257741464924](https://www.ebay.com/itm/257741464924) / B0051TLAZ4 | $12 + $5.95 shipping; at ask, $5.47 profit and 30.5% ROI. Best Offer ceiling $10.78 item price, 89.8% of ask. | Returned by production search but summary is blocked by another listing's condition memory. With empty historical context the same payload is a Probable Match and passes preliminary economics. |
| [128213347323](https://www.ebay.com/itm/128213347323) / B004JSDQPU | $50 + $7.81 shipping; at ask, $13.78 profit and 23.8% ROI. Best Offer ceiling $43.33 item price, 86.7% of ask. | Production query returns zero; removing only “bundle” finds this listing. Phase 3 also reports core-product conflicts involving “bundle” and rating text “M 17.” Seller describes seal/case wear and a tear, so physical condition and packaged contents need review before purchase. |

The Harry Potter reference is $35.15 (Keepa 90-day average, below the $36.99
recent sale and $42.49 current price). Conservative fees are $11.73 and the
landed-cost cap is $16.73. Gears uses $96.91, below the $105.99 recent sale,
fees $25.32 and a $51.14 cap. These values preserve the current $5 profit / 40%
ROI / minimum 60%-of-ask offer rules. The latter two examples are offer
candidates, not confirmed buy-at-asking-price opportunities.

## 1. Condition feedback leaks across distinct physical listings

`score_sourcing_opportunities.title_memory_examples` (line 1096) matches examples
by ASIN, cleaned title tokens and compatible platform when no exact-pair memory
exists. At line 997, both `non_match` and `condition_problem` become hard negative
memory. A single such example wins even when positive examples also exist.

For both supplied Harry Potter listings the replay selects a condition_problem
from different listing **267556335334**, titled LEGO Harry Potter: Years 5-7
(Sony PlayStation 3, 2011). It applies this alongside eight positive examples,
returns `Blocked: historical condition_problem (condition_problem)`, and rejects
the listing at the summary stage. No per-listing candidate or work checkpoint
is saved for that summary rejection. This reproduces with the configured Phase
3 policy and bounded live historical context.

There are 504 condition_problem examples across 294 ASINs. That is potential
exposure, not 294 demonstrated false exclusions. Condition of an individual
copy must not become a product-wide identity prohibition. Preserve exact-pair
condition decisions; separately define which proven product identity facts may
generalize across listings. Do not delete the operator's original feedback.

## 2. Search construction can require Amazon metadata absent from eBay titles

Gears is eligible and high priority: recent sale December 9 Pacific, inventory
zero, latest cycle queue position 31. Its stored query is:

`gears of war triple pack bundle (Xbox 360,X360,XB360,Xbox360)`

That exact query returned zero results. A second control removed **only**
`bundle`, preserving the platform expression, New/category/country/buying-option
filters, price sorting, result limit 200 and $85.24 price ceiling. It returned
listing 128213347323. A separate plain Xbox 360 query found the same item.

Harry Potter's existing production query returned 27 results, including both
provided listings. A shorter query returned 19 and omitted the second supplied
listing, demonstrating that indiscriminately shortening every query is not a
safe universal improvement. There was no 200-result truncation in these cases.

Use a bounded metadata-aware fallback/alias query policy. Preserve platform and
edition identity checks after discovery. Phase 3 also needs a focused review of
Amazon parenthetical packaging metadata and ESRB-rating suffixes; the Gears
example currently becomes a hard core-product mismatch despite matching
structured platform/Game Name. Do not automatically approve its damaged seal.

## 3. Generic condition phrases create hard false exclusions

`sourcing_match_rules.USED_CONDITION_SIGNALS` contains `great shape` (line 332).
`used_condition_hits` (line 1283) searches title/description text without limiting
that phrase to an assertion that the game is used. The first Harry Potter seller
explicitly describes new sealed packaging, yet this phrase produces
`not new condition signal: great shape`. Removing the unrelated memory alone
would therefore still leave this otherwise profitable listing blocked.

Fix subject/context handling, with regressions preserving real opened, used,
resealed, damaged-wrap and case-damage disclosures. Do not make “Brand New”
override contradictory seller evidence.

## 4. Duplicate suppression is persisted as a lasting dismissal

`cleanup_sourcing_duplicate_asin_opportunities.apply_duplicates` (line 120)
keeps one open/unreviewed row per ASIN, sets the alternatives to dismissed and
inserts actions with `duplicate_open_asin_opportunity` plus the keeper ID.
`apply_historical_status` (scorer line 762) reuses a dismissed status with no
duplicate-specific reactivation condition. Thus temporary queue compaction can
become lasting rejection of that exact ASIN/listing pair on subsequent scoring.

In the latest pass, **121** dismissed rows have an exact-pair duplicate-cleanup
action and candidates marked active. **10** meet stored $5/40% thresholds at
asking price. **34** have no open sibling for their ASIN; **one** of those also
meets the at-ask thresholds. These are stored evaluation results, not fresh
commercial verification of 121 listings. Other holds, purchases and later
operator actions may justify suppressing individual alternatives.

Distinguish automatic alternatives from user dismissals, retain their linkage,
and reevaluate promotion when the keeper is unavailable or no longer actionable.
Respect purchased/inventory/price holds. Do not bulk-reset all dismissed rows.

## 5. Closest Excluded is a narrow queue, not a rejection audit

The route removes profitability-only reasons at line 466. Before history and
presentation gates it also requires stored diagnostics and removes actioned
statuses and obvious low-value exclusions. `fetchPriorCycleListingKeys` (line
1193) suppresses an ASIN/listing pair seen in an earlier cycle even if the earlier
row was never presented or reviewed. Further gates remove presented/actioned
pairs. Deferred evidence work and summaries dropped before candidate persistence
never enter this queue.

All **21 rejected rows** in the latest pass had the same pair in an earlier
cycle. That prior-pair rule alone is sufficient to remove every one of them.
Zero Closest Excluded therefore does not imply zero rejected or missed listings.
Prefer a separate explanation/funnel view with counts at each gate and an
explicit previously-seen/unreviewed mode; avoid silently changing queue meaning.

## Jobs, throughput and reporting

Batch receipts, not `sourcing_runs.opportunity_count`, describe presented work:

| Pacific day | Catalog batch candidates scored | Batch qualifying rows |
| --- | ---: | ---: |
| Dec 6 | 729 | 24 |
| Dec 7 | 718 | 18 |
| Dec 8 | 671 | 19 |
| Dec 9 | 196 | 6 |
| Dec 10 | 655 | 27 |
| Dec 11 | 653 | 17 |
| Dec 12 | 649 | 7 |
| Dec 13 | 640 | 10 |

These are summed batch counts, not distinct ASINs, listings or currently visible
rows. Catalog often makes two passes; the later pass repeats recently checked
priority ASINs. Dec 9 failed before a child summary at offset 846. Other recent
catalog runs were partial with evidence deferrals and protected-capacity pauses;
the outer scheduler job can still be `ok` when a controlled pause retains work.

Dec 13's first pass recorded 15,379 returned summaries, 6,702 matching-prefilter
rejects, 4,137 economic-prefilter rejects, 1,692 search calls and 1,194 Browse
details. The second recorded 5,120 returned, 2,168 matching rejects, 1,398 economic
rejects, 337 searches and 1,527 Browse details. These are response-row counts, not
unique listings. The latest run retained 30 unresolved listing checkpoints,
including eight review and 13 deferred, with nine due.

The shared ledger records **4,750 Browse + 4,494 Trading** attempts for
`ebay_sourcing_search.py` on Dec 13, plus six Trading attempts by the scorer.
The two run receipts total 4,750 API calls: that field is Browse-only here and
should not be interpreted as all eBay requests. Browse reached its 250-call
operational reserve. Trading had 492 remaining in the pre-audit snapshot against
the configured 500 reserve; routine essential jobs consume that reserve normally.
No quota increase or guard bypass is needed to establish the misses above.

Per-cycle `qualifying_opportunity_count` increments from all persisted opportunity
rows (`run_daily_catalog_sourcing.py:611`), including rejected/dismissed/held rows.
For example cycle 208 reports 185 qualifying opportunities, while its batch
qualified only three. Likewise `hard_blocked_count=0` in batch receipts does not
mean the matcher blocked nothing: many blocks happened before persistence.
Resolved listing work often records only `classification=evaluated`, losing the
actual blocking reason. These telemetry gaps obscure false-negative analysis.

## Recommended implementation order

1. Scope condition/availability memory to the exact listing/pair; add the two
   Harry Potter fixtures plus controls proving genuine identity memory remains.
2. Fix context-sensitive condition phrases; retain true used/damage controls.
3. Correct discovery metadata handling and Phase 3 bundle/rating parsing with
   bounded fallback searches, not unrestricted queries or weaker platform rules.
4. Make duplicate compaction reversible when safe, preserving operator actions.
5. Add funnel counts and explicit history visibility; correct “qualifying” and
   provider-call metrics and retain bounded exclusion reasons before persistence.
6. Replay bounded affected cases offline first, then perform a bounded, fresh,
   operator-reviewed recovery. Do not clear feedback or broadly rescore history.

No purchasing authorization or final physical-condition verification follows from
this audit. No fixes have been deployed or applied to operational decisions.
