# Shared eBay evidence and price-filter release - December 3, 2026

Operator requested document, commit, push and deploy. This release includes the
complete pending evidence-reuse and search-optimization work documented in:

- [Quota-efficiency investigation](sourcing_quota_efficiency_investigation_2026-12-03.md).
- [Search price boundary](sourcing_search_price_boundary_2026-12-03.md).
- [Shared observation reuse](ebay_shared_evidence_reuse_2026-12-03.md).
- [Sanitized four-call production gate](ebay_evidence_release_2026-12-03_auction_gate.json).

## Reviewed changes

Six integration files change: the shared cache/budget and listing router, catalog
search, durable catalog recovery, Flipmine worker and shared scoring context.
The price filter uses existing ASIN economics with Best Offer headroom; the live
hybrid-auction control passed. The country filter now uses scalar syntax after a
confirmed production API warning. Full normal purchasing evaluation remains.

Cross-source observations persist independently of ASIN-specific verdicts, including
early exclusions and shipping pauses. Fresh scoped shipping can be reused. Original
age is retained across workers, including when an older worker updates a cache-row
timestamp. Real Browse fallback bypasses the transport cache after evidence has
already failed router reuse, preventing a partial Trading observation from being
mistaken for fresh Browse evidence. Terminal cached observations need no new call.

The complete-detail viability check uses the same deployed identity policy/scoped
operator decisions as final scoring before shipping. Search-summary screening
retains its existing policy, and missing required identity evidence still falls
back before exclusion. Durable detail-reason/outcome counters now populate.

Tests include two updated existing files, two new reuse/persistence suites and a
bounded retained text/structured fixture. No photos were downloaded or analyzed.
No unrelated web source, dependency, migration, credential, API allocation, cache
TTL, schedule timing or purchasing threshold changes are included. Immediate
repeat coverage passes remain unchanged. Reuse does not add single-flight locking
for concurrent first-time misses or a complete long-lived marketplace index.

## Verification before rollout

- **200 offline Python tests passed** after final country-filter and rollback-switch
  changes. Includes matching/condition/package/scoped-review safeguards, actual CLI
  recovery controls and cross-source observation reuse.
- **24 disposable PostgreSQL tests passed** for cache persistence, quota concurrency,
  Flipmine provenance, partial recovery and duplicate-free writes. Repeated cache
  checks are included in that total, not counted as additional distinct tests.
- **Four** production Browse searches were explicitly approved and ledger-accounted
  under `essential:release_verification_price_boundary.py`. No bids/offers or
  purchases occurred. The $12 bid / $25 BIN hybrid survived an $18.50 ceiling,
  while 15 over-cap fixed-price controls disappeared. The corrected scalar-country
  capped request retained that hybrid and returned no API warnings.
- This establishes one live hybrid-auction example, not exhaustive auction parity.
  `MBOP_EBAY_SEARCH_PRICE_BOUNDARY=false` disables the price filter for rollback;
  the verified implementation defaults true.
- Diff whitespace checks passed. No untracked ignored scripts, environment files
  or credentials are included in the release.

## Rollout scope and baseline

AWS snapshot: account297464765814, us-west-2. Web247 remains unchanged because
there is no web application code change. Main sourcing/Flipmine worker197 and
wholesale worker196 are the rollback bases. The existing ZFI purchase pin195 is
preserved. The three affected schedule targets are catalog sourcing, saved
Flipmine checkpoint recovery and wholesale; the other18 schedules remain unchanged.
Each worker's base configuration is preserved independently. No active worker
existed at the snapshot, and no worker is stopped for this rollout.

Commit, immutable-image, target-readback and read-only runtime verification
receipts are appended after deployment. No new sourcing run, import, historical
replay or marketplace action is required for deployment verification.
