-- Separate immutable qualified evidence; never joins generic physical cost layers.
create table public.amazon_qualified_fifo_valuations (
 valuation_id uuid primary key default gen_random_uuid(),
 snapshot_id uuid not null references public.amazon_fba_inventory_snapshots(amazon_fba_inventory_snapshot_id),
 seller_sku text not null, asin text not null, fnsku text not null, snapshot_at timestamptz not null,
 quantity integer not null check(quantity>0), total_cost numeric(14,4) not null check(total_cost>0),
 basis text not null check(basis='dated_source_fifo'),
 source_layers jsonb not null check(jsonb_typeof(source_layers)='array' and jsonb_array_length(source_layers)>0),
 movement_proof jsonb not null, assumptions jsonb not null check(jsonb_typeof(assumptions)='array'),
 recorded_gross_sales_cogs numeric(14,4) not null check(recorded_gross_sales_cogs>=0),
 modeled_gross_sales_cogs numeric(14,4) not null check(modeled_gross_sales_cogs>=0),
 evidence_sha256 text not null unique check(evidence_sha256 ~ '^[0-9a-f]{64}$'),
 created_at timestamptz not null default now(), unique(snapshot_id,seller_sku,asin,fnsku)
);
alter table public.amazon_qualified_fifo_valuations enable row level security;
revoke all on public.amazon_qualified_fifo_valuations from public,anon,authenticated;
grant select,insert on public.amazon_qualified_fifo_valuations to service_role;
create function public.mbop_guard_qualified_fifo_valuation() returns trigger language plpgsql security invoker set search_path=public as $$
declare s record; l jsonb; pi record; po record; receipt record; q integer:=0; amount numeric:=0; ids uuid[]:='{}'; sid uuid; used integer;
begin
 if TG_OP<>'INSERT' then raise exception 'Qualified evidence is immutable';end if;
 perform pg_advisory_xact_lock(hashtext('qualified_fifo_valuation'));
 select * into strict s from amazon_fba_inventory_snapshots where amazon_fba_inventory_snapshot_id=new.snapshot_id;
 if s.marketplace_id<>'ATVPDKIKX0DER' or s.seller_sku<>new.seller_sku or s.asin<>new.asin or s.fnsku is distinct from new.fnsku or s.captured_at<>new.snapshot_at or s.fulfillable_quantity<>new.quantity or s.total_quantity<>new.quantity or new.snapshot_at<>(select max(captured_at) from amazon_fba_inventory_snapshots) then raise exception 'Exact current fully fulfillable snapshot required';end if;
 if exists(select 1 from amazon_inventory_cogs_layers where active and seller_sku=new.seller_sku and asin=new.asin) then raise exception 'Active physical cost overlap';end if;
 -- Closure flags/hash attest a separately reviewed manifest, not DB-reconstructed events.
 if coalesce(new.movement_proof->>'basis','')<>'dated_source_fifo' or coalesce(new.movement_proof->>'source_sha256','')!~'^[0-9a-f]{64}$' or coalesce(new.movement_proof->>'closed','')<>'true' or coalesce(new.movement_proof->>'net_zero_reclassification_closed','')<>'true' or coalesce(new.movement_proof->>'return_dispositions_closed','')<>'true' or not(new.assumptions @> '["dated_source_fifo","net_zero_reclassification_closed","return_dispositions_closed","no_serial_identity","no_financial_mutation"]'::jsonb) then raise exception 'Explicit closed movement proof and assumptions required';end if;
 if (new.movement_proof->>'opening_units')::integer+(new.movement_proof->>'received_units')::integer+(new.movement_proof->>'restored_return_units')::integer-(new.movement_proof->>'gross_shipped_units')::integer-(new.movement_proof->>'removed_units')::integer-(new.movement_proof->>'lost_units')::integer is distinct from new.quantity then raise exception 'Movement quantity does not close';end if;
 for l in select value from jsonb_array_elements(new.source_layers) loop
  if not(l ?& array['purchase_item_id','receipt_item_id','remaining_quantity','unit_cost','purchase_date','receipt_observed_at']) or exists(select 1 from jsonb_each(l) x where x.value='null'::jsonb) then raise exception 'Incomplete source proof';end if;
  sid=(l->>'purchase_item_id')::uuid;
  if sid=any(ids) then raise exception 'Duplicate source';end if;ids=array_append(ids,sid);
  select * into strict pi from purchase_items where item_id=sid;
  select * into strict po from purchases where purchase_id=pi.purchase_id;
  select * into strict receipt from fba_shipment_items where fba_shipment_item_id=(l->>'receipt_item_id')::uuid;
  if pi.asin<>new.asin or pi.unit_cost is distinct from (l->>'unit_cost')::numeric or pi.unit_cost<=0 or receipt.item_id is distinct from sid or receipt.asin is distinct from new.asin or receipt.seller_sku is distinct from new.seller_sku or receipt.fnsku is distinct from new.fnsku or receipt.included is distinct from true or receipt.unit_cost is distinct from pi.unit_cost or coalesce(receipt.received_quantity,0)<(l->>'remaining_quantity')::integer or (l->>'remaining_quantity')::integer<=0 then raise exception 'Exact source and received quantity/cost required';end if;
  select coalesce(sum(quantity_consumed),0) into used from amazon_sales_cogs_consumption where source_reference_type='purchase_item' and source_reference_id::text=sid::text;
  if exists(select 1 from amazon_inventory_cogs_layers a where a.active and a.source_reference_type='purchase_item' and a.source_reference_id::text=sid::text) or used+(l->>'remaining_quantity')::integer>pi.quantity or exists(select 1 from amazon_merchant_inventory_lots m where m.source_item_id=sid) then raise exception 'Source capacity or cross-channel claim';end if;
  if exists(select 1 from amazon_qualified_fifo_valuations v cross join lateral jsonb_array_elements(v.source_layers) x where x->>'purchase_item_id'=sid::text) then raise exception 'Source already claimed by qualified evidence';end if;
  -- Canonical order_date is a DATE; receipt observation is not physical receipt time.
  if po.order_date is null or (l->>'purchase_date')::date is distinct from po.order_date::date or receipt.availability_last_checked_at is null or (l->>'receipt_observed_at')::timestamptz is distinct from receipt.availability_last_checked_at or receipt.availability_last_checked_at>new.snapshot_at or po.order_date::date>(receipt.availability_last_checked_at at time zone 'America/Los_Angeles')::date then raise exception 'Canonical purchase date / received observation mismatch';end if;
  if exists(select 1 from fba_shipment_items other where other.item_id=sid and other.included and other.fba_shipment_item_id<>receipt.fba_shipment_item_id and other.quantity>0) or exists(select 1 from fba_shipment_source_items other where other.source_type='purchase_item' and other.source_row_id=sid and other.included and other.quantity>0) then raise exception 'Other included shipment claim requires review';end if;
  if receipt.quantity>pi.quantity or coalesce(receipt.received_quantity,0)>receipt.quantity then raise exception 'Received/source capacity mismatch';end if;
  q=q+(l->>'remaining_quantity')::integer;amount=amount+(l->>'remaining_quantity')::integer*pi.unit_cost;
 end loop;
 if q<>new.quantity or amount<>new.total_cost then raise exception 'Original layer quantities/costs do not close';end if;
 return new;
end $$;
create trigger mbop_qualified_fifo_guard before insert or update or delete on public.amazon_qualified_fifo_valuations for each row execute function public.mbop_guard_qualified_fifo_valuation();
revoke all on function public.mbop_guard_qualified_fifo_valuation() from public,anon,authenticated;

-- Read-time revalidation: immutable evidence does not reserve inventory capacity.
-- Later source consumption or competing claims invalidate display eligibility.
create view public.vw_qualified_fifo_valuation_evidence with (security_invoker=true) as
select v.*,
 exists(select 1 from amazon_inventory_cogs_layers a where a.active and a.seller_sku=v.seller_sku and a.asin=v.asin) as current_physical_overlap,
 exists(select 1 from amazon_fba_inventory_snapshots s where s.amazon_fba_inventory_snapshot_id=v.snapshot_id and s.marketplace_id='ATVPDKIKX0DER' and s.seller_sku=v.seller_sku and s.asin=v.asin and s.fnsku=v.fnsku and s.captured_at=v.snapshot_at and s.fulfillable_quantity=v.quantity and s.total_quantity=v.quantity and s.fulfillable_quantity>0)
 and not exists(
  select 1 from jsonb_array_elements(v.source_layers) l
  left join purchase_items pi on pi.item_id=(l->>'purchase_item_id')::uuid
  left join purchases po on po.purchase_id=pi.purchase_id
  left join fba_shipment_items r on r.fba_shipment_item_id=(l->>'receipt_item_id')::uuid
  where pi.item_id is null or pi.quantity is null or pi.quantity<=0 or pi.unit_cost is null or pi.unit_cost<=0 or r.quantity is null or r.quantity<=0 or r.quantity>pi.quantity or r.received_quantity>r.quantity or (l->>'remaining_quantity')::integer>r.quantity or pi.asin is distinct from v.asin or pi.unit_cost is distinct from (l->>'unit_cost')::numeric
   or po.order_date is distinct from (l->>'purchase_date')::date
   or r.item_id is distinct from pi.item_id or r.included is distinct from true
   or r.seller_sku is distinct from v.seller_sku or r.asin is distinct from v.asin or r.fnsku is distinct from v.fnsku
   or r.unit_cost is distinct from pi.unit_cost or r.received_quantity is null or r.received_quantity<(l->>'remaining_quantity')::integer
   or r.availability_last_checked_at is null or r.availability_last_checked_at<(l->>'receipt_observed_at')::timestamptz
   or pi.quantity < (l->>'remaining_quantity')::integer + coalesce((select sum(c.quantity_consumed) from amazon_sales_cogs_consumption c where c.source_reference_type='purchase_item' and c.source_reference_id::text=pi.item_id::text),0)
   or exists(select 1 from amazon_inventory_cogs_layers a where a.active and a.source_reference_type='purchase_item' and a.source_reference_id::text=pi.item_id::text)
   or exists(select 1 from amazon_merchant_inventory_lots m where m.source_item_id=pi.item_id)
   or exists(select 1 from fba_shipment_items o where o.item_id=pi.item_id and o.included and o.quantity>0 and o.fba_shipment_item_id<>r.fba_shipment_item_id)
   or exists(select 1 from fba_shipment_source_items o where o.source_type='purchase_item' and o.source_row_id=pi.item_id and o.included and o.quantity>0)
 ) as current_source_valid
from public.amazon_qualified_fifo_valuations v;
revoke all on public.vw_qualified_fifo_valuation_evidence from public,anon,authenticated;
grant select on public.vw_qualified_fifo_valuation_evidence to service_role;
