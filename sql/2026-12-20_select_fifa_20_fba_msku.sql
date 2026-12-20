-- MBOP production: froeucjkcepuhgwisped / Amazon US.
-- Explicit operator request: use 1071454126 for B07XFNRHZX.
-- Requires 20261220184955_mbop_amazon_listing_sku_preferences.sql.
do $$
begin
  if not exists (
    select 1 from public.amazon_skus
    where marketplace_id = 'ATVPDKIKX0DER' and asin = 'B07XFNRHZX'
      and seller_sku = '1071454126' and fulfillment_method = 'FBA'
      and lower(regexp_replace(condition, '[ _-]', '', 'g')) in ('11', 'new', 'newnew')
  ) then
    raise exception 'The selected MSKU no longer matches the requested US/New/FBA listing.';
  end if;

  insert into public.amazon_listing_sku_preferences
    (marketplace_id, asin, fulfillment_method, condition, seller_sku, reason)
  values ('ATVPDKIKX0DER', 'B07XFNRHZX', 'FBA', 'new', '1071454126',
    'Operator selected 1071454126 after reviewing creation dates and recorded sales on 2026-12-20.')
  on conflict (marketplace_id, asin, fulfillment_method, condition) do update
    set seller_sku = excluded.seller_sku, reason = excluded.reason, selected_at = now()
    where amazon_listing_sku_preferences.seller_sku is distinct from excluded.seller_sku;
end;
$$;
