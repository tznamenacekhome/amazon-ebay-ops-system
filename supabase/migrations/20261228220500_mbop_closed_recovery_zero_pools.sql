-- Closed two-unit recovery pools retain original expenses without serial resale assignments.
create table public.amazon_recovery_zero_pools (
 pool_key text primary key,seller_sku text not null,asin text not null,currency text not null check(currency='USD'),
 quantity integer not null check(quantity=2),retained_cogs numeric(14,2) not null check(retained_cogs>0),
 fba_shipment_id uuid not null references public.fba_shipments(fba_shipment_id),
 evidence jsonb not null check(jsonb_typeof(evidence)='object'),created_at timestamptz not null default now());
create table public.amazon_recovery_zero_pool_sources (
 pool_key text not null references public.amazon_recovery_zero_pools(pool_key),
 original_order_id text not null,original_order_item_id text not null,source_lpn text not null unique,
 recovery_source_id uuid not null unique references public.fba_shipment_source_items(fba_shipment_source_item_id),
 retained_cogs numeric(14,2) not null check(retained_cogs>0),provider_refund_item_id bigint not null unique,
 provider_refund_cost numeric(14,2) not null check(provider_refund_cost=retained_cogs),evidence jsonb not null,
 primary key(original_order_id,original_order_item_id));
create table public.amazon_recovery_zero_pool_sales (
 pool_key text not null references public.amazon_recovery_zero_pools(pool_key),
 amazon_order_id text not null,amazon_order_item_id text not null,
 primary key(amazon_order_id,amazon_order_item_id));
alter table public.amazon_recovery_zero_pools enable row level security;
alter table public.amazon_recovery_zero_pool_sources enable row level security;
alter table public.amazon_recovery_zero_pool_sales enable row level security;
revoke all on public.amazon_recovery_zero_pools,public.amazon_recovery_zero_pool_sources,public.amazon_recovery_zero_pool_sales from public,anon,authenticated;
grant select,insert on public.amazon_recovery_zero_pools,public.amazon_recovery_zero_pool_sources,public.amazon_recovery_zero_pool_sales to service_role;
create function public.mbop_guard_recovery_pool_evidence() returns trigger language plpgsql security invoker set search_path=public as $$
begin
 if tg_op<>'INSERT' then raise exception 'Recovery pool evidence is immutable';end if;
 perform 1 from amazon_recovery_zero_pools where pool_key=new.pool_key for update;
 if tg_table_name='amazon_recovery_zero_pool_sources' then
  if not exists(select 1 from amazon_recovery_zero_pool_sources where (original_order_id,original_order_item_id)=(new.original_order_id,new.original_order_item_id)) and (select count(*) from amazon_recovery_zero_pool_sources where pool_key=new.pool_key)>=2 then raise exception 'Recovery pool source capacity exceeded';end if;
  perform pg_advisory_xact_lock(hashtextextended('recovery-origin:'||new.original_order_id||':'||new.original_order_item_id,0));
  if exists(select 1 from amazon_documented_recovery_zero_costs e where (e.original_order_id,e.original_order_item_id)=(new.original_order_id,new.original_order_item_id)) then raise exception 'Original basis already supports another recovery';end if;
 elsif tg_table_name='amazon_recovery_zero_pool_sales' then
  if not exists(select 1 from amazon_recovery_zero_pool_sales where (amazon_order_id,amazon_order_item_id)=(new.amazon_order_id,new.amazon_order_item_id)) and (select count(*) from amazon_recovery_zero_pool_sales where pool_key=new.pool_key)>=2 then raise exception 'Recovery pool resale capacity exceeded';end if;
  perform pg_advisory_xact_lock(hashtextextended('recovery-target:'||new.amazon_order_id||':'||new.amazon_order_item_id,0));
  if exists(select 1 from amazon_documented_recovery_zero_costs e where (e.amazon_order_id,e.amazon_order_item_id)=(new.amazon_order_id,new.amazon_order_item_id))
  or exists(select 1 from amazon_sales_profitability p where (p.amazon_order_id,p.amazon_order_item_id)=(new.amazon_order_id,new.amazon_order_item_id) and p.cogs>0) then raise exception 'Resale already costed or linked';end if;
 end if;
 return new;
end $$;
create trigger mbop_recovery_pool_header before insert or update or delete on public.amazon_recovery_zero_pools for each row execute function public.mbop_guard_recovery_pool_evidence();
create trigger mbop_recovery_pool_sources before insert or update or delete on public.amazon_recovery_zero_pool_sources for each row execute function public.mbop_guard_recovery_pool_evidence();
create trigger mbop_recovery_pool_sales before insert or update or delete on public.amazon_recovery_zero_pool_sales for each row execute function public.mbop_guard_recovery_pool_evidence();
create function public.mbop_recovery_single_pool_cross_guard() returns trigger language plpgsql security invoker set search_path=public as $$
begin
 perform pg_advisory_xact_lock(hashtextextended('recovery-origin:'||new.original_order_id||':'||new.original_order_item_id,0));
 perform pg_advisory_xact_lock(hashtextextended('recovery-target:'||new.amazon_order_id||':'||new.amazon_order_item_id,0));
 if exists(select 1 from amazon_recovery_zero_pool_sources s where (s.original_order_id,s.original_order_item_id)=(new.original_order_id,new.original_order_item_id))
 or exists(select 1 from amazon_recovery_zero_pool_sales s where (s.amazon_order_id,s.amazon_order_item_id)=(new.amazon_order_id,new.amazon_order_item_id)) then raise exception 'Recovery source/resale already belongs to pool';end if;
 return new;
end $$;
create trigger mbop_recovery_cross_guard before insert on public.amazon_documented_recovery_zero_costs for each row execute function public.mbop_recovery_single_pool_cross_guard();
create function public.mbop_assert_closed_recovery_pool(k text) returns void language plpgsql security invoker set search_path=public as $$
declare h amazon_recovery_zero_pools;
begin
 select * into strict h from amazon_recovery_zero_pools where pool_key=k;
 if (select count(*) from amazon_recovery_zero_pool_sources where pool_key=k)<>h.quantity or (select count(*) from amazon_recovery_zero_pool_sales where pool_key=k)<>h.quantity
 or (select sum(retained_cogs) from amazon_recovery_zero_pool_sources where pool_key=k) is distinct from h.retained_cogs then raise exception 'Recovery pool is not exactly closed';end if;
 if exists(select 1 from amazon_recovery_zero_pool_sources s
 left join amazon_sales_profitability p on (p.amazon_order_id,p.amazon_order_item_id)=(s.original_order_id,s.original_order_item_id)
 left join amazon_sales_order_items i on (i.amazon_order_id,i.amazon_order_item_id)=(s.original_order_id,s.original_order_item_id)
 left join fba_shipment_source_items r on r.fba_shipment_source_item_id=s.recovery_source_id
 where s.pool_key=k and (p.cogs is distinct from s.retained_cogs or i.seller_sku is distinct from h.seller_sku or i.asin is distinct from h.asin or i.quantity_shipped is distinct from 1 or i.item_price_currency is distinct from h.currency
 or r.fba_shipment_id is distinct from h.fba_shipment_id or r.seller_sku is distinct from h.seller_sku or r.asin is distinct from h.asin or r.quantity is distinct from 1 or r.received_quantity is distinct from 1 or not coalesce(r.included,false)
 or r.raw_source_json->>'lpn' is distinct from s.source_lpn or r.raw_source_json->>'amazon_order_id' is distinct from s.original_order_id)) then raise exception 'Recovery pool original cost or receipt drift';end if;
 if exists(select 1 from amazon_recovery_zero_pool_sales t left join amazon_sales_order_items i using(amazon_order_id,amazon_order_item_id) left join amazon_sales_orders o using(amazon_order_id)
 where t.pool_key=k and (i.seller_sku is distinct from h.seller_sku or i.asin is distinct from h.asin or i.quantity_shipped is distinct from 1 or i.item_price_currency is distinct from h.currency
 or o.marketplace_id is distinct from 'ATVPDKIKX0DER' or coalesce(o.is_replacement_order,false) or upper(coalesce(o.fulfillment_channel,'')) not in ('AFN','AMAZON') or lower(coalesce(o.order_status,'')) in ('pending','pendingavailability','canceled','cancelled')
 or exists(select 1 from amazon_recovery_zero_pool_sources s left join amazon_sales_orders oo on oo.amazon_order_id=s.original_order_id where s.pool_key=k and (oo.purchase_date is null or oo.purchase_date>=o.purchase_date)))) then raise exception 'Recovery pool resale identity/chronology drift';end if;
end $$;
create function public.mbop_preserve_pool_recovery_zero() returns trigger language plpgsql security invoker set search_path=public as $$
declare k text;
begin
 select pool_key into k from amazon_recovery_zero_pool_sales where (amazon_order_id,amazon_order_item_id)=(new.amazon_order_id,new.amazon_order_item_id);
 if not found then return new;end if;
 perform mbop_assert_closed_recovery_pool(k);
 if new.cogs>0 or (tg_op='UPDATE' and old.cogs>0) or new.quantity is distinct from 1
 or not exists(select 1 from amazon_recovery_zero_pools h where h.pool_key=k and h.seller_sku=new.seller_sku and h.asin=new.asin) then raise exception 'Recovery pool positive cost or identity conflict';end if;
 new.cogs:=0;new.cogs_source:='documented_return_recovery_zero';
 if new.data_status not in ('refunded','cancelled','replacement') then new.data_status:=case when new.sale_price is null or new.amazon_fees_excluding_fulfillment is null then 'missing_fees' when new.fulfillment_cost is null then 'missing_fulfillment_cost' else 'complete' end;end if;
 if new.data_status='complete' then new.net_profit:=round(new.sale_price-new.amazon_fees_excluding_fulfillment-new.fulfillment_cost,2);new.roi:=case when new.fulfillment_cost>0 then round(new.net_profit/new.fulfillment_cost,4) else null end;
 else new.net_profit:=null;new.roi:=null;end if;
 return new;
end $$;
create trigger mbop_documented_pool_recovery_zero before insert or update on public.amazon_sales_profitability for each row execute function public.mbop_preserve_pool_recovery_zero();
create function public.mbop_guard_original_pool_basis() returns trigger language plpgsql security invoker set search_path=public as $$
begin
 if exists(select 1 from amazon_recovery_zero_pool_sources s where (s.original_order_id,s.original_order_item_id)=(old.amazon_order_id,old.amazon_order_item_id)
 and not exists(select 1 from amazon_sales_profitability p where (p.amazon_order_id,p.amazon_order_item_id)=(s.original_order_id,s.original_order_item_id) and p.cogs=s.retained_cogs)) then raise exception 'Cannot remove original expense supporting recovery pool';end if;
 return null;
end $$;
create constraint trigger mbop_original_pool_basis after update or delete on public.amazon_sales_profitability deferrable initially immediate for each row execute function public.mbop_guard_original_pool_basis();
