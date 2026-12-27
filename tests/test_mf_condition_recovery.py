"""Isolated PG acceptance. No production connection or published Docker port."""
import os,sys,json,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from test_mf_deferred_msku import DeferredMSKU
from test_mf_listing_batches import lit,js,ROOT

class ConditionRecovery(DeferredMSKU):
 __unittest_skip__=False
 @classmethod
 def setUpClass(cls):
  super().setUpClass()
  cls.sql((ROOT/'supabase/migrations/20261227190000_mbop_mf_condition_identity_recovery.sql').read_text(encoding='utf-8-sig'))
  cls.sql((ROOT/'supabase/migrations/20261227210000_mbop_inactive_mf_identity.sql').read_text(encoding='utf-8-sig'))
  cls.sql((ROOT/'supabase/migrations/20261227223000_mbop_inactive_owned_inventory_display.sql').read_text(encoding='utf-8-sig'))
 def pending(self,q=4):
  self.sql(f"update amazon_mf_accounts set marketplace_id='ATVPDKIKX0DER';update purchase_items set quantity={q},condition='unknown' where item_id={lit(self.item)}")
  a={'item_id':self.item,'source_type':'purchase_item','purchase_id':self.purchase,'asin':'B07RCCHQLD','condition':'unknown','seller_sku':self.sku,'unit_cost':12.34,'quantity':q,'received_date':'2026-11-01'}
  self.sql(f"select mbop_save_listing_batch({lit(self.batch)},'MF','2026-01-17 17:42','MF test',{js({self.item:str(q)})},'EXACT CSV',{js([a])})")
  self.complete(q,sku=None)
  return self.sql('select id from amazon_merchant_inventory_lots limit 1')
 def plan(self,id):return self.sql(f'select mbop_mf_condition_recovery_plan(array[{lit(id)}::uuid])')
 def test_exact_recovery_shipped64_open_reservation_and_replay(self):
  id=self.pending(65)
  row=self.orderrow(shipped=64,ordered=65,status='PartiallyShipped',second=60);row['marketplace_id']='ATVPDKIKX0DER';self.apply(row)
  self.assertEqual(self.sql('select shipment_shortage from vw_mf_orders'),'64')
  self.offer(self.sku);self.sql(f"update amazon_mf_accounts set offers_success_at={lit((self.t+__import__('datetime').timedelta(seconds=10)).isoformat())}")
  plan=self.plan(id);self.assertEqual(json.loads(plan)[0]['status'],'ready')
  result=json.loads(self.sql(f'select mbop_mf_recover_condition_identity({js(json.loads(plan))})'))
  self.assertEqual(result['shipment_units_added'],64);self.assertEqual(result['reservation_units_after'],1)
  self.assertEqual(self.sql('select shipment_shortage,reservation_shortage from vw_mf_orders'),'0|0')
  self.assertEqual(self.sql('select sum(on_hand),sum(available) from vw_mf_lot_balances'),'1|0')
  self.assertTrue(json.loads(self.sql(f'select mbop_mf_recover_condition_identity({js(json.loads(plan))})'))['replayed'])
  self.assertEqual(self.sql('select count(*),sum(quantity) from amazon_mf_lots'),'1|65')
  self.assertEqual(self.sql('select condition from purchase_items limit 1'),'unknown')
 def test_absent_offer_and_stale_plan_fail_closed(self):
  id=self.pending();self.assertEqual(json.loads(self.plan(id))[0]['status'],'missing_complete_post_listing_offer')
  self.sql(f'select mbop_mf_recover_condition_identity({js(json.loads(self.plan(id)))})',ok=False)
  self.assertEqual(self.sql('select count(*) from amazon_mf_lots'),'0')
 def test_changed_cost_rejects_stale_plan(self):
  id=self.pending();self.offer(self.sku);self.checkpoint();plan=self.plan(id)
  self.sql("update amazon_merchant_inventory_lots set unit_cost=99")
  self.sql(f'select mbop_mf_recover_condition_identity({js(json.loads(plan))})',ok=False)
  self.assertEqual(self.sql('select count(*) from amazon_mf_lots'),'0')
 def test_wrong_asin_condition_and_stale_offer_stay_pending(self):
  id=self.pending();self.offer(self.sku,condition='used_good');self.checkpoint()
  self.assertEqual(json.loads(self.plan(id))[0]['status'],'condition_requires_review')
  self.sql("update amazon_mf_offers set asin='OTHER'")
  self.assertEqual(json.loads(self.plan(id))[0]['status'],'missing_complete_post_listing_offer')
 def test_duplicate_manifest_rejected(self):
  id=self.pending();plan=json.loads(self.plan(id))
  self.sql(f'select mbop_mf_recover_condition_identity({js(plan+plan)})',ok=False)
 def test_forward_known_condition_exact_export_beats_same_asin_ambiguity(self):
  id=self.pending();self.sql("update amazon_merchant_inventory_lots set condition='new'")
  self.offer(self.sku);self.offer('OTHER-SKU');self.checkpoint()
  self.assertEqual(self.sql('select seller_sku from amazon_merchant_inventory_lots'),self.sku)
  self.assertEqual(self.sql('select count(*) from amazon_mf_lots'),'1')
 def test_known_candidate_without_complete_offer_remains_visible(self):
  id=self.pending();self.sql(f"update amazon_merchant_inventory_lots set seller_sku={lit(self.sku)},condition='new'")
  self.sql('select mbop_mf_register_lots()')
  self.assertEqual(self.sql('select count(*) from vw_mf_pending_msku'),'1')
  self.assertEqual(self.sql('select sum(on_hand) from mbop_mf_purchase_balances(array(select listed_item_id from amazon_merchant_inventory_lots))'),'4')
 def test_same_sku_multiple_source_lots_do_not_duplicate_stock(self):
  import uuid
  first=self.pending(4);second_item=str(uuid.uuid4());second_batch=str(uuid.uuid4())
  self.sql(f"insert into purchase_items select (jsonb_populate_record(null::purchase_items,to_jsonb(p)||jsonb_build_object('item_id',{lit(second_item)},'quantity',2,'current_status','received'))).* from purchase_items p where item_id={lit(self.item)}")
  a={'item_id':second_item,'source_type':'purchase_item','purchase_id':self.purchase,'asin':'B07RCCHQLD','condition':'unknown','seller_sku':self.sku,'unit_cost':12.34,'quantity':2}
  self.sql(f"select mbop_save_listing_batch({lit(second_batch)},'MF','2026-01-17 17:42','MF second',{js({second_item:'2'})},'SECOND CSV',{js([a])})")
  self.complete(2,batch=second_batch,sku=None)
  ids=self.sql('select id from amazon_merchant_inventory_lots order by id').splitlines()
  self.offer(self.sku);self.checkpoint()
  plan=json.loads(self.sql('select mbop_mf_condition_recovery_plan(array['+','.join(lit(x)+'::uuid' for x in ids)+'])'))
  self.sql(f'select mbop_mf_recover_condition_identity({js(plan)})')
  self.sql(f'select mbop_mf_recover_condition_identity({js(plan)})')
  self.assertEqual(self.sql('select count(*),sum(quantity) from amazon_mf_lots'),'2|6')
 def test_receiver_correction_conflict_stays_pending(self):
  id=self.pending();self.offer(self.sku);self.checkpoint()
  self.sql("update purchase_items set condition='used_good'")
  self.assertEqual(json.loads(self.plan(id))[0]['status'],'receiver_condition_conflict')
  self.sql(f'select mbop_mf_recover_condition_identity({js(json.loads(self.plan(id)))})',ok=False)
 def test_inactive_exact_positive_quantity_recovery_and_replay(self):
  id=self.pending(2);self.offer(self.sku);self.checkpoint()
  self.sql("update amazon_mf_offers set listing_state='inactive',amazon_quantity=2,listing_status=array['DISCOVERABLE']")
  plan=json.loads(self.plan(id));self.assertEqual(plan[0]['status'],'ready')
  self.assertEqual(plan[0]['observed_listing_state'],'inactive')
  self.sql(f'select mbop_mf_recover_condition_identity({js(plan)})')
  self.assertTrue(json.loads(self.sql(f'select mbop_mf_recover_condition_identity({js(plan)})'))['replayed'])
  self.assertEqual(self.sql('select count(*),sum(quantity) from amazon_mf_lots'),'1|2')
  self.assertEqual(self.sql("select listing_state,amazon_quantity from amazon_mf_offers"),'inactive|2')
  self.assertEqual(self.sql("select condition from amazon_merchant_inventory_lots"),'unknown')
 def test_inactive_zero_or_unknown_quantity_is_not_recovery_evidence(self):
  id=self.pending();self.offer(self.sku);self.checkpoint()
  for q in ('0','null'):
   self.sql(f"update amazon_mf_offers set listing_state='inactive',amazon_quantity={q}")
   self.assertEqual(json.loads(self.plan(id))[0]['status'],'missing_complete_post_listing_offer')
 def test_forward_inactive_requires_exact_export_identity(self):
  id=self.pending();self.sql("update amazon_merchant_inventory_lots set condition='new'")
  self.offer(self.sku);self.sql("update amazon_mf_offers set listing_state='inactive',amazon_quantity=4")
  self.checkpoint()
  self.assertEqual(self.sql('select count(*) from amazon_mf_lots'),'1')
 def test_inactive_without_frozen_exact_sku_stays_pending(self):
  id=self.pending();self.sql("update amazon_merchant_inventory_lots set condition='new'")
  self.offer(self.sku);self.sql("update amazon_mf_offers set listing_state='inactive',amazon_quantity=4;update amazon_listing_allocations set snapshot=snapshot-'seller_sku'")
  self.checkpoint();self.assertEqual(self.sql('select count(*) from amazon_mf_lots'),'0')
 def test_inactive_zero_with_candidate_sku_stays_pending(self):
  id=self.pending();self.offer(self.sku);self.checkpoint()
  self.sql(f"update amazon_merchant_inventory_lots set condition='new',seller_sku={lit(self.sku)};update amazon_mf_offers set listing_state='inactive',amazon_quantity=0")
  self.sql('select mbop_mf_register_lots()');self.assertEqual(self.sql('select count(*) from amazon_mf_lots'),'0')
 def test_inactive_owned_display_does_not_become_active_stock(self):
  id=self.pending(2);self.offer(self.sku);self.checkpoint()
  self.sql("update amazon_mf_offers set listing_state='inactive',amazon_quantity=2,listing_status=array['DISCOVERABLE']")
  plan=json.loads(self.plan(id));self.sql(f'select mbop_mf_recover_condition_identity({js(plan)})')
  self.assertEqual(self.sql("select listing_state,on_hand,available from vw_mf_inventory_listings"),'inactive|2|2')
  self.assertEqual(self.sql("select count(*) from vw_mf_inventory_listings where listing_state='in_stock'"),'0')
  self.assertEqual(self.sql('select unit_cost from amazon_mf_lots'),'12.34')
  self.sql("update amazon_mf_offers set listing_status=array['DELETED']")
  self.assertEqual(self.sql('select count(*) from vw_mf_inventory_listings'),'0')
  self.assertEqual(self.sql('select sum(on_hand) from vw_mf_lot_balances'),'2')
  self.sql("update amazon_mf_offers set listing_status=array['DISCOVERABLE'],observed_at=observed_at-interval '1 day'")
  self.assertEqual(self.sql('select count(*) from vw_mf_inventory_listings'),'0')
 def test_api_roles_denied(self):
  self.sql("set role anon;select mbop_mf_condition_recovery_plan(array[]::uuid[])",ok=False)
  self.sql("set role authenticated;select mbop_mf_recover_condition_identity('[]')",ok=False)

# Only these acceptance cases; inherited tests target the older US fixture contract.
for name in list(dir(ConditionRecovery)):
 if name.startswith('test_') and name not in ConditionRecovery.__dict__:setattr(ConditionRecovery,name,None)
if __name__=='__main__':unittest.main()
