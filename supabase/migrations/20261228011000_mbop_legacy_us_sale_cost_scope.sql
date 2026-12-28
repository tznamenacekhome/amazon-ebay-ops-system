-- Legacy order reports may omit MarketplaceId. Only explicit Amazon.com sales channel supplies US scope.
-- Source orders are never changed; Non-Amazon/unknown channels do not qualify.
create or replace function public.mbop_preserve_exact_inventorylab_cost() returns trigger language plpgsql security invoker set search_path=public as $$
declare evidence amazon_inventorylab_sale_costs; raw_item amazon_sales_order_items; raw_order amazon_sales_orders;
begin
 select * into evidence from amazon_inventorylab_sale_costs where amazon_order_id=new.amazon_order_id and amazon_order_item_id=new.amazon_order_item_id;
 if not found then return new;end if;
 select * into strict raw_item from amazon_sales_order_items where amazon_order_id=new.amazon_order_id and amazon_order_item_id=new.amazon_order_item_id;
 select * into strict raw_order from amazon_sales_orders where amazon_order_id=new.amazon_order_id;
 if coalesce(raw_order.is_replacement_order,false) or raw_item.quantity_shipped is distinct from evidence.quantity or new.quantity is distinct from evidence.quantity
 or new.seller_sku is distinct from evidence.seller_sku or new.asin is distinct from evidence.asin or raw_item.seller_sku is distinct from evidence.seller_sku
 or raw_item.asin is distinct from evidence.asin or coalesce(raw_order.marketplace_id,case when raw_order.sales_channel='Amazon.com' then 'ATVPDKIKX0DER' end) is distinct from evidence.marketplace_id
 or (case when upper(raw_order.fulfillment_channel) in ('AFN','AMAZON') then 'FBA' when upper(raw_order.fulfillment_channel) in ('MFN','MERCHANT') then 'MF' else 'UNKNOWN' end) is distinct from evidence.fulfillment_channel
 then raise exception 'Exact imported cost identity/quantity changed';end if;
 -- Preserve deliberate manual or exact operational FIFO assignments.
 if new.cogs>0 and new.cogs_source in ('manual','mbop_fifo') then return new;end if;
 new.cogs:=evidence.line_cost;new.cogs_source:='inventorylab_legacy';
 if new.data_status not in ('refunded','cancelled','replacement','missing_fees','missing_fulfillment_cost') then
  new.data_status:=case when new.sale_price is null or new.amazon_fees_excluding_fulfillment is null then 'missing_fees'
   when new.fulfillment_cost is null then 'missing_fulfillment_cost' else 'complete' end;
 end if;
 -- A refund/incomplete financial cohort does not establish a full net profit.
 if new.data_status='complete' and new.sale_price is not null and new.amazon_fees_excluding_fulfillment is not null and new.fulfillment_cost is not null then
  new.net_profit:=round(new.sale_price-new.amazon_fees_excluding_fulfillment-new.fulfillment_cost-new.cogs,2);
  new.roi:=case when new.cogs+new.fulfillment_cost>0 then round(new.net_profit/(new.cogs+new.fulfillment_cost),4) else null end;
 else new.net_profit:=null;new.roi:=null;end if;
 return new;
end $$;
