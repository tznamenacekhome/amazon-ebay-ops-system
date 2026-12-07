# December 7, 2026: Closest Excluded run picker counts and retention

Closest Excluded now defaults to the newest catalog coverage cycle, rather than the combined latest-runs view. The picker lists catalog cycles and Flipmine import batches started within the rolling last seven days. This is picker retention only: operational history, dismissals and source records are retained. If a selected run ages out while the page is open, selection returns to the newest recent catalog cycle. If there is no recent catalog run, the default is explicitly empty rather than silently selecting Flipmine or older history.

Every run option shows its available Closest Excluded opportunity count (including zero). Counts describe the whole eligible run before search, reason and inventory filters; the control tooltip states that scope. Existing qualification, profitability exclusion, physical-condition dismissals, prior-run deduplication, exact-listing winner selection and Flipmine source membership all precede counting. Errors display count unavailable rather than a false zero.

The metadata request is separate and cached in minute buckets with database revision validation. Auxiliary counts run two at a time and use the existing revision-aware server/client caches. The count response uses the same qualification/listing-deduplication path as the table and skips display enrichment for prices, inventory, images, raw provider payloads and review evidence. The selected table loads independently. Reads retain existing ASIN batching, pagination and candidate bounds; no full-table aggregate or migration was introduced. New UI logic is in ClosestExcludedRunPicker.tsx and useClosestExcludedRuns.ts, preserving the small page composition.

Validation:
- Actual opportunities GET regression verifies exact count/list summary parity for Catalog and Flipmine, metadata-only retrieval, no last-sale display enrichment for counts, rolling seven-day cutoff including the boundary, newest-catalog default and no-catalog empty state.
- Rendered picker test verifies nonzero/zero/loading/error labels, default catalog selection, explicit Flipmine selection and expired-selection fallback.
- Run-filter and resource-cache suites passed; TypeScript no-emit check passed.

No provider search, source-data deletion, broad sync or schema change is part of this release. AWS deployment and production verification receipt follows.
