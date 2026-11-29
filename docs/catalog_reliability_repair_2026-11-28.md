# Catalog reliability repair — November 28, 2026

The repair is deployed and actual bounded production recovery progressed beyond
the blocking ASIN: six more ASINs completed,29 candidates were scored and normal
opportunity persistence finished. Missing listing evidence no longer aborts the
whole job, and canonical CLI exceptions now reach the intended handlers.
Cycle180 remains honestly incomplete (256/1,858 searched); one retained listing
awaits evidence retry. Flipmine and the unrelated pending policy changes remain
preserved. The machine-readable release receipt is
`catalog_reliability_release_receipt_2026-11-28.json`.

## Scope and baseline

Repair of shared-enrichment failure handling, catalog checkpoints, starvation,
completion and diagnostics. No matcher, economics, demand, fees, provider priority,
quota allocation, cache TTL, schedule cadence, purchases or marketplace mutations.
The pending original-Xbox policy is excluded: the isolated repair worktree uses
committed platform policy v3. No completed Flipmine tabs are reimported.

Live preflight: AWS account 297464765814, us-west-2; worker184/web239, runtime
`d818acfe76f9`; 21 schedules. Relevant targets are sourcing-catalog184,
keepa-catalog-priority182 and wholesale-email-ingestion167. All other references
must remain unchanged. Database target: `froeucjkcepuhgwisped`.

## Confirmed failures and correction

- Shared provider exceptions are now defined in dependency-neutral
  `ebay_provider_errors.py`. Both CLI and imported modules use identical classes.
- Listing-specific `EvidenceUnavailable` is separate from systemic failures and
  provider capacity. Incomplete listings remain unresolved; other listings and
  ASINs continue through existing filters and normal scoring.
- Catalog orchestration in `sourcing_catalog_recovery.py` reuses the existing
  search, mapping, preliminary checks and enrichment functions. Opportunity
  scoring still runs through `score_sourcing_opportunities.py`, including history,
  seller evidence, eligibility, holds and purchasing safeguards. There is no new
  identity matcher or profitability engine.
- Discovery is checkpointed before enrichment. Valid candidates are persisted
  before the next listing. Completed discovery is reused on retry; unresolved
  listings retrieve current evidence under the unchanged router freshness rules.
- Candidate persistence is not the scoring acknowledgment. A valid candidate
  stays pending/ready-for-scoring until the parent has completed normal opportunity
  persistence. An interruption before acknowledgment leaves retryable work; replay
  refreshes evidence and preserves pair uniqueness and existing decisions. The
  invocation Browse budget is checked between listings as well as discovery calls.
- Listing checkpoints retain cycle-item identity, ASIN, exact listing ID, query,
  discovery evidence, attempts, missing fields, provider results and retry timing.
  Resolved checkpoints clear their redundant discovery payload. Candidate rows
  are not used to hold unverified purchase evidence.
- Catalog listing evidence retries wait at least five minutes. Two incomplete
  evidence observations retain an explicit review disposition; they do not silently
  become searched or trigger endless immediate retries. Capacity waits respect
  provider retry timing and do not consume the evidence-exhaustion allowance.
  Systemic outages remain visible job failures.
- Due deferred ASINs and ordinary pending work share the existing ordered queue;
  not-yet-due or review-only listings cannot monopolize it. Completed and attempted
  seed IDs replace positional assumptions when a chunk is partially completed.
- A catalog executor lease prevents concurrent normal catalog writers. It is
  renewed during chunks and listing processing and is independent of Flipmine's
  existing guarded leases. A hard interruption retains checkpoints for recovery.
- Trading reserve plus sufficient Browse evidence proceeds normally. Trading
  reserve plus incomplete Browse evidence defers the listing. Both provider pools
  unavailable produces a clean capacity pause. Actual systemic failures remain
  typed systemic errors after bounded transport retries and fallback.

## Progress, history and counters

Run history gains an explicit `partial` status when coverage remains unfinished
without a systemic failure. Valid partial-run opportunities remain available to
normal presentation. The UI prioritizes actual error context over generic counts.
Flipmine evidence waits are labeled separately from API-capacity waits.

Parent summaries retain provider counters and structured failure context. Actual
Trading HTTP attempts are counted at transport submission, after admission;
reservations and cache hits are distinct. Failed router attempts retain metrics.
Per-seed Browse counters are retained for incomplete as well as completed work.
Summary diagnostics are bounded; full per-listing context remains in checkpoints.

Completion now uses one database snapshot and includes pending, retryable,
searching, deferred and outstanding listing work. An empty currently runnable
queue cannot establish completion. Priority-bucket counts use stable narrow
pagination rather than the former implicit 1,000-row cap.

## Cycle179 investigation

Cycle179 contains 1,976 rows: 1,561 searched, 50 retryable_failed and 365 pending,
despite a completed header. Repository writer tracing found completion in the
coverage metrics helper; its old logic omitted searching rows, did not invalidate
completed state when unfinished work reappeared, and read pages without ordering.
The parent also interpreted an empty runnable selection as completion.

These mechanisms are corrected and covered by acceptance tests. The exact
historical request that first closed cycle179 is not proven; do not present a
specific concurrency or pagination scenario as established historical fact.
Historical run records are preserved.

The proven false-complete cycle179 header was reconciled through the new metrics
RPC to Failed with 415 remaining. Its original completion timestamp, every cycle
item and all historical sourcing-run records were preserved; no historical rows
were reopened. A before/after receipt records this bounded correction.

Of 415 unfinished ASINs, 311 are already in cycle180. The other 104 were checked
with ASIN-scoped read-only queries and the deployed v3 platform policy:

- 64 no longer eligible under existing platform, inventory or minimum-price rules.
- 7 held or suppressed.
- 18 confirmed eligible omissions returned through the ordinary production queue
  refresh, without forcibly reopening historical rows.
- 15 remain indeterminate and are not automatically reopened. Four of these
  passed the bounded builder but did not enter the ordinary global refresh;
  their remaining eligibility context is not established. The artifact retains
  the original 22-ASIN bounded-builder proposal separately.

The bounded builder client rejected writes and scoped each table query to the
104 ASINs. Existing suppressions were conservatively retained. Detailed results
are in `catalog_reliability_104_reconciliation_2026-11-28.json`.

## Migration and acceptance

`20261129060000_mbop_catalog_listing_recovery.sql` adds the small listing checkpoint
and executor-lease objects, retry/discovery fields, service-only RPCs and RLS. It
extends the existing sourcing-run status check to permit Partial. Existing rows,
manual decisions and other applications' objects are not backfilled or removed.
The shared ledger reconciled completely; dry run listed only this migration.
Fresh database guard passed with about 12.7 GiB disk available and 1.34 GiB
available RAM before deployment preparation.

Actual CLI subprocess probes execute the search script as `__main__`, with the
real router and isolated external boundaries. Capacity, systemic and evidence
outcomes persist structured checkpoints without exception-identity crashes.
Offline tests cover same-ASIN continuation, later-ASIN progress, rollover,
duplicate-free replay, bounded review and Flipmine strict completion. Disposable
PostgreSQL tests cover leases, checkpoint replay, access restrictions, more than
one page, in-flight/deferred/review completion and reappearing unfinished work.

An unrelated wholesale UI column-order contract test fails identically in the
baseline checkout. No wholesale UI or business policy was changed to satisfy it.
Final test totals, image/worker alignment and actual production recovery receipts
will be recorded after the deployment gates and controlled invocation.

## Deployment and recovery status

At this documentation checkpoint: migration applied and all 54 ledger versions
reconciled; web240 and worker185 deployed from `9e6fdf3de1e7`. A controlled pilot
was stopped before discovery to strengthen the per-listing diagnostic budget and
scoring acknowledgment guards. ECS STOPPED, zero listing checkpoints and no
sourcing-run record were verified before releasing only that pilot owner's lease.
Its ECS receipt is retained; no historical run records were erased or rewritten.

Recovery distinguishes current-run discovery summaries from retained context.
Even a never-attempted retained checkpoint must refresh listing evidence through
the normal router before purchasing evaluation. Current sufficient search evidence
still avoids unnecessary detail requests. Provider attempt diagnostics explicitly
retain Trading incompleteness as well as Browse results.

The strengthened source gates pass: 338 Python cases, with 30 opt-in database
cases skipped in that invocation; 34 disposable PostgreSQL acceptance cases pass
separately. The single unrelated baseline wholesale UI assertion remains an
explicit exclusion, not a claimed passing test. Final worker pin and observed
production recovery results follow in the release receipt.

The worker186 live child processed all five ASINs, retained 66 listing checkpoints,
and identified four fully evaluated discovery sets plus one unresolved listing:
`v1|168810002804|0`, missing buyer shipping and structured Game Name. It retained
24 candidates ready for normal scoring. The parent then failed because the repair's
expanded counter merge tried to increment the non-counter `offset` field.
No opportunity-scoring success is claimed for that attempt. The failed receipt
and child request counters remain intact.

The correction limits aggregation to real counters and preserves offset as chunk
metadata. A new regression exercises the actual child receipt through parent
orchestration, normal scoring acknowledgment, Partial status and error retention.
Unexpected parent errors now mark the run failed and return only its own searching
claims to retryable state while retaining the child receipt and saved evidence.

## Final lifecycle gate

Catalog evidence retries are bounded at two incomplete-evidence observations,
with a five-minute minimum delay (or the provider's later retry). Capacity and
systemic failures do not consume that evidence allowance. Exhausted evidence
remains a visible terminal review, never an unavailable listing or valid match.
Flipmine retains its independent six-attempt unresolved policy and strict
completion requirements.

The additive migration `20261129064500_mbop_catalog_terminal_review_cycles.sql`
allows an otherwise exhausted catalog pass to close as Failed with its real
remaining count. Pending, deferred, undiscovered and in-flight work prevent this
transition. Future ordinary passes retain canonical reviews scoped to ASIN,
buyer and channel, including listings absent from current search results.
Unchanged evidence does not repeat expensive enrichment; changed material
textual/commercial evidence permits another normal evaluation. This fingerprint
does not change matching, manual decisions or purchasing evidence requirements.

Final Python gate: 376 cases, 343 passed and 33 explicitly opt-in database cases
skipped. Catalog disposable PostgreSQL acceptance: 12 passed, including review
closure/reopening, fencing, replay and completion. Another 25 disposable Flipmine,
progress and quota cases passed earlier (37 database cases in total). One
unchanged baseline wholesale UI assertion is explicitly excluded. A transient
container-initialization race was fixed by waiting for the final TCP server.

Observed worker188 checkpoint recovery: ECS exit 0, source run Partial,
four ASIN discovery sets completed, 24 candidates scored and opportunities
persisted, one qualifying opportunity presented, 65/66 listing checkpoints
resolved. The remaining listing retained missing shipping/Game Name and its
existing retry timestamp. It consumed zero Browse calls, ten Trading GetItem
and eight GetItemShipping calls; 14 cache hits avoided duplicate detail requests.
Cycle180 advanced from 250 to 254 searched. Its total grew from 1,815 to 1,858
through ordinary queue refresh, so remaining became 1,604, not a false completion.

Browser verification could not start because the computer-use runtime returned
CreateProcessWithLogonW error 2. ECS stability, ALB health and production database
receipts are verified separately; authenticated browser presentation is not.

## Final deployment receipt

Runtime worker189 is built from `69c23eb68216` and pinned to
`sha256:9e730e82db9588c9fb122b59163686691bf2ced736e7c9afb0b2dd56928463a8`.
Web240 remains healthy and stable, built from the repair's `9e6fdf3de1e7` web code.
Both additive migrations are applied; all 55 shared ledger entries reconcile.
New review RPCs deny anonymous/authenticated execution. No other application's
migrations were altered.

Only sourcing-catalog and keepa-catalog-priority targets advanced to worker189.
All 21 schedules were compared with baseline: commands, timing, enabled states,
networking, permissions and all other worker references are unchanged. Manual
Flipmine uses the latest worker family through the existing deployed launcher.
Wholesale-email-ingestion167 predates the shared-router path and does not consume
these changes; its reference was intentionally preserved. Revision182 and184
configuration comparison established Keepa-priority compatibility before alignment.

The worker188 verification run `545cc5ee-eeb9-479c-bfb1-8c075b830e06` created
24 persisted opportunity outcomes: 16 rejected, seven already dismissed and one
initially Open Buy Now. The latter was ASIN B00000G16I/listing256927079302,
estimated profit $10.10/ROI43.7%. A subsequent operator action dismissed it for
`packaging_damage` at 07:03:41 UTC; that manual decision is retained. Therefore
one initially presented opportunity must not be reported as one currently Open.

Its counters reconcile exactly with shared sourcing admission records:
Browse stayed at10; Trading increased116 to134, matching ten GetItem plus eight
GetItemShipping submissions. The earlier failed-parent run consumed eight Browse
and110 Trading submissions and remains a visible Failed history record. Cache
hits are separate from these counts; other operational jobs use separate labels.
No quota records were overwritten to force reconciliation. Existing allocations,
provider priorities and freshness TTLs remain unchanged.

The three original Flipmine tabs remain completed with558/100/25 source rows;
no source tab was imported or replayed by this repair. New-tab discovery,
completed-tab skipping, exact-pair reuse, guarded leases, provenance, deferred
evidence and opportunity persistence are covered by the scoped tests. Production
manual-button execution is deliberately left to the operator; no test import was
initiated.

## Observed final-worker recovery

Worker189 run `a5e30640-26f3-479d-811c-a12b406aa12d` finished its bounded two-ASIN
chunk normally (container exit0). Both ASINs completed; five candidates passed
through normal scoring and five opportunity outcomes persisted (four rejected,
one dismissed, zero newly actionable). Discovery returned92 summaries; existing
preliminary rules filtered83. No new failed enrichment, HTTP retry or rate-limit
attempt occurred. Browse usage was two searches plus one detail; Trading was
seven GetItem plus three GetItemShipping. Shared sourcing usage advanced
Browse10→13 and Trading134→144, exactly matching those HTTP submissions.

Cycle180 is now **256 searched /1,858 total /1,602 remaining**, 13.78%, Active.
Compared with the original baseline, six additional ASINs completed and43 were
appended by ordinary current-eligibility refresh. Across the two completed
verification chunks,29 candidates were scored;72/73 listing checkpoints are
resolved. Neither bounded run is falsely labeled full success: both are Partial
with `manual_chunk_limit`, and the executor lease was released.

The remaining checkpoint is B000ZKBJYG/listing168810002804, missing contextual
buyer shipping and structured Game Name. Its retained next retry is
**November28,11:21:05p.m. Pacific** (2026-11-29T07:21:05Z). The existing
00:10Pacific sourcing schedule will continue normal recovery; that future run
has not been observed. No duplicate Open opportunities were found for the
verification cohort. Operator packaging-damage dismissal remains intact.

Latest server quota observation at07:03:22UTC reported Browse4,986/5,000 and
Trading4,604/5,000 remaining, resetting **November29 midnight Pacific**
(08:00UTC). This observation precedes the final chunk; it is not presented as a
post-chunk server reading. Exact final source-job admission counters are13Browse
and144Trading. No capacity block or limit event appeared in these verification
runs. Other jobs' calls and cached observations are not conflated with these
per-run HTTP totals. Existing System Health, Failed/Partial history and listing
checkpoint diagnostics remain the operational visibility paths.

Frontend verification included19 focused Node tests and TypeScript compilation;
web production verification remains limited to stable ECS and healthy ALB because
the authenticated browser runtime failed. Docker was restarted with explicit
operator approval; all database tests used disposable local containers. Temporary
ECR authentication was removed after builds. Pending Xbox policy, demand changes
and all other unrelated working-tree files were preserved and excluded.
