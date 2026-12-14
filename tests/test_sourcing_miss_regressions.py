import copy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'integrations'))
from sourcing_common import SourcingSettings
from ebay_sourcing_search import map_item, candidate_decision, search_queries_for_seed, empty_metrics, record_exclusion
from score_sourcing_opportunities import matching_diagnostics_for_candidate, merge_existing_opportunity, score_candidate
from sourcing_match_rules import used_condition_hits
from sourcing_automatic_actions import is_duplicate_compaction
from score_sourcing_opportunities import fetch_historical_status_by_key
from run_daily_catalog_sourcing import count_by_seed, qualifying_counts_by_cycle_item, merge_ebay_search_summary, empty_ebay_search_summary


class SourcingMissRegressions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = json.loads((Path(__file__).parent/'fixtures/sourcing_miss_examples_20261213.json').read_text())

    def pair(self, item='257741464924'):
        f = copy.deepcopy(self.fixture)
        asin = 'B004JSDQPU' if item == '128213347323' else 'B0051TLAZ4'
        seed = f['seeds'][asin]
        return seed, map_item(seed, f['listings'][item]), SourcingSettings(**f['settings']), f['prices']

    def test_condition_and_availability_do_not_transfer_by_title(self):
        seed, row, settings, _ = self.pair()
        for label in ['condition_problem', 'availability_system']:
            example = dict(asin=seed['asin'], ebay_item_id='other', ebay_title=row['ebay_title'],
                           amazon_system='PS 3', match_label=label)
            context = {'examples_by_asin': {seed['asin']: [example]}, 'offline_identity_policy': 'phase3_shadow'}
            result = matching_diagnostics_for_candidate(row,seed,context,settings)
            self.assertNotEqual('Blocked', result['recommendation'])
            self.assertEqual(0, result['historical_negative_count'])
            # The same condition judgment still applies to the exact copy.
            if label == 'condition_problem':
                context['examples_by_key'] = {(seed['asin'],row['ebay_item_id']): [example]}
                self.assertEqual('Blocked', matching_diagnostics_for_candidate(row,seed,context,settings)['recommendation'])

    def test_identity_negative_memory_still_applies(self):
        seed,row,settings,_ = self.pair()
        example = dict(ebay_title=row['ebay_title'],amazon_system='PS 3',match_label='non_match')
        self.assertEqual('Blocked', matching_diagnostics_for_candidate(row,seed,{'examples_by_asin':{seed['asin']:[example]}},settings)['recommendation'])

    def test_new_sealed_packaging_great_shape_is_not_used(self):
        seed,row,settings,prices = self.pair('840217712935')
        result = candidate_decision(row,seed,settings,prices,{'offline_identity_policy':'phase3_shadow'})
        self.assertFalse(result['matching_reject'],result['hard_blocks'])
        self.assertFalse(result['economic_reject'])
        for prose in ['Used copy in great shape', 'This game was opened', 'The seal is torn', 'Cracked game case']:
            self.assertTrue(used_condition_hits('',prose),prose)

    def test_catalog_annotation_and_rating_are_not_product_words(self):
        seed,row,settings,prices = self.pair('128213347323')
        self.assertEqual(['gears of war triple pack (Xbox 360,X360,XB360,Xbox360)'], search_queries_for_seed(seed))
        d = candidate_decision(row,seed,settings,prices,{'offline_identity_policy':'phase3_shadow'})
        identity = d['diagnostics']['static_rules']['identity_comparison']
        self.assertEqual('match',identity['comparisons']['coreGame']['result'])
        self.assertFalse(identity['hard_block'],d['hard_blocks'])
        # The uncorroborated bundle/condition is still subject to review.
        self.assertNotEqual('Strong Match',d['recommendation'])
        seed['amazon_title']='FIFA 19/NHL 19 Bundle PlayStation 4'
        self.assertIn('fifa 19 nhl 19 bundle',search_queries_for_seed(seed)[0])

    def test_gears_disclosed_wrapping_wear_cannot_reach_buy_list(self):
        seed,row,settings,prices = self.pair('128213347323')
        # Production seeds can have no exact-ASIN catalog snapshot. Condition
        # review must stand independently of package/identity corroboration.
        seed['raw_context_json']['amazon_catalog_identity'] = None
        row['candidate_id'] = 'offline-fixture'
        scored = score_candidate(row,seed,settings,prices,{},
                                 {'offline_identity_policy':'phase3_shadow'})
        condition = scored['matching_diagnostics_json']['static_rules']['condition_review']
        self.assertEqual('review',condition['result'])
        self.assertIn('seal is old and wore out', ' '.join(condition['hits']))
        self.assertEqual('Review',scored['matching_diagnostics_json']['recommendation'])
        self.assertEqual('rejected',scored['status'])

    def test_captured_harry_potter_examples_reach_the_correct_purchase_format(self):
        for item,kind in [('840217712935','buy_now'),('257741464924','best_offer')]:
            seed,row,settings,prices=self.pair(item)
            row['candidate_id']='offline-fixture'
            memory=dict(asin=seed['asin'],ebay_item_id='other-copy',ebay_title=row['ebay_title'],
                        amazon_system='PS 3',match_label='condition_problem')
            context={'offline_identity_policy':'phase3_shadow','examples_by_asin':{seed['asin']:[memory]}}
            scored=score_candidate(row,seed,settings,prices,{},context)
            self.assertEqual('open',scored['status'])
            self.assertEqual(kind,scored['opportunity_type'])
            if kind=='best_offer': self.assertEqual(10.78,scored['max_offer_price'])
            else: self.assertEqual(8.43,scored['profit'])

    def test_only_proven_automatic_duplicates_can_reopen_on_fresh_score(self):
        auto = dict(action_type='dismissed',dismiss_reason='duplicate_open_asin_opportunity',
                    raw_action_context={'cleanup_source':'cleanup_sourcing_duplicate_asin_opportunities','kept_opportunity_id':'keeper'},created_at='2026-12-01')
        existing = dict(status='dismissed',opportunity_id='old',sourcing_actions=[auto])
        self.assertEqual('open',merge_existing_opportunity(existing,{'status':'open'})['status'])
        self.assertEqual('rejected',merge_existing_opportunity(existing,{'status':'rejected'})['status'])
        existing['sourcing_actions'].append(dict(action_type='dismissed',created_at='2026-12-02'))
        self.assertEqual('dismissed',merge_existing_opportunity(existing,{'status':'open'})['status'])
        self.assertFalse(is_duplicate_compaction({'action_type':'dismissed','dismiss_reason':'duplicate_open_asin_opportunity'}))
        self.assertEqual('purchased_pending_match',merge_existing_opportunity({'status':'purchased_pending_match','sourcing_actions':[auto]},{'status':'open'})['status'])

    def test_bounded_exclusion_telemetry_has_no_raw_payloads(self):
        metrics=empty_metrics()
        for i in range(200):
            record_exclusion(metrics,{'hard_blocks':[f'rule {i}']},{'asin':'ASIN'},{'ebay_item_id':str(i)},stage='summary')
        self.assertLessEqual(len(metrics['exclusion_reason_counts']),41)
        self.assertEqual(200,sum(metrics['exclusion_reason_counts'].values()))
        self.assertEqual(20,len(metrics['exclusion_samples']))
        parent=empty_ebay_search_summary()
        merge_ebay_search_summary(parent,metrics)
        merge_ebay_search_summary(parent,metrics)
        self.assertEqual(400,sum(parent['exclusion_reason_counts'].values()))
        self.assertEqual(20,len(parent['exclusion_samples']))

    def test_compaction_does_not_replace_a_previous_real_operator_hold(self):
        manual=dict(asin='B0051TLAZ4',ebay_item_id='v1|123456789123|0',action_type='watching')
        auto={**manual,'action_type':'dismissed','dismiss_reason':'duplicate_open_asin_opportunity',
              'raw_action_context':{'cleanup_source':'cleanup_sourcing_duplicate_asin_opportunities','kept_opportunity_id':'keeper'}}
        with patch('score_sourcing_opportunities.paginate_table',return_value=[manual,auto]):
            history=fetch_historical_status_by_key(None)
        self.assertEqual('watching',history[('B0051TLAZ4','v1|123456789123|0')]['status'])

    def test_qualifying_count_excludes_rejected_dismissed_and_held_records(self):
        from types import SimpleNamespace
        rows=[dict(seed_id='seed',status=status,opportunity_type='buy_now')
              for status in ['open','rejected','dismissed','watching','inventory_snoozed']]
        rows.append(dict(seed_id='seed',status='open',opportunity_type='review'))
        for row in rows: row['sourcing_seed_asins']={'coverage_cycle_item_id':'item'}
        class Query:
            def __init__(self): self.rows=list(rows)
            def select(self,*args): return self
            def eq(self,key,value):
                if key=='status': self.rows=[r for r in self.rows if r[key]==value]
                return self
            def in_(self,key,values):
                def field(row):
                    if '.' in key:
                        parent, child = key.split('.')
                        return row[parent][child]
                    return row[key]
                self.rows=[r for r in self.rows if field(r) in values]; return self
            def order(self,*args): return self
            def range(self,start,end): self.rows=self.rows[start:end+1]; return self
            def execute(self): return SimpleNamespace(data=self.rows)
        db=SimpleNamespace(table=lambda _:Query())
        self.assertEqual({'item':1},qualifying_counts_by_cycle_item(db,['item']))
        self.assertEqual({'item':1},qualifying_counts_by_cycle_item(db,['item']),'Retries recount rather than accumulate')
        self.assertEqual({'seed':6},count_by_seed(db,'sourcing_opportunities','run',['seed']))
        rows[0]['status']='dismissed'
        self.assertEqual({},qualifying_counts_by_cycle_item(db,['item']))


if __name__ == '__main__': unittest.main()
