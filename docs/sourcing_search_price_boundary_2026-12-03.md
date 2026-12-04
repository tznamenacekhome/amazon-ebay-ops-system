# Browse search price boundary - December 3, 2026

Implemented at the operator's request. Deployment state is recorded in the
separate release receipt. The live mixed-auction/BIN gate passed December 3 at
8:12 p.m. Pacific. `MBOP_EBAY_SEARCH_PRICE_BOUNDARY` now defaults to **true**;
setting it to false provides an explicit rollback switch.
The earlier [quota investigation](sourcing_quota_efficiency_investigation_2026-12-03.md)
remains the read-only audit receipt. This patch implements only its subsequently
requested price-filter optimization, not the other proposed changes.

## Behavior

Both ordinary and durable catalog discovery supply an ASIN-specific upper price
to the existing Browse search call. The request adds
`price:[..UPPER],priceCurrency:USD`, retaining the existing query, category, New
condition, country filters, destination context, buying formats, sort and limit.
No additional search branch, provider call or source import is introduced.
The filter is added unless the release switch is explicitly disabled.

The upper bound uses the same Amazon/Keepa reference, conservative fees, minimum
profit and ROI calculation as existing preliminary screening. Because a single
request includes fixed-price, auctions and Best Offer listings, the bound is
deliberately broad: landed-cost cap divided by the configured minimum offer
fraction. With a $20 cap and 60% floor, the inclusive ceiling is $33.34, rounded
upward to preserve boundary offers. The fixed-price and current-bid checks still
run locally at the original cap; Best Offer shipping remains payable in full.
Unknown/nonpositive caps or invalid offer fractions omit the price boundary.
No shipping estimate is assumed to be zero for final purchase evaluation.

Completed search-query checkpoints are preserved. Existing saved listing work is
not discarded, reimported, or automatically replayed. The deliveryCountry 400
compatibility retry retains the new price/currency filters.

## Verification and release limitation

43 tests passed:

```powershell
$env:CLOUD_DEPLOYMENT='false'
$env:MBOP_EBAY_QUOTA_GUARD='false'
$env:PYTHONPATH='integrations;tests'
.venv\Scripts\python.exe -m unittest test_ebay_sourcing_search test_catalog_listing_recovery test_daily_catalog_sourcing_retry -q
```

New coverage verifies conservative fee/Keepa pricing, Best Offer headroom,
outward cent rounding, invalid/unknown inputs, request filters and destination,
one normal search request, delivery-filter compatibility, and per-seed derivation
in durable discovery. Returned low-bid/high-Buy-It-Now auction rows are preserved;
that mocked-response test does **not** prove eBay's server-side filtering behavior.

Official docs establish inclusive upper price ranges and mandatory priceCurrency:
[Buy API field filters](https://developer.ebay.com/api-docs/buy/static/ref-buy-browse-filters.html).
They distinguish currentBidPrice from Buy It Now price:
[Checkout/Bid guide](https://developer.ebay.com/develop/guides/buy/checkout-bid-guide).
The field-filter documentation reviewed does not explicitly resolve which auction
price is used for mixed-format price filtering. The operator explicitly approved
up to four accounted verification calls from the protected reserve. All four
were recorded as `essential:release_verification_price_boundary.py`, without
changing quota allocations. A Madden NFL 16 PS4 listing (137971160952) with a
$12 current bid and $25 BIN remained visible at an $18.50 ceiling; 15 over-cap
fixed-price controls disappeared. This is one live hybrid-listing control, not a
claim of exhaustive auction coverage.

The comparison also confirmed existing warning12002 for `itemLocationCountry:{US}`.
The request builder now uses the documented scalar `itemLocationCountry:US`.
The fourth verification call retained the same hybrid listing, returned two
matching US results and **no warnings**. Multiple configured item-location
countries remain enforced by normal local checks; the API supports only one
country value and receives no invalid set expression. Sanitized receipt:
[auction gate](ebay_evidence_release_2026-12-03_auction_gate.json).

## Where the catalog's December 3 calls went

| Request | Calls | Inputs | Evidence obtained |
|---|---:|---|---|
| Browse GET `/buy/browse/v1/item_summary/search` | 1,906 | Title/platform query, category 139973, New/country/buying filters, destination ZIP, result limit, price sort | Up to 200 listing summaries per request: IDs, titles, asking/current-bid data, buying options, basic seller/condition/location, available shipping estimates |
| Trading POST `/ws/api.dll`, GetItem | 2,675 | Legacy listing ID, ReturnAll, item-specific/output selectors, existing user authorization | Description, Game Name/platform/edition/UPC specifics, condition disclosures, contents, seller, price, quantity/status, variation and shipping configuration |
| Trading POST `/ws/api.dll`, GetItemShipping | 1,812 | Listing ID, destination country/ZIP, quantity | Destination-specific calculated shipping services, costs/currency and applicability needed for landed cost and profitability |
| Browse GET `/buy/browse/v1/item/{item_id}` | 2,843 | REST item ID, destination context, shipping quantity | Full listing evidence and shipping/availability where Trading capacity or returned fields are insufficient |
| Total | **9,236** | | |

GetItem and GetItemShipping share Trading's application allowance. Search and
individual Browse detail requests share the standard Browse allowance. An
ordinary listing may cost one GetItem plus one calculated-shipping request; a
fallback may add a Browse detail request. That multiplies by listing count, not
just ASIN count. Preliminary exclusions and fresh evidence reuse avoid requests.

Amazon/Keepa price intelligence, fees, demand, inventory position and saved manual
decisions are read from existing MBOP context here; they do not consume eBay
Browse/Trading calls. Other operational jobs also use the shared pools (for
example Trading GetOrders and buyer-offer history), but are separate from the
9,236 catalog calls above. No allocation, reserve, cache TTL, schedule, purchasing
threshold, matching policy or credential was changed.

This filter reduces overpriced response rows and may improve the useful 200-result
window. Existing local checks already reject overpriced summaries before details;
the patch does not claim one fewer search call or guaranteed quota savings.
