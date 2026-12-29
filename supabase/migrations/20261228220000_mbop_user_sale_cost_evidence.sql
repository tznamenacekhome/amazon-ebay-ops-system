-- User-authorized sale cost evidence is independent of purchases and inventory consumption.
create table public.amazon_user_sale_cost_evidence (
 amazon_order_id text not null,amazon_order_item_id text not null,seller_sku text not null,asin text not null,
 quantity integer not null check(quantity>0),unit_cost numeric(14,2) not null check(unit_cost>0),
 line_cost numeric(14,2) not null check(line_cost>0),
 source_kind text not null check(source_kind in ('documented_user_purchase_cost','user_comparable_estimate')),
 currency text not null check(currency='USD'),authorization_reference text not null check(length(authorization_reference)>0),
 evidence jsonb not null check(jsonb_typeof(evidence)='object'),created_at timestamptz not null default now(),
 primary key(amazon_order_id,amazon_order_item_id),check(line_cost=quantity*unit_cost));
alter table public.amazon_user_sale_cost_evidence enable row level security;
revoke all on public.amazon_user_sale_cost_evidence from public,anon,authenticated;
grant select,insert on public.amazon_user_sale_cost_evidence to service_role;
create function public.mbop_preserve_user_sale_cost() returns trigger language plpgsql security invoker set search_path=public as $$
declare e amazon_user_sale_cost_evidence; i amazon_sales_order_items; o amazon_sales_orders;
begin
 select * into e from amazon_user_sale_cost_evidence where amazon_order_id=new.amazon_order_id and amazon_order_item_id=new.amazon_order_item_id;
 if not found then return new;end if;
 select * into strict i from amazon_sales_order_items where amazon_order_id=new.amazon_order_id and amazon_order_item_id=new.amazon_order_item_id;
 select * into strict o from amazon_sales_orders where amazon_order_id=new.amazon_order_id;
 if o.marketplace_id is distinct from 'ATVPDKIKX0DER' or o.amazon_order_id like 'S01-%' or lower(coalesce(o.order_status,'')) in ('pending','pendingavailability','canceled','cancelled') or coalesce(o.is_replacement_order,false) or i.quantity_shipped is distinct from e.quantity or new.quantity is distinct from e.quantity
 or i.seller_sku is distinct from e.seller_sku or i.asin is distinct from e.asin or new.seller_sku is distinct from e.seller_sku or new.asin is distinct from e.asin
 or upper(o.fulfillment_channel) not in ('MFN','MERCHANT','AFN','AMAZON') then raise exception 'User sale cost identity/quantity conflict';end if;
 if tg_op='UPDATE' and old.cogs>0 and old.cogs_source not in ('documented_user_purchase_cost','user_comparable_estimate') then new.cogs:=old.cogs;new.cogs_source:=old.cogs_source;
 elsif new.cogs>0 and new.cogs_source in ('manual','mbop_fifo') then null;
 else new.cogs:=e.line_cost;new.cogs_source:=e.source_kind;end if;
 if new.data_status not in ('refunded','cancelled','replacement') then
 new.data_status:=case when new.sale_price is null or new.amazon_fees_excluding_fulfillment is null then 'missing_fees' when new.fulfillment_cost is null then 'missing_fulfillment_cost' else 'complete' end;end if;
 if new.data_status='complete' and new.sale_price is not null and new.amazon_fees_excluding_fulfillment is not null and new.fulfillment_cost is not null then
 new.net_profit:=round(new.sale_price-new.amazon_fees_excluding_fulfillment-new.fulfillment_cost-new.cogs,2);
 new.roi:=case when new.cogs+new.fulfillment_cost>0 then round(new.net_profit/(new.cogs+new.fulfillment_cost),4) else null end;
 else new.net_profit:=null;new.roi:=null;end if;
 return new;
end $$;
create trigger mbop_user_sale_cost before insert or update on public.amazon_sales_profitability for each row execute function public.mbop_preserve_user_sale_cost();
