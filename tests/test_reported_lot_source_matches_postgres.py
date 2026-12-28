"""Synthetic PostgreSQL guards for existing source-to-provider-lot corroboration."""
import unittest,uuid
from test_reported_sale_lot_links_postgres import ReportedLotLinks
from test_mf_listing_batches import ROOT,lit,js
class LotSourceMatches(unittest.TestCase):
 sql=classmethod(ReportedLotLinks.sql.__func__)
 @classmethod
 def setUpClass(cls):
  ReportedLotLinks.setUpClass.__func__(cls);cls.sql('alter table non_ebay_purchase_cogs_sources add primary key(non_ebay_purchase_cogs_source_id)');cls.sql((ROOT/'supabase/migrations/20261228053000_mbop_reported_lot_source_matches.sql').read_text())
 def setUp(self):
  ReportedLotLinks.setUp(self);self.sql('select mbop_link_reported_sale_lots('+js([self.pair])+',true)');self.lots=[dict(report_sha256=self.sha,source_row=2)]
 def call(self,apply=True,ok=True):return self.sql('select mbop_match_reported_lot_sources('+js(self.lots)+','+str(apply).lower()+');',ok)
 def reject(self,mutation):self.sql('begin;'+mutation+';select mbop_match_reported_lot_sources('+js(self.lots)+',true);',False)
 def test_real_source_fk_preview_apply_replay_without_consumption(self):
  self.call(False);self.assertEqual(self.sql('select count(*) from amazon_acquisition_lot_source_matches'),'0');self.call();self.call();self.assertEqual(self.sql('select source_item_id::text from amazon_acquisition_lot_source_matches'),self.item);self.assertEqual(self.sql('select sum(quantity) from vw_amazon_reported_lot_source_links'),'1');self.assertEqual(self.sql('select sum(total_cogs) from amazon_sales_cogs_consumption'),'12.34')
 def test_unknown_condition_preserved_known_mismatch_rejected(self):
  self.sql("update purchase_items set condition='unknown'");self.call();self.assertEqual(self.sql('select source_condition from amazon_acquisition_lot_source_matches'),'unknown');self.sql('truncate amazon_acquisition_lot_source_matches');self.sql("update purchase_items set condition='new'");self.reject("update amazon_sales_order_items set condition_id='UsedGood'")
 def test_global_fingerprint_and_manual_split_guards(self):
  self.reject(f"insert into purchase_items(item_id,purchase_id,asin,quantity,unit_cost,condition) values(gen_random_uuid(),{lit(self.po)},'ASIN',1,12.34,'new')");self.reject('update purchase_items set manual_split_child=true')
 def test_exact_closing_not_only_available_capacity(self):
  self.reject("update purchase_items set quantity=2;update amazon_reported_acquisition_lots set initial_quantity=2,raw_source=jsonb_set(raw_source,'{Initial Quantity}','\"2\"')")
 def test_received_non_ebay_source_remains_condition_unknown(self):
  n=str(uuid.uuid4());self.sql(f"delete from purchase_items;insert into non_ebay_purchase_cogs_sources(non_ebay_purchase_cogs_source_id,received_by_prep_center_quantity,quantity,damaged_quantity,asin,order_date,unit_cost,supplier) values({lit(n)},1,1,0,'ASIN','2026-01-01',12.34,'eBay');update amazon_sales_cogs_consumption set source_reference_type='non_ebay_purchase_cogs_source',source_reference_id={lit(n)};");self.call();self.assertEqual(self.sql('select non_ebay_source_id::text from amazon_acquisition_lot_source_matches'),n);self.assertEqual(self.sql('select source_condition from amazon_acquisition_lot_source_matches'),'unknown');self.reject('update non_ebay_purchase_cogs_sources set damaged_quantity=1')
if __name__=='__main__':unittest.main()
