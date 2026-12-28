-- Provider lot provenance and accounting identity; never stock or recognized-cost writes.
create table public.amazon_acquisition_lot_reports (
 report_sha256 text primary key check(report_sha256 ~ '^[0-9a-f]{64}$'),source_file text not null,source_row_count integer not null check(source_row_count>0),imported_at timestamptz not null default now()
);
create table public.amazon_reported_acquisition_lots (
 report_sha256 text not null references public.amazon_acquisition_lot_reports,source_row integer not null check(source_row>1),
 seller_sku text not null,asin text not null,supplier_norm text not null,purchase_date date,listed_date date,archived_date date,
 initial_quantity integer not null,remaining_quantity integer not null,unit_cost numeric,raw_source jsonb not null,
 primary key(report_sha256,source_row),
 check(seller_sku=btrim(raw_source->>'MSKU','" ')),check(asin=btrim(raw_source->>'ASIN')),
 check(supplier_norm=regexp_replace(lower(coalesce(raw_source->>'Supplier','')),'[^a-z0-9]','','g')),
 check(initial_quantity=(raw_source->>'Initial Quantity')::integer),check(remaining_quantity=(raw_source->>'Remaining')::integer),
 check(unit_cost is not distinct from nullif(replace(replace(raw_source->>'Cost/Unit','$',''),',',''),'')::numeric),
 check(purchase_date is not distinct from to_date(nullif(raw_source->>'Date Purchased',''),'MM/DD/YYYY')),
 check(listed_date is not distinct from to_date(substring(raw_source->>'Origin' from '([0-9]{1,2}/[0-9]{1,2}/[0-9]{4})'),'MM/DD/YYYY')),
 check(archived_date is not distinct from to_date(nullif(raw_source->>'Date Archived',''),'MM/DD/YYYY'))
);
create index amazon_reported_acquisition_lot_fingerprint on public.amazon_reported_acquisition_lots(asin,purchase_date,unit_cost,supplier_norm,initial_quantity);
create view public.vw_mbop_acquisition_source_fingerprints with(security_invoker=true) as
 select 'purchase_item'::text source_kind,p.item_id source_id,p.asin,b.order_date::date purchase_date,p.unit_cost,regexp_replace(lower(coalesce(b.supplier,'')),'[^a-z0-9]','','g') supplier_norm,p.quantity::numeric source_quantity from public.purchase_items p join public.purchases b on b.purchase_id=p.purchase_id
 union all
 select 'non_ebay_purchase_cogs_source',n.non_ebay_purchase_cogs_source_id,n.asin,n.order_date,n.unit_cost,regexp_replace(lower(coalesce(n.supplier,'')),'[^a-z0-9]','','g'),n.quantity::numeric from public.non_ebay_purchase_cogs_sources n;
create table public.amazon_fba_purchase_lot_links (
 id uuid primary key default gen_random_uuid(),amazon_order_id text not null,amazon_order_item_id text not null,
 source_item_id uuid not null references public.purchase_items(item_id),source_purchase_id uuid not null references public.purchases(purchase_id),
 report_sha256 text not null,source_row integer not null,quantity integer not null check(quantity>0),unit_cost numeric not null check(unit_cost>0),line_cost numeric not null check(line_cost>0),
 source_condition text not null,recorded_sale_condition text,source_quantity integer not null,consumed_quantity integer not null,reported_remaining integer not null,
 evidence jsonb not null,verified_at timestamptz not null default now(),unique(amazon_order_id,amazon_order_item_id,source_item_id),
 foreign key(report_sha256,source_row) references public.amazon_reported_acquisition_lots
);
comment on table public.amazon_fba_purchase_lot_links is 'Existing accounting consumption corroborated by a unique dated acquisition/IL lot and exact closing supply. Not physical serial matching, pre-sale receipt certification or tax-report completeness. No new consumption or recognized amount.';
create function public.mbop_link_fba_purchase_lots(p_pairs jsonb,p_apply boolean default false) returns jsonb
language plpgsql security invoker set search_path=public as $$
declare pair jsonb;c amazon_sales_cogs_consumption;i amazon_sales_order_items;o amazon_sales_orders;src purchase_items;po purchases;
 lot amazon_reported_acquisition_lots;prior amazon_fba_purchase_lot_links;source_count integer;lot_count integer;used integer;held integer;mf integer;totalq integer;totalcost numeric;profit numeric;
 source_supplier text;sale_day date;added integer:=0;existing integer:=0;units integer:=0;
begin
 if p_pairs is null or jsonb_typeof(p_pairs)<>'array' or jsonb_array_length(p_pairs)=0 or jsonb_array_length(p_pairs)>250 or jsonb_array_length(p_pairs)<>(select count(distinct x->>'consumption_id') from jsonb_array_elements(p_pairs) x) then raise exception 'Invalid bounded source-lot manifest';end if;
 if p_apply then
  perform set_config('lock_timeout','3s',true);
  lock table amazon_fba_purchase_lot_links,amazon_sales_cogs_consumption,purchase_items in share row exclusive mode;
  lock table purchases,non_ebay_purchase_cogs_sources,amazon_reported_acquisition_lots,amazon_acquisition_lot_reports,amazon_sales_orders,amazon_sales_order_items,amazon_sales_profitability,amazon_inventory_cogs_layers,amazon_merchant_inventory_lots in share mode;
 end if;
 for pair in select * from jsonb_array_elements(p_pairs) loop
  select * into strict c from amazon_sales_cogs_consumption where consumption_id=(pair->>'consumption_id')::uuid;
  if c.source_reference_type<>'purchase_item' then raise exception 'Purchase reference required';end if;
  select * into strict src from purchase_items where item_id=c.source_reference_id::uuid;
  select * into strict po from purchases where purchase_id=src.purchase_id;
  select * into strict o from amazon_sales_orders where amazon_order_id=c.amazon_order_id;
  select * into strict i from amazon_sales_order_items where amazon_order_id=c.amazon_order_id and amazon_order_item_id=c.amazon_order_item_id;
  select * into strict lot from amazon_reported_acquisition_lots where report_sha256=pair->>'report_sha256' and source_row=(pair->>'source_row')::integer;
  if jsonb_typeof(pair->'sale_export') is distinct from 'object' or coalesce(pair->>'sale_report_sha256','') !~ '^[0-9a-f]{64}$' or coalesce((pair->>'sale_source_row')::integer,0)<2 or pair->'sale_export'->>'Order ID' is distinct from c.amazon_order_id or btrim(pair->'sale_export'->>'MSKU','" ') is distinct from c.seller_sku or pair->'sale_export'->>'ASIN' is distinct from c.asin or (pair->'sale_export'->>'Quantity Shipped')::integer is distinct from i.quantity_shipped then raise exception 'Exact provider sale identity required';end if;
  sale_day=least((o.purchase_date at time zone 'America/Los_Angeles')::date,to_date(split_part(pair->'sale_export'->>'Order Placed',' ',1),'MM/DD/YYYY'));source_supplier=regexp_replace(lower(coalesce(po.supplier,'')),'[^a-z0-9]','','g');
  if sale_day is null or po.order_date is null or src.quantity is null or src.unit_cost is null or lot.unit_cost is null or c.quantity_consumed is null or i.quantity_shipped is null or o.marketplace_id is null or o.order_status is null or upper(coalesce(o.fulfillment_channel,'')) not in ('AFN','AMAZON') or o.marketplace_id<>'ATVPDKIKX0DER' or coalesce(o.is_replacement_order,false) or o.amazon_order_id like 'S01-%' or lower(o.order_status) like '%cancel%' or lower(o.order_status) like '%pending%'
   or mbop_mf_condition(src.condition)<>'new' or mbop_mf_condition(coalesce(i.condition_id,'unknown')) not in ('new','unknown') or coalesce(src.manual_split_child,false) or exists(select 1 from purchase_items child where child.manual_split_parent_item_id=src.item_id)
   or (c.seller_sku,c.asin) is distinct from (i.seller_sku,i.asin) or (c.seller_sku,c.asin) is distinct from (lot.seller_sku,lot.asin) or src.asin is distinct from lot.asin
   or source_supplier='' or source_supplier<>lot.supplier_norm or po.order_date::date is distinct from lot.purchase_date or src.quantity is distinct from lot.initial_quantity or src.unit_cost is distinct from lot.unit_cost
   or src.unit_cost<=0 or c.unit_cogs is distinct from src.unit_cost or c.total_cogs is distinct from c.unit_cogs*c.quantity_consumed or c.quantity_consumed<=0
   or lot.purchase_date>=sale_day or lot.listed_date is null or lot.listed_date>=sale_day or (lot.archived_date is not null and sale_day>=lot.archived_date) or lot.remaining_quantity<0 or lot.remaining_quantity>lot.initial_quantity
   then raise exception 'Source/sale/lot identity, condition, cost or chronology mismatch';end if;
  if exists(select 1 from amazon_acquisition_lot_reports r where r.source_row_count<>(select count(*) from amazon_reported_acquisition_lots x where x.report_sha256=r.report_sha256)) then raise exception 'Incomplete source report import';end if;
  select count(*) into source_count from vw_mbop_acquisition_source_fingerprints f where f.asin=src.asin and f.purchase_date=po.order_date::date and f.unit_cost=src.unit_cost and f.supplier_norm=source_supplier and f.source_quantity=src.quantity;
  select count(*) into lot_count from amazon_reported_acquisition_lots x where x.asin=src.asin and x.purchase_date=po.order_date::date and x.unit_cost=src.unit_cost and x.supplier_norm=source_supplier and x.initial_quantity=src.quantity;
  if source_count<>1 or lot_count<>1 then raise exception 'Source/lot fingerprint is not globally unique';end if;
  select coalesce(sum(quantity_consumed),0) into used from amazon_sales_cogs_consumption where source_reference_type='purchase_item' and source_reference_id=src.item_id::text;
  select coalesce(sum(quantity),0) into mf from amazon_merchant_inventory_lots where source_item_id=src.item_id;
  select coalesce(sum(quantity_assigned),0) into held from amazon_inventory_cogs_layers where active and ((source_reference_type='purchase_item' and source_reference_id=src.item_id) or raw_allocation_json->>'source_item_id'=src.item_id::text or (raw_allocation_json#>'{exact_unsold_receipt_revalidation,source_item_ids}') ? src.item_id::text);
  if used+lot.remaining_quantity<>src.quantity or mf<>0 or held>lot.remaining_quantity then raise exception 'Source closing/owned/MF quantity mismatch';end if;
  if exists(select 1 from amazon_sales_cogs_consumption x left join amazon_sales_orders xo on xo.amazon_order_id=x.amazon_order_id left join amazon_sales_order_items xi on xi.amazon_order_id=x.amazon_order_id and xi.amazon_order_item_id=x.amazon_order_item_id
   where x.source_reference_type='purchase_item' and x.source_reference_id=src.item_id::text and
   (x.seller_sku is distinct from lot.seller_sku or x.asin is distinct from lot.asin or x.unit_cogs is distinct from src.unit_cost or x.total_cogs is distinct from x.unit_cogs*x.quantity_consumed
    or xo.amazon_order_id is null or xi.amazon_order_item_id is null or upper(coalesce(xo.fulfillment_channel,'')) not in ('AFN','AMAZON') or xo.marketplace_id<>'ATVPDKIKX0DER'
    or lot.purchase_date>=(xo.purchase_date at time zone 'America/Los_Angeles')::date or lot.listed_date>=(xo.purchase_date at time zone 'America/Los_Angeles')::date or (lot.archived_date is not null and (xo.purchase_date at time zone 'America/Los_Angeles')::date>=lot.archived_date)
    or mbop_mf_condition(coalesce(xi.condition_id,'unknown')) not in ('new','unknown')
    or xi.quantity_shipped<>(select coalesce(sum(z.quantity_consumed),0) from amazon_sales_cogs_consumption z where z.amazon_order_id=x.amazon_order_id and z.amazon_order_item_id=x.amazon_order_item_id))) then raise exception 'Other source consumption identity/chronology/quantity conflict';end if;
  select coalesce(sum(quantity_consumed),0),coalesce(sum(total_cogs),0) into totalq,totalcost from amazon_sales_cogs_consumption where amazon_order_id=c.amazon_order_id and amazon_order_item_id=c.amazon_order_item_id;
  select cogs into strict profit from amazon_sales_profitability where amazon_order_id=c.amazon_order_id and amazon_order_item_id=c.amazon_order_item_id;
  if nullif(pair->'sale_export'->>'Buy Cost','') is null or nullif(pair->'sale_export'->>'Order Placed','') is null or i.quantity_shipped<>totalq or profit is null or abs(profit-totalcost)>.01 or abs(abs(nullif(regexp_replace(pair->'sale_export'->>'Buy Cost','[$,()]','','g'),'')::numeric)-profit)>.01 or regexp_replace(lower(coalesce(pair->'sale_export'->>'Supplier','')),'[^a-z0-9]','','g')<>source_supplier then raise exception 'Recognized cost/quantity changed';end if;
  select * into prior from amazon_fba_purchase_lot_links where amazon_order_id=c.amazon_order_id and amazon_order_item_id=c.amazon_order_item_id and source_item_id=src.item_id;
  if found then
   if (prior.report_sha256,prior.source_row,prior.quantity,prior.unit_cost,prior.line_cost) is distinct from (lot.report_sha256,lot.source_row,c.quantity_consumed,c.unit_cogs,c.total_cogs) then raise exception 'Prior link differs';end if;existing=existing+1;
  else
   if p_apply then insert into amazon_fba_purchase_lot_links(amazon_order_id,amazon_order_item_id,source_item_id,source_purchase_id,report_sha256,source_row,quantity,unit_cost,line_cost,source_condition,recorded_sale_condition,source_quantity,consumed_quantity,reported_remaining,evidence)
   values(c.amazon_order_id,c.amazon_order_item_id,src.item_id,src.purchase_id,lot.report_sha256,lot.source_row,c.quantity_consumed,c.unit_cogs,c.total_cogs,src.condition,i.condition_id,src.quantity,used,lot.remaining_quantity,
    jsonb_build_object('basis','unique_documented_acquisition_lot_corroborates_existing_accounting_allocation','source_purchase_date',po.order_date,'provider_listed_date',lot.listed_date,'provider_archived_date',lot.archived_date,'source_supplier',po.supplier,'source_order_reference',po.supplier_order_id,'source_condition_recorded_not_inferred',true,'sale_export_report_sha256',pair->>'sale_report_sha256','sale_export_source_row',(pair->>'sale_source_row')::integer,'sale_export_identity',pair->'sale_export','sale_condition_not_provided',mbop_mf_condition(coalesce(i.condition_id,''))='unknown','physical_serial_identity_claimed',false,'pre_sale_receipt_certified',false,'return_and_tax_completeness_certified',false,'recognized_cost_unchanged',true,'no_additional_consumption',true));end if;added=added+1;
  end if;units=units+c.quantity_consumed;
 end loop;
 return jsonb_build_object('applied',p_apply,'new_links',added,'existing_links',existing,'units',units,'financial_or_physical_changes',false);
end $$;
create view public.vw_amazon_fba_purchase_lot_links with(security_invoker=true) as
 select l.*,exists(select 1 from amazon_sales_cogs_consumption c where c.amazon_order_id=l.amazon_order_id and c.amazon_order_item_id=l.amazon_order_item_id and c.source_reference_type='purchase_item' and c.source_reference_id=l.source_item_id::text and c.quantity_consumed=l.quantity and c.unit_cogs=l.unit_cost and c.total_cogs=l.line_cost) current_consumption_still_matches from amazon_fba_purchase_lot_links l;
alter table public.amazon_acquisition_lot_reports enable row level security;
alter table public.amazon_reported_acquisition_lots enable row level security;
alter table public.amazon_fba_purchase_lot_links enable row level security;
revoke all on public.amazon_acquisition_lot_reports,public.amazon_reported_acquisition_lots,public.amazon_fba_purchase_lot_links,public.vw_mbop_acquisition_source_fingerprints,public.vw_amazon_fba_purchase_lot_links from public,anon,authenticated;
grant select,insert on public.amazon_acquisition_lot_reports,public.amazon_reported_acquisition_lots,public.amazon_fba_purchase_lot_links to service_role;
grant select on public.vw_mbop_acquisition_source_fingerprints,public.vw_amazon_fba_purchase_lot_links to service_role;
revoke all on function public.mbop_link_fba_purchase_lots(jsonb,boolean) from public,anon,authenticated;
grant execute on function public.mbop_link_fba_purchase_lots(jsonb,boolean) to service_role;
