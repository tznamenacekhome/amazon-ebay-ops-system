"""Synthetic PostgreSQL regressions for reported acquisition-lot evidence."""
import unittest,uuid
from test_fba_purchase_lot_links_postgres import FbaPurchaseLinks
from test_mf_listing_batches import ROOT,lit,js
class ReportedLotLinks(unittest.TestCase):
 sql=classmethod(FbaPurchaseLinks.sql.__func__)
 @classmethod
 def setUpClass(cls):
  FbaPurchaseLinks.setUpClass.__func__(cls)
  cls.sql("alter table amazon_sales_orders add column sales_channel text,add column source text;create table vw_inventorylab_reported_sales(order_id text,seller_sku text,asin text,channel text,source_order_date date,quantity integer,reported_cogs numeric);")
  cls.sql((ROOT/'supabase/migrations/20261228050000_mbop_reported_sale_lot_links.sql').read_text())
 def setUp(self):
  self.sql('truncate amazon_reported_sale_lot_links,amazon_acquisition_reported_demands,amazon_acquisition_demand_sets,vw_inventorylab_reported_sales;')
  FbaPurchaseLinks.setUp(self)
  self.dsha='c'*64;self.sig='d'*64
  raw=dict(order_id='ORDER',seller_sku='SKU',asin='ASIN',quantity=1,line_cost='12.34',supplier_norm='ebay',order_placed='1/10/2026 2:00:00 AM')
  self.sql(f"insert into amazon_acquisition_demand_sets(demand_set_sha256,source_files,signature_count) values({lit(self.dsha)},'[]',1);insert into amazon_acquisition_reported_demands values({lit(self.dsha)},{lit(self.sig)},'ORDER','SKU','ASIN',1,12.34,'ebay','2026-01-10',1,{js(raw)},'[]');")
  self.pair=dict(cohort='canonical',amazon_order_item_id='ITEM',report_sha256=self.sha,source_row=2,demand_set_sha256=self.dsha,signature_sha256=self.sig)
 def call(self,apply=True,ok=True):return self.sql('select mbop_link_reported_sale_lots('+js([self.pair])+','+str(apply).lower()+');',ok)
 def reject(self,mutation):self.sql('begin;'+mutation+';select mbop_link_reported_sale_lots('+js([self.pair])+',true);',False)
 def test_preserves_unknown_condition_cost_and_consumption(self):
  self.sql("update purchase_items set condition='unknown'");self.call(False);self.assertEqual(self.sql('select count(*) from amazon_reported_sale_lot_links'),'0');self.call();self.call();self.assertEqual(self.sql('select sum(quantity) from amazon_reported_sale_lot_links'),'1');self.assertEqual(self.sql('select source_condition from amazon_reported_sale_lot_links'),'unknown');self.assertEqual(self.sql('select sum(total_cogs) from amazon_sales_cogs_consumption'),'12.34')
 def test_closing_capacity_and_complete_history_guards(self):
  self.reject('update amazon_acquisition_demand_sets set signature_count=2');self.reject('update amazon_acquisition_reported_demands set multiplicity=2');self.reject("update amazon_sales_cogs_consumption set seller_sku='OTHER'")
 def test_existing_purchase_conflict_and_replacement_fail(self):
  self.reject('update amazon_sales_cogs_consumption set source_reference_id=gen_random_uuid()::text');self.reject('update amazon_sales_orders set is_replacement_order=true')
 def test_legacy_US_channel_evidence_is_not_guessed_marketplace(self):
  self.sql("update amazon_sales_orders set marketplace_id=null,sales_channel='Amazon.com',source='amazon_spapi_report_GET_FLAT_FILE_ALL_ORDERS_DATA_BY_ORDER_DATE_GENERAL'");self.call();self.reject("update amazon_sales_orders set sales_channel='Amazon.com.br'")
 def test_reported_history_hides_after_canonical_backfill(self):
  self.sql("delete from amazon_sales_cogs_consumption;delete from amazon_sales_orders;insert into vw_inventorylab_reported_sales values('ORDER','SKU','ASIN','FBA','2026-01-10',1,12.34)");self.pair['cohort']='reported_only';self.pair['amazon_order_item_id']='';self.call();self.assertEqual(self.sql('select count(*) from vw_amazon_reported_sale_lot_links'),'1');self.sql("insert into amazon_sales_orders(amazon_order_id) values('ORDER')");self.assertEqual(self.sql('select count(*) from vw_amazon_reported_sale_lot_links'),'0');self.call(ok=False)
if __name__=='__main__':unittest.main()
