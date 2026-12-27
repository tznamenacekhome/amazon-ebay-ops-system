-- Display owned inactive stock separately from live Amazon buyability.
-- Keep stale/deleted/FBA-only rows outside the listing display view.
create or replace view public.vw_mf_inventory_listings with(security_invoker=true) as
 select v.*,o.listing_state from public.vw_mf_inventory v
 join public.amazon_mf_offers o on o.account_id=v.account_id and o.seller_sku=v.seller_sku and o.condition=v.condition
 join public.amazon_mf_accounts a on a.id=v.account_id
 where (o.listing_state in ('in_stock','out_of_stock','unknown')
   or (o.listing_state='inactive' and v.on_hand>0 and o.listing_status @> array['DISCOVERABLE']::text[]))
 and a.offers_success_at is not null and o.observed_at>=a.offers_success_at;
