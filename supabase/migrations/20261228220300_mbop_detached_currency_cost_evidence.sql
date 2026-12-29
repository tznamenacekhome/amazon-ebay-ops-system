-- Detached acquisition-cost evidence: no profitability, FX, purchase or inventory writes.
create table public.amazon_sale_currency_cost_evidence (
 amazon_order_id text not null,amazon_order_item_id text not null,seller_sku text not null,asin text not null,
 quantity integer not null check(quantity>0),unit_cost numeric(14,2) not null check(unit_cost>0),line_cost numeric(14,2) not null,
 cost_currency text not null check(cost_currency ~ '^[A-Z]{3}$'),sale_currency text not null check(sale_currency ~ '^[A-Z]{3}$'),
 source_id uuid not null references public.non_ebay_purchase_cogs_sources(non_ebay_purchase_cogs_source_id),
 supplier_order_reference text not null,authorization_reference text not null check(length(authorization_reference)>0),
 evidence jsonb not null check(jsonb_typeof(evidence)='object'),created_at timestamptz not null default now(),
 primary key(amazon_order_id,amazon_order_item_id),check(line_cost=quantity*unit_cost),check(cost_currency<>sale_currency));
alter table public.amazon_sale_currency_cost_evidence enable row level security;
revoke all on public.amazon_sale_currency_cost_evidence from public,anon,authenticated;
grant select,insert on public.amazon_sale_currency_cost_evidence to service_role;
create function public.mbop_validate_sale_currency_cost_evidence() returns trigger language plpgsql security invoker set search_path=public as $$
declare i amazon_sales_order_items; o amazon_sales_orders; s non_ebay_purchase_cogs_sources;
begin
 if tg_op<>'INSERT' then raise exception 'Currency cost evidence is immutable';end if;
 select * into strict i from amazon_sales_order_items where amazon_order_id=new.amazon_order_id and amazon_order_item_id=new.amazon_order_item_id;
 select * into strict o from amazon_sales_orders where amazon_order_id=new.amazon_order_id;
 select * into strict s from non_ebay_purchase_cogs_sources where non_ebay_purchase_cogs_source_id=new.source_id;
 if i.seller_sku is distinct from new.seller_sku or i.asin is distinct from new.asin or i.quantity_shipped is distinct from new.quantity
 or i.item_price_currency is distinct from new.sale_currency or coalesce(o.is_replacement_order,false)
 or lower(coalesce(o.order_status,'')) in ('pending','pendingavailability','canceled','cancelled') or o.amazon_order_id like 'S01-%'
 or s.asin is distinct from new.asin or s.unit_cost is distinct from new.unit_cost or s.supplier_order_number is distinct from new.supplier_order_reference
 or s.quantity<new.quantity or s.order_date is null or s.order_date>(o.purchase_date at time zone 'America/Los_Angeles')::date
 then raise exception 'Detached currency cost identity/source/chronology conflict';end if;
 return new;
end $$;
create trigger mbop_sale_currency_cost_guard before insert or update or delete on public.amazon_sale_currency_cost_evidence for each row execute function public.mbop_validate_sale_currency_cost_evidence();
create view public.vw_amazon_sale_currency_cost_coverage with(security_invoker=true) as
 select e.*, 'documented_cost_known_conversion_pending'::text evidence_status,
 false canonical_profit_currency_resolved,false physical_allocation_claim
 from public.amazon_sale_currency_cost_evidence e;
grant select on public.vw_amazon_sale_currency_cost_coverage to service_role;
