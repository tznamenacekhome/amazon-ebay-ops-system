# Catalog sourcing degradation investigation — November 28, 2026

Read-only production review; no provider requests, candidate reevaluations, schedule changes, deployment, or application changes. All dates below are Pacific. The relevant source files are identical between deployed runtime `d818acfe76f9` and current HEAD. Unrelated pending Xbox policy changes were preserved.

## Conclusion

The strongest common thread is failure isolation in the shared listing enrichment integration. Missing evidence for one listing is escalated into a job-wide transient failure. Ordered retries then return to the same unfinished ASIN, starving later work. A separate CLI/import exception-identity defect turns some genuine provider-capacity pauses into uncaught child-process failures. Neither defect requires weakening evidence requirements or increasing quotas to correct.

## Production sequence

| Date | Completed ASIN searches | Stop | Retained log evidence |
|---|---:|---|---|
| Nov 24 | 225 | `ebay_transient_error` | B0773SGZSW, Mario + Rabbids Kingdom Battle Switch: `Trading incomplete: buyer_shipping; Required evidence remains unknown: availability` |
| Nov 25 | 0 | Same | First ASIN is again B0773SGZSW; same evidence failure |
| Nov 26 | 1,300 | `ebay_child_failed` | Uncaught `ebay_sourcing_search.EbayRateLimitedError`: missing Game Name plus Trading `protected_operational_capacity`; retry Nov 27 midnight Pacific |
| Nov 27 | 250 | `ebay_transient_error` | B000ZKBJYG, LEGO Batman Wii: Trading buyer shipping unresolved; Browse Game Name unresolved |
| Nov 28 | 0 | Same | First ASIN is again B000ZKBJYG; same evidence failure |

Same-ASIN recurrence is confirmed; same exact offending listing ID is not established by the pause log, which omits that ID. No live listing calls were made to fill that gap.

AWS launched the catalog group daily around 00:10 Pacific; schedule remains enabled. The current cycle 180 has 1,815 rows: 250 searched, 50 retryable_failed, 1,515 pending. B000ZKBJYG remains first retryable item at position 251. Its `last_error` and `last_ebay_checked_at` are null.

## Confirmed code paths

1. `ebay_listing_evidence.ListingRouter.get` can exhaust usable provider evidence and raise `EvidenceUnavailable`, even after successful API responses. Missing structured Game Name or unavailable commercial evidence is not necessarily an API outage.
2. `ebay_sourcing_search.enrich_item_with_detail` converts that exception into `EbayTransientError`. The main loop breaks out of the listing, query, and seed loops. The interrupted ASIN is not counted as fully searched.
3. The parent marks unfinished chunk items retryable, then stops on `ebay_transient_error`. `fetch_pending_cycle_items` always selects lowest queue position first. There is no per-listing evidence deferral here to allow later listings/ASINs to proceed while retaining unresolved work.
4. The executable search script defines its exceptions under `__main__`; the router imports the same source as `ebay_sourcing_search` and raises that module's classes. They are distinct Python class objects. An offline run-path probe reproduced false class identity and failed `isinstance` matching for both rate-limit and transient exceptions. The Nov 26 traceback identifies exactly this uncaught imported rate-limit class. Tests import the module normally and therefore do not reproduce the CLI boundary.
5. Capacity is not interchangeable with evidence completeness. The router can encounter a Trading pause and a Browse response missing evidence, then raise a capacity exception. Retrying the whole seed after reset does not guarantee either provider will supply the missing field.

## Capacity and telemetry

The Nov 26 safeguard was real: shared daily counters record 4,492 Trading reservations for `ebay_sourcing_search.py` alone. Other counted Trading usage included purchase ingestion, order problems, offers and a targeted Flipmine invocation. Browse still had 3,410 calls remaining in the saved end-of-run observation. This was a protected Trading capacity boundary, not proof that all eBay resources were exhausted.

Nov 24/25/27/28 stopping logs and router events identify incomplete evidence. Stored search counters report no HTTP rate-limit events on those runs. These facts do not support diagnosing those stops as general eBay outages or daily quota exhaustion.

Observability also loses information:

- Parent `merge_ebay_search_summary` retains chunk stop reasons but drops the explanatory message. All five failed parent records have null `error_message`.
- Numeric metrics merge only when the key was initialized in the parent summary. Trading GetItem/GetItemShipping counters are not initialized there, so they do not reach the final run summary.
- Final `EvidenceUnavailable` carries no accumulated router metrics. The wrapper creates a fresh transient exception with empty call metrics, losing failed enrichment attempt accounting from run telemetry. Shared quota reservations remain separate and authoritative.
- Current retryable cycle rows have no specific failure reason. Listing ID, failed evidence fields, provider result and retry timing should be persisted together.

## Additional cycle integrity finding

Cycle 179 is persisted as completed while its actual 1,976 rows contain 1,561 searched, 50 retryable_failed and 365 pending. Its completion percentage is 79%. Of the 415 unfinished ASINs, 311 also appear in cycle 180 and 104 do not. Absence is not proof of lost eligible work: eligibility may have changed. Do not reopen or replay those 104 without checking current eligibility and history.

The exact write that prematurely closed cycle 179 is not yet proven. Two code risks warrant regression coverage: `refresh_cycle_metrics` excludes `searching` from remaining and never restores active status if work reappears; its paginated reads lack a deterministic order. The parent also closes a cycle whenever its pending/retryable query is empty. These are secondary investigation findings, not a claimed explanation of the five stops.

## Recommended correction, in order

1. Put shared provider exception classes in a dependency-neutral module, consumed identically by the CLI and router. Verify actual subprocess execution, not only imported functions.
2. Distinguish listing-specific missing evidence, confirmed unavailable listings, systemic provider failures, and resource-capacity waits. Persist an unresolved listing/ASIN checkpoint with its reason and retry timing; continue other safe work. Never turn unknown shipping, availability or identity into a valid buy or a confirmed non-match.
3. Ensure one unresolved listing cannot repeatedly block its entire ASIN or later ASINs. Preserve completed discoveries and evaluations, deduplicate replay, and retain unresolved work separately. Partial work must not masquerade as fully completed coverage.
4. Respect existing capacity reservations and reset times, while allowing safe use of another sufficient provider. Preserve a partial checkpoint before any resource pause; do not change allocations, cache TTLs, schedules or validation policy to work around this defect.
5. Persist complete error context and both provider counters; reconcile run counters with shared reservations. Keep failed and partial runs visible in history.
6. Audit cycle 179's completion transition and the 104 absent ASINs before any narrowly targeted recovery. Add deterministic cycle pagination and completion guards that include in-flight and deferred work.

## Validation performed and required release gates

Existing five offline suites passed: **62 tests** across listing evidence, search, catalog retry, incremental processing and completion. The installed environment has no pytest; suites ran through unittest. No application tests or production data were modified. The independent offline exception-identity probe reproduced the CLI/import defect.

Required new regressions before a fix is released:

- Actual CLI subprocess receives a router rate-limit/transient error and persists a clean checkpoint.
- Incomplete listing followed by a valid listing and a second valid ASIN: valid work persists; unresolved work remains discoverable and retryable; replay creates no duplicates.
- The same missing evidence recurs after UTC/Pacific rollover without starving later queue positions.
- Trading reserve reached with sufficient Browse evidence versus insufficient Browse evidence; preserve buying safeguards and accurate capacity status.
- Genuine systemic API failure still pauses visibly with bounded retries.
- Interrupted chunks retain completed results and call accounting.
- Cycle completion includes searching/deferred rows, remains correct above one page, and cannot report full success with relevant unresolved work.

Local read-only receipts: `tmp/sourcing-date-review.json`, `tmp/sourcing-scheduler-dates.json`, `tmp/sourcing-date-cleanlogs.json`, `tmp/sourcing-degradation-evidence.json`, `tmp/sourcing-cycle-reconciliation.json`. These are diagnostic artifacts, not production recovery instructions.
