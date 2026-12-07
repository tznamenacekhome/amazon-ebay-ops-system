# December 7, 2026: Closest Excluded run picker counts and retention

Closest Excluded now defaults to the newest catalog coverage cycle, rather than the combined latest-runs view. The picker lists catalog cycles and Flipmine import batches started within the rolling last seven days. This is picker retention only: operational history, dismissals and source records are retained. If a selected run ages out while the page is open, selection returns to the newest recent catalog cycle. If there is no recent catalog run, the default is explicitly empty rather than silently selecting Flipmine or older history.

Every run option shows its available Closest Excluded opportunity count (including zero). Counts describe the whole eligible run before search, reason and inventory filters; the control tooltip states that scope. Existing qualification, profitability exclusion, physical-condition dismissals, prior-run deduplication, exact-listing winner selection and Flipmine source membership all precede counting. Errors display count unavailable rather than a false zero.

The metadata request is separate and cached in minute buckets with database revision validation. Auxiliary counts run two at a time and use the existing revision-aware server/client caches. The count response uses the same qualification/listing-deduplication path as the table and skips display enrichment for prices, inventory, images, raw provider payloads and review evidence. The selected table loads independently. Reads retain existing ASIN batching, pagination and candidate bounds; no full-table aggregate or migration was introduced. New UI logic is in ClosestExcludedRunPicker.tsx and useClosestExcludedRuns.ts, preserving the small page composition.

Validation:
- Actual opportunities GET regression verifies exact count/list summary parity for Catalog and Flipmine, metadata-only retrieval, no last-sale display enrichment for counts, rolling seven-day cutoff including the boundary, newest-catalog default and no-catalog empty state.
- Rendered picker test verifies nonzero/zero/loading/error labels, default catalog selection, explicit Flipmine selection and expired-selection fallback.
- Run-filter and resource-cache suites passed; TypeScript no-emit check passed.

No provider search, source-data deletion, broad sync or schema change is part of this release. AWS deployment and production verification receipt follows.

## Deployment receipt

Application commits 4a28097, UTF-8 correction 0cf3f0f and count-queue correction 17842e304d12 are pushed to origin/main. An initial Docker compile rejected Windows encoding before any task update; corrected local and Docker production builds passed. The first live check exposed a metadata timer restarting unfinished counts. The final queue is independent of clock-only metadata refreshes, preserves known counts, and refreshes when run IDs or the database revision change.

- Final web task mbop-web-task:252, account 297464765814, cluster mbop-cluster1, service mbop-web-service.
- Image digest sha256:f3c43726717a1ce077fd72baf7f87a138858fc08fb519aadb638b620fb387dcc.
- deploy-web.ps1 completed; aws-web-status.ps1 confirmed COMPLETED, desired/running 1, pending 0, and both build variables 17842e304d12.
- Clean build checkout tmp/closest-run-picker-release excluded unrelated local Amazon COGS changes. Temporary Docker registry credentials were removed after deployment.
- Queue regression verifies progress across minute ticks, two concurrent count requests, retention during refresh, revision-driven refresh and honest unavailable labels on errors.
- Authenticated browser build 17842e3 defaulted Closest Excluded to catalog Cycle 196 (December 7), showing 4 opportunities in both picker and table. Empty cycles displayed zero. Only recent entries appeared: catalog cycles 196 through 182, Flipmine Sheet9 through Sheet4. Older entries were absent. Final auxiliary count completion is recorded below.
- Final authenticated verification completed all 21 picker counts with no loading/error labels: 15 catalog cycles and six Flipmine batches. Catalog counts: 196=4, 195=0, 194=0, 193=5, 192=0, 191=0, 190=6, 189=0, 188=0, 187=23, 186=0, 185=0, 184=2, 183=0, 182=0. Flipmine counts: Sheet9=2, Sheet8=1, Sheet7=0, Sheet6=2, Sheet5=0, Sheet4=1. Counts completed across the metadata minute boundary and known counts remained visible. The page was left on default Cycle 196, with four rows in the table and four opportunities in the picker.
