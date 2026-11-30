# eBay buyer ingestion reliability repair — November 29, 2026

## Confirmed cause

The optional listing-image URL lookup exhausted its **background** admission at
the protected Trading operational reserve. `EbayQuotaPaused` escaped
`transaction_with_listing_images`, whose nonfatal handlers covered HTTP and XML
errors but not shared quota outcomes. The failure occurred during item payload
construction, after GetOrders succeeded and potentially after earlier order/line
writes. This is not an Orders retrieval, database constraint, identifier,
pagination or general API outage diagnosis. There was no HTTP429 in this path:
the optional GetItem was refused by local admission before an HTTP submission.

The latest traceback is worker176, image
`sha256:31c566d1d06d6bd9918319348f603038985ebb17cd77c63870c4c3bdec0dbc48`,
code `cfeb95830aca`. The first failed execution has the same stack and reason.
Listing URL capture originated in986e148 (October24). Commit1ffadb2 (November23)
routed it through shared Trading admission with background priority, without
updating this optional caller's exception handling. The buyer source has not
changed since that integration. The recent catalog reliability fixes did not
modify buyer ingestion; higher shared usage exposed the latent caller defect.
There is no `__main__` exception-identity mismatch in this failure.

## Timeline and business impact before recovery

- Last successful buyer execution: November28,10:01:20p.m. Pacific
  (2026-11-29T06:01:20Z), run44e1a3b9-6923-453f-a10b-4c413a775556.
- First failure: November29,4:01:37a.m. Pacific
  (2026-11-29T12:01:37Z), rundafc2b7c-78e0-44a5-9366-5001079ca6b8.
- At investigation start:13 failed executions since that success, most recently
  November29,6:00:48p.m. Pacific. The quiet period between the overnight catchup
  and daytime hourly jobs reflects the unchanged existing schedules.
- First failed retrieval returned22 orders; the latest failures returned24.
  Partial writes did occur. The latest failed import batch currently references
  six order headers and five item rows. Earlier batches also retain references;
  these are surviving references, not an immutable historical write count,
  because subsequent refreshes replace each row's import-batch association.
- One read-only current GetOrders reconciliation returned24 orders
  and24 line items:20 exact persisted lines/orders, four absent order headers and
  lines,13 existing orders with all known tracking already present. These counts
  must not be interpreted as24 missing orders.

The local reconciliation probe initially used the local default quota guard
(disabled). It made one GetOrders request outside shared admission. This was an
investigation mistake, not the production failure mechanism. The probe now
explicitly enables and asserts admission before any future call; it was not
rerun just to validate that setting. That one diagnostic request is reported
separately, and no authoritative quota/usage record was overwritten. Production
ECS ingestion has the guard enabled and its request delta reconciles below.

The four missing exact order/line pairs before recovery were:

| Order ID | OrderLineItemID |
| --- | --- |
| 07-15499-40763 | 307006187639-10090877489307 |
| 14-15486-12527 | 128134163144-10086756227214 |
| 16-15482-81533 | 306943441384-10086757809216 |
| 21-15473-69000 | 327465282879-10090900574921 |

All are within the normal seven-day incremental window. No historical reimport
or catalog/Flipmine reset is needed. Missing purchases cannot participate in
receiving or sourcing purchase matching until ingestion recovers them. Exact
post-recovery quantities, costs, tracking and lineage are reconciled separately;
the before snapshot is retained locally without customer data.

## Correction

Only `ebay_sync_buyer_purchases.py` changes runtime behavior. It catches the
canonical quota-pause type at the optional URL-metadata boundary, logs safe
resource/reason/retry timing once and stops further optional image lookups for
the invocation. It neither elevates those calls to essential priority nor
changes any quota allocation or admission behavior. Saved image URLs remain
available. No photograph is downloaded, inspected or analyzed.

Processed transaction JSON retains a small `mbop_listing_image_lookup` deferred
marker for metadata not acquired because of this pause. This optional metadata
does not block required purchase persistence. It may be retried by an otherwise
eligible normal refresh; no new backfill, discovery job or schedule is added.
Existing skip-with-tracking behavior means some optional URLs may remain absent.

Required order retrieval and persistence errors still fail visibly. New stage,
order and line-ID diagnostics omit exception bodies, credentials and raw provider
payloads. The job does not print its success summary until its required loop
finishes. No broad exception swallowing, new matching policy, schema migration
or order identity/cost calculation change is introduced.

## Regression and acceptance

The sanitized reserve-pause regression failed before the correction with the
same uncaught `protected_operational_capacity` exception and passes afterward.
An actual subprocess executes the real buyer `__main__`, with only external I/O
isolated, and processes subsequent orders after the imported quota exception.
Negative controls preserve systemic core failures and safe persistence diagnostics.

The buyer PostgreSQL acceptance suite runs real normalization/upsert functions
against a disposable database via a small test-only Supabase-shaped adapter.
It covers new/multiple lines, tracking links, partial interruption/recovery,
duplicate-free replay, manual ASIN/title/cost protection and existing receiving
history. Optional malformed XML remains nonfatal. Existing buyer cost/refund,
purchase-matching, ingestion-lock, Trading/quota, declined-offer, Flipmine and
catalog reliability suites are included in the release gate.

## Deployment plan and invariants

Preflight: AWS297464765814/us-west-2, latest worker189, web241. Both scheduled
purchase-ingestion jobs use176; the existing on-demand ZFI purchase refresh is
pinned to172. Task172/176/189 configuration is identical except image. The new
worker is based on176 and includes the committed catalog/Flipmine corrections.
Only the two purchase-ingestion schedule references and on-demand purchase pin
are advanced; other schedules, commands, cadence, networking, permissions,
quotas, provider selection and cache settings remain unchanged.

Run one normal `purchase-ingestion` orchestration after deployment, using its
existing shared lock and incremental windows. No actual purchase, offer, return,
cancellation or marketplace listing mutation is authorized or performed.
Production success, recovered identities, inventory/tracking/cost reconciliation,
request counts and final runtime receipts will be appended after observation.

## Observed production recovery and rollout

Runtime `28aded25b7bc` deployed as worker190, image
`sha256:efc9efb02863c5c439de64a1000f3b25b2446579d4d9320e38b581d08ca909d3`.
Both purchase-ingestion schedule targets advanced176→190. All19 other schedules
match their original configuration; worker190 matches176 except image. Catalog
and Keepa-priority remain pinned to189. The existing manual Flipmine launcher
follows the latest shared family, whose configuration and sourcing behavior are
compatible and unchanged by this buyer-only correction.

The on-demand purchase refresh was repinned172→190 through normal web rollout:
web242, image
`sha256:174d586011dbbd2287d9518d785e44724010dc2e521b93e4516ae1b6064d3102`.
ECS reached COMPLETED, desired/running1/1, pending0, with a healthy new target.
Its task definition matches web241 except image/build-SHA fields and the purchase
worker pin. No credentials, permissions, command, networking, quota allocation,
provider priority, cache TTL or schedule timing changed. Temporary ECR auth was
removed after publishing.

Exactly one normal incremental recovery was launched with existing shared
ingestion reservation/lock, run013f2573-34a8-4471-be87-8f1606b0fc24,
taskb0564d7516b641198b8d59200e4e2ae5. Buyer stage ran November29,
**6:43:56–6:44:07p.m. Pacific**. The whole group finished at6:44:31p.m.,
ECS STOPPED/exit0 and scheduler `ok`. Declined offers, buyer purchases and sourcing
purchase matching all finished `ok`.

| Recovery result | Count |
| --- | ---: |
| Orders / line items retrieved | 24 /24 |
| New orders / lines recovered | 4 /4 |
| Existing orders updated | 7 |
| Existing orders skipped with tracking already present | 13 |
| Missing-ID / incomplete-checkout / other skips | 0 /0 /0 |
| Duplicate order or line identities | 0 |
| Optional image URL lookups deferred | 6 |
| New sourcing purchase matches | 4 |

Exact post-run reconciliation found all24 headers and24 unique exact line IDs.
All20 original item IDs remain unchanged. Provider-quantity mismatches:0;
provider/manual-authoritative unit-cost mismatches:0; tracking mismatches:0.
Existing ASINs, Amazon titles, target prices, systems, conditions, manual flags,
received/verified dates and protected workflow states were preserved. All13
original shipment links and both MF inventory lots retained quantities/costs and
identities; there were no FBA links in this bounded cohort. This is an exact
cohort reconciliation, not a claim about unrelated historical purchases.

Required purchase work has no unresolved records in the reconciled cohort.
Six optional URL-metadata markers remain deferred until background capacity is
available (reported reset November30 midnight Pacific,08:00UTC). These are
not missing orders and are not purchasing/matching evidence. Saved URLs remain
available; no photograph was downloaded or evaluated. No extra metadata backfill
or second ingestion was triggered merely to clear these optional markers.

## API accounting and preservation

The recovery buyer child made exactly **one essential Trading GetOrders** call,
reconciling shared usage13→14. It made zero image GetItem HTTP submissions, zero
Browse calls and no request retry/429. The background image admission pause was
logged once and subsequent optional lookups stopped. The normal companion
declined-offer job consumed six Trading calls (its separate usage64→70), so the
controlled group used seven metered Trading requests. The earlier diagnostic
GetOrders call described above is one additional unmetered operation; its HTTP
retry count was not separately captured. No usage or quota
record was rewritten to conceal or retrospectively fabricate admission.

Catalog180 remained **1,853/1,860 searched, seven remaining**, with no queue reset
or lease interference. All Flipmine tab statuses and row totals matched the
pre-recovery snapshot. Source provenance, manual decisions, purchasing safeguards
and deployed listing-level catalog recovery remain intact. Deferred policy work
and all unrelated working-tree files were excluded from the isolated build.

## Final gates and limits

- Python regressions:231 executed,201 passed,30 explicit database cases skipped
  in that invocation. Includes actual CLI, buyer/refund costs, matching,
  concurrency lock, shared Trading/quota, offers, Flipmine and catalog recovery.
- Disposable PostgreSQL:40 passed separately (3 buyer,7 shared quota,
  12 catalog,14 Flipmine transactions and4 Flipmine progress).
- Existing ZFI contract, receiving request transport and tracking-scan Node suites
  passed. The unchanged receiving-dismiss test harness fails because its mock
  `window.location` is undefined; reproduced on clean baseline8a88e6b. No receiving
  UI code was changed to satisfy that unrelated test.
- New worker offline `purchase-ingestion --list` smoke passed. Normal worker and
  web image builds succeeded; web compilation/TypeScript succeeded.
- On-demand purchase refresh was not separately invoked: its compatible worker
  configuration, live pin and existing launch/authorization contract are verified.
  Actual successful ingestion is established by the normal guarded recovery.
- Optional metadata remains deferred as above. The read-only local probe guard
  oversight is explicitly recorded; production recovery admission was verified.

Machine-readable deployment and recovery evidence is in
`ebay_buyer_ingestion_repair_receipt_2026-11-29.json`. No schema change or broader
historical replay was required. No actual marketplace purchase, return,
cancellation, bid, offer or listing change was initiated.
