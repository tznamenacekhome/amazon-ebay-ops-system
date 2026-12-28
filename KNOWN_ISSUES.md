# KNOWN_ISSUES.md

## FBA historical age recovery pending (2026-12-27)

The normalizer/advisor is deployed; execution and verification limits are tracked in
[the release receipt](docs/aws/RELEASE_2026-12-27_FBA_AGE_NORMALIZATION.md).
The December 25 saved report still has 55 omitted oldest-age units across ten
SKUs and 956 all-blank age records materialized as zero. The deployed worker's
read-only replay verified the correction but deliberately did not change
stored totals. The guarded default-rollback recovery still awaits separate
approval. No new Amazon report was requested for deployment verification.
See the [reconciliation and backfill plan](docs/fba_inventory_age_normalization_2026-12-26.md).

## Remaining workflow release limits (2026-12-24)

The combined FBA/MF generation and local eBay-disposition release has passing
targeted tests and a reconciled additive migration. Authenticated production
screen verification is blocked by the unavailable computer-use helper
(`os error 3`). See the [release receipt](docs/aws/RELEASE_2026-12-24_REMAINING_WORKFLOWS.md).
Export identifiers use known-listing collision checks, not a global reservation
ledger. Existing saved CSVs retain their original identifiers, including blanks.
GOFO automatic standalone tracking remains unresolved; the committed
[investigation](docs/gofo_tracking_investigation_2026-12-21.md) documents the
already-applied manual correction and provider-configuration follow-up.

## Sourcing follow-up limits (2026-12-24)

- The missing-retry, redundant outer-pass and resolved-paused-parent failures
  found December 22–24 are corrected in worker210. A blocked coverage stop now
  exits nonzero. A partial run with retained reviews is not proof of failed
  discovery, nor is healthy orchestration proof that every listing qualified.
- `Previously Presented` currently means the row is not tagged New This Run.
  A new, not-yet-batched row can receive that label without a prior presentation
  record. It is not evidence of an operator dismissal. This badge remains a
  presentation follow-up, not part of the completed all-options change.
- Run summary counters can lag while chunks are in progress; use actual ECS
  status, child receipts and cycle metrics for progress, then terminal receipts
  for final counts. Evaluation-record counts are not actionable Buy List counts.
- Guarded restoration wrote three options and skipped 14 protected rows.
  Preview qualification does not authorize overriding lifecycle/operator history.
  All three restored rows subsequently received Purchased/Offer Made actions,
  so their absence from Buy List is expected; inspect Purchased Pending Match.
- Amazon fallback URLs were verified in production links; Keepa extension
  behavior and Amazon's future redirect behavior were not independently tested.

See [release verification](docs/sourcing_all_listing_options_2026-12-24.md) and
[operator troubleshooting](docs/aws/MBOP_AWS_OPERATIONS_RUNBOOK.md).

## Sourcing blocked by Supabase capacity - September 15, 2026

September 14 sourcing exhausted its swap-headroom preflight; September 15 exhausted disk headroom. Authorized September 15 remediation expanded disk from 8 GB to 32 GB and compute from Small (2 GB RAM) to Medium (4 GB). Both capacity blockers cleared: 24.58 GiB disk free, 3.16 GiB RAM available, 100% swap free, PostgreSQL up and tiny read successful at 19:03:09 UTC. One authorized sourcing rerun (`33f583b3-41bf-4f26-bea5-0fc2b2e81877`) passed its unchanged production gate and started Daily catalog sourcing; the full run subsequently completed successfully at 21:10:05 UTC, with all five stages successful. See [upgrade and run evidence](docs/supabase_capacity.md) and [original failure evidence](docs/purchase_metrics_sourcing_fixes_2026-09-15.md). Across 125 run samples, available RAM stayed above 1.459 GiB and swap above 99.9977% free, with no OOM or capacity waits. [Completed run review](docs/sourcing_medium_run_review_2026-09-15.md).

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


## Phase 3 ground truth insufficient — 2026-09-13

The prior 417-row “strict receiving” label overstated provenance: UI/API default correct_item, and the intelligence builder calls any ASIN-assigned purchase verified. The [reconciliation](docs/sourcing_positive_evidence_reconciliation_2026-09-13.md) records zero qualifying Tier A pairs, 26 unresolved receiving assertions, four current ASIN discrepancies, demonstrated field defects and a 16-row manual-review queue. No activation, refresh or deployment is authorized by this audit. Phase 3 remains shadow-only; atomic refresh protection and authenticated production UI verification remain outstanding.

This file tracks active issues, monitor items, and deferred decisions for Midnight Blue Operations Platform (MBOP).

Last reviewed: 2026-08-22

# Active Issues

## ZFI Buying Acquisition-Cost Preflight

Status: RESOLVED / PRODUCTION ACTIVATED 2026-09-07

The proportional multi-product refund fix is deployed and verified through
purchase-item payloads and FIFO source lots. The approved Buying contract,
credentials and shared-lock ECS refresh are active. Rare sales-tax differences
remain outside this scope by operator instruction. No historical cost backfill
or sales COGS recalculation was performed. Normal ingestion only changed
import-batch metadata during smoke testing; business facts were unchanged.
See [activation evidence](docs/ZFI_BUYING_ACTIVATION_2026-09-07.md).

## Sourcing Catalog Transient Supabase Delays

Status: MITIGATED / MONITOR NEXT SCHEDULED RUN

Problem:
System Health frequently showed `Sourcing Catalog` as delayed because the
`mbop-sourcing-catalog` scheduler group ended `degraded`. The 2026-08-22
CloudWatch stream confirmed transient Supabase failures, not a missing
EventBridge schedule: daily catalog sourcing hit statement timeout `57014`
during coverage-cycle creation, and Matching Intelligence rescoring hit
Cloudflare/Supabase `521` while fetching sourcing candidates.

Current mitigation:
- Sourcing finalization, coverage-cycle creation, scoring candidate fetches,
  and Matching Intelligence rebuild writes now retry transient Supabase
  timeout/connectivity failures.
- System Health now includes `Daily catalog sourcing` in the Sourcing Catalog
  group drawer so future degraded runs expose the actual job status.
- Monitor the next scheduled `mbop-sourcing-catalog` run after deployment.
- Details: `docs/sourcing_catalog_health_hardening_2026-08-22.md`.

## Video Game Identity Engine Deployment Pending Full Validation

Status: BLOCKED / TOOLING LIMIT

Problem:
The deterministic video-game identity parser/comparator is implemented and
locally validated, but deployment is intentionally blocked until the remaining
full production-read safety validation can run. The Codex escalation reviewer
rejected additional networked production reads because the session usage limit
was reached until 2026-08-07 21:05.

Current mitigation:
- No deployment or write-mode reprocessing has been run for this engine.
- Local tests and build pass.
- Confirmed-positive safety rerun showed 85 current hard-blocked authoritative
  positives versus the prior documented 95 baseline, with zero authoritative
  confirmed-positive hard blocks from the new video identity reason.
- A 1,000-row current-open dry-run and 459-row recent-rejected dry-run were
  captured in `tmp/`, but the full all-current-open validation remains pending.
- Report: `docs/sourcing_video_game_identity_engine_2026-08-04.md`.

## Sourcing Catalog/Velocity Suppression Production Monitor

Status: ACTIVE / MONITOR

Problem:
The derived identity, Amazon Catalog Items cache, and Sales Velocity Too Low
suppression implementation is newly deployed and should be monitored as real
operator actions and velocity refreshes flow through it.

Current mitigation:
- Migration `20260804000000_mbop_sourcing_catalog_velocity_suppression.sql`
  has been applied and the remote migration ledger is aligned.
- The approved write pass backfilled 21 active Sales Velocity Too Low ASIN
  suppressions, cached 18 current-opportunity Catalog Items rows, and
  reprocessed 3,451 current open opportunities.
- Default Replenishment excludes active velocity suppressions, while the Sales
  Velocity Suppressed tab exposes current velocity, required threshold, last
  evaluation, and release eligibility.
- No marketplace writes, eBay quota-consuming search, AI/image analysis, or
  historical opportunity reopening were part of the change.

## Sourcing Diagnostics Feedback Needs Ongoing Review

Status: ACTIVE / MONITOR

Problem:
The new diagnostics feedback, Closest Excluded confirmations, and receiving
false-positive outcomes create stronger structured evidence, but the evidence
set is still early and should not automatically mutate deterministic rules.

Current mitigation:
- Feedback is stored structurally and consumed as matching intelligence
  examples where appropriate.
- Feedback now separates failed rule families from evidence sources so evidence
  rows such as Full Title and eBay Game Name do not duplicate rule-failure
  signals.
- No AI, image analysis, marketplace action, or rule mutation is triggered from
  a single operator response.
- Production reprocessing is scoped to current open/unreviewed rows.
- Closest Excluded is gated against presentation/action history before ranking,
  so the quality-control queue only shows never-presented exclusions.
- The current Closest Excluded top 50 mostly expose rejected-status rows without
  mapped hard-block diagnostics; this is now visible in the UI as `Rejected
  before presentation` and should be reviewed before any rescore/reopen action.

## Sourcing Positive Fixture Review Before Rule Expansion

Status: ACTIVE / SAFETY REVIEW NEEDED

Problem:
The 2026-08-01 existing-rule-miss investigation found that current
deterministic rules would hard-block some non-open positive-status sourcing
rows in dry-run: 11 `purchased_pending_match` rows and 23
`matched_to_purchase` rows. The 2026-08-02 context-aware numeric identity
sprint reduced numeric false positives sharply. The 4 remaining numeric
positive-status rows were manually reviewed after deployment and confirmed as
historical purchase mistakes, not valid matches.

Impact:
The final presentation gate is still safe for stale `open` rows because it
honors already-written hard-block diagnostics before presentation. However,
broader matching-rule expansion or production rescoring should not proceed until
positive-status hard-block examples are reviewed and converted into fixtures or
documented exceptions.

Current mitigation:
- No production rescoring or deployment was performed during the 2026-08-01
  investigation.
- The new gate applies before presentation of `open` opportunities and does not
  modify positive-status rows.
- Regression tests cover the presentation gate, post-detail hard blocks, exact
  historical negative memory, and valid non-blocked opportunities.
- The 4 reviewed numeric conflicts were seeded as `non_match` /
  `negative_identity` examples from source table
  `operator_positive_conflict_review`.

Recommended next mitigation:
- Continue positive-safety review before broader Game Name, edition-family,
  short-title, image-analysis, AI, or production-rescore changes.
- Add fixtures for any valid positives before changing deterministic rule
  coverage or running a production rescore.

---

## AWS Scheduler Production Monitoring

Status: RESOLVED MIGRATION / ROUTINE MONITORING

Problem:
The ECS/EventBridge scheduler migration is complete and production freshness is
no longer laptop-dependent. Ongoing monitoring is still needed for external API
quota behavior, Supabase pressure, runtime drift, and failed jobs.

Current mitigation:
- `mbop-scheduler:latest` is built and pushed to ECR.
- `mbop-scheduler-task:1` passed ECS `--list` smoke tests for all AWS scheduler groups.
- Supabase telemetry SQL and grants are applied.
- `run_all_syncs.py` writes `scheduler_runs` and `scheduler_run_jobs`.
- System Health reads scheduler telemetry in cloud deployment, including group
  drawers, last-success age, recent run history, and parsed job metrics after
  each group runs on scheduler image `metrics-20260621b` or later.
- A real ECS `purchase-ingestion` smoke run and a one-time EventBridge target smoke both completed successfully.
- `sourcing-catalog` was resized to `1024 CPU / 2048 MB` after the default
  1 GiB task hit `OutOfMemoryError`; the larger manual ECS run completed.
- Live AWS check on 2026-06-21/2026-06-22 found 18 enabled `mbop-*`
  EventBridge schedules targeting ECS `runTask`.
- Supabase telemetry showed successful `ok` runs for every enabled production
  scheduler group: `purchase-ingestion`, `purchase-tracking`,
  `returns-order-problems`, `purchase-enrichment`, `amazon-sales-recent`,
  `finance-refresh`, `fba-inventory-daily`, `fba-shipments`,
  `reconciliation`, `repricing-catalog`, `sourcing-catalog`, and
  `keepa-rolling-refresh`.

Recommended next mitigation:
Keep routine monitoring in System Health and `/ecs/mbop-scheduler`; adjust
cadence or resource sizing only if real runtime data shows pressure.

---

## Dashboard Remaining MVP Gaps

Status: ACTIVE / MONITORING

Problem:
The dashboard split now has live operational monitoring tabs for Overview,
Operations, Inventory, Amazon, Sourcing, Loss Prevention, and System Health,
but a few pieces are intentionally MVP-level.

Current gaps:
- Some dashboard drill-downs open the owning workflow base route because the
  target page does not yet support the exact requested filter.
- System Health does not automatically query Supabase capacity/disk IO metrics;
  this avoids heavy diagnostics and secret exposure, but means capacity fields
  remain guarded placeholders until a safe source exists.
- Sourcing uses transparent local scoring from existing sales/profit/inventory
  data. It is a manual research queue, not a full sourcing engine.
- Loss Prevention estimated value at risk is approximate where expected refund
  amount is unavailable and falls back to purchase item cost.

Recommended next mitigation:
- Add filter support to owning workflow pages before deep-linking to specific
  dashboard slices.
- Add a safe lightweight capacity source or operator-entered capacity status if
  Supabase exposes plan/IO data without heavy queries.

---

## Sourcing Diagnostics UI Gap

Status: ACTIVE / BACKEND READY

Problem:
Sourcing scoring now writes full structured `matching_diagnostics_json` and the
opportunities API exposes it as `matchingDiagnostics`, but the main sourcing
table still primarily renders flattened flags. Operators cannot yet inspect the
complete platform/category/item-specific/title/history/seller trace in a row
drawer.

Current mitigation:
- Backend scoring owns all match decisions and diagnostics.
- The API returns the backend diagnostics payload without adding frontend match
  logic.
- Single-row Replenishment dismissal opens the backend-provided diagnostic
  comparison automatically, including row-level operator feedback capture.
- `docs/sourcing_matching_quality_sprint_2026-07-11.md` records the latest
  deterministic quality pass and rescore.

Recommended next mitigation:
- Add a compact per-opportunity diagnostics drawer that renders
  `matchingDiagnostics`, including platform source/result, title overlap,
  category, Game Name, numeric/edition signals, digital/accessory/incomplete
  signals, region, history, seller status, final recommendation, hard blocks,
  and warnings.

---

## Scheduled Sync Scope Needs Optimization

Status: MITIGATED / MONITOR

Problem:
The scheduled runs grew organically before the AWS migration. Some jobs are
valuable once or twice per day, while other data can be refreshed less often or
only on demand. Running unnecessary jobs consumes external API quota, increases
Supabase IO/load, lengthens scheduler runs, and can make troubleshooting harder
when an unrelated sync fails.

Current mitigation:
- `run_all_syncs.py` supports grouped core/daily runs, disabled jobs, and
  per-job runtime logging.
- eBay buyer purchases, EasyPost tracking, order-problem return sync,
  RevSeller enrichment, and Amazon sales finance syncs have been narrowed
  toward incremental or missing-data work where the integration supports it.
- AWS EventBridge Scheduler now owns production cadence with staggered ECS
  scheduled tasks and Supabase-backed scheduler telemetry.
- local Windows scheduled tasks have been retired and no matching `Amazon eBay
  Ops*` or `MBOP*` tasks appeared in the latest local Task Scheduler check.
- screen refresh buttons can run screen-specific scheduled-style refreshes
  without historical backfill.
- sourcing availability cleanup is now a daily scheduled job and only checks
  open, Watch, and ROI-snoozed opportunities; Purchased / Offer Made rows stay
  available for purchase matching/enrichment.
Recommended next mitigation:
- Keep related operational jobs on compatible cadences so freshness indicators
  stay meaningful.
- Avoid scheduling exploratory/backfill-style syncs; keep those manual and
  resumable.
- Continue observing EasyPost webhook deliveries before reducing scheduled
  tracking polling.

---

## Amazon Orders And Inventory Missing Data

Status: ACTIVE

September 2026 management-P&L audit update: the September 1-18 shipped cohort
contains 74 profitability rows / 77 units without acquisition COGS and one MFN
order without a verified Veeqo label. Pending rows are now excluded from
recognized management sales locally. A fee-source selection repair is also local
and needs a bounded recalculation after deployment. Authoritative refunds remain
blocked by the uncertified posted-period ledger. See
`docs/ZFI_MANAGEMENT_PNL_COMPLETENESS_2026-09-18.md`.

Problem:
Amazon Sales Orders and Amazon inventory are now substantially backfilled, but
the operating dataset still has a small set of missing order profitability data
and a larger inventory-confidence queue.

Current observed counts as of 2026-06-02:
- 159 Amazon sales profitability rows are still `missing_cogs`.
- 32 Amazon sales profitability rows are still stored as `missing_fees`; the UI
  displays unfulfilled rows as `Pending` and no-charge rows as `Replacement`
  where the API can identify those cases.
- 0 Amazon sales profitability rows are currently
  `missing_fulfillment_cost`.
- 454 inventory reconciliation findings remain open:
  - 253 `amazon_unknown_to_mbop`
  - 126 `amazon_stranded_or_suppressed`
  - 42 `quantity_mismatch`
  - 18 `amazon_reserved`
  - 8 `amazon_unsellable`
  - 7 `amazon_inbound_discrepancy`

Impact:
- Sales Orders profitability is not fully complete until remaining COGS and
  fee exceptions are resolved or classified.
- Inventory value and tax-close confidence depends on resolving or explicitly
  classifying remaining open reconciliation findings.
- ZFI is now the intended owner for tax-close, Schedule C, household cash-flow,
  and business net-worth planning. MBOP's ZFI push is manual/dry-run-first and
  requires the ZFI Supabase table from `docs/ZFI_INTEGRATION.md` before live
  `--apply` testing.

Current mitigation:
- Amazon order sync/backfill is limited to the 2025-forward operating window.
- eBay and non-eBay FIFO allocators have been run after the 2025 Amazon order
  backfill.
- `exports/missing_amazon_cogs_review.csv` is the current review artifact for
  remaining COGS exceptions.
- `integrations/inventory_source_balance_audit.py` provides a secondary
  purchase-source balance control and should be rerun after COGS/import fixes.
- Reconciliation findings are treated as investigation prompts; corrections
  should route through the owning workflow instead of editing derived
  reconciliation rows.

Recommended next mitigation:
- Continue filling missing purchase-source data for Amazon sales COGS,
  prioritizing non-game/eBay rows and quantity-short ASINs.
- Re-run eBay/non-eBay FIFO allocators after adding purchase source records.
- Re-run inventory reconciliation and Inventory Source Balance Audit after each
  meaningful COGS/import correction batch.
- Continue separating Amazon-side cleanup into first-class workflows. Amazon
  Return Recovery now covers customer returns/reimbursements and manual
  inspection first slices; Amazon inventory discrepancies remain future work.

---

## Remaining Item Data Completeness Gaps

Status: RESOLVED / MONITOR

Problem:
Most ASIN, sell-price, title, and system gaps have been resolved, but a small set of active non-listed rows still need cleanup before workflows are fully smooth.

Current live counts after the 2026-05-25 clarification cleanup, manual game ASIN fixes, and non-resale exclusion SQL:
- missing ASIN or ASIN placeholder `N/A`: 0 active reportable rows
- missing target sell price: 0
- missing Amazon title while ASIN exists: 0
- missing system: 0

Resolved rows:
- `Delighting in the Lord Terry Briley 2015 Christian Faith Hardcover`, order `25-13638-84763`: confirmed non-resale and excluded.
- `5 Pack Starbucks Reusable Venti 24 OZ Frosted Ice Cold Cup With Lid & Straw`, order `01-13685-25998`: confirmed non-resale and excluded.

Current mitigation:
- purchase detail drawer can edit Amazon title, system, ASIN, purchase price, and target sell price.
- Purchases Missing Data catches missing ASIN, invalid ASIN placeholder, missing target sell price, missing system, and missing Amazon title for ASIN-bearing rows.
- FBA displays Missing Amazon title instead of silently using the eBay title.
- manual corrections can propagate to matching title/system rows where safe.

Recommended guardrail:
- avoid treating `N/A` as a valid ASIN in future imports/backfills.
- keep Missing Data server-side so cancelled, return, listed, and reporting-excluded rows do not reappear in the review queue.

---

## Purchases Page Performance

Status: MITIGATED / MONITOR

Problem:
The purchases page became slow as the table grew and the frontend loaded, filtered, and sorted every purchase row.

Current mitigation:
- `/api/purchases` owns server-side filtering, sorting, pagination, and summary counts.
- default purchases filter is Open Purchase Work: Listed, Cancelled, Return
  Opened, and Return Pending rows are excluded.
- reporting-excluded rows are excluded before database pagination.
- query-aware browser cache support exists but is temporarily disabled while server-side performance is validated.
- Refresh clears any purchases cache entries and reloads from `/api/purchases`.
- detail-only metadata is hydrated only for returned page rows.

Recommended guardrail:
- monitor the page as new monthly volume grows.
- add database indexes or a dedicated lean reporting view if server queries become slow.
- defer TanStack Table until richer table interactions are needed; it is not required for the current performance bottleneck.

---

## RevSeller Matching Ambiguity

Status: ACTIVE / MITIGATED

Problem:
Same game titles exist across multiple systems.

Risks:
- incorrect ASIN assignment
- incorrect sell price enrichment

Current mitigation:
- backend system detection has been centralized.
- eBay import/sync populates `purchase_items.system` from recognized title terms.
- RevSeller enrichment requires system-aware matching before ASIN assignment.
- RevSeller enrichment now scans only Open Purchase Work rows and skips
  reporting-excluded rows, matching the default Purchases list boundary.
- optional OpenAI structured-output review can handle deterministic misses by
  choosing from same-system RevSeller candidates only; it cannot invent ASINs
  and writes AI match diagnostics for audit.
- matched Amazon/RevSeller title is stored separately from the eBay supplier title.
- shared marketplace-title cleaning runs before RevSeller normalized matching.
- legacy Purchases sheet backfill and ASIN validation resolved most historical gaps.
- purchase detail drawer allows system correction from the canonical pick list.

Recommended next mitigation:
- build an explicit ASIN review workflow in the purchases UI.
- surface system/platform prominently.
- rely on backend-provided matching diagnostics and confidence.
- never infer matching confidence in the frontend.

---

## Amazon Inventory Reconciliation Mapping Noise

Status: ACTIVE / EXPECTED FIRST-PASS NOISE

Problem:
The first unified inventory reconciliation pass detects many open findings while MBOP separates current Amazon FBA inventory from historical purchase/listing records and future eBay inventory states.

Current observed result:
- latest run projected 2,923 MBOP workflow positions
- latest run projected 311 Amazon FBA inventory positions
- latest run created 377 open reconciliation findings after adding Amazon listing-status issue visibility
- 55 open findings are Amazon stranded/suppressed-style listing findings from read-only Listings Items snapshots
- 310 Amazon positions now carry InventoryLab legacy cost/date context after the active-inventory backfill

Impact:
The dashboard now surfaces inventory visibility gaps, but the initial open-finding count should be treated as a work queue for mapping and confidence-building rather than as a clean defect count.

Current mitigation:
- findings are stored in `inventory_reconciliation_event_items`
- old open findings are deferred when a new reconciliation run is created
- dashboard Inventory Visibility shows open finding counts and top rows
- reconciliation is ASIN-level only for the first slice
- Amazon listing status and issue data is stored separately in `amazon_listing_snapshots` and does not write to purchases or purchase_items

Recommended next mitigation:
- use ASIN as the primary MBOP product identity for Amazon inventory reconciliation.
- keep MSKU/Seller SKU as Amazon traceability, not as a required MBOP inventory identity layer.
- review Amazon listing/suppression/stranded findings and decide which should become operator workflows.
- add future eBay inventory positions before attempting Amazon-to-eBay transfer reconciliation.
- keep the reconciliation layer read/project first, then route corrections through the owning workflow.

---

## Amazon Removal Reports Return FATAL

Status: ACTIVE / AMAZON SUPPORT INVESTIGATION

Problem:
Amazon customer return and reimbursement report imports work, but
`GET_FBA_FULFILLMENT_REMOVAL_ORDER_DETAIL_DATA` and
`GET_FBA_FULFILLMENT_REMOVAL_SHIPMENT_DETAIL_DATA` have repeatedly returned
`FATAL` with no `processingStatusDetails` for one-day windows where Seller
Central shows removal orders. One historical narrow removal report succeeded
once.

Impact:
Amazon Return Recovery cannot yet depend on removal order/shipment reports for
all returned-to-seller inventory. Manual removal entry is the likely fallback if
Amazon does not resolve or explain the report behavior.

Current mitigation:
- customer returns and reimbursements imports remain working and should not be
  disrupted
- the importer has safe diagnostics for create payloads and terminal report
  payloads
- removal reports should not be scheduled while unreliable

Recommended next mitigation:
- track the Amazon support case with failing report IDs, known Seller Central
  removal order dates/IDs, sanitized payloads, and confirmation that customer
  returns/reimbursements work
- if Amazon resolves the issue, update the importer strategy
- if reports remain unreliable, implement manual New Removal Order entry in the
  Amazon Return Recovery workflow

---

## Repricing Advisor Data Coverage Gaps

Status: ACTIVE / IMPROVED WITH AUTOMATED REFRESH AND PRICING BUCKETS

Problem:
The aged Amazon inventory repricing advisor is useful as a manual work queue, but many active Amazon rows still lack enough Keepa/Informed/cost context for confident pricing recommendations.

Current observed result:
- Amazon FBA Inventory Planning report import provides Amazon-native age buckets for active FBA inventory.
- latest all-sync run inserted 295 planning rows and 968 Informed listing snapshots.
- Keepa backfill and scheduled stale-ASIN refresh have substantially reduced missing active-Amazon Keepa coverage, but offer-level competition detail still depends on snapshots captured with `--offers` and `--stock`.
- scheduled Keepa refresh now caps each run, selects stale active-Amazon ASINs first, and skips calls when tokens are below the configured floor.
- Informed `All_Fields_NextGen` report provides repricer rule/price/current-velocity context where seller SKU matches.
- the current Informed report did not include ASIN-shaped values, so matching is by seller SKU for this first slice.
- the current Informed report exposes numeric strategy IDs rather than friendly rule names; `informed_rule_name_overrides` provides the operator-facing display names.
- Amazon FBA inventory detail quantities are now normalized for reserved customer order, FC transfer, FC processing, future supply, researching, and unfulfillable breakdowns.
- the advisor now separates rows into Pricing, Inventory / Listing Issue, and Missing Data buckets.
- buyable/discoverable listings with Amazon catalog metadata issues are ignored because the operator only cares when inventory becomes suppressed/non-buyable or unsellable.
- current bucket counts should be treated as live dashboard/API output because snoozes, Informed velocity, and Keepa refreshes now change the action list frequently.
- Pricing rows now receive a backend-generated manual target price using controlled markdowns against Buy Box/reference price while preserving a cost + 10% floor.
- Informed `current-velocity` is the temporary sales-velocity source for repricing decisions; Amazon planning shipped-unit fields remain stored but are not trusted as the operator's actual sales velocity.
- InventoryLab/MBOP purchase dates are fallback age context only when Amazon planning data is missing.
- competition drawer rows depend on Keepa snapshots captured with offer-level data; snapshots captured without offers can only show summary competition context.

Impact:
Rows with missing cost, pricing, Keepa, Informed, or sales context cannot safely produce fully confident repricing-floor recommendations. Pricing-bucket target prices are first-pass advisory values and should be reviewed manually before changing Informed floors or Seller Central prices.

Current mitigation:
- `/api/amazon/repricing-advisor` marks incomplete rows as Needs Data.
- `/repricing` includes filters for Missing Data and No Keepa Data.
- Amazon Inventory Planning age buckets are now preferred over purchase-date age for active Amazon FBA inventory.
- Informed report snapshots are used to flag stale inventory where repricing is disabled, price is above Buy Box, min price appears above Buy Box, or rule assignment is missing.
- FC transfer and normal inbound movement are displayed as detail, not treated as action issues by themselves.
- aged sellable inventory without listing issues is kept in the Pricing bucket instead of being treated as removal/eBay work.
- sell-through signal keeps moving inventory from getting overly aggressive markdowns while still prioritizing high-capital stale inventory.
- rows with any Informed sales in the last 30 days are excluded from the aged inventory action list even when Amazon planning age is over 90 days.
- Keepa sync has `--plan-only`, `--missing-only`, `--stale-days`, `--min-tokens`, dry-run default, and staged write support.

Recommended next mitigation:
- monitor scheduled Keepa stale refreshes and run targeted Keepa sync with offer detail for high-capital aged ASINs before deep competitor review.
- add Amazon Product Pricing sync if current/list prices remain sparse.
- keep manual Informed rule-name overrides current unless another Informed report exposes friendly rule names.
- use Amazon planning data for a while before deciding whether ledger-level available-for-sale inference is worth the complexity.

---

## Legacy Spreadsheet Import Missing Order Dates

Status: ACTIVE

Problem:
Many historical spreadsheet-imported purchases have `purchases.order_date = null`, even though their stored raw import JSON contains `Purchased Date`.

Current observed count after `sql/2026-05-25_known_issue_data_cleanup.sql`:
- 0 purchases with null `order_date`

Impact:
- date-based queries can miss or mis-order historical purchases.
- future received/listed/analytics drill-downs may not sort legacy rows correctly.

Current mitigation:
- one-time backfill parsed `raw_import_json -> Purchased Date` and wrote `purchases.order_date`.
- parser was limited to rows with valid legacy spreadsheet-style `Purchased Date` values.

Recommended next mitigation:
- treat as monitor item if dashboard/monthly totals continue to look correct.

---

## Multi-Item Partial Refund Allocation

Status: ACTIVE / FUTURE WORKFLOW

Problem:
Single-item partial refunds can be safely applied to purchase item cost, but multi-item partial refunds may apply to only one line or quantity and should not be automatically spread across unrelated items.

Current mitigation:
- eBay buyer purchase sync applies net payment/refund totals only for single-item partial refunds.
- item-level manual cost corrections set `manual_unit_cost_override = true`.

Recommended next mitigation:
- model refunds explicitly in the future Return and Refund workflow.
- record refund amount, refund date, source, and affected purchase item or quantity.
- use refund records to adjust item cost or reporting intentionally.

---

## EasyPost Webhook Delivery Observation

Status: ACTIVE / MONITORING

Problem:
The production EasyPost webhook is registered and reachable through AWS, but it
still needs observation of real `tracker.updated` deliveries before scheduled
tracking polling is reduced.

Current mitigation:
- `/api/easypost/webhook` is deployed on the current `mbop-web-task`
  revision.
- ALB rule priority 10 forwards `/api/easypost/webhook` directly to the web
  target group without Cognito authentication.
- EasyPost webhook `hook_d9fecfc86d0611f19a5d15e5f9712463` points to
  `https://mbop.midnightblueenterprises.com/api/easypost/webhook`.
- The webhook validates a shared secret from AWS Secrets Manager through HMAC.
  Bare static-token delivery is not accepted; any internal relay path must send
  token plus timestamp/signature headers.

Recommended next mitigation:
- observe a real EasyPost webhook delivery.
- verify Supabase shipment rows are updated from the webhook path.
- reduce scheduled EasyPost polling only after webhook delivery is proven.

---

## EasyPost FedEx Tracking Credentials

Status: RESOLVED

Resolution:
The prior FedEx credential issue for tracking `381367337613` and
`381418656302` has been addressed and is removed from the active issue list.

---

## Local Windows Scheduler Retirement

Status: RESOLVED / MONITOR

Problem:
AWS EventBridge Scheduler now supersedes the local Windows Task Scheduler jobs.
Old local tasks should not be recreated because production freshness is now
owned by ECS scheduled tasks and Supabase scheduler telemetry.

Current mitigation:
- `Amazon eBay Ops Catalog Sync`, `Amazon eBay Ops Daily Sync`, and
  `MBOP Inventory Source Balance Audit` were removed on 2026-06-20.
- A later Task Scheduler check found no matching `Amazon eBay Ops*` or
  `MBOP*` scheduled tasks.

Recommended guardrail:
- Do not recreate local Windows scheduled jobs unless explicitly designing a
  local disaster-recovery fallback.

---

## Amazon FBA Shipment Carrier Details Limited By SP-API

Status: ACTIVE / MONITOR

Problem:
MBOP can refresh known Amazon FBA shipment status, item quantities, receiving
counts, FBA availability, fulfillment center, and remaining outbound value, but
Amazon did not expose carrier tracking, pickup date, carrier ETA, or delivered
date for the current shipment through the tested SP-API read endpoints.

Observed behavior:
- v0 `getShipments` by known shipment ID returned shipment status and FC.
- v0 shipment items returned expected and received item quantities.
- v0 `getTransportDetails` returned an Amazon deprecation error.
- MBOP no longer calls deprecated v0 `getTransportDetails`.
- v0 date-range shipment discovery returned no recent shipments across tested
  windows.
- v2024 `listInboundPlans` was accessible, but some plans return a 400 because
  Amazon says they were converted from v0 shipments, and the current June 2026
  shipment was not discoverable by confirmation ID in the tested pages.

Current mitigation:
- MBOP stores carrier/tracking fields when Amazon or a future carrier source
  exposes them.
- MBOP stores best-effort v2024 bridge attempts in `fba_shipments.raw_tracking_json`,
  including any discovered `inboundPlanId`, internal v2024 `shipmentId`,
  transportation option IDs, raw v2024 payloads, and tracking details.
- The Shipments tab treats null pickup/delivery/tracking as unavailable source
  data, not as evidence that UPS tracking does not exist in Seller Central.
- Shipment status, FC, received quantities, and FBA availability still refresh
  from Amazon by known shipment ID.

Recommended next mitigation:
- Recheck Fulfillment Inbound v2024 shipment/transport endpoints when Amazon
  exposes current Send to Amazon shipment IDs with inbound plan IDs.
- If SP-API remains incomplete, evaluate a UPS/EasyPost outbound-to-Amazon
  tracking path after shipment tracking numbers can be captured from Seller
  Central or operator input.

---

## Order Problems eBay Return Sync Needs Live Validation

Status: ACTIVE / NEW WORKFLOW

Problem:
The new Order Problems workflow has a read-only eBay Post-Order return sync that
is now scheduled, but less-common eBay return/case states still need continued
live validation as they appear.

Risk:
Operator-entered local workflow state is available now, but eBay status/deadline
automation may be incomplete for uncommon buyer-side Post-Order API payloads.

Current mitigation:
- old supplier returns data was cleared and the legacy supplier returns sync was
  removed from active orchestration and System Health.
- `integrations/ebay_sync_order_problem_returns.py` is read-only and writes only
  to `order_problem_cases` and `order_problem_events`.
- `integrations/ebay_sync_order_problem_returns.py` is part of the scheduled
  `core` group.
- replacement tracking is now considered when eBay closes item-not-received
  inquiries: delivered replacement tracking resolves the case as item received
  and returns the purchase item to `delivered` for Receiving verification.
- marketplace actions still happen manually on ebay.com.

Recommended next mitigation:
- continue inspecting mapped return IDs, statuses, due dates, action URLs,
  refund amounts, and raw JSON when new return/case states appear.

---

## System Health Signal Gaps

Status: MITIGATED / MONITOR

Problem:
The System Health page previously did not reliably report every sync after direct `run_all_syncs.py` runs because some checks depended on schema fields or snapshot semantics that did not match the current database.

Current mitigation:
- Amazon FBA inventory, Amazon listing status, Amazon inventory planning, and
  Informed repricing reports update correctly from Supabase signal tables.
- eBay buyer purchases now uses `import_batches.imported_at`.
- RevSeller enrichment now uses the latest local `data/revseller_enrichment_diagnostics_*.csv` file as its run signal.
- EasyPost shipments ignore null timestamp rows when selecting their latest signal.
- Keepa products can remain on the previous snapshot timestamp when the guarded scheduled run selects 0 ASINs and writes no new snapshot rows.
- `run_all_syncs.py` now writes Supabase `scheduler_runs` and
  `scheduler_run_jobs` in cloud mode, so System Health can read durable
  scheduler telemetry from ECS/EventBridge runs.
- `run_all_syncs.py` also writes `logs/sync_health.json` for local/manual
  context, so direct orchestrator runs can overlay a newer success/failure when
  a domain table does not write a fresh row.
- `run_all_syncs.py` now writes `running` records as each job starts and
  `blocked` records when a scheduled wake-up collision loses the scheduler
  lock, so System Health can show active progress and missed groups
  during/after a run.
- Legacy business value snapshot freshness is no longer an active System
  Health dependency after ZFI verification.
- Inventory reconciliation is now included in `run_all_syncs.py` so its health expectation matches the orchestrator.

Impact:
The health page is less likely to make completed syncs look stale or unknown when the underlying integration ran successfully.

Recommended next mitigation:
- continue monitoring AWS scheduler wake-up behavior and lock collisions in
  Supabase scheduler telemetry.

---

## Legacy Multi-Row Purchase Shape

Status: ACTIVE / LOW RISK

Problem:
Some historical multi-game eBay listings were imported from the legacy spreadsheet as duplicate purchases with one purchase_item each instead of one purchase with multiple purchase_items.

Examples:
- order `04-14542-23405` currently exists as two purchase records with the same eBay order ID.
- order `08-14527-65268` had duplicate excluded item rows; the extra excluded rows were removed in the 2026-05-25 cleanup.

Current mitigation:
- manual split item support can represent multi-game listings as multiple purchase_items under one purchase going forward.
- eBay sync preserves manual item overrides and skips manual split child rows during fallback matching.

Recommended next mitigation:
- decide whether historical duplicate purchases should be merged into one purchase with multiple purchase_items.
- avoid bulk merging until receiving, inbound shipment, and FBA shipment side effects are reviewed.

---

## Receiving eBay Listing Images

Status: DECISION PENDING

Problem:
The sampled stored eBay buyer purchase payloads do not include listing image or gallery fields.

Impact:
The receiving detail view has a requirement for main eBay listing image, but the first receiving slice cannot display it from existing stored data.

Current mitigation:
- receiving detail links the eBay title to the eBay listing using supplier listing URL, supplier SKU, or raw eBay ItemID.
- eBay buyer sync stores supplier listing URLs from transaction ItemID going forward.
- listing links are not the same as image URLs.

Options:
- add an eBay item-detail lookup during purchase sync or a backfill and store the primary image URL on purchase_items.
- add a receiving-only eBay item lookup when opening detail.
- defer images until receiving scan/save behavior is validated.

# Monitor Items

## Amazon Sales Missing COGS Needs Ongoing Source Cleanup

Status: ACTIVE / POST-FIFO CLEANUP

Problem:
The Sales Orders page still has a smaller set of Amazon sales rows with missing
COGS after the 2025-forward Amazon order backfill and broad FIFO allocation.
Remaining exceptions generally need missing purchase-source rows, corrected
ASIN/quantity/cost, or explicit classification.

Current analysis:
- current review export: `exports/missing_amazon_cogs_review.csv`
- broad eBay and non-eBay FIFO allocators have already been run after the 2025
  sales-order backfill.
- targeted legacy-listed FIFO cleanup on 2026-06-04 marked three old source
  orders as Listed and applied 25 additional Amazon sales COGS rows.
- the eBay FIFO allocator can now include explicitly Listed legacy
  purchase-item lots from non-eBay suppliers, which keeps old resale source
  records out of Purchases open work while still allowing them to support COGS.

Current blocker:
- remaining rows need source-data cleanup or classification, not another broad
  historical order backfill.

Recommended next step:
- rerun the missing COGS review export
- manually review only the remaining exception buckets:
  - no purchase ASIN match
  - purchase quantity short
  - purchase rows missing cost

---

## eBay Seller Orders In Purchases

Status: RESOLVED / MONITOR

Resolution:
- removed 50 seller orders from purchases.
- removed their 50 purchase_items.
- verified no seller-style eBay payloads remain in purchases.
- disabled `integrations/ebay_sync_orders.py` from writing seller orders to purchases.

Guardrail:
Future eBay seller-order functionality must use separate tables/workflows and must not write to purchases or purchase_items.

---

## page.tsx Monolith

Status: RESOLVED / MONITOR

Resolution:
- extracted purchases table.
- extracted detail drawer.
- extracted editable price cell.
- extracted filter bar.
- extracted metrics.
- moved purchase API state into `usePurchases`.
- moved filtering into `usePurchaseFilters`.
- moved metric calculation into `purchaseStats`.

Recommended guardrail:
Keep `web/app/page.tsx` focused on composition and UI-local workflow state.

---

## Reference Spreadsheet ASIN Mismatches

Status: RESOLVED / MONITOR

Current validation:
- script: `integrations/validate_asins_against_purchase_sheet.py`
- cleanup script: `integrations/apply_sheet_asin_validation_fixes.py`
- spreadsheet ASINs were treated as authoritative when MBOP conflicted or was blank.
- 31 purchase item ASINs were corrected from the spreadsheet.
- latest report: `data/asin_validation_20260524_201926.csv`
- 2,825 of 2,825 compared orders matched exactly.

Recommended guardrail:
- rerun the validator after future ASIN enrichment or large manual correction passes.
- keep the cleanup script as a controlled spreadsheet-authoritative repair path.

---

## Dashboard / Legacy Spreadsheet Variance

Status: MOSTLY RESOLVED / MONITOR

Current reconciliation:
- 2024 and 2025 match the legacy Excel pivot exactly.
- 2026-05-16+ purchases are MBOP-canonical because the legacy spreadsheet was no longer maintained for new purchases.
- a prior exclusion of 13 post-2026-05-15 MBOP-only resale rows was reversed.
- no after-2026-05-15 MBOP-only rows were found on the Returns tab during the original check.
- 39 2026 MBOP-active rows found on the legacy Returns tab were normalized: 26 Return Opened and 13 Cancelled.
- one-time cleanup corrected duplicate rows, split-row quantities, partial-return quantities, one returned/refunded spreadsheet-missing order, one single-item partial refund, and three CAD purchase costs.
- active unit count now matches the legacy pivot exactly: 4,806 units.
- active cost is $84,840.36 in MBOP versus $84,836.31 in the legacy pivot, leaving a $4.05 MBOP-over-spreadsheet variance.
- the remaining small cost variance is currently treated as legacy spreadsheet error unless new evidence appears.
- order `16-14113-30387` had historical zero-cost NBA 2K22 rows that were excluded from reporting after corrected received quantities were confirmed.
- order `19-14476-44107` is a confirmed personal Tommy Bahama shirt purchase.
- order `11-14441-71152` is a confirmed business supply padded-mailer purchase, not resale inventory.

Recommended guardrail:
- create a repeatable reconciliation report that classifies differences as MBOP-only, spreadsheet-only, Returns-tab, and same-order amount/quantity mismatch.
- treat purchases on or after 2026-05-16 as MBOP-canonical instead of spreadsheet-missing discrepancies.
- keep partial refunds and foreign-currency examples in regression checks for future eBay sync changes.


## Phase 3 resume checkpoint - 2026-09-13 (latest)

**FAILED SAFETY GATE ? SHADOW ONLY.** Original seven positives now retained; original four negatives deterministic. Field accuracy 16/50 ? 48/50. Fresh 600-row capture (28 Buy List / 50 Closest Excluded / 2 Business Excluded / 33 holds) exposes four new hard-excluded good Buy List pairs, one Review-origin good loss, and the held full-source FFXIV positive downgrade. New exact counterexamples are frozen; do not treat passing the old seven as a pass.

No new commit/push/deploy/refresh or production write. Working changes remain uncommitted on base 0ab2a01. Production remains web145 / scheduler92; all 20 schedules unchanged. Readback checked 600 rows with no drift/new action, but no atomic write guard was exercised. Old nine Phase 3 artifacts remain hash-identical. Authenticated production UI verification remains unavailable.

See [the resume report](docs/sourcing_phase3_resume_2026-09-13.md) and [new manifest](docs/sourcing_phase3_resume_manifest_2026-09-13.json) for exact IDs, losses, tests, hashes and continuation. Keep the matcher shadow-only and stop after Phase 3's failed gate. Do not use either old or new capture for a later write without recapture and full validation.


## Resume from the second failed gate - 2026-09-13 (latest)

All six full-source blockers now pass identity admission; all original seven positives and four negatives remain correct. Annotated field accuracy is 49/50 (98%). The separate strict receiving-assertion replay still fails: 421 unchanged records deduplicate to 417 exact pairs, with 189 Match / 223 Conflict / 5 Review. The four-record difference is duplicates, not missing references. Some failures are parser errors (year/quantity/abbreviation); others are contradictory receipt-item versus whole-listing/ASIN evidence and cannot be automatically relabeled.

**FAILED SAFETY GATE - SHADOW ONLY.** No new commit/push, deploy, provider search, refresh or production write. Fresh capture remains 28/50/2 with 33 holds and 600 deduplicated rows. Six targeted losses are fixed, but the strict failures and unfinished full routing/atomic refresh guard prevent activation. Production remains web145 / scheduler92; all 20 schedules unchanged. Changes remain uncommitted on 0ab2a01. Authenticated production UI remains unverified.

See [the latest report](docs/sourcing_phase3_second_resume_2026-09-13.md) and [manifest](docs/sourcing_phase3_second_resume_manifest_2026-09-13.json). Prior 9 + 13 frozen artifacts are preserved. Continue Phase 3 only from the strict source-tier evidence, not from a passing six-case subset; recapture mutable state before any future write.
