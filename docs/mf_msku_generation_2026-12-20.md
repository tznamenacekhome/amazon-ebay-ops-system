# MF MSKU generation — December 20, 2026

Included in the December 24 combined release. See the
[combined release receipt](aws/RELEASE_2026-12-24_REMAINING_WORKFLOWS.md) for
actual migration, deployment and verification status. The original local
implementation checkpoint was web266 / source `a33d7d23ddd3`.

## Resolution order

Both the selected-export preview and saved listing CSV use the same server
resolver and collision validation. Identity remains scoped to the configured
Amazon marketplace, ASIN, fulfillment method and normalized condition.

1. Reuse an existing matching MF SKU using the existing rules, including
   recorded MF preferences and condition aliases. Legacy long and unprefixed MF
   SKUs retain their original values. Ambiguous MF mappings still require review.
2. When exactly one matching FBA SKU exists, prefix its full value with `MF-`.
   No sale is required for this branch. The existing 40-character limit remains.
3. With multiple matching FBA SKUs, use the one with the unique latest recorded
   sale. A sale is an Amazon order item with positive shipped quantity, order
   status Shipped/PartiallyShipped, FBA fulfillment, the same marketplace and
   ASIN, and a valid order purchase timestamp. Listings are filtered to the
   requested condition before comparing sales. Only MBOP's imported sales
   history is consulted; there is no live Amazon API call.
4. If there is no matching FBA SKU, no sale, a tie at the newest timestamp,
   incomplete/unavailable sale evidence, or an unknown item condition spanning
   multiple listing conditions, use the numeric fallback.

The fallback retains the existing ASIN/normalized-condition input, 96-bit
numeric hashing loop and constants. Its final numeric value is reduced modulo
10,000,000,000 before prefixing `MF-`, yielding one to ten digits (at most 13
characters overall). For example, B07FYN3JDL/New yields `MF-7855415050`.
The cap applies only to this numeric branch; existing MF and FBA-derived values
are not shortened. Repeated identical inputs produce the same fallback.

The numeric helper is now shared with the accompanying
[FBA export identifier creation](fba_msku_generation_2026-12-20.md). Only the
prefix differs for an FBA numeric identifier; the MF numeric results are unchanged.

An explicit FBA preference remains authoritative for the separate FBA listing
workflow. Automatic MF derivation now follows the requested last-sale rule
instead of a saved FBA preference, and does not fail because an old FBA preference
is stale. The prior explicit choice for B07XFNRHZX is unchanged in the database.

## Safety and reads

Sales lookups run only for ambiguous FBA identities that lack an existing MF
mapping for that condition. Each lookup filters the indexed exact SKU/ASIN,
joins the parent order, orders the parent results by purchase date and returns
one row. At most four reads run concurrently. Regular preparation reads and FBA
listing selection do not load this extra sale history.

Before an MF preview or new export is returned/saved, the proposed exact SKUs
are checked against the selected items, Amazon SKU observations and configured
MF offers across the marketplace, including other ASINs outside this selection.
Known ASIN, method or condition conflicts stop the export. An identified MF
offer can fill unknown catalog fields under the existing MF reuse rules; it
cannot override an explicit FBA method or conflicting known condition. Availability lookup
failures also stop it; a sales lookup failure alone selects the numeric branch.
A shortened hash is not a mathematical uniqueness guarantee. This change
detects collisions with known listings and selected items; it does not create a
new global reservation ledger or automatically rename an existing listing.

Existing saved exports return their frozen CSV without new lookup, generation,
validation or stock movement. No schema/migration, provider sync, quota change,
scheduler change, Amazon write, purchase correction or listing completion is
included.

## Verification

Six targeted Node suites passed: `mfSkuGeneration`, `amazonSkuIdentity`,
`listingBatchApi`, `inventoryLabExport`, `listingBatchForm`, and `listingBatch`.
Coverage includes all four branches, old long MF reuse, condition aliases,
wrong-condition isolation, ties (including equivalent timezone offsets), missing
dates, structured query errors and rejected network reads, conflicting known
listings outside the selected ASINs, collision-read failures, persisted CSV and
allocation identities, and immutable re-export without further reads/writes.

A bounded read-only invocation of the actual shared resolver against production
data returned `MF-1071454126` for B07XFNRHZX: SKU 1071454126 has a shipped sale
at 2026-09-26T23:40:21Z; SKU 1071453885 has no qualifying recorded sale. Exact
known-listing collision checks passed. This was a local data-owner invocation,
not an authenticated request to the AWS-hosted app. No export was persisted.

Focused ESLint passed for all three changed server modules. Final TypeScript
(`tsc --noEmit`) and the production Next.js build passed. These are local
compile/functional checks; hosted application verification remains pending
deployment. No production data was written by this generation change.

## Release verification

After committing/pushing the code, deploy with the documented AWS workflow:

```powershell
.\scripts\deploy-web.ps1
.\scripts\aws-web-status.ps1
```

Verify the resulting stable task/build identity, then the authenticated List on
Amazon screen at `https://mbop.midnightblueenterprises.com/fba`. No scheduler
deployment or database migration is needed. Local build and data probes are
not proof of hosted application behavior.
