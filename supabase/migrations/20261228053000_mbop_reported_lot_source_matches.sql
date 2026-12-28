-- Corroborate existing source records; never reserve/consume physical units.
create table public.amazon_acquisition_lot_source_matches(
 report_sha256 text not null,source_row integer not null,source_kind text not null check(source_kind in ('purchase_item','non_ebay_purchase_cogs_source')),
 source_item_id uuid unique references public.purchase_items(item_id),non_ebay_source_id uuid unique references public.non_ebay_purchase_cogs_sources(non_ebay_purchase_cogs_source_id),source_purchase_id uuid references public.purchases(purchase_id),
 source_condition text not null,initial_quantity integer not null,reported_remaining integer not null,all_year_demand integer not null,evidence jsonb not null,verified_at timestamptz not null default now(),
 primary key(report_sha256,source_row),foreign key(report_sha256,source_row) references public.amazon_reported_acquisition_lots,
 check((source_kind='purchase_item' and source_item_id is not null and non_ebay_source_id is null and source_purchase_id is not null) or (source_kind='non_ebay_purchase_cogs_source' and source_item_id is null and non_ebay_source_id is not null and source_purchase_id is null)),
 check(initial_quantity>0 and reported_remaining>=0 and all_year_demand+reported_remaining=initial_quantity));
create function public.mbop_match_reported_lot_sources(p_lots jsonb,p_apply boolean default false) returns jsonb language plpgsql security invoker set search_path=public as $$
declare p jsonb;l amazon_reported_acquisition_lots;src record;pi purchase_items;np non_ebay_purchase_cogs_sources;prior amazon_acquisition_lot_source_matches;
 pairs jsonb;dsha text;source_count integer;lot_count integer;worst integer;condition_value text;pid uuid;nid uuid;poid uuid;added integer:=0;existing integer:=0;
begin
 if p_lots is null or jsonb_typeof(p_lots)<>'array' or jsonb_array_length(p_lots)<1 or jsonb_array_length(p_lots)>100 then raise exception 'Invalid bounded source-match manifest';end if;
 if p_apply then
  perform set_config('lock_timeout','3s',true);lock table amazon_acquisition_lot_source_matches in share row exclusive mode;
  lock table amazon_reported_sale_lot_links,amazon_acquisition_reported_demands,amazon_acquisition_demand_sets,amazon_reported_acquisition_lots,amazon_acquisition_lot_reports,purchase_items,purchases,non_ebay_purchase_cogs_sources,amazon_sales_orders,amazon_sales_order_items,amazon_sales_profitability,amazon_sales_cogs_consumption,amazon_inventory_cogs_layers,amazon_merchant_inventory_lots,amazon_fba_purchase_lot_links in share mode;
 end if;
 for p in select * from jsonb_array_elements(p_lots) loop
  select * into strict l from amazon_reported_acquisition_lots where report_sha256=p->>'report_sha256' and source_row=(p->>'source_row')::integer;
  select count(*) into source_count from vw_mbop_acquisition_source_fingerprints f where (f.asin,f.purchase_date,f.unit_cost,f.supplier_norm,f.source_quantity)=(l.asin,l.purchase_date,l.unit_cost,l.supplier_norm,l.initial_quantity::numeric);
  select count(*) into lot_count from amazon_reported_acquisition_lots x where (x.asin,x.purchase_date,x.unit_cost,x.supplier_norm,x.initial_quantity)=(l.asin,l.purchase_date,l.unit_cost,l.supplier_norm,l.initial_quantity);
  if source_count<>1 or lot_count<>1 then raise exception 'Global source/lot fingerprint not unique';end if;
  select * into strict src from vw_mbop_acquisition_source_fingerprints f where (f.asin,f.purchase_date,f.unit_cost,f.supplier_norm,f.source_quantity)=(l.asin,l.purchase_date,l.unit_cost,l.supplier_norm,l.initial_quantity::numeric);
  pid=null;nid=null;poid=null;condition_value='unknown';
  if src.source_kind='purchase_item' then
   select * into strict pi from purchase_items where item_id=src.source_id;pid=pi.item_id;poid=pi.purchase_id;condition_value=coalesce(pi.condition,'unknown');
   if mbop_mf_condition(condition_value) not in ('new','unknown') or coalesce(pi.manual_split_child,false) or exists(select 1 from purchase_items child where child.manual_split_parent_item_id=pi.item_id) then raise exception 'Source condition/split requires review';end if;
  elsif src.source_kind='non_ebay_purchase_cogs_source' then
   select * into strict np from non_ebay_purchase_cogs_sources where non_ebay_purchase_cogs_source_id=src.source_id;nid=np.non_ebay_purchase_cogs_source_id;
   if np.quantity<=0 or np.received_by_prep_center_quantity is null or np.received_by_prep_center_quantity<np.quantity or coalesce(np.damaged_quantity,0)<>0 then raise exception 'Exact undamaged fully received source quantity required';end if;
  else raise exception 'Unsupported source kind';end if;
  select jsonb_agg(jsonb_build_object('cohort',x.cohort,'amazon_order_item_id',x.amazon_order_item_id,'report_sha256',x.report_sha256,'source_row',x.source_row,'demand_set_sha256',x.demand_set_sha256,'signature_sha256',x.signature_sha256)),min(x.demand_set_sha256),count(distinct x.demand_set_sha256) into pairs,dsha,source_count from vw_amazon_reported_sale_lot_links x where x.report_sha256=l.report_sha256 and x.source_row=l.source_row;
  if pairs is null or source_count<>1 then raise exception 'Current unambiguous reported-sale evidence required';end if;
  if mbop_mf_condition(condition_value)='new' and exists(select 1 from vw_amazon_reported_sale_lot_links x left join amazon_sales_order_items i on x.cohort='canonical' and i.amazon_order_id=x.amazon_order_id and i.amazon_order_item_id=x.amazon_order_item_id where x.report_sha256=l.report_sha256 and x.source_row=l.source_row and mbop_mf_condition(coalesce(i.condition_id,x.recorded_sale_condition,'unknown')) not in ('new','unknown')) then raise exception 'Known purchase/sale condition mismatch';end if;
  -- Reuse all sale, source-owned stock, existing consumption and provenance guards.
  perform mbop_link_reported_sale_lots(pairs,false);
  select coalesce(sum(x.quantity*x.multiplicity),0) into worst from amazon_acquisition_reported_demands x where x.demand_set_sha256=dsha and x.seller_sku=l.seller_sku and x.asin=l.asin and x.supplier_norm=l.supplier_norm and x.quantity>0 and x.line_cost>0 and abs(l.unit_cost*x.quantity-x.line_cost)<=.01 and l.purchase_date<x.sale_day and l.listed_date<x.sale_day and (l.archived_date is null or x.sale_day<l.archived_date);
  if worst+l.remaining_quantity<>l.initial_quantity then raise exception 'Exact global provider/source closing required';end if;
  select * into prior from amazon_acquisition_lot_source_matches x where x.report_sha256=l.report_sha256 and x.source_row=l.source_row;
  if found then
   if (prior.source_kind,prior.source_item_id,prior.non_ebay_source_id,prior.source_condition,prior.all_year_demand) is distinct from (src.source_kind,pid,nid,condition_value,worst) then raise exception 'Prior source match differs';end if;existing=existing+1;
  else
   if p_apply then insert into amazon_acquisition_lot_source_matches(report_sha256,source_row,source_kind,source_item_id,non_ebay_source_id,source_purchase_id,source_condition,initial_quantity,reported_remaining,all_year_demand,evidence) values(l.report_sha256,l.source_row,src.source_kind,pid,nid,poid,condition_value,l.initial_quantity,l.remaining_quantity,worst,jsonb_build_object('basis','unique_existing_source_and_dated_provider_lot_exact_global_closing','purchase_condition_preserved',true,'pre_sale_physical_receipt_certified',false,'no_additional_consumption',true,'financial_and_physical_facts_unchanged',true));end if;added=added+1;
  end if;
 end loop;
 return jsonb_build_object('applied',p_apply,'new_source_matches',added,'existing_source_matches',existing,'financial_or_physical_changes',false);
end $$;
create view public.vw_amazon_reported_lot_source_links with(security_invoker=true) as select x.*,m.source_kind matched_source_kind,m.source_item_id matched_purchase_item_id,m.non_ebay_source_id matched_non_ebay_source_id,m.source_purchase_id matched_purchase_id,m.source_condition matched_purchase_condition from vw_amazon_reported_sale_lot_links x join amazon_acquisition_lot_source_matches m using(report_sha256,source_row);
alter table public.amazon_acquisition_lot_source_matches enable row level security;
revoke all on public.amazon_acquisition_lot_source_matches,public.vw_amazon_reported_lot_source_links from public,anon,authenticated;
grant select,insert on public.amazon_acquisition_lot_source_matches to service_role;grant select on public.vw_amazon_reported_lot_source_links to service_role;
revoke all on function public.mbop_match_reported_lot_sources(jsonb,boolean) from public,anon,authenticated;grant execute on function public.mbop_match_reported_lot_sources(jsonb,boolean) to service_role;
