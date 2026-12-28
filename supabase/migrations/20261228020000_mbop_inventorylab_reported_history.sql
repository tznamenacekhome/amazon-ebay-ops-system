create table public.amazon_inventorylab_reported_sales (
 source_sha256 text not null check(source_sha256 ~ '^[0-9a-f]{64}$'),source_row integer not null check(source_row>1),
 order_id text not null, seller_sku text not null,asin text not null,channel text not null check(channel in ('FBA','MF')),
 source_order_date timestamp without time zone not null,quantity integer not null check(quantity>0),reported_cogs numeric not null check(reported_cogs>0),raw_source jsonb not null,
 imported_at timestamptz not null default now(),primary key(source_sha256,source_row),unique(order_id,seller_sku,asin,channel));
alter table public.amazon_inventorylab_reported_sales enable row level security;
revoke all on public.amazon_inventorylab_reported_sales from public,anon,authenticated;
grant select,insert on public.amazon_inventorylab_reported_sales to service_role;
create view public.vw_inventorylab_reported_sales with(security_invoker=true) as
 select e.*,'InventoryLab reported history; refunds/currency completeness unverified'::text evidence_status
 from public.amazon_inventorylab_reported_sales e where not exists(select 1 from public.amazon_sales_orders o where o.amazon_order_id=e.order_id);
revoke all on public.vw_inventorylab_reported_sales from public,anon,authenticated;
grant select on public.vw_inventorylab_reported_sales to service_role;
