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


## Release and independent verification

Source commit `ff4cc67178e1` was committed and pushed after all 54 tests passed.
The documented scheduler deploy, based on worker 210, updated exactly one
schedule (`mbop-sourcing-catalog`) to worker 219. Image digest:
`sha256:f8c2f545cacb01213c81b332c9db12259f738055b00faf6a09bf95bf2e51deb9`.
Independent task-definition comparison confirmed all configuration except image
was preserved; enabled state, 00:10 Pacific cadence and schedule command remain
unchanged. No web or other scheduler release was performed.

The Windows Docker credential helper failed before any AWS change. The existing
script's temporary DockerConfig option succeeded after initializing its exact
ECR registry entry; the temporary authentication file was removed. Global Docker
configuration, credentials, IAM and permissions were unchanged.

Quota-free ECS smoke `f971b7160ab746cc9019e42a5dee96a2` on worker 219 exited 0
at 05:12:49 Pacific. Its actual deployed imports/selector and daily launcher
passed with provider/database HTTP prohibited, logging `headroom_scope=true`,
`selector=true`, `launcher_no_repeat=true`, `provider_calls=0`, `db_calls=0`.
This does not claim a successful resumed catalog scan.

After rechecking no running scheduler task, the exact stopped task and expired
lease, stale child `fed4f2b0-d58f-4ab0-a05f-767707575030` was conditionally marked
failed (`catalog_parent_timeout`) with the ECS stop timestamp. Independent
readback preserved every other child field, raw checkpoint and the lease.
Private before-state evidence remains local under `tmp/sourcing-monitor-20261230`.
No cycle-item retry or listing checkpoint was rewritten.

The fresh authenticated production `/sourcing` entry point loaded successfully
and retained 11 actionable rows (1 Buy Now, 10 Best Offer) from its prior completed
result. Its retained batch header is not today's interrupted run. Today's 243
internal evaluations are not a verified buyable count. Royal's latest three
normal fifteen-minute receipts were successful; no additional Royal job ran.
Fresh DB capacity passed: about 1.69 GiB available memory, 0.41 GiB free swap,
6.44 GiB free disk. Recovery was not launched because normal shared Browse
admission retained only its protected 250 calls. Next natural-run validation is
pending the December 31 00:10 Pacific schedule and normal capacity/quota checks.
