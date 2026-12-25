-- MBOP production project froeucjkcepuhgwisped.
-- Operator explicitly requested order 17-15550-62845 be marked delivered.
-- Delivered date is the manual confirmation timestamp, not a claimed carrier scan.
do $$
declare
  shipment public.inbound_shipments%rowtype;
  confirmed_at timestamptz := clock_timestamp();
begin
  select s.* into strict shipment
  from public.inbound_shipments s
  join public.purchases p on p.purchase_id = s.purchase_id
  where p.supplier_order_id = '17-15550-62845'
    and p.purchase_id = '1fd095a6-471c-42db-9c1b-3a5ae1b3bd09'
    and s.inbound_shipment_id = '1fd1bba3-70c3-4482-a65d-532864f5d32d'
    and s.tracking_number = 'GFUS01088991770624'
  for update of s;

  if not exists (
    select 1 from public.inbound_shipment_items l
    join public.purchase_items i on i.item_id = l.item_id
    where l.inbound_shipment_id = shipment.inbound_shipment_id
      and i.item_id = '77bd5474-b0b7-4fbb-9d54-0535c20970ad'
      and i.purchase_id = shipment.purchase_id and i.quantity = 5
  ) then
    raise exception 'The expected order/item/package identity changed; review before updating.';
  end if;

  if not (coalesce(shipment.raw_tracking_json, '{}'::jsonb) ? 'manual_delivery_confirmation') then
    update public.inbound_shipments
    set shipment_status = 'delivered', normalized_status = 'delivered',
      delivered_date = coalesce(shipment.delivered_date, confirmed_at),
      updated_at = confirmed_at,
      raw_tracking_json = coalesce(shipment.raw_tracking_json, '{}'::jsonb) ||
        jsonb_build_object('manual_delivery_confirmation', jsonb_build_object(
          'source', 'operator_request', 'confirmed_at', confirmed_at,
          'order_id', '17-15550-62845',
          'reason', 'Operator requested delivered status to receive and list this unsupported GOFO Express shipment.',
          'carrier_delivery_timestamp_known', shipment.delivered_date is not null,
          'before', jsonb_build_object('shipment_status', shipment.shipment_status,
            'normalized_status', shipment.normalized_status, 'carrier_status', shipment.carrier_status,
            'delivered_date', shipment.delivered_date)))
    where inbound_shipment_id = shipment.inbound_shipment_id;
  end if;

  update public.purchase_items
  set current_status = 'delivered',
      notes = concat_ws(E'\n', nullif(notes, ''),
        '2026-12-21: Delivery manually confirmed at operator request; GOFO Express tracking unsupported. Carrier delivery scan/time unverified. Receiving quantities remain unverified.')
  where item_id = '77bd5474-b0b7-4fbb-9d54-0535c20970ad'
    and purchase_id = shipment.purchase_id
    and current_status not in ('received','listed','return_pending','return_opened','cancelled','delivered');
end;
$$;
