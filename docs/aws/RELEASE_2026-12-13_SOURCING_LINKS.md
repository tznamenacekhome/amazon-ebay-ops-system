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

Deployment receipt will be recorded after AWS service stabilization.
Unrelated local Amazon profitability and VIP Outlet work is excluded.
