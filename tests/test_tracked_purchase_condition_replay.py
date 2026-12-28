import unittest,copy,sys,xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'integrations'))
from ebay_purchase_condition import ConditionResolver,refresh_tracked_unknown,KEY,NS
from test_ebay_purchase_condition import transaction,response
class Replay(unittest.TestCase):
 def row(self):return {'item_id':'synthetic','condition':'unknown','tracking_number':'unchanged','unit_cost':12,'quantity':1,'raw_import_json':{'Transaction':{'TransactionID':'42','Item':{'Item':{'ItemID':'298485678151'}}}}}
 def test_initial_defer_then_tracked_replay_exact_condition(self):
  class EbayQuotaPaused(Exception):resource='trading';reason='protected_operational_capacity'
  first=ConditionResolver(Mock(side_effect=EbayQuotaPaused()));self.assertEqual(first.resolve(transaction(),'secret')['reason'],'trading_reserve')
  row=self.row();before=copy.deepcopy(row);persist=Mock(return_value=True);second=ConditionResolver(Mock(return_value=response()))
  counts=refresh_tracked_unknown([transaction()],[row],second,'secret',persist);self.assertEqual(counts['metadata_recorded'],1);self.assertEqual(persist.call_args.args[1]['condition'],'new');self.assertEqual(row,before)
 def test_manual_known_receiving_cancel_refund_and_duplicates_protected(self):
  for patch in [{'condition':'used_good'},{'raw_import_json':dict(self.row()['raw_import_json'],mbop_receiving_condition={'condition':'unknown'})},{'current_status':'cancelled'},{'current_status':'refunded'},{'manual_split_child':True}]:
   row=self.row();row.update(patch);post=Mock();persist=Mock();refresh_tracked_unknown([transaction()],[row],ConditionResolver(post),'secret',persist);post.assert_not_called();persist.assert_not_called()
  row=self.row();post=Mock();refresh_tracked_unknown([transaction()],[row,copy.deepcopy(row)],ConditionResolver(post),'secret',Mock());post.assert_not_called()
 def test_ceiling_variation_provider_reason_codes(self):
  post=Mock(return_value=response());resolver=ConditionResolver(post)
  for n in range(26):
   t=transaction();t.find('e:TransactionID',NS).text=str(n+1);r=resolver.resolve(t,'secret')
  self.assertEqual(post.call_count,25);self.assertEqual(r['reason'],'call_limit')
  for provider,expected in [(response(item='123456789012'),'provider_identity_mismatch'),(response(condition='9999'),'provider_unmapped_condition'),(response(condition=''),'provider_missing_condition')]:self.assertEqual(ConditionResolver(Mock(return_value=provider)).resolve(transaction(),'secret')['reason'],expected)
  post=Mock();self.assertEqual(ConditionResolver(post).resolve(transaction(variation=True),'secret')['reason'],'variation');post.assert_not_called()
 def test_optional_persistence_error_is_not_purchase_failure(self):
  r=refresh_tracked_unknown([transaction()],[self.row()],ConditionResolver(Mock(return_value=response())),'secret',Mock(side_effect=RuntimeError('sensitive text')));self.assertEqual(r['metadata_persist_error'],1)
 def test_warning_ambiguous_and_error_diagnostics_do_not_leak(self):
  for xml,reason in [('<GetItemResponse><Ack>Warning</Ack><Item><ItemID>298485678151</ItemID><ConditionID>1000</ConditionID></Item></GetItemResponse>','provider_error'),('<GetItemResponse><Ack>Success</Ack><Item/><Item/></GetItemResponse>','provider_ambiguous_response')]:
   r=ConditionResolver(Mock(return_value=Mock(content=xml.encode()))).resolve(transaction(),'secret');self.assertEqual(r['reason'],reason);self.assertEqual(r['condition'],'unknown')
  r=ConditionResolver(Mock(side_effect=RuntimeError('secret-provider-body'))).resolve(transaction(),'secret');self.assertEqual(r['reason'],'lookup_error');self.assertNotIn('secret',str(r))
if __name__=='__main__':unittest.main()
