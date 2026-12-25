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
`tsc --noEmit` passed. Docker production build and its Next.js type check passed.

Authenticated browser verification is currently blocked: both the native
computer-use helper and CUA report `failed to start helper: The system cannot
find the path specified. (os error 3)`. No production workflow action was
submitted for testing. ECS stability and image identity can be verified
independently, but do not establish authenticated screen behavior.

## Deployment receipt

Migration applied through the documented linked push after the exact SQL was
committed as `e5d58aa`. Post-push migration list matches completely. The CLI
reported a pg-delta catalog-cache certificate-file warning after successful
application; independent readback confirmed the function is security invoker,
service-role executable and not executable by anon/authenticated. No migration
repair or direct-schema workaround was used.

Application features: `e5d58aa`; deployment-helper fixes: `e27afec`, `eea7b4e`.
Deployed source: `eea7b4e54eeb`; web revision270. Immutable image:
`sha256:d353b54e19d826ce4a9ed3832cc05c4df69a6196f16ce02f5f9a181058799d04`.
The helper now accepts an isolated Docker config and preauthenticated login
bypass, and stops on build/tag/push errors. Standard Windows credential login
failed; a short-lived auth file supplied the ECR token without logging it.
The file was removed in `finally` after deployment. Existing user Docker
credentials were not changed. The successful rollout command used
`-DockerConfig <temporary-directory> -SkipRegistryLogin -NoWait`.

Readback confirms cloud/local flags true/false and preserved sourcing210,
receipt206 and ZFI195 pins. Final ECS readback reports revision270 as the sole
PRIMARY/COMPLETED deployment with one running task. Its exact image digest
matches the release above and the new target passed ALB health checks. The
previous task has been retired. Focused ESLint also passed for all seven
changed server/helper/drawer modules checked. Authenticated screen behavior
remains unverified because of the helper failure described above.
