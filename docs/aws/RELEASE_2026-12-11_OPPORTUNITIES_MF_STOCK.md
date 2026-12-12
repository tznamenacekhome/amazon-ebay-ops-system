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
page.

### Production receipt

- Application commit: `47f5a38fd0ae`, pushed to `origin/main`.
- ECS task: `mbop-web-task:255`; status script confirmed `COMPLETED`, desired 1,
  running 1, pending 0.
- Image digest: `sha256:b7e6bf31c5719de10d87861bceaba596f5a962c7f3f5a0e874255133a22dbe57`.
- The authenticated Chrome production page displayed build `47f5a38fd0ae` after
  a hard reload. Buy List loaded six opportunities and stock enrichment without
  an error. Closest Excluded loaded cycle 203 with zero opportunities.
- Visible Buy List ASINs had no stock; positive mixed FBA/MF quantities were
  verified by the regression fixture, not a positive-stock production example.
- Deployment used `-AllowDirty -NoWait` because unrelated Python, documentation,
  export and migration work remained outside the `web` Docker build context.
  ECS stability was checked separately afterward. Those changes were not committed.
- Docker Desktop was started for the build. A failing Windows Docker credential
  helper required a temporary registry login configuration; its credential file
  was confirmed removed after deployment.

Rollback target: previous stable `mbop-web-task:254`, application build
`202d51c20ff4`. Scheduler tasks and schedules were not changed.
