# Bounded catalog headroom pauses - December 30, 2026

The 00:10 Pacific sourcing schedule ran worker 210. Its catalog child reached
608 completed ASIN searches, then repeatedly revisited five-minute
`enrichment_headroom` pauses at the same offset until the 14,400-second timeout.
The enclosing scheduler recorded degraded status; the ECS container exited zero
because this job is nonblocking. The last child receipt remained running after
its process was killed. The catalog lease subsequently expired. These are not
successful complete coverage or buyable-opportunity counts.

## Correction

The parent retains an invocation-local set of exact attempted, unfinished cycle
items whose child diagnostic is `enrichment_headroom`. Stable, bounded pending
selection excludes only those items for that invocation and visits other due
work, including saved detail checkpoints. Provider retry deadlines, review state,
quota admission, operational reserves, lease ownership and database capacity
remain authoritative. The parent completes with partial `enrichment_headroom`
status after the remaining eligible work drains; the daily launcher does not
immediately repeat the invocation based on raw quota. A later normal invocation
can retry through the same saved checkpoints and unchanged gates.

No schema, quota policy, marketplace writes or recommendation rules change.
No pending item is made due early, and no saved discovery/detail is discarded.

## Verification and operational limits

The focused isolated suite exercises the actual parent orchestration, exact
headroom diagnostic scope, stable pagination beyond excluded items, future
retry preservation, existing completion/rollover CLI behavior and launcher
no-immediate-retry behavior. It uses mocked provider/database boundaries.
All 54 focused isolated checks passed, including the actual parent CLI rollover probes.
Release and production verification receipts follow below when available.

A fresh read-only Analytics response reported Browse count 0 / remaining 5000
and reset December 31 08:00 UTC, while MBOP's conservative shared admission
retained only 250 remaining and 4750 calls used; the local December 30 ledger
recorded 670 Browse and 3328 Trading attempts separately. This disagreement is
not permission to reset or bypass shared admission. With the 250-call essential
Browse reserve, no catalog recovery is authorized by the current gate. The next
normal sourcing schedule is December 31 at 00:10 America/Los_Angeles, after the
reported midnight reset, and must recheck capacity and normal admission.

Royal's December 30 attachment was already imported by the normal fifteen-minute
worker at December 29 16:25 Pacific: 1100 observations, 34 new identities,
1066 existing identities, zero errors. No redundant Royal run was started.
