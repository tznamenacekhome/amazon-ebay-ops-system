# December 7, 2026: Carry condition dismissals across eBay relistings

The Sim City 3000 listing 801012968571 is from god.tier.loot with the same exact title and ASIN as four previously dismissed listings. The seller relisted under new item IDs, bypassing the existing item-ID/pair suppression. Earlier saved dismissals include incomplete_product and packaging_damage.

Sourcing now carries those two explicit dismissal reasons across new parent listing IDs when ASIN, normalized seller username and exact title match. Normalization changes case/whitespace only, preserving edition/system/condition wording. Other sellers, different ASINs, changed titles and ambiguous variation selections remain eligible under existing rules. The physical listing ID is also suppressed across duplicate ASIN proposals after either condition dismissal. Identity confirmations do not undo physical condition exclusions. Purchased/dismissed history stays visible and stored lifecycle records are unchanged.

This shared backend filter runs before qualification, counts, reason options and display limits, covering Buy List, Closest Excluded, Catalog and Flipmine presentation. Reads batch current ASINs, filter to the two dismissal reasons, paginate narrow action/candidate columns, and fail visibly on lookup errors. No schema migration, provider search, data cleanup or scheduler rollout is needed.

Validation: existing actionedListings tests, new conditionRelistings tests, actual Closest Excluded GET regression (including counts/options/limits), and TypeScript no-emit check passed. A bounded read-only check against production using the actual filter suppressed 801012968571 and retained an unrelated seller. This is database-backed filter validation, not authenticated browser verification.

Deployment receipt follows after web rollout.

## Deployment receipt

- Changes ba3c0d8 and regression-fixture follow-up 9fb06d08a87d are pushed to origin/main. The clean checkout tmp/condition-relisting-release supplied the web-only build context; unrelated Amazon COGS work was excluded.
- AWS account 297464765814, ECS mbop-cluster1 / mbop-web-service, task mbop-web-task:250.
- Image digest: sha256:9aeef2d7dafedecc8fbe5e3488567607e9c6684a99ed0f33fd5816f252649214.
- deploy-web.ps1 completed and aws-web-status.ps1 confirmed COMPLETED, desired/running 1, pending 0, with both build variables 9fb06d08a87d.
- Authenticated production browser shows build 9fb06d0. Final ASIN search verification follows below. Temporary Docker registry credentials were removed after deployment.
- Authenticated production Buy List, All Open / Open / All Sources / All Inventory, searched ASIN B00000G16I and finished with No sourcing rows found for this view (zero actionable rows), build 9fb06d0. The reported god.tier.loot relisting no longer appears. The targeted production-data filter check separately confirms an unrelated seller is retained. Existing and new API regressions verify the shared filter also applies before Closest Excluded counts/options/limits.
