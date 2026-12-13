# Coverage Cycle refresh and eBay capacity table, December 12, 2026

## Changes

Sourcing checks its shared cache revision every 30 seconds while visible and on
window focus. A revision change reloads Coverage Cycle. Previously each reload
replaced the whole panel with a loading placeholder. Loaded content now stays
mounted while refreshed data is fetched and is updated in place on success.
The Refresh button indicates activity and is disabled during the request.
A refresh failure retains the last successful data and shows an inline warning;
the full loading/error panel is used only before any summary has loaded.

The shared eBay API capacity table used by Coverage Cycle and System Health now
shows Resource, Used for, Limit, Used since last reset, Remaining, Protected, and
Next reset (Pacific). Resource descriptions explain each allowance. Used and
remaining retain the backend ledger values, including request reservations.
Protected shows the total reserve plus its operations/discovery breakdown and
is already included in remaining capacity. Counts reflect the last recorded
quota window; displaying this table does not fetch fresh evidence from eBay.
Provider observation, status and per-operation availability columns were removed.
The expandable daily job usage remains available.

No database migrations, quota policy changes or scheduler changes are required.

## Validation

- `node app/sourcing/coverageCycleRefresh.test.mjs` passed: first load, retained
  content during revision refresh, refreshed data, error retention and recovery.
- `npm.cmd run build` passed compilation, TypeScript and page generation after
  both changes. Local validation does not establish production behavior.

## Deployment

Deploy with `scripts/deploy-web.ps1`, confirm steady state and build with
`scripts/aws-web-status.ps1`, then verify authenticated production Coverage Cycle.
The production receipt will be appended after rollout.
