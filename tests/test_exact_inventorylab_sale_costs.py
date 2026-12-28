import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from test_amazon_sales_mf_cogs_postgres import MFCogsPostgres
from test_mf_listing_batches import ROOT
class ExactImport(MFCogsPostgres):
 __unittest_skip__=False
 @classmethod
 def setUpClass(cls):
  super().setUpClass()
  cls.sql((ROOT/'supabase/migrations/20261228010000_mbop_exact_inventorylab_sale_costs.sql').read_text())
  cls.sql((ROOT/'supabase/migrations/20261228011000_mbop_legacy_us_sale_cost_scope.sql').read_text())
 def setUp(self):
  super().setUp();self.sql("truncate amazon_inventorylab_sale_costs;delete from amazon_sales_order_items;insert into amazon_sales_order_items(amazon_order_id,amazon_order_item_id,seller_sku,asin,quantity_shipped) values('order','item','MF-SKU','ASIN',2);insert into amazon_inventorylab_sale_costs values('order','item','MF-SKU','ASIN','US','MF',2,20.50,repeat('a',64),2,'synthetic','{}',now())")
 def test_line_total_and_recalculation_replay_without_consumption(self):
  self.sql("insert into amazon_sales_profitability(amazon_order_id,amazon_order_item_id,seller_sku,asin,quantity,sale_price,amazon_fees_excluding_fulfillment,fulfillment_cost) values('order','item','MF-SKU','ASIN',2,60,5,4)")
  self.assertEqual(self.sql('select cogs,net_profit,data_status from amazon_sales_profitability'),'20.50|30.50|complete')
  self.sql("update amazon_sales_profitability set cogs=null,cogs_source='missing',data_status='missing_cogs'")
  self.assertEqual(self.sql('select cogs from amazon_sales_profitability'),'20.50')
  self.assertEqual(self.sql('select count(*) from amazon_sales_cogs_consumption'),'0')
 def test_refund_and_missing_financials_keep_net_unknown(self):
  self.sql("insert into amazon_sales_profitability(amazon_order_id,amazon_order_item_id,seller_sku,asin,quantity,data_status) values('order','item','MF-SKU','ASIN',2,'refunded')")
  self.assertEqual(self.sql("select cogs,data_status,net_profit is null from amazon_sales_profitability"),'20.50|refunded|t')
 def test_changed_identity_rejected(self):
  self.sql("insert into amazon_sales_profitability(amazon_order_id,amazon_order_item_id,seller_sku,asin,quantity) values('order','item','WRONG','ASIN',2)",ok=False)
 def test_quantity_and_channel_drift_rejected(self):
  self.sql("insert into amazon_sales_profitability(amazon_order_id,amazon_order_item_id,seller_sku,asin,quantity) values('order','item','MF-SKU','ASIN',3)",ok=False)
  self.sql("update amazon_sales_orders set fulfillment_channel='AFN' where amazon_order_id='order'")
  self.sql("insert into amazon_sales_profitability(amazon_order_id,amazon_order_item_id,seller_sku,asin,quantity) values('order','item','MF-SKU','ASIN',2)",ok=False)
  self.sql("update amazon_sales_orders set fulfillment_channel='MFN' where amazon_order_id='order'")
 def test_unverified_zero_cost_rejected(self):
  self.sql("update amazon_inventorylab_sale_costs set line_cost=0",ok=False)
 def test_explicit_legacy_us_scope_without_mutating_order(self):
  self.sql("update amazon_sales_orders set marketplace_id=null,sales_channel='Amazon.com' where amazon_order_id='order';update amazon_inventorylab_sale_costs set marketplace_id='ATVPDKIKX0DER'")
  self.sql("insert into amazon_sales_profitability(amazon_order_id,amazon_order_item_id,seller_sku,asin,quantity) values('order','item','MF-SKU','ASIN',2)")
  self.assertEqual(self.sql('select cogs from amazon_sales_profitability'),'20.50')
  self.assertEqual(self.sql("select marketplace_id is null from amazon_sales_orders where amazon_order_id='order'"),'t')
  self.sql("delete from amazon_sales_profitability;update amazon_sales_orders set sales_channel='Non-Amazon' where amazon_order_id='order'")
  self.sql("insert into amazon_sales_profitability(amazon_order_id,amazon_order_item_id,seller_sku,asin,quantity) values('order','item','MF-SKU','ASIN',2)",ok=False)
  self.sql("update amazon_sales_orders set marketplace_id='US',sales_channel=null where amazon_order_id='order'")
 def test_missing_fee_flag_not_overridden_by_numeric_placeholders(self):
  self.sql("insert into amazon_sales_profitability(amazon_order_id,amazon_order_item_id,seller_sku,asin,quantity,sale_price,amazon_fees_excluding_fulfillment,fulfillment_cost,data_status) values('order','item','MF-SKU','ASIN',2,60,0,0,'missing_fees')")
  self.assertEqual(self.sql('select cogs,data_status,net_profit is null from amazon_sales_profitability'),'20.50|missing_fees|t')
 def test_positive_fifo_preserved(self):
  self.sql("insert into amazon_sales_profitability(amazon_order_id,amazon_order_item_id,seller_sku,asin,quantity,cogs,cogs_source) values('order','item','MF-SKU','ASIN',2,25,'mbop_fifo')")
  self.assertEqual(self.sql('select cogs from amazon_sales_profitability'),'25.00')
for n in list(dir(ExactImport)):
 if n.startswith('test_') and n not in ExactImport.__dict__:setattr(ExactImport,n,None)
if __name__=='__main__':unittest.main()
