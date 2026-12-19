# Sourcing opportunity audit - December 18, 2026

Read-only production investigation following the seven-opportunity recovery.
Dates and times below are Pacific. Findings reflect the December 18 evening
snapshot; operator actions and scheduled integrations continue independently.

## Conclusion

There are confirmed reliability and identity-normalization defects that reduce
coverage and can reject matching games. The largest immediate blocker is a daily
catalog worker crash, leaving 1,240 ASINs unfinished in the active cycle despite
substantial remaining Browse capacity. The current empty Buy List is separately
explained by recorded operator decisions and existing filters; the seven rows
recovered earlier were subsequently reviewed.

No production data, application source, thresholds, histories, schedules or quota
policy were changed in this audit. No eBay, Amazon or Keepa provider API calls
were made. Local probes use mocks or existing stored data. The diagnostic server
handler execution is not authenticated AWS-hosted browser verification.

## 1. Confirmed catalog crash prevents most of the cycle from being searched

Latest daily run: `fb066ac7-3202-4679-a949-326e8fe91f04`, December 18,
12:14-12:32 AM, status failed / `ebay_child_failed`.

| Observation | Value |
| --- | --- |
| Active cycle | 218 / `38b944f1-349f-4b93-ae08-470930604cbd` |
| Latest run's completed ASIN searches | 144 |
| Whole active cycle searched / eligible | 464 / 1,704 |
| Remaining ASINs | 1,240: 1,186 pending, 50 retryable failed, four paused |
| Browse capacity at end of failed run | 4,370 of 5,000 calls remaining |
| Latest run persisted candidates / opportunities | 57 / 57 |
| Candidates without any opportunity | None in the bounded latest-run query |

CloudWatch stream `scheduled/mbop-scheduler/07ffe9caf56342bb8775fa01472daf96`
records the child traceback at December 18 00:32:03 Pacific:

```text
ebay_sourcing_search.py -> sourcing_catalog_recovery.py, line 294, run_chunk
KeyError: 'message'
```

The summary builder directly reads `diagnostics[-1]['message']`. Valid persisted
diagnostics are not guaranteed to contain that key. In particular, nine current
catalog listing checkpoints across four ASINs still carry the retired
`offer_history_pending` classification, with reason/status/seed/retry fields but
no message. An offline invocation of the actual `run_chunk` path with one such
saved future-dated checkpoint reproduces the identical KeyError. Discovery and
candidate persistence before the exception do not make the child summary succeed.

The earlier release repaired Flipmine's old waits and re-evaluated nine exact
opportunity decisions; it did not reconcile these separate catalog listing-work
checkpoints. Catalog recovery must retire obsolete history-only waits while
preserving independent evidence waits and explicit operator/lifecycle decisions.
The advisory policy must not leave a permanently pending catalog checkpoint just
because a protected historical opportunity retains an old diagnostic.

Recommended correction: make the diagnostic summary tolerant of missing/null
messages, cover the real CLI/checkpoint path, and reconcile old catalog waits
through their owning workflow. Resume the existing cycle after that correction;
do not reset the queue, delete history or mark unfinished ASINs complete.

## 2. Confirmed false identity conflicts from platform and packaging wording

The active cycle retains 1,102 resolved listing-work records across 238 ASINs
whose hard blocks include `Supported values differ`. That is exposure to a
generic conflict class, not a count of valid missed opportunities. Many are
correct rejections, including a different Castlevania sequel.

Balanced stored examples identify avoidable parser contamination:

| ASIN / listing | Stored identity conflict |
| --- | --- |
| B0009WPZPY / 128000850824 | Amazon core contains `mortal kombat unchained sony psp sony psp`; eBay core is `mortal kombat unchained` |
| B00005BZC7 / 920263303590 | `shrek 2` versus `shrek 2 black label` |
| B0002J9UBY / 198391486410 | `midnight club 3 dub` versus `midnight club 3 dub edition e10` |

Controlled offline replays reproduce non-match verdicts for matching PSP games
whose title suffixes repeat or vary Sony/PSP wording, for Shrek 2 with Black Label
wording, and for the Midnight Club edition/rating wording. The current
`PHASE3_PLATFORM` expression does not remove PSP metadata from the game core.
The active cycle contains nine ASIN titles with PSP wording. A Vita control
matches, and a wrong-sequel Castlevania control remains a non-match.

Recommended correction: assign corroborated platform, packaging/label and rating
spans to their appropriate fields instead of core game identity. Keep platform,
sequel, edition, package contents, region and physical-condition requirements.
Black Label must still participate in the existing packaging/edition policy;
do not generally erase meaningful words such as Complete or Edition.

Resolved listing-work rows intentionally discard raw summary payloads. These
examples' old detail-cache observations were absent during the audit. Therefore
the controlled replays prove parser defects, while fresh destination-specific
price/shipping/condition/availability evidence is still required before treating
any actual excluded listing as currently purchasable.

## 3. Administrative wholesale cleanup is inherited as a listing rejection

Four current-cycle Puyo Puyo Tetris / B06W564MKT candidates have active stored
listing status and Best Offer economics, but opportunity status dismissed:

| Opportunity ID | eBay listing |
| --- | --- |
| `76b06b89-95cd-4958-af16-618668109f8e` | 187413276307 |
| `bc8344aa-47f3-4cdb-a40e-fcada3fe64ff` | 398155217565 |
| `22f34ad7-df28-4eac-af4d-c8d84e933e60` | 404222775842 |
| `a1939e99-d43c-443f-ba1e-7eb11c52b7fe` | 168757493636 |

Their retained exact-pair actions are automated October 6 cleanup records:
`cleanup_source=cleanup_wholesale_title_only_sourcing`,
`dismiss_reason=wholesale_title_only_seed_removed`. The new seed is independently
`2_purchased_not_sent`, has the same verified catalog ASIN, and reports four owned
units. Removing an unsafe historical wholesale seed is being carried forward as
a lasting rejection of a newly evaluated owned/purchased catalog product.

`fetch_historical_status_by_key` excludes proven duplicate-compaction actions,
but includes this separate administrative cleanup as dismissed history.
`apply_historical_status` preserves that status. A read-only guarded capture of
all four returns `active_hold`; no protection was bypassed and no row was reopened.

Recommended correction: distinguish this exact, proven administrative action from
operator rejection when fresh independent catalog/owned provenance is present.
Preserve original actions and all subsequent explicit decisions. This finding
identifies four candidate listings for one ASIN, not four new products or proof
that more units are needed. Fresh evidence and normal stock/economics review remain
necessary before any guarded recovery.

## 4. Additional discovery and catalog coverage risks

Two code-level coverage gaps deserve scoped regression tests and validation:

- Compact platform annotations survive query cleaning. The actual query builder
  turns `Shrek 2 - PlayStation 2 [PlayStation2]` into
  `shrek 2 playstation2 (PlayStation 2,PS2)`. The extra required `playstation2`
  token is unnecessary. Stored discovery uses that same query. No live control
  search was performed, so its exact missed-result count is unknown.
- `build_full_listing_seeds` admits only FBA seller listings. MF-only owned ASINs
  depend on another seed path. The Keepa fallback also excludes every ASIN ever
  present in wholesale candidate research, even where an independently owned MF
  listing now exists. There are 56 MF-only ASINs, 55 above the seller listing-price
  floor, and eight above that floor absent from the active cycle. Two of those
  eight are non-game products; other legitimate price/platform checks also apply.

Current missing MF examples include Ice Age: Scrat's Nutty Adventure / B07TTHZRKX,
Sifu: Vengeance Edition / B0BHLFLRM6 and Story of Seasons: A Wonderful Life /
B0BQJZ8WCB. They have current MF listings, no stored ASIN block or velocity hold,
recent Keepa prices above the minimum, and wholesale research membership. Fresh
Keepa observations can postdate the last queue refresh, and fresh New eligibility
evidence was absent for the bounded checked set, so this is not a claim that all
were wrongly omitted by the earlier run. Audit owned MF admission separately from
the necessary ban on treating unselected wholesale research as ownership.

Mighty No. 9 and the sampled Assassin's Creed collection have Keepa 90-day prices
below the $20.99 floor despite higher seller listing prices; their absence is not
evidence of a defect. Aliens' platform mapping also needs independent validation.

## 5. Current display filters and the seven recovered opportunities

The real server GET handler was instrumented only in an ignored local diagnostic
loader. The underlying filters and production data were unchanged. At 10:20 PM:

| Filter stage | Rows remaining |
| --- | --- |
| Stored Open rows fetched | 86 |
| ASIN block filter | 85 |
| Recorded declined-offer filter | 85 |
| Exact-listing decisions / condition relistings | 74 |
| Active sales-velocity holds | 5 |
| Platform policy | 1 |
| Presentation diagnostics | 1 |
| Availability / source scope | 0 |

The platform exclusions are original PlayStation/Dreamcast listings or unresolved
platforms. The remaining row is removed by the ordinary availability/source gate.
Offer-history freshness removes no rows. The fetched count is well below the
request's internal cap; there is no demonstrated Buy List query-limit truncation.

The seven earlier recovered opportunities were subsequently acted on: six now
have `purchased_pending_match` after Purchased/Offer Made actions, and one was
dismissed. Their disappearance from Open is expected; no recommendation to undo
those actions is part of this audit.

There are 78 active velocity suppressions, with 28 last evaluated more than 48
hours ago. For the 17 suppressed ASINs that have stored Open opportunities, a
read-only recomputation using the same normalized own-sales window and minimum
unit price found zero currently meeting their release thresholds. The stale
timestamps alone therefore do not establish wrongly hidden opportunities. No
velocity suppression or operator inventory/condition hold was released.

## Validation, limits and next steps

Supabase target `froeucjkcepuhgwisped` was verified by the existing database gate:
PostgreSQL up, approximately 1.56 GiB available memory, 0.49 GiB free swap and
8.70 GiB available disk at the initial check. This does not measure the Disk IO
Budget. Reads were scoped to explicit run/cycle/item IDs or small operational
tables; large historical FBA/listing raw-snapshot tables were not scanned.

All 25 existing tests in `test_catalog_listing_recovery` and
`test_sourcing_phase3_refresh` pass. The separate new offline probe still
reproduces the missing-message crash, demonstrating the missing regression case.
Probe controls preserve wrong-sequel rejection. No fresh listing verification or
authenticated production browser test was performed.

Recommended implementation order:

1. Repair the child diagnostic crash and retire old history-only catalog waits,
   with a persisted-checkpoint/CLI regression and operator-protection controls.
2. Resume the existing unfinished cycle under the normal database and quota gates.
3. Correct typed identity/query normalization, including PSP, label/edition and
   rating evidence, with positive and deliberate wrong-product controls.
4. Scope administrative cleanup history correctly and freshly evaluate a small
   explicit affected cohort through guarded scoring, retaining every user decision.
5. Reconcile independently owned MF seed coverage without importing general
   wholesale research or mixing FBA/MF SKU identities.

The $20.99 minimum sale reference, $5 minimum profit, 40% minimum ROI and
60%-of-ask Best Offer floor were observed and left unchanged. Recovery volume
cannot be predicted from unsearched ASIN counts or generic rejection counts.

Local read-only receipts and probes are under ignored
`tmp/opportunity-audit-20261218/`. This document is an audit and implementation
recommendation, not a production recovery or deployment receipt.
