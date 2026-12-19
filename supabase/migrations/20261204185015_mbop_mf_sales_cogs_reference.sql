-- MF stock is already consumed by amazon_mf_shipment_allocations. These rows
-- retain cost provenance only; purchase/FBA FIFO allocators must not consume it again.
-- Preserve every existing accepted source; no historical rows or stock change.
alter table public.amazon_sales_cogs_consumption
  drop constraint amazon_sales_cogs_consumption_reference_type_check;
alter table public.amazon_sales_cogs_consumption
  add constraint amazon_sales_cogs_consumption_reference_type_check
  check (source_reference_type in (
    'purchase_item', 'inventorylab_legacy_valuation',
    'non_ebay_purchase_cogs_source', 'manual_adjustment', 'amazon_mf_lot'
  ));
