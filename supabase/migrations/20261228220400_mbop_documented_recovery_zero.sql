-- Zero incremental recovery cost retains the original recognized acquisition expense.
create table public.amazon_documented_recovery_zero_costs (
 amazon_order_id text not null,amazon_order_item_id text not null,seller_sku text not null,asin text not null,
 quantity integer not null check(quantity=1),currency text not null check(currency='USD'),
 original_order_id text not null,original_order_item_id text not null,original_retained_cogs numeric(14,2) not null check(original_retained_cogs>0),
 evidence jsonb not null check(jsonb_typeof(evidence)='object'),created_at timestamptz not null default now(),
 primary key(amazon_order_id,amazon_order_item_id),unique(original_order_id,original_order_item_id),check(amazon_order_id<>original_order_id));
alter table public.amazon_documented_recovery_zero_costs enable row level security;
revoke all on public.amazon_documented_recovery_zero_costs from public,anon,authenticated;
grant select,insert on public.amazon_documented_recovery_zero_costs to service_role;
create function public.mbop_validate_recovery_zero_evidence() returns trigger language plpgsql security invoker set search_path=public as $$
declare i amazon_sales_order_items; oi amazon_sales_order_items; o amazon_sales_orders; op amazon_sales_profitability;
begin
 if tg_op<>'INSERT' then raise exception 'Recovery zero evidence is immutable';end if;
 select * into strict i from amazon_sales_order_items where amazon_order_id=new.amazon_order_id and amazon_order_item_id=new.amazon_order_item_id;
 select * into strict oi from amazon_sales_order_items where amazon_order_id=new.original_order_id and amazon_order_item_id=new.original_order_item_id;
 select * into strict o from amazon_sales_orders where amazon_order_id=new.amazon_order_id;
 select * into strict op from amazon_sales_profitability where amazon_order_id=new.original_order_id and amazon_order_item_id=new.original_order_item_id;
 if (i.seller_sku,i.asin,i.quantity_shipped,i.item_price_currency) is distinct from (new.seller_sku,new.asin,new.quantity,new.currency)
 or (oi.seller_sku,oi.asin,oi.quantity_shipped,oi.item_price_currency) is distinct from (new.seller_sku,new.asin,new.quantity,new.currency)
 or not exists(select 1 from amazon_sales_orders oo where oo.amazon_order_id=new.original_order_id and oo.purchase_date<o.purchase_date)
 or op.cogs is distinct from new.original_retained_cogs or op.data_status is distinct from 'refunded'
 or o.marketplace_id is distinct from 'ATVPDKIKX0DER' or upper(coalesce(o.fulfillment_channel,'')) not in ('AFN','AMAZON')
 or coalesce(o.is_replacement_order,false) or lower(coalesce(o.order_status,'')) in ('pending','canceled','cancelled','pendingavailability')
 or exists(select 1 from amazon_sales_profitability p where p.amazon_order_id=new.amazon_order_id and p.amazon_order_item_id=new.amazon_order_item_id and p.cogs>0)
 then raise exception 'Recovery zero identity or retained basis conflict';end if;
 return new;
end $$;
create trigger mbop_recovery_zero_evidence_guard before insert or update or delete on public.amazon_documented_recovery_zero_costs for each row execute function public.mbop_validate_recovery_zero_evidence();
create function public.mbop_preserve_recovery_zero() returns trigger language plpgsql security invoker set search_path=public as $$
declare e amazon_documented_recovery_zero_costs;
begin
 select * into e from amazon_documented_recovery_zero_costs where amazon_order_id=new.amazon_order_id and amazon_order_item_id=new.amazon_order_item_id;
 if not found then return new;end if;
 if not exists(select 1 from amazon_sales_order_items i join amazon_sales_orders o using(amazon_order_id) where i.amazon_order_id=e.amazon_order_id and i.amazon_order_item_id=e.amazon_order_item_id and i.seller_sku=e.seller_sku and i.asin=e.asin and i.quantity_shipped=e.quantity and i.item_price_currency=e.currency and o.marketplace_id='ATVPDKIKX0DER' and not coalesce(o.is_replacement_order,false)) or new.quantity is distinct from e.quantity or new.seller_sku is distinct from e.seller_sku or new.asin is distinct from e.asin
 or new.cogs>0 or (tg_op='UPDATE' and old.cogs>0) then raise exception 'Recovery zero profitability identity or positive cost conflict';end if;
 if not exists(select 1 from amazon_sales_profitability p where p.amazon_order_id=e.original_order_id and p.amazon_order_item_id=e.original_order_item_id and p.cogs=e.original_retained_cogs) then raise exception 'Original acquisition expense no longer retained';end if;
 new.cogs:=0;new.cogs_source:='documented_return_recovery_zero';
 if new.data_status not in ('refunded','cancelled','replacement') then
 new.data_status:=case when new.sale_price is null or new.amazon_fees_excluding_fulfillment is null then 'missing_fees' when new.fulfillment_cost is null then 'missing_fulfillment_cost' else 'complete' end;end if;
 if new.data_status='complete' then
 new.net_profit:=round(new.sale_price-new.amazon_fees_excluding_fulfillment-new.fulfillment_cost,2);
 new.roi:=case when new.fulfillment_cost>0 then round(new.net_profit/new.fulfillment_cost,4) else null end;
 else new.net_profit:=null;new.roi:=null;end if;
 return new;
end $$;
create trigger mbop_documented_recovery_zero before insert or update on public.amazon_sales_profitability for each row execute function public.mbop_preserve_recovery_zero();
create function public.mbop_guard_original_recovery_basis() returns trigger language plpgsql security invoker set search_path=public as $$
begin
 if exists(select 1 from amazon_documented_recovery_zero_costs e where e.original_order_id=old.amazon_order_id and e.original_order_item_id=old.amazon_order_item_id and not exists(select 1 from amazon_sales_profitability p where p.amazon_order_id=e.original_order_id and p.amazon_order_item_id=e.original_order_item_id and p.cogs=e.original_retained_cogs)) then raise exception 'Cannot remove retained acquisition expense supporting a documented recovery zero';end if;
 return null;
end $$;
create constraint trigger mbop_original_recovery_basis after update or delete on public.amazon_sales_profitability deferrable initially immediate for each row execute function public.mbop_guard_original_recovery_basis();
alter table public.amazon_sales_profitability drop constraint amazon_sales_profitability_cogs_source_check;
alter table public.amazon_sales_profitability add constraint amazon_sales_profitability_cogs_source_check check(cogs_source in ('mbop_fifo','inventorylab_legacy','manual','missing','documented_user_purchase_cost','user_comparable_estimate','documented_return_recovery_zero'));
