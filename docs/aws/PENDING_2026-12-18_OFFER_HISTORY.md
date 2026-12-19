# Pending: nonblocking Best Offer history

Release authorized December 18, 2026; the earlier deployment/schema hold is lifted.
See `RELEASE_2026-12-18_COMBINED_WORKFLOWS.md`. This feature does not alter quota
limits/reserves, credentials or marketplace offers.

An unavailable buyer-history refresh adds an advisory warning while preserving
the scorer's decision and the web's actionable Best Offer rows. Known listing
amount limits still enforce their existing floor, including USD/variation checks.
Independent purchasing checks, reviewed matches, holds, watches and optimistic
concurrency guards remain in force.

Complete BestOfferList responses retain a positive listing ID independently of
amount/outcome. `vw_sourcing_prior_offer_presence` combines this with existing
decline/unresolved IDs. The Buy List and review dialog mark known listings
**Offer previously made**. Local detection consumes no eBay quota. New offers
made directly on eBay remain undiscovered until a successful sync; this is not a
quota-free live feed. No badge asserts absence of an offer. Listing-level proof
is not a variation-specific amount or a decline.

Schema: `supabase/migrations/20261219035014_mbop_offer_presence_nonblocking_history.sql`.
Created using the installed CLI; it remains unapplied. It adds a server-only ID
table, invoker view, cache trigger and fenced finish wrapper, with no broad
backfill. The old finish RPC remains compatible. Invalid IDs, lost/expired
leases or partial provider responses cannot leave falsely successful refreshes.

Local validation:

```powershell
$env:PYTHONPATH='integrations;tests'
.\.venv\Scripts\python.exe -m unittest test_ebay_buying_offers test_ebay_modern_routing test_sourcing_phase3_refresh test_flipmine_import
.\.venv\Scripts\python.exe tests/test_offer_presence_postgres.py
cd web
node app/api/sourcing/offerHistory.test.mjs
node app/api/sourcing/declinedOffers.test.mjs
npx.cmd eslint app/api/sourcing/offerHistory.ts app/api/sourcing/opportunities/route.ts app/sourcing/types.ts
npm.cmd run build
```

66 Python checks, seven isolated PostgreSQL transaction checks, both focused Node
suites, focused ESLint and the local Next.js build passed. PostgreSQL runs in a
disposable postgres:17 container. The restricted build could not fetch configured
Google Fonts; the local build with network access succeeded. These checks do not
establish authenticated production behavior.

For the combined release, reconcile the entire shared migration ledger, verify
project `froeucjkcepuhgwisped`, commit the intended migrations and use the linked
push workflow. Deploy the matching scheduler image from `Dockerfile.scheduler`
and web image through `scripts/deploy-web.ps1`; confirm stable task status with
`scripts/aws-web-status.ps1`. Verify stale-history Best Offers stay visible,
prior-offer badges appear, and known amount floors and holds remain enforced.
Revisit old history-only deferrals through guarded scoring; do not bulk-promote
rejected rows or overwrite operator decisions. Flipmine reuses its guarded refresh
owner for legacy history deferrals before binding their provenance.
