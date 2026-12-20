# Receiving Amazon references and sourcing status - December 20, 2026

## Today's sourcing check

The scheduled sourcing group ran 12:10-4:06 AM PST. Daily catalog sourcing
reported `ok`; neither of the previously repaired Python crashes recurred.
The group is `degraded` because listing availability paused at the configured
protected quota boundary, rather than because the catalog worker crashed.

- Cycle 219 (`d75bb5f1-de20-48ac-9a28-838829978980`) finished at 2:57 AM PST
  as `completed_with_exceptions`: 1,610 searched of 1,617 eligible ASINs, seven
  retained evidence reviews. Run `ff0d04a1-fb83-4ee0-976b-20ccdc0db2d4` ended
  with `cycle_completed`. Its `partial` status reflects retained reviews.
- A follow-up run `366f2ee6-2659-4add-a830-659c55374c8c` searched 289 ASINs
  in cycle 220 (`6594e914-1142-45c1-894e-b3be1455cedd`). It stopped normally
  at 4:02 AM for `protected_operational_capacity`, leaving 1,327 ASINs in
  that repeat pass. These are not 1,327 omissions from the completed first pass.
- The later availability refresh retained 250 pending row checks for quota
  recovery. The ledger showed Browse 4,750 used/250 remaining and Trading
  4,509 used/491 remaining. Next Pacific reset: December 21 at midnight;
  the sourcing schedule remains 12:10 AM. No quota override or reprocessing
  was performed during this read-only check.
- At approximately 10:08 AM PST the actual Buy List server/filter code, read
  locally against production data, returned 46 actionable rows: one Buy Now,
  44 Best Offer and one multi-unit, with no offer-history warning.

Production web 264 was stable, no scheduler task was running and the catalog
lease was unowned. The database capacity guard and a tiny read passed: PostgreSQL
up, approximately 1.64 GiB available memory, 0.35 GiB free swap and 8.42 GiB free
disk. This does not measure disk IO budget. Existing reviews, user decisions,
quota policy and marketplace data were not changed by the audit.

## Receiving change

Each Receiving detail item now shows the same read-only references as the
Opportunities columns, below Sell Price/Buy Price:

- **Last Sold:** own last sale price/date and units sold over 90/120/365 days.
- **My Price:** current listing price, combined FBA/MF stock, and purchased,
  received and outbound pipeline quantities (the existing pipeline tooltip).

Both workspaces use the same backend owner in `web/app/api/_amazonItemContext.ts`
and display components in `web/app/components/AmazonItemContext.tsx`. Twenty-one
moved functions are unchanged. Amazon `DEFAULT` is explicitly recognized as MF.
Nullable numeric parsing now preserves missing values, allowing the existing
listing-price, FBA-component and outbound-quantity fallbacks to execute instead
of treating missing data as zero. All calculations remain server-side; purchase
landed cost still comes from the existing authoritative backend field.

`GET /api/receiving/amazon-context` validates and deduplicates 1-50 ASINs per
request and returns only the requested ASINs' reference values with `no-store`.
It reads existing normalized tables; it makes no Amazon/eBay/Keepa provider calls.
The dialog requests only visible ASINs, batches larger sets, debounces edits,
cancels abandoned reads and ignores late responses for an earlier ASIN. Reference
errors allow retry and never gate closing or receiving. A reference arriving
does not change the operator's Sell Price or any draft field.

This feature does not save receiving, purchases, listings or supplier data. It
requires no migration and does not merge receiving with another workflow.

## Validation

Fifteen targeted Node suites passed, covering the new reference API/hook/rendering,
receiving dismissal and request handling, current FBA/MF inventory and existing
Opportunities qualification, holds, exclusions, cache, offer history and identity
presentation. The identity suite includes 120 Python/API/UI comparisons.
The actual receiving page test confirms that arriving reference data preserves
an entered Sell Price and that dismissal performs no writes. The API fixture
covers cancelled sales, per-unit sale prices, date windows, owned stock, pipeline,
missing data, fulfillment, input bounds, query scope and backend failure.

Focused lint for new modules, TypeScript and the production Next.js build passed.
Full-page lint retains two pre-existing Receiving `set-state-in-effect` errors
(`setScanRows([])` and `setSelectedRow(null)`) and ten existing Sourcing unused
declaration warnings. Baseline comparison verified no new Receiving-page lint
error; those unrelated effects were not rewritten or suppressed.

A bounded local invocation of the actual new API against production data returned
200 for the screenshot ASIN B00AK4QB22 and two MF examples. The screenshot ASIN
has no recorded own Amazon sale/current listing, so those prices correctly remain
unknown; it has one received pipeline unit. The two MF examples returned current
prices and stock. This is functional data verification, not an authenticated
request to the AWS-hosted route or browser verification.

## Deployment receipt

Web-only release using the documented AWS deployment script. Keep scheduler and
receipt pins at worker 206 and the separate ZFI purchase pin at 195. Record source
commit, web revision/digest, stable AWS health and browser verification outcome
after deployment.
