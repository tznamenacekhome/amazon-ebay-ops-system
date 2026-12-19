-- MBOP pending release: atomic full non-eBay order corrections. Do not apply until deployment is authorized.
-- Same exact-cent policy as receipt intake, with up to 500 saved cost allocations.
-- Multiple allocations from a total-only receipt are weighted by quantity.
create or replace function public.mbop_saved_order_costs(p_data jsonb) returns jsonb
language plpgsql security invoker set search_path=public,pg_temp as $$
declare
 v_shipping numeric; v_fees numeric:=0; v_tax numeric; v_discount numeric; v_total numeric; v_subtotal numeric:=0;
 v_line jsonb; v_lines jsonb:='[]'; v_allocations jsonb:='[]'; v_qty int; v_amount numeric;
 v_target bigint; v_floor_sum bigint; v_remaining int; v_alloc record; v_base bigint; v_extra int;
 v_date date;
 v_total_only boolean:=coalesce(p_data->>'cost_basis','itemized')='total_only';
begin
 if jsonb_typeof(p_data)<>'object' or nullif(btrim(p_data->>'supplier'),'') is null
    or length(p_data->>'supplier')>200 or lower(btrim(p_data->>'supplier'))='ebay' then
   raise exception 'Enter a non-eBay supplier.';
 end if;
 if coalesce(p_data->>'currency','')<>'USD' then raise exception 'Only USD receipts are supported. Convert and review outside this intake.'; end if;
 if coalesce(p_data->>'order_date','') !~ '^\d{4}-\d{2}-\d{2}$' then raise exception 'Purchase date is required.'; end if;
 v_date:=(p_data->>'order_date')::date;
 if coalesce(length(p_data->>'order_id'),0)>200 or coalesce(length(p_data->>'notes'),0)>4000 then raise exception 'Order reference or notes are too long.'; end if;
 if coalesce(p_data->>'cost_basis','itemized') not in ('itemized','total_only') then raise exception 'Invalid receipt cost basis.'; end if;
 foreach v_line in array case when v_total_only then array[p_data->'order_total'] else array[p_data->'shipping',p_data->'tax',p_data->'discount',p_data->'order_total',coalesce(p_data->'other_charges','0'::jsonb)] end loop
   if v_line is null or v_line='null'::jsonb or v_line#>>'{}' !~ '^\d+(\.\d{1,2})?$' then
     raise exception 'Enter shipping, tax, discount and order total in dollars (zero where confirmed).';
   end if;
 end loop;
 v_total:=(p_data->>'order_total')::numeric;
 if not v_total_only then
   v_shipping:=(p_data->>'shipping')::numeric; v_tax:=(p_data->>'tax')::numeric; v_discount:=(p_data->>'discount')::numeric; v_fees:=coalesce(p_data->>'other_charges','0')::numeric;
 end if;
 if greatest(v_shipping,v_tax,v_discount,v_total,v_fees)>9999999 then raise exception 'Receipt amount is too large.'; end if;
 if jsonb_typeof(p_data->'items') is distinct from 'array' or jsonb_array_length(p_data->'items') not between 1 and 500 then raise exception 'Review between 1 and 500 order items.'; end if;
 for v_line in select value from jsonb_array_elements(p_data->'items') loop
   if nullif(btrim(v_line->>'title'),'') is null or length(v_line->>'title')>1000 then raise exception 'Each item needs a title (up to 1000 characters).'; end if;
   if coalesce(v_line->>'quantity','') !~ '^\d+$' or (not v_total_only and coalesce(v_line->>'line_total','') !~ '^\d+(\.\d{1,2})?$') then raise exception 'Each item needs a whole quantity and merchandise line total.'; end if;
   v_qty:=(v_line->>'quantity')::int;
   v_amount:=case when v_total_only then 0 else (v_line->>'line_total')::numeric end;
   if v_qty not between 1 and 10000 or v_amount>9999999 then raise exception 'Invalid quantity or line total.'; end if;
   if nullif(v_line->>'asin','') is not null and v_line->>'asin' !~ '^[A-Z0-9]{10}$' then raise exception 'Enter a valid 10-character ASIN or leave it blank.'; end if;
   if nullif(v_line->>'sell_price','') is not null and (v_line->>'sell_price' !~ '^\d+(\.\d{1,2})?$' or (v_line->>'sell_price')::numeric>9999999) then raise exception 'Enter a valid sell price or leave it blank.'; end if;
   if length(coalesce(v_line->>'supplier_sku',''))>200 or length(coalesce(v_line->>'amazon_title',''))>2000 then raise exception 'Supplier SKU or Amazon title is too long.'; end if;
   if coalesce(v_line->>'condition','') not in ('new','used') then raise exception 'Choose New or Used for each item.'; end if;
   if coalesce(v_line->>'system','') not in ('','Switch 2','Switch','3DS','DS','Wii U','Wii','Gamecube','Nintendo 64','Super Nintendo','NES','PS 5','PS 4','PS 3','PS 2','PS','PSP','PS Vita','Xbox Series X','Xbox Series S','Xbox One','Xbox 360','Xbox','PC') then raise exception 'Choose a canonical platform or leave it blank.'; end if;
   if jsonb_typeof(v_line->'exclude_from_purchase_reporting') is distinct from 'boolean' then raise exception 'Review whether each item is resale inventory.'; end if;
   v_subtotal:=v_subtotal+v_amount;
   v_lines:=v_lines||jsonb_build_array(v_line||jsonb_build_object('quantity',v_qty,'line_total',case when v_total_only then null else v_amount end));
 end loop;
 if v_discount>v_subtotal then raise exception 'Discount exceeds merchandise subtotal.'; end if;
 if not v_total_only and v_total<>v_subtotal-v_discount+v_shipping+v_tax+v_fees then raise exception 'Receipt total differs by $%. Include packing/handling in Other charges, or correct the item totals, shipping, tax or discount.', to_char(v_total-(v_subtotal-v_discount+v_shipping+v_tax+v_fees),'FM999999990.00'); end if;
 v_target:=(v_total*100)::bigint;
 -- Largest remainder allocation by merchandise value; all-free orders use units.
 with weights as (
   select ordinality n, value item,
     case when v_subtotal>0 then (value->>'line_total')::numeric/v_subtotal
          else (value->>'quantity')::numeric/(select sum((value->>'quantity')::numeric) from jsonb_array_elements(v_lines)) end w
   from jsonb_array_elements(v_lines) with ordinality
 ) select coalesce(sum(floor(v_target*w)),0)::bigint into v_floor_sum from weights;
 v_remaining:=(v_target-v_floor_sum)::int;
 for v_alloc in
   with weights as (
     select ordinality n,value item,
       case when v_subtotal>0 then (value->>'line_total')::numeric/v_subtotal
            else (value->>'quantity')::numeric/(select sum((value->>'quantity')::numeric) from jsonb_array_elements(v_lines)) end w
     from jsonb_array_elements(v_lines) with ordinality
   ), ranked as (
     select *,floor(v_target*w)::bigint cents,row_number() over(order by (v_target*w-floor(v_target*w)) desc,n) rank from weights
   ) select *,cents+case when rank<=v_remaining then 1 else 0 end landed_cents from ranked order by n
 loop
   v_qty:=(v_alloc.item->>'quantity')::int;
   v_base:=v_alloc.landed_cents/v_qty; v_extra:=(v_alloc.landed_cents%v_qty)::int;
   v_allocations:=v_allocations||jsonb_build_array(v_alloc.item||jsonb_build_object(
     'line_number',v_alloc.n,'landed_total',v_alloc.landed_cents/100.0,
     'average_unit_cost',v_alloc.landed_cents/100.0/v_qty,
     'base_unit_cost',v_base/100.0,'base_quantity',v_qty-v_extra,
     'extra_unit_cost',(v_base+1)/100.0,'extra_quantity',v_extra));
 end loop;
 return jsonb_build_object('cost_basis',case when v_total_only then 'total_only' else 'itemized' end,'subtotal',case when v_total_only then null else v_subtotal end,'shipping',v_shipping,'other_charges',case when v_total_only then null else v_fees end,'tax',v_tax,'discount',v_discount,'order_total',v_total,'items',v_allocations,'policy','Merchandise-value proportional allocation; largest remainder cents, then exact per-unit cent allocations. Free merchandise uses unit weights; one-product total-only receipts retain unknown charge breakdowns.');
end $$;

create table public.purchase_order_edit_events (
 request_id uuid primary key,
 purchase_id uuid not null,
 recorded_at timestamptz not null default now(),
 payload_hash text not null,
 before_state jsonb not null,
 after_state jsonb not null,
 reviewed_data jsonb not null,
 cost_snapshot jsonb,
 result_json jsonb not null
);
create index on public.purchase_order_edit_events(purchase_id,recorded_at desc);
alter table public.purchase_order_edit_events enable row level security;
revoke all on public.purchase_order_edit_events from public,anon,authenticated;
revoke all on public.purchase_order_edit_events from service_role;
grant select,insert on public.purchase_order_edit_events to service_role;
comment on table public.purchase_order_edit_events is 'Append-only manual order-correction history; retained independently of operational row lifetime.';

create or replace function public.mbop_non_ebay_order_state(p_id uuid) returns jsonb
language plpgsql security invoker set search_path=public,pg_temp as $$
declare p purchases; v_items jsonb;
begin
 select * into p from purchases where purchase_id=p_id;
 if not found or lower(btrim(p.supplier))='ebay' then raise exception 'Non-eBay purchase order not found.' using errcode='P0002'; end if;
 if (select count(*) from purchase_items where purchase_id=p_id)>500 then raise exception 'This order exceeds the 500-allocation edit limit.'; end if;
 select coalesce(jsonb_agg((to_jsonb(i)-'raw_import_json')||jsonb_build_object('source_hash',md5(coalesce(i.raw_import_json,'{}')::text)) order by i.item_id),'[]')
 into v_items from purchase_items i where purchase_id=p_id;
 return jsonb_build_object('order',(to_jsonb(p)-'raw_import_json')||jsonb_build_object('source_hash',md5(coalesce(p.raw_import_json,'{}')::text)),'items',v_items);
end $$;

create or replace function public.mbop_get_non_ebay_order(p_id uuid) returns jsonb
language plpgsql security invoker set search_path=public,pg_temp as $$
declare p purchases; v_state jsonb; v_source jsonb; v_items jsonb; v_data jsonb;
 v_subtotal numeric; v_weight numeric; v_units numeric; v_cents bigint; v_sum bigint;
begin
 v_state:=mbop_non_ebay_order_state(p_id);
 select * into strict p from purchases where purchase_id=p_id;
 v_source:=coalesce(p.raw_import_json#>'{manual_order_edit,data}',p.raw_import_json->'reviewed_receipt','{}');
 v_subtotal:=p.total_order_cost-coalesce(p.shipping_cost,0)-coalesce(p.tax_amount,0)
   -coalesce(nullif(v_source->>'other_charges','')::numeric,0)+coalesce(nullif(v_source->>'discount','')::numeric,0);
 select sum(greatest(coalesce(quantity*unit_cost,0),0)),sum(greatest(coalesce(quantity,0),0)) into v_weight,v_units
 from purchase_items where purchase_id=p_id and coalesce(raw_import_json->>'manual_order_removed','false')<>'true';
 -- Reverse the existing landed allocation into editable merchandise shares. A
 -- metadata-only correction never round-trips these shares back into costs.
 v_cents:=greatest(v_subtotal,0)*100;
 with shares as (
   select i.*,case when v_weight>0 then greatest(coalesce(quantity*unit_cost,0),0)/v_weight
     when v_units>0 then greatest(coalesce(quantity,0),0)/v_units else 0 end w
   from purchase_items i where purchase_id=p_id and coalesce(raw_import_json->>'manual_order_removed','false')<>'true'
 ), rounded as (
   select *,floor(v_cents*w) cents,row_number() over(order by v_cents*w-floor(v_cents*w) desc,item_id) rank from shares
 ), allocated as (
   select *,cents+case when rank<=v_cents-sum(cents) over() then 1 else 0 end merchandise_cents from rounded
 ) select coalesce(jsonb_agg(jsonb_build_object(
   'item_id',item_id,'title',title,'supplier_sku',coalesce(supplier_sku,''),'system',coalesce(system,''),
   'quantity',quantity,'line_total',case when v_subtotal is null then null else merchandise_cents/100.0 end,
   'condition',coalesce(condition,'new'),'asin',coalesce(asin,''),'amazon_title',coalesce(amazon_title,''),
   'sell_price',target_price,'exclude_from_purchase_reporting',coalesce(exclude_from_purchase_reporting,false),
   'workflow_status',current_status) order by item_id),'[]') into v_items from allocated;
 v_data:=jsonb_build_object('supplier',p.supplier,'order_id',coalesce(p.supplier_order_id,''),'order_date',p.order_date,
   'currency','USD','notes',coalesce(p.notes,''),'cost_basis',coalesce(v_source->>'cost_basis','itemized'),
   'shipping',p.shipping_cost,'tax',p.tax_amount,'other_charges',coalesce(v_source->'other_charges','0'),
   'discount',coalesce(v_source->'discount','0'),'order_total',p.total_order_cost,'items',v_items);
 return jsonb_build_object('order',v_state->'order','version',md5(v_state::text),'data',v_data);
end $$;

create or replace function public.mbop_order_financial_signature(p_data jsonb) returns jsonb
language sql security invoker set search_path=public,pg_temp as $$
 select jsonb_build_object('cost_basis',coalesce(p_data->>'cost_basis','itemized'),
   'shipping',case when p_data->>'cost_basis'='total_only' then null else coalesce(nullif(p_data->>'shipping','')::numeric,0) end,
   'tax',case when p_data->>'cost_basis'='total_only' then null else coalesce(nullif(p_data->>'tax','')::numeric,0) end,
   'other_charges',case when p_data->>'cost_basis'='total_only' then null else coalesce(nullif(p_data->>'other_charges','')::numeric,0) end,
   'discount',case when p_data->>'cost_basis'='total_only' then null else coalesce(nullif(p_data->>'discount','')::numeric,0) end,
   'order_total',nullif(p_data->>'order_total','')::numeric,
   'items',(select jsonb_agg(jsonb_build_object('item_id',nullif(value->>'item_id',''),
      'quantity',nullif(value->>'quantity','')::numeric,
      'line_total',case when p_data->>'cost_basis'='total_only' then null else nullif(value->>'line_total','')::numeric end)
      order by ordinality) from jsonb_array_elements(p_data->'items') with ordinality))
$$;

-- Published and received units cannot be detached by reducing/removing a source
-- allocation. Snapshot contents remain owned by their original workflows.
create or replace function public.mbop_order_committed_units(p_item uuid) returns integer
language plpgsql security invoker set search_path=public,pg_temp as $$
declare n integer:=0; v integer; v_cogs integer:=0;
begin
 if to_regclass('public.fba_shipment_items') is not null then
   execute 'select coalesce(sum(quantity),0) from public.fba_shipment_items where item_id=$1 and included' into v using p_item; n:=greatest(n,v);
 end if;
 if to_regclass('public.amazon_listing_allocations') is not null then
   execute 'select coalesce(sum(quantity),0) from public.amazon_listing_allocations where source_item_id=$1' into v using p_item; n:=greatest(n,v);
 end if;
 if to_regclass('public.amazon_merchant_inventory_lots') is not null then
   execute 'select coalesce(sum(quantity),0) from public.amazon_merchant_inventory_lots where source_item_id=$1 or listed_item_id=$1' into v using p_item; n:=greatest(n,v);
 end if;
 if to_regclass('public.inbound_shipment_items') is not null then
   execute 'select greatest(coalesce(sum(quantity_expected_in_package),0),coalesce(sum(quantity_received_from_package),0)) from public.inbound_shipment_items where item_id=$1' into v using p_item; n:=greatest(n,v);
 end if;
 if to_regclass('public.amazon_sales_cogs_consumption') is not null then
   execute 'select coalesce(sum(quantity_consumed),0) from public.amazon_sales_cogs_consumption where source_reference_type=''purchase_item'' and source_reference_id=$1::text' into v using p_item; v_cogs:=v_cogs+v;
 end if;
 if to_regclass('public.amazon_inventory_cogs_layers') is not null then
   execute 'select coalesce(sum(quantity_assigned),0) from public.amazon_inventory_cogs_layers where active and source_reference_type=''purchase_item'' and source_reference_id=$1' into v using p_item; v_cogs:=v_cogs+v;
 end if;
 return greatest(n,v_cogs);
end $$;

create or replace function public.mbop_preview_non_ebay_order(p_id uuid,p_data jsonb,p_version text) returns jsonb
language plpgsql security invoker set search_path=public,pg_temp as $$
declare v_current jsonb; v_validation jsonb; v_cost jsonb; v_financial boolean; v_items jsonb;
begin
 v_current:=mbop_get_non_ebay_order(p_id);
 if p_version is distinct from v_current->>'version' then raise exception 'Order or item workflow changed. Close and reopen the order before saving.' using errcode='40001'; end if;
 if jsonb_typeof(p_data->'items') is distinct from 'array' or jsonb_array_length(p_data->'items') not between 1 and 500 then raise exception 'Review between 1 and 500 order items.'; end if;
 if exists(select 1 from jsonb_array_elements(p_data->'items') x where nullif(x->>'item_id','') is not null
   and not exists(select 1 from purchase_items i where i.item_id=(x->>'item_id')::uuid and i.purchase_id=p_id and coalesce(i.raw_import_json->>'manual_order_removed','false')<>'true')) then raise exception 'An item does not belong to this order.'; end if;
 if (select count(*) from jsonb_array_elements(p_data->'items') where nullif(value->>'item_id','') is not null)
   <>(select count(distinct value->>'item_id') from jsonb_array_elements(p_data->'items') where nullif(value->>'item_id','') is not null) then raise exception 'An item appears more than once.'; end if;
 v_financial:=mbop_order_financial_signature(p_data) is distinct from mbop_order_financial_signature(v_current->'data');
 if v_financial then
   v_cost:=mbop_saved_order_costs(p_data);
 else
   -- Validate metadata without requiring a legacy receipt's unknown amounts, or
   -- reallocating already stored unit costs due to reverse-allocation rounding.
   select jsonb_agg(value||jsonb_build_object('line_total',0) order by ordinality) into v_items from jsonb_array_elements(p_data->'items') with ordinality;
   v_validation:=p_data||jsonb_build_object('cost_basis','itemized','shipping',0,'tax',0,'other_charges',0,'discount',0,'order_total',0,'items',v_items);
   perform mbop_saved_order_costs(v_validation);
   select jsonb_agg(x.value||jsonb_build_object('landed_total',i.quantity*i.unit_cost,'average_unit_cost',i.unit_cost,
     'base_quantity',i.quantity,'base_unit_cost',i.unit_cost,'extra_quantity',0,'extra_unit_cost',i.unit_cost) order by x.ordinality)
   into v_items from jsonb_array_elements(p_data->'items') with ordinality x join purchase_items i on i.item_id=(x.value->>'item_id')::uuid;
   v_cost:=jsonb_build_object('order_total',v_current#>'{data,order_total}','items',v_items);
 end if;
 return jsonb_build_object('costs',v_cost,'financial_changed',v_financial);
end $$;

create or replace function public.mbop_save_non_ebay_order(p_id uuid,p_data jsonb,p_version text,p_request uuid,p_submitted_data jsonb default null) returns jsonb
language plpgsql security invoker set search_path=public,pg_temp as $$
declare v_before jsonb; v_preview jsonb; v_cost jsonb; v_line jsonb; v_old purchase_items;
 v_event purchase_order_edit_events; v_hash text; v_financial boolean; v_warning boolean:=false;
 v_id uuid; v_ids uuid[]:='{}'; v_qty integer; v_keep integer; v_committed integer; v_processed boolean;
 v_base integer; v_extra integer; v_part record; v_old_left integer; v_inherited integer; v_new integer;
 v_part_cost numeric; v_result jsonb; v_table text; v_raw jsonb;
begin
 if p_request is null then raise exception 'A save request ID is required.'; end if;
 -- ASIN metadata may become available between network retries. Idempotence is
 -- keyed to the operator's submission, before server-side title hydration.
 v_hash:=md5(jsonb_build_object('purchase_id',p_id,'data',coalesce(p_submitted_data,p_data),'version',p_version)::text);
 perform pg_advisory_xact_lock(hashtextextended('order-edit:'||p_request::text,0));
 select * into v_event from purchase_order_edit_events where request_id=p_request;
 if found then
   if v_event.payload_hash<>v_hash then raise exception 'Save request was reused for different edits.' using errcode='40001'; end if;
   return v_event.result_json;
 end if;
 perform 1 from purchases where purchase_id=p_id for update;
 perform 1 from purchase_items where purchase_id=p_id order by item_id for update;
 v_before:=mbop_non_ebay_order_state(p_id);
 v_preview:=mbop_preview_non_ebay_order(p_id,p_data,p_version);
 v_cost:=v_preview->'costs'; v_financial:=(v_preview->>'financial_changed')::boolean;
 if nullif(btrim(p_data->>'order_id'),'') is not null then
   perform pg_advisory_xact_lock(hashtextextended(lower(btrim(p_data->>'supplier'))||':'||lower(btrim(p_data->>'order_id')),0));
   if exists(select 1 from purchases where purchase_id<>p_id and lower(btrim(supplier))=lower(btrim(p_data->>'supplier')) and lower(btrim(supplier_order_id))=lower(btrim(p_data->>'order_id'))) then raise exception 'This supplier order reference already exists. Review the existing purchase instead.'; end if;
 end if;
 if v_financial then
   -- A short non-waiting lock also protects legacy references stored as text,
   -- which have no FK row lock. If a workflow is active, retry after it finishes.
   foreach v_table in array array['fba_shipment_items','amazon_listing_allocations','amazon_merchant_inventory_lots','inbound_shipment_items','amazon_sales_cogs_consumption','amazon_inventory_cogs_layers'] loop
     if to_regclass('public.'||v_table) is not null then execute format('lock table public.%I in share mode nowait',v_table); end if;
   end loop;
 end if;
 for v_line in select value from jsonb_array_elements(v_cost->'items') loop
   v_id:=nullif(v_line->>'item_id','')::uuid; v_qty:=(v_line->>'quantity')::integer;
   v_base:=(v_line->>'base_quantity')::integer; v_extra:=(v_line->>'extra_quantity')::integer;
   v_old:=null; v_committed:=0; v_keep:=0; v_processed:=false;
   if v_id is not null then
     select * into strict v_old from purchase_items where item_id=v_id and purchase_id=p_id;
     v_ids:=array_append(v_ids,v_id);
     if v_financial then v_committed:=mbop_order_committed_units(v_id); end if;
     if v_qty<v_old.quantity and v_qty<v_committed then raise exception 'Item "%" has % units linked to receiving, listing or COGS. Resolve those allocations before reducing its quantity.',v_old.title,v_committed; end if;
     v_processed:=coalesce(lower(v_old.current_status),'ordered')<>'ordered';
     v_keep:=least(v_old.quantity,v_qty,greatest(v_base,v_extra));
     if v_financial and v_keep<least(v_old.quantity,v_committed) then raise exception 'Item "%" needs separate cent allocations, but its existing units are committed. Split or resolve those workflow allocations before changing these costs.',v_old.title; end if;
     v_warning:=v_warning or v_processed or (v_financial and v_committed>0);
   end if;
   v_raw:=jsonb_build_object('request_id',p_request,'edited_at',now(),'line',v_line);
   if v_id is not null then
     -- Keep the original ID on the largest unit-cost bucket. New units never
     -- acquire verification from an already processed source row.
     if v_extra>v_base then v_part_cost:=(v_line->>'extra_unit_cost')::numeric; v_extra:=v_extra-v_keep;
     else v_part_cost:=(v_line->>'base_unit_cost')::numeric; v_base:=v_base-v_keep; end if;
     update purchase_items set title=btrim(v_line->>'title'),supplier_sku=nullif(btrim(v_line->>'supplier_sku'),''),
       system=nullif(v_line->>'system',''),condition=v_line->>'condition',asin=nullif(v_line->>'asin',''),
       amazon_title=nullif(btrim(v_line->>'amazon_title'),''),target_price=nullif(v_line->>'sell_price','')::numeric,
       exclude_from_purchase_reporting=(v_line->>'exclude_from_purchase_reporting')::boolean,
       exclusion_reason=case when (v_line->>'exclude_from_purchase_reporting')::boolean then 'Non-resale receipt item' else null end,
       quantity=case when v_financial then v_keep else quantity end,
       unit_cost=case when v_financial then v_part_cost else unit_cost end,
       manual_title_override=true,manual_unit_cost_override=true,
       raw_import_json=coalesce(raw_import_json,'{}')||jsonb_build_object('manual_order_edit',v_raw)
     where item_id=v_id;
   end if;
   if not v_financial then continue; end if;
   v_old_left:=case when v_id is null then 0 else least(v_old.quantity,v_qty)-v_keep end;
   for v_part in select v_base qty,(v_line->>'base_unit_cost')::numeric cost union all select v_extra,(v_line->>'extra_unit_cost')::numeric loop
     v_inherited:=least(v_old_left,v_part.qty); v_old_left:=v_old_left-v_inherited;
     for v_new in 0..1 loop
       v_qty:=case when v_new=0 then v_inherited else v_part.qty-v_inherited end;
       if v_qty<=0 then continue; end if;
       insert into purchase_items(purchase_id,title,supplier_sku,system,condition,quantity,unit_cost,asin,amazon_title,target_price,
         current_status,received_date,verified_date,marketplace,current_location_id,manual_title_override,manual_unit_cost_override,
         exclude_from_purchase_reporting,exclusion_reason,raw_import_json)
       values(p_id,btrim(v_line->>'title'),nullif(btrim(v_line->>'supplier_sku'),''),nullif(v_line->>'system',''),v_line->>'condition',v_qty,v_part.cost,
         nullif(v_line->>'asin',''),nullif(btrim(v_line->>'amazon_title'),''),nullif(v_line->>'sell_price','')::numeric,
         case when v_new=0 then v_old.current_status else 'ordered' end,
         case when v_new=0 then v_old.received_date end,case when v_new=0 then v_old.verified_date end,
         case when v_new=0 then v_old.marketplace end,case when v_new=0 then v_old.current_location_id end,true,true,
         (v_line->>'exclude_from_purchase_reporting')::boolean,case when (v_line->>'exclude_from_purchase_reporting')::boolean then 'Non-resale receipt item' end,
         jsonb_build_object('source','non_ebay_order_edit','source_item_id',v_id,'manual_order_edit',v_raw));
     end loop;
   end loop;
 end loop;
 if v_financial then
   for v_old in select * from purchase_items where purchase_id=p_id and not(item_id=any(v_ids))
     and coalesce(raw_import_json->>'manual_order_removed','false')<>'true'
     and coalesce(raw_import_json#>>'{manual_order_edit,request_id}','')<>p_request::text loop
     v_committed:=mbop_order_committed_units(v_old.item_id);
     if v_committed>0 then raise exception 'Item "%" has linked receiving, listing or COGS units. Resolve those allocations before removing it.',v_old.title; end if;
     update purchase_items set current_status='cancelled',exclude_from_purchase_reporting=true,exclusion_reason='Removed from non-eBay order',
       raw_import_json=coalesce(raw_import_json,'{}')||jsonb_build_object('manual_order_removed',true,'manual_order_edit',jsonb_build_object('request_id',p_request,'edited_at',now())) where item_id=v_old.item_id;
   end loop;
 end if;
 update purchases set supplier=btrim(p_data->>'supplier'),supplier_order_id=nullif(btrim(p_data->>'order_id'),''),order_date=(p_data->>'order_date')::date,
   notes=nullif(btrim(p_data->>'notes'),''),total_order_cost=case when v_financial then (v_cost->>'order_total')::numeric else total_order_cost end,
   shipping_cost=case when v_financial then (v_cost->>'shipping')::numeric else shipping_cost end,
   tax_amount=case when v_financial then (v_cost->>'tax')::numeric else tax_amount end,
   raw_import_json=coalesce(raw_import_json,'{}')||jsonb_build_object('manual_order_edit',jsonb_build_object('request_id',p_request,'edited_at',now(),'data',p_data))
 where purchase_id=p_id;
 if v_financial and (select sum(quantity*unit_cost) from purchase_items where purchase_id=p_id and coalesce(raw_import_json->>'manual_order_removed','false')<>'true')<>(v_cost->>'order_total')::numeric then raise exception 'Saved unit allocations do not reconcile with the order total.'; end if;
 v_result:=jsonb_build_object('purchase_id',p_id,'warnings',case when v_warning then jsonb_build_array('Processed item details changed. Existing receiving, listing and COGS snapshots retain their original values; review affected downstream records.') else '[]'::jsonb end);
 insert into purchase_order_edit_events(request_id,purchase_id,payload_hash,before_state,after_state,reviewed_data,cost_snapshot,result_json)
 values(p_request,p_id,v_hash,v_before,mbop_non_ebay_order_state(p_id),p_data,v_cost,v_result);
 return v_result;
end $$;

revoke all on function public.mbop_saved_order_costs(jsonb),public.mbop_non_ebay_order_state(uuid),public.mbop_get_non_ebay_order(uuid),public.mbop_order_financial_signature(jsonb),public.mbop_order_committed_units(uuid),public.mbop_preview_non_ebay_order(uuid,jsonb,text),public.mbop_save_non_ebay_order(uuid,jsonb,text,uuid,jsonb) from public,anon,authenticated;
grant execute on function public.mbop_saved_order_costs(jsonb),public.mbop_non_ebay_order_state(uuid),public.mbop_get_non_ebay_order(uuid),public.mbop_order_financial_signature(jsonb),public.mbop_order_committed_units(uuid),public.mbop_preview_non_ebay_order(uuid,jsonb,text),public.mbop_save_non_ebay_order(uuid,jsonb,text,uuid,jsonb) to service_role;

-- Added units on older manually entered supplier orders need the same explicit
-- physical verification entry point as receipt-entered Ordered units.
create or replace view public.vw_purchase_intake_receiving with (security_invoker=true) as
 select v.* from public.vw_purchases_dashboard v
 join public.purchases p on p.purchase_id=v.purchase_id
 join public.purchase_items pi on pi.item_id=v.item_id
 where v.current_status='ordered' and not coalesce(pi.exclude_from_purchase_reporting,false)
   and lower(btrim(p.supplier))<>'ebay'
   and (p.raw_import_json->'manual_order_edit' is not null
     or exists(select 1 from public.purchase_intake_drafts d where d.purchase_id=v.purchase_id and d.status='saved'));
