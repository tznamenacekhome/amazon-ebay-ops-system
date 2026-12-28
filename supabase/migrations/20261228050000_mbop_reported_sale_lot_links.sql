-- Provider-reported dated acquisition evidence; never canonical source fabrication.
create table public.amazon_acquisition_demand_sets(demand_set_sha256 text primary key check(demand_set_sha256 ~ '^[0-9a-f]{64}$'),source_files jsonb not null,signature_count integer not null check(signature_count>0),created_at timestamptz not null default now());
create table public.amazon_acquisition_reported_demands(
 demand_set_sha256 text not null references public.amazon_acquisition_demand_sets,signature_sha256 text not null,
 amazon_order_id text not null,seller_sku text not null,asin text not null,quantity integer not null,line_cost numeric,supplier_norm text not null,sale_day date not null,multiplicity integer not null check(multiplicity>0),raw_source jsonb not null,source_refs jsonb not null,
 primary key(demand_set_sha256,signature_sha256),
 check(amazon_order_id=raw_source->>'order_id'),check(seller_sku=raw_source->>'seller_sku'),check(asin=raw_source->>'asin'),check(quantity=(raw_source->>'quantity')::integer),
 check(line_cost is not distinct from (raw_source->>'line_cost')::numeric),check(supplier_norm=raw_source->>'supplier_norm'),
 check(sale_day=to_date(split_part(raw_source->>'order_placed',' ',1),'MM/DD/YYYY')));
create index acquisition_reported_demands_identity on public.amazon_acquisition_reported_demands(demand_set_sha256,seller_sku,asin,supplier_norm,sale_day);
create table public.amazon_reported_sale_lot_links(
 id uuid primary key default gen_random_uuid(),cohort text not null check(cohort in ('canonical','reported_only')),amazon_order_id text not null,amazon_order_item_id text not null default '',seller_sku text not null,asin text not null,
 report_sha256 text not null,source_row integer not null,demand_set_sha256 text not null,signature_sha256 text not null,quantity integer not null check(quantity>0),line_cost numeric not null check(line_cost>0),recorded_sale_condition text,
 source_condition text not null default 'unknown' check(source_condition='unknown'),evidence jsonb not null,verified_at timestamptz not null default now(),
 foreign key(report_sha256,source_row) references public.amazon_reported_acquisition_lots,
 foreign key(demand_set_sha256,signature_sha256) references public.amazon_acquisition_reported_demands,
 unique(cohort,amazon_order_id,amazon_order_item_id,seller_sku,asin),
 check((cohort='canonical' and amazon_order_item_id<>'') or (cohort='reported_only' and amazon_order_item_id='')));
comment on table public.amazon_reported_sale_lot_links is 'Dated provider acquisition-lot accounting evidence. Original purchase condition unknown; no fabricated canonical purchase/order-item IDs, new consumption, receipt certification or changed cost/stock.';
create function public.mbop_link_reported_sale_lots(p_pairs jsonb,p_apply boolean default false) returns jsonb language plpgsql security invoker set search_path=public as $$
declare p jsonb;d amazon_acquisition_reported_demands;l amazon_reported_acquisition_lots;i amazon_sales_order_items;o amazon_sales_orders;prior amazon_reported_sale_lot_links;
 v_cohort text;item_key text;sale_date date;sale_condition text;cost numeric;q integer;n integer;worst integer;linked integer;src record;source_count integer;used integer;held integer;mf integer;added integer:=0;existing integer:=0;units integer:=0;
begin
 if p_pairs is null or jsonb_typeof(p_pairs)<>'array' or jsonb_array_length(p_pairs)<1 or jsonb_array_length(p_pairs)>100 then raise exception 'Invalid bounded reported-lot manifest';end if;
 if p_apply then
  perform set_config('lock_timeout','3s',true);
  lock table amazon_reported_sale_lot_links in share row exclusive mode;
  lock table amazon_acquisition_reported_demands,amazon_acquisition_demand_sets,amazon_reported_acquisition_lots,amazon_acquisition_lot_reports,amazon_sales_orders,amazon_sales_order_items,amazon_sales_profitability,amazon_sales_cogs_consumption,purchase_items,purchases,non_ebay_purchase_cogs_sources,amazon_inventory_cogs_layers,amazon_merchant_inventory_lots,amazon_fba_purchase_lot_links in share mode;
 end if;
 for p in select * from jsonb_array_elements(p_pairs) loop
  select null::text source_kind,null::uuid source_id into src;
  select * into strict d from amazon_acquisition_reported_demands where demand_set_sha256=p->>'demand_set_sha256' and signature_sha256=p->>'signature_sha256';
  select * into strict l from amazon_reported_acquisition_lots where report_sha256=p->>'report_sha256' and source_row=(p->>'source_row')::integer;
  v_cohort=p->>'cohort';item_key=coalesce(p->>'amazon_order_item_id','');sale_condition=null;
  if v_cohort='canonical' then
   select * into strict o from amazon_sales_orders where amazon_order_id=d.amazon_order_id;
   select * into strict i from amazon_sales_order_items where amazon_order_id=d.amazon_order_id and amazon_order_item_id=item_key;
   select cogs into strict cost from amazon_sales_profitability where amazon_order_id=d.amazon_order_id and amazon_order_item_id=item_key;
   q=i.quantity_shipped;sale_date=least(d.sale_day,(o.purchase_date at time zone 'America/Los_Angeles')::date);sale_condition=i.condition_id;
   if upper(coalesce(o.fulfillment_channel,'')) not in ('AMAZON','AFN') or not coalesce((o.marketplace_id='ATVPDKIKX0DER' or (o.marketplace_id is null and o.sales_channel='Amazon.com' and o.source='amazon_spapi_report_GET_FLAT_FILE_ALL_ORDERS_DATA_BY_ORDER_DATE_GENERAL')),false) or coalesce(o.is_replacement_order,false) or o.amazon_order_id like 'S01-%' or o.order_status is null or lower(o.order_status) like '%cancel%' or lower(o.order_status) like '%pending%' or (i.seller_sku,i.asin) is distinct from (d.seller_sku,d.asin) then raise exception 'Canonical sale identity/status mismatch';end if;
   if exists(select 1 from amazon_fba_purchase_lot_links x where x.amazon_order_id=d.amazon_order_id and x.amazon_order_item_id=item_key) then raise exception 'Already has stronger canonical purchase link';end if;
  elsif v_cohort='reported_only' and item_key='' then
   select quantity,reported_cogs,least(source_order_date::date,d.sale_day) into strict q,cost,sale_date from vw_inventorylab_reported_sales where order_id=d.amazon_order_id and seller_sku=d.seller_sku and asin=d.asin and upper(channel) in ('FBA','AFN','AMAZON');
   if exists(select 1 from amazon_sales_orders x where x.amazon_order_id=d.amazon_order_id) then raise exception 'Canonical overlap must not be counted as reported-only';end if;
  else raise exception 'Invalid sale cohort';end if;
  if cost is null or q is null or q<=0 or q<>d.quantity or abs(cost-d.line_cost)>.01 or d.line_cost is null or d.line_cost<=0 or d.multiplicity<>1 then raise exception 'Exact positive recognized sale cost/quantity required';end if;
  if (l.seller_sku,l.asin,l.supplier_norm) is distinct from (d.seller_sku,d.asin,d.supplier_norm) or l.supplier_norm='' or l.purchase_date is null or l.listed_date is null or l.purchase_date<'2024-01-01' or l.listed_date<'2024-01-01' or l.purchase_date>=sale_date or l.listed_date>=sale_date or (l.archived_date is not null and sale_date>=l.archived_date) or l.initial_quantity<=0 or l.remaining_quantity<0 or l.remaining_quantity>l.initial_quantity or l.unit_cost is null or l.unit_cost<=0 or abs(l.unit_cost*q-cost)>.01 then raise exception 'Provider lot identity, dates or cost mismatch';end if;
  if exists(select 1 from amazon_acquisition_demand_sets x where x.demand_set_sha256=d.demand_set_sha256 and x.signature_count<>(select count(*) from amazon_acquisition_reported_demands z where z.demand_set_sha256=x.demand_set_sha256)) or exists(select 1 from amazon_acquisition_lot_reports x where x.source_row_count<>(select count(*) from amazon_reported_acquisition_lots z where z.report_sha256=x.report_sha256)) then raise exception 'Incomplete source provenance';end if;
  if exists(select 1 from amazon_reported_acquisition_lots x where x.seller_sku=l.seller_sku and x.asin=l.asin and (x.unit_cost is null or x.unit_cost<=0 or x.initial_quantity<=0 or x.remaining_quantity<0 or x.remaining_quantity>x.initial_quantity or x.listed_date is null or x.purchase_date is null)) or exists(select 1 from amazon_acquisition_reported_demands x where x.demand_set_sha256=d.demand_set_sha256 and x.seller_sku=d.seller_sku and x.asin=d.asin and x.quantity>0 and coalesce(x.line_cost,0)<=0) then raise exception 'Incomplete/invalid SKU lot or cost history';end if;
  select count(*) into n from amazon_acquisition_reported_demands x where x.demand_set_sha256=d.demand_set_sha256 and x.amazon_order_id=d.amazon_order_id and x.seller_sku=d.seller_sku and x.asin=d.asin;
  if n<>1 then raise exception 'Conflicting or partial exported sale identity';end if;
  select count(*) into n from amazon_reported_acquisition_lots x where x.seller_sku=d.seller_sku and x.asin=d.asin and x.supplier_norm=d.supplier_norm and x.purchase_date<sale_date and x.listed_date<sale_date and (x.archived_date is null or sale_date<x.archived_date) and x.initial_quantity>0 and x.remaining_quantity between 0 and x.initial_quantity and abs(x.unit_cost*q-cost)<=.01;
  if n<>1 then raise exception 'Provider acquisition lot not unique';end if;
  select coalesce(sum(x.quantity*x.multiplicity),0) into worst from amazon_acquisition_reported_demands x where x.demand_set_sha256=d.demand_set_sha256 and x.seller_sku=l.seller_sku and x.asin=l.asin and x.supplier_norm=l.supplier_norm and x.quantity>0 and x.line_cost>0 and abs(l.unit_cost*x.quantity-x.line_cost)<=.01 and l.purchase_date<x.sale_day and l.listed_date<x.sale_day and (l.archived_date is null or x.sale_day<l.archived_date);
  if worst>l.initial_quantity-l.remaining_quantity or worst<q then raise exception 'All-year worst-case lot capacity conflict';end if;
  select count(*) into source_count from vw_mbop_acquisition_source_fingerprints f where (f.asin,f.purchase_date,f.unit_cost,f.supplier_norm,f.source_quantity)=(l.asin,l.purchase_date,l.unit_cost,l.supplier_norm,l.initial_quantity::numeric);
  if source_count>1 then raise exception 'Ambiguous canonical purchase-source fingerprint';end if;
  if source_count=1 then
   select * into strict src from vw_mbop_acquisition_source_fingerprints f where (f.asin,f.purchase_date,f.unit_cost,f.supplier_norm,f.source_quantity)=(l.asin,l.purchase_date,l.unit_cost,l.supplier_norm,l.initial_quantity::numeric);
   select coalesce(sum(quantity_consumed),0) into used from amazon_sales_cogs_consumption x where x.source_reference_type=src.source_kind and x.source_reference_id=src.source_id::text;
   select coalesce(sum(quantity_assigned),0) into held from amazon_inventory_cogs_layers x where x.active and ((x.source_reference_type=src.source_kind and x.source_reference_id=src.source_id) or x.raw_allocation_json->>'source_item_id'=src.source_id::text or (x.raw_allocation_json#>'{exact_unsold_receipt_revalidation,source_item_ids}') ? src.source_id::text);
   select coalesce(sum(quantity),0) into mf from amazon_merchant_inventory_lots where source_item_id=src.source_id;
   if exists(select 1 from amazon_sales_cogs_consumption x where x.source_reference_type=src.source_kind and x.source_reference_id=src.source_id::text and not exists(select 1 from amazon_acquisition_reported_demands z where z.demand_set_sha256=d.demand_set_sha256 and z.amazon_order_id=x.amazon_order_id and z.seller_sku=x.seller_sku and z.asin=x.asin and z.supplier_norm=l.supplier_norm and z.quantity>0 and abs(z.line_cost-l.unit_cost*z.quantity)<=.01)) then raise exception 'Existing consumption absent from complete matching provider demand';end if;
   if used>l.initial_quantity-l.remaining_quantity or held>l.remaining_quantity or mf>0 or exists(select 1 from amazon_sales_cogs_consumption x where x.source_reference_type=src.source_kind and x.source_reference_id=src.source_id::text and (x.seller_sku is distinct from l.seller_sku or x.asin is distinct from l.asin or x.unit_cogs is distinct from l.unit_cost)) then raise exception 'Existing source ownership/cost conflict';end if;
  end if;
  if v_cohort='canonical' and exists(select 1 from amazon_sales_cogs_consumption x where x.amazon_order_id=d.amazon_order_id and x.amazon_order_item_id=item_key and x.source_reference_type in ('purchase_item','non_ebay_purchase_cogs_source') and (source_count<>1 or x.source_reference_type is distinct from src.source_kind or x.source_reference_id is distinct from src.source_id::text)) then raise exception 'Existing actual purchase reference disagrees';end if;
  select * into prior from amazon_reported_sale_lot_links x where x.cohort=v_cohort and x.amazon_order_id=d.amazon_order_id and x.amazon_order_item_id=item_key and x.seller_sku=d.seller_sku and x.asin=d.asin;
  if found then
   if (prior.report_sha256,prior.source_row,prior.quantity,prior.line_cost) is distinct from (l.report_sha256,l.source_row,q,cost) then raise exception 'Prior reported link differs';end if;existing=existing+1;
  else
   select coalesce(sum(x.quantity),0)+(select coalesce(sum(y.quantity),0) from amazon_fba_purchase_lot_links y where y.report_sha256=l.report_sha256 and y.source_row=l.source_row) into linked from amazon_reported_sale_lot_links x where x.report_sha256=l.report_sha256 and x.source_row=l.source_row;
   if linked+q>worst then raise exception 'Duplicate attribution exceeds observed demand';end if;
   if p_apply then insert into amazon_reported_sale_lot_links(cohort,amazon_order_id,amazon_order_item_id,seller_sku,asin,report_sha256,source_row,demand_set_sha256,signature_sha256,quantity,line_cost,recorded_sale_condition,evidence) values(v_cohort,d.amazon_order_id,item_key,d.seller_sku,d.asin,l.report_sha256,l.source_row,d.demand_set_sha256,d.signature_sha256,q,cost,sale_condition,jsonb_build_object('basis','dated_provider_reported_acquisition_lot','worst_case_all_year_demand',worst,'source_condition_unknown',true,'no_canonical_purchase_id_invented',true,'no_additional_consumption',true,'physical_receipt_or_return_disposition_certified',false,'recognized_amounts_unchanged',true));end if;added=added+1;
  end if;units=units+q;
 end loop;
 return jsonb_build_object('applied',p_apply,'new_links',added,'existing_links',existing,'units',units,'financial_or_physical_changes',false);
end $$;
create view public.vw_amazon_reported_sale_lot_links with(security_invoker=true) as select x.* from amazon_reported_sale_lot_links x where (x.cohort='canonical' and not exists(select 1 from amazon_fba_purchase_lot_links y where y.amazon_order_id=x.amazon_order_id and y.amazon_order_item_id=x.amazon_order_item_id)) or (x.cohort='reported_only' and not exists(select 1 from amazon_sales_orders o where o.amazon_order_id=x.amazon_order_id));
alter table public.amazon_acquisition_demand_sets enable row level security;
alter table public.amazon_acquisition_reported_demands enable row level security;
alter table public.amazon_reported_sale_lot_links enable row level security;
revoke all on public.amazon_acquisition_demand_sets,public.amazon_acquisition_reported_demands,public.amazon_reported_sale_lot_links,public.vw_amazon_reported_sale_lot_links from public,anon,authenticated;
grant select,insert on public.amazon_acquisition_demand_sets,public.amazon_acquisition_reported_demands,public.amazon_reported_sale_lot_links to service_role;
grant select on public.vw_amazon_reported_sale_lot_links to service_role;
revoke all on function public.mbop_link_reported_sale_lots(jsonb,boolean) from public,anon,authenticated;
grant execute on function public.mbop_link_reported_sale_lots(jsonb,boolean) to service_role;
