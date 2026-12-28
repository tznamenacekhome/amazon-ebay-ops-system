import unittest
from test_amazon_sales_mf_cogs_postgres import MFCogsPostgres
from test_mf_listing_batches import ROOT
class RemainingEvidence(MFCogsPostgres):
 __unittest_skip__=False
 @classmethod
 def setUpClass(cls):
  super().setUpClass();cls.sql("create table amazon_fba_inventory_snapshots(captured_at timestamptz);insert into amazon_fba_inventory_snapshots values('2026-01-01')")
  cls.sql((ROOT/'supabase/migrations/20261228021000_mbop_reported_remaining_valuation.sql').read_text())
 def setUp(self):
  super().setUp();self.sql('truncate amazon_inventorylab_remaining_evidence')
 def insert(self,sha='a',date='2026-01-02',sq=2,pq=2,value=20,status='matched',homogeneous='true',zero='false',evidence='{}'):
  return f"insert into amazon_inventorylab_remaining_evidence values(repeat('{sha}',64),'sku','asin','{date}','2026-01-01',{sq},{pq},{pq},{value},'{status}',{homogeneous},{zero},'{evidence}')"
 def test_latest_report_not_accumulated_and_stale_detected(self):
  self.sql(self.insert());self.sql(self.insert(sha='b',date='2026-01-03'));self.assertEqual(self.sql('select count(*) from vw_inventorylab_remaining_evidence'),'1')
  self.sql("insert into amazon_fba_inventory_snapshots values('2026-01-04')");self.assertEqual(self.sql('select snapshot_is_latest from vw_inventorylab_remaining_evidence'),'f')
 def test_quantity_and_zero_provenance_fail_closed(self):
  self.sql(self.insert(pq=3),ok=False);self.sql(self.insert(value=0,homogeneous='false',zero='true'),ok=False)
  self.sql(self.insert(value=0,homogeneous='false',zero='true',evidence='{"zero_provenance":"operator-confirmed synthetic free receipt"}'))
 def test_source_duplicate_and_no_consumption(self):
  before=self.sql('select count(*) from amazon_sales_order_items');self.sql(self.insert());self.sql(self.insert(),ok=False);self.assertEqual(self.sql('select count(*) from amazon_sales_order_items'),before);self.assertEqual(self.sql('select count(*) from amazon_sales_cogs_consumption'),'0')
 def test_negative_source_conflict_withholds_valuation(self):
  self.sql("insert into amazon_inventorylab_remaining_evidence values(repeat('c',64),'conflict','asin','2026-01-02','2026-01-01',0,1,-1,null,'source_conflict',false,false,'{\"negative_remaining_rows\":[{\"Remaining\":-2}]}')")
  self.assertEqual(self.sql('select reported_value is null from amazon_inventorylab_remaining_evidence'),'t')
 def test_equal_save_time_reports_do_not_double_count(self):
  self.sql(self.insert());self.sql(self.insert(sha='b'));self.assertEqual(self.sql('select count(*) from vw_inventorylab_remaining_evidence'),'1')
for n in list(dir(RemainingEvidence)):
 if n.startswith('test_') and n not in RemainingEvidence.__dict__:setattr(RemainingEvidence,n,None)
if __name__=='__main__':unittest.main()
