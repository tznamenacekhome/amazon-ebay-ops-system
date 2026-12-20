-- MBOP operator choices are separate from Amazon-owned listing observations.
create table public.amazon_listing_sku_preferences (
  marketplace_id text not null check (marketplace_id = trim(marketplace_id) and marketplace_id <> ''),
  asin text not null check (asin ~ '^[A-Z0-9]{10}$'),
  fulfillment_method text not null check (fulfillment_method in ('FBA', 'MF')),
  condition text not null check (condition ~ '^[a-z0-9]+$'
    and condition not in ('unknown', '11', '1', '2', '3', '4', 'newnew')),
  seller_sku text not null check (seller_sku = trim(seller_sku) and length(seller_sku) between 1 and 40),
  reason text not null check (length(trim(reason)) > 0),
  selected_at timestamptz not null default now(),
  primary key (marketplace_id, asin, fulfillment_method, condition),
  foreign key (seller_sku, marketplace_id)
    references public.amazon_skus(seller_sku, marketplace_id)
);

comment on table public.amazon_listing_sku_preferences is
  'MBOP operator-selected listing identity by marketplace, ASIN, fulfillment and normalized condition. Readers must validate against current listing observations; this does not change Amazon listings or frozen exports.';

alter table public.amazon_listing_sku_preferences enable row level security;
revoke all on public.amazon_listing_sku_preferences from public, anon, authenticated;
grant select, insert, update, delete on public.amazon_listing_sku_preferences to service_role;
