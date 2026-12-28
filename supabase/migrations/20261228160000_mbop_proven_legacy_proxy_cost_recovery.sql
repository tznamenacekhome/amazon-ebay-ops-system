-- Complete retained gross FIFO validation; no database or inventory writes.
create function public.mbop_validate_retained_fifo(p_sku text,p_asin text,p_demand_set_sha256 text) returns jsonb language plpgsql security invoker set search_path=public as $$
declare state jsonb;results jsonb;allocations jsonb;entry jsonb;event record;claim record;idx integer;balance integer;needed integer;take integer;allocation_key text;
begin
 if p_sku is null or p_asin is null or not exists(select 1 from amazon_acquisition_demand_sets where demand_set_sha256=p_demand_set_sha256) then raise exception 'Known bounded source identity required';end if;
  -- Complete retained purchase-date FIFO; no invented prior-year stock or return credits.
  if exists(select 1 from amazon_reported_acquisition_lots x where x.seller_sku=p_sku and x.asin=p_asin and (x.purchase_date is null or x.listed_date is null or x.purchase_date<'2024-01-01' or x.listed_date<'2024-01-01' or x.unit_cost is null or x.unit_cost<=0 or x.initial_quantity<=0 or x.remaining_quantity<0 or x.remaining_quantity>x.initial_quantity))
   or exists(select 1 from amazon_reported_acquisition_lots x where x.seller_sku=p_sku and x.asin=p_asin group by x.purchase_date having count(*)>1) then raise exception 'FIFO history incomplete or same-day source ordering ambiguous';end if;
  if exists(select 1 from amazon_acquisition_demand_sets x where x.demand_set_sha256=p_demand_set_sha256 and x.signature_count<>(select count(*) from amazon_acquisition_reported_demands y where y.demand_set_sha256=x.demand_set_sha256)) or exists(select 1 from amazon_acquisition_lot_reports x where x.source_row_count<>(select count(*) from amazon_reported_acquisition_lots y where y.report_sha256=x.report_sha256)) then raise exception 'Incomplete source evidence import';end if;
  if exists(select 1 from amazon_sales_cogs_consumption x left join vw_mbop_acquisition_source_fingerprints f on f.source_kind=x.source_reference_type and f.source_id::text=x.source_reference_id where x.seller_sku=p_sku and x.asin=p_asin and x.source_reference_type in ('purchase_item','non_ebay_purchase_cogs_source') and (f.source_id is null or (select count(*) from amazon_reported_acquisition_lots z where (z.asin,z.purchase_date,z.unit_cost,z.supplier_norm,z.initial_quantity::numeric)=(f.asin,f.purchase_date,f.unit_cost,f.supplier_norm,f.source_quantity))<>1 or not exists(select 1 from amazon_reported_acquisition_lots z where (z.asin,z.purchase_date,z.unit_cost,z.supplier_norm,z.initial_quantity::numeric)=(f.asin,f.purchase_date,f.unit_cost,f.supplier_norm,f.source_quantity) and z.seller_sku=p_sku))) then raise exception 'Prior actual source lacks unique SKU bridge';end if;
  select jsonb_agg(to_jsonb(x)||jsonb_build_object('balance',x.initial_quantity) order by x.purchase_date,x.listed_date,x.source_row) into state from amazon_reported_acquisition_lots x where x.seller_sku=p_sku and x.asin=p_asin;
  results='{}'::jsonb;
  for event in
   with canonical as(
    select z.amazon_order_id,least((b.purchase_date at time zone 'America/Los_Angeles')::date,(select min(zx.sale_day) from amazon_acquisition_reported_demands zx where zx.demand_set_sha256=p_demand_set_sha256 and zx.amazon_order_id=z.amazon_order_id and zx.seller_sku=p_sku and zx.asin=p_asin and zx.quantity>0)) sale_date,sum(z.quantity_shipped)::integer q,count(*) lines
    from amazon_sales_order_items z join amazon_sales_orders b using(amazon_order_id) where z.seller_sku=p_sku and z.asin=p_asin and z.quantity_shipped>0 and upper(b.fulfillment_channel) in ('AFN','AMAZON') group by 1,2
   ),reported as(select order_id amazon_order_id,least(source_order_date::date,(select min(zx.sale_day) from amazon_acquisition_reported_demands zx where zx.demand_set_sha256=p_demand_set_sha256 and zx.amazon_order_id=h.order_id and zx.seller_sku=p_sku and zx.asin=p_asin and zx.quantity>0)) sale_date,sum(quantity)::integer q,count(*) lines from vw_inventorylab_reported_sales h where seller_sku=p_sku and asin=p_asin and upper(channel) in ('FBA','AFN','AMAZON') group by 1,2)
   select * from canonical union all select * from reported order by sale_date,amazon_order_id
  loop
   -- Every observing file must provide the same complete positive shipped quantity.
   if not exists(select 1 from amazon_acquisition_reported_demands z where z.demand_set_sha256=p_demand_set_sha256 and z.amazon_order_id=event.amazon_order_id and z.seller_sku=p_sku and z.asin=p_asin and z.quantity>0)
    or exists(select 1 from amazon_acquisition_reported_demands z cross join lateral jsonb_array_elements(z.source_refs) ref where z.demand_set_sha256=p_demand_set_sha256 and z.amazon_order_id=event.amazon_order_id and z.seller_sku=p_sku and z.asin=p_asin and z.quantity>0 group by ref->>'report_sha256' having sum(z.quantity)<>event.q) then raise exception 'FIFO quantity control missing/conflicting';end if;
   needed=event.q;allocations='{}'::jsonb;
   for idx in 0..jsonb_array_length(state)-1 loop
    entry=state->idx;balance=(entry->>'balance')::integer;
    if balance>0 and (entry->>'purchase_date')::date<event.sale_date and (entry->>'listed_date')::date<event.sale_date and ((entry->>'archived_date') is null or event.sale_date<(entry->>'archived_date')::date) then
     take=least(balance,needed);allocation_key=(entry->>'report_sha256')||':'||(entry->>'source_row');allocations=jsonb_set(allocations,array[allocation_key],to_jsonb(coalesce((allocations->>allocation_key)::integer,0)+take),true);state=jsonb_set(state,array[idx::text,'balance'],to_jsonb(balance-take));needed=needed-take;

     exit when needed=0;
    end if;
   end loop;
   if needed<>0 then raise exception 'FIFO presale supply shortage';end if;
   for claim in
    with actual as(
     select x.amazon_order_item_id,z.report_sha256,z.source_row,sum(x.quantity_consumed)::integer q from amazon_sales_cogs_consumption x join vw_mbop_acquisition_source_fingerprints f on f.source_kind=x.source_reference_type and f.source_id::text=x.source_reference_id join amazon_reported_acquisition_lots z on (z.asin,z.purchase_date,z.unit_cost,z.supplier_norm,z.initial_quantity::numeric)=(f.asin,f.purchase_date,f.unit_cost,f.supplier_norm,f.source_quantity) where x.amazon_order_id=event.amazon_order_id and x.seller_sku=p_sku and x.asin=p_asin and z.seller_sku=p_sku group by 1,2,3
    ), proofs as(
     select * from actual union all select x.amazon_order_item_id,x.report_sha256,x.source_row,x.quantity from amazon_fba_purchase_lot_links x join amazon_reported_acquisition_lots z using(report_sha256,source_row) where x.amazon_order_id=event.amazon_order_id and z.seller_sku=p_sku and z.asin=p_asin
     union all select x.amazon_order_item_id,x.report_sha256,x.source_row,x.quantity from vw_amazon_reported_sale_lot_links x where x.amazon_order_id=event.amazon_order_id and x.seller_sku=p_sku and x.asin=p_asin
    ),dedup as(select amazon_order_item_id,report_sha256,source_row,max(q) q from proofs group by 1,2,3)
    select report_sha256,source_row,sum(q)::integer q from dedup group by 1,2
   loop
    if claim.q>coalesce((allocations->>(claim.report_sha256||':'||claim.source_row::text))::integer,0) then raise exception 'Prior actual/verified allocation disagrees with FIFO';end if;
   end loop;
   results=jsonb_set(results,array[event.amazon_order_id],jsonb_build_object('quantity',event.q,'lines',event.lines,'sale_date',event.sale_date,'allocations',allocations),true);
  end loop;
  if exists(select 1 from jsonb_array_elements(state) z where (z->>'balance')::integer<>(z->>'remaining_quantity')::integer) then raise exception 'FIFO closing/return/movement evidence incomplete';end if;
  -- Orphan positive exported demand cannot disappear from source capacity.
  if exists(select 1 from amazon_acquisition_reported_demands z where z.demand_set_sha256=p_demand_set_sha256 and z.seller_sku=p_sku and z.asin=p_asin and z.quantity>0 and not exists(select 1 from amazon_sales_order_items zi join amazon_sales_orders zo using(amazon_order_id) where zi.amazon_order_id=z.amazon_order_id and zi.seller_sku=p_sku and zi.asin=p_asin and zi.quantity_shipped>0 and upper(zo.fulfillment_channel) in ('AFN','AMAZON')) and not exists(select 1 from vw_inventorylab_reported_sales h where h.order_id=z.amazon_order_id and h.seller_sku=p_sku and h.asin=p_asin and upper(h.channel) in ('FBA','AFN','AMAZON'))) then raise exception 'Unresolved exported gross demand';end if;

 return jsonb_build_object('orders',results,'quantity_closed',true);
end $$;
revoke all on function public.mbop_validate_retained_fifo(text,text,text) from public,anon,authenticated;grant execute on function public.mbop_validate_retained_fifo(text,text,text) to service_role;

-- Narrow correction of a future opening-valuation proxy, never a manual/FIFO cost.
create table public.amazon_proxy_cost_reconciliations(
 id uuid primary key default gen_random_uuid(),amazon_order_id text not null,amazon_order_item_id text not null,
 source_item_id uuid not null references public.purchase_items(item_id),report_sha256 text not null,source_row integer not null,
 old_cost numeric not null,new_cost numeric not null check(new_cost>0),before_profitability jsonb not null,before_consumption jsonb not null,evidence jsonb not null,applied_at timestamptz not null default now(),
 unique(amazon_order_id,amazon_order_item_id),foreign key(report_sha256,source_row) references public.amazon_reported_acquisition_lots);
create function public.mbop_reconcile_pre_snapshot_proxy_costs(p_records jsonb,p_apply boolean default false) returns jsonb language plpgsql security invoker set search_path=public as $$
declare r jsonb;pr amazon_sales_profitability;c amazon_sales_cogs_consumption;i amazon_sales_order_items;o amazon_sales_orders;src purchase_items;po purchases;
 l amazon_reported_acquisition_lots;v inventorylab_inventory_valuation_snapshots;d amazon_acquisition_reported_demands;prior amazon_proxy_cost_reconciliations;
 state jsonb;entry jsonb;event record;idx integer;needed integer;take integer;balance integer;target_seen boolean;source_count integer;lot_count integer;used integer;held integer;mf integer;
 source_supplier text;new_cost numeric;old_total numeric:=0;new_total numeric:=0;applied integer:=0;existing integer:=0;sale_day date;fifo jsonb;target jsonb;allocations jsonb;claim record;allocation_key text;
begin
 if p_records is null or jsonb_typeof(p_records)<>'array' or jsonb_array_length(p_records)<1 or jsonb_array_length(p_records)>100 then raise exception 'Invalid bounded correction manifest';end if;
 if p_apply then
  perform set_config('lock_timeout','3s',true);
  lock table amazon_proxy_cost_reconciliations,amazon_sales_profitability,amazon_sales_cogs_consumption in share row exclusive mode;
  lock table purchase_items,purchases,non_ebay_purchase_cogs_sources,amazon_sales_order_items,amazon_sales_orders,inventorylab_inventory_valuation_snapshots,amazon_reported_acquisition_lots,amazon_acquisition_lot_reports,amazon_acquisition_reported_demands,amazon_acquisition_demand_sets,amazon_inventory_cogs_layers,amazon_merchant_inventory_lots,amazon_fba_purchase_lot_links,amazon_reported_sale_lot_links,amazon_acquisition_lot_source_matches,amazon_inventorylab_sale_costs in share mode;
 end if;
 for r in select * from jsonb_array_elements(p_records) loop
  select * into strict pr from amazon_sales_profitability where amazon_order_id=r->>'order_id' and amazon_order_item_id=r->>'item_id';
  select * into strict i from amazon_sales_order_items where amazon_order_id=pr.amazon_order_id and amazon_order_item_id=pr.amazon_order_item_id;
  select * into strict o from amazon_sales_orders where amazon_order_id=pr.amazon_order_id;
  select * into strict c from amazon_sales_cogs_consumption where amazon_order_id=pr.amazon_order_id and amazon_order_item_id=pr.amazon_order_item_id;
  select * into strict src from purchase_items where item_id=(r->>'source_item_id')::uuid;
  select * into strict po from purchases where purchase_id=src.purchase_id;
  select * into strict l from amazon_reported_acquisition_lots where report_sha256=r->>'report_sha256' and source_row=(r->>'source_row')::integer;
  select * into strict d from amazon_acquisition_reported_demands where demand_set_sha256=r->>'demand_set_sha256' and signature_sha256=r->>'signature_sha256';
  new_cost=src.unit_cost;source_supplier=regexp_replace(lower(coalesce(po.supplier,'')),'[^a-z0-9]','','g');sale_day=(o.purchase_date at time zone 'America/Los_Angeles')::date;
  if o.marketplace_id is distinct from 'ATVPDKIKX0DER' or o.order_total_currency is distinct from 'USD' or upper(coalesce(o.fulfillment_channel,'')) not in ('AFN','AMAZON') or coalesce(o.is_replacement_order,false) or o.amazon_order_id like 'S01-%' or lower(coalesce(o.order_status,'')) like '%cancel%' or lower(coalesce(o.order_status,'')) like '%pending%'
   or i.quantity_shipped is distinct from 1 or pr.quantity is distinct from 1 or c.quantity_consumed is distinct from 1 or (pr.seller_sku,pr.asin) is distinct from (i.seller_sku,i.asin) or (c.seller_sku,c.asin) is distinct from (i.seller_sku,i.asin) or (l.seller_sku,l.asin) is distinct from (i.seller_sku,i.asin) or src.asin is distinct from i.asin
   or new_cost is null or new_cost<=0 or mbop_mf_condition(src.condition)<>'new' or mbop_mf_condition(coalesce(i.condition_id,'unknown')) not in ('new','unknown') or coalesce(src.manual_unit_cost_override,false) or coalesce(src.manual_split_child,false) or exists(select 1 from purchase_items child where child.manual_split_parent_item_id=src.item_id) or lower(coalesce(src.current_status,'')) in ('cancelled','canceled','refunded')
   then raise exception 'Exact ordinary USD FBA identity/source required';end if;
  if exists(select 1 from amazon_sales_order_items x where x.amazon_order_item_id=i.amazon_order_item_id and x.amazon_order_id<>i.amazon_order_id) then raise exception 'Operational item identity is not globally unique';end if;
  if (d.amazon_order_id,d.seller_sku,d.asin,d.quantity,d.line_cost,d.supplier_norm) is distinct from (pr.amazon_order_id,i.seller_sku,i.asin,1,new_cost,source_supplier) or d.multiplicity<>1 or (select count(*) from amazon_acquisition_reported_demands x where x.demand_set_sha256=d.demand_set_sha256 and x.amazon_order_id=d.amazon_order_id and x.seller_sku=d.seller_sku and x.asin=d.asin and x.quantity>0)<>1 then raise exception 'Exact unique historical export cost required';end if;
  if source_supplier='' or source_supplier is distinct from l.supplier_norm or l.purchase_date is distinct from po.order_date::date or l.unit_cost is distinct from new_cost or l.initial_quantity is distinct from src.quantity or l.remaining_quantity<0 or l.remaining_quantity>l.initial_quantity or l.purchase_date>=least(sale_day,d.sale_day) or l.listed_date>=least(sale_day,d.sale_day) or l.listed_date is null or (l.archived_date is not null and least(sale_day,d.sale_day)>=l.archived_date) then raise exception 'Dated source and lot disagree';end if;
  -- This legacy input is a retained cost log, not an asserted supplier payment receipt.
  if nullif(btrim(po.raw_import_json->>'Order Number'),'') is null or btrim(po.raw_import_json->>'Order Number') is distinct from btrim(po.supplier_order_id) or btrim(po.raw_import_json->>'ASIN') is distinct from src.asin
   or regexp_replace(lower(coalesce(po.raw_import_json->>'Supplier','')),'[^a-z0-9]','','g') is distinct from source_supplier
   or nullif(regexp_replace(po.raw_import_json->>'QTY','[^0-9.-]','','g'),'')::numeric is distinct from src.quantity::numeric
   or nullif(regexp_replace(po.raw_import_json->>'Cost','[^0-9.-]','','g'),'')::numeric is distinct from new_cost
   or nullif(regexp_replace(po.raw_import_json->>'Total','[^0-9.-]','','g'),'')::numeric is distinct from new_cost*src.quantity
   or to_date(po.raw_import_json->>'Purchased Date','MM/DD/YYYY') is distinct from po.order_date::date then raise exception 'Original acquisition cost-log money/identity mismatch';end if;
  select count(*) into source_count from vw_mbop_acquisition_source_fingerprints f where (f.asin,f.purchase_date,f.unit_cost,f.supplier_norm,f.source_quantity)=(src.asin,po.order_date::date,new_cost,source_supplier,src.quantity::numeric);
  select count(*) into lot_count from amazon_reported_acquisition_lots x where (x.asin,x.purchase_date,x.unit_cost,x.supplier_norm,x.initial_quantity)=(src.asin,po.order_date::date,new_cost,source_supplier,src.quantity);
  if source_count<>1 or lot_count<>1 then raise exception 'Global source/lot fingerprint not unique';end if;
  select coalesce(sum(quantity_assigned),0) into held from amazon_inventory_cogs_layers x where active and ((source_reference_type='purchase_item' and source_reference_id=src.item_id) or raw_allocation_json->>'source_item_id'=src.item_id::text or (raw_allocation_json#>'{exact_unsold_receipt_revalidation,source_item_ids}') ? src.item_id::text);
  select coalesce(sum(quantity),0) into mf from amazon_merchant_inventory_lots where source_item_id=src.item_id;
  if held>l.remaining_quantity or mf<>0 then raise exception 'Owned/MF source quantity conflict';end if;
  -- Existing actual consumption and evidence are the same units, not additive claims.
  with claims as(
   select amazon_order_id,amazon_order_item_id,sum(quantity_consumed)::integer q from amazon_sales_cogs_consumption where source_reference_type='purchase_item' and source_reference_id=src.item_id::text group by 1,2
   union all select amazon_order_id,amazon_order_item_id,quantity from amazon_fba_purchase_lot_links where source_item_id=src.item_id
   union all select amazon_order_id,amazon_order_item_id,quantity from vw_amazon_reported_lot_source_links where matched_purchase_item_id=src.item_id
   union all select x->>'order_id',x->>'item_id',1 from jsonb_array_elements(p_records) x where x->>'source_item_id'=src.item_id::text
  ), distinct_claims as(select amazon_order_id,amazon_order_item_id,max(q) q from claims group by 1,2) select coalesce(sum(q),0) into used from distinct_claims;
  if used+l.remaining_quantity<>src.quantity then raise exception 'Whole-source quantity closure missing; do not split the source batch';end if;
  if exists(select 1 from amazon_sales_cogs_consumption x where x.source_reference_type='purchase_item' and x.source_reference_id=src.item_id::text and ((x.seller_sku,x.asin) is distinct from (i.seller_sku,i.asin) or x.unit_cogs is distinct from new_cost or x.total_cogs is distinct from x.unit_cogs*x.quantity_consumed)) then raise exception 'Competing source consumption';end if;
  fifo=mbop_validate_retained_fifo(i.seller_sku,i.asin,d.demand_set_sha256);target=fifo->'orders'->pr.amazon_order_id;
  if target is null or (target->>'quantity')::integer is distinct from 1 or (target->>'lines')::integer is distinct from 1 or (target->'allocations'->>(l.report_sha256||':'||l.source_row::text))::integer is distinct from 1 or (select count(*) from jsonb_each(target->'allocations'))<>1 then raise exception 'FIFO does not uniquely select proposed invoice lot';end if;
  select * into prior from amazon_proxy_cost_reconciliations x where x.amazon_order_id=pr.amazon_order_id and x.amazon_order_item_id=pr.amazon_order_item_id;
  if found then
   if prior.source_item_id<>src.item_id or prior.new_cost<>new_cost or pr.cogs<>new_cost or pr.cogs_source<>'mbop_fifo' or c.source_reference_type<>'purchase_item' or c.source_reference_id<>src.item_id::text or c.cost_source<>'mbop_fifo' or c.unit_cogs<>new_cost or c.total_cogs<>new_cost then raise exception 'Applied correction drift';end if;existing=existing+1;continue;
  end if;
  select * into strict v from inventorylab_inventory_valuation_snapshots where inventorylab_inventory_valuation_snapshot_id=c.source_reference_id::uuid;
  if sale_day>='2026-05-26' or v.source_file is distinct from 'docs/Inventory Valuation 5-26-26 0_0.csv' or v.seller_sku is distinct from i.seller_sku or c.source_reference_type<>'inventorylab_legacy_valuation' or c.cost_source<>'inventorylab_legacy' or pr.cogs_source<>'inventorylab_legacy' or c.unit_cogs is distinct from v.cost_per_unit or c.total_cogs is distinct from c.unit_cogs or pr.cogs is distinct from c.total_cogs or pr.cogs is distinct from (r->>'expected_old_cost')::numeric then raise exception 'Only exact pre-snapshot legacy proxies may be replaced';end if;
  if exists(select 1 from amazon_inventorylab_sale_costs e where e.amazon_order_id=pr.amazon_order_id and e.amazon_order_item_id=pr.amazon_order_item_id and e.line_cost<>new_cost) then raise exception 'Conflicting protected historical cost';end if;
  if pr.data_status='complete' and (pr.sale_price is null or pr.amazon_fees_excluding_fulfillment is null or pr.fulfillment_cost is null or pr.net_profit is distinct from round(pr.sale_price-pr.amazon_fees_excluding_fulfillment-pr.fulfillment_cost-pr.cogs,2)) then raise exception 'Existing financial projection needs separate review';end if;
  if p_apply then
   insert into amazon_proxy_cost_reconciliations(amazon_order_id,amazon_order_item_id,source_item_id,report_sha256,source_row,old_cost,new_cost,before_profitability,before_consumption,evidence) values(pr.amazon_order_id,pr.amazon_order_item_id,src.item_id,l.report_sha256,l.source_row,pr.cogs,new_cost,to_jsonb(pr),to_jsonb(c),jsonb_build_object('basis','retained_acquisition_cost_log_and_exact_IL_sale_and_unique_FIFO_lot','demand_set_sha256',d.demand_set_sha256,'signature_sha256',d.signature_sha256,'original_source_quantity',src.quantity,'original_source_unit_cost',src.unit_cost,'original_source_total',new_cost*src.quantity,'original_source_order_reference',po.supplier_order_id,'whole_source_closed',true,'all_retained_gross_FIFO_and_per_lot_closing_validated',true,'physical_quantity_unchanged',true,'supplier_payment_receipt_claimed',false,'tax_completeness_claimed',false));
   update amazon_sales_cogs_consumption set unit_cogs=new_cost,total_cogs=new_cost,cost_source='mbop_fifo',source_reference_type='purchase_item',source_reference_id=src.item_id::text where consumption_id=c.consumption_id;
   update amazon_sales_profitability set cogs=new_cost,cogs_source='mbop_fifo',net_profit=case when pr.data_status='complete' then round(pr.sale_price-pr.amazon_fees_excluding_fulfillment-pr.fulfillment_cost-new_cost,2) else pr.net_profit end,roi=case when pr.data_status='complete' then case when new_cost+pr.fulfillment_cost>0 then round((pr.sale_price-pr.amazon_fees_excluding_fulfillment-pr.fulfillment_cost-new_cost)/(new_cost+pr.fulfillment_cost),4) else null end else pr.roi end where amazon_order_id=pr.amazon_order_id and amazon_order_item_id=pr.amazon_order_item_id;
  end if;
  applied=applied+1;old_total=old_total+pr.cogs;new_total=new_total+new_cost;
 end loop;
 return jsonb_build_object('applied',p_apply,'new_corrections',applied,'existing_corrections',existing,'old_cost',old_total,'new_cost',new_total,'cost_delta',new_total-old_total,'physical_quantity_changes',false);
end $$;
alter table public.amazon_proxy_cost_reconciliations enable row level security;
revoke all on public.amazon_proxy_cost_reconciliations from public,anon,authenticated;grant select,insert on public.amazon_proxy_cost_reconciliations to service_role;
revoke all on function public.mbop_reconcile_pre_snapshot_proxy_costs(jsonb,boolean) from public,anon,authenticated;grant execute on function public.mbop_reconcile_pre_snapshot_proxy_costs(jsonb,boolean) to service_role;
