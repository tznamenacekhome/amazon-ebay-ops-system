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
- One protected, read-only current GetOrders reconciliation returned24 orders
  and24 line items:20 exact persisted lines/orders, four absent order headers and
  lines,13 existing orders with all known tracking already present. These counts
  must not be interpreted as24 missing orders.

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
