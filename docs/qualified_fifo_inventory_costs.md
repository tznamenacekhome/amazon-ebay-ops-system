# Qualified FIFO inventory acquisition costs

FBA acquisition cost reconciliation can retain a dated-source FIFO valuation separately from exact unsold receipt layers and provider-reported accounting remainder. It preserves source purchase condition, stock balances, purchase records, recognized sales costs and other financial amounts. A qualified value is not a serial-unit assignment, a currency conversion or tax certification.

## Evidence and source boundary

Review the complete retained movement population, dated canonical acquisition sources and exact shipment receipt/SKU/ASIN/FNSKU bridge. Preserve every raw correction and customer/vendor return. Explain zero-net inventory reclassifications and disposition-specific return/removal treatment; quantity closure alone is insufficient. Record the FIFO assumption, movement source hash, source chronology and the distinct source costs privately. Canonical purchase dates are date-only. The received-quantity observation timestamp is not a claim of exact physical arrival time.

The immutable evidence record stores remaining source quantities and original unit costs, the reviewed movement proof and assumptions. It does not create stock or reserve source capacity. Reviewed closure flags attest a separately audited manifest; the database does not reconstruct source files from those flags. Preserve gross historical recognized sales COGS separately from modeled gross FIFO sales cost. Return cost credits and disposal costs are distinct; never compare a net depletion figure directly to gross sales COGS or silently rewrite financial amounts.

## Guarded workflow

Use only the canonical MBOP shared migration workflow after reviewing the exact migration and reconciling the shared ledger. Before data application, verify the actual retained cohort in a disposable PostgreSQL database, then use a production rollback preview, guarded transaction, independent readback and exact replay preflight. Matching prior immutable evidence is a no-op; conflicting replay is rejected. Private source manifests and receipts remain outside Git and deployment build context.

Insertion requires the exact latest fully fulfillable US snapshot, positive original acquisition costs and exact received source identity, date/observation agreement, capacity, no duplicate source or active physical-layer overlap, and no conflicting merchant or included shipment claim. Unknown purchase condition remains unknown. The view rechecks current source/snapshot facts and later consumption/claims; changed evidence withholds the displayed value. Stale snapshots also withhold value. Earlier evidence conservatively blocks source reuse on another snapshot until an explicit reviewed supersession design is available.

## Entry point and validation

`/fba/reported-valuation` displays qualified FIFO costs separately from exact receipt costs and provider-reported values. These sections are not additive inventory totals. The API uses bounded pagination and fails closed rather than silently truncating evidence. Eligibility can change after another workflow records consumption; the evidence record itself is not a capacity lock shared by every writer.

Regression checks cover mixed original costs, amount/quantity closure, chronology forgery, conflicting source/shipment ownership, snapshot/source drift, later consumption, overlap/staleness, immutable evidence and replay conflicts. Run the existing exact receipt display tests, qualified FIFO tests, disposable PostgreSQL acceptance and web build. An actual locally executed GET handler against production data is distinct from authenticated production browser verification. Follow the normal web-only AWS release workflow and verify the stable task and user entry point; no scheduler or provider job is required.

## Verified release

The additive MBOP migration `20261228220600` is applied through the canonical shared migration workflow. The first attempt rolled back completely on a TEXT/UUID reference mismatch; production type inspection and corrected mixed-type synthetic/actual-cohort acceptance preceded the successful application. The pending migration was corrected before application; no applied migration was changed.

Web task282 serves code `7888812e8ac1`, pinned to image `sha256:8f08f7bf08718ee9dbe94b03a91a2e6828428a30ceffd9f96cc2da3bfeca778b`. ECS reported PRIMARY/COMPLETED, one running and zero pending; the new ALB target was healthy. Comparison with task281 allowed only the web image and two build-SHA fields. Scheduler pins, IAM, secrets and resources were preserved. Temporary ECR authentication was removed after upload; the preexisting Docker configuration was not changed.

Actual-cohort disposable PostgreSQL acceptance, live rollback preview, guarded evidence insertion, independent readback, replay preflight and actual GET-handler checks passed. Authenticated production browser verification followed List on Amazon to the acquisition-cost reconciliation report and confirmed the separate qualified FIFO section, source snapshot, assumptions and gross-cost comparison. No provider report, sync, scheduler run, stock change, purchase-condition change or recognized financial adjustment was made by this release. Detailed identities, quantities, amounts and residuals remain in private local receipts.

## Bounded interval and association revalidation

A later closed replenishment interval can be valued only after earlier stock is proved exhausted before that interval. Preserve the earlier receipt/sale proof separately, and compare modeled gross cost to recognized sales only for the same interval. For exact shipment receipt corrections, record positive receipts and the uniquely linked negative correction separately; net receipt quantity is not a physical disposal. Distinct dated source costs remain distinct, rather than copying a provider average.

A stale existing cost layer may need only state/snapshot association revalidation. Guard its complete prior row and the exact current snapshot, source/receipt chronology, absence of competing claims and protected source/financial/physical facts. Preserve its quantity, unit/total cost, source, method and prior provenance; append the reviewed revalidation audit. Test rollback, repeated-apply rejection and read-only replay. This is not another cost insertion or a change to physical stock.

Display coverage remains explicit: the qualified report lists immutable qualified FIFO evidence and exact receipt layers separately. Legacy `fifo_verified_receipt_ledger` associations are not reclassified merely to make them appear there. Dashboard inventory reads separately derived `inventory_positions`; correcting a layer association does not automatically recalculate that dashboard. Private coverage receipts distinguish these backend associations from actual display/valuation integration, and no report total is silently certified from them.

Further bounded data-only cohorts passed actual mixed-schema PostgreSQL acceptance, production rollback previews, guarded application and independent readback/replay. The refreshed signed-in production report also displayed the updated qualified evidence using the unchanged deployed web build. Existing deployed web code serves qualified evidence without a new build, schema change, scheduler invocation or provider request. Private residuals identify unresolved source bridges, return/disposal treatment and stock-timing discrepancies without inventing costs or assigning a blanket average.
