-- MBOP: retain a local return-needed item for eBay resale. No marketplace writes.
create or replace function public.mbop_keep_problem_item_for_ebay(
  p_case_id uuid,
  p_notes text default null
) returns jsonb
language plpgsql
security invoker
set search_path = ''
as $$
declare
  v_item_id uuid;
  v_item public.purchase_items%rowtype;
  v_case public.order_problem_cases%rowtype;
  v_event public.order_problem_events%rowtype;
  v_now timestamptz := now();
  v_notes text := nullif(btrim(p_notes), '');
begin
  if length(v_notes) > 4000 then
    raise exception using errcode = '22023', message = 'Workflow note must be at most 4000 characters.';
  end if;

  select purchase_item_id into v_item_id from public.order_problem_cases where problem_case_id = p_case_id;
  if not found then
    raise exception using errcode = '22023', message = 'Order problem episode not found.';
  end if;
  -- Match the item-before-case lock order used by other inventory recovery actions.
  select * into v_item from public.purchase_items where item_id = v_item_id for update;
  if not found then
    raise exception using errcode = '22023', message = 'Purchase item not found.';
  end if;
  select * into v_case from public.order_problem_cases where problem_case_id = p_case_id for update;
  if not found or v_case.purchase_item_id is distinct from v_item.item_id
    or v_case.purchase_id is distinct from v_item.purchase_id then
    raise exception using errcode = '22023', message = 'Order problem item scope changed; reload the order.';
  end if;

  -- A retry must never reset an item subsequently received or listed.
  if not v_case.is_open and v_case.workflow_state = 'closed_no_refund'
    and v_case.resolved_reason = 'kept_for_ebay_resale' then
    select * into v_event from public.order_problem_events
      where problem_case_id = p_case_id and event_source = 'operator'
        and event_type = 'close_no_refund' and raw_json->>'action' = 'keep_for_ebay'
      order by event_at desc, created_at desc limit 1;
    return jsonb_build_object('case', to_jsonb(v_case), 'event', to_jsonb(v_event));
  end if;

  if not v_case.is_open or v_case.workflow_state <> 'return_needed'
    or v_case.problem_type not in ('return_needed', 'not_as_listed', 'buyer_choice')
    or v_case.problem_source not in ('receiving_return_pending', 'manual', 'derived_order_problem')
    or v_item.current_status is distinct from 'return_pending'
    or coalesce(v_item.exclude_from_purchase_reporting, false) then
    raise exception using errcode = '22023', message = 'Only an open local Return Needed item can be kept for eBay resale.';
  end if;

  if exists (
    select 1 from jsonb_each(to_jsonb(v_case)) field
    where field.key = any(array[
      'ebay_return_id', 'ebay_inquiry_id', 'ebay_case_id', 'ebay_return_opened_at',
      'partial_refund_offered_at', 'partial_refund_accepted_at', 'partial_refund_amount',
      'actual_refund_amount', 'refund_due_at', 'refund_received_at',
      'label_available_at', 'return_label_printed_at', 'return_tracking_number',
      'return_shipped_at', 'seller_received_return_at', 'replacement_promised_at',
      'replacement_shipped_at', 'replacement_received_at', 'replacement_tracking_number',
      'escalated_at', 'closed_at'
    ]) and nullif(btrim(field.value #>> '{}'), '') is not null
  ) then
    raise exception using errcode = '22023', message = 'Resolve the existing eBay return, case, replacement or refund before choosing eBay resale.';
  end if;
  if exists (select 1 from public.order_problem_cases
    where purchase_item_id = v_item.item_id and is_open and problem_case_id <> p_case_id) then
    raise exception using errcode = '22023', message = 'Resolve the other open problem for this item first.';
  end if;

  update public.purchase_items set marketplace = 'eBay', current_status = 'delivered'
    where item_id = v_item.item_id;
  -- Preserve quantities and prior receiving evidence; reopen only unverified return links.
  update public.inbound_shipment_items
    set resolution_status = 'open', resolved_at = null, resolution_reason = null, resolved_by = null
    where item_id = v_item.item_id and not coalesce(received_verified, false)
      and resolution_status = 'return_pending';

  update public.order_problem_cases set
    workflow_state = 'closed_no_refund', is_open = false, needs_response = false,
    closed_at = v_now, updated_at = v_now, resolved_reason = 'kept_for_ebay_resale',
    next_action = null, next_action_due_at = null,
    notes = case when v_notes is null then notes
      when nullif(btrim(notes), '') is null then v_notes else notes || E'\n' || v_notes end
    where problem_case_id = p_case_id returning * into v_case;

  -- Existing syncs recognize this terminal operator event and preserve the closure.
  insert into public.order_problem_events(problem_case_id, event_type, event_source, event_at, message, raw_json)
    values (p_case_id, 'close_no_refund', 'operator', v_now,
      'Kept for eBay resale instead of return. Sent to Receiving with eBay selected.',
      jsonb_build_object('action', 'keep_for_ebay', 'notes', v_notes,
        'previous_status', v_item.current_status, 'previous_marketplace', v_item.marketplace,
        'marketplace', 'eBay', 'receiving_required', true)) returning * into v_event;
  return jsonb_build_object('case', to_jsonb(v_case), 'event', to_jsonb(v_event));
end;
$$;

revoke all on function public.mbop_keep_problem_item_for_ebay(uuid, text) from public, anon, authenticated;
grant execute on function public.mbop_keep_problem_item_for_ebay(uuid, text) to service_role;
comment on function public.mbop_keep_problem_item_for_ebay(uuid, text) is
  'Atomic, retry-safe local return disposition. Selects eBay and returns the item to Receiving without changing its cost or verifying receipt.';
