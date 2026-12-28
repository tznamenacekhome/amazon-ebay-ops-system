-- Accounting lineage only: never changes cost recognition, source condition or stock.
create table public.amazon_sale_acquisition_links (
 id uuid primary key default gen_random_uuid(),amazon_order_id text not null,amazon_order_item_id text not null,
 mf_lot_id uuid not null references public.amazon_mf_lots(id),
 source_item_id uuid references public.purchase_items(item_id),source_purchase_id uuid references public.purchases(purchase_id),
 opening_id uuid references public.amazon_mf_openings(id),quantity integer not null check(quantity>0),
 unit_cost numeric not null check(unit_cost>=0),line_cost numeric not null check(line_cost>=0),
 source_condition text,accounting_condition text not null check(accounting_condition<>'unknown'),
 condition_status text not null check(condition_status in ('purchase_condition_matches','purchase_condition_unknown','documented_opening_condition')),
 evidence jsonb not null,verified_at timestamptz not null default now(),
 unique(amazon_order_id,amazon_order_item_id,mf_lot_id),
 check((source_item_id is not null and source_purchase_id is not null and opening_id is null) or (source_item_id is null and source_purchase_id is null and opening_id is not null))
);
alter table public.amazon_sale_acquisition_links enable row level security;
revoke all on public.amazon_sale_acquisition_links from public,anon,authenticated;
grant select,insert on public.amazon_sale_acquisition_links to service_role;
comment on table public.amazon_sale_acquisition_links is 'Verified accounting purchase/opening lot identity through immutable MF shipment allocations. Unknown original purchase condition remains unknown; listing/order condition is separate. No physical serial identity or new consumption. No FK to replaceable financial consumption row IDs.';

create function public.mbop_link_mf_acquisitions(p_ids uuid[],p_apply boolean default false) returns jsonb
language plpgsql security invoker set search_path=public as $$
declare c amazon_sales_cogs_consumption;i amazon_sales_order_items;o amazon_sales_orders;
 l amazon_mf_lots;mi amazon_mf_order_items;m amazon_merchant_inventory_lots;
 src purchase_items;po purchases;op amazon_mf_openings;acct amazon_mf_accounts;old amazon_sale_acquisition_links;
 target_id uuid;allocated integer;used integer;totalq integer;totalcost numeric;profit numeric;normalized text;
 status text;ev jsonb;source_id uuid;v_purchase_id uuid;v_opening_id uuid;source_cond text;
 linked integer:=0;noop integer:=0;units integer:=0;unknown_units integer:=0;opening_units integer:=0;alias_units integer:=0;
begin
 if p_ids is null or cardinality(p_ids)=0 or cardinality(p_ids)>1000 or cardinality(p_ids)<>(select count(distinct x) from unnest(p_ids) x) then raise exception 'Invalid bounded consumption identities';end if;
 if p_apply then
  perform set_config('lock_timeout','3s',true);
  lock table amazon_sale_acquisition_links,amazon_sales_cogs_consumption,purchase_items,amazon_merchant_inventory_lots,amazon_mf_lots in share row exclusive mode;
  lock table amazon_mf_shipment_allocations,amazon_mf_shipment_events,amazon_mf_order_items,amazon_mf_accounts,amazon_sales_order_items,amazon_sales_orders,amazon_sales_profitability,purchases,amazon_mf_openings,amazon_inventory_cogs_layers in share mode;
 end if;
 foreach target_id in array p_ids loop
  select * into strict c from amazon_sales_cogs_consumption where consumption_id=target_id;
  if c.source_reference_type<>'amazon_mf_lot' then raise exception 'Not immutable MF lot evidence';end if;
  select * into strict i from amazon_sales_order_items where amazon_order_id=c.amazon_order_id and amazon_order_item_id=c.amazon_order_item_id;
  select * into strict o from amazon_sales_orders where amazon_order_id=c.amazon_order_id;
  select * into strict l from amazon_mf_lots where id=c.source_reference_id::uuid;
  select * into strict acct from amazon_mf_accounts where id=l.account_id;
  select * into strict mi from amazon_mf_order_items where account_id=l.account_id and amazon_order_id=c.amazon_order_id and amazon_order_item_id=c.amazon_order_item_id;
  normalized=mbop_mf_condition(i.condition_id);
  if upper(coalesce(o.fulfillment_channel,'')) not in ('MFN','MERCHANT') or coalesce(o.is_replacement_order,false) or o.amazon_order_id like 'S01-%' or lower(o.order_status) like '%cancel%' or lower(o.order_status) like '%pending%'
    or not acct.configured or acct.marketplace_id is distinct from o.marketplace_id or mi.anomaly is not null
    or (mi.seller_sku,mi.asin,mi.condition) is distinct from (i.seller_sku,i.asin,normalized)
    or c.seller_sku is distinct from i.seller_sku or c.asin is distinct from i.asin
    or l.asin is distinct from i.asin or l.condition is distinct from normalized or normalized='unknown'
    or c.quantity_consumed<=0 or c.unit_cogs is distinct from l.unit_cost or c.total_cogs is distinct from c.unit_cogs*c.quantity_consumed
    or l.acquired_at>o.purchase_date or l.stock_start_at>o.purchase_date or mi.shipped<i.quantity_shipped then raise exception 'MF sale/lot identity, chronology or cost mismatch';end if;
  select coalesce(sum(a.quantity),0) into allocated from amazon_mf_shipment_allocations a join amazon_mf_shipment_events e on e.id=a.event_id where e.order_item_id=mi.id and a.lot_id=l.id;
  select coalesce(sum(quantity),0) into used from amazon_mf_shipment_allocations where lot_id=l.id;
  if allocated<>c.quantity_consumed or used>l.quantity then raise exception 'Immutable shipment quantity mismatch';end if;
  select coalesce(sum(quantity_consumed),0),coalesce(sum(total_cogs),0) into totalq,totalcost from amazon_sales_cogs_consumption where amazon_order_id=c.amazon_order_id and amazon_order_item_id=c.amazon_order_item_id;
  select cogs into strict profit from amazon_sales_profitability where amazon_order_id=c.amazon_order_id and amazon_order_item_id=c.amazon_order_item_id;
  if totalq<>i.quantity_shipped or profit is null or abs(profit-totalcost)>.01 then raise exception 'Recognized sale cost/quantity changed';end if;
  source_id=null;v_purchase_id=null;v_opening_id=null;source_cond=null;
  if l.listing_lot_id is not null then
   select * into strict m from amazon_merchant_inventory_lots where id=l.listing_lot_id;
   select * into strict src from purchase_items where item_id=m.source_item_id;
   select * into strict po from purchases where purchase_id=src.purchase_id;
   if m.asin is distinct from l.asin or not coalesce((m.condition=l.condition or (mbop_mf_condition(m.condition)='unknown' and m.listing_condition_evidence->>'source'='exact_export_and_complete_post_listing_mf_offer' and m.listing_condition_evidence->>'account_id'=l.account_id::text and m.listing_condition_evidence->>'marketplace_id'=o.marketplace_id and m.listing_condition_evidence->>'seller_sku'=l.seller_sku and m.listing_condition_evidence->>'asin'=l.asin and m.listing_condition_evidence->>'condition'=l.condition and (m.listing_condition_evidence->>'observed_at')::timestamptz>=m.listed_at and (m.listing_condition_evidence->>'offers_success_at')::timestamptz>=(m.listing_condition_evidence->>'observed_at')::timestamptz)),false) or m.unit_cost is distinct from l.unit_cost or src.asin is distinct from l.asin or src.unit_cost is distinct from l.unit_cost or coalesce(src.manual_split_child,false)
    or po.order_date::date>(o.purchase_date at time zone 'America/Los_Angeles')::date then raise exception 'Acquisition identity, date or cost mismatch';end if;
   select coalesce(sum(quantity),0) into used from amazon_merchant_inventory_lots where source_item_id=src.item_id;
   used=used+(select coalesce(sum(quantity_consumed),0) from amazon_sales_cogs_consumption where source_reference_type='purchase_item' and source_reference_id=src.item_id::text);
   used=used+(select coalesce(sum(quantity_assigned),0) from amazon_inventory_cogs_layers where active and ((source_reference_type='purchase_item' and source_reference_id=src.item_id) or raw_allocation_json->>'source_item_id'=src.item_id::text or (raw_allocation_json#>'{exact_unsold_receipt_revalidation,source_item_ids}') ? src.item_id::text));
   if used>src.quantity then raise exception 'Acquisition supply already allocated';end if;
   if src.unit_cost=0 and not(coalesce(src.manual_unit_cost_override,false) and length(trim(coalesce(src.notes,'')))>0) then raise exception 'Documented zero-cost provenance required';end if;
   source_cond=coalesce(src.condition,'unknown');
   if mbop_mf_condition(source_cond) not in ('unknown',l.condition) then raise exception 'Known acquisition condition mismatch';end if;
   status=case when mbop_mf_condition(source_cond)='unknown' then 'purchase_condition_unknown' else 'purchase_condition_matches' end;
   source_id=src.item_id;v_purchase_id=src.purchase_id;
   ev=jsonb_build_object('basis','immutable_mf_shipment_to_acquisition_lot','source_item_id',src.item_id,'merchant_lot_id',m.id,'allocation_id',m.allocation_id,'purchase_order_date',po.order_date,'source_quantity',src.quantity,'source_condition_preserved',true,'listing_condition_evidence',m.listing_condition_evidence);
  elsif l.opening_id is not null then
   select * into strict op from amazon_mf_openings where id=l.opening_id;
   if op.account_id is distinct from l.account_id or op.condition is distinct from l.condition or op.unit_cost is distinct from l.unit_cost or op.added_quantity<l.quantity or op.confirmed_at>o.purchase_date or length(trim(coalesce(op.notes,'')))=0 then raise exception 'Opening lot proof incomplete';end if;
   v_opening_id=op.id;status='documented_opening_condition';opening_units=opening_units+c.quantity_consumed;
   ev=jsonb_build_object('basis','documented_opening_lot_not_original_purchase_invoice','opening_id',op.id,'opening_confirmed_at',op.confirmed_at,'added_quantity',op.added_quantity,'original_purchase_not_reconstructed',true);
  else raise exception 'Return lot needs independent acquisition ancestry';end if;
  ev=ev||jsonb_build_object('sold_sku',i.seller_sku,'current_lot_sku',l.seller_sku,'account_id',l.account_id,'marketplace_id',o.marketplace_id,'asin',i.asin,'accounting_condition_basis','immutable_lot_and_exact_order_shipment','source_condition_is_not_inferred',true,'lot_acquired_at',l.acquired_at,'lot_stock_start_at',l.stock_start_at,'physical_serial_identity_claimed',false,'recognized_cost_preserved',true);
  if l.seller_sku is distinct from i.seller_sku then alias_units=alias_units+c.quantity_consumed;end if;
  if status='purchase_condition_unknown' then unknown_units=unknown_units+c.quantity_consumed;end if;
  select * into old from amazon_sale_acquisition_links where amazon_order_id=c.amazon_order_id and amazon_order_item_id=c.amazon_order_item_id and mf_lot_id=l.id;
  if found then
   if (old.source_item_id,old.source_purchase_id,old.opening_id,old.quantity,old.unit_cost,old.line_cost,old.accounting_condition) is distinct from (source_id,v_purchase_id,v_opening_id,c.quantity_consumed,c.unit_cogs,c.total_cogs,l.condition) then raise exception 'Prior link differs';end if;
   noop=noop+1;
  else
   if p_apply then insert into amazon_sale_acquisition_links(amazon_order_id,amazon_order_item_id,mf_lot_id,source_item_id,source_purchase_id,opening_id,quantity,unit_cost,line_cost,source_condition,accounting_condition,condition_status,evidence)
   values(c.amazon_order_id,c.amazon_order_item_id,l.id,source_id,v_purchase_id,v_opening_id,c.quantity_consumed,c.unit_cogs,c.total_cogs,source_cond,l.condition,status,ev);end if;
   linked=linked+1;
  end if;
  units=units+c.quantity_consumed;
 end loop;
 return jsonb_build_object('applied',p_apply,'new_links',linked,'existing_links',noop,'units',units,'purchase_condition_unknown_units',unknown_units,'documented_opening_units',opening_units,'historical_sku_alias_units',alias_units,'financial_or_physical_changes',false);
end $$;
revoke all on function public.mbop_link_mf_acquisitions(uuid[],boolean) from public,anon,authenticated;
grant execute on function public.mbop_link_mf_acquisitions(uuid[],boolean) to service_role;

create view public.vw_amazon_sale_acquisition_links with(security_invoker=true) as
 select l.*,case when l.source_item_id is not null then 'purchase_identity' else 'documented_opening_not_purchase_invoice' end source_kind,
 p.condition as current_purchase_condition,
 exists(select 1 from public.amazon_sales_cogs_consumption c where c.amazon_order_id=l.amazon_order_id and c.amazon_order_item_id=l.amazon_order_item_id and c.source_reference_type='amazon_mf_lot' and c.source_reference_id=l.mf_lot_id::text and c.quantity_consumed=l.quantity and c.unit_cogs=l.unit_cost and c.total_cogs=l.line_cost) as current_consumption_still_matches
 from public.amazon_sale_acquisition_links l left join public.purchase_items p on p.item_id=l.source_item_id;
revoke all on public.vw_amazon_sale_acquisition_links from public,anon,authenticated;
grant select on public.vw_amazon_sale_acquisition_links to service_role;

-- Isolate supply conflicts without altering source quantities or recognized costs.
create table public.amazon_acquisition_lineage_reviews (
 source_type text not null,source_reference_id uuid not null,reason_code text not null,
 observed_available integer not null,observed_consumed integer not null,status text not null default 'open' check(status in ('open','resolved')),
 evidence jsonb not null,recorded_at timestamptz not null default now(),primary key(source_type,source_reference_id,reason_code)
);
alter table public.amazon_acquisition_lineage_reviews enable row level security;
revoke all on public.amazon_acquisition_lineage_reviews from public,anon,authenticated;
grant select,insert on public.amazon_acquisition_lineage_reviews to service_role;
create function public.mbop_isolate_source_supply_conflicts(p_ids uuid[],p_apply boolean default false) returns jsonb
language plpgsql security invoker set search_path=public as $$
declare target_id uuid;s non_ebay_purchase_cogs_sources;capacity integer;used integer;prior amazon_acquisition_lineage_reviews;new_cases integer:=0;existing integer:=0;excess integer:=0;details jsonb;
begin
 if p_ids is null or cardinality(p_ids)=0 or cardinality(p_ids)>100 or cardinality(p_ids)<>(select count(distinct x) from unnest(p_ids) x) then raise exception 'Invalid bounded source identities';end if;
 if p_apply then lock table amazon_acquisition_lineage_reviews,non_ebay_purchase_cogs_sources,amazon_sales_cogs_consumption in share row exclusive mode;end if;
 foreach target_id in array p_ids loop
  select * into strict s from non_ebay_purchase_cogs_sources where non_ebay_purchase_cogs_source_id=target_id;
  capacity=case when s.received_by_prep_center_quantity is not null then greatest(s.received_by_prep_center_quantity,0) else greatest(coalesce(s.quantity,0)-coalesce(s.damaged_quantity,0),0) end;
  select coalesce(sum(quantity_consumed),0),jsonb_agg(jsonb_build_object('order_id',amazon_order_id,'item_id',amazon_order_item_id,'quantity',quantity_consumed) order by amazon_order_id,amazon_order_item_id) into used,details from amazon_sales_cogs_consumption where source_reference_type='non_ebay_purchase_cogs_source' and source_reference_id=target_id::text;
  if used<=capacity then raise exception 'No excess consumption to isolate';end if;
  select * into prior from amazon_acquisition_lineage_reviews where source_type='non_ebay_purchase_cogs_source' and source_reference_id=target_id and reason_code='consumption_exceeds_documented_supply';
  if found then
   if prior.observed_available<>capacity or prior.observed_consumed<>used then raise exception 'Supply conflict changed; renewed review required';end if;existing=existing+1;
  else
   if p_apply then insert into amazon_acquisition_lineage_reviews(source_type,source_reference_id,reason_code,observed_available,observed_consumed,evidence) values('non_ebay_purchase_cogs_source',target_id,'consumption_exceeds_documented_supply',capacity,used,jsonb_build_object('allocations',details,'source_quantity_not_changed',true,'recognized_cost_not_changed',true,'requires_original_receipt_or_proven_reallocation',true));end if;new_cases=new_cases+1;
  end if;excess=excess+used-capacity;
 end loop;
 return jsonb_build_object('applied',p_apply,'new_cases',new_cases,'existing_cases',existing,'excess_recorded_units',excess,'financial_or_physical_changes',false);
end $$;
revoke all on function public.mbop_isolate_source_supply_conflicts(uuid[],boolean) from public,anon,authenticated;
grant execute on function public.mbop_isolate_source_supply_conflicts(uuid[],boolean) to service_role;
