# December 24 remaining workflow release

## Scope

This release collects every remaining working-tree edit after the sourcing
release: FBA/MF export SKU generation and collision checks; the atomic local
Return Needed disposition to eBay; Receiving preservation of saved eBay
destinations; regression tests; and the GOFO investigation and already-applied,
item-specific delivery-correction SQL. The GOFO SQL is an audit artifact and
must not be reapplied as part of deployment. No new GOFO provider integration
or scheduler code is included.

See [FBA generation](../fba_msku_generation_2026-12-20.md),
[MF generation](../mf_msku_generation_2026-12-20.md),
[local eBay disposition](../order_problem_ebay_resale_2026-12-21.md) and
[GOFO evidence and remaining limitations](../gofo_tracking_investigation_2026-12-21.md).

## Database and release plan

Verified linked project: `froeucjkcepuhgwisped` (MBOP/shared project).
The complete migration list matches remotely except for the reviewed additive
`20261221213944_mbop_keep_problem_item_for_ebay.sql`. The linked push dry run
selected only that migration. Commit the exact SQL, recheck the migration list,
and apply through `supabase.cmd db push --linked --yes` before web deployment.
The migration creates a service-role-only function; it changes no existing
item disposition merely by being installed. Existing applied migrations and
College Planner objects are unchanged.

Deploy the committed clean tree with `scripts/deploy-web.ps1` and verify with
`scripts/aws-web-status.ps1`. Omit task-definition override arguments to preserve
the live independent pins: sourcing210, receipt206 and ZFI195. Scheduler images
and EventBridge targets require no change for this web-only feature set.
Rollback web to revision269 if necessary; retain the additive function rather
than destructively reversing the migration.

## Validation before release

Nine targeted Node suites passed: FBA/MF generation, SKU identity, listing API,
InventoryLab export, listing batch/form, eBay disposition and Receiving
dismissal. The separate Order Problems item-scope regression passed.
All six isolated PostgreSQL transaction tests passed, including rollback,
retries, protected history, receipt preservation and role access. TypeScript
`tsc --noEmit` passed. Docker production build remains part of deployment.

Authenticated browser verification is currently blocked: both the native
computer-use helper and CUA report `failed to start helper: The system cannot
find the path specified. (os error 3)`. No production workflow action was
submitted for testing. ECS stability and image identity can be verified
independently, but do not establish authenticated screen behavior.

## Deployment receipt

Pending execution. This section must be updated with the migration readback,
exact source/image/task identity and observed rollout result after deployment.
