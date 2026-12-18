# Saved non-eBay order corrections and ASIN titles - December 17, 2026

Saved/processed non-eBay orders previously provided only a Receiving link.
**Edit order** now opens a date/notes editor from either the saved-receipt row or
recorded-order row. It updates the existing `purchases` header, including after
Received/Listed processing. The API accepts only date and notes and rejects
eBay orders, invalid calendar dates and stale original date/notes. A conditional
single-row update rechecks source supplier/date/notes after the row lock. Stock,
item costs, workflow states and immutable receipt snapshots are not rewritten.
The editor permits explicit dismissal during loading, validation errors and saves.

Receipt preview did not rerun ASIN metadata resolution after the operator typed
an ASIN, and save could persist the blank Amazon title. Normal preview/draft/save
now hydrate explicit ASINs, with final save refreshing the exact title. Known
ASINs beyond line 30 are included; only fuzzy discovery remains bounded to 30.
Per-request deduplication avoids repeating metadata reads for the same ASIN.

The shared metadata resolver now also reads exact-ASIN US Catalog Items title
snapshots and existing MF title records. Reviewed title corrections retain first
priority. Missing source titles stay unresolved with a message; no new live
provider requests, fuzzy replacement of a typed ASIN or supplier-title changes
are introduced. Manual sell prices are preserved. Ordinary Purchase Details
clears stale title input when the ASIN changes, and its API fills a blank supplied
title from metadata. The receipt save transaction already preserves title fields
in each exact-cent allocation, so Receiving reads the persisted Amazon title.

## Verification

- Actual order GET/PATCH tests cover ordered/received/listed records, date-only
  validation, auth/eBay boundaries, null originals, isolated writes and a racing
  operator correction.
- Actual receipt POST tests prove manual-ASIN titles reach preview, draft storage
  and the final purchase RPC while preserving supplier title, sell price, quantity
  and purchase amounts.
- Receipt preparation regressions cover cached official titles, 40 repeated
  explicit-ASIN lines with one lookup, invalid/blank ASIN preservation, prior
  charge defaults, platform ambiguity, fee recovery and manual prices.
- Existing draft-delete protections passed.
- Focused ESLint, the web build and a subsequent full TypeScript check passed.

No migration or scheduler change is required. Unrelated Amazon profitability,
MF COGS and VIP Outlet work must remain outside this web release.
Deployment and authenticated production verification will be recorded below.

## Deployment and production verification

Application commit `da58858c89f9` is pushed to `origin/main`. Images were built
from the clean detached receipt release checkout. Web task **260** uses digest
`sha256:b30f4d736f55e0e5ad790fdf7636f757e3085913a029c2a144ed4d92a5b5a4c2`;
both deployed build SHA values match the application commit. The documented
`deploy-web.ps1` and `aws-web-status.ps1` workflow was used.

Authenticated Chrome verification loaded build `da58858c89f9` in a separate
tab. The already-saved VIP77116 receipt and recorded order both expose **Edit
order**. Its editor loaded the canonical existing date `2027-12-12`, empty notes,
and an enabled Save order control; Close without saving returned to the order
list with the existing date intact. Items had already reached Received before
the release, and their persisted title is `Wreckfest` for `B07D57FB1C`.

Automatic approval review rejected an attempted unchanged-value live Save order
probe because it would write to a real saved purchase. The action was not
executed or retried through another path. Production verification is read-only;
write/concurrency and explicit-ASIN persistence paths passed isolated route tests.
No real purchase date, note, cost, quantity, status, ASIN or title was changed by
verification. No unsaved receipt drafts remained for a live ASIN-entry test;
that flow was verified by actual-handler tests against isolated fixtures.

`aws ecs wait services-stable` succeeded. At **6:34 PM Pacific**, ECS reported a
single COMPLETED deployment on task 260, desired/running 1/1 and pending 0.
The temporary ECR credential file was confirmed removed.
Rollback: web task 259/build `2af722fb2557`. Scheduler tasks and schedules remain
unchanged. The operator can now enter the correct date and save it explicitly.
