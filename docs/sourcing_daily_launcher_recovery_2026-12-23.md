# Daily sourcing launcher recovery — December 23, 2026

At 11:10 Pacific, the December 22 recovery task had stopped and no sourcing
task was running. Today's 00:10 scheduler invocation failed to acquire the
catalog lease. The only live scheduler task was wholesale email ingestion.

## What happened

The December 22 first catalog invocation finished at 22:51:29 Pacific after
1,615 completed ASIN evaluations, with a `cycle_completed` discovery receipt
and retained listing exceptions. It reported 422 evaluation rows; these are
not a Buy List count. Its quota snapshot still had 1,810 Browse calls available.

The catalog worker already continues through subsequent coverage cycles while
excluding ASINs searched or attempted during that invocation. The outer daily
launcher nevertheless started a fresh invocation whenever raw quota remained,
discarding that exclusion set. The redundant invocation started at 22:58:44.
The enclosing job reached its four-hour timeout. Its child receipt remained
`running`, 50 items remained `searching`, and the lease expired at 00:22:40,
after today's 00:10 schedule tried and failed to claim it.

The quota ledger records December 22 Browse usage of 4,750 calls: 4,706 sourcing
search/detail requests, 43 availability checks and one purchase request. The
configured essential-operations reserve is 250 of the 5,000 calls, so yesterday
used the entire sourcing-available budget. The ledger records 4,506 Trading
calls separately; these must not be combined with Browse quota.

Today had 51 Browse calls, all availability checks, and 4,949 remaining. No
catalog discovery checkpoint in the stranded active cycle had completed after
today's Pacific midnight. The apparent running receipt was stale.

## Correction and restart

The daily launcher now returns after the catalog worker's `cycle_completed`
receipt, including when listing exceptions keep overall status partial. It
does not start another full-catalog pass just because quota remains. Other
capacity/error receipts retain their existing handling. Essential quota and
database capacity guards remain enabled.

41 tests passed across daily scheduling, listing recovery and catalog
completion. Clean isolated commit `419433a1044f` was built with the documented
scheduler deployment script. Only the sourcing schedule was retargeted, from
revision 207 to 208; cadence remains 00:10 America/Los_Angeles. Image digest:
`sha256:3e73b18254393e4ddbc02aa711c503181e946c4af1adff9e2be86ef762161b2b`.

After checking ECS, scheduler failure logs, the expired lease and database
capacity, the stale run `755f3148-54ee-44b3-b7bc-75c866b6a870` was marked failed
with its timeout context. Its 50 interrupted searches were made retryable.
Saved listing work, opportunity decisions and historical records were retained.
Fresh database capacity checks passed with approximately 1.56 GiB available
RAM, 48% free swap and 7.82 GiB free disk.

Recovery task `ad73820fad8842cbb214bd5441cba842` was launched on revision 208
with trigger source `manual-daily-coverage-recovery-20261223`. Its startup
command first exercises the actual deployed launcher with mocked completed and
partial coverage receipts, requiring exactly one child invocation and no quota
refresh, then runs the normal `sourcing-catalog` group.
The task started at 11:14 Pacific, logged `DAILY_COVERAGE_SMOKE passed`, passed
the production database guard and entered Daily catalog sourcing. Scheduler run
ID: `85ce00a9-e649-4f9d-81c7-d38236c220ea`. This is startup verification, not
a completed-run claim.
