# MF return report encoding and Sales Orders shipping

## Confirmed problem

MF return synchronization failed from December 18, 7:52 PM Pacific because it
decoded every report as UTF-8. Latest completed report `1204403020814` actually
declares `text/plain; charset=Cp1252`. A read-only download of that existing
document, using matching configured seller/project identity, parsed exactly
four returns after strict Cp1252 decoding. No replacement report was requested
for diagnosis and no PII was logged or saved in the diagnostic projection.
The page and its source view had zero normalized records before recovery.

Return order IDs: `114-4377178-5797809`, `111-8552183-5594608`,
`114-8231906-4081825`, `112-1548791-8294643`, one unit each.

## Changes and validation

The importer reads the report download's Content-Type charset. Only verified
UTF-8 and Cp1252 are supported; absent charset defaults to UTF-8. UTF-8 BOMs are
handled; invalid bytes, unsupported charsets and binary NUL data fail visibly.
GZIP decompression and existing structural/identity/fulfillment validation
remain authoritative. No lossy decoder or weakened matching is introduced.
The prior tests only generated UTF-8 report bytes. Nineteen sync regressions
now pass, including a Cp1252 report-to-import case with smart punctuation and
strict invalid-byte/unsupported-encoding checks.

Sales Orders adds **Shipping Collected**, sourced from the exact order/item's
existing `amazon_sales_order_items.shipping_price_amount`. It shows the
reported item-line shipping charge, excluding the separately stored shipping
tax; missing remains unknown and explicit zero stays zero. The backend enriches
only the returned page, and does not allocate an order-wide charge to every
line or change profitability math. Fulfillment Method header and values are
centered. No schema migration or price/listing setting change is needed.
The shipping regression covers multiple lines, zero, unknown, read failure and
unchanged profit. TypeScript passed. A local build was blocked by Google Fonts
network access; the clean release Docker build is the release compile check.

## Deployment and recovery

Pending execution. Commit only this feature set; preserve the unapproved FBA
age edits. Use an isolated clean worktree for Docker deployment. Existing web
baseline is revision272; both Recent Amazon Sales schedules use scheduler206.
Preserve all schedule cadence, command, resource, role and networking settings.
Update only those two targets to the fixed scheduler image. Ensure manual
MF-return refresh uses a worker with this fix without changing unrelated
sourcing, receipt or ZFI task pins. Use the normal MF returns lease/telemetry
and verify four exact normalized return records in the page's source view.
Imports do not confirm receipt, inspect/restock items, submit claims/refunds,
or change prices/listings. A report import alone is not full sync success.
Record full-run completion separately. Verify the stable ECS web image and
authenticated production MF Returns and Sales Orders screens. If browser
automation is unavailable, distinguish that limit from database verification.
