# Opportunities eBay listing links - December 13, 2026

Opportunities previously returned the candidate's stored `itemWebUrl` directly.
eBay can provide a `/p/` catalog-product URL there, which omits the individual
seller listing's description and details.

The Opportunities API now builds `https://www.ebay.com/itm/<item-id>` from the
candidate/opportunity item identity. Browse IDs retain their nonzero variation
as `?var=<variation-id>`. Bare item IDs can retain a matching stored listing
URL's variation. A saved `/itm/` URL supplies a fallback when item IDs are absent;
catalog-product IDs and unrelated/invalid URLs never supply a listing identity.
The image and title links share the returned URL across the workspace's modes.

Existing rows are corrected when read through the API. No database backfill,
migration, eBay API calls, sourcing decision changes or scheduler deployment
are needed.

Verification:

- Ten direct checks of the actual route helper passed, covering the supplied
  catalog/listing URL formats, ID precedence, URL-only fallback, variations,
  mismatched stored URLs, and invalid/non-eBay URLs.
- Existing actual Closest Excluded route and quota/deduplication checks passed.
- `npm.cmd run build` passed compilation, TypeScript and page generation.
- Authenticated browser verification is blocked: the computer-use helper failed
  to start with `The system cannot find the file specified. (os error 2)`.

## Deployment

Application commit `1d125c27cccd` is pushed to `origin/main`. The image was built
from a clean detached checkout; unrelated local Amazon profitability and VIP
Outlet work was excluded.

- Web task **258**, image
  `297464765814.dkr.ecr.us-west-2.amazonaws.com/mbop-web@sha256:4a49da0ee6e5d65e351ebc9cd4672674d8116fff2209e3f72564354825f1c55d`.
- Both build SHA environment values are `1d125c27cccd`. Cloud execution guardrails
  are retained by the documented deployment script.
- Load balancer readback confirmed the replacement target healthy and the old
  target draining. ECS reported desired/running 1/1 and pending 0 afterward.
- The temporary Docker credential file was confirmed removed.
- `aws ecs wait services-stable` succeeded. At **7:06 PM Pacific**, ECS reported
  one COMPLETED deployment, task 258, desired/running 1/1 and pending 0.
- Authenticated browser verification remains blocked by the missing helper;
  AWS health and local checks do not establish production UI behavior.

Rollback: web task 257/build `de5054001891`. Sourcing scheduler task 202 and
existing sourcing schedules were not changed.
