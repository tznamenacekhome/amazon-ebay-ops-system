# FBA MSKU creation — December 20, 2026

Included alongside MF generation in the December 24 combined release. See the
[combined release receipt](aws/RELEASE_2026-12-24_REMAINING_WORKFLOWS.md) for
actual migration, deployment and verification status. The original local
implementation checkpoint was web266 / source `a33d7d23ddd3`.

## Export behavior

New FBA export previews and saved listing-batch CSVs now receive an MSKU for
every selected source:

- Reuse the existing FBA listing identity for the configured marketplace, ASIN
  and condition, including a valid explicit FBA preference. Existing numeric,
  long or legacy-prefixed values are kept unchanged; fulfillment comes from
  backend observations, not the SKU's spelling.
- If no matching FBA identity exists, generate `FBA-` plus one to ten digits.
  The new numeric helper is shared with MF: identical ASIN/normalized-condition
  input and hashing loop, reduced modulo 10,000,000,000. Only the prefix differs.
  For example, B07FYN3JDL/New with no FBA mapping generates `FBA-7855415050`.
  The maximum generated FBA length is 14 characters, including the four-character
  `FBA-` prefix. Condition aliases such as 11/New/new_new give the same result.
- If matching FBA identities exist but cannot be uniquely resolved, fail for
  review rather than creating another identity. The MF-specific last-sale
  tie-break does not change FBA listing selection.
- Return Recovery's original, backend-identified FBA SKU is preserved through
  preparation and export, even if it is absent from current catalog lookup.
  The selected identity still passes method/ASIN/condition collision validation.

MF listings cannot supply an FBA SKU. Regular preparation loads do not create
or assign new identifiers. Generation occurs only for selected export requests;
the saved CSV and allocation snapshots freeze the same SKU. Existing saved
exports remain byte-for-byte unchanged, including old exports with blank MSKUs.
Start a new selection to generate identifiers instead of downloading an old
saved CSV. Drafts without an export receive the new behavior when exported.

This creates an identifier in MBOP's export, not an Amazon listing observation.
InventoryLab import/listing and later Amazon synchronization remain separate
steps. There is no Amazon API write, automatic shipment submission, stock
movement or purchase change in this feature.

## Collision checks and implementation

`amazonSkuIdentity.ts` now owns shared numeric generation, the FBA-specific
reuse/create resolver, and method-scoped export validation. Validation checks
selected sources plus exact proposed SKUs across marketplace listing records
and configured MF offers, including other ASINs outside the selection. Current
explicit FBA listing observations own fulfillment over older MF observations
for the same SKU/ASIN. Unknown/conflicting mappings remain unresolved. Known
ASIN, method or condition conflicts, or unavailable collision reads, block the
new export before persistence. This uses the existing known-listing collision
checks, not a new global allocation/reservation ledger.

`/api/fba-shipments` selected-export previews resolve/validate FBA identities.
`/api/amazon-listing-batches` fills missing FBA detail SKUs and validates the
selected allocation list before producing the CSV and calling the existing
batch-save RPC. Frozen re-export bypasses generation and validation as before.
No schema migration or scheduler deployment is needed.

## Verification

Seven targeted Node suites cover FBA generation, MF generation, SKU identity,
listing API, InventoryLab export formatting, listing form and batch helpers.
Coverage includes stable FBA- identifiers and condition aliases; reuse of old
numeric/long/preferred/source identities; ambiguity rejection; MF/FBA isolation;
known cross-ASIN/method/condition collisions; database read failures; original
Return Recovery identity; persisted CSV and snapshot values; and immutable
re-export, including existing blank-MSKU CSVs.

A bounded read-only invocation of the actual shared data owner against
production confirmed that B07XFNRHZX continues to reuse preferred FBA MSKU
1071454126, and its known-listing collision check passes. The no-mapping
example above was a local fixture, not a claim that this real ASIN has no live
mapping. No export or production row was written. These are local functional
and data checks, not an authenticated request to the AWS-hosted screen.

All seven suites passed. Focused ESLint passed for the three changed server
modules, `tsc --noEmit` passed, and the production Next.js build passed. These
are local compile/functional checks; hosted verification remains pending the
combined generation release. No production data was written.

## Release verification

After committing/pushing the combined generation changes:

```powershell
.\scripts\deploy-web.ps1
.\scripts\aws-web-status.ps1
```

Confirm the stable web task/build, then verify the authenticated List on
Amazon workflow at `https://mbop.midnightblueenterprises.com/fba`. Local build
success is not proof of hosted behavior.
