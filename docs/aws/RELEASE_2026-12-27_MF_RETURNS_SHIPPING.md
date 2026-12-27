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
existing `amazon_sales_order_items.shipping_price_amount` less `ship_promotion_discount_amount`. It shows the
net item-line shipping charge after promotions, excluding the separately stored shipping
tax; missing remains unknown and explicit zero stays zero. The backend enriches
only the returned page, and does not allocate an order-wide charge to every
line or change profitability math. Existing Sale Price already includes this revenue; the new column is a breakdown, not additional revenue. Fulfillment Method header and values are
centered. No schema migration or price/listing setting change is needed.
The shipping regression covers multiple lines, zero, unknown, read failure and
unchanged profit. TypeScript passed. A local build was blocked by Google Fonts
network access; the clean release Docker build is the release compile check.

## Deployment and recovery

Worker source `2b5d46fcb210`, task revision215, image
`sha256:5ae3b3f6eb1de3a15e511151c161462ade94469edaf8e1519e574022572420e2`.
Only `mbop-amazon-sales-recent-day` and `mbop-amazon-sales-recent-catchup`
changed from scheduler206 to215. Their exact commands and Pacific cron
expressions were read back unchanged. Other schedules were not updated.
Manual MF refresh has an independent `MBOP_MF_RETURNS_TASK_DEFINITION` pin;
it does not change sourcing210, receipt206 or ZFI195. The deployment script
accepts that optional pin independently.

The normal fixed integration ran against production with the standard database
capacity guard, seller/project checks, account lease and run telemetry. It
reused report `1204403020814` and completed at 2026-12-27 22:53:15 UTC
(2:53:15 PM Pacific), run `c55d9edc-0d82-46b5-a51f-091fba0bba77`.
Stats: four returns imported, one report, four packages checked, zero admitted
financial transactions, ten non-customer references skipped, 26 explicit FBA
finance transactions skipped, no unresolved work/error. The normal integration
was executed locally against production; this is not a claim that a new full
sync already completed inside ECS.

All four exact order IDs above were independently read back in
`vw_mf_open_returns`, status `awaiting_return`, under the configured account.
No receipt, inspection, restocking, claim, refund or provider price/listing
write was performed. The source view therefore now contains the four records
needed by the page's default Open filter.

A separate read-only ECS task on worker215,
`f4bd8df93865411ca1c607609d25762a`, exited zero. CloudWatch confirms
`MF_ECS_VERIFIED {"returns": 4, "cp1252_decoder": "passed", "physical_status": "awaiting_return"}`.
It verified the deployed decoder and production source view without requesting
reports, calling carriers, or changing data.

Shipping calculation was finalized in source `9ff90744d3e4` to subtract shipping
promotions. Clean isolated worktrees excluded every unapproved FBA age edit.
Web273 was an intermediate deployment; the final net-shipping rollout receipt
is recorded below. The Docker production build and TypeScript passed.

Both CUA and the native computer-use helper failed to start with `os error 3`.
Authenticated browser/API verification is therefore unavailable, despite the
successful production data recovery, ECS worker verification and web builds.
Do not describe local checks as authenticated hosted-screen verification.

Final web rollout: revision274, source `9ff90744d3e4`, immutable image `sha256:5ea361fbf171489a22d19b2f46c38c1065594d1dd517ceca62cd30125c881717`. ECS stability wait passed; `aws-web-status.ps1` reports the sole PRIMARY/COMPLETED deployment, desired/running 1/1 and pending zero. The new ALB target passed health checks. Manual MF pin215 and independent sourcing210/receipt206/ZFI195 pins were verified. Authenticated screen verification remains blocked by the helper failure above.
