import unittest
from test_amazon_sales_mf_cogs_postgres import MFCogsPostgres
from test_mf_listing_batches import ROOT
class ReportedRefunds(MFCogsPostgres):
 __unittest_skip__=False
 @classmethod
 def setUpClass(cls):
  super().setUpClass();cls.sql((ROOT/'supabase/migrations/20261228022000_mbop_reported_refund_evidence.sql').read_text())
 def setUp(self):
  super().setUp();self.sql('truncate amazon_inventorylab_reported_refunds')
 def insert(self,event='a',source='b',scope='reported_history',item='null'):
  return f"insert into amazon_inventorylab_reported_refunds(event_sha256,source_sha256,source_row,order_id,seller_sku,asin,return_date,source_order_date,reported_quantity,reported_return_amount,reported_disposition,overlap_scope,channel,canonical_item_id,raw_source) values(repeat('{event}',64),repeat('{source}',64),2,'historical','sku','asin','2024-02-02','2024-01-02',1,-20,'Provider Sellable','{scope}','FBA',{item},'{{}}')"
 def test_event_deduplicates_across_files(self):
  self.sql(self.insert());self.sql(self.insert(source='c'),ok=False)
 def test_source_dates_signed_amount_and_disposition_preserved(self):
  self.sql(self.insert());self.assertEqual(self.sql("select reported_return_amount||':'||reported_disposition||':'||(return_date<>source_order_date) from amazon_inventorylab_reported_refunds"),'-20:Provider Sellable:true')
 def test_no_canonical_mutation_or_fabricated_mapping(self):
  before=self.sql('select count(*) from amazon_sales_order_items');self.sql(self.insert());self.sql(self.insert(event='d',source='e',scope='canonical_reported_only',item="'invented'"),ok=False);self.assertEqual(self.sql('select count(*) from amazon_sales_order_items'),before);self.assertEqual(self.sql('select count(*) from amazon_sales_cogs_consumption'),'0')
 def test_alternate_fingerprint_cannot_duplicate_same_event_time(self):
  self.sql(self.insert());self.sql(self.insert(event='c',source='d'),ok=False)
for n in list(dir(ReportedRefunds)):
 if n.startswith('test_') and n not in ReportedRefunds.__dict__:setattr(ReportedRefunds,n,None)
if __name__=='__main__':unittest.main()
