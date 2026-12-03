# Closeout deployment - December 3, 2026

Runtime commit: **fd91bf243aaa2cda5e66b42145e89b41a0b254f4**.
This deployment supersedes the undeployed status in the dated
[repository closeout](repository_closeout_2026-12-03.md).

## Deployment

AWS account 297464765814, us-west-2, cluster mbop-cluster1.

| Target | Previous revision | Deployed revision |
|---|---:|---:|
| Web service | 246 | 247 |
| Main sourcing / Flipmine recovery worker | 195 | 197 |
| Wholesale worker | 167 | 196 |

Immutable images:

- Web: `mbop-web@sha256:d08e141dc043e1e94c95e2145f0d63ccbe2b11c0c6002a84722a9cf6f387b206`.
- Worker: `mbop-scheduler@sha256:1a03ccf47be02e536f0444e81c7ef86bee4c5ec89a7f87a23343aa4386de5080`.

The normal deploy scripts built, pushed and registered the images. Ignored
wrappers used a temporary Docker auth directory to avoid the local credential
helper failure; they retained the scripts' deployment behavior and clean-checkout
guard. Worker 196 preserves the wholesale 167 configuration. Worker 197 preserves
the main 195 configuration. Both definitions were compared against their bases:
only the image changed. Registering wholesale first and main second leaves the
correct sourcing configuration as the latest family revision for manual work.

Exactly three schedule targets changed: `mbop-sourcing-catalog` and
`mbop-keepa-catalog-priority` to 197; `mbop-wholesale-email-ingestion` to 196.
All 21 schedules were compared with the baseline; the other 18 remained unchanged.
Commands, timing, permissions and network settings were preserved. The web
definition also matched its baseline except for image/build identifiers, including
the unchanged ZFI purchase-worker pin at 195. No running worker was stopped.

## Behavior and boundaries

Shared platform policy v4 now excludes original Xbox in sourcing and wholesale,
including early provider-enrichment exclusions and stale purchasing actions.
Xbox 360, Xbox One and Xbox Series X/S remain eligible. Existing manual decisions,
holds and evaluation history were not rewritten.

The proposed low-demand rule remains unimplemented. Buyer OAuth preparation is
manual tooling only: no login, consent, entitlement request, credential replacement
or GraphQL writer activation occurred. The expanded support request remains
unsubmitted. Existing Trading integrations and API capacity settings remain intact.
The already-applied December 2 catalog index migration was not reapplied; its
59-entry matching migration ledger and query timings are historical evidence in
the [repair receipt](catalog_checkpoint_index_repair_2026-12-02.md).

No import, sourcing run, historical replay, purchase, bid or offer was initiated.
Listing photographs were not downloaded, inspected or analyzed.

## Verification

- Exact Linux worker image: **19/19 offline policy regressions passed**, with
  networking disabled. Tests mounted read-only from this commit covered original
  Xbox aliases, early exclusion, modern Xbox generations and existing platform
  safeguards.
- Web production Docker build passed, including Next.js compilation, TypeScript
  checking and generation of all 48 static pages. Existing dependency-audit
  warnings were not changed by this deployment; lockfiles were preserved.
- Pre-deployment checkpoint checks: **36 Python tests**, three affected API test
  files, **118 Python/server policy parity cases**, and TypeScript passed. These
  totals overlap the 19 container tests; they are not additive unique test counts.
- At **8:27 a.m. PST December 3**, ECS reported rollout **COMPLETED**, desired/running
  **1/1**, pending **0**, with the new revision 247 task's ALB target **healthy**.
- Authenticated Chrome verification at the production hostname displayed build
  `fd91bf243aaa` on Sourcing and Wholesale. Sourcing loaded three Buy List rows,
  including an Xbox One listing, plus Flipmine progress and quota data. The latest
  displayed import was Sheet6: 60 evaluated, zero remaining, Complete, eight in
  Closest Excluded. Wholesale loaded its 1,132-product supplier list and zero
  Ready to Review rows. These are bounded presentation observations, not a fresh
  reconciliation of all imports or evaluations.
- Browser tab automation was unavailable; native Chrome keyboard navigation
  supported the checks above. Native click geometry was unavailable, so the
  Closest Excluded subview and purchasing actions were not exercised. No new full
  scheduled worker cycle or live provider lookup was launched to test this release.

## Rollback references

If rollback is necessary, restore web service revision 246, the two main worker
schedule targets to 195, and wholesale to 167. Also account for manual sourcing's
latest-family selection when restoring its worker image. No rollback was performed.
