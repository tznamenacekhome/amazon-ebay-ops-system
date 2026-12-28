create table public.amazon_inventorylab_reported_refunds (
 event_sha256 text primary key check(event_sha256 ~ '^[0-9a-f]{64}$'),source_sha256 text not null check(source_sha256 ~ '^[0-9a-f]{64}$'),source_row integer not null check(source_row>1),
 order_id text not null,seller_sku text not null,asin text not null,return_date timestamp without time zone not null,source_order_date timestamp without time zone,
 reported_quantity integer check(reported_quantity>=0),reported_return_amount numeric,reported_disposition text,
 overlap_scope text not null check(overlap_scope in ('reported_history','canonical_reported_only','ambiguous','unmatched')),channel text check(channel in ('FBA','MF')),canonical_item_id text,
 raw_source jsonb not null,evidence jsonb not null default '{}',imported_at timestamptz not null default now(),unique(source_sha256,source_row),
 check(canonical_item_id is null or overlap_scope='canonical_reported_only'));
alter table public.amazon_inventorylab_reported_refunds enable row level security;
revoke all on public.amazon_inventorylab_reported_refunds from public,anon,authenticated;
grant select,insert on public.amazon_inventorylab_reported_refunds to service_role;
comment on table public.amazon_inventorylab_reported_refunds is 'Separate provider refund evidence; never combined automatically with canonical financials or physical returns. Semantic event hashes deduplicate re-exports; conflicting evidence fails closed.';

create function public.mbop_check_reported_refund_identity() returns trigger language plpgsql security invoker set search_path=public as $$ begin
 if exists(select 1 from amazon_inventorylab_reported_refunds r where r.event_sha256<>new.event_sha256 and r.order_id=new.order_id and r.asin=new.asin and r.return_date=new.return_date and (r.seller_sku=new.seller_sku or r.seller_sku='"'||new.seller_sku||'"' or new.seller_sku='"'||r.seller_sku||'"')) then raise exception 'Possible duplicate refund timestamp/identity; transaction proof required';end if;
 if new.canonical_item_id is not null and not exists(select 1 from amazon_sales_order_items i where i.amazon_order_id=new.order_id and i.amazon_order_item_id=new.canonical_item_id and i.seller_sku=new.seller_sku and i.asin=new.asin) then raise exception 'Unproven canonical refund identity';end if;return new;end $$;
create trigger check_reported_refund_identity before insert on public.amazon_inventorylab_reported_refunds for each row execute function public.mbop_check_reported_refund_identity();
create view public.vw_inventorylab_reported_refunds with(security_invoker=true) as select r.*,exists(select 1 from public.amazon_sales_orders o where o.amazon_order_id=r.order_id) canonical_order_present_now from public.amazon_inventorylab_reported_refunds r;
revoke all on public.vw_inventorylab_reported_refunds from public,anon,authenticated;
grant select on public.vw_inventorylab_reported_refunds to service_role;

create index reported_refund_identity_time on public.amazon_inventorylab_reported_refunds(order_id,asin,return_date);
