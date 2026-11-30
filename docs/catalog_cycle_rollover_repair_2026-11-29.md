# Catalog coverage rollover repair — November 29, 2026

## Confirmed production failure

Cycle 180 was active at 1,853/1,860 fully evaluated ASINs (99.62%), seven
paused ASINs, all seven discovery-complete. Five retained listings required
review (no retry date); two waited for November30 midnight Pacific capacity.
There were 4,196 resolved listing-work records. The lease was released.

The latest manual scheduler execution was
`2a80ed81-c5e6-4dcd-a5da-85e21d76ab29`, ECS
`40a6ca6a1398481393446bd3d0e2b19a`, worker189. Review of all 5,260 log
events confirmed two new searches, 56 search results, no detail calls and no
new candidates. Child sourcing run `e1ac37a9-22e9-4cbe-a023-faf2b258c835`
persisted Partial / `unresolved_listing_work`, then returned exit1. Its wrapper
raised CalledProcessError, making the scheduler group degraded. This was an
expected unresolved-work stop misclassified as an execution failure.

The rollover RPC rejected any pending listing, including non-due capacity work.
Thus review-only rollover did not handle mixed review/deferred passes. Later
cycles inherited reviews but not capacity-deferred checkpoints. The UI further
rounded 99.62 to100 and did not explain the lack of a runnable next item.

## Scoped correction

Additive migration `20261130030308_mbop_catalog_cycle_rollover.sql` introduces
`completed_with_exceptions`: close a discovery-complete pass only when remaining
listings need automatic review or have future retry dates. Preserve actual
searched/remaining counts. Unfinished discovery, in-flight work, due retries,
systemic errors and unacknowledged scoring cannot close this way.

The existing canonical checkpoint and origin-reference pattern now carries both
reviews and deferred work into later ordinary discovery passes, preserving
scope, evidence, attempts and retry timing. Unchanged reviews do not refetch
details. Changed material evidence reopens through the normal shared evaluator.
Due retries refresh evidence under unchanged router rules and quota admission.
Checkpoint state propagates across retained references; scoring acknowledgment
can resolve the lineage without deleting provenance or creating duplicate
candidate pairs/opportunities. Only discovery-complete paused items with no
remaining work can become searched. The executor lease fences every mutation.

Runs remain Partial while any canonical unresolved listing remains, including
older-cycle work. Expected capacity/unresolved stops exit0; transport, database,
child and scoring failures still fail. Rollover is possible even with zero
current Browse capacity; fresh discovery still requires ordinary admission.

The shared opportunity-batch writer also accepts an opt-in catalog ownership
flag. Catalog batches can finish opportunity persistence without temporarily
publishing run success or erasing the child receipt before parent finalization.
A hard interruption therefore leaves Running/recoverable rather than a false
fully successful run. Other batch workflows keep their existing default behavior.

Live verification also exposed an outer orchestration gap: after a clean
capacity Partial, `run_daily_sourcing_discovery.py` compared raw Browse remaining
to zero, ignoring the evaluator's protected-capacity stop. It then started more
passes and would fail at the five-pass bound. The wrapper now supplies an exact
child run UUID, reads that child's persisted terminal receipt once and stops
cleanly for capacity/unresolved waits. Genuine failed/missing receipts fail
closed. Completed passes with capacity retain the existing continuation policy;
review exceptions alone do not disable later passes. No quota policy changed.

Coverage API/UI use two decimal places, live checkpoint-derived remaining,
runnable/review/deferred/discovery counts, an explicit no-next explanation,
retained backlog and retry timing. Closed exception passes remain discoverable
in history and the Closest Excluded cycle picker. No additional polling.

## Preservation and release gates

Isolated checkout starts at283b656, committed platform policyv3. The unrelated
working-tree Xbox/demand changes and historical artifacts are excluded. No
matching, profitability, demand, fees, cache, quota, priority, command, schedule,
wholesale, manual decision or inventory-hold policy change. Buyer 190 and the
web purchase-refresh pin remain unchanged. Only catalog/Keepa-priority worker
references and Coverage web code advance.

Regression suites cover reviews without retry dates, future/due capacity,
mixed exceptions, unfinished discovery, scoring acknowledgment, three carried
cycles, reset recovery, unchanged/changed evidence, replay uniqueness, scope,
lease concurrency, real parent/child CLI execution, UI precision, buyer and
Flipmine strict completion. Disposable PostgreSQL acceptance, normal Docker
compile, deployment references and actual guarded production execution are
recorded in the release receipt after observation.

Local webpack type generation reproduces an unrelated route-export error on
unchanged8a88e6b. The normal Linux/Turbopack Docker build is the release gate;
the unrelated route export is not changed by this task.

## Production verification

Production execution results and limitations are recorded below and in the release receipt.

Initial guarded execution on worker 191 has already closed cycle 180 with
exceptions after normal refresh added/searched one new ASIN:1,854/1,861 searched,
seven unresolved,99.62%. The final completion-ownership guard is a follow-up
worker-only correction; the running verification is not interrupted.

## Observed final production result

Worker 193 (`7dda695ab645`) and web 244 (`f2a92fa8e2d5`) are deployed. The web service reached COMPLETED, 1/1 running, 0 pending, with a healthy target. The final normal catalog group was launched at November 29, 07:48:18 p.m. Pacific. Its task is STOPPED/exit0; the Daily catalog sourcing stage is `ok` and the exact child receipt is `partial` / `ebay_rate_limited`. Only one catalog pass ran: the wrapper did not immediately retry protected capacity.

The overall scheduler group is `degraded` because the separate pre-existing availability-refresh job intentionally returns exit1 on protected capacity. Its log confirms a capacity pause before marking any listing unavailable (0 active updates, 0 unavailable). That status behavior is preserved; this is not a full-success claim for all sourcing jobs. Declined offers, Flipmine recovery, Trading availability fallback and matching-intelligence refresh outcomes are in the receipt.

Cycle 180: before Active 1,853/1,860, 7 remaining; after **completed_with_exceptions**, **1,854/1,861**, 7 remaining, **99.62%**. Normal queue refresh added/searched one newly eligible ASIN. Original completed coverage and all seven exception records remain; no cycle was reset or artificially marked searched.

Cycle 181 (`f586c4f5-6f5c-4c73-96dc-846fac10b38f`): **active**, **3/1,746 fully evaluated**, **1,743 remaining**, **0.17%**. Actual new discovery occurred in both cycles. The fresh queue uses ordinary eligibility and same-invocation exclusions; its size is not a forced copy/reset of cycle 180.

Across both guarded verifications, catalog search/enrichment made **10 Browse search requests** and **2 Browse detail requests**, 0 Trading GetItem/GetItemShipping requests, and 0 recorded HTTP429 attempts. There are **0 persisted new candidates** and **0 new opportunities** in these source runs. Preliminary business-rule rejections completed normally; listings needing enrichment remain checkpointed. Protected capacity prevented positive purchasing-candidate persistence from being exercised live. Full normal scorer/persistence, replay and manual-decision safeguards are exercised by fixtures.

Recorded remaining after verification: Browse **1,492/5,000**; Trading **360/5,000**. The unchanged policy protects 500 operational calls in each pool and an additional 1,000 Browse calls for discovery. Browse detail enrichment stops at 1,500 remaining; Trading enrichment stops at 500. Search headroom may remain while detail enrichment is unavailable. No reserve or provider priority was bypassed.

Retained canonical listing work: **58** total, **5** review, **8** with a future retry, **45** awaiting attempt at listing level. Parent capacity waits still gate untouched sibling listings; the UI uses parent eligibility for runnable-ASIN counts. Original pending retries remain due **November 30, 12:00 a.m. Pacific**. The unchanged daily schedule is **12:10 a.m. Pacific**.

## Original seven listing dispositions

| ASIN | eBay item | Retained disposition | Missing evidence |
|---|---|---|---|
| B00008KTRS | 137934850367 | Review; 2 evidence attempts | buyer_shipping |
| B00025ETC8 | 293607597311 | Review; 2 evidence attempts | localizedAspects.Game Name |
| B000ZKBJYG | 168810002804 | Review; 2 evidence attempts | buyer_shipping, localizedAspects.Game Name |
| B007V9NHMQ | 860081726504 | Review; 2 evidence attempts | buyer_shipping |
| B00T3MEQNI | 377461137397 | Review; 2 evidence attempts | buyer_shipping |
| B077ZNDMST | 157982747673 | Pending; midnight Pacific retry; 1 attempt | localizedAspects.Game Name |
| B086Y24DDB | 233989638895 | Pending; midnight Pacific retry; 1 attempt | localizedAspects.Game Name |

All seven original discovery-evidence hashes were unchanged in the production comparison. Both capacity-deferred ASINs are present in cycle 181 at ordinary queue positions 1,314 and 1,513. Four review ASINs are also queued; B00T3MEQNI was not selected by the current ordinary queue. Its review remains stored and visible in the global backlog; it was not forcibly requeued or marked resolved. It can be carried when normal eligible discovery reaches that ASIN. No original review detail request was forced merely to produce a green result.

## Verification and preserved boundaries

- 226 targeted Python checks passed; 34 opt-in tests in the discovery run were skipped there and the disposable suites were exercised separately.
- 44 distinct disposable PostgreSQL acceptance cases passed: 16 catalog, 3 buyer, 7 shared quota, 14 Flipmine and 4 progress. The combined unittest module load also reran 14 imported Flipmine cases; these are not counted twice. No production test records were inserted.
- 47 focused checks passed inside exact worker 193 with networking disabled, including real parent/child CLI, wrapper receipt correlation, capacity waits, scoring ownership and duplicate-free batch selection.
- 106 Python/TypeScript platform parity cases passed. Coverage precision/status, parent-level future waits, catalog Partial display, blocked buying actions and wholesale platform contracts passed.
- Normal Linux web build passed compilation/TypeScript/static generation; final ECS deployment and the exact narrow production PostgREST Coverage query contract were verified. Query counts reconcile with persisted cycle counts and a next queued ASIN is available.
- Only catalog/Keepa-priority schedule references changed 189→193. All 19 other schedules match the baseline; commands, cadence, permissions, networking, quotas, priorities and cache settings match. Buyer 190 and its on-demand web pin remain unchanged. Built worker policy is committed v3; the unrelated Xbox/demand diff remains local and excluded.
- Original 558 Flipmine rows and the subsequent 100/25 rows remain present with unchanged source-provenance hashes. No reimport, purchases, bids, offers, photos or Amazon return actions occurred.

Authenticated browser inspection remains unavailable because both browser runtimes failed to initialize (`CreateProcessWithLogonW failed: 2`). The production query contract and deployed presentation logic were verified; an authenticated rendered screen was not observed. Live after-midnight recovery and positive opportunity creation were not observed before quota reset. Those paths have regression/acceptance coverage and remain subject to ordinary quota/freshness/eligibility checks.

The original worker 191 observation was deliberately left uninterrupted. It made five partial source passes, then its older outer wrapper hit its bounded-pass RuntimeError; the scheduler recorded that failure. This production evidence led to the final wrapper correction. Final worker 193 performs one pass and exits that stage normally with a retained Partial receipt.

## Changed files

- Backend: `integrations/run_daily_catalog_sourcing.py`, `sourcing_catalog_recovery.py`, `run_daily_sourcing_discovery.py`, `run_sourcing_workflow.py`.
- Database: `supabase/migrations/20261130030308_mbop_catalog_cycle_rollover.sql` (57th reconciled shared migration; prior migrations untouched).
- Coverage presentation: `web/app/api/sourcing/coverage-cycle/route.ts`, `coverage-cycle/items/route.ts`, `opportunities/route.ts`, `web/app/sourcing/page.tsx`, `web/lib/coverageProgress.ts`.
- Regressions: catalog recovery fake, parent CLI fixture, listing recovery, completion, disposable catalog persistence, daily sourcing schedule and Coverage progress tests.
- Documentation: this report and `catalog_cycle_rollover_release_receipt_2026-11-29.json`.
