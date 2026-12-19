# Combined workflow release — December 18, 2026

The operator authorized documenting, committing, pushing and deploying all pending
work. This supersedes the holds recorded in the three pending feature notes.

## Scope

- Saved non-eBay orders: full supplier/order, charge and product input editing
  after processing, including ASIN-title hydration. Saves are transactional,
  auditable and guarded against stale changes. Added units start Ordered;
  committed physical/listing/COGS units retain their source identities.
- Batches Listed: a left-hand caret replaces Open. Saved contents expand in place,
  grouped by ASIN and source order, with individual cost/condition/MSKU allocations.
  Completed contents remain independent of the current Prep Queue.
- Best Offer sourcing: a failed history refresh is advisory. Qualified offers stay
  visible, while known listing-specific amount floors and operator holds remain.
  Persistent listing-only evidence supplies Offer previously made flags without
  eBay calls during page loads. New externally made offers still require a later
  quota-controlled synchronization. Missing amounts/outcomes are not fabricated.
- MF profitability: the pending December 4 worker patch uses exact immutable MF
  shipment allocations for COGS, with account/marketplace/order/item/SKU/ASIN and
  condition guards. It does not consume stock again or fall back to FBA costs.
  The associated migration and bounded historical repair were already applied;
  this release supplies the worker patch and canonical checked-in migration.
- VIP Outlet research: include the reviewed read-only tools, tests and operating
  documentation. They remain manual research tools, not scheduled sourcing or
  purchase workflows. Generated exports/checkpoints, including large raw state
  files, remain local under ignored `exports/vip-outlet/`.
- Operational audit: record the already completed correction for eBay purchase
  17-15550-62846 / return 5336575805. Do not repeat the data correction during release.

## Database and deployment order

Verified targets: Supabase `froeucjkcepuhgwisped` and AWS account `297464765814`,
region `us-west-2`, web service `mbop-web-service` / cluster `mbop-cluster1`.
The initial canonical CLI ledger read has 60 matching applied versions, including
`20261204185015_mbop_mf_sales_cogs_reference.sql`, and only these two pending files:

1. `20261218024223_mbop_saved_order_full_edit.sql`
2. `20261219035014_mbop_offer_presence_nonblocking_history.sql`

The exact SQL was committed, the complete linked migration list and push dry run
were inspected, and both pending migrations were applied through
`supabase db push --linked --yes`. No migration ledger repair,
College Planner change, broad synchronization, raw backfill or quota-policy change
was part of this release. The resulting 62-version ledger matches locally and
remotely. Bounded reads of the new RPC/view contracts passed before rollout.

The scheduler was deployed with `scripts/deploy-scheduler.ps1` from base revision
202. Cloud-only flags, existing phase-three/Trading settings, schedule states,
cadence, commands, IAM and networking were retained. The matching web image was
deployed using `scripts/deploy-web.ps1 -SchedulerTaskDefinition mbop-scheduler-task:203`.
The deployment script now accepts this immutable scheduler revision and sets both
the general scheduler and receipt worker pins. The receipt pin advanced from 164
to 203; the separate ZFI purchase task pin remains revision 195.

## Validation

Release checks passed: nine focused Node route/preparation/grouping/history suites,
112 Python regressions across sourcing, MF costs and VIP research, and 37 PostgreSQL
tests (28 saved-order, seven offer-history and two MF profitability checks).
PostgreSQL tests use disposable containers without published ports or production
connections. Compile/type validation uses the Next.js build. Focused lint is clean;
the existing FBA page wrapper baseline has one effect-state error/five warnings,
unchanged by its small callback removal.

Local and containerized Next.js builds passed. No fictitious purchases, actual
order edits or marketplace actions were submitted for verification. Local results
alone do not establish hosted production behavior; the observed production checks
and the remaining browser limitation are recorded below.

## Deployment receipt

Deployed December 18, 2026 (America/Los_Angeles) from the clean, pushed application
commit `ca28449f972ddb272b03fc35342e280003dcb2d6`.

| Component | Released version |
| --- | --- |
| Web ECS task | `mbop-web-task:261` |
| Web image tag | `web-ca28449f972d` |
| Web image digest | `sha256:c3b245cc97023877291c14ec4f05b3c101721415312015fd420d9c7e5fe428cb` |
| Scheduler ECS task | `mbop-scheduler-task:203` |
| Scheduler image tag | `scheduler-ca28449f972d` |
| Scheduler image digest | `sha256:6b4788fd7d52ff1b603799cc13b362f6549380c6fd04d6d3f1816a0475f72d7c` |
| Web build variables | `MBOP_BUILD_SHA` and `NEXT_PUBLIC_MBOP_BUILD_SHA` = `ca28449f972d` |
| Web worker pins | General scheduler and receipt extraction = `mbop-scheduler-task:203` |
| Separate ZFI purchase worker | Preserved at `mbop-scheduler-task:195` |
| Shared migration ledger | All 62 versions match; both release migrations applied |

ECR digest readback and the actual running web task agree. The documented
`scripts/aws-web-status.ps1` workflow and direct ECS readback confirm a completed
deployment with one desired/running task and zero pending tasks. The new target is
healthy in the ALB. Its initial six CloudWatch startup events include Ready and
zero matching error events; this is a startup check, not an application-flow test.

All 21 EventBridge targets were read back at scheduler revision 203. Twenty remain
enabled; `mbop-keepa-rolling-refresh` remains disabled. Sourcing retains
`cron(10 0 ? * * *)` in `America/Los_Angeles`. No scheduler job was launched manually
as a verification shortcut. `CLOUD_DEPLOYMENT=true`, `LOCAL_SYNC_ENABLED=false`,
phase three and Trading enrichment settings are preserved.

Bounded production database reads confirmed the saved-order getter works for
VIP77116, the full-save RPC is available to service_role and denied to anon, and
the prior-offer view returns retained listing IDs. Five sampled stored open
Best Offer rows remain present while buyer history is unresolved with
`EbayQuotaPaused` and a last successful day of December 17. These reads establish
the deployed database contracts and retained data, not the full Buy List's final
eligibility or rendered contents. Old rejected decisions were not bulk-promoted.

Authenticated browser verification of the order editor, batch expansion and
Buy List remains outstanding: the CUA helper failed to start with OS error 3,
and the computer-use Node helper failed with OS error 2. Plugin discovery did not
provide an installed alternative. No browser cookies, credentials or Cognito
bypass were used. Once the browser helper is available, open
`https://mbop.midnightblueenterprises.com` and check the real order editor, an
existing completed MF batch and stale-history Best Offers without saving edits
or relisting inventory. This release does not claim signed-in UI verification.

The linked push emitted a local pg-delta catalog-cache certificate warning after
successful application; the complete matching ledger and new contracts were
independently read back. No ledger repair or repeat application was needed.
Docker's Windows credential helper failed; deployment used a temporary ignored
Docker configuration for ECR instead. That temporary credential file was removed
after both image pushes; the normal user Docker configuration was not changed.

The post-release screenshot exposed persisted waits and old rejected decisions
that the initial rollout had not revisited. See
[the checkpoint recovery follow-up](RELEASE_2026-12-18_OFFER_CHECKPOINT_RECOVERY.md)
for the compatibility patch and bounded guarded recovery.
