# Sourcing false-negative fixes — December 13, 2026

Implementation following the [miss audit](sourcing_opportunities_miss_audit_2026-12-13.md).
[Deployment and recovery receipts](aws/RELEASE_2026-12-13_SOURCING_MISSES.md)
record the deployed web/scheduler images and bounded production recovery.
No provider calls or production reprocessing were performed while implementing
these fixes.

## Matching and discovery

- Title-memory fallback no longer carries `condition_problem` or
  `availability_system` across listings. Exact-pair memory still applies, and
  product-identity negative memory remains effective. Original feedback is kept.
- `great shape` alone no longer establishes used condition. Explicit used,
  opened, torn seal and cracked-case controls remain blocked.
- Recovery verification also exposed the seller wording `seal is old and wore
  out`. It now triggers wrapping review, with negation, hypothetical and
  other-product exclusions retained. The actual Gears capture cannot reach Buy
  List on this disclosure even when the seed has no catalog identity snapshot.
- Standalone catalog `(Bundle)` annotations are excluded from the generated
  eBay query before the shared search cleaner. Named products such as FIFA/NHL
  Bundle, Triple Pack, Starter Pack, edition labels and platform filters remain.
  This changes the single query rather than adding a provider-request branch.
- Phase 3 assigns that standalone Amazon annotation a packaging metadata role
  instead of a core product word, and recognizes a post-platform `M 17+` suffix
  when the structured rating corroborates Mature 17+. The original title and
  package/condition evidence remain available to the independent safety checks.

## Automatic duplicate suppression

An action is automatic compaction only when its action type, reason, recorded
cleanup source and keeper ID all agree. Fresh normal scoring ignores that
compaction as historical operator rejection. Listing-action filters likewise do
not hide a newly evaluated alternative merely because of the automatic action.
Real purchases, dismissals, condition decisions, feedback and holds are preserved.

The non-Phase-3 merge path can reconsider a dismissed row only with proven
automatic-compaction history and no later explicit decision. The active Phase 3
stored-evidence writer's lifecycle/concurrency protections are unchanged: it can
still refuse to reopen an existing protected row. New-cycle fresh discovery and
scoring can produce an alternative normally, followed by the existing one-open-
ASIN compaction. This is not an automatic bulk restoration of historical rows.
The original compaction actions and keeper links are retained for auditability.

## Visibility and counters

- Closest Excluded has an explicit **Include previously seen, unreviewed listings**
  option. It bypasses prior-cycle suppression only. Default picker counts retain
  their existing new-exclusion semantics, explained alongside the checkbox.
  Workflow, presentation, condition, purchase, platform and economics gates stay
  active. It does not move anything to Buy List.
- The response and UI show fetched rows, after workflow filters, near misses,
  after prior-cycle filtering, and after review/presentation history. These counts
  describe the fetched request set, not an unbounded total rejection census.
- Durable discovery records bounded exclusion-reason counters (40 reason buckets
  plus overflow), up to 20 small ASIN/listing/reason samples per run, and bounded
  reasons on existing resolved work checkpoints. No raw snapshot archive is added.
- Coverage Cycle displays the latest run's summary-stage discovery funnel and
  recorded reasons. Older runs without new metrics are explicitly identified.
- Per-item qualifying counters are recounted from open actionable-format rows
  scoped to the touched cycle-item IDs across runs, with deterministic pagination.
  Retries do not add the same rows twice; held/rejected/dismissed rows do not count.
  Historical completed-cycle totals are not mass-rewritten. This open-row count
  is not the final UI count after every user filter or external workflow guard.
- Relevant run-call labels now say Browse calls. Trading remains separately
  accounted by the existing shared eBay resource ledger.

## Verification

All tests used offline fixtures and mocks. The fixtures preserve the supplied
listings' captured titles, condition, item specifics, descriptions, prices and
shipping evidence; no customer or credential data is included.

- 139 targeted Python tests passed covering search, durable recovery and actual
  CLI boundaries, matching, Phase 3, condition controls, telemetry and counting.
- A subsequent captured purchase-format regression passed with the local group
  of nine miss-regression tests: the first Harry Potter listing reaches `buy_now`
  with $8.43 estimated profit, and the second reaches `best_offer` with a $10.78
  item-price cap. Gears' core-name conflict is removed. Its captured worn-wrap
  disclosure requires review independently of product identity.
- Actual Closest Excluded route tests, listing-action suppression tests, sourcing
  hook tests and Coverage Cycle refresh tests passed. They verify history-mode
  counts, purchases/dismissals, variation boundaries, cache/request parameters,
  initial-load versus background rendering, and error retention.
- `npm.cmd run build` passed compilation, TypeScript and page generation.

## Activation and recovery

No SQL migration is required. Both the scheduler image and web image have been
deployed. A web-only deployment does not activate Python matching/discovery
fixes. Keep production schedules on
their documented named groups and retain cloud execution guardrails.

Before recovery, inspect current Supabase capacity and tiny-read availability,
verify deployed image/policy versions, and check eBay capacity. Prefer a bounded,
fresh evaluation of the supplied pairs and a small affected cohort. Preserve
saved reviews and explicit lifecycle decisions. Do not clear actions, bulk-open
dismissed records, or reuse old commercial evidence to authorize buying. Existing
search checkpoints are not cleared; the corrected discovery query takes effect
on newly performed searches. After deployment, verify Coverage Cycle/history
controls in the authenticated AWS-hosted browser and review recovered candidates.
