# Receipt review defaults and draft removal - December 17, 2026

Blank order-wide discount previously prevented landed-cost preview and purchase
save. Review now treats blank shipping, tax, packing/other charges and discount
as $0, as requested by the operator. The API normalizes blank/null/whitespace
charges before all preparation, preview, draft-save and purchase-save paths.
Explicit amounts and invalid values are retained for the existing cost RPC to
validate. The one-product grand-total-only mode retains unknown charge breakdowns.
Product amounts, quantities, dates, receipt totals, ASINs and sell prices keep
their existing required/optional semantics. Landed-cost math remains server-owned.

The receipt review footer now provides **Delete draft** with confirmation. This
can remove a draft with incomplete fields. The authenticated DELETE endpoint uses
a single conditional database deletion scoped to the exact UUID, null purchase
ID and uploaded/review/failed status. PostgreSQL's row-lock predicate recheck
protects a concurrent save/claim. Saved purchases, purchase items and active
extraction cannot be deleted through this endpoint. No real operator draft was
deleted during implementation or verification.

Private immutable original receipt objects are retained: their content-hash
paths can be shared with a concurrent reupload. No storage deletion or automatic
retention process is introduced. No schema migration or scheduler change is
required. The operator workflow is documented in
[Non-eBay receipt intake](../NON_EBAY_PURCHASE_INTAKE.md).

## Validation

- Actual receipt preparation checks pass for blank/explicit/invalid charges,
  missing required fields, grand-total-only unknowns, fee recovery/idempotence,
  exact-ASIN matching and platform/manual-price protection.
- Actual DELETE route checks pass for auth, invalid UUIDs, incomplete drafts,
  saved/extracting states, purchase-linked records, concurrent saves and DB errors.
- Focused ESLint and `npm.cmd run build` passed, including TypeScript and page
  generation. AWS deployment and authenticated UI checks follow below.

Unrelated Amazon profitability, MF COGS and VIP Outlet work is excluded from this
release. Production UI verification uses the authenticated AWS-hosted browser.

## Deployment

Application commit `2af722fb2557` is pushed to `origin/main`. The AWS SSO session
was refreshed by the operator and account `297464765814` was verified. A clean
detached checkout under `tmp/receipt-drafts-release-20261217` supplied the image.

- Web task **259**, build `2af722fb2557`, digest
  `sha256:2c982414c3e0b70e56fdeb7bbb95048b5bfb54b3f9b7a3d5fc715210b9ab8486`.
- `aws-web-status.ps1` confirmed the new task/image and both build SHA variables.
  `aws ecs wait services-stable` succeeded: at **6:16 PM Pacific**, the only
  deployment was COMPLETED, task 259, desired/running 1/1 and pending 0.
- Both temporary Docker build/deploy config files were confirmed removed.
- Authenticated production UI verification passed through the existing Chrome
  window: the build marker reads `2af722fb2557`. Opening the existing `image.png`
  draft displayed shipping/other charges/discount as zero, retained tax $5.22,
  merchandise $72, quantity four and receipt total $77.22. The purchase date
  remains blank and the **Delete draft** control is enabled at the lower left.
  No date, ASIN, sell price or stored draft was changed; no live deletion/save
  was performed. The confirmed receipt PDF remains a separate saved record.
- Rollback is web task 258/build `1d125c27cccd`. Scheduler images, receipt-worker
  pins and saved schedules are preserved by this web-only deployment.
