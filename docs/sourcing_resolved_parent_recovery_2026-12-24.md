# Resolved listing parent recovery — December 24, 2026

Today's schedule ran from 00:10 to 00:23 Pacific and reported `ok`, but its
catalog discovery stopped at 00:17 after 40 ASIN evaluations with
`unresolved_listing_work`. Its quota snapshot still showed 4,990/5,000 Browse
calls remaining. At 14:28 Pacific, shared quota accounting showed 4,906 remaining.

The old active cycle `21e7aabb-b519-4adb-9289-7c61e0fe18d9` contained five
paused parents. Four correctly retained review checkpoints. The fifth,
`40fd2fac-0e83-49a0-9b34-0b6e3b6243b3` / `B00K1JBLO4`, had completed search
and five resolved listing checkpoints, with no unresolved listing work.

Child completion IDs precede the parent's scoring acknowledgements. When
scoring resolves the final checkpoint, a parent can remain paused based on
the earlier child receipt. The database rollover function correctly refuses
to close a paused parent with no outstanding listing work; that contradictory
state prevented the old cycle from closing and a fresh catalog pass starting.
Consequently, today's invocation searched only 40 newly admitted ASINs.

## Correction

Before deciding that a cycle is blocked, the parent now reconciles paused
items whose discovery is complete and whose saved listing checkpoints are all
resolved. It renews the executor lease before checking/mutating each item,
scopes writes to the exact cycle/item and paused status, and leaves real
reviews, pending retries, unacknowledged scores and unfinished searches alone.
Reads use stable pagination and a 20,000-item safety bound.

A remaining `unresolved_listing_work` stop now exits nonzero, so scheduler
telemetry reports degraded coverage rather than a healthy completed job.
Review-only cycles that roll over successfully retain their partial evidence
status without being converted into systemic failures.

50 tests passed across listing recovery, catalog completion, daily scheduling
and incremental orchestration. The new reconciliation regression includes
resolved work, empty completed discovery, review work, pending retries,
unacknowledged scoring, unfinished discovery and repeated reconciliation.

The sourcing-only release is clean isolated commit `f88a20e8c462`. No schema
migration or provider quota-policy change is involved. Fresh database capacity
checks passed with approximately 1.62 GiB available RAM, 35% free swap and
7.64 GiB available disk. The existing database guard remains enabled.

Only `mbop-sourcing-catalog` was retargeted to `mbop-scheduler-task:209`.
Image digest:
`sha256:1a4b52f994c1c02a4410574cc008869966fc5091317ef1c3c4b1d134865ceaba`.
The 00:10 America/Los_Angeles cadence is unchanged.

Recovery task `a7c4078ae3dd4920bc9099f09bb85f60` was launched with trigger
source `manual-resolved-parent-recovery-20261224`. Before the regular sourcing
group, it runs the actual deployed reconciliation under an acquired executor
lease and verifies that the contradictory parent is now searched and blocked
coverage has a failing process status. The temporary lease is released before
normal orchestration starts.

At 14:32 Pacific the task logged `repaired=1`, `verified_searched=true` and
`blocked_coverage_reports_failure=true`. Production database guards passed and
the task entered Daily catalog sourcing. Scheduler run ID:
`187aa0b1-a7a1-4b55-ac20-0e2390a84323`. This verifies the deployed correction
against the actual stuck production item; the full sourcing run is ongoing.
