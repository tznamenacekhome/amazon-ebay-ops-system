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

Commit the exact SQL, rerun the complete linked migration list, inspect the push
dry run, then apply through `supabase db push --linked`. No migration ledger repair,
College Planner change, broad synchronization, raw backfill or quota-policy change
is part of this release. Validate the resulting 62-version matching ledger and
bounded reads of the new RPC/view contracts before application rollout.

Deploy the scheduler with `scripts/deploy-scheduler.ps1` from the verified current
base revision 202. Retain cloud-only flags, existing phase-three/Trading settings,
schedule states, cadence, commands, IAM and networking. Deploy the matching web
image using `scripts/deploy-web.ps1`. The existing receipt worker pin is revision
164; update its pin to the new scheduler revision with the normal deployment so
future receipt workers share the released code. Preserve the separate ZFI task pin.

## Validation

Release checks include all focused Node route/preparation/grouping/history suites,
112 Python regressions across sourcing, MF costs and VIP research, the saved-order
and offer-history PostgreSQL suites, and the MF profitability PostgreSQL suite.
PostgreSQL tests use disposable containers without published ports or production
connections. Compile/type validation uses the Next.js build. Focused lint is clean;
the existing FBA page wrapper baseline has one effect-state error/five warnings,
unchanged by its small callback removal.

After deployment, confirm stable ECS tasks with `scripts/aws-web-status.ps1` and
verify the authenticated production editor, batch expansions and Best Offer list.
Use read-only previews and existing real records; do not create fictitious purchases,
alter actual order fields or submit marketplace actions just for verification.
Local test results alone do not establish hosted production behavior.

## Deployment receipt

Application commit, image digests, task revisions, ledger readback and observed
production verification will be recorded here after rollout.
