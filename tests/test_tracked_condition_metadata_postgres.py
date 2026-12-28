import unittest,json
from test_mf_listing_batches import ListingTransactions,ROOT,lit,js
class MetadataReplay(ListingTransactions):
 __unittest_skip__=False
 @classmethod
 def setUpClass(cls):
  super().setUpClass();cls.sql((ROOT/'supabase/migrations/20261228023000_mbop_tracked_purchase_condition_metadata.sql').read_text())
 def setUp(self):
  super().setUp();self.raw={'Transaction':{'TransactionID':'42','Item':{'Item':{'ItemID':'298485678151'}},'QuantityPurchased':'4'}};self.ev=dict(item_id='298485678151',transaction_id='42',condition_id='1000',normalized='new',source='ebay_getitem_transaction')
  self.sql(f"update purchase_items set condition='unknown',raw_import_json={js(self.raw)} where item_id={lit(self.item)}")
 def call(self,raw=None,evidence=True,reason='getitem_condition'):
  ev=js(self.ev) if evidence else 'null';condition='new' if evidence else 'unknown';return self.sql(f"select mbop_record_purchase_condition_lookup({lit(self.item)},{js(self.raw if raw is None else raw)},{lit(condition)},{ev},{lit(reason)})")
 def test_defer_then_authoritative_metadata_only_replay(self):
  self.assertEqual(self.call(evidence=False,reason='trading_reserve'),'t');raw=json.loads(self.sql(f"select raw_import_json from purchase_items where item_id={lit(self.item)}"));self.assertEqual(self.call(raw=raw),'t');self.assertEqual(self.sql(f"select condition||':'||unit_cost||':'||quantity from purchase_items where item_id={lit(self.item)}"),'new:12.34:4');self.assertEqual(self.sql('select count(*) from purchase_items'),'1')
 def test_manual_and_receiving_and_compare_guard(self):
  self.sql(f"update purchase_items set condition='used_good' where item_id={lit(self.item)}");self.assertEqual(self.call(),'f');self.sql(f"update purchase_items set condition='unknown',raw_import_json=raw_import_json||'{{\"mbop_receiving_condition\":{{}}}}'::jsonb where item_id={lit(self.item)}");self.assertEqual(self.call(),'f')
 def test_wrong_transaction_or_unproven_source_rejected(self):
  self.ev['transaction_id']='43';self.assertEqual(self.call(),'f');self.ev['transaction_id']='42';self.ev.pop('source');self.assertEqual(self.call(),'f')
for n in list(dir(MetadataReplay)):
 if n.startswith('test_') and n not in MetadataReplay.__dict__:setattr(MetadataReplay,n,None)
if __name__=='__main__':unittest.main()
