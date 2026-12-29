-- Preserve every existing source label and distinguish documented user evidence from estimates.
alter table public.amazon_sales_profitability drop constraint amazon_sales_profitability_cogs_source_check;
alter table public.amazon_sales_profitability add constraint amazon_sales_profitability_cogs_source_check check(cogs_source in ('mbop_fifo','inventorylab_legacy','manual','missing','documented_user_purchase_cost','user_comparable_estimate'));
