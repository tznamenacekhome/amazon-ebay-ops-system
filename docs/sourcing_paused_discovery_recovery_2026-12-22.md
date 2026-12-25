# Sourcing discovery retry recovery — December 22, 2026

The December 22 daily catalog run started at 00:15 Pacific, searched 49 ASINs,
created one opportunity and stopped with `unresolved_listing_work`. December 21
searched 1,019 ASINs and recorded 184 opportunities.

The active coverage cycle `6594e914-1142-45c1-894e-b3be1455cedd` contained 355
paused items with no `next_retry_at`. Of these, 352 had unfinished discovery;
351 retained December 20 `enrichment_headroom` errors. The selector required a
due retry time for paused items, while cycle rollover correctly refused to
close unfinished discovery. Only newly admitted ASINs could run.

## Immediate recovery

After verifying project `froeucjkcepuhgwisped`, a successful tiny database read,
an unowned catalog lease and no active sourcing run, 352 unfinished paused
items in that exact cycle received a due retry timestamp. Completed discovery,
listing evidence, operator decisions and opportunity history were preserved.

Launched ECS task `f8ed493efbcf427585c8796c2242db49` from the live sourcing
schedule target, revision 206, using `python run_all_syncs.py --group
sourcing-catalog`. Trigger source: `manual-paused-search-recovery-20261222`.
The task started at 19:52 Pacific. Production capacity guards passed, reporting
approximately 1.52 GiB available RAM, 50% free swap and 7.97 GiB disk available.
The database size read was approximately 22 GB. No capacity guard was weakened.

This task was started before deploying the fix, as requested. Its initial
checkpoint was RUNNING and loading catalog inputs; that does not establish a
completed discovery run or a final opportunity count.

## Permanent correction

- Persist a cycle-item retry deadline and provider diagnostic whenever a
  discovery/enrichment provider pause escapes the worker. Respect later provider
  deadlines and use a minimum five-minute delay when absent or already due.
- Include legacy paused items with no retry deadline only when discovery is
  unfinished. Completed-discovery terminal reviews remain excluded by that
  recovery branch, and future retry deadlines remain respected.

All 45 targeted tests passed across listing recovery, daily catalog retry,
catalog completion and incremental catalog orchestration. New regression cases
exercise a headroom pause before any listing checkpoint, quota pauses,
transient failures without provider deadlines and successful resumed discovery.

The release was built from clean isolated commit `7e6b78d2e15e`, containing only
the two sourcing implementation files and the regression tests. The scheduler
image digest is
`sha256:af8fb05910540e00c8d489f532c4211a7942b6399d2cf76d9e6cbf83ac057c54`.
Only `mbop-sourcing-catalog` was retargeted to `mbop-scheduler-task:207`;
its enabled state and 00:10 America/Los_Angeles cadence were preserved.

Automatic approval review rejected the initial deployment from the unrelated
dirty working tree. Deployment then succeeded from the clean sourcing-only
release. The Windows Docker credential helper failed; a temporary Docker
configuration was used, and its authentication file was removed afterward.

A separate read-only ECS smoke task, `3ef0d0a60bea4f9ab5e94caa2da33ef4`, was
launched against revision 207 to import the actual deployed worker, verify the
retry implementation and execute a bounded production retry-selector read.
It exited 0 and logged `active_cycle=true`, `selected_count=1`,
`selector_valid=true` and `worker_retry_persistence=true`.
