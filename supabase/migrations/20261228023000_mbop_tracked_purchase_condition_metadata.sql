create function public.mbop_record_purchase_condition_lookup(p_item_id uuid,p_expected_raw jsonb,p_condition text,p_evidence jsonb,p_reason text) returns boolean language plpgsql security invoker set search_path=public as $$
declare r purchase_items;raw jsonb;item_identity text;tx_identity text;mapped text;
begin
 if coalesce(p_reason,'') not in ('saved_evidence','getorders_condition','getitem_condition','variation','missing_identity','trading_reserve','trading_pause','call_limit','provider_error','provider_ambiguous_response','provider_missing_condition','provider_identity_mismatch','provider_unmapped_condition','lookup_error') then return false;end if;
 select * into r from purchase_items where item_id=p_item_id for update;
 if not found or lower(coalesce(r.condition,'unknown')) not in ('','unknown') or coalesce(r.manual_split_child,false) or lower(coalesce(r.current_status,'')) like '%cancel%' or lower(coalesce(r.current_status,'')) like '%refund%' then return false;end if;
 raw=coalesce(r.raw_import_json,'{}');
 if raw is distinct from coalesce(p_expected_raw,'{}') or raw ? 'mbop_receiving_condition' then return false;end if;
 if p_evidence is not null then
  item_identity=coalesce(raw#>>'{Transaction,Item,Item,ItemID}',raw#>>'{Transaction,Item,ItemID}');tx_identity=raw#>>'{Transaction,TransactionID}';
  mapped=case p_evidence->>'condition_id' when '1000' then 'new' when '1500' then 'open_box' when '2000' then 'refurbished' when '2500' then 'refurbished' when '3000' then 'used' when '4000' then 'used_verygood' when '5000' then 'used_good' when '6000' then 'used_acceptable' when '7000' then 'for_parts' end;
  if item_identity is null or tx_identity is null or p_evidence->>'item_id' is distinct from item_identity or p_evidence->>'transaction_id' is distinct from tx_identity or coalesce(p_evidence->>'source','') not in ('ebay_getorders_transaction','ebay_getitem_transaction') or mapped is null or mapped is distinct from p_condition or mapped is distinct from p_evidence->>'normalized' then return false;end if;
  raw=jsonb_set(raw,'{mbop_purchase_condition}',p_evidence,true);
 elsif lower(coalesce(p_condition,'unknown')) not in ('','unknown') then return false;end if;
 raw=jsonb_set(raw,'{mbop_purchase_condition_lookup}',jsonb_build_object('reason',p_reason,'observed_at',now()),true);
 update purchase_items set condition=case when p_evidence is null then condition else mapped end,raw_import_json=raw where item_id=p_item_id;
 return true;
end $$;
revoke all on function public.mbop_record_purchase_condition_lookup(uuid,jsonb,text,jsonb,text) from public,anon,authenticated;
grant execute on function public.mbop_record_purchase_condition_lookup(uuid,jsonb,text,jsonb,text) to service_role;
