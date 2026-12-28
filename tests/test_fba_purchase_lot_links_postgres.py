"""Synthetic isolated PostgreSQL tests for accounting-only FBA lot corroboration."""
import unittest,uuid
from test_sale_acquisition_links_postgres import AcquisitionLinks
from test_mf_listing_batches import ROOT,lit,js
class FbaPurchaseLinks(unittest.TestCase):
 sql=classmethod(AcquisitionLinks.sql.__func__)
 @classmethod
 def setUpClass(cls):
  AcquisitionLinks.setUpClass.__func__(cls)
  cls.sql("alter table purchase_items add column manual_split_parent_item_id uuid;alter table purchases add column supplier text,add column supplier_order_id text;alter table non_ebay_purchase_cogs_sources add column asin text,add column order_date date,add column unit_cost numeric,add column supplier text;")
  cls.sql((ROOT/'supabase/migrations/20261228043000_mbop_fba_purchase_lot_links.sql').read_text())
 def setUp(self):
  self.sql('truncate amazon_fba_purchase_lot_links,amazon_reported_acquisition_lots,amazon_acquisition_lot_reports,amazon_sale_acquisition_links,amazon_sales_cogs_consumption,purchase_items,purchases,non_ebay_purchase_cogs_sources,amazon_sales_orders,amazon_sales_order_items,amazon_sales_profitability,amazon_merchant_inventory_lots,amazon_inventory_cogs_layers cascade;')
  self.po,self.item,self.cid=[str(uuid.uuid4()) for _ in range(3)];self.sha='a'*64
  raw={'MSKU':'SKU','ASIN':'ASIN','Supplier':'eBay','Date Purchased':'01/01/2026','Origin':'Listed on 01/02/2026','Cost/Unit':'12.34','Initial Quantity':'1','Remaining':'0'}
  self.sql(f"insert into purchases(purchase_id,order_date,supplier) values({lit(self.po)},'2026-01-01','eBay');insert into purchase_items(item_id,purchase_id,asin,quantity,unit_cost,condition) values({lit(self.item)},{lit(self.po)},'ASIN',1,12.34,'new');insert into amazon_acquisition_lot_reports(report_sha256,source_file,source_row_count) values({lit(self.sha)},'synthetic.csv',1);insert into amazon_reported_acquisition_lots values({lit(self.sha)},2,'SKU','ASIN','ebay','2026-01-01','2026-01-02',null,1,0,12.34,{js(raw)});insert into amazon_sales_orders values('ORDER','2026-01-10Z','Shipped','AFN','ATVPDKIKX0DER',false);insert into amazon_sales_order_items values('ORDER','ITEM',null,'SKU','ASIN',1);insert into amazon_sales_cogs_consumption values({lit(self.cid)},'ORDER','ITEM','purchase_item',{lit(self.item)},'SKU','ASIN',1,12.34,12.34);insert into amazon_sales_profitability values('ORDER','ITEM',12.34);")
  self.pair=dict(consumption_id=self.cid,report_sha256=self.sha,source_row=2,sale_report_sha256='b'*64,sale_source_row=2,sale_export={'Order ID':'ORDER','MSKU':'SKU','ASIN':'ASIN','Quantity Shipped':'1','Buy Cost':'(12.34)','Supplier':'eBay','Order Placed':'1/10/2026 2:00:00 AM'})
 def call(self,apply=True,ok=True):return self.sql('select mbop_link_fba_purchase_lots('+js([self.pair])+','+str(apply).lower()+');',ok)
 def reject(self,mutation):self.sql('begin;'+mutation+';select mbop_link_fba_purchase_lots('+js([self.pair])+',true);',False)
 def test_preview_apply_replay_preserves_facts(self):
  self.call(False);self.assertEqual(self.sql('select count(*) from amazon_fba_purchase_lot_links'),'0');self.call();self.call();self.assertEqual(self.sql('select count(*) from amazon_fba_purchase_lot_links'),'1');self.assertEqual(self.sql('select sum(total_cogs) from amazon_sales_cogs_consumption'),'12.34');self.assertEqual(self.sql('select condition from purchase_items'),'new')
 def test_unknown_sale_not_mismatch_but_source_unknown_is(self):
  self.call();self.reject("update purchase_items set condition='unknown'");self.reject("update amazon_sales_order_items set condition_id='UsedGood'")
 def test_global_source_uniqueness_and_stock_capacity(self):
  self.reject(f"insert into purchase_items(item_id,purchase_id,asin,quantity,unit_cost,condition) values(gen_random_uuid(),{lit(self.po)},'ASIN',1,12.34,'new')")
  self.reject(f"insert into amazon_merchant_inventory_lots(id,source_item_id,quantity) values(gen_random_uuid(),{lit(self.item)},1)")
  self.reject(f"insert into amazon_inventory_cogs_layers values(true,1,'purchase_item',{lit(self.item)},null)")
 def test_provider_identity_cost_and_date_guards(self):
  for key,value in [('ASIN','OTHER'),('Buy Cost','(13.34)'),('Buy Cost',''),('Order Placed','1/1/2026 1:00:00 AM')]:
   original=self.pair['sale_export'][key];self.pair['sale_export'][key]=value;self.call(ok=False);self.pair['sale_export'][key]=original
 def test_replacement_split_and_incomplete_report_rejected(self):
  self.reject('update amazon_sales_orders set is_replacement_order=true');self.reject('update purchase_items set manual_split_child=true');self.reject('update amazon_acquisition_lot_reports set source_row_count=2')
 def test_normal_consumption_uuid_regeneration(self):
  self.call();new=str(uuid.uuid4());self.sql('update amazon_sales_cogs_consumption set consumption_id='+lit(new));self.pair['consumption_id']=new;self.call();self.assertEqual(self.sql('select current_consumption_still_matches::text from vw_amazon_fba_purchase_lot_links'),'true')
if __name__=='__main__':unittest.main()
