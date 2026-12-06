# December 5, 2026: Closest Excluded new listings

Closest Excluded now hides profitability exclusions in Catalog and Flipmine and no longer offers Profitability in the exclusion-reason selector. Other reasons retain their existing qualification and ranking rules.

Flipmine uses the selected import (or newest import in Latest) and suppresses ASIN/eBay listing pairs evaluated in an earlier sourcing run, including reused evaluations and pairs with different opportunity IDs. History reads are restricted to current ASIN batches, paginate identity columns, and run before counts, ranking and limits. Catalog coverage-cycle deduplication is preserved. No schema migration, provider sync or operational data write is required.

Validation: actual opportunities GET regression suite, exclusion-filter tests, Flipmine outcome tests and TypeScript no-emit check passed. Tests cover prior-run pair suppression before counts/options/limits, profitability removal, existing review behavior and platform gates.

Deployment: use scripts/deploy-web.ps1 and scripts/aws-web-status.ps1, then verify the authenticated production sourcing screen. Unrelated Amazon sales COGS work is excluded from this release; the deployment build context is web/ only. Deployment receipt follows after AWS verification.
