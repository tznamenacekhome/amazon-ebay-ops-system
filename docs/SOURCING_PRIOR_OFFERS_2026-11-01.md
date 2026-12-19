# Repeat opportunities and buyer offer history

The two repeats placed on Watch on November 1 were Sonic and the Secret Rings
(`137887648197`, prior offer $17) and Marvel's Avengers (`403002608732`, $19).
The operator confirms both offers were declined. Their current profitable offer
limits were $15.96 and $15.94. Existing hourly imports succeeded, but eBay's
live BestOfferList returned the amounts with **no BestOfferStatus element**.
The old importer correctly refused to invent a decline, but discarded the
unknown-status offer entirely, allowing the listings to qualify again.

The additive migration `20261102011542_mbop_sourcing_unresolved_buyer_offers.sql`
retains missing-status offers separately from confirmed declines. Both server
scoring and web presentation read the maximum amount from
`vw_sourcing_offer_limits`. USD and variation safeguards remain. A best-offer
listing is suppressed when its current maximum offer is no higher than that
amount; a genuinely higher profitable offer or qualifying buy-now price can
still qualify. Unknown statuses are never represented as confirmed declines.
History is keyed by exact eBay listing, across runs and ASINs, without expiry.
Watch actions and operator matching feedback remain intact.

On-demand sourcing checks/imports buyer history before scoring in both single
and progressive modes, including Continue. A failed history check fails the
run. Existing hourly scheduled imports also write the separate evidence.
The web reads retained evidence rather than making hundreds of live eBay
requests on each page load. Previously cached pages require Refresh.

No eBay offers are submitted or modified. The new table has RLS and server-only
grants; the aggregate view uses security_invoker. The existing explicit-decline
table and guarded decision RPCs retain their confirmed-decline semantics.

## Pending December 18, 2026: advisory refresh and prior-offer flags

Implemented locally and held from deployment with the other pending changes.
A failed/quota-paused account-history refresh no longer hides every open Best
Offer on the web or turns every otherwise-qualified offer into a rejection in
the shared scorer. It adds an advisory warning. Independent identity, economic,
seller, availability, purchase and operator-hold decisions are unchanged. Known
listing-specific USD amount limits and variation safeguards continue to apply.

The importer now retains the exact eBay listing IDs returned in a complete
`GetMyeBayBuying` BestOfferList even when amount, currency or outcome is absent.
That positive listing-level fact is stored separately from confirmed declines
and unresolved amount evidence. It never invents an amount or outcome. A read
view also recognizes IDs already stored in either old evidence table, without a
historical backfill. Matching opportunities display **Offer previously made** in
the table and review dialog. Listing-level presence alone does not suppress an
opportunity or assert which variation received an offer.

Page loading checks these local records in batches of at most 100 IDs, with no
eBay requests. An absent flag means no offer is recorded in MBOP, not proof that
the operator never offered. A failed local presence lookup is reported as unknown
and does not remove recommendations. New offers made outside MBOP still require
one later successful eBay history synchronization before MBOP can detect them;
requesting IDs alone does not exempt that synchronization from eBay quotas.

The existing once-per-Pacific-day claim, lease, pagination and quota controls are
preserved. A new finish wrapper records IDs only within the same fenced success
transaction as existing evidence. Failed/partial responses add no IDs and do not
claim fresh/empty history. The Flipmine importer can re-evaluate a retained legacy
history-only deferral through the existing guarded refresh owner instead of
pausing the entire import. Saved holds/reviews remain protected. Other legacy
rejections are not mass-promoted; normal guarded re-scoring applies current rules.

Pending migration:
`supabase/migrations/20261219035014_mbop_offer_presence_nonblocking_history.sql`.
It remains unapplied. Apply it through the shared ledger workflow only when the
combined release is authorized, before deploying the matching scheduler/web code.
The original finish RPC remains compatible for older workers. No production
opportunities, quota policies, history claims or provider offers were modified.
