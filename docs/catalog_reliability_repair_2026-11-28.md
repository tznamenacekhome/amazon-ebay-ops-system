# Catalog reliability repair — November 28, 2026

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
- Listing evidence retries back off from one hour to at most one day. Six failed
  evidence attempts retain an explicit review disposition; they do not silently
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
