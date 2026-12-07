# Opportunities performance review, December 7, 2026

## What changed

Opening Sourcing previously treated a completed Flipmine import as a new completion every time the component mounted. That discarded the browser cache and forced a second Buy List build. The page now refreshes on an observed completion, including a status read that finishes an evaluated import. The collapsed Flipmine panel requests progress only. Opening its history loads quota and outcome details. Active imports keep their polling and finalization behavior.

Buy List previously queued ten other tab requests after loading. Views now load on selection and can be reused when revisited. Both browser and server have separate bounded caches for view responses and picker counts/metadata. The server validates the database revision before use and again before storing a new result. The browser checks on entry, visible polling and focus. Local refreshes/actions clear both caches and refresh mounted picker counts. Recency-based eviction keeps frequently used entries available. Server caches live in each web process and start cold after replacement.

A Closest Excluded request for a recent, eligible Flipmine tab now starts with its actual member opportunity IDs, including reused catalog evaluations. The existing selected-tab prior-history gate already removed all other rows before deduplication. The general query remains available for other scopes and historical cases. Count-only requests skip unused batch metadata and sales-velocity display lookups. Lists filter ended open listings and source mismatches before inventory, price, sales and image enrichment. Supplemental Flipmine hydration skips opportunities already fetched.

## Read measurements

Single before/after samples from a local Node process invoking the actual API handler against the same operational Supabase project. The meter counted database HTTP requests and uncompressed response bytes. Timings include workstation-to-database latency. They exclude browser rendering and ECS/ALB transit.

| Request | Cold before | Cold after | Database calls | Database response bytes | Warm after |
| --- | ---: | ---: | ---: | ---: | ---: |
| Buy List, All Open, 0 qualifying rows | 4.39 s | 2.85 s | 31 to 22 | 2,181,730 to 2,090,050 | 67 ms |
| Latest completed Flipmine tab, 2 Closest Excluded opportunities | 5.65 s | 1.56 s | 40 to 19 | 9,035,525 to 987,239 | 81 ms |

Both warm server reads made one freshness RPC. A same-revision browser hit reuses the view locally. Cold Buy List with zero results is a useful lower bound on work done before qualification. Results for populated or different runs will vary.

## Architecture decisions worth reviewing

1. **Live counts across every run.** The picker asks for one exact qualification per recent run when cold. Keeping the counts current after dismissals is valuable. A persisted per-run set of qualifying opportunity IDs, updated when runs complete and when relevant actions arrive, would allow counts and lists to share work. A frozen count captured at import would be cheaper but could disagree with the table after a dismissal.
2. **One revision for listing decisions and enrichment.** Writes across sourcing, purchases, Amazon sales/inventory and Keepa can invalidate multiple queues while the operator is idle. The migration installs statement-level triggers on 27 tables and later adds offer-history invalidation. A future split should distinguish changes that alter membership from changes that only alter displayed prices, images or sales. Inventory filters and purchasing safeguards would still need the revisions for their actual dependencies.
3. **Cost of a cold list.** The endpoint reads candidate and matching data, applies historical action and prior-presentation rules, then loads sales, Keepa and inventory context. Some display enrichment still runs before result limiting. A compact database read model for qualification plus display enrichment of visible winners would reduce transfers. Preserve the existing ordering of search, inventory filtering and duplicate-listing selection. In particular, a page limit before those operations can omit a valid opportunity.

## Verification

The targeted route, cache, run-count queue, hook and import-status regressions passed, including unchanged and changed revisions, operator actions, tab membership, count/list parity and 70 picker entries retaining the Buy List. TypeScript and the local production build passed. Of 36 sourcing test files, 34 passed in the broader invocation. The adjudication integration test requires a separately provisioned disposable database container, and the historical offline review-routing replay lacks the current latest-runs query in its capture.
