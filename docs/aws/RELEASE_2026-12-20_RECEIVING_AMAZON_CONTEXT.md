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

Source commit `170cab6af537` is pushed to `origin/main`. The documented AWS
web deployment script built and deployed `mbop-web-task:265`, pinned to
`297464765814.dkr.ecr.us-west-2.amazonaws.com/mbop-web@sha256:6a3dd3ac64c4d16eb3abe03fc7340260e53a818e8ebeb62e844ec07116081636`.
The actual running task's digest and build SHA match. Scheduler and receipt pins
remain worker 206; ZFI purchases remain on 195. Cloud/local flags are preserved.
This release did not register a scheduler revision or update schedules. The
release's temporary ECR credential file was removed after the push.

ECS completed the web rollout with desired/running 1 and pending 0, and its
load-balancer target is healthy. A final server/filter data check at approximately
10:27 AM PST returned the same 46 actionable Buy List rows, with no offer-history
warning. This check and the new reference endpoint probes remain read-only.

Additional production-data probes confirmed positive sale history as well as
unknown data: B0051TLAZ4 returned last unit sale $36.99 with 6/9/16 units in the
three windows; B004JSDQPU returned $105.99 with 1/1/1 units. The two MF examples
returned current prices $69.99 and $59.99 with one listed unit each. These are
point-in-time observations, not fixed fixtures or price updates.

Authenticated browser verification remains unavailable: the post-release browser
helper failed to start with Windows `os error 3` (path not found). The build,
React rendering, actual API/data-owner probes and AWS health checks are not
presented as a successful signed-in visual check.
