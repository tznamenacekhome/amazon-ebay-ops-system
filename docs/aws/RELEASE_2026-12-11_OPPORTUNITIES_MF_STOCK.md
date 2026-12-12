# Opportunities MF stock, December 11, 2026

## Behavior

Opportunities now adds current MF Amazon-listed quantities to the existing FBA
inventory total by ASIN. The displayed stock count, Only/Exclude In Stock
filters, and inventory baseline use the combined quantity. Price selection
continues independently of stock aggregation.

MF quantities come from `vw_mf_inventory_listings`, scoped to configured accounts
in the configured Amazon marketplace and `listing_state = in_stock`. The view
excludes inactive offers and observations absent from the latest successful
offer sync. Multiple MF SKUs are summed, including MF-only ASINs without a
legacy `amazon_skus` row. Reads are restricted to requested ASINs and paginated.
MF physical lot balances are not substituted for Amazon-listed quantities.

FBA retains its existing total-quantity semantics, including inbound, reserved
and unfulfillable quantities where included in the snapshot total. This is an
inventory exposure count rather than a sellable-only count. Pipeline quantities
remain separate. No migration, Amazon write, or scheduler deployment is needed.

## Validation

- `node app/sourcing/opportunityInventory.test.mjs` from `web` passed: combined
  stock, multiple MF SKUs without double-counting price listings, MF-only ASINs,
  FBA-only ASINs, missing quantities, missing configured accounts, and query errors.
- `npm.cmd run build` from `web` passed compilation, TypeScript and page generation.

## Deployment

Use `scripts/deploy-web.ps1`, confirm the deployed SHA and steady service with
`scripts/aws-web-status.ps1`, then verify the authenticated production Sourcing
page. Deployment receipt and browser observations are recorded after rollout.
