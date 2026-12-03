"""Operator platform preference, independent of identity and historical workflow state."""
import json
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch, PropertyMock
from test_sourcing_phase3 import SETTINGS
from test_flipmine_context import DB
from flipmine_context import SourcingContext
from sourcing_platform_policy import platform_eligibility

FIXTURE=json.loads((Path(__file__).parent/'fixtures/original_xbox_B00008KTMX_20261128.json').read_text())

class OriginalXboxPolicyTests(unittest.TestCase):
    def test_actual_battlestar_catalog_is_original_xbox(self):
        seed=deepcopy(FIXTURE['seed']);before=deepcopy(seed)
        self.assertEqual(seed['asin'],'B00008KTMX')
        self.assertEqual(seed['raw_context_json']['amazon_catalog_identity']['normalized_platform'],'Xbox')
        self.assertEqual(platform_eligibility(seed)['result'],'blocked')
        self.assertEqual(seed,before)

    def test_existing_original_xbox_aliases(self):
        for name in ['Xbox','Microsoft Xbox','Original Xbox','Original Microsoft Xbox','Xbox (Original)','OG Xbox','Xbox Classic']:
            with self.subTest(name=name):
                result=platform_eligibility({'system':name})
                self.assertEqual(result['result'],'blocked')
                self.assertEqual(result['platforms'],['Xbox'])

    def test_later_xbox_generations_remain_eligible(self):
        for name in ['Xbox 360','Microsoft Xbox 360','Xbox One','Microsoft Xbox One','Xbox Series X','Xbox Series S']:
            with self.subTest(name=name):self.assertEqual(platform_eligibility({'system':name})['result'],'pass')

    def test_backward_compatibility_references_are_not_offered_platform(self):
        for system in ['Xbox 360','Xbox One','Xbox Series X','Xbox Series S']:
            seed={'system':system,'amazon_title':f'Example {system} game inspired by an original Xbox release'}
            candidate={'ebay_title':seed['amazon_title'],'raw_ebay_json':{'description':'Historical original Xbox title; backward compatibility discussion.', 'localizedAspects':[{'name':'Platform','value':system}]}}
            self.assertEqual(platform_eligibility(seed,candidate)['result'],'pass')

    def test_explicit_original_xbox_disclosure_cannot_be_waived(self):
        seed={'system':'Xbox One'}
        candidate={'raw_ebay_json':{'localizedAspects':[{'name':'Platform','value':'Microsoft Xbox'}]}}
        self.assertEqual(platform_eligibility(seed,candidate)['result'],'blocked')

    def test_actual_catalog_excludes_before_all_provider_calls(self):
        db=DB();db.rows['amazon_catalog_item_identity_snapshots']=[deepcopy(FIXTURE['seed']['raw_context_json']['amazon_catalog_identity'])]
        context=SourcingContext(db,SETTINGS)
        with patch.object(SourcingContext,'amazon',new_callable=PropertyMock)as provider:
            provider.side_effect=AssertionError('No provider request for excluded original Xbox')
            self.assertIsNone(context.seed('B00008KTMX'))
        self.assertIsNone(context._keepa)

    def test_wholesale_excludes_before_fee_or_inventory_enrichment(self):
        from wholesale_evaluate_opportunities import evaluate_product
        class Repository:
            def get_matching_detail(self,*a):return {'product':{'supplier_product_id':'product'},'match_state':{'selected_candidate_id':'candidate'},'candidates':[{'candidate_id':'candidate','asin':'B00008KTMX'}]}
            def observation_history(self,*a):return [{'observation_id':'observation'}]
            def ensure_opportunity(self,*a):return {'opportunity_id':'opportunity'}
            def catalog_snapshots(self,*a):return {'B00008KTMX':FIXTURE['seed']['raw_context_json']['amazon_catalog_identity']}
            def save_evaluation(self,op,row):return row
        result=evaluate_product(Repository(),'product','US')
        self.assertFalse(result['is_financially_qualified'])
        self.assertIn('Platform excluded by operator sourcing preference.',result['incomplete_reasons'])

if __name__=='__main__':unittest.main()
