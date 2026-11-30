# Listing and sourcing UI release — November 29, 2026

## Changes

- MF listing confirmation displays the saved game title above ASIN, source order
  and condition. New export snapshots retain the catalog title when the purchase
  title is missing.
- MF Mark listed respects post-export Prep Queue deselection and reduced
  quantities, bounded by the exported allocation's unlisted/untransferred units.
  Unchecked units remain Received for a later batch. Original CSVs stay immutable;
  redownload does not require a batch date or regenerate the export.
- New listing selections start with a blank InventoryLab date/time. Save/export
  may precede the InventoryLab import. Enter the actual InventoryLab batch
  date/time after import, before confirming Mark listed. Existing saved dates
  are preserved; new selections and method changes clear the input.
- Closest Excluded's Sourcing run picker includes Flipmine batches by sheet name,
  import date and status. It uses existing source-tab membership, including reused
  evaluations, before counts/limits, preserving normal global ranking and guards.
- Closest Excluded exposes Wait for sell-through and Purchased/Offer Made using
  the existing backend action handlers. Buy List uses the same Purchased/Offer
  Made label. Successful actions remove affected rows and refresh backend counts;
  the selection/busy protections remain intact.

No matching, purchasing eligibility, profitability, demand, fees, provider
priorities, quotas, cache TTLs, schedules or worker commands change. No marketplace
purchase, offer or listing submission is performed by this release.

## Database migration

`20261130012723_mbop_defer_inventorylab_batch_date.sql` allows null
`amazon_listing_batches.il_batch_local` before listing. A new constraint requires
the date on partially listed/completed MF batches. The existing save RPC retains
source locks, eligibility checks, immutable export behavior and transactional
snapshot persistence while permitting an unset date. Completion retains its
required date/time check. Existing rows and applied migrations are unchanged;
there is no data backfill or permission expansion.

Apply only after verifying project `froeucjkcepuhgwisped`, reconciling the full
shared migration ledger, checking capacity and confirming the dry run contains
only this migration. Migration precedes web rollout. Scheduler189 is compatible
with this additive change and needs no new image/reference.

## Scope preservation

Built from an isolated checkout of main527cb97 with only the 15 approved source,
test and migration files copied in. Existing Original Xbox policy changes and
their tests/fixtures, demand-policy notes and historical investigation artifacts
remain in the operator's checkout and are excluded from the release. Original
dirty/untracked file hashes were saved before integration.

## Verification

Release checks cover the actual form's blank default/export controls, retained
dates, MF selection/quantity bounds, API validation, immutable CSVs, exact batch
filtering and counts including reused evaluation membership, existing listing
action suppression, and TypeScript compilation. Disposable PostgreSQL tests
exercise date-less export followed by required-date completion, unselected
inventory exported in a later batch, retries, atomic rollback and receipt/cost
preservation. No test inventory is created in production.

An existing unrelated Flipmine route test harness cannot resolve `./outcomes`;
the same failure was reproduced in clean baseline527cb97 before this release.
The presentation/outcome and actual Opportunities API tests are run separately.

Production preflight: AWS297464765814/us-west-2, web240 stable and healthy,
worker189,21 schedules. Final gate totals, migration reconciliation and deployed
web revision/image will be appended after observation. Browser verification is
read-only: do not export, mark listed, purchase, offer or change candidate state
while checking the deployed screens.

Release gates passed in the isolated checkout:11 Node suites, TypeScript
compilation and10 disposable PostgreSQL tests. Browser verification attempts
failed before navigation: Browser Use returned `CreateProcessWithLogonW failed:2`
and the Windows fallback's trusted Node kernel exited during initialization.
Neither path was used to mutate production data. Authenticated UI verification
remains a stated limitation; ECS and database verification proceed independently.

## Observed deployment

Committed and pushed to main. Application runtime `2dec3dcc9f59` is deployed as
web241, image
`sha256:fa97270c41f38e1783dead2548af0352c0b1497f225b142c2ccd1395fcb6f5d8`.
The normal web Docker build compiled successfully, passed TypeScript and generated
all48 static pages. ECS reached COMPLETED with desired/running1/1 and pending0;
the new task's ALB target is healthy. The old target was draining at receipt time
and no old task remained running. Public `/sourcing` correctly returned302 to
Cognito; this verifies the authentication boundary, not an authenticated UI flow.

The exact committed migration was applied through the documented linked workflow.
All56 shared migration versions reconcile. Production metadata verifies nullable
pre-listing dates, a validated MF completed-date constraint, zero existing invalid
completed MF batches, and no anonymous/authenticated access to the save RPC.
Database capacity guard passed with about13.4GB filesystem headroom and1.49GB
available RAM. No production test batch, listing or candidate action was created.

All21 schedules match the pre-release snapshot exactly; worker189 is unchanged.
The web task definition matches web240 except for image/build-SHA fields. Quotas,
permissions, networking, cloud flags and other environment settings are preserved.
Temporary ECR authentication was deleted after publishing. Every unrelated dirty
and untracked file was verified byte-for-byte during main integration.

Machine-readable evidence: `listing_sourcing_ui_release_receipt_2026-11-29.json`.
Browser runtime failure and the unchanged baseline test-loader failure remain the
explicit verification limits. Refresh the deployed app to load the new UI.

Rollback consideration: once a date-less export exists, restoring web240 would
reintroduce its assumption that every saved batch has a date. Prefer a forward
fix or preserve the new nullable-date UI handling. Do not revert the shared
migration ledger or invent dates to make the old UI accept new rows.
