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
