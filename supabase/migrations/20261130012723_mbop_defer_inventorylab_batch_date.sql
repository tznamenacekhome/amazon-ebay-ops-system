-- The InventoryLab batch date is supplied after CSV import, at Mark listed.
-- Existing batches retain their dates; completion still requires p_local.
alter table public.amazon_listing_batches alter column il_batch_local drop not null;
alter table public.amazon_listing_batches add constraint mf_listed_batch_date_required
 check(fulfillment_method <> 'MF' or status not in ('partially_listed','completed') or il_batch_local is not null);

create or replace function public.mbop_save_listing_batch(p_id uuid, p_method text, p_local timestamp, p_reference text, p_selection jsonb, p_csv text default null, p_allocations jsonb default null)
returns jsonb language plpgsql security invoker set search_path = public as $$
declare b public.amazon_listing_batches; a jsonb; s public.purchase_items;
begin
  if p_method not in ('FBA','MF') or p_method is null or nullif(trim(p_reference),'') is null then
    raise exception 'Method and reference are required';
  end if;
  insert into public.amazon_listing_batches(id,fulfillment_method,il_batch_local,external_reference,selection)
    values(p_id,p_method,p_local,p_reference,p_selection) on conflict(id) do nothing;
  select * into strict b from public.amazon_listing_batches where id=p_id for update;
  if b.status <> 'draft' then
    if p_csv is not null then return to_jsonb(b); end if;
    raise exception 'Exported batches are immutable; start a new selection';
  end if;
  if p_csv is not null then
    if jsonb_array_length(p_allocations)=0 or p_allocations is null then raise exception 'No allocations selected'; end if;
    for a in select value from jsonb_array_elements(p_allocations) order by value->>'item_id' loop
      if p_method='MF' and a->>'source_type' <> 'purchase_item' then raise exception 'MF supports received purchase allocations only'; end if;
      if a->>'source_type'='purchase_item' then
        select * into strict s from public.purchase_items where item_id=(a->>'item_id')::uuid for update;
        if s.current_status <> 'received' or s.marketplace='eBay' or s.exclude_from_purchase_reporting or s.asin is distinct from a->>'asin'
          or (a->>'quantity')::integer < 1 or (a->>'quantity')::integer > s.quantity then
          raise exception 'Allocation changed; refresh and review the selection';
        end if;
      end if;
      insert into public.amazon_listing_allocations(batch_id,source_key,source_item_id,purchase_id,snapshot,quantity)
        values(p_id,a->>'item_id',case when a->>'source_type'='purchase_item' then (a->>'item_id')::uuid end,
          (a->>'purchase_id')::uuid,case when a->>'source_type'='purchase_item' then a || jsonb_build_object('purchase_item_snapshot',to_jsonb(s)) else a end,(a->>'quantity')::integer);
    end loop;
  end if;
  update public.amazon_listing_batches set fulfillment_method=p_method,il_batch_local=p_local,external_reference=p_reference,
    selection=p_selection,export_csv=p_csv,exported_at=case when p_csv is not null then now() end,
    status=case when p_csv is not null then 'exported' else 'draft' end,updated_at=now() where id=p_id returning * into b;
  return to_jsonb(b);
end $$;

