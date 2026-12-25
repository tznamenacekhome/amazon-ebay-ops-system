# All qualifying eBay listing options, grouped by ASIN

Operator policy: show every distinct eBay listing/variation that meets matching
and business rules, grouped by ASIN. Another listing sharing the ASIN must not
cause dismissal. Existing operator decisions and lifecycle protections apply.

Removed the automatic ASIN-level cleanup from scoring. Retired its old CLI and
compatibility entry points as no-ops, including the existing Flipmine caller.
Historical compaction actions remain unchanged and continue to be distinguished
from operator dismissals. Exact display/batch deduplication now uses the ASIN
and full eBay listing/variation identity, preserving parent/variation options.

The shared table renders ASIN headers with listing counts. Column sorts rank
groups and their options while preserving contiguous ASIN groups. The API and
table share the grouping helper. Buy List reads continue through API pages
instead of silently stopping at the initial 150-row display limit.

Updated AGENTS.md and backend architecture documentation to preserve this
policy. No migration, matcher threshold or business-rule relaxation was made.

## Recovery

Database capacity checks passed with approximately 1.55 GiB available RAM,
47% free swap and 7.59 GiB available disk. A read-only preview of the latest
catalog run `054ce991-ec10-4874-b67e-c571d379c785` found 17 rows whose latest
decisions were automatic ASIN compaction and whose stored evidence currently
qualified. A bounded recovery task then used normal guarded re-evaluation,
not a blanket status update. Three writes succeeded; 14 were protected skips.
The guarded writer protects lifecycle and exact-pair operator history more
strictly than the preview capture; none of those protections were bypassed.
One inspected skip explicitly reported `Lifecycle or exact-pair operator
history protected`. Historical actions were not deleted or rewritten.

Recovery task `547178d7ab5044c3b7421cc0f51c0bfe` exited 0. The compatibility
cleanup can no longer reverse these restored options in the updated images.

## Deployment and verification

Clean isolated commit: `e12f245738e0`.

- Scheduler revision 210: sourcing schedule and Keepa catalog-priority schedule
  (the latter also resumes saved Flipmine work).
- Web revision 269: grouped UI/API and manual sourcing/Flipmine target pinned
  to scheduler revision 210. Receipt-task and ZFI-task targets were preserved.
- Web image: `sha256:c29914e75c1ad096ebd1e0641d07e9d27b60818365f5f375addb9321e4dcf234`.
- Scheduler image: `sha256:ce5d56d26455c219953717b54e0a5466f3af793eafab0a949189b744104d085b`.

76 targeted Python tests passed across batching, decision regressions,
completion, Flipmine and guarded refresh. TypeScript grouping, listing/variation
deduplication, quota, action-suppression and adjudication contracts passed.
The production Next.js build and type check passed. ECS reports web revision
269 as its sole PRIMARY/COMPLETED deployment, with one running task.

Authenticated production browser verification loaded build `e12f245738e0`.
The shared Watchlist table showed two listings together for Prince of Persia,
Overwatch Legendary Edition and NASCAR 21. Clicking Cost DESC preserved each
ASIN header and both distinct listing links beneath it. The Buy List was empty
at that verification checkpoint; no filter or operator decision was altered to
force rows into it. Verification used a separate tab and preserved the original
operator tab.

## Subsequent visibility check

After restoration, all three rows received explicit Purchased/Offer Made
actions and moved to `purchased_pending_match`: Dragon Ball FighterZ, eBay
`801039052829`, at 18:22 Pacific; Super Mario 3D World Nintendo Selects,
`257695384937`, at 18:23; and Super Mario 3D World Wii U, `377691901150`, at
18:23 on December 24. Their later absence from Buy List is therefore expected;
they belong in Purchased Pending Match. This was verified from the exact row
IDs and action timestamps, not inferred from ASIN-level purchase history.
