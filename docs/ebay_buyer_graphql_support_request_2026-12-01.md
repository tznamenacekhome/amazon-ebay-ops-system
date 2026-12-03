# Draft: modern buyer read access, Browse bulk and Feed enablement

Prepared December 1, 2026. **Not submitted.**
Expanded at the operator's request to cover all twelve identified buyer read scopes,
Browse bulk retrieval and both Feed API families. This is an access request draft;
it does not authorize automated consent, credential installation or feature rollout.

Submit through the signed-in [Developer Technical Support portal](https://developer.ebay.com/my/support/tickets).
Choose the existing MBOP Production application. If the ticket requires its AppID,
copy the **public AppID/client ID** from that keyset directly into the private
ticket. Do not include its Cert ID/client secret, refresh/access tokens, codes,
or a token-bearing callback URL. Do not create or replace a keyset.

**Subject:** MBOP legacy migration and buyer tooling: Production GraphQL read scopes, Browse bulk and Feed access

**Body:**

Midnight Blue Enterprises, LLC operates Midnight Blue Operations Platform (MBOP),
an internal tool for reconciling our own eBay buyer orders, inbound tracking,
supplier returns/inquiries and retained buyer offer history for resale operations
on EBAY_US. This is a single-business internal integration, not a checkout service
for third-party buyers.

We also evaluate video game listings against our resale catalog. We intend to
extend internal buyer tools using read-only bidding activity, existing purchase
quotes, watchlists, saved searches and followed sellers. These additional features
are planned; we are not representing their endpoints as implemented or verified.
All marketplace purchase, bid, offer and case actions remain operator-controlled.

We are preparing for the June 30, 2027 legacy API retirement, targeting completion
by May 31. Our working integration uses OAuth-authenticated Trading GetOrders and
GetMyeBayBuying BestOfferList, plus buyer-facing legacy Post-Order reads. Your
modern migration guide maps these functions to buyer GraphQL queries.

The existing Production application's OAuth Scopes page does not list any buy.*
scopes, as confirmed by our operator on December 1. A fresh access token using the
original refresh grant is active and retains its 25 existing scopes, but the buyer
read scopes below are absent. We request the following twelve read scopes for
current migration requirements and planned buyer features:

```
https://api.ebay.com/oauth/api_scope/buy.order.read
https://api.ebay.com/oauth/api_scope/buy.offer.read
https://api.ebay.com/oauth/api_scope/buy.commitment.read
https://api.ebay.com/oauth/api_scope/buy.return.read
https://api.ebay.com/oauth/api_scope/buy.inquiry.read
https://api.ebay.com/oauth/api_scope/buy.cancellation.read
https://api.ebay.com/oauth/api_scope/buy.refund.read
https://api.ebay.com/oauth/api_scope/buy.resolution.read
https://api.ebay.com/oauth/api_scope/buy.auction.read
https://api.ebay.com/oauth/api_scope/buy.purchase.quote.read
https://api.ebay.com/oauth/api_scope/buy.watchlist.read
https://api.ebay.com/oauth/api_scope/buy.follow.read
```

Requested coverage:

| Scope suffix | Read capability and intended MBOP use |
|---|---|
| buy.order.read | orders, ordersByIds, orderLineItemsByIds: reconcile our paid purchases and inbound tracking |
| buy.offer.read | buyerNegotiationHistory: retain our negotiation history and prior declined/unresolved offers |
| buy.commitment.read | itemCommitments, itemCommitmentsByIds: inspect our existing unpaid commitments |
| buy.return.read | orderReturn: inspect known supplier returns |
| buy.inquiry.read | orderInquiry: inspect known item-not-received inquiries |
| buy.cancellation.read | contractCancellation: inspect known cancellations |
| buy.refund.read | Read gated refund details associated with returns, inquiries and cancellations |
| buy.resolution.read | Read escalated case details and decisions associated with returns/inquiries |
| buy.auction.read | userBiddingActivity, itemBiddingActivity: view our bid activity and supported auction information |
| buy.purchase.quote.read | purchaseQuotes, purchaseQuotesByIds, purchaseQuoteLineItemsByIds: inspect existing quotes and their costs |
| buy.watchlist.read | userWatchList, userCustomLists: display our existing watchlists |
| buy.follow.read | userSavedSearches, userSavedSellers: display our existing saved sourcing searches and sellers |

For refund and resolution, we understand these can authorize nested fields rather
than a standalone query. Please confirm the scopes needed for the listed read
paths without granting their mutation-capable alternatives.

Bounded November 30 reads of orders, ordersByIds, orderLineItemsByIds,
buyerNegotiationHistory, itemCommitments, and retained known return/inquiry details
returned HTTP 200 with GraphQL FORBIDDEN errors. No mutations were called.

On December 1 at 08:54 PST, applicationApiRateLimits still returned configured
allowances of 5,000 calls/day for each Order, commitment and known-case read, and
4,000,000/day for buyerNegotiationHistory. We recognize that quota metadata does
not grant authorization.

### A. Buyer GraphQL Production and Sandbox access

1. Enable these twelve **read-only** scopes on our existing Production keyset, or
   identify the precise onboarding/entitlement process and responsible team.
2. Confirm whether user reauthorization is sufficient after scope assignment,
   or additional Production approvals, contracts or an Application Growth Check
   apply specifically to these migration **read queries**. We are not requesting
   checkout, bid placement, offer submission/acceptance, purchasing, watchlist
   modification, quote creation or return/cancellation/inquiry-action access.
3. Confirm whether this requires a keyset configuration change or whether the
   buyer read scopes are subject to a rollout/access restriction. Please preserve
   the existing app identity, OAuth grants and working Trading/Browse access.
4. Confirm the supported Sandbox endpoint and buyer read scope availability for
   a separate Sandbox keyset. We will not reuse Production tokens in Sandbox.
5. Identify supported discovery of buyer return, inquiry and cancellation IDs
   after retirement; known-ID detail queries alone cannot discover new cases.
6. Confirm operation quotas, pagination/retention limits and any further field-level
   read scope dependencies. Identify additional requirements for review rather
   than granting broader permissions implicitly.

### B. Browse bulk getItems Production access

Please enable, or provide the exact approval process for, **Browse API bulk
getItems** on this same Production application. Individual Browse reads already
work. We want to retrieve multiple known listing IDs efficiently when validating
video game opportunities and refreshing listing evidence.

Please confirm:

- Production entitlement and required OAuth scope/token type for getItems.
- The applicable independent bulk allowance, current configured quota and
  maximum IDs per request; do not treat existing individual Browse access or a
  visible quota entry as bulk approval.
- Supported identifiers, including converting legacy item IDs and preserving
  exact variation identity.
- Buyer-context shipping, quantity, availability and response-field limitations
  that still require an individual detail read.
- Any additional license, partner approval or Application Growth Check needed
  for this internal resale-sourcing use case.

We already use shared quota admission, per-listing deduplication, freshness-bound
evidence reuse, capacity-aware checkpoints and bounded backoff. Bulk access would
reduce repeated request overhead while retaining normal product/condition,
availability, shipping and profitability checks. We are not requesting a change
to our operational reserve settings through this ticket.

### C. Feed API v1 and Feed Beta Production access

Please assess access to **Feed API v1** and **Feed Beta API**, or identify the
supported successor and appropriate family for this use case. We seek available
US marketplace **Video Games** listing feeds for an internal sourcing index that
could compare newly listed/updated items with our resale catalog. This index is
planned, not deployed. We would use the approved feed to reduce repeated search
calls and obtain current individual listing evidence before any purchase decision.

Please confirm:

- Whether each family can be enabled for our existing keyset and this internal
  business use, with the exact application/approval process and required scopes.
- EBAY_US Video Games category coverage, exclusions, and available bootstrap,
  daily and hourly/update feeds. Please identify the supported category IDs and
  feed types rather than assuming all categories or cadences are available.
- Listing/variation identifiers, fields, update/deletion/ending signals, delivery
  frequency, approximate size and applicable quotas/download thresholds.
- Data-retention, refresh, local indexing, storage, redistribution, licensing,
  affiliate/EPN and contractual requirements, including whether an internal
  non-affiliate resale tool is eligible.
- Sandbox/test availability and sample/schema access for an approved integration.

Please keep essential buyer migration enablement actionable independently of any
longer Feed/bulk review. If separate tickets, applications, contracts or Growth
Checks are required, provide their exact paths and required information. We are
requesting access guidance/enablement, not accepting contracts, paid services or
changes to existing permissions through this ticket.

We will perform explicit account-owner login/consent after keyset enablement,
validate replacement credentials separately, and retain existing operational
integrations until field parity and duplicate-free persistence are accepted.
We request no marketplace mutation permissions. Existing Trading sourcing and
essential integrations must continue while modern equivalents are validated;
please preserve current OAuth grants and working Browse/Trading access.

References:

- [Modern migration guide](https://developer.ebay.com/develop/guides/sell/modern-apis-migration-guide)
- [OAuth scope assignment and consent](https://developer.ebay.com/develop/guides/sell/authorization)
- [GraphQL authorization](https://developer.ebay.com/develop/guides/sell/using-ebay-graphql-apis)
- [Published GraphQL query and field scope definitions](https://developer.ebay.com/develop/api/spec/buy_offer.graphqls)
- [Browse API](https://developer.ebay.com/develop/api/buy/browse_api)
- [Feed API v1](https://developer.ebay.com/develop/api/buy/buy_feed_api)
- [Feed Beta API](https://developer.ebay.com/develop/api/buy/feed_beta_api)
