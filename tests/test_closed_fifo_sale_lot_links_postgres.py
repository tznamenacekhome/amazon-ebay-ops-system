"""Disposable PostgreSQL guards for metadata-only complete retained FIFO links."""
import unittest,datetime
from test_proven_proxy_cost_recovery_postgres import ProvenProxyRecovery
from test_mf_listing_batches import ROOT,lit,js
class ClosedFifoLinks(unittest.TestCase):
 sql=classmethod(ProvenProxyRecovery.sql.__func__)
 @classmethod
 def setUpClass(cls):
  ProvenProxyRecovery.setUpClass.__func__(cls)
  cls.sql((ROOT/'supabase/migrations/20261228161000_mbop_closed_fifo_reported_sale_links.sql').read_text())
 def setUp(self):
  ProvenProxyRecovery.setUp(self)
  self.sql("update amazon_sales_profitability set cogs=12.34,cogs_source='mbop_fifo',net_profit=72.66;update amazon_sales_cogs_consumption set source_reference_type='purchase_item',source_reference_id="+lit(self.item)+",unit_cogs=12.34,total_cogs=12.34,cost_source='mbop_fifo';")
  self.pair=dict(cohort='canonical',amazon_order_item_id='ITEM',report_sha256=self.sha,source_row=2,demand_set_sha256=self.dsha,signature_sha256=self.sig)
 def call(self,apply=True,ok=True):return self.sql('select mbop_link_closed_fifo_sale_lots('+js([self.pair])+','+str(apply).lower()+');',ok)
 def reject(self,mutation):self.sql('begin;'+mutation+';select mbop_link_closed_fifo_sale_lots('+js([self.pair])+',true);',False)
 def another_lot(self,purchased='2025-01-03'):
  raw={'MSKU':'SKU','ASIN':'ASIN','Supplier':'eBay','Date Purchased':datetime.date.fromisoformat(purchased).strftime('%m/%d/%Y'),'Origin':'Listed on 01/04/2025','Cost/Unit':'12.34','Initial Quantity':'1','Remaining':'1'}
  self.sql(f"update amazon_acquisition_lot_reports set source_row_count=2;insert into amazon_reported_acquisition_lots values({lit(self.sha)},3,'SKU','ASIN','ebay',{lit(purchased)},'2025-01-04',null,1,1,12.34,{js(raw)})")
 def test_multiple_price_feasible_lots_need_unique_FIFO_and_exact_closing(self):
  self.another_lot();self.call(False);self.assertEqual(self.sql('select count(*) from amazon_reported_sale_lot_links'),'0');self.call();self.call();self.assertEqual(self.sql('select sum(quantity) from amazon_reported_sale_lot_links'),'1');self.assertEqual(self.sql('select cogs from amazon_sales_profitability'),'12.34');self.assertEqual(self.sql('select quantity_consumed from amazon_sales_cogs_consumption'),'1');self.assertEqual(self.sql('select source_row from amazon_reported_sale_lot_links'),'2')
 def test_unknown_source_condition_is_preserved(self):
  self.sql("update purchase_items set condition='unknown'");self.call();self.assertEqual(self.sql('select source_condition from amazon_reported_sale_lot_links'),'unknown');self.assertEqual(self.sql('select condition from purchase_items'),'unknown')
 def test_same_day_ordering_or_unexplained_closing_stays_pending(self):
  self.another_lot('2025-01-01');self.call(ok=False)
 def test_cost_marketplace_supplier_and_prior_source_conflict(self):
  self.reject('update amazon_sales_profitability set cogs=12.35');self.reject("update amazon_sales_orders set marketplace_id='OTHER'");self.reject("update amazon_reported_acquisition_lots set supplier_norm='other'");self.reject("update amazon_sales_cogs_consumption set source_reference_id=gen_random_uuid()::text")
 def test_owned_stock_capacity_and_duplicate_actual_claim_are_protected(self):
  self.reject(f"insert into amazon_inventory_cogs_layers values(true,1,'purchase_item',{lit(self.item)},null)");self.reject(f"insert into amazon_sales_cogs_consumption values(gen_random_uuid(),'OTHER','OTHERITEM','purchase_item',{lit(self.item)},'SKU','ASIN',1,12.34,12.34,'mbop_fifo')")
 def test_edited_origin_is_not_listing_proof(self):
  self.reject("update amazon_reported_acquisition_lots set raw_source=jsonb_set(raw_source,'{Origin}',to_jsonb('Edited on 01/02/2025'::text))")
 def test_quantity_or_replacement_not_relaxed(self):
  self.reject('update amazon_sales_order_items set quantity_shipped=2');self.reject('update amazon_sales_orders set is_replacement_order=true')
if __name__=='__main__':unittest.main()
