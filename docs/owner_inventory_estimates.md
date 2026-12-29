# Owner-approved provisional inventory valuations

The FBA acquisition-cost reconciliation report at `/fba/reported-valuation` retains owner-approved provisional USD inventory values separately from exact receipt layers, qualified acquisition FIFO, provider remainder and sales profitability. This evidence creates no purchase, source consumption, stock, condition or historical COGS changes. Report sections are not additive inventory totals or tax certification.

## Immutable approval and guarded application

`amazon_owner_inventory_estimates` stores the original authoritative snapshot identity, observed condition, complete quantity/state vector, provider update time, approved quantity and total, source alternatives/rationale, approval precision and private source hashes. The original approval is immutable. Exact replay is handled by the guarded private application procedure as a no-op; conflicting replay is rejected. Existing stale cost associations are preserved and fingerprinted, not counted again or silently overwritten. Current-snapshot recorded costs and eligible qualified FIFO prevent insertion.

The additive MBOP migration follows the canonical shared migration workflow. Test the actual retained cohort in disposable PostgreSQL before production rollback preview, guarded insertion, independent readback and replay. Private approvals, identifiers, financial manifests and detailed receipts remain local and outside Git and the web build context.

## Refresh and evidence changes

Refreshes preserve approval evidence rather than copying or rewriting it onto new stock. The read view compares current identity, total and all normalized quantity subtypes, observed condition and provider update time with the approval. Changed or ambiguous/missing observations, changed preexisting cost evidence, current recorded/qualified overlap or an explicit known-cohort invalidation withhold current eligibility. An authorized reviewer can append immutable evidence to `amazon_owner_inventory_estimate_invalidations` when retained movements establish a changed cohort even if quantities later return to the same values.

Matching observations do not prove unobserved receipt, return or replacement continuity. The report labels eligible values as carried owner estimates. It retains the original approved amount separately when current eligibility is withheld. Reserved, researching, unfulfillable and inbound subtypes are not added to total ownership or assigned invented source capacity.

## Verification

Run `ownerEstimates.test.mjs`, existing exact/qualified display regressions, the disposable `ownerEstimates.postgres.test.py` (synthetic or private actual fixture), and the production web build. Actual-cohort acceptance covers rollback, insertion, replay/immutability, full state and same-quantity return-cycle timestamp drift, unchanged refresh, known changes and cost overlap. Verify the live GET result and authenticated production report separately from local compilation. Use the web-only deployment workflow; no scheduler or provider request is required.

Inventory planning raw `inventory age snapshot date` can precede the report `snapshot-date` and capture timestamp. Read the separate 366–455 and 456-plus fields; blank is unknown. Age corroborates receipt windows, not acquisition date, source condition or recovery carrying basis. Recent recovered stock can retain older acquisition provenance.

## Verified release checkpoint

Migration `20261229230100` is applied and all shared migration versions reconcile. Disposable synthetic and actual-cohort PostgreSQL acceptance passed; the exact private production SQL passed rollback, apply, readback and repeated no-op application before production use. Production rollback preview persisted no records; guarded application and independent replay/readback verified the exact approved values. Protected sales-profitability, stock snapshots, existing cost layers and consumption hashes were unchanged.

Web283 serves source `55ea185b1bce`, pinned to `sha256:7bcecad4ebe476d0a44ad5577cec79702c683721f45e822a51724475b11ff51a`. ECS reached PRIMARY/COMPLETED with one running and zero pending, and the new ALB target was healthy. Task282-to283 comparison allowed only the image and two build-SHA fields. Scheduler pins, IAM, secrets and resources were unchanged; task-local registry authentication was removed after upload.

Authenticated production verification followed List on Amazon into the reconciliation report and verified every approved line, the separate estimate classification, approval/snapshot timestamps, rationale and exact total. Actual GET-handler verification separately agreed with production SQL readback. Existing exact/qualified display regressions and the production web build passed. No provider report, scheduler invocation, source allocation, stock mutation or recognized historical COGS change occurred. Private line-item decisions and receipts remain in Downloads.
