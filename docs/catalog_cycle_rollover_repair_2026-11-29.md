# Catalog coverage rollover repair — November 29, 2026

## Confirmed production failure

Cycle180 was active at 1,853/1,860 fully evaluated ASINs (99.62%), seven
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
wholesale, manual decision or inventory-hold policy change. Buyer190 and the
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

Pending deployment and actual normal catalog execution. Do not interpret this
document's implementation description as proof of production recovery.

Initial guarded execution on worker191 has already closed cycle180 with
exceptions after normal refresh added/searched one new ASIN:1,854/1,861 searched,
seven unresolved,99.62%. The final completion-ownership guard is a follow-up
worker-only correction; the running verification is not interrupted.
