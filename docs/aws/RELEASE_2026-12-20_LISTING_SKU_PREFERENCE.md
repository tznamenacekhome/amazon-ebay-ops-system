# Explicit Amazon listing SKU choice — December 20, 2026

The operator selected FBA MSKU `1071454126` for US ASIN `B07XFNRHZX`
(FIFA 20 Legacy Edition Nintendo Switch), after reviewing both New-condition
FBA records. `1071453885` remains an unchanged historical listing. Neither
listing is deleted or reclassified as MF. Amazon reports both inactive.

## Database step

The exact additive schema is
`supabase/migrations/20261220184955_mbop_amazon_listing_sku_preferences.sql`.
It creates an MBOP-owned, server-only, RLS-enabled preference table, keyed by
marketplace, ASIN, fulfillment method and normalized condition. The selected
SKU references an existing listing in that marketplace. No College Planner
object or applied migration is changed.

Verify the linked target is MBOP `froeucjkcepuhgwisped`, reconcile the complete
shared migration ledger, and use the repository's linked workflow:

```powershell
supabase.cmd migration list --linked
supabase.cmd db push --linked --dry-run
supabase.cmd migration list --linked
supabase.cmd db push --linked
```

After migration, the exact guarded data change is
`sql/2026-12-20_select_fifa_20_fba_msku.sql`. It saves only the operator's
explicit choice, confirms the selected US/New/FBA identity, and is idempotent.
The choice lives separately from sync-owned listing observations.

## Application behavior

The shared SKU lookup honors a saved preference only within its matching
marketplace, ASIN, method and condition. A missing or changed selected listing
must fail explicitly. A preference does not resolve an unknown condition when
the candidate listings span multiple conditions. Other ambiguous identities
remain unresolved. Existing MF identities still take priority for MF exports;
when an MF identity must be derived, the selected FBA SKU yields
`MF-1071454126`. Saved export snapshots remain immutable.

The numeric MF fallback algorithm and identifier lengths are unchanged. No
selector UI, Amazon write, purchase edit, listing completion, inventory movement,
provider sync, quota change or scheduler rollout is included.

## Validation and release

Four isolated PostgreSQL 17 checks passed using the actual migration and
operator-selection SQL: idempotency/history preservation, changed-identity
rejection, unique scope/foreign keys/condition validation, and server-only
access. The full shared ledger matched before the linked dry run and push;
only migration `20261220184955` was pending and it is now recorded remotely.
The CLI's post-push catalog-cache export emitted a missing local certificate
warning; the migration itself succeeded, with both table and ledger verified.

The committed guarded selection was applied to verified project
`froeucjkcepuhgwisped`. One US/New/FBA preference now selects `1071454126`;
both original listing rows remain. RLS is enabled, anon/authenticated have no
table privileges, and service_role can read it. The security advisor reports
the expected informational "RLS enabled, no policies" notice for this
server-only table; no public access policy is needed. See
[Supabase RLS service access](https://supabase.com/docs/guides/database/postgres/row-level-security#bypassing-row-level-security).

Five targeted Node suites passed: SKU identity/lookup, listing API, export
formatting, listing form and batch helpers. The regression reproduces the
actual two-SKU error without a preference, resolves it with the persisted
choice, and checks the MF CSV, saved allocation identity and immutable retry.
Additional coverage retains method/marketplace/condition boundaries, existing
MF reuse, unknown mixed conditions, stale preferences and unchanged numeric
fallbacks. Focused ESLint, TypeScript and the production Next.js build passed.

A bounded read-only invocation of the actual shared data owner against
production confirms FBA `1071454126` and derived MF `MF-1071454126`, including
the source item's unspecified condition (both observed candidates are New).
This local data probe is not hosted authenticated UI verification; the local
admin-token credential was unavailable, so a full actual-handler export
preview was not invoked. No export or batch was created as a verification step.

## Deployment receipt

Schema/selection commit `ec682e7` and application commit `a33d7d23ddd3` are
pushed to `origin/main`. The documented AWS web workflow deployed
`mbop-web-task:266`, pinned to
`297464765814.dkr.ecr.us-west-2.amazonaws.com/mbop-web@sha256:83125eb1c35c5e76b898cc7ef6412e48f25186c9281e1aa9ca365b41afe5e194`.
The actual running task `ac9c8d075b2448d89bf6353c0d4c4748` reports that digest;
both build variables identify `a33d7d23ddd3`.

ECS reached steady state at 11:00:42 AM PST on December 20. The final
`scripts/aws-web-status.ps1` check reports COMPLETED, desired/running 1 and
pending 0, with a healthy load-balancer target. Scheduler/receipt task pins
remain 206 and ZFI purchases 195. Cloud/local flags are preserved. No scheduler
revision or schedule change was made. The release-specific ECR credential
file was removed and its absence verified.

Authenticated production browser verification remains unavailable. Browser
helper startup failed with Windows `os error 3`; the documented native
computer-use initialization also failed with `os error 2`. No browser session
or authentication bypass was attempted. Export regression, production-data
identity resolution, release build and AWS rollout health passed; a signed-in
visual check is not claimed.
