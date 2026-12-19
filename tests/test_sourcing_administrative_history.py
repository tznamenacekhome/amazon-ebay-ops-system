import unittest
from unittest.mock import patch

from sourcing_automatic_actions import independent_catalog_provenance,is_wholesale_seed_cleanup
from score_sourcing_opportunities import fetch_historical_status_by_key,first_historical_status


class AdministrativeHistoryTests(unittest.TestCase):
    def setUp(self):
        self.seed={'asin':'ASIN','source_mode':'2_purchased_not_sent','raw_context_json':{
            'purchase_item_id':'item','purchase_id':'order'}}
        self.candidate={'asin':'ASIN','ebay_item_id':'v1|123456789012|0'}
        self.cleanup={**self.candidate,'action_type':'dismissed','dismiss_reason':'wholesale_title_only_seed_removed',
            'raw_action_context':{'cleanup_source':'cleanup_wholesale_title_only_sourcing'}}

    def history(self,actions):
        with patch('score_sourcing_opportunities.paginate_table',return_value=actions):
            return fetch_historical_status_by_key(None)

    def test_only_independent_seed_ignores_exact_administrative_action(self):
        history=self.history([self.cleanup,self.cleanup])
        self.assertIsNone(first_historical_status(history,self.candidate,self.seed))
        for seed in [None,{'asin':'ASIN','source_mode':'wholesale_catalog'},
                     {'asin':'ASIN','source_mode':'full_listings','raw_context_json':{}},
                     {**self.seed,'raw_context_json':{**self.seed['raw_context_json'],'amazon_catalog_identity':{'asin':'OTHER'}}}]:
            self.assertEqual(first_historical_status(history,self.candidate,seed)['status'],'dismissed')

    def test_older_and_newer_real_decisions_are_preserved(self):
        for status in ['watching','purchased','inventory_snoozed','roi_snoozed','dismissed']:
            manual={**self.candidate,'action_type':status}
            for actions in [[manual,self.cleanup,self.cleanup],[self.cleanup,manual]]:
                history=self.history(actions)
                expected='purchased_pending_match' if status=='purchased' else status
                self.assertEqual(first_historical_status(history,self.candidate,self.seed)['status'],expected)

    def test_incomplete_cleanup_proof_is_a_real_dismissal(self):
        for cleanup in [{**self.cleanup,'raw_action_context':{}},{**self.cleanup,'action_type':'dismiss'},
                        {**self.cleanup,'dismiss_reason':'packaging_damage'}]:
            self.assertFalse(is_wholesale_seed_cleanup(cleanup))
        history=self.history([{**self.cleanup,'raw_action_context':{}}])
        self.assertEqual(first_historical_status(history,self.candidate,self.seed)['status'],'dismissed')

    def test_method_specific_owned_listing_provenance(self):
        for method in ['MF','FBA']:
            seed={'asin':'ASIN','source_mode':'3_catalog_remaining','seller_sku':'sku',
                'raw_context_json':{'listing_source':{'source_table':'amazon_skus','seller_sku':'sku',
                    'marketplace_id':'US','fulfillment_method':method}}}
            self.assertTrue(independent_catalog_provenance(seed))
            seed['seller_sku']='other'
            self.assertFalse(independent_catalog_provenance(seed))


if __name__=='__main__':unittest.main()
