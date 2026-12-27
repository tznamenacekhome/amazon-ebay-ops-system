-- Inactive is not absent: exact positive-quantity MF identity remains owned inventory.
-- No buyability, listing status, Amazon quantity or purchase-condition mutation.
create or replace function public.mbop_mf_condition_recovery_plan(p_ids uuid[]) returns jsonb
language sql stable security invoker set search_path=public as $$
 select coalesce(jsonb_agg(to_jsonb(x) order by x.id),'[]'::jsonb) from (
 select m.id,m.allocation_id,m.asin,m.quantity,m.unit_cost,m.condition purchase_condition,
 source.condition receiver_condition,m.seller_sku before_sku,a.snapshot->>'seller_sku' exported_sku,m.listed_at,
 account.id account_id,account.marketplace_id,account.offers_success_at,
 o.condition observed_listing_condition,o.observed_at,o.seller_sku candidate_sku,
 o.listing_state observed_listing_state,o.amazon_quantity observed_listing_quantity,
 case when exists(select 1 from amazon_mf_lots l where l.listing_lot_id=m.id) then 'already_registered'
 when b.fulfillment_method<>'MF' or b.status not in ('completed','partially_listed') then 'batch_not_confirmed'
 when nullif(a.snapshot->>'seller_sku','') is null then 'missing_export_sku'
 when m.seller_sku is not null and m.seller_sku<>a.snapshot->>'seller_sku' then 'sku_conflict'
 when account.id is null then 'account_unresolved'
 when o.seller_sku is null then 'missing_complete_post_listing_offer'
 when public.mbop_mf_condition(source.condition) not in ('unknown','') and public.mbop_mf_condition(source.condition)<>public.mbop_mf_condition(o.condition) then 'receiver_condition_conflict'
 when public.mbop_mf_condition(m.condition) not in ('unknown','') and public.mbop_mf_condition(m.condition)<>public.mbop_mf_condition(o.condition) then 'condition_conflict'
 when public.mbop_mf_condition(o.condition)<>'new' then 'condition_requires_review'
 else 'ready' end status
 from amazon_merchant_inventory_lots m
 join amazon_listing_allocations a on a.id=m.allocation_id
 join amazon_listing_batches b on b.id=a.batch_id
 join purchase_items source on source.item_id=m.listed_item_id
 left join amazon_mf_accounts account on account.configured and account.marketplace_id='ATVPDKIKX0DER'
   and (select count(*) from amazon_mf_accounts where configured)=1
 left join amazon_mf_offers o on o.account_id=account.id and o.asin=m.asin
   and o.seller_sku=a.snapshot->>'seller_sku'
   and o.observed_at>=account.offers_success_at and o.observed_at>=m.listed_at
   and account.offers_success_at>=m.listed_at
   and (o.listing_state in ('in_stock','out_of_stock','unknown') or (o.listing_state='inactive' and o.amazon_quantity>0 and o.seller_sku=a.snapshot->>'seller_sku'))
 where m.id=any(p_ids)
 ) x
$$;
revoke all on function public.mbop_mf_condition_recovery_plan(uuid[]) from public,anon,authenticated;
grant execute on function public.mbop_mf_condition_recovery_plan(uuid[]) to service_role;

create or replace function public.mbop_mf_recover_condition_identity(p_plan jsonb) returns jsonb
language plpgsql security invoker set search_path=public as $$
declare ids uuid[]; entry jsonb; current_plan jsonb; account uuid; before_shipped bigint; after_shipped bigint;
 before_reserved bigint; after_reserved bigint; n integer:=0;
begin
 if jsonb_typeof(p_plan)<>'array' or jsonb_array_length(p_plan) not between 1 and 500 then raise exception 'Bounded exact plan required'; end if;
 select array_agg((v->>'id')::uuid order by v->>'id') into ids from jsonb_array_elements(p_plan) v;
 if cardinality(ids)<>(select count(distinct x) from unnest(ids) x) then raise exception 'Duplicate lots';end if;
 -- Serialize against offer/order synchronization and overlapping identity recovery.
 perform 1 from amazon_mf_accounts where configured order by id for update;
 perform 1 from amazon_merchant_inventory_lots where id=any(ids) order by id for update;
 perform 1 from purchase_items where item_id in(select listed_item_id from amazon_merchant_inventory_lots where id=any(ids)) order by item_id for update;
 current_plan:=mbop_mf_condition_recovery_plan(ids);
 if current_plan is distinct from p_plan then
  -- An exact replay may have changed only identity registration fields. Never add stock twice.
  if cardinality(ids)=(select count(*) from jsonb_array_elements(p_plan) e
    join amazon_merchant_inventory_lots m on m.id=(e->>'id')::uuid
    join amazon_mf_lots l on l.listing_lot_id=m.id
    where l.account_id=(e->>'account_id')::uuid and l.asin=e->>'asin'
      and l.seller_sku=e->>'candidate_sku' and l.condition=e->>'observed_listing_condition'
      and l.quantity=(e->>'quantity')::integer and l.unit_cost is not distinct from (e->>'unit_cost')::numeric
      and m.listing_condition_evidence->>'seller_sku'=e->>'candidate_sku'
      and m.listing_condition_evidence->>'observed_at'=e->>'observed_at') then
    return jsonb_build_object('registered',0,'replayed',true);
  end if;
  raise exception 'Recovery evidence changed; regenerate and review plan';
 end if;
 for entry in select value from jsonb_array_elements(current_plan) loop
  if entry->>'status'='already_registered' then continue;end if;
  if entry->>'status'<>'ready' then raise exception 'Unresolved lot %: %',entry->>'id',entry->>'status';end if;
  account:=(entry->>'account_id')::uuid;
  update amazon_merchant_inventory_lots set seller_sku=entry->>'candidate_sku',msku_reconciled_at=now(),
   listing_condition_evidence=jsonb_build_object('source','exact_export_and_complete_post_listing_mf_offer',
    'account_id',account,'marketplace_id',entry->>'marketplace_id','seller_sku',entry->>'candidate_sku',
    'asin',entry->>'asin','condition',entry->>'observed_listing_condition','observed_at',entry->>'observed_at',
    'offers_success_at',entry->>'offers_success_at','listing_state',entry->>'observed_listing_state',
    'amazon_quantity',entry->'observed_listing_quantity','original_purchase_condition',entry->>'purchase_condition')
   where id=(entry->>'id')::uuid;
  -- Original acquisition quantity/cost/lineage. Existing event allocator removes already shipped units first.
  insert into amazon_mf_lots(account_id,listing_lot_id,seller_sku,asin,condition,quantity,unit_cost,acquired_at,stock_start_at)
  select account,m.id,m.seller_sku,m.asin,public.mbop_mf_condition(entry->>'observed_listing_condition'),m.quantity,m.unit_cost,
   coalesce((a.snapshot->>'order_date')::timestamptz,m.listed_at),least(m.listed_at,b.il_batch_local at time zone b.business_timezone)
  from amazon_merchant_inventory_lots m join amazon_listing_allocations a on a.id=m.allocation_id
  join amazon_listing_batches b on b.id=a.batch_id where m.id=(entry->>'id')::uuid
  on conflict(listing_lot_id) do nothing;
  n:=n+1;
 end loop;
 select coalesce(sum(quantity),0) into before_shipped from amazon_mf_shipment_allocations;
 select coalesce(sum(reserved),0) into before_reserved from amazon_mf_lot_allocations;
 for account in select id from amazon_mf_accounts where configured loop perform mbop_mf_allocate(account);end loop;
 select coalesce(sum(quantity),0) into after_shipped from amazon_mf_shipment_allocations;
 select coalesce(sum(reserved),0) into after_reserved from amazon_mf_lot_allocations;
 if after_shipped<before_shipped then raise exception 'Shipment allocation regression';end if;
 return jsonb_build_object('registered',n,'shipment_units_added',after_shipped-before_shipped,
  'reservation_units_before',before_reserved,'reservation_units_after',after_reserved,
  'plan_after',mbop_mf_condition_recovery_plan(ids));
end $$;
revoke all on function public.mbop_mf_recover_condition_identity(jsonb) from public,anon,authenticated;
grant execute on function public.mbop_mf_recover_condition_identity(jsonb) to service_role;

-- Forward registration remains conservative for unknown physical condition. Known condition
-- may select the immutable exact export SKU instead of failing on unrelated same-ASIN offers.
create or replace function public.mbop_mf_register_lots() returns void language plpgsql security invoker set search_path=public as $$
declare aid uuid;
begin
 select id into aid from public.amazon_mf_accounts where configured for update;
 if aid is null or (select count(*) from amazon_mf_accounts where configured)<>1 then return;end if;
 update amazon_merchant_inventory_lots m set seller_sku=c.sku,msku_reconciled_at=now()
 from (
  select m2.id,min(o.seller_sku) sku from amazon_merchant_inventory_lots m2
  join amazon_listing_allocations a on a.id=m2.allocation_id
  join amazon_mf_accounts account on account.id=aid
  join amazon_mf_offers o on o.account_id=aid and o.asin=m2.asin
   and o.condition=mbop_mf_condition(m2.condition)
   and o.observed_at>=account.offers_success_at and o.observed_at>=m2.listed_at
   and account.offers_success_at>=m2.listed_at
   and (o.listing_state in ('in_stock','out_of_stock','unknown') or (o.listing_state='inactive' and o.amazon_quantity>0 and o.seller_sku=a.snapshot->>'seller_sku'))
   and (nullif(a.snapshot->>'seller_sku','') is null or o.seller_sku=a.snapshot->>'seller_sku')
  where m2.seller_sku is null and mbop_mf_condition(m2.condition)<>'unknown'
  group by m2.id having count(distinct o.seller_sku)=1
 ) c where m.id=c.id and m.seller_sku is null;
 insert into amazon_mf_lots(account_id,listing_lot_id,seller_sku,asin,condition,quantity,unit_cost,acquired_at,stock_start_at)
 select aid,m.id,m.seller_sku,m.asin,mbop_mf_condition(m.condition),m.quantity,m.unit_cost,
  coalesce((a.snapshot->>'order_date')::timestamptz,m.listed_at),least(m.listed_at,b.il_batch_local at time zone b.business_timezone)
 from amazon_merchant_inventory_lots m join amazon_listing_allocations a on a.id=m.allocation_id
 join amazon_listing_batches b on b.id=a.batch_id
 join amazon_mf_accounts account on account.id=aid
 join amazon_mf_offers o on o.account_id=aid and o.seller_sku=m.seller_sku and o.asin=m.asin
  and o.condition=mbop_mf_condition(m.condition) and o.observed_at>=account.offers_success_at
  and o.observed_at>=m.listed_at and account.offers_success_at>=m.listed_at
  and (o.listing_state in ('in_stock','out_of_stock','unknown') or (o.listing_state='inactive' and o.amazon_quantity>0 and o.seller_sku=a.snapshot->>'seller_sku'))
 where m.seller_sku is not null and mbop_mf_condition(m.condition)<>'unknown'
 on conflict(listing_lot_id) do nothing;
 perform mbop_mf_allocate(aid);
end $$;

