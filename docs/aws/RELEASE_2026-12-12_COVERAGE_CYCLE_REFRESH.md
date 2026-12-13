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

### Production receipt

- Application commit `35e1c78ed876` is pushed to `origin/main`.
- Deployed to `mbop-web-task:256` with digest
  `sha256:5b2523ccaece6d5c6eb3206c1472141e9ea22d18f2084c7a89cdc137ae88351c`.
- AWS status confirmed the deployed build. ECS reported `COMPLETED` and steady
  state at December 12, 2026, 9:27 PM Pacific: desired 1, running 1, pending 0.
- The Docker production build passed compilation, TypeScript and page generation.
- Authenticated production browser verification remains outstanding. Both the
  computer-use skill helper and CUA entry point failed to start with
  `The system cannot find the file specified. (os error 2)`. No production UI
  behavior is claimed from the local tests or ECS checks.
- To verify in the production browser, hard-reload Sourcing and open Coverage
  Cycle. Confirm the seven capacity columns, then click Refresh and confirm the
  table and cycle content stay mounted. Observe across background updates too.
- Used `-AllowDirty -NoWait` because unrelated local work is outside the web
  Docker context; waited for ECS stability separately. Temporary Docker login
  credentials were confirmed removed. Scheduler targets were not changed.

Rollback target: `mbop-web-task:255`, build `47f5a38fd0ae`.
