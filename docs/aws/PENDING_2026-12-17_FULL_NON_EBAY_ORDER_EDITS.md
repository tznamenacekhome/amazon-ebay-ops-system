# Pending full non-eBay order editor

Release authorized December 18, 2026. The earlier deployment hold is lifted.
See `RELEASE_2026-12-18_COMBINED_WORKFLOWS.md` for the combined release record.

The current production release supports purchase date and notes. This pending
change enables all supplier/order, charge, product, matching and resale inputs
in the existing Edit order dialog, including saved and processed purchases.
New product lines and increased quantities start Ordered. Existing item IDs,
physical verification and workflow history remain attached to existing units.
The backend checks quantities already committed to package manifests, FBA/MF
listing allocations, merchant inventory lots and purchase-item COGS references.
Removing an uncommitted line cancels and excludes its row rather than deleting
history. A financial edit requiring a cent split is rejected if the preserved
source ID cannot retain enough units for its existing commitments.

One transactional RPC saves the order, item metadata, exact-cent unit allocations
and an append-only audit event. Whole-order version guards reject concurrent
changes, including changes by Receiving. Retried request IDs return the original
result. Retry identity uses the submitted inputs before ASIN title enrichment.
Metadata-only corrections preserve all stored unit costs, including legacy
unknown costs. Only genuine financial edits require complete reconciled totals.
Original intake review/extraction records remain unchanged; saved receipt labels
use the current canonical order supplier/reference. Published FBA/MF/COGS
snapshots remain historical; saves return a review message for processed items.

Pending migration:
`supabase/migrations/20261218024223_mbop_saved_order_full_edit.sql`.
It adds invoker RPCs and the service-role-only `purchase_order_edit_events` table,
and extends the existing Ordered Receiving view to corrected older non-eBay
orders. The original intake cost/save RPCs are unchanged. Audit records have no
operational-row FK so history is retained independently; the service role has
SELECT/INSERT privileges only on this table. UI access remains through API routes.

Validation commands:

```powershell
.\.venv\Scripts\python.exe tests/test_saved_non_ebay_order_transactions.py
cd web
node app/api/purchases/orderEditing.test.mjs
node app/api/purchase-intake/receiptPreparation.test.mjs
node app/api/purchase-intake/receiptAsinPersistence.test.mjs
node app/api/purchase-intake/receiptDeletion.test.mjs
npx.cmd eslint app/purchases/NonEbayOrderEditor.tsx app/purchases/NonEbayPurchases.tsx app/purchases/receiptTypes.ts "app/api/purchases/orders/[id]/route.ts" app/api/purchase-intake/route.ts
npm.cmd run build
```

The transaction tests use a disposable postgres:17 Docker container without a
published port or production connection. Local build/lint/tests do not establish
production behavior. No production data correction has been attempted.

Local validation completed: 28 PostgreSQL transaction tests, all four focused
Node API/preparation suites, focused ESLint and `npm run build` passed. Coverage
includes full processed-order edits, exact cents, metadata-only cost preservation,
new Ordered units, soft cancellation, package/listing/COGS quantity bounds,
rollback, stale and concurrent edits, idempotence across title lookup changes,
legacy unknown totals, total-only allocations and database-role access denial.

After deployment is authorized, reconcile the complete shared migration history
with `supabase migration list --linked`, verify project `froeucjkcepuhgwisped`,
commit the exact migration and apply it using the documented linked migration
workflow. Do not include unrelated operator workspace changes. Then deploy the
matching web image via `scripts/deploy-web.ps1`, confirm stable task status using
`scripts/aws-web-status.ps1`, and verify the authenticated production editor.
Do not overwrite published snapshots or guess the operator's intended date.
