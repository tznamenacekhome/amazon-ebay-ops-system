import unittest
from test_amazon_sales_mf_cogs_postgres import MFCogsPostgres
from test_mf_listing_batches import ROOT
class ReportedHistory(MFCogsPostgres):
 __unittest_skip__=False
 @classmethod
 def setUpClass(cls):
  super().setUpClass();cls.sql((ROOT/'supabase/migrations/20261228020000_mbop_inventorylab_reported_history.sql').read_text())
 def setUp(self):
  super().setUp();self.sql("truncate amazon_inventorylab_reported_sales")
 def insert(self,order='historical',row=2,cost=10):
  return f"insert into amazon_inventorylab_reported_sales(source_sha256,source_row,order_id,seller_sku,asin,channel,source_order_date,quantity,reported_cogs,raw_source) values(repeat('a',64),{row},'{order}','sku','asin','FBA','2024-01-02',2,{cost},'{{}}')"
 def test_canonical_present_and_future_suppression(self):
  self.sql(self.insert());self.assertEqual(self.sql('select count(*) from vw_inventorylab_reported_sales'),'1')
  self.sql("insert into amazon_sales_orders(amazon_order_id) values('historical')");self.assertEqual(self.sql('select count(*) from vw_inventorylab_reported_sales'),'0')
 def test_duplicate_identity_and_zero_rejected(self):
  self.sql(self.insert());self.sql(self.insert(row=3),ok=False);self.sql(self.insert(order='other',row=4,cost=0),ok=False)
 def test_no_consumption_or_canonical_item_created(self):
  before=self.sql('select count(*) from amazon_sales_order_items');self.sql(self.insert());self.assertEqual(self.sql('select count(*) from amazon_sales_order_items'),before);self.assertEqual(self.sql('select count(*) from amazon_sales_cogs_consumption'),'0')
for n in list(dir(ReportedHistory)):
 if n.startswith('test_') and n not in ReportedHistory.__dict__:setattr(ReportedHistory,n,None)
if __name__=='__main__':unittest.main()
