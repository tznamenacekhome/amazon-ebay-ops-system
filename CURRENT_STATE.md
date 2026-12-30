# CURRENT_STATE.md

Catalog headroom pauses are now bounded per invocation; sourcing-only worker219
passed a quota-free deployed smoke. The stopped December30 child receipt was
reconciled without changing saved checkpoints. Normal Browse reserve blocked
recovery; next natural-run validation is pending. See
`docs/sourcing_headroom_retry_bound_2026-12-30.md`.

Owner-approved provisional inventory valuations remain separate from acquisitions,
physical cost layers and sales COGS. Immutable approval/state evidence survives
refresh while changed cohorts or cost overlap withhold current eligibility.
See `docs/owner_inventory_estimates.md`.


Further bounded data-only FIFO evidence uses closed replenishment intervals and
shipment-specific receipt corrections. Existing positive layer state/snapshot
associations can be revalidated without changing cost or physical stock; legacy
reporting and dashboard-display limitations remain explicit. See
`docs/qualified_fifo_inventory_costs.md` and private local residual receipts.

Qualified dated-source FIFO inventory values are kept separate from exact receipt
cost layers, provider remainder and recognized financial amounts. Current source
claims and snapshot drift withhold eligibility; unknown condition and physical
balances are preserved. See `docs/qualified_fifo_inventory_costs.md`.

Owner-approved comparable sale-cost estimates retain explicit identity/source
uncertainty and original provider facts. They create no acquisition/source
allocation or stock changes; already-positive sibling costs remain protected.
See `docs/amazon_cost_coverage.md`.


Further actual FBA costs are projected only for exact later receipts proven
unspent after older stock closes. They remain separate from FIFO valuation;
source conditions, physical stock and sales stay unchanged. See
`docs/exact_unsold_fba_cost_recovery.md`.


A further exact unsold FBA subset retains distinct purchase costs after netting
shipment-specific receipt corrections. Zero-net sources remain excluded evidence;
physical/source/consumption records and canonical cost basis remain unchanged.
See `docs/exact_unsold_fba_cost_recovery.md`.


Closed two-unit recovery pools now preserve original expenses/statuses and
resolve only exact documented zero incremental resale costs, without inventing
serial assignments or changing stock. Immutable source/receipt evidence and
cross-proof capacity guards coexist with the single-unit recovery mechanism.
See `docs/amazon_cost_coverage.md`.


Exact provider-documented recovery resales can retain zero incremental COGS
without implying free acquisition, conditional on preserving the original
recognized expense. Known-zero coverage is separate from positive costs,
estimates and unresolved rows; see `docs/amazon_cost_coverage.md`.


Manual existing-inventory intake can retain an explicitly user-authorized
comparable cost estimate using existing override and structured audit metadata,
while original unknown acquisition facts and all stock balances remain intact.
See `docs/amazon_cost_coverage.md` for estimate-versus-recorded-cost coverage.


Documented cross-currency acquisition costs can now be retained as detached,
immutable conversion-pending evidence. They remain separate from canonical
COGS/net-profit coverage and create no stock consumption or FX conversion.
See `docs/amazon_cost_coverage.md`.


User-authorized sale costs now retain documented-versus-estimated provenance and
guarded canonical profitability integration. See `docs/amazon_cost_coverage.md`.
This path creates no acquisition supply or inventory consumption. Synthetic
PostgreSQL regression covers legacy US scope, positive costs and replay.


## Cost-first Amazon reconciliation (2026-12-28)

Supported sale COGS and owned-inventory cost coverage are primary; physical
purchase lineage remains separately labeled. The current assessment distinguishes
positive recorded amounts, provider-reported values, documented genuine zero,
return/currency reviews and missing costs. Receiving/prep and non-Amazon stock are
kept separate from FBA/MF balances. Historical endpoints and expiring ledger gaps
remain explicit; original source values are preserved. No accounting method or
stock balance changed. See [cost coverage and reconciliation](docs/amazon_cost_coverage.md).


## Historical sale identity and valuation-proxy review (2026-12-28)

Exact identity is reviewed independently of cost differences. A narrowly guarded
pre-snapshot legacy valuation-proxy correction requires original acquisition-log
money and quantity, exact provider sale/lot evidence, complete retained FIFO,
whole-source closure and consistency with all existing allocations. Manual and
already purchase-linked costs remain protected. Both scoped migrations have
passed isolated tests, retained-cohort acceptance, production rollback/apply,
independent preserved-fact comparisons and no-op replay. The metadata-only
complete-FIFO path preserves all recognized financials and physical quantities.
No web/worker deployment or provider job was required. Private receipts stay local;
see [guards and checks](docs/sale_acquisition_links.md).
A later bounded read-only audit distinguished stored condition from original
condition proof and isolated unresolved negative/blank-date provider lot history.
It established no new safe correction; exact evidence queues remain private.


## FBA acquisition-lot evidence workflow (2026-12-27)

The additive workflow corroborates existing accounting purchase references
with complete Listed/Archived provider lot provenance and strict global capacity,
identity, date and cost guards. A separate source corroboration path uses real
purchase or non-eBay records with a known received quantity, exact global closing and preserved
unknown condition without new consumption. It cannot change stock, source purchases, consumed
quantities or recognized financial amounts. Production rollback/apply/replay and independent preserved-fact checks passed.
Private proof, coverage and residual queues remain local; no tax or physical-receipt
completeness is claimed. See [evidence boundaries and checks](docs/sale_acquisition_links.md).

## Durable MF accounting lineage (2026-12-27)

The additive accounting-link workflow preserves immutable shipments, original
source condition, recognized costs and physical balances. It distinguishes
real purchase links, unknown purchase condition, documented openings and
historical SKU aliases. Supply conflicts remain separate review cases.
See [guards and validation](docs/sale_acquisition_links.md).

## Sales acquisition-lineage audit (2026-12-27)

Positive cost, exact purchase identity, acquisition condition and source-unit
ownership are audited separately. Sold/refunded/returned, replacement, MCF and
provider-reported history remain distinct. The natural inventory refresh was
used without duplication; later movement gaps were not inferred. Private
baseline and priorities stay local. See [phased audit workflow](docs/sales_acquisition_lineage_audit.md).

## Exact unsold FBA cost recovery (2026-12-27)

A bounded cost-only recovery records exact existing purchase/shipment receipt
costs without changing physical quantities, source condition or sales financials.
The FBA valuation entry point distinguishes these recorded cost layers from
provider-reported remaining values and flags stale snapshot coverage. Web281
(source `8b097fb76eab`) is stable and ALB-healthy; both guarded data batches
passed rollback, apply, no-op replay and independent verification. A separate
metadata-only revalidation corrected stale cost-layer states while preserving
all existing financial values and physical quantities. Private
manifests and residuals remain local. See [evidence policy and verification](docs/exact_unsold_fba_cost_recovery.md).

## Tracked unknown purchase-condition replay (2026-12-27)

Purchase-ingestion hourly/catch-up schedules use worker218, source `b6150c649a49`,
with their worker214 configuration preserved except image. Exact transaction
condition metadata can retry within normal fetched orders even after tracking
is complete; known/receiving conditions and purchase financial/tracking fields
remain protected. The additive metadata RPC migration is applied and verified.
All other schedules/services are unchanged. Natural-run validation is pending;
no provider smoke call or broad backfill was performed.
See [scope, tests and deployment evidence](docs/tracked_purchase_condition_replay.md).

## FBA age normalization release (2026-12-27)

Web277 serves source `c69e63a64cd0`; ECS reports a stable completed deployment.
The release maps complete US split age buckets to the existing oldest
age total, preserves legacy marketplaces and distinguishes unknown data from
zero. The advisor/page retain mixed-stock unit totals and identify incomplete
age data. Scheduled worker216 and manual worker217 preserve their respective
prior configurations except image; unrelated task pins are unchanged.
The read-only ECS replay recovered 55 units from ten saved raw snapshots in
memory, with zero database writes and zero Amazon requests. The historical
December 25 repair (ten positive totals and 956 false-zero records) remains
unapplied pending separate approval. See [deployment evidence and limits](docs/aws/RELEASE_2026-12-27_FBA_AGE_NORMALIZATION.md)
and [recovery plan](docs/fba_inventory_age_normalization_2026-12-26.md).

## Remaining workflow release (2026-12-24)

FBA/MF exports now generate bounded, repeatable identifiers when no reusable
method-scoped identity exists, validate known listing collisions, and preserve
frozen CSVs. MF derivation can use a unique latest shipped FBA sale; FBA
ambiguities still require review. The new local Return Needed disposition
selects eBay and returns an item to Receiving without verifying receipt.
Receiving respects a saved eBay destination. The additive service-role-only
function migration is applied and the shared ledger reconciled.
See the [deployment receipt](docs/aws/RELEASE_2026-12-24_REMAINING_WORKFLOWS.md)
for exact live release identity and verification limits. The GOFO correction
was already applied; its committed SQL is audit evidence, not a new backfill.

## Sourcing options and recovery release (2026-12-24)

Sourcing feature checkpoint: web269 and worker210, source `e12f245738e0`.
All qualifying eBay listing/variation options are retained and grouped by ASIN,
including after sorting. ASIN-level compaction is retired. Catalog and saved
Flipmine recovery schedules, plus manual sourcing/Flipmine launches, use worker210.
Operator decisions and business/matching rules remain authoritative.

December 22–24 recovery fixes persist missing retry deadlines, stop redundant
outer catalog passes, reconcile fully resolved paused parents before rollover,
and report blocked coverage as a failed process. Sourcing links request the
operator's preferred Amazon `/dp/` fallback layout. These changes require no
schema migration. See [release and verification](docs/sourcing_all_listing_options_2026-12-24.md)
and [resolved-parent incident](docs/sourcing_resolved_parent_recovery_2026-12-24.md).

The three restored options were subsequently marked Purchased/Offer Made and
are now Purchased Pending Match, not Buy List. Fourteen protected historical
rows were not reopened. The live Buy List was empty at browser verification;
shared grouping/sorting was verified in Watchlist. Documentation is dated
evidence; inspect live data before reporting current counts or run status.

## Deferred MF MSKU reconciliation deployed (2026-11-10)

Web214 serves `729757acdb4b` with the MSKU-free Mark listed form. Physical stock
can be confirmed before its Amazon SKU is known; pending units retain cost and
purchase lineage and remain visible in MF Inventory. Successful existing MF
syncs reconcile only unique, current, matching ASIN/condition offers. Duplicate
completion and opening overlap protections remain active. Migration, five
isolated transaction tests, focused lint, build and stable ECS rollout passed.
Browser verification remains incomplete due to native current-URL detection.
See [workflow and deployment](docs/MF_DEFERRED_MSKU.md).

## Non-eBay receipt intake (2026-11-09)

The private receipt bucket and initial workflow are deployed (web212, worker164).
Draft review now supports ASIN/sell-price matching from existing Amazon records,
automatic backend landed costs, and packing/handling charges without creating
fee inventory. Platform, condition, currency and the acknowledgment checkbox are
removed from the review form. Follow-up migration and web deployment are being
verified. See [workflow, validation and activation](docs/NON_EBAY_PURCHASE_INTAKE.md).

## Sourcing request recovery deployed (2026-10-23)

Web revision 189 serves application commit `12e16c0e5d8c`; receipt commit
`e0c77e2` records the completed rollout. Sourcing resource/cache reads retry once
on transport/body interruption; session redirects, 401 and HTML responses show
sign-in/reconnect guidance. Single and bulk review saves are never automatically
replayed. After an uncertain save, reload and inspect the opportunity before
retrying; earlier rows in a bulk action may already have saved.

Failed freshness probes retain loaded data; a first background failure with an
established version is suppressed, while repeated/initial failures show a
warning. These cached rows do not prove current freshness. See the
[sourcing architecture](docs/MBOP_Sourcing_Workspace_Architecture.md) and
[operator recovery procedure](docs/aws/MBOP_AWS_OPERATIONS_RUNBOOK.md).
Transport/cache/review tests, lint and production builds passed. Authenticated
browser verification covered reload, Buy List, Coverage Cycle and Closest
Excluded; expired-session/lost-save failures were controlled tests, not injected
into production. [Release and validation receipt](docs/aws/RELEASE_2026-10-23_SOURCING_RECOVERY.md).

## Wholesale ASIN discovery for eBay sourcing (2026-10-04)

Eligible ASINs selected by wholesale matching now join the existing unified
sourcing coverage queue at catalog priority. The admission path requires a
compatible selected candidate, current shared `new_new` eligibility for the
configured seller/marketplace, no active product classification, and no sourcing
block. Duplicate ASINs retain their normal priority/economics and gain supplier
provenance. Fresh New-condition restrictions suppress every sourcing source and
dismiss only unpurchased open opportunities with history retained. The read-only
production baseline was 847 selected ASINs, 846 eligible, 605 already covered,
and 241 net new. See `docs/WHOLESALE_TO_SOURCING_ASIN_DISCOVERY.md`.

The production migration is applied and scheduler revision 123 is enabled from
`c0d4ccf64c28`. A zero-call activation added 76 ASINs after all normal sourcing
controls and attached wholesale provenance to 679 active-cycle rows. Of 544
fresh restricted ASINs, zero remain pending/retryable. The bounded one-ASIN
search attempt made zero calls because live Browse usage was already 5,060 of
5,000; the existing quota guard stopped normally until the 07:00 UTC reset.
An auto-deleting one-ASIN/eight-call retry is scheduled for 07:02 UTC, ahead of
the normal 07:10 UTC sourcing run.

## Royal downstream pipeline (2026-10-04)

- Matching capacity is shared across active Royal import runs, and duplicate
  queued products reuse a fresh identity match without repeating provider calls.
- Terminal matching results create or refresh wholesale opportunities, while
  new supplier observations and refreshed Keepa/fee evidence request evaluation.
- The Royal scheduler performs bounded one-time Keepa hydration for selected
  ASINs, missing-only Product Fees estimates, and requested economics evaluation.
- Same-identity duplicate price/availability rows use the later row and retain
  `duplicate_price_superseded` source-row audit evidence.
- A retained source can be replayed through a newer parser as an append-only,
  idempotent same-date revision while preserving its original SHA-256.

## Royal wholesale full matching completed (2026-10-03)

Production enrichment run `0cd817ff-accd-4399-bda5-3dd965e85e1e` completed all
1,013 previously unprocessed/unmatched products from Royal import
`31d4a7dc-5c5f-4141-881a-bef3cea365a6`, with no exhausted errors. Final import
classification is 768 matched, 128 identity review, 102 fully restricted, 49
explicit non-NA, and three no-candidate products. The 768 matches resolve to 762
unique selected ASINs. Catalog identity hydration now uses Amazon's supported
20-ASIN identifier search batches, with exact-item fallback only when Amazon
omits a requested ASIN; focused wholesale tests pass. Commit `383658b` is on
`main`. An explicit, resumable one-time Keepa lookup was started for the 762
ASINs without adding them to recurring `catalog_priority`; the worker preserves
the 150-token weekend reserve and records progress in
`tmp/wholesale_keepa_once_state.json`.

## Wholesale Phase 3B refinement (2026-10-03)

The production schema now supports the simplified Ready to Review / Order List / Full Import workflow, list-date-aware full-import auditing, human candidate discovery evidence, reason-specific pass snapshots, conditional resurfacing, and persistent reversible non-NA classifications. The B0F2NZ8LKV diagnostic is resolved through the general exact-UPC compatibility path; Amazon returned `NOT_ELIGIBLE` for `new_new`, and the product is now `restricted_no_eligible`. Bounded run `a70d2442-e0d7-4f10-bfb9-ea2ae47cbc47` processed 25 Royal products with 18 matches, 3 identity reviews, 4 restricted results, and no errors. One real opportunity is Ready to Review on the 90-day ROI basis. Scheduler revision 110 and web revision 172 are stable. The web follow-up cancels overlapping Full Import filter requests, rejects stale responses, keeps controls mounted during updates, and reduces database response payloads. Initial production browser verification confirmed all 1,050 accepted Royal rows, combined-match evidence, the B0 restriction, the empty draft Order List, and no console warnings or errors. See [Phase 3B refinement](docs/WHOLESALE_PHASE3B_REFINEMENT.md).

## Wholesale Phases 1-3B live in production (2026-10-03)

The supplier catalog/import/history foundation is implemented and tested against
Royal's actual September 9 workbook: 1,051 source products, one USED skip,
1,050 accepted products, 17 identifier warnings retained without repair.
Disposable PostgreSQL verifies exact reimport, revisions, history and absence.
All three additive migrations are applied to linked project `froeucjkcepuhgwisped`.
The real 2026-09-09 Royal list created 1,050 products and observations. Scheduler
revision 109 contains the workers and all 20 schedules target it; web revision
169 serves commit `695a4335c71e`. A bounded 10-product production run completed:
6 matches, 1 identity review, 2 fully restricted results, and one previously
completed item. Two exact fee estimates were cached and ten opportunities were
evaluated. All remain in the pending/incomplete queue because the bounded cache
evidence does not support a qualified actionable opportunity; no purchase order
or draft commitment was created. Authenticated browser verification passed for
Purchases, Receiving, Send to Amazon, the wholesale queue, the Phase 3B focused
evaluation workspace, and candidate comparison, with no browser console errors.
See [Phase 3B implementation and deployment record](docs/WHOLESALE_PHASE3B.md).

## Weekend Keepa reserve deployed (2026-09-19)

Scheduler revision 104 runs commit `14c0f42d0063` for the ongoing
`keepa-catalog-priority` schedule. Saturday and Sunday are determined in
`America/Los_Angeles`; the catalog cycle protects 150 tokens for a lightweight
Send to Amazon refresh of 150 ASINs. Monday through Friday use a zero reserve.
The offer-enriched cycle now budgets 12 tokens per ASIN from production usage.
The schedule remains enabled at `rate(30 minutes)`. Production run
`fa4506d6-ed6a-4b6b-b35d-b94f4bd2dd1c` saw 62 tokens, applied the 150-token
reserve, spent zero tokens, left cycle progress unchanged, and exited `ok`.
[Deployment evidence](docs/KEEPA_WEEKEND_RESERVE_2026-09-19.md).

## FBA pricing refresh made lightweight (2026-09-19)

Commit `50bd6d179b5f` is active in scheduler task definition 103. The previous
FBA pricing run was stopped after live-offer requests exhausted the available
Keepa tokens; its telemetry was closed as cancelled/failed. The replacement
run `2a03d374-8cb7-4ec8-ad86-0f9eef84030e` completed successfully in 1,472.899
seconds. It refreshed lightweight pricing statistics for all 115 eligible ASINs
and cached 111 Amazon fee estimates with no job error. Future `Update Pricing`
clicks use lightweight Keepa statistics by default; live-offer enrichment is
available only through an explicit diagnostic command option. No scheduler
cadence, shipment state, purchase history, or inventory workflow data changed.
[Deployment evidence](docs/FBA_PRICING_REFRESH_2026-09-19.md).

## Web161 and ZFI P&L repair deployed (2026-09-19)

Commit `36a248a1e5f1` is active on web161 and scheduler100/101/102. Web161 is
stable with one healthy target; the Due by Saturday production RPC returns 13
units / $273.07 through 9/19 and rolls to 18 units / $400.17 through 9/26 on
9/20. Exactly seven of 20 schedules moved to the new scheduler image; cadence
and all non-target configuration are unchanged. A bounded finance refresh,
profitability recalculation, and ZFI push all exited zero. The new row generated
at `2026-09-19T19:12:16.650797Z` reports 134 current-month shipped units,
$5,681.38 revenue, $1,089.50 marketplace fees, $548.27 FBA fulfillment, null
labels/COGS/refunds/gross profit/net profit, and $103.25 diagnostic observed
refunds. Historical source samples are unchanged; refreshed COGS consumption was
limited to September orders. [Release evidence](docs/RELEASE_2026-09-19_WEB161_ZFI_PNL.md).

## ZFI current-month completeness repair (2026-09-19, implementation history)

A read-only production audit found that pending rows nullified shipped revenue,
and stale Transactions fallback fees could be added to legacy Finance API fees.
The local repair selects shipped, non-replacement management rows, makes FBA and
label completeness independent, and chooses one sale-fee lifecycle/source while
excluding refund fee credits. September 1-18 shipped gross sales are $5,506.59;
after bounded profitability recalculation the audited fee totals are expected to
be $1,056.08 marketplace fees and $533.84 FBA fulfillment. COGS, one MFN label,
authoritative refunds, gross profit, and net profit remain null for documented
source gaps. At audit time no migration, production write, deployment, ZFI push,
or cadence change had been performed; the deployment entry above supersedes that
local status. [Audit and continuation](docs/ZFI_MANAGEMENT_PNL_COMPLETENESS_2026-09-18.md).

## Receiving dismissal fix and order receipt (2026-09-18)

Web160 (`7e385e96f2c4`) is stable with its exact target healthy. Cancel, X and
Escape discard receiving drafts and suppress automatic reopening for an unchanged
search, including missing-ASIN and delayed-scan cases. Regression and tracking
scan tests plus the production build pass; browser interaction was unavailable.
Order `23-15127-96456` was received through the normal API: one unit, ASIN
`B07RP42TMG`, sell price 34.98, acquisition cost unchanged at 13.99. The receipt
note records the shared package with `11-15144-05293`. Scheduler cadence is
unchanged. [Evidence and validation](docs/receiving_dismissal_2026-09-18.md).

## ZFI v3 deployed and verified (2026-09-18)

Publisher commit `0c94d3fb0b41` is deployed on scheduler 97/98/99; web159 is unchanged. A publisher-only ECS task exited zero and the latest ZFI v3 row was read back at `2026-09-18T14:18:10.960144Z`. All 20 schedules were compared; only seven task references changed, with cadence unchanged. Current-month scope is September 1?18 Pacific, 145 units. Observed refunds are 103.25 diagnostic-only; refund/net-profit and other incomplete management totals remain null with warnings. A complete sample confirms 8.40 marketplace fees, 8.70 FBA fulfillment and zero labels. No MBOP source writes; bounded historical source hashes unchanged. 53 tests pass. [Deployment and exact values](docs/ZFI_V3_DEPLOYMENT_2026-09-18.md).

## ZFI calendar-month contract refinement (2026-09-17, local implementation)

Publisher v3 adds true business-local calendar-month facts, matching YTD
management detail, and independent verified Veeqo shipping-label totals. Existing
30d/90d/YTD trend fields and scheduler wiring remain. Sales stay in their original
period; observed seller refunds follow processing dates. Complete refund totals
and management net profit intentionally remain null: the order-scoped importer
has no period coverage certificate and legacy event IDs can collapse repeated
equal refunds. Validation passed: 20 publisher/management contract tests, 19 refund-economics
tests, 8 finance-archive tests and 5 scheduler-diagnostics tests (52 total).
No migration, production deployment, live sync or ZFI push was run.
See [contract, definitions and limitations](docs/ZFI_INTEGRATION.md#calendar-month-management-contract-2026-09-17).

## Sourcing matching closeout completed — 2026-09-14

Phase 3 is active on sourcing scheduler93 from `a2247102a9e6`; web151 is unchanged. The authorized 30-day cohort contained 50,239 rows; 31,455 were evaluated and 28,013 guarded writes reconciled. Explicit human review and protected lifecycle/history were excluded; protected/stale rows skipped. Protected rows touched, reviewed rows overwritten, historical review rewrites, provider searches launched by closeout and marketplace writes are all zero. All 20 schedules preserve configuration except the sourcing revision. [Final counts and verification](docs/sourcing_matching_30_day_reprocess_2026-09-13.md); [feature/runbook](docs/SOURCING_MATCHING_CURRENT_STATE.md).

The earlier shadow-only/blocked entries below are historical and superseded by the final authorized closeout. Descriptive title ambiguity remains an ordinary feedback limitation, not a reason to reopen this completed bounded task.

## Inventory hold guard repaired; fresh routing safety blocked deployment

Legacy inventory snoozes now protect every listing of the ASIN and use existing sell-through release semantics with atomically guarded purchase/FBA pipeline inputs. Validation: 59 existing guard checks, the repaired legacy regression and 24 hold-scope checks; 170 Python tests, 257 API/RPC calls, 1,609 unchanged defaults; strict 12/12 Tier A, 15/15 curated positives, all 3 adjudicated and 18 curated negatives preserved. Fresh capture: 529 rows (28 Buy List / 50 of 129 Closest Excluded / 2 Business Excluded). The provisional dry run would incorrectly establish core-game conflicts from added wording for FIFA 23 / PS5 and Madden NFL 12 / Wii. Stopped before deployment/refresh; matcher changes were prohibited and none made. Eight dry-run protected rows, zero production writes. [Evidence and exact continuation](docs/sourcing_phase3_final_deployment_2026-09-13.md). Phase 3 remains incomplete; earlier sections below are historical.

## Numeric guard passed; legacy inventory protection failed

The numeric/timestamp/JSON canonicalization repair passes 59 disposable guard checks. A separate regression proves that the guard writes another listing despite a same-ASIN legacy inventory hold (`roi_snoozed` plus `raw_action_context.actionType=inventory_snooze`), which the production scorer treats as ASIN-wide. Expected protected skip; actual one local write. Operational work stopped immediately. No production reads/writes, remote SQL, deployment, refresh, provider search or marketplace write in this attempt. The failing regression is preserved and the disposable container stopped. Prior strict identity results remain historical passing evidence, not a new rerun. Phase 3 is incomplete. [Exact blocker and continuation](docs/sourcing_phase3_final_deployment_2026-09-13.md).

## Reference metadata gate passed; atomic fingerprint gate blocked

Canonical reference construction now preserves the existing inferred platform metadata. All four prior losses are restored: 15/15 curated positives eligible, 12/12 Tier A Match, 3/3 adjudicated and 18/18 curated negatives excluded; Crystal Harbor passes and genuine PS4/PS5 remains blocked. All 1,609 legacy outputs are unchanged. Operational work resumed: local guard implementation, initial 31 mutation checks, fresh 529-row bounded capture (28 Buy List / 50 of 129 Closest Excluded / 2 Business Excluded) and an 18-migration ledger reconciliation. Expanded guard acceptance exposed false staleness after numeric JSON round-trip (`25.00` vs `25.0`), with zero writes in the failed case. Guard is not production-approved; no deployment, remote SQL, refresh or provider search occurred. [Exact blocker, tests, capture and continuation](docs/sourcing_phase3_final_deployment_2026-09-13.md). Phase 3 remains incomplete. Earlier reports below are historical.

## Dedicated variation save button - web151

Web151 (`29eab7a16cf9`) fixes the missing action in the normal adjudication dialog. Save variation scope is directly below the selector in both normal and filtered confirmed-row dialogs; it saves independently, keeps the dialog open, updates qualification and queue progress, and preserves verdicts/corrections/notes. Correction-only actions no longer carry variation fields. [Diagnosis, tests and release proof](docs/sourcing_variation_save_button_fix_2026-09-13.md). Scheduler92 and all 20 schedules are unchanged. No matcher activation, sourcing refresh/provider search or synthetic production review. Phase 3 remains incomplete and shadow-only. Earlier web150 instructions below describe the superseded implementation.

## Variation-scope web150 checkpoint - 2026-09-13

Web150 (`7de113fec445`) is stable and its exact target healthy. The three-state variation-only follow-up preserves saved verdicts, corrections, flags, notes and platform evidence. Production readback: 0 of 12 variation scopes reviewed; Tier A remains 0; three negatives and the informational mixed lot are unchanged. Scheduler92 and all 20 schedules are unchanged. No matcher activation, refresh, provider search or production test verdict. [Workflow, tests and release proof](docs/sourcing_variation_scope_adjudication_2026-09-13.md). Operator follow-up must precede a rebuilt strict gate. Authenticated production browser verification remains unavailable. Phase 3 is incomplete and shadow-only.

## Adjudication negative-save repair - 2026-09-13

Deployed web149 (`1a12a4b4562a`), rollout complete and exact target healthy. Incorrect Match accepts no Wrong fields, no corrections and no positive/variation assertions. Saving/error/success states are explicit; a single exact-pair readback updates the queue instead of reloading 16 rows. API/RPC and exact-image browser regressions pass. Scheduler92, all 20 schedules and frozen 37/50/2 routing remain unchanged. No migration, matcher activation, refresh, provider search or production test verdict. Authenticated production click verification remains unavailable; see [diagnosis, validation and release evidence](docs/sourcing_adjudication_negative_save_2026-09-13.md). Phase 3 remains incomplete and shadow-only. Earlier web148 notes below are historical.


## Adjudication refinements - 2026-09-13

Listing links and separate Platform Match/Compatible/Wrong/Unknown feedback are deployed on web148 (`833837d8c94d`); rollout is complete and the exact ALB target is healthy. Scheduler92 and all 20 schedules remain unchanged. See [semantics, storage, sample policy and verification](docs/sourcing_adjudication_links_platform_2026-09-13.md). The frozen queue keeps all 16 identities, with the specified mixed-lot row informational-only and excluded from the 15-row progress/Tier A denominator. Compatibility is not a pair verdict or a correction. No migration, Python matcher change, sourcing routing effect, provider search or refresh. Earlier 16-review denominator and web146 notes below describe the prior release.


## Repository closeout - 2026-09-13

All remaining shadow repair, evidence-reconciliation, regression fixture and wholesale-discovery work is documented in the [complete file inventory and validation record](docs/sourcing_uncommitted_work_closeout_2026-09-13.md). This repository checkpoint does not deploy or activate Phase 3. Historical no-commit/as-of-runtime statements remain historical; current deployed runtime is the web146 / scheduler92 adjudication release. Operator review of the 16-row queue remains the next functional step.

## Identity adjudication workflow checkpoint - 2026-09-13

The exact 16-row workflow is implemented and offline-tested; see [workflow, evidence and deployment checkpoint](docs/sourcing_identity_adjudication_workflow_2026-09-13.md). `/sourcing/adjudication` captures explicit v3 verdicts and scoped corrections into existing evidence tables. It does not route sourcing rows, release holds, or certify historical positives automatically. Concurrency, stale state, retries and transaction rollback pass; web Docker replay preserves 37/50/2 exact routing rows and order. Deployed web146 from a2552110df37; rollout COMPLETED and exact ALB target healthy. Scheduler92 and all 20 schedules are semantically unchanged. The new migration is applied and all 18 shared ledger entries match. Production read-only queue verification loads 16 available rows, 0 reviewed, 0 Tier A. Authenticated UI remains unverified. Phase 3 remains shadow-only, with no sourcing refresh/provider searches. Next: operator reviews the 16 rows through Sourcing > Identity Adjudication. Stop before further matcher repair; Phase 3 is not complete.


## Phase 3 evidence reconciliation — 2026-09-13

Historical workflow-positive records are not automatically exact-pair ground truth. The latest [audit](docs/sourcing_positive_evidence_reconciliation_2026-09-13.md) found zero qualifying Tier A pairs; 417 receiving assertions classify B=391/E=26 and cover 416 ASIN/item keys. A 16-row adjudication queue is recorded. All curated positives/negatives remain correct; no further matcher changes, production writes, commits or deployments occurred. Phase 3 remains shadow-only and incomplete. See the updated sourcing handoff; the earlier “strict receiving” label is superseded.


## Sourcing review UI deployed (2026-09-13)

Web145 / source ac617406851d is healthy. All three sourcing views share inline Wrong-checkbox field corrections and atomic Incorrect Match; confirmations and field-only feedback remain independent. Scheduler92 and all 20 schedules are unchanged. Production-default matching/scoring is unchanged on 1,609 frozen inputs; the compiled image retains populated Buy List/Closest/Business rows 37/50/2 in order. No refresh/provider calls or synthetic production feedback. Authenticated UI remains unverified; see [the report](docs/sourcing_incorrect_match_review_2026-09-13.md) and [manifest](docs/sourcing_review_ui_manifest_2026-09-13.json). **Phase 3 remains shadow-only and its safety gate is still failed.**

## Sourcing Phase 3 shadow safety failure (2026-09-13)

Phase 3 candidate matching changes remain shadow-only. The reviewed safety set loses three good current Buy List pairs through Review; no Phase 3 deployment or bounded refresh was performed. Matching admission remains legacy; web145 now contains the isolated review UI refinement and sourcing92 is unchanged. The 609-row manifest is stale after 11 row changes / 9 inventory-snooze actions. Resume Phase 3 from [the handoff](docs/sourcing_matching_repair_and_feedback_handoff.md); see [the failed-gate manifest](docs/sourcing_phase3_manifest_2026-09-13.json) and [implementation report](docs/sourcing_matching_repair_and_feedback_2026-09-12.md).

## Sourcing evidence diagnostics (2026-09-12)

Phases 1 and 2 are deployed: web 144 / sourcing scheduler 92. Buy List, Closest Excluded and Business Excluded share atomic operator review; explicit verdicts, field corrections and business reasons stay separate. The review migration and 17-entry shared ledger are verified. Frozen Buy List/Closest Excluded IDs/order are unchanged; 119 Python tests plus actual API/database/analyzer and UI contract tests pass. Business Excluded live read shows 33 active suppression records and no supported positive exclusions in its bounded scope; narrowing qualification reduced observed transfer about 97%. No thresholds, hold release conditions or provider jobs changed. Phase 3 matching repairs and bounded refresh are next. Authenticated production UI remains unavailable; offline screenshots/read-only evidence are documented in [the report](docs/sourcing_matching_repair_and_feedback_2026-09-12.md), [manifest](docs/sourcing_phase2_manifest_2026-09-12.json) and [handoff](docs/sourcing_matching_repair_and_feedback_handoff.md).

## ZFI Buying integration (2026-09-07, active)

Production migration and dedicated read/refresh/status access are active. Scheduler 84 and web 136 use commit 3c1273029d18. A real refresh succeeded and overlapping POSTs produced one ECS task. All 20 schedule configurations were compared: only the two purchase-ingestion target revisions changed; cadence and other fields are unchanged. No business purchase facts or historical sales COGS were changed. [Activation and credential handoff](docs/ZFI_BUYING_ACTIVATION_2026-09-07.md).


Last Updated: 2026-08-22

## 2026-08-22 Sourcing Catalog Health Hardening

- Investigated recurring `Sourcing Catalog` delayed status in System Health.
  The EventBridge schedule was running, but the scheduler group ended
  `degraded` after transient Supabase failures.
- CloudWatch for the 2026-08-22 `mbop-sourcing-catalog` ECS task showed:
  `Daily catalog sourcing` hit Postgres statement timeout `57014` while
  creating a follow-on coverage cycle, and `Matching intelligence refresh`
  later hit Supabase/Cloudflare `521` while rescoring the same run.
- Added transient Supabase retries around sourcing finalization, coverage-cycle
  creation, paginated sourcing candidate fetches, and Matching Intelligence
  bulk writes.
- System Health now lists `Daily catalog sourcing` inside the Sourcing Catalog
  group so the real failing job is visible in the drawer.
- Details: `docs/sourcing_catalog_health_hardening_2026-08-22.md`.

## 2026-08-05 Video Game Identity Final Validation

- Completed the final production-read validation pass for the conservative
  video game identity engine.
- Current confirmed-positive dataset: 6,110 raw evidence rows, 2,436 deduped
  positive rows, 2,353 authoritative confirmed positives, and 83 review-only
  watching rows.
- Zero authoritative confirmed positives are hard-blocked by the new video game
  identity conflict.
- Full current-open dry-run scored 3,441 open opportunities; 449 would leave
  presentation, with zero purchased/completed/dismissed rows touched.
- Fixed diagnostics reason mapping so `identity_comparison.result = conflict`
  appears as an identity reason instead of being hidden behind profitability.
- Deployed runtime commit `5308bc991a05` to web task `mbop-web-task:112` and
  scheduler task `mbop-scheduler-task:62`; updated only the
  `mbop-sourcing-catalog` schedule to revision 62.
- Production write pass updated 3,441 current open opportunities and refreshed
  193 rejected/Closest Excluded diagnostics rows.
- Final deployment/write details are tracked in
  `docs/sourcing_video_game_identity_final_validation_2026-08-05.md`.

## 2026-08-04 Video Game Identity Engine

- Added a dedicated deterministic parser/comparator in
  `integrations/video_game_identity.py` and wired it into sourcing static
  diagnostics as `identity_comparison`.
- The engine hard-blocks high-confidence video-game identity conflicts for
  franchise, core product, installment, generation, theme, and material edition.
  Unknown identity remains unknown and does not create positive evidence.
- Regression fixtures cover the requested Rock Band, Shrek, Disney Infinity,
  Dead Rising, Wipeout, Wii Play/Tiger Woods, Carnival, Final Fantasy, and
  platform-number examples.
- Confirmed-positive safety rerun found 85 current hard-blocked authoritative
  positives versus the prior documented 95 baseline, with zero authoritative
  confirmed-positive hard blocks from the new video identity reason.
- Final production-read validation resumed and passed on 2026-08-05.
- Report: `docs/sourcing_video_game_identity_engine_2026-08-04.md`.

## 2026-08-04 Derived Identity, Catalog Evidence, And Velocity Suppression

- Sourcing diagnostics now emit backend-owned `derived_identity` values for
  core game, installment, edition, platform, region, package contents,
  completeness, and digital/physical state.
- Roman numeral installments normalize for recognized families, e.g. Final
  Fantasy XIV equals Final Fantasy 14.
- Amazon Catalog Items v2022-04-01 read-only cache tooling was added for
  ASIN-level identity evidence; page rendering does not call SP-API.
- Sales Velocity Too Low dismissals now create dynamic ASIN-level suppressions
  that hide default Replenishment rows until refreshed velocity meets the
  threshold.
- Migration `20260804000000_mbop_sourcing_catalog_velocity_suppression.sql`
  has been applied. The approved production write pass backfilled 21 active
  velocity suppressions, cached 18 current-opportunity Catalog Items rows, and
  reprocessed 3,451 current open opportunities.
- Report:
  `docs/sourcing_derived_identity_amazon_catalog_velocity_suppression_2026-08-04.md`.

## 2026-08-02 Sourcing Matching Feedback Refinement

- Sourcing dismissal diagnostics now store versioned `matchingFeedback` with
  failed rule families separate from evidence sources.
- The diagnostics UI now shows selectable `Derived Identity` rows and
  display-only `Evidence Used` rows. Full Title and eBay Game Name are evidence,
  not rule failures.
- Structured diagnostic values are formatted before display so arbitrary
  objects do not render as `[object Object]`.
- `integrations/analyze_matching_feedback.py` provides a read-only report of
  failed rule families, evidence sources, dismissal reasons, date range, and
  representative examples.
- Sourcing table cleanup removed the redundant Run Sourcing button, Velocity
  column, Actions column, and fixed-position logout behavior while widening the
  content area.

## 2026-08-02 Sourcing Diagnostics And Receiving Feedback

- Sourcing dismissals now include an expandable backend-owned Amazon/eBay
  diagnostic comparison panel with row-level incorrect-assumption feedback and
  an all-assumptions-correct option.
- Single-row Replenishment dismissals now open that comparison panel
  automatically in the wide two-column dialog. Multi-select dismissal remains a
  compact bulk workflow.
- Added dismissal reason `seller_listing_mismatch` for listings whose text or
  item specifics match but seller photos reveal the wrong product/version/region
  or contents.
- Added a `Closest Excluded` Sourcing tab backed by backend-ranked excluded
  near misses and evidence-only `Mark Valid` / `Confirm` actions.
- Closest Excluded is constrained to never-presented, never-actioned exclusions
  using `sourcing_opportunity_batch_items`, `sourcing_actions`, and same-ASIN
  eBay listing identity checks before ranking.
- Closest Excluded rows now include a backend-owned `exclusionReason` object
  and display an `Excluded Because` block in the table.
- Receiving now supports `Sourcing false positive` with failed matching element
  capture and high-confidence negative matching-intelligence rebuild semantics.
- Migration `20260802000000_mbop_sourcing_feedback_outcomes.sql` adds
  `sourcing_false_positive` to receiving outcome storage.
- Reprocessing tool:
  `integrations/reprocess_current_unreviewed_sourcing.py`.

## 2026-08-02 Context-Aware Numeric Identity Matching

- Sourcing numeric hard blocks now require context-classified product identity
  numbers instead of raw number disagreement.
- Recognized annual/installment identities include sports-year families like
  `NBA 2Kxx`, `Madden NFL xx`, `FIFA xx`, `NHL xx`, `WWE 2Kxx`, `Just Dance`,
  and game installment families such as `Rock Band`, `Sports Champions`,
  `Jackbox Party Pack`, `Sniper Elite`, `Far Cry`, and `Devil May Cry`.
- Platform numbers, release years, quantity/lot counts, and included-content
  counts are ignored for hard-block purposes and preserved in diagnostics.
- Base-game-vs-installment conflicts now block for recognized families, e.g.
  `Rock Band` vs `Rock Band 3`, while `Rock Band PlayStation 3` vs
  `Rock Band PS3` remains eligible.
- Validation was read-only: no production rescore, database writes, deployment,
  marketplace writes, AI calls, or new matching families beyond numeric identity
  classification were performed.
- Sprint report: `docs/sourcing_context_aware_numeric_identity_sprint_2026-08-02.md`.

## 2026-08-01 Sourcing Hard-Block Presentation Gate

- The latest 1,000 sourcing dismissal audit was followed by a narrow
  existing-rule-miss investigation in
  `docs/sourcing_existing_rule_miss_investigation_2026-08-01.md`.
- The current-rule-miss set reproduced as 122 rows. The confirmed defect was
  presentation enforcement: stale `open` opportunities with stored hard-block
  diagnostics could still be selected into batches or returned through the
  default opportunities API path.
- `integrations/run_sourcing_workflow.py` now applies one final stored
  diagnostic eligibility gate before batch insertion.
- `/api/sourcing/opportunities` also filters stale open rows whose stored
  diagnostics already contain hard blocks.
- No new matching rule terms, AI, image analysis, UI changes, production
  rescoring, or deployment were part of this sprint.
- Dry-run safety validation found zero current open opportunities but did find
  existing current-rule hard blocks among positive-status rows; broader
  matching-rule changes should wait for a separate positive-fixture review.

## 2026-07-19 Provider Cost Dashboard MVP

- The Provider Costs dashboard tab is implemented at
  `/dashboard?view=provider-costs` with a server API route at
  `/api/dashboard/provider-costs`.
- Provider-cost storage is normalized in
  `provider_billing_periods`, `provider_cost_line_items`,
  `provider_usage_snapshots`, `provider_cost_sync_runs`, and
  `provider_raw_payloads`.
- Migration `20260719000000_mbop_provider_cost_dashboard.sql` has been applied
  to the linked Supabase project `froeucjkcepuhgwisped`.
- `integrations/provider_costs.py` collects provider-native data for AWS,
  Supabase, and EasyPost without bank/credit-card data, manual invoices, or
  manual cost entry.
- AWS uses Cost Explorer `NetUnblendedCost` by calendar month, service
  breakdown, forecast, and accessible budget values.
- Supabase stores automatically available Management API/config snapshots but
  leaves monetary totals unavailable unless Supabase returns them or reliable
  pricing inputs plus usage make them reproducibly calculable.
- EasyPost is limited to standalone tracker usage. Tracker fees are calculated
  from automatically collected EasyPost tracker IDs already stored in MBOP, and
  wallet funding is not counted as tracker expense.
- `run_all_syncs.py --group provider-costs` runs the provider-cost sync; the
  job is also included in `finance-refresh`.
- Documentation lives in `docs/provider_cost_dashboard.md`.

## 2026-07-17 Purchase Matching Backup And Coverage Table Layout

- RevSeller enrichment remains the primary scheduled ASIN enrichment path for
  unmatched purchase items. It still loads the RevSeller Google Sheet and
  operator-confirmed `manual_item_matches`.
- `integrations/sync_revseller_sheet.py` now builds a conservative backup
  same-system match index from local Amazon listing snapshots and Keepa catalog
  snapshots. The backup is used only after RevSeller/manual matching misses and
  still requires recognized platform/system alignment before assigning an ASIN.
- RevSeller sheet loading retries transient Google Sheets `5xx` failures. If
  Google returns repeated transient failures, the enrichment run continues with
  manual match memory and the local catalog backup instead of failing before it
  can scan unmatched purchase rows.
- `sync_revseller_sheet.py --dry-run` verifies RevSeller/manual/catalog match
  coverage without updating `purchase_items`; metadata repair also respects
  dry-run mode.
- A live enrichment run on 2026-07-17 loaded 638 usable RevSeller rows, 14
  manual match rows, and 2,878 backup catalog rows; it scanned 10 open
  unmatched purchase items, updated 2 via the backup catalog path, and repaired
  metadata on 1 already-matched item.
- Coverage Cycle -> Daily Runs is horizontally contained so the expanded eBay
  Browse diagnostic columns no longer run off the right edge of the screen.

## 2026-07-16 Opportunity Sales History And Cloud Login

- The Sourcing Opportunities screen now enriches each ASIN with exact Amazon
  seller sales context when present: last sale price, last sale date, and
  90/120/365-day unit counts from `amazon_sales_order_items` joined to
  `amazon_sales_orders`.
- When exact MBOP seller sales are unavailable for an ASIN, the Last Sold
  column stays seller-sales-only: no Keepa estimates are displayed as seller
  sales, and the 90/120/365-day unit counts show `0 / 0 / 0`.
- Amazon SP-API order-date report import is available through
  `integrations/amazon_sync_sales_order_report.py`. It imports Amazon's
  `GET_FLAT_FILE_ALL_ORDERS_DATA_BY_ORDER_DATE_GENERAL` report in date chunks,
  ignores location/PII-style fields, and upserts only Amazon-specific
  `amazon_sales_orders` and `amazon_sales_order_items` rows.
- SP-API report history has been imported for 2024-01-01 through 2026-07-17.
  Current missing exact sales history on opportunity ASINs reflects valid
  business cases such as new-to-catalog ASINs or very old ASINs rather than a
  failed recent SP-API import.
- The opportunity dismiss modal now includes `NFR` as a dismiss reason, stored
  as `dismiss_reason = 'nfr'`.
- `scripts/login-cloud-tools.ps1` now checks existing AWS SSO and Supabase CLI
  sessions before invoking interactive login sequences.

## 2026-07-16 Sourcing Cycle Continuation

- Daily catalog sourcing now continues into a new coverage cycle immediately
  after the active cycle completes when the same job still has Browse-call
  budget remaining.
- A daily job run keeps an in-memory ASIN exclusion set so the continuation
  cycle does not search the same ASIN twice in that run.
- The Coverage Cycle screen now shows the current cycle plus the last three
  completed cycles with the same headline coverage, quota, stop-reason, and
  priority-bucket stats.
- `Matching intelligence refresh` is nonblocking scheduler work. Failures still
  appear in job telemetry, but they no longer mark the sourcing-catalog group
  failed after daily sourcing and availability refresh succeed.
- Scheduler groups with only nonblocking failures now finish as `degraded` in
  telemetry while returning process exit code 0, so advisory job failures do not
  make ECS/EventBridge report the whole scheduled task as failed.
- CloudWatch review of the July 16 failures found transient external/runtime
  causes rather than business-rule failures: Keepa FBA prep pricing timed out on
  a Keepa `/product` read, Amazon listing status hit Supabase/Postgres statement
  timeout `57014`, inventory reconciliation hit Supabase/Postgres statement
  timeout `57014`, and the sourcing-catalog follow-up path also saw transient
  Supabase Cloudflare 521/525/schema-cache errors. The affected read paths now
  retry transient timeouts/connectivity failures before failing safely. Amazon
  listing status and inventory reconciliation also avoid the expensive latest
  FBA inventory distinct-view scan by reading the base snapshot rows for the
  latest shared `captured_at` run.

## 2026-07-16 Receiving And Sourcing Operator Updates

- Receiving detail now shows buy price beside sell price so operators can make
  quick margin checks while receiving.
- Amazon Return Recovery keeps scanner focus on the search bar when the page
  opens and after the receiving detail window is dismissed.
- Sourcing bulk dismissal now includes a `Block ASIN` action inside the
  `Dismiss selected` modal. It writes the existing `block_asin` action path,
  records `asin_blocked`, and adds the selected ASINs to
  `sourcing_blocked_asins` so future sourcing seed generation excludes them.

## 2026-07-14 MBOP Finance Retirement

- ZFI is now the owner of financial planning, YNAB, business cash, and ongoing
  business-value history.
- MBOP removed the Dashboard Financial and Growth tabs, retired active YNAB
  sync scripts, and stopped MBOP business-value snapshot production.
- `finance-refresh` now preserves Amazon Finance operational payout/cash source
  data and ZFI summary export only; `business-value-finalizer` is no longer an
  active scheduler group.
- MBOP still owns operational profitability, sales/orders, COGS, fees,
  inventory operational value, sourcing profitability signals, and
  `integrations/push_zfi_business_summary.py`.
- Cleanup SQL is prepared in
  `sql/2026-07-14_retire_mbop_financial_legacy.sql` but was not applied.

# Midnight Blue Operations Platform (MBOP)

MBOP is the internal operations platform for Midnight Blue Enterprises, LLC.

# System Status Overview

| Subsystem | Status |
|---|---|
| eBay ingestion | Mature |
| RevSeller enrichment | Functional but evolving |
| Purchases UI | Operational and componentized |
| Receiving workflow | First slice implemented |
| Shipment enrichment | Functional with EasyPost webhook live |
| Sync orchestration | Mature |
| Dashboard analytics | Split monitoring workspace implemented |
| Matching engine | Emerging subsystem |
| Amazon SP-API foundation | Read-only inventory/listing/report sync working |
| Keepa catalog intelligence | Token-aware enrichment working |
| Informed Repricer intelligence | Read-only report snapshot import working |
| Unified inventory state / reconciliation | First slice implemented |
| Amazon FBA workflow | Prep and shipment tracking first slice implemented |
| Aged Amazon Inventory Repricing Advisor | First slice implemented |
| Amazon Sales Orders | First slice implemented / 2025-forward backfill complete |
| Non-eBay purchase COGS sources | Manual import bridge implemented |
| Legacy spreadsheet backfill | Recently used / repeatable script available |
| Order Problems / eBay Returns | Operational first slice / eBay read-only |
| Amazon Return Recovery | Operational first slice / removals report issue under Amazon support |
| Sourcing Workspace | Operational first slice / unified daily coverage-cycle sourcing |
| AWS web deployment | Live on ECS/Fargate with Cognito/ALB auth |
| AWS scheduler migration | Live on ECS/EventBridge with Supabase telemetry |

---

# Supabase Capacity

Status: PAID PLAN / IO GUARDRAILS DOCUMENTED

Current plan limits are documented in `docs/supabase_capacity.md`, including 8 GB included disk size per project, 250 GB egress, 250 GB cached egress, 100 GB file storage, 7-day backups, and 7-day log retention.

Important operating note:
The paid plan limits do not by themselves guarantee enough sustained disk IO for MBOP. Disk IO Budget exhaustion caused Supabase API/Table Editor connection failures on 2026-05-28. Before broad syncs, large backfills, or snapshot-heavy changes, check Database Health and warn the operator if Disk IO Budget is materially consumed or database size approaches the 8 GB included disk limit.

---

# Current Backend State

## AWS Deployment And Scheduler Migration

Status: WEB DEPLOYED / SCHEDULER MIGRATION LIVE

Implemented:
- MBOP web app is live on ECS/Fargate at `https://mbop.midnightblueenterprises.com`.
- Google OAuth -> Cognito -> ALB Authentication -> MBOP is working per the latest handoff.
- `www.midnightblueenterprises.com` points to the S3/CloudFront static homepage.
- The current web image remains web-only and is built from `web/Dockerfile`.
- `Dockerfile.scheduler` now defines a separate Python scheduler image that includes `run_all_syncs.py`, `integrations/`, and `requirements.txt`.
- AWS scheduler infrastructure now exists: ECR repo `mbop-scheduler`, CloudWatch log group `/ecs/mbop-scheduler`, Secrets Manager `/mbop/prod/*` entries, execution-role secret read permission, EventBridge Scheduler run-task role, and ECS task definition `mbop-scheduler-task:1`.
- The scheduler image has been built and pushed to ECR as `mbop-scheduler:latest`
  and `metrics-20260621b`.
- Staggered EventBridge schedules are created and enabled for production scheduler groups.
- `sql/2026-06-20_add_scheduler_telemetry.sql` has been applied, including service-role grants.
- `run_all_syncs.py` writes Supabase-backed `scheduler_runs`, `scheduler_run_jobs`, and `scheduler_job_definitions` telemetry.
- System Health reads Supabase scheduler telemetry in cloud deployment while preserving existing domain freshness signals. It now includes AWS scheduler group rows, click-through detail drawers, last-success age, recent run history, and per-job metrics parsed from scheduler output.
- The web app has been redeployed as `mbop-web-task:17` so all screens include logout, both `/system-health` and the Dashboard System Health tab render AWS scheduler group telemetry, the production EasyPost webhook validates a shared secret from AWS Secrets Manager, mutation routes enforce cloud-mode authorization/CSRF checks, and scheduler detail drawers show useful job metrics.
- The scheduler image has been rebuilt and pushed so dynamic-date jobs use stable telemetry keys and job output is captured into `scheduler_run_jobs` counters/metadata.
- AWS production scheduler groups are now explicit in `run_all_syncs.py`: `purchase-ingestion`, `purchase-tracking`, `returns-order-problems`, `purchase-enrichment`, `amazon-sales-recent`, `finance-refresh`, `fba-inventory-daily`, `fba-shipments`, `reconciliation`, `repricing-catalog`, `sourcing-catalog`, `keepa-rolling-refresh`, and `fba-pricing`.
- cloud web refresh actions route through AWS scheduler task launches instead
  of local laptop jobs; production behavior should be verified through ECS and
  the live Cognito-protected app
- Authoritative AWS docs now live under `docs/aws/`.
- EasyPost production webhook `hook_d9fecfc86d0611f19a5d15e5f9712463` is registered for `https://mbop.midnightblueenterprises.com/api/easypost/webhook`; the ALB has an unauthenticated path rule for that POST-only endpoint.
- Cognito logout is wired through `/api/logout`; the shared `AppShell` renders a logout button in the upper-right corner of every MBOP screen.
- ALB and ECS web service networking have been reduced to public subnets in
  `us-west-2a` and `us-west-2b` for lower public IPv4 cost.
- The duplicate phase-1 Supabase secret has been removed from the live web task
  and scheduled for deletion.
- CloudFront security/WAF protections were reviewed. The homepage distribution
  is on the CloudFront Free plan with included Core protections at `$0/month`;
  MBOP app/API/webhook traffic does not route through that distribution. Keep
  the included protections unless a future Cost Explorer bill shows a separate
  AWS WAF line item.

Verification:
- Live AWS was inspected on 2026-06-20 and 2026-06-21 after AWS CLI login. `docs/aws/MBOP_AWS_DEPLOYMENT.md` records current ECS, ALB, Cognito, CloudFront, S3, ACM, ECR, IAM, logging, and network IDs.
- Local container and ECS `--list` smoke tests passed.
- Supabase telemetry smoke passed after grants were applied.
- A real ECS `purchase-ingestion` run completed successfully.
- A one-time EventBridge Scheduler target smoke launched ECS successfully.
- A manual `sourcing-catalog` ECS run completed successfully at the larger
  `1024 CPU / 2048 MB` size after the default 1 GiB task hit
  `OutOfMemoryError`.
- Live AWS and Supabase telemetry were rechecked on 2026-06-21/2026-06-22:
  18 `mbop-*` EventBridge schedules are enabled and target ECS `runTask`;
  every enabled production scheduler group has at least one successful
  `scheduler_runs` record, and the latest observed run for each group is `ok`.
- Local Windows Task Scheduler was rechecked and no `Amazon eBay Ops*` or
  `MBOP*` scheduled tasks were present.

Current monitoring:
- Continue monitoring System Health and `/ecs/mbop-scheduler` for external API
  throttling, Supabase pressure, and runtime drift. The migration itself is no
  longer laptop-dependent.

Recent sourcing quota audit:
- `docs/ebay_browse_call_efficiency_audit_2026-07-12.md` documents the
  production eBay Browse call-efficiency audit for the unified sourcing
  coverage cycle. The monitored ECS run searched 248 ASINs and used 1,498
  counted Browse calls, or 6.04 calls per ASIN. The dominant quota sink was
  item-detail shipping enrichment, not repeated ASIN coverage-cycle searches.
- `docs/ebay_browse_call_optimization_implementation_2026-07-13.md` documents
  the first optimization pass: one approved platform-aware query per ASIN,
  EBAY_US Video Games category `139973`, 200 first-page results, summary
  filtering before detail, in-run detail caching, exact search/detail/retry
  metrics, and Coverage Cycle Daily Runs diagnostics.
- `docs/ebay_browse_optimization_deployment_verification_2026-07-14.md`
  documents the production deployment verification. The `mbop-sourcing-catalog`
  EventBridge schedule now targets `mbop-scheduler-task:21`, pinned to scheduler
  image digest
  `sha256:bc42711a71e9f13ed95ad5f35fbf8181d117f0ac404730ad3ddc39ff42986f2d`,
  built from repository HEAD `56a34347dd8eb515161e32ef88bdcd24d92a3fcb`.
  The previous production schedule used `mbop-scheduler-task:20` and image
  digest
  `sha256:2a6eea5d26635662ca1b95b41d9b05a5f1a850bc312ac518feb0b2ebf703850c`,
  which predated the Browse optimization commit.

---

## Dashboard Split

Status: IMPLEMENTED / MVP MONITORING TABS

Implemented:
- `/dashboard` remains the single top-level monitoring workspace in the compact
  left navigation.
- Dashboard tabs are URL-addressable: Overview, Operations, Inventory, Amazon,
  Sourcing, Loss Prevention, and System Health.
- Focused dashboard APIs now exist for Overview, Operations, Inventory,
  Amazon, Sourcing, Loss Prevention, and System Health.
- Each implemented tab loads independently and reads backend-owned data only.
- Dashboard page loads do not trigger external marketplace/API calls, Keepa
  token spending, sync jobs, or workflow state changes.
- ZFI is the go-forward owner for personal finance, business net worth,
  cash-flow planning, and tax classification. MBOP's outbound ZFI publisher,
  `integrations/push_zfi_business_summary.py`, now builds the expanded
  `business_finance_replacement_v2` payload for ZFI dashboard replacement
  work. It preserves the original summary fields and adds profitability
  windows, cash position, payout reconciliation, inventory capital, loss
  prevention, top sellers, growth, sourcing, and financial-readiness sections.
  Dry run remains the default; live ZFI writes require `--apply`.
- Inventory dashboard summarizes inventory value/location, age buckets,
  capital at risk, concentration, and reconciliation attention from
  `inventory_positions` and reconciliation views.
- Amazon dashboard summarizes FBA/listing health, repricing advisor rollups,
  stale high-capital inventory, Seller Central account health, lifetime
  Feedback Manager rating, and 1-3 star seller-feedback alert rows.
- Financial planning widgets, Amazon Funds Available cards, and long-range
  growth/business-value trend cards have moved out of MBOP dashboard surfaces
  now that ZFI is verified.
- Sourcing dashboard provides a manual replenishment research queue from
  existing sales/profit/inventory data with transparent scoring.
- Loss Prevention dashboard summarizes open problem cases, estimated value at
  risk, refund/return buckets, urgent cases, and monthly problem trends.
- System Health dashboard adapts existing health signals plus Supabase-backed
  AWS scheduler telemetry into freshness, recent-run, scheduler group, detail
  drawer, and guardrail summaries.

Known MVP limitations:
- Some drill-down links intentionally fall back to base workflow routes when the
  target screen does not yet support the specific filter.
- System Health capacity and external-limit panels show safe placeholders unless
  values are already available from scheduler telemetry or lightweight health
  sources; they do not run heavy diagnostics.
- Seller Central account-health score and lifetime feedback summary are manual
  snapshots until a broader approved read-only source exists. The SP-API
  `GET_SELLER_FEEDBACK_DATA` report is wired as an alert source for 1-3 star
  feedback only; Amazon cancelled the first dry-run report request.

---

## Amazon Sales Orders

Status: FIRST SLICE IMPLEMENTED / 2025-FORWARD DATA SET

Implemented:
- Amazon sales order and order-item tables remain separate from `purchases` and `purchase_items`
- Amazon order sync imports non-PII order headers and item detail from SP-API Orders
- Amazon finance sync stores normalized financial events for fee and fulfillment-cost calculation
- Amazon finance sync also stores newer Finances Transactions API rows and uses
  them as a fallback when the legacy order-specific financial-events endpoint is
  empty but Seller Central exposes a transaction fee breakdown
- Veeqo label sync stores Merchant Fulfilled shipment/label cost where Veeqo has a matching order
- `amazon_sales_profitability` stores backend-calculated revenue, fees, fulfillment cost, COGS, net profit, ROI, and data status
- fulfillment cost can come from Amazon FBA fees, Veeqo labels, Seller
  Central/Amazon shipping-label adjustment events, or durable manual overrides
- Sales Orders UI at `/sales-orders` displays backend/API-provided values only
- Sales Orders refresh runs the scheduled-style sales sync on demand without historical backfill
- Sales Orders splits stored `missing_fees` rows for display: unfulfilled orders show `Pending`, no-charge replacement orders show `Replacement`, and shipped/fulfilled non-replacement orders show `Missing Fees`
- a targeted 2026 missing-fees repair using the Transactions API fallback
  reduced the remaining missing-fee set to pending/unshipped orders, no-charge
  replacement orders, and one true shipped missing-fee order
- fully refunded sales can be classified from refund principal events even when
  the Amazon order status remains shipped
- Sales Orders API and sync/backfill scripts enforce a 2025-01-01 operating cutoff
- pre-2025 Amazon sales orders imported by recent Amazon LastUpdated activity are excluded from the UI/API and have cleanup SQL in `sql/2026-05-31_remove_pre_2025_amazon_sales_orders.sql`
- `integrations/apply_ebay_purchase_fifo_cogs.py` allocates costed eBay
  `purchase_items` into `amazon_sales_cogs_consumption` by ASIN and FIFO order
- eBay purchase FIFO allocation also accepts explicitly `listed` legacy
  purchase-item lots from non-eBay suppliers, so older resale lots such as
  PayPal/direct legacy purchase records can support Amazon COGS without
  re-entering Purchases open work
- `integrations/apply_non_ebay_fifo_cogs.py` allocates and can rebalance TIM,
  prep-center, Merchant Fulfilled, and other non-eBay source rows into Amazon
  sales/current inventory COGS layers

Backfill:
- 2026 Amazon sales history backfill completed through May except the current-day edge chunk rejected by Amazon's CreatedBefore freshness rule
- `integrations/backfill_amazon_sales_history.py` now caps through-today backfill chunks at a safe retrieval cutoff
- 2025 Amazon sales history backfill completed

COGS state:
- InventoryLab import/backfill is now treated as a completed legacy bridge
- non-eBay purchase COGS source imports have been loaded for TIM/prep-center and Merchant Fulfilled supplier sheets
- active Merchant Fulfilled inventory layers support `merchant_available` and `merchant_allocated`
- non-eBay FIFO COGS allocation was rerun after the 2025 backfill and applied
  109 additional sales rows
- eBay purchase FIFO COGS allocation was run after the 2025 backfill and
  applied 2,123 additional sales rows / 2,127 consumption rows
- targeted legacy-listed FIFO cleanup on 2026-06-04 marked three old source
  orders as `listed` and applied 25 additional sales COGS rows
- Amazon sales profitability currently has 3,873 complete rows and 159
  remaining `missing_cogs` rows
- Amazon sales profitability currently has 32 stored `missing_fees` rows and 0
  `missing_fulfillment_cost` rows

Manual review export:
- latest missing COGS review export: `exports/missing_amazon_cogs_review.csv`
- rerun the export after each purchase-source correction and FIFO allocator run

Known remaining cleanup:
- fill or explicitly classify remaining Amazon Sales Orders missing COGS/fees
- resolve or classify open Amazon inventory reconciliation findings
- rerun Inventory Source Balance Audit after meaningful COGS/import fixes

---

## eBay Buyer Purchase Sync

Status: STABLE

Implemented:
- Trading API GetOrders
- pagination
- tracking extraction
- eBay item/listing URL derivation from transaction ItemID
- delivery extraction
- landed cost calculations
- net-cost handling for foreign-currency purchases when eBay provides USD payment totals
- single-item partial refund cost adjustment from eBay payment/refund totals
- shipment linking
- inbound shipment linking
- import batching
- timezone normalization
- duplicate prevention
- buyer-purchase-only ingestion via Trading API OrderRole=Buyer

Current optimization:
SKIP_EXISTING_ORDERS_WITH_TRACKING = True

Known inefficiency:
Still fetches 90 days every sync.

Recent cleanup:
- removed 50 eBay seller orders that had been written to purchases by the legacy Sell Fulfillment sync
- disabled the legacy seller-order sync write path so seller orders are not inserted into purchases

---

## Order Problems And eBay Returns

Status: OPERATIONAL FIRST SLICE / READ-ONLY EBAY

Implemented:
- legacy supplier return workflow rows were cleared through `sql/2026-06-02_add_order_problem_return_workflow.sql` without downgrading `purchase_items.current_status`
- `order_problem_cases` stores one open workflow case per purchase item for late/stale shipment candidates, return-needed items, eBay return/case follow-up, cancelled/refund follow-up, missing-item/replacement follow-up, and manual resolution
- `order_problem_events` stores an append-only timeline for system, operator, eBay API, and tracking events
- `/api/order-problems` owns candidate detection, open/resolved stage filtering, pagination, sorting, and summary counts
- `/api/order-problems/[id]/actions` supports MBOP-local workflow actions such as Mark Return Needed, Mark Return Opened, Mark Label Available, Mark Return Shipped, Mark Refund Received, Mark Missing Item Received, Mark Replacement Shipped, Mark Escalated, Close / Resolve, and Close No Refund
- Purchases -> Order Problems is now the unified queue for delivery candidates and return/refund follow-up, with dense stage chips, top-of-table operational stats, and consolidated issue/status columns
- the purchase detail drawer shows the order-problem workflow panel, eBay status/action link when available, refund fields, replacement tracking, notes, and local action buttons
- `integrations/ebay_sync_order_problem_returns.py` is a scheduled, read-only eBay Post-Order importer for returns, INR inquiries, inquiry details, and cases that writes only to `order_problem_cases` and `order_problem_events`
- inquiry detail enrichment captures seller make-it-right/escalation dates and replacement tracking that are not present in the inquiry search summary
- missing-item inquiries with replacement tracking now use local carrier/eBay tracking state: tracking progress moves the case to `replacement_shipped`, delivered replacement tracking closes the case as `resolved_received_item`, and the linked purchase item moves back to `delivered` for Receiving verification
- eBay return/case/inquiry/cancellation links are surfaced from the Order column; duplicate action links are intentionally not repeated in Next Action
- cancellation/refund exceptions can be represented as `ebay_cancellation_sync` / `refund_pending` while waiting for the refund to post
- cancellation/refund follow-up actions keep the linked purchase item in
  `cancelled` status so those rows stay out of Purchases Open Purchase Work
- `/api/screen-data-freshness` includes order-problem case/event timestamps in the Purchases freshness signal

Safety:
- MBOP does not create eBay returns, send messages, accept offers, escalate cases, issue refunds, or upload files
- the old `integrations/ebay_sync_supplier_returns.py` has been removed from
  active orchestration and System Health; Order Problems owns the active
  return/inquiry/case sync
- current eBay return actions are performed manually on ebay.com, with MBOP storing local workflow state and links

Known follow-up:
- add dedicated case/event detail API routes if the drawer needs full timelines beyond the current row fields
- continue validating less-common eBay Post-Order states as they appear in live return/inquiry/case/cancellation data
- add first-class scheduled cancellation search/import support if additional cancellation-driven refund follow-up cases appear
- decide how accepted partial refunds should adjust purchase cost when the item is kept

---

## Sync Orchestration

Status: AWS SCHEDULER LIVE / LOCAL TASKS RETIRED

Implemented:
- `run_all_syncs.py` runs eBay buyer purchase sync, sourcing purchase matching,
  EasyPost shipment sync, RevSeller enrichment with optional AI same-system
  review, guarded missing-title Keepa repair, Amazon FBA inventory, Amazon
  merchant listing import, Amazon FBA shipment sync, Amazon listing status,
  Amazon inventory planning, Amazon Finance, Informed Repricer reports,
  guarded sourcing listing availability cleanup, guarded Keepa enrichment, and
  ZFI business-summary export
- `run_all_syncs.py` writes `running`, `ok`, `failed`, and lock-collision
  `blocked` records to Supabase scheduler telemetry in cloud runs and to
  `logs/sync_health.json` for local/manual context, allowing System Health
  refreshes during active runs to show the current job state.
- The AWS scheduler path captures each job's stdout/stderr summary and stores
  parsed counters plus descriptive metrics in `scheduler_run_jobs`, so System
  Health drawers can explain what each job changed.
- AWS EventBridge Scheduler now owns production scheduled execution through
  ECS/Fargate `mbop-scheduler-task:1`.
- The legacy local Windows Task Scheduler path is retired. Catalog, Daily, AM,
  PM, and Inventory Source Balance Audit tasks no longer appear in the local
  Task Scheduler check performed after the AWS migration.
- individual script failures are collected and reported without preventing later independent syncs from running
- scheduled missing-title Keepa repair fills blank `purchase_items.amazon_title`
  for ASIN-bearing purchase rows from stored Keepa snapshots first, and only
  calls Keepa for up to 25 remaining candidates when at least 25 tokens are
  available
- scheduled Keepa enrichment is centralized in the catalog-priority refresh, capped to 25 stale ASINs per run, and uses lightweight stats-only calls with no history, rating, offers, or stock
- scheduled sourcing listing availability checks open, Watch, and ROI-snoozed sourcing opportunities once per day and dismisses ended/sold-out/missing eBay listings with `no_longer_available`; Purchased / Offer Made rows are intentionally skipped so purchase matching/enrichment can still run
- Sourcing Replenishment now defaults to the full currently open actionable
  queue across current and prior sourcing runs. The former newest-completed-batch
  view remains available as `New This Run`, and the API exposes first/last
  presentation metadata derived from `sourcing_opportunity_batch_items`.
- Coverage Cycle summaries now show `Opportunities Presented`, counted as
  unique opportunity IDs in completed batch membership for the cycle.
- Sourcing scoring now hard-blocks Nintendo DS candidate listings, including
  mixed DS/3DS listings, while preserving Nintendo 3DS as an eligible platform.
- sourcing availability refresh now sends the buyer contextual ZIP header and
  preserves stored shipping quote data when eBay detail payloads omit
  `shippingOptions`; sourcing display/scoring trusts stored shipping cost before
  labeling a row `No ZIP quote`
- sourcing seed ASIN generation can use the full Amazon SKU catalog in
  `amazon_skus`, including inactive merchant listings, so out-of-stock items
  with known ASIN/MSKU history remain eligible for sourcing consideration
- sourcing scoring now consumes stored Amazon inferred-system context and eBay
  item-specific Platform before title-only platform detection, normalizes
  structured eBay aspects/categories/descriptions/images into diagnostics, and
  hard-blocks clear accessory, merchandise, digital/service, incomplete,
  foreign-region, sequel/year, Game Name, and edition/version mismatches
- `/api/sourcing/opportunities` now falls back to Amazon sales history by ASIN
  for Last Sold display when a full-listing seed lacks `last_sold_at`, so
  opportunities sourced from catalog inventory still show recent sale context.
- sourcing opportunity discovery now uses one `daily_catalog_sourcing`
  coverage cycle instead of separate recent-sales and full-listings daily jobs.
  The queue prioritizes recently sold ASINs, purchased Amazon-bound items not
  yet sent to Amazon, and then remaining eligible catalog ASINs; the runner
  filters the durable queue to video game catalog ASINs, spends the usable eBay
  Browse quota, and reports quota stops as `Out of quota`.
- the Sourcing Workspace includes a Coverage Cycle tab backed by
  `/api/sourcing/coverage-cycle`, `/api/sourcing/coverage-cycle/items`, and
  `/api/sourcing/daily-runs`.
- the current deterministic match-quality sprint is documented in
  `docs/sourcing_matching_quality_sprint_2026-07-11.md`; the latest
  `recent_sales` and `full_listings` sourcing runs were rescored after the
  rules were updated
- MBOP screens show a screen-specific `Last updated` timestamp near refresh
  controls using `/api/screen-data-freshness`
- Dashboard freshness now uses operational MBOP source timestamps and no longer
  depends on MBOP-owned YNAB or business-value snapshots
- Amazon Finance balance snapshots no longer use MBOP YNAB transaction
  matching; `in_transit_to_bank` is based on Amazon transfers still marked
  `Processing`

Recent validation:
- direct all-sync execution completed successfully with exit code 0 after adding Amazon FBA inventory throttling safeguards
- eBay buyer purchase sync retrieved 652 orders and updated 31
- eBay order problem returns/inquiries sync is now part of the `core`
  scheduled group and reads eBay Post-Order returns, INR inquiries/details, and
  cases without performing marketplace writes
- EasyPost sync processed/reused 103 shipment trackers; the prior FedEx credential issue has been addressed and is no longer tracked as an active issue.
- legacy eBay supplier returns sync has been removed from orchestration because
  the new Order Problems return/inquiry sync owns the active workflow
- RevSeller sync completed and wrote diagnostics
- Amazon FBA inventory sync fetched 6,292 summaries, upserted 6,292 SKUs, and inserted 6,292 snapshots
- Amazon FBA shipment sync refreshed shipment `FBA19F8YW7CV` with Amazon status `RECEIVING`, 277 sent, 277 received, 45 currently available, 276 reserved, 1 unfulfillable, and zero remaining outbound-to-Amazon value
- Amazon listing-status sync inserted 296 active listing snapshots
- Amazon inventory planning sync inserted 295 planning rows
- Amazon Finance sync inserted a balance snapshot
- Informed report sync inserted 968 listing snapshots
- scheduled Keepa run selected 1 stale active-Amazon ASIN, inserted 1 snapshot, and spent 5 tokens
- sourcing listing availability refresh checked 89 opportunities / 73 unique eBay item IDs and dismissed 12 unavailable listings with no API errors
- Historical MBOP YNAB and business-value rows are retained only as legacy
  audit/comparison data until cleanup SQL is approved and applied

Remaining validation:
- continue routine AWS scheduler monitoring in System Health and CloudWatch,
  especially newly instrumented job metrics and any external API throttling.

---

## EasyPost Shipment Enrichment

Status: FUNCTIONAL / WEBHOOK LIVE

Implemented:
- EasyPost SDK dependency added to requirements.txt
- shipment sync reuses stored easypost_tracker_id values
- carrier is passed to EasyPost when known
- invalid tracking placeholders are skipped
- EasyPost calls are capped at 5 requests per second
- 429 responses retry with exponential backoff
- current EasyPost SDK tracker fields are read defensively
- delivered date falls back to delivered tracking events when needed
- EasyPost webhook route exists at /api/easypost/webhook
- webhook route validates EasyPost HMAC or the configured EasyPost outbound
  webhook token before updating Supabase
- production webhook is registered in EasyPost and exposed through an ALB
  unauthenticated path rule for `/api/easypost/webhook`
- purchases API falls back to eBay EstimatedDeliveryTimeMax when no carrier ETA exists
- missing stored eBay ETA values were backfilled into inbound_shipments for 2026-05-01+ purchases

Recent backfill:
- purchases from 2026-05-01 to current were synced
- 101 candidate shipment rows inspected
- 97 shipment rows successfully processed
- 87 trackers created
- 10 trackers reused
- 2 invalid untracked placeholder rows skipped
- FedEx credential errors from the May backfill have been addressed and removed
  from the active issue list
- 88 missing shipment ETA values were restored from stored eBay estimates

Latest scheduler validation:
- `run_all_syncs.py` now includes EasyPost shipment sync after eBay buyer purchase sync
- latest direct scheduler run inspected 101 candidate shipment rows, reused 97 trackers, and skipped 2 invalid placeholder rows
- direct batch execution completed with exit code 0 and wrote to `logs/scheduler.log`

Remaining validation:
- observe a real `tracker.updated` delivery from EasyPost and verify the
  webhook-updated Supabase rows in System Health or shipment detail screens
- keep scheduled polling active until real EasyPost-originated webhook
  deliveries are observed; the webhook is implemented, public, registered, and
  smoke-tested, but real carrier event delivery has not yet been proven

---

## RevSeller Integration

Status: PARTIAL

Implemented:
- Google Sheets API integration
- ASIN enrichment
- matched Amazon/RevSeller title storage in purchase_items.amazon_title
- target price enrichment
- diagnostics
- ambiguity handling
- system-aware matching
- shared backend system detection
- strict title+system RevSeller matching with a unique compact same-system fallback
- leading condition-noise title variant fallback for same-system RevSeller matching, such as `New Hitman 3` -> `Hitman 3`
- trailing condition-noise title variant fallback, such as `... Xbox One new` -> the catalog title without `new`
- catalog connector fallback for RevSeller titles ending in `for`, such as `ARK Ultimate Survivor Edition for PlayStation 4`
- token-set same-system fallback for reordered catalog titles, such as `Rock Band the Beatles` -> `The Beatles: Rock Band`
- manual UI ASIN/price corrections propagate to matching purchase items
- manual match memory is supported through manual_item_matches once the SQL migration is applied
- reusable marketplace title cleaner before RevSeller normalized matching
- legacy Purchases sheet backfill script can fill missing ASINs and target sell prices by eBay order number
- manual eBay title and purchase-price overrides are supported with sync-preservation flags
- manual split purchase item rows are supported for multi-game eBay listings

Current result:
~760 successful matches

Recent legacy sheet backfill:
- source: Google Sheet "ebay purchases", Purchases tab
- script: integrations/backfill_purchase_items_from_purchase_sheet.py
- matched by eBay order number, with title/system disambiguation for multi-row orders
- filled 340 missing ASINs
- filled 2,141 missing target sell prices
- remaining after backfill: 37 missing ASINs, 62 missing target sell prices
- unresolved rows were left untouched when order matches were ambiguous or absent

Recent ASIN validation:
- script: integrations/validate_asins_against_purchase_sheet.py
- compares MBOP active purchase item ASIN quantities to the reference spreadsheet Purchases tab by eBay order number
- cleanup script: integrations/apply_sheet_asin_validation_fixes.py
- latest cleanup applied 31 spreadsheet-authoritative ASIN corrections
- latest validation scanned 2,879 spreadsheet rows and compared 2,825 orders
- 2,825 orders matched exactly by ASIN and quantity
- latest clean report: data/asin_validation_20260524_201926.csv

---

## Amazon SP-API Foundation

Status: READ-ONLY INVENTORY, LISTING, PLANNING, AND RETURN REPORT SYNC WORKING

Implemented:
- `integrations/amazon_spapi_client.py`
- `integrations/amazon_test_connection.py`
- `integrations/amazon_sync_fba_inventory.py`
- `integrations/amazon_sync_listing_status.py`
- `integrations/amazon_sync_inventory_planning.py`
- `integrations/amazon_sync_merchant_listings.py`
- `integrations/amazon_sync_return_recovery_reports.py`
- Login with Amazon refresh-token exchange
- LWA-only SP-API request support for the post-Oct-2023 auth model
- optional legacy AWS SigV4 signing only when `AMAZON_SP_API_USE_SIGV4=true`
- read-only allow-list for FBA inventory, Listings Items, and Product Pricing paths
- paginated FBA inventory summary sync
- FBA inventory pagination delay plus retry/backoff for Amazon 429/5xx responses
- read-only Listings Items status/issue sync for active Amazon inventory
- read-only merchant-listing report sync for active and inactive Amazon
  listings so MBOP has a broader seller SKU/MSKU catalog than current FBA
  stock alone
- read-only Reports API sync for `GET_FBA_INVENTORY_PLANNING_DATA`
- read-only Reports API imports for Amazon customer returns and reimbursements
- Amazon SKU upsert into `amazon_skus`
- point-in-time inventory snapshot inserts into `amazon_fba_inventory_snapshots`
- point-in-time listing snapshot inserts into `amazon_listing_snapshots`
- point-in-time inventory planning snapshot inserts into `amazon_inventory_planning_snapshots`
- latest listing snapshot view in `vw_latest_amazon_listing_snapshot`
- latest inventory planning snapshot view in `vw_latest_amazon_inventory_planning_snapshot`
- safe logging that avoids printing secrets or restricted data
- fail-safe behavior for rejected auth or rejected resource calls
- no restricted-data-token flow
- no Amazon Orders, buyer, address, or PII endpoints

Schema:
- `sql/2026-05-25_add_amazon_spapi_foundation.sql`
- `sql/2026-05-25_add_amazon_listing_snapshots.sql`
- `sql/2026-05-25_add_amazon_inventory_planning_snapshots.sql`
- `amazon_skus`
- `amazon_fba_inventory_snapshots`
- `amazon_listing_snapshots`
- `amazon_report_runs`
- `amazon_inventory_planning_snapshots`
- `amazon_return_recovery_cases`
- `amazon_return_recovery_events`
- `amazon_fba_customer_return_rows`
- `amazon_fba_reimbursement_rows`
- `amazon_fba_removal_order_detail_rows`
- `amazon_fba_removal_shipment_detail_rows`

Current validation:
- local syntax checks pass
- auth-only smoke test succeeded after credential correction
- inventory summary smoke test can run without AWS IAM credentials
- dry run fetched 50 summaries from the first page and normalized 50 SKU/snapshot rows
- limited write upserted 50 SKU rows and inserted 50 snapshot rows
- full sync fetched 6,292 FBA inventory summaries, upserted 6,292 SKU rows, and inserted 6,292 inventory snapshot rows
- active listing-status sync selected 296 current Amazon SKUs, inserted 296 listing snapshots, updated 296 Amazon SKU rows, and had 0 fetch failures
- Amazon merchant-listing sync can import active and inactive seller listings
  into `amazon_skus` for MSKU discovery and ASIN coverage even when an item is
  currently out of stock
- latest active listing snapshot set contains 49 rows with Amazon listing issues
- inventory planning dry run/write validation has parsed the Amazon planning report successfully
- latest all-sync inventory planning write inserted 295 planning snapshot rows
- Amazon FBA inventory snapshots now normalize reserved customer order, FC transfer, FC processing, future supply, researching, and unfulfillable damage/defect breakdowns from raw SP-API inventory details
- a follow-up full FBA inventory sync initially hit Amazon SP-API 429 QuotaExceeded; after adding retry/backoff and page pacing, the sync fetched 6,292 summaries, upserted 6,292 SKUs, and inserted 6,292 fresh inventory snapshots
- Amazon customer returns and reimbursements imports work for recent backfills
- Amazon removal order and removal shipment reports are allowed but currently
  unreliable: multiple one-day windows return `FATAL` with no
  `processingStatusDetails`, despite Seller Central showing removal orders;
  one historical narrow removal report succeeded once

Boundary:
Amazon seller/FBA data must stay in Amazon-specific tables and must not write to `purchases` or `purchase_items`.

---

## Keepa Catalog Intelligence

Status: FOUNDATION IMPLEMENTED / TOKEN-AWARE

Purpose:
Use Keepa read-only product data to support price-history review, sales-rank history, sales-frequency signals, and future ASIN validation.

Implemented:
- `sql/2026-05-25_add_keepa_product_snapshots.sql`
- `keepa_product_snapshots`
- `keepa_product_history_points`
- `vw_latest_keepa_product_snapshot`
- `integrations/keepa_client.py`
- `integrations/keepa_sync_products.py`

Current behavior:
- Keepa API key is read from `KEEPA_API_KEY`
- `KEEPA_DOMAIN_ID` defaults to `1` for Amazon US
- product sync defaults to dry-run mode
- `--plan-only` counts selected ASINs and Keepa token status without calling the product endpoint
- `--missing-only` excludes ASINs that already have a Keepa product snapshot
- `--stale-days` limits scheduled refreshes to ASINs without snapshots or with snapshots older than the configured age, ordered missing/oldest first
- `--min-tokens` skips product calls safely when available Keepa tokens are below the configured floor
- ASIN source defaults to canonical inventory: current Amazon FBA inventory plus MBOP purchase inventory before Listed
- raw Keepa product payload is preserved on `keepa_product_snapshots`
- normalized summary fields include current/average price signals, sales rank, sales-rank drops, offer count, review count, and rating
- normalized history points are optional via `--write-history`; raw history remains stored even when normalized points are not inserted

Latest validation:
- syntax checks passed for Keepa client and sync scripts
- dry run selected 5 ASINs, returned 5 products, parsed 1,868 potential history points, had 0 failures, and spent 10 Keepa tokens
- small write inserted 5 Keepa product snapshots and 0 history rows
- plan-only mode selected 409 canonical ASINs with 285 Keepa tokens available, so a broad sync was intentionally not run yet
- follow-up missing-only writes inserted 303 additional Keepa snapshots with 0 failures and no normalized history rows
- scheduled stale-refresh mode now keeps priority Keepa snapshots fresh without broad token-spending runs
- scheduled catalog-priority Keepa run currently uses `--source catalog_priority --limit 25 --batch-size 25 --stale-days 7 --min-tokens 25 --no-history --no-rating --write`
- latest scheduled Keepa write selected 1 stale active-Amazon ASIN, inserted 1 snapshot, and spent 5 tokens

Boundary:
Keepa is catalog intelligence only. It must not write to purchases, purchase_items, receiving, FBA shipment workflow tables, or Amazon seller workflow tables.

---

## Informed Repricer Intelligence

Status: READ-ONLY REPORT SNAPSHOT IMPORT WORKING

Purpose:
Use Informed Repricer report data to make the Aged Amazon Inventory Repricing Advisor more specific about manual repricer floor/rule review.

Implemented:
- `sql/2026-05-26_add_informed_repricing_snapshots.sql`
- `integrations/informed_repricing_client.py`
- `integrations/informed_sync_reports.py`
- `informed_report_runs`
- `informed_listing_snapshots`
- `informed_rule_snapshots`
- `vw_latest_informed_listing_snapshot`
- `vw_latest_informed_rule_snapshot`

Current behavior:
- `INFORMED_REPRICER_API_KEY` is read from `.env`
- the integration uses the read-only Informed Reports API only
- plan-only mode lists recent report requests and prints known MBOP report-type guidance
- report request/status/download flow is supported
- signed report download URLs are redacted before storing run metadata
- CSV/TSV/TXT and ZIP-contained report files are parsed defensively
- raw report rows are preserved on snapshot rows
- no Listings Management API feed/upload endpoint is called

Latest validation:
- official docs confirmed Reports API request/status/download behavior, that Reports API supersedes Export API, and that Listings Management API is the write/upload path
- plan-only discovery returned 0 recent report requests and made no report request
- `All_Fields_NextGen` dry run parsed 969 rows with 0 parse errors
- latest write mode inserted 968 Informed listing snapshots
- the Informed report provided SKU/MSKU values but no ASIN-shaped values, so advisor joins use seller SKU where ASIN is unavailable
- repricing advisor API now returns Informed rule, current price, min/max price, Buy Box price/status, repricing-enabled flag, price-gap calculations, and an Informed note where snapshots are available
- Informed rule IDs are mapped to operator-friendly names through `informed_rule_name_overrides` because the listing report exports strategy IDs but not display names

Boundary:
Informed is advisory repricer intelligence only. It must not modify Informed rules, min/max prices, managed status, Amazon prices, purchases, purchase_items, Amazon snapshots, Keepa snapshots, receiving rows, or FBA workflow rows.

---

## Aged Amazon Inventory Repricing Advisor

Status: FIRST SLICE IMPLEMENTED

Purpose:
Identify active Amazon FBA inventory that has aged long enough to need manual repricing, liquidation, removal, or more data before the operator makes an Informed.co/Seller Central decision.

Implemented:
- `/api/amazon/repricing-advisor`
- `/repricing`
- shared navigation entry named Repricing
- backend-owned recommendation tiers and thresholds
- backend-owned advisor buckets that separate pricing work, inventory/listing exceptions, and missing data
- backend-owned target price recommendations for aged pricing rows
- dense operational table with tier, ASIN/SKU, title, quantity, age, cost, capital, current/list price, Keepa Buy Box, Keepa 90-day average, sales-rank signal, listing issue, recommendation, and reason
- competition drawer on each row showing stored Keepa offer-level competitor detail when available
- filters for tier, advisor bucket, age bucket, missing data, issue-only, and Keepa coverage

Backend inputs:
- latest Amazon FBA inventory snapshots
- `amazon_skus`
- latest Amazon listing snapshots/issues
- latest Amazon FBA Inventory Planning snapshots
- InventoryLab active inventory backfill
- `inventory_positions`
- latest Keepa product snapshots
- latest stored Keepa raw offer payload, when snapshots were captured with offer-level data
- latest Informed Repricer listing snapshots
- manual Informed rule-name overrides

Current recommendation rules:
- Amazon FBA Inventory Planning age buckets are the preferred active-Amazon age source
- InventoryLab/MBOP date context is fallback only when Amazon planning data is missing
- Healthy: fallback age under 60 days with required data and no major issue
- Watch: currently filtered out of the action list unless a row has an actionable issue
- Reprice: Amazon 91-180 day bucket, or fallback 90-179 days old
- Liquidate: Amazon 181+ day bucket, or fallback 180+ days old
- Remove / eBay: unsellable quantity or non-buyable/suppressed listing status
- Needs Data: missing ASIN, cost basis, age/date context, pricing context, Keepa snapshot, or Informed snapshot
- advisor bucket `Pricing`: aged sellable inventory without listing/condition exceptions
- advisor bucket `Inventory / Listing Issue`: unsellable or suppressed/non-buyable inventory where price changes alone may not help
- buyable/discoverable listings with Amazon catalog metadata issues are ignored because there is no operator action unless the listing becomes suppressed or inventory becomes unsellable.
- advisor bucket `Missing Data`: rows missing required repricing context
- Reprice target price uses 3% below Buy Box/reference, with a cost + 10% floor
- Liquidate target price uses 8% below Buy Box/reference, with a cost + 10% floor
- target markdowns are adjusted by Informed current-velocity where available: stronger recent sales get gentler markdowns, no recent sales get firmer markdowns
- sales velocity is classified from Informed `current-velocity` as the temporary 30-day sales source; Amazon planning shipped-unit fields remain stored but are not trusted for the operator's actual sales velocity
- rows with any Informed sales in the last 30 days are excluded from the aged inventory action list even when Amazon planning age is over 90 days
- Informed notes flag stale inventory where current price is above Buy Box, min price appears above Buy Box, repricing is disabled, or a rule assignment is missing
- Informed column displays the friendly rule name when an override exists and keeps the numeric rule ID as secondary traceability
- rows under 90 days old are excluded from the action list unless they have an actionable issue
- normal inbound/FC-transfer movement is displayed as inventory detail, but is not treated as an operator-action issue by itself
- competition drawer summarizes FBA/MFN offer counts, observed stock, lowest FBA/MFN price, Buy Box seller, and per-offer seller/fulfillment/price/stock signals from the stored Keepa payload
- competition drawer uses Keepa `liveOffersOrder` when present so it shows currently live offers, filters offers to the same condition as the operator's listing when condition is known, keeps the Buy Box row first, and sorts the remaining offers by landed price from low to high
- Keepa offerCSV rows are parsed as latest time/price/shipping triples so MFN landed price includes both item price and shipping
- competition drawer identifies the operator's Amazon seller ID, labels that row as You, highlights it, and can add an MBOP-derived own-offer row if Keepa does not return the operator's live offer
- Keepa sync supports a selective `--stock` flag that requests offer stock detail; when Keepa returns live `stockCSV`, the drawer uses the latest value for competitor stock
- Informed reports provide the operator's own stock quantity but do not expose competitor stock counts in the imported report
- repricing advisor rows can be snoozed for 30 days via `amazon_repricing_advisor_snoozes`; the page defaults to Not Snoozed, can show All, and splits visible stats between active and snoozed buckets
- if stored Keepa data only has summary fields, the drawer shows that offer-level data is missing and recommends targeted Keepa offer sync for that ASIN

Latest validation:
- Next.js production build passed
- Amazon inventory planning report write inserted 295 planning snapshot rows in the latest all-sync run
- Informed `All_Fields_NextGen` report imported 968 listing snapshot rows in the latest all-sync run and joins to advisor rows by seller SKU
- Amazon planning shipped-unit fields are stored for reference, but Informed `current-velocity` is currently used as the operator-facing 30-day sales signal
- action-list counts and capital totals are live API output because snoozes, Informed velocity, and Keepa refreshes can change the visible queue
- `/repricing` rendered successfully with HTTP 200

Boundary:
This is not an automated repricer. It does not write prices to Amazon, does not call Amazon write endpoints, does not modify Informed.co, and does not write to purchases, purchase_items, receiving, or FBA shipment workflow tables.

---

## Unified Inventory State And Reconciliation

Status: FIRST SLICE IMPLEMENTED

Purpose:
Provide a normalized, derived inventory-position layer that can answer:
- what MBOP believes is owned
- where the inventory physically is
- what marketplace it is intended for
- what Amazon FBA currently reports
- what needs operator review before inventory confidence is high

Implemented:
- `sql/2026-05-25_add_inventory_state_reconciliation.sql`
- `inventory_positions`
- `inventory_movements`
- `inventory_reconciliation_events`
- `inventory_reconciliation_event_items`
- `vw_inventory_position_summary`
- `vw_latest_amazon_fba_inventory_snapshot`
- `vw_latest_amazon_listing_snapshot`
- `vw_open_inventory_reconciliation_items`
- `integrations/inventory_reconcile.py`
- `sql/2026-05-25_add_inventorylab_legacy_active_inventory.sql`
- `integrations/inventorylab_active_inventory_backfill.py`
- `sql/2026-05-26_add_inventorylab_inventory_valuation_snapshots.sql`
- `integrations/inventorylab_inventory_valuation_import.py`
- dashboard Inventory Visibility section backed by inventory summary/reconciliation views

Current behavior:
- workflow tables remain authoritative
- the reconciliation script rebuilds derived current inventory positions from purchases, purchase_items, FBA shipment rows, and latest Amazon FBA snapshots
- state is modeled across separate dimensions: inventory state, physical location, marketplace intent, listing channel, operational status, and condition/disposition
- Amazon FBA snapshot inventory is projected into Amazon-specific inventory positions
- Amazon listing-status snapshots are consumed as reconciliation findings only, not as additional inventory units
- InventoryLab historical active-inventory backfill can provide legacy cost/date context for current Amazon FBA inventory
- InventoryLab inventory valuation snapshots provide the legacy opening-balance valuation for current Amazon FBA inventory
- canonical current inventory is defined as current Amazon FBA inventory plus MBOP purchase inventory that has not yet reached the Listed workflow state, plus current non-historical FBA shipment links on the way to Amazon
- Amazon-bound purchase inventory with `current_status = listed` and no current FBA shipment link is treated as historical/sold-through in the derived purchase projection; current FBA shipment links are projected as `outbound_to_amazon`
- dashboard Amazon FBA value prefers the latest InventoryLab valuation snapshot when available, while MBOP remains authoritative for received, ordered, and outbound inventory
- inventory value rollups use MBOP outbound shipment cost only for quantities still unresolved by Amazon receiving/availability data and avoid double-counting Amazon-received shipment value
- reconciliation currently compares MBOP Amazon-intended inventory to latest Amazon FBA inventory at ASIN level and surfaces Amazon listing issue/suppression signals
- reconciliation ignores Amazon listing/catalog issue signals when Amazon still
  reports sellable FBA units for the ASIN; buyable inventory with catalog
  metadata issues is not an MBOP problem queue item
- old open reconciliation findings are deferred when a new reconciliation run writes current findings

Latest validation:
- InventoryLab active inventory import read 951 rows, skipped 653 inactive rows, matched 298 active rows by MSKU, found 0 ambiguous rows, and upserted 298 legacy backfill records
- InventoryLab valuation import read 297 rows, found 0 missing MSKUs, 0 missing total values, 0 duplicate MSKUs, and upserted a $13,453.87 / 761-unit legacy Amazon FBA opening-balance valuation
- inventory reconciliation loaded 298 InventoryLab cost/date overlay rows
- latest write run projected 2,943 MBOP positions, 451 Amazon positions, and 392 open findings after adding current FBA shipment outbound projection
- current Amazon shipment `FBA19F8YW7CV` now has 216 linked shipment rows and 277 units, but projects $0 as `outbound_to_amazon` because Amazon reports all 277 units received
- latest reconciliation includes 55 Amazon stranded/suppressed listing findings from the read-only Listings Items snapshots
- 310 Amazon inventory positions currently carry InventoryLab legacy cost/date context
- Next.js production build passed after dashboard API/UI updates

Boundary:
This layer is derived and additive. It does not replace purchases, receiving, FBA shipment preparation, Amazon SP-API snapshot ownership, or workflow-owned cost updates on purchase_items.

Product identity:
ASIN is MBOP's primary Amazon inventory identity. MSKU/Seller SKU remains stored for Amazon traceability and InventoryLab row matching, but MBOP is not currently building a separate SKU-to-purchase mapping workflow.

First-pass limitation:
Amazon reconciliation is intentionally noisy while MBOP separates current Amazon inventory from historical purchase/listing records. Findings are meant to drive inventory confidence work, not imply all mismatches are defects.

Known follow-up:
- hold `amazon_unknown_to_mbop` and `quantity_mismatch` cleanup until the 2025
  Amazon sales backfill and eBay purchase FIFO allocator are complete, then
  rerun reconciliation and review the smaller remaining set. ASIN `B002BRYXRQ`
  is an example that should have an eBay purchase source unless the purchase is
  older than the 2025-forward operating window.
- returned-to-seller Amazon customer returns now have an operational first
  slice in Amazon Return Recovery. Manual removal orders and broader removal
  shipment/order ingestion remain future work while Amazon support investigates
  removal report `FATAL` failures.
- Amazon-side receiving/lost/damaged/customer-return discrepancies are deferred
  to a future Amazon Inventory Discrepancy workflow.

---

# Current Frontend State

## App Shell

Status: OPERATIONAL

Implemented:
- compact shared left-side navigation
- Dashboard, Purchases, Receiving, Amazon FBA, Repricing, and Reconciliation menu items
- active mode highlighting
- content remains dense and table-focused
- implementation lives in web/app/AppShell.tsx

---

## Dashboard UI

Status: OPERATIONAL FIRST PASS / INVENTORY VISIBILITY ADDED

Implemented:
- dashboard workspace at /dashboard
- dashboard API route at /api/dashboard/purchases
- monthly purchase units and total cost view grouped by year/month
- pivot-style table inspired by the legacy Excel purchase summary
- horizontal monthly cost chart for quick outlier/completeness scanning
- purchase completeness summary for active rows
- receiving backlog summary for Delivered and Shipped (No Tracking) rows
- shipment prep backlog summary for Received Amazon-bound FBA candidates
- workflow aging buckets for receiving and FBA prep
- order problem counts for past-ETA, stale/no-tracking, and exception/return-pending rows
- Inventory Visibility section backed by the normalized inventory-position and reconciliation layer
- dashboard now places Inventory Visibility first and removes the old top Total Units / Total Cost / Months row
- inventory metrics focus on Canonical Units, Amazon FBA Sellable, and MBOP Cost Basis
- Inventory Value By Location table with units and total cost for At Amazon FBA, On the way to Amazon FBA, Received, Ordered and not received yet, and Total
- inventory value summary showing Amazon/current inbound inventory value,
  pre-Amazon purchased inventory value, and Amazon Finance operational cash
  source fields without MBOP-owned YNAB or business-value totals
- open reconciliation findings moved off the main dashboard to `/inventory-reconciliation`
- `/inventory-reconciliation` explains finding source and operator follow-up patterns for MBOP/Amazon quantity, stranded, suppressed, unsellable, and mapping issues
- dashboard excludes Return Opened rows
- dashboard excludes Cancelled rows
- dashboard excludes purchase items marked exclude_from_purchase_reporting once the reporting-exclusion SQL migration is applied
- dashboard aggregation uses vw_purchases_dashboard.unit_cost multiplied by quantity
- frontend only renders API-provided aggregates and does not recalculate landed cost
- `integrations/amazon_sync_finance_balances.py` stores read-only Amazon Finance cash snapshots in `amazon_finance_balance_snapshots`
- Amazon Finance snapshots no longer use MBOP YNAB transaction matching;
  `in_transit_to_bank` is Amazon Processing transfers only
- MBOP business-value snapshot production and dashboard history graphs are
  retired now that ZFI owns ongoing business-value history
- Purchases workspace now has separate tabs for the normal editable purchases table and an Order Problems table
- Purchases `Missing Data` filter keeps ASIN/sell-price/system/Amazon-title cleanup in the normal editable view
- Purchases Order Problems tab shows delivery candidates, return/refund follow-up, missing-item/replacement follow-up, and cancellation refund confirmation with consolidated issue/status columns and current-filter stats

Current purpose:
Help identify purchase data completeness, receiving backlog, shipment prep backlog, workflow aging, and exception/missing-data visibility from one operational screen.

Recent reconciliation:
- 2024 and 2025 dashboard totals match the legacy Excel pivot exactly
- 2026 variances are primarily returns/cancellations and split-row quantity/cost differences between MBOP and the legacy spreadsheet
- zero-cost NBA 2K22 historical rows from order 16-14113-30387 were excluded from reporting after confirming corrected received quantities elsewhere
- personal purchase and business supply reporting exclusions were identified for migration-backed cleanup
- eBay purchases after 2026-05-15 are MBOP-canonical because the legacy spreadsheet was no longer maintained for new purchases
- a prior exclusion of 13 post-2026-05-15 MBOP-only resale rows was reversed
- no strict after-2026-05-15 MBOP-only rows were found on the legacy Returns tab during that reconciliation
- legacy Returns-tab matches were normalized for 2026: 26 rows to Return Opened and 13 rows to Cancelled
- one-time cleanup corrected duplicate rows, split-row quantities, partial-return quantities, one returned/refunded spreadsheet-missing order, one single-item partial refund, and three CAD purchase costs
- active dashboard total now matches the legacy pivot unit count: 4,806 units
- active dashboard cost is $84,840.36 versus the legacy pivot $84,836.31, leaving a $4.05 MBOP-over-spreadsheet variance attributed to known spreadsheet mistakes

Current reconciliation boundary:
The legacy spreadsheet is useful for historical data before 2026-05-16. For purchases on or after 2026-05-16, MBOP is the canonical purchase source.

---

## Purchases UI

Status: OPERATIONAL / COMPONENTIZED

Implemented:
- purchases workspace in Next.js / React
- API-route-only data access
- purchase table extraction
- detail drawer extraction
- editable price cell extraction
- filter bar extraction
- metric extraction
- usePurchases hook for loading, save status, errors, and API mutations
- local documentation in web/app/purchases/README.md
- dense table layout pass
- matched Amazon title display with eBay title subtitle
- simplified ASIN column links
- status filter uses stored backend-owned purchase_items.current_status
- ETA column uses carrier estimated delivery when available, otherwise eBay estimated delivery, and delivered date when delivered
- date formatting treats shipment dates as date-only to avoid UTC/local timezone shifts
- detail drawer status matches the table's stored operational status
- detail drawer carrier status shows carrier/shipment fields only
- detail drawer shows "--" for Amazon Title when ASIN is missing
- detail drawer saves eBay title, Amazon title, purchase price, system, ASIN, and sell price together
- detail drawer can edit system from the canonical system pick list
- detail drawer can mark an item Return Pending for return/refund follow-up
- detail drawer can create a manual split item row for multi-game eBay listings
- search input includes an inline clear button
- table headers use server-side sorting through /api/purchases
- status filter includes Received and Listed workflow statuses
- Missing Data includes missing ASIN, invalid ASIN placeholder, missing sell price, missing system, or missing Amazon title for rows with an ASIN
- purchases API uses server-side filtering, sorting, and paging from vw_purchases_dashboard
- purchases API filters directly on backend-normalized purchase_items.current_status
- purchases list payload is lean; detail-only metadata is hydrated only for returned page rows
- purchases and receiving APIs hide purchase items marked exclude_from_purchase_reporting
- purchases API excludes reporting-excluded rows before database pagination so pages are full usable pages
- purchases client also filters reportable-excluded rows before storing fetched or cached rows
- default purchases status filter is Open Purchase Work, with All Status available for full history
- purchases UI browser caching is temporarily disabled for server-side performance testing
- purchases cache key was bumped after reporting-exclusion fixes so stale non-resale rows are not reused
- purchases cache key was bumped again after backend status normalization so stale derived-status filter results are not reused
- purchases Refresh now clears all purchases query-cache entries before reloading
- purchase and Order Problems detail drawers include editable operator notes
  stored on `purchase_items.notes` for unusual item/order context

Current architecture:
web/app/page.tsx is now the composition layer.
/api/purchases owns list filtering, sorting, pagination, and summary counts.

Primary remaining UI opportunity:
iterate on ASIN review and operational throughput without merging receiving workflow concerns.

Recent backend update:
- eBay buyer purchase sync now populates purchase_items.system from recognized
  eBay title platform terms and can fall back to eBay Browse item
  `localizedAspects.Platform` when the Trading API order title omits the
  platform.
- eBay buyer purchase sync preserves workflow-owned statuses: Cancelled, Listed, Received, Return Opened, and Return Pending
- eBay buyer purchase sync writes canonical non-locked statuses such as No Tracking, Shipped (No Tracking), Awaiting Carrier Scan, and Delivered
- EasyPost sync/webhook updates linked purchase_items.current_status from carrier state while preserving workflow-locked statuses
- one-time backend status backfill normalized 83 purchase item statuses from older ordered/in-transit/delivered placeholders
- existing empty systems were backfilled where recognized
- RevSeller enrichment no longer applies unique-title matches without a recognized system
- RevSeller enrichment can use optional OpenAI structured-output review for
  deterministic misses. AI sees only same-system RevSeller candidates, cannot
  invent ASINs, and is accepted only above a high confidence threshold.
- RevSeller enrichment now scans only Open Purchase Work rows and skips
  reporting-excluded rows, aligning its candidate set with the default
  Purchases list.
- system names were normalized to operator-facing display values
- purchase_items.amazon_title was added and backfilled from RevSeller where ASIN/title data was available
- `integrations/backfill_amazon_titles_from_keepa.py` fills missing
  Amazon-title display values for rows that already have an ASIN, without
  changing ASIN, system, price, cost, status, or workflow state
- Amazon search links and RevSeller matching now share marketplace-title cleaning semantics
- marketplace-title cleaning was refined from the 100-row missing-ASIN training sheet
- RevSeller enrichment now safely handles leading `New` as condition text only as a same-system fallback, which corrected order `20-14670-25041` to ASIN `B08MG5FYS6`
- RevSeller enrichment now handles unique same-system token-set matches, which corrected order `20-14670-25040` to ASIN `B001TOQ8LG`
- RevSeller enrichment now handles trailing condition `new`, publisher noise, common `survior` typo correction, and safe trailing `for` catalog variants, which corrected orders `20-14670-25046` and `20-14670-25045`
- RevSeller enrichment normalizes the common `Nintedo` catalog typo to
  `Nintendo`, which allowed order `09-14753-23886` to enrich as Wii / ASIN
  `B004NB1BV4`.

Recent one-time status backfill:
- source: reference Google Sheet "status" tab
- script: integrations/backfill_status_from_reference_sheet.py
- explicit sheet statuses were applied to purchase_items.current_status
- Listed rows were backfilled to `listed`
- Received rows were backfilled to `received`
- blank sheet statuses were skipped and left as their existing MBOP operational statuses
- one mixed-status quantity row was split so one unit could be Listed and one Received

Manual override schema:
- sql/2026-05-23_add_purchase_item_manual_overrides.sql adds purchase item flags for manual title overrides, manual unit-cost overrides, and manual split child rows
- eBay buyer purchase sync preserves manual title/unit-cost overrides and skips manual split child rows during fallback matching

---

## Receiving UI

Status: FIRST SLICE IMPLEMENTED

Implemented:
- separate receiving workspace at /receiving
- local documentation in web/app/receiving/README.md
- receiving API route at /api/receiving
- receiving API applies the ready-to-receive status filter before returning rows
- scan-first search field with autofocus
- search supports order number, tracking number, scanned carrier barcode payloads, and title text
- queue includes Delivered and Shipped (No Tracking) operational statuses
- single search result auto-opens the receiving detail view
- multiple search results remain filtered for manual row selection
- receiving queue table columns are sortable
- receiving queue displays the count of items ready to receive, and matching count while searching
- detail view shows all rows for the same tracking number, or same purchase when tracking is unavailable
- detail view links eBay title to the eBay listing when a supplier listing URL or eBay item ID is available
- detail view links Amazon title to Amazon using ASIN
- Amazon title display appends an operator-facing system suffix when the stored title omits the system
- detail view shows system/platform near the title and supports Ctrl+Enter/Cmd+Enter to receive plus Escape to close without receiving. Plain Enter is ignored so scanner suffixes cannot accidentally receive a just-opened detail view.
- per-item quantity received input
- per-item return checkbox
- per-item marketplace pick list, defaulting to Amazon
- per-item ASIN and sell price inputs
- Received button is disabled until Amazon-bound received items have ASIN and sell price
- save marks items Received or Return Pending
- partial received quantity splits remaining quantity into a new no-tracking purchase item
- marketplace is saved only on received items
- received_date is saved on received purchase items using the local receiving date
- receiving saves now require an explicit UI confirmation token from the detail
  action. The old plain-Enter receive shortcut was removed in favor of the
  button/Ctrl+Enter path so scanner Enter suffixes cannot accidentally mark a
  just-opened package as received.
- when an Amazon-bound item is received, MBOP starts a small background pricing
  refresh for that ASIN so Keepa price context and Amazon Product Fees cache can
  be available before FBA shipment prep

API behavior:
- /api/receiving hydrates purchase item metadata from purchase_items in chunks to avoid large PostgREST `in (...)` request failures
- receiving rows include amazon_title, supplier_sku, supplier_listing_url, ebay_listing_url, marketplace, and received_date where available
- /api/receiving enforces ASIN and sell price before marking Amazon marketplace items Received
- eBay marketplace items can be received without Amazon title, ASIN, or sell price
- Cancelled is a purchase-item workflow status and is reserved for cancellation/refund follow-up, not receiving verification

Schema:
- sql/2026-05-23_add_receiving_fields.sql adds nullable purchase_items.marketplace with Amazon/eBay allowed values and nullable purchase_items.received_date for received-date reporting

Pending:
- decide image source for eBay listing images

---

## Send To Amazon UI

Status: PREP AND SHIPMENT TRACKING FIRST SLICE IMPLEMENTED

Implemented:
- separate Send to Amazon workspace at /fba
- FBA API route at /api/fba-shipments
- Prep Queue and Shipments tabs
- received Amazon-bound purchase items are grouped into one row per ASIN
- grouped rows show ASIN, Amazon title, system, weighted cost per unit, sell price, quantity, oldest purchase date, and supplier
- grouped rows now show Buy Price, editable Sell Price, Last Sold, current Buy
  Box, Keepa 90-day Buy Box, Amazon estimated fees, Profit/ROI, and an ASIN link
  to Amazon
- rows are sorted by system and Amazon title
- shipment stats show ASIN count, total units, total cost, total sell value,
  total profit, and total ROI; the smaller shipment-entry summary still shows
  currently selected units/cost
- the Prep Queue `Update Pricing` action runs the lightweight `fba-pricing` sync
  group for received FBA prep rows rather than making marketplace calls on page
  load
- `amazon_fee_estimates` stores cached SP-API Product Fees estimates. FBA
  Profit/ROI uses cached non-referral fees and recalculates referral fee from
  the cached referral percentage when the operator edits sell price, so the row
  updates immediately after save without an Amazon call
- the Sell Price cell warns when the saved price is below Last Sold, current Buy
  Box, and 90-day Buy Box average
- clicking an ASIN highlights the last-opened prep row so returning from Amazon
  is easier to orient
- CSV export uses the currently selected quantities for InventoryLab import
- CSV export labels the target sell price column as List Price
- CSV export includes an `MSKU` column immediately after ASIN when a preferred
  Amazon FBA seller SKU is available from `amazon_skus`
- shipment input is labeled Amazon Shipment ID and uses an Amazon shipment ID example placeholder
- detail expansion shows supplier order ID, Amazon title, ASIN, received quantity, quantity to send, and unit cost for underlying purchase items
- quantity-to-send supports excluding a specific unit from an FBA shipment
- saving with a shipment ID links included items to fba_shipments/fba_shipment_items and moves included quantities to Listed
- saving Amazon Return Recovery source rows uses
  `fba_shipment_source_items` as the durable non-purchase bridge instead of
  writing to `purchase_items`
- saved current shipment links are projected as outbound-to-Amazon inventory value
- partial included quantities split the remaining quantity into a Received split child row
- same-ASIN Amazon title fallback fills FBA display titles when a Received row has ASIN but blank amazon_title
- rows with no stored Amazon title display an explicit Missing Amazon title indicator instead of silently using the eBay title
- Shipments tab lists saved Amazon shipment IDs, MBOP status, FBA status, fulfillment center, delivery/ETA, milestone dates, sent/received/missing units, FBA availability, cost, attention flags, and last sync
- shipment delivery display shows delivered date with a small `delivered` label when carrier delivery is known, otherwise carrier ETA when available
- status lines are prefixed with `MBOP:` and `FBA:` so local workflow state and Amazon state are visually distinct
- the current SP-API shipment sync can refresh shipment/item status and availability by known shipment ID, but Amazon did not expose tracking, pickup, or delivery dates for `FBA19F8YW7CV` through the tested read endpoints

Schema:
- sql/2026-05-24_add_fba_shipments.sql adds fba_shipments and fba_shipment_items
- sql/2026-06-13_add_fba_shipment_tracking_workflow.sql adds shipment status, carrier/tracking, milestone, availability, cost, attention-flag, raw payload, and event-history fields
- historical Listed items should be linked to legacy_listed_no_shipment_id when no real shipment ID will be backfilled

## Wholesale purchasing

Phases 1-3B and the refinement schema are deployed. Phase 3 adds immutable dual-price True ROI evaluations, 30-day inventory capacity, informational risk/supplier history, reversible review decisions, the `/wholesale` workspace, and idempotent draft commitments. The refinement uses exactly Ready to Review, Order List, and Full Import; the table is the evaluation workspace, candidate comparison preserves both discovery branches, and pass resurfacing is reason-specific. Drafts are buying intent only and are not purchases, inventory, submitted supplier orders, or accounting. See `docs/WHOLESALE_PHASE2.md`, `docs/WHOLESALE_PHASE3.md`, `docs/WHOLESALE_PHASE3B.md`, and `docs/WHOLESALE_PHASE3B_REFINEMENT.md`.


## Phase 3 resume checkpoint - 2026-09-13 (latest)

**FAILED SAFETY GATE ? SHADOW ONLY.** Original seven positives now retained; original four negatives deterministic. Field accuracy 16/50 ? 48/50. Fresh 600-row capture (28 Buy List / 50 Closest Excluded / 2 Business Excluded / 33 holds) exposes four new hard-excluded good Buy List pairs, one Review-origin good loss, and the held full-source FFXIV positive downgrade. New exact counterexamples are frozen; do not treat passing the old seven as a pass.

No new commit/push/deploy/refresh or production write. Working changes remain uncommitted on base 0ab2a01. Production remains web145 / scheduler92; all 20 schedules unchanged. Readback checked 600 rows with no drift/new action, but no atomic write guard was exercised. Old nine Phase 3 artifacts remain hash-identical. Authenticated production UI verification remains unavailable.

See [the resume report](docs/sourcing_phase3_resume_2026-09-13.md) and [new manifest](docs/sourcing_phase3_resume_manifest_2026-09-13.json) for exact IDs, losses, tests, hashes and continuation. Keep the matcher shadow-only and stop after Phase 3's failed gate. Do not use either old or new capture for a later write without recapture and full validation.


## Resume from the second failed gate - 2026-09-13 (latest)

All six full-source blockers now pass identity admission; all original seven positives and four negatives remain correct. Annotated field accuracy is 49/50 (98%). The separate strict receiving-assertion replay still fails: 421 unchanged records deduplicate to 417 exact pairs, with 189 Match / 223 Conflict / 5 Review. The four-record difference is duplicates, not missing references. Some failures are parser errors (year/quantity/abbreviation); others are contradictory receipt-item versus whole-listing/ASIN evidence and cannot be automatically relabeled.

**FAILED SAFETY GATE - SHADOW ONLY.** No new commit/push, deploy, provider search, refresh or production write. Fresh capture remains 28/50/2 with 33 holds and 600 deduplicated rows. Six targeted losses are fixed, but the strict failures and unfinished full routing/atomic refresh guard prevent activation. Production remains web145 / scheduler92; all 20 schedules unchanged. Changes remain uncommitted on 0ab2a01. Authenticated production UI remains unverified.

See [the latest report](docs/sourcing_phase3_second_resume_2026-09-13.md) and [manifest](docs/sourcing_phase3_second_resume_manifest_2026-09-13.json). Prior 9 + 13 frozen artifacts are preserved. Continue Phase 3 only from the strict source-tier evidence, not from a passing six-case subset; recapture mutable state before any future write.
