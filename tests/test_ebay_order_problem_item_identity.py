import copy
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'integrations'))
import ebay_sync_order_problem_returns as sync

class Query:
    def __init__(self, db, table): self.db,self.table,self.filters,self.payload= db,table,[],None
    def select(self,*a): return self
    def eq(self,k,v): self.filters.append(lambda r:r.get(k)==v); return self
    def neq(self,k,v): self.filters.append(lambda r:r.get(k)!=v); return self
    def in_(self,k,v): self.filters.append(lambda r:r.get(k) in v); return self
    def order(self,*a,**k): return self
    def limit(self,*a): return self
    def update(self,p): self.payload=p; return self
    def insert(self,p): self.db.rows.setdefault(self.table,[]).append(copy.deepcopy(p)); return self
    def execute(self):
        rows=[r for r in self.db.rows.get(self.table,[]) if all(f(r) for f in self.filters)]
        if self.payload:
            for r in rows:r.update(copy.deepcopy(self.payload))
        return SimpleNamespace(data=copy.deepcopy(rows))
class DB:
    def __init__(self):
        self.rows={'purchases':[{'purchase_id':'order','supplier_order_id':'08-15431-10959'}],
          'purchase_items':[dict(item_id='goose',purchase_id='order',supplier_sku='168842366201-10085448752308',current_status='return_opened'),dict(item_id='harvest',purchase_id='order',supplier_sku='168842308530-10085448752408',current_status='return_pending')],
          'order_problem_cases':[dict(problem_case_id='case-goose',purchase_id='order',purchase_item_id='goose',is_open=True,workflow_state='return_shipped',ebay_return_id='5335158778',return_tracking_number='goose-label'),dict(problem_case_id='case-harvest',purchase_id='order',purchase_item_id='harvest',is_open=True,workflow_state='return_needed')]}
    def table(self,t):return Query(self,t)

def artifact(item,transaction,return_id):
    return dict(orderId='08-15431-10959',returnId=return_id,status='ITEM_SHIPPED',creationInfo={'item':{'itemId':item,'transactionId':transaction}})

class ReturnIdentityTests(unittest.TestCase):
    def setUp(self):self.db=DB()
    def test_two_returns_update_separate_items_and_keep_separate_labels(self):
        harvest=sync.map_return(artifact('168842308530','10085448752408','5335158680'),self.db)
        goose=sync.map_return(artifact('168842366201','10085448752308','5335158778'),self.db)
        self.assertEqual(harvest['purchase_item_id'],'harvest');self.assertEqual(goose['purchase_item_id'],'goose')
        harvest['return_tracking_number']='harvest-label';goose['return_tracking_number']='goose-label'
        with patch.object(sync,'has_latest_operator_terminal_event',return_value=False):
            for mapped in [harvest,goose,goose,harvest]:sync.upsert_order_problem_case(self.db,mapped)
        cases=self.db.rows['order_problem_cases']
        self.assertEqual(len(cases),2)
        self.assertEqual([(r['purchase_item_id'],r['ebay_return_id'],r['return_tracking_number']) for r in cases],[('goose','5335158778','goose-label'),('harvest','5335158680','harvest-label')])
        self.assertTrue(all(r['is_open'] for r in cases))
        self.assertTrue(all(r['current_status']=='return_opened' for r in self.db.rows['purchase_items']))
    def test_mismatched_transaction_does_not_fall_back_to_order(self):
        self.assertIsNone(sync.find_purchase_item_for_return(self.db,'order',artifact('168842308530','wrong','new')))
        self.assertIsNone(sync.find_purchase_item_for_return(self.db,'order',{'returnId':'missing-identity'}))
    def test_no_order_case_fallback(self):
        mapped=dict(purchase_item_id='new-item',supplier_order_id='08-15431-10959',ebay_return_id='new')
        self.assertIsNone(sync.find_existing_case(self.db,mapped))
    def test_distinct_artifact_cannot_overwrite_an_item_return(self):
        with self.assertRaisesRegex(ValueError,'Conflicting ebay_return_id'):
            sync.find_existing_case(self.db,dict(purchase_item_id='goose',ebay_return_id='different'))
    def test_terminal_artifact_is_found_before_open_episode(self):
        self.db.rows['order_problem_cases'].insert(0,dict(problem_case_id='terminal',purchase_item_id='harvest',ebay_return_id='old',is_open=False,workflow_state='resolved_refunded'))
        case=sync.find_existing_case(self.db,dict(purchase_item_id='harvest',ebay_return_id='old'))
        self.assertEqual(case['problem_case_id'],'terminal')
    def test_raw_line_identity_and_split_preferences_stay_in_source_line(self):
        rows=[dict(item_id='other',supplier_sku='other-1',current_status='return_opened'),dict(item_id='parent',raw_import_json={'Transaction':{'Item':{'Item':{'ItemID':'123'}},'TransactionID':'456'}},current_status='received'),dict(item_id='child',manual_split_parent_item_id='parent',supplier_sku='split-child',manual_split_child=True,current_status='return_pending')]
        self.assertEqual(sync.match_problem_item(rows,'123','456')['item_id'],'child')
        self.assertIsNone(sync.match_problem_item(rows,'123','different'))
    def test_ambiguous_item_only_match_is_not_guessed(self):
        rows=[dict(item_id='a',supplier_sku='123-1'),dict(item_id='b',supplier_sku='123-2')]
        self.assertIsNone(sync.match_problem_item(rows,'123',None))
    def test_inquiry_index_uses_each_purchase_line(self):
        purchase=dict(purchase_id='order',supplier_order_id='08-15431-10959',raw_import_json={'Order':{'TransactionArray':{'Transaction':[{'Item':{'Item':{'ItemID':'168842366201'}},'TransactionID':'10085448752308'},{'Item':{'Item':{'ItemID':'168842308530'}},'TransactionID':'10085448752408'}]}}})
        with patch.object(sync,'fetch_recent_purchases',return_value=[purchase]),patch.object(sync,'fetch_items_by_purchase_id',return_value={'order':self.db.rows['purchase_items']}):
            index=sync.build_purchase_line_index(self.db,90)
        self.assertEqual(index[('168842366201','10085448752308')]['purchase_item_id'],'goose')
        self.assertEqual(index[('168842308530','10085448752408')]['purchase_item_id'],'harvest')

if __name__=='__main__':unittest.main()
