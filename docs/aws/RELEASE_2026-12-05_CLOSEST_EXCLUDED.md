# December 5, 2026: Closest Excluded new listings

Closest Excluded now hides profitability exclusions in Catalog and Flipmine and no longer offers Profitability in the exclusion-reason selector. Other reasons retain their existing qualification and ranking rules.

Flipmine uses the selected import (or newest import in Latest) and suppresses ASIN/eBay listing pairs evaluated in an earlier sourcing run, including reused evaluations and pairs with different opportunity IDs. History reads are restricted to current ASIN batches, paginate identity columns, and run before counts, ranking and limits. Catalog coverage-cycle deduplication is preserved. No schema migration, provider sync or operational data write is required.

Validation: actual opportunities GET regression suite, exclusion-filter tests, Flipmine outcome tests and TypeScript no-emit check passed. Tests cover prior-run pair suppression before counts/options/limits, profitability removal, existing review behavior and platform gates.

Deployment: use scripts/deploy-web.ps1 and scripts/aws-web-status.ps1, then verify the authenticated production sourcing screen. Unrelated Amazon sales COGS work is excluded from this release; the deployment build context is web/ only. Deployment receipt follows after AWS verification.

## Deployment receipt

Application commit `6e8c8b0ff1d1` was pushed to `origin/main` and deployed with `scripts/deploy-web.ps1 -AllowDirty`. Only the committed web build context was included; unrelated Python/COGS changes remain local.

- AWS account verified: `297464765814`, region `us-west-2`.
- ECS: `mbop-web-task:248`, service `mbop-web-service` in `mbop-cluster1`.
- Image digest: `sha256:a6480a9d2571de7627fcd49094cdffd53936a8e5eef5b55c8d3652449ce70d1e`.
- Deployment script completed; `aws-web-status.ps1` confirmed COMPLETED, desired/running 1, pending 0, and both build variables `6e8c8b0ff1d1`.
- Production Docker build compiled and passed TypeScript. Docker Desktop was started; a temporary Docker CLI/config bypassed a failing Windows credential helper. Temporary registry credentials were removed by the deployment wrapper.
- Authenticated browser showed build `6e8c8b0`. Catalog cycle 187 loaded 31 Closest Excluded rows versus 35 before deployment; the prior profitability rows disappeared and other reasons remained. No profitability filter option was present.
- Authenticated Flipmine Sheet8 (Completed) loaded one remaining Closest Excluded listing: Skylanders Trap Team, ASIN `B00JJ135G2`, excluded for required contents not corroborated. Its reason menu contained All, Match needs review (0), and Required contents not corroborated (1), with no Profitability option. No sync/import or operator mutation was triggered during verification. Prior-run suppression boundaries are covered by the mocked actual-GET regression, rather than a production history export.
