import copy
import io
import json
import os
import sys
import unittest
from contextlib import redirect_stdout
from types import SimpleNamespace
from unittest.mock import Mock,patch

import ebay_listing_evidence as evidence
from ebay_provider_errors import ListingUnavailable,EbayRateLimitedError,EvidenceUnavailable
import ebay_offer_history as history
from test_ebay_listing_evidence import payload,SETTINGS


class OperationalRouting(unittest.TestCase):
    def router(self,operational=True):
        with patch.object(evidence,'production_budget',return_value=None):
            router=evidence.ListingRouter('fixture',SETTINGS,operational=operational)
        router.enabled=lambda:True
        router.browse=Mock(return_value=(payload(),{}));router.trading=Mock(return_value=payload())
        return router

    def test_operations_browse_first_but_sourcing_stays_trading_first(self):
        for operational in (True,False):
            router=self.router(operational)
            router.get('123456789012',shipping=False)
            self.assertEqual(router.browse.call_count,int(operational))
            self.assertEqual(router.trading.call_count,int(not operational))

    def test_operational_incomplete_evidence_uses_supported_trading_fallback(self):
        router=self.router();item=payload();item['seller']={}
        router.browse.return_value=(item,{})
        result,_=router.get('123456789012',shipping=False)
        self.assertEqual(result['seller']['username'],'fixture-seller')
        router.trading.assert_called_once()

    def test_operational_context_quantity_priority_preserved(self):
        router=self.router()
        with patch('ebay_sourcing_search.get_with_retries',return_value=(Mock(status_code=200,ok=True,json=lambda:payload()),{})) as get:
            evidence.ListingRouter.browse(router,'v1|123456789012|0')
        self.assertEqual(get.call_args.kwargs['priority'],'operational')
        self.assertEqual(get.call_args.kwargs['params']['quantity_for_shipping_estimate'],'1')
        self.assertIn('contextualLocation=',get.call_args.kwargs['headers']['X-EBAY-C-ENDUSERCTX'])

    def test_ended_purchase_picture_urls_fall_back_without_photograph_requests(self):
        router=self.router();router.browse.side_effect=ListingUnavailable('Ended')
        item=payload();item['image']={'imageUrl':'https://i.ebayimg.com/fixture.jpg'}
        router.trading.return_value=item
        with patch('requests.get') as network:
            self.assertEqual(router.picture_urls('123456789012'),['https://i.ebayimg.com/fixture.jpg'])
        network.assert_not_called();router.trading.assert_called_once()

    def test_unavailable_cannot_fall_through_to_stale_purchase_recommendation(self):
        router=self.router();router.browse.side_effect=ListingUnavailable('Ended')
        with self.assertRaises(ListingUnavailable):router.get('123456789012',shipping=False)
        router.trading.assert_not_called()

    def test_metadata_identity_mismatch_and_non_https_are_not_saved(self):
        router=self.router();item=payload();item['itemId']='v1|999999999999|0'
        item['image']={'imageUrl':'https://i.ebayimg.com/wrong.jpg'}
        router.browse.return_value=(item,{});item2=payload();item2['image']={'imageUrl':'http://unsafe.test/image'}
        router.trading.return_value=item2
        self.assertEqual(router.picture_urls('123456789012'),[])


class DemandOffers(unittest.TestCase):
    def test_only_otherwise_actionable_best_offer_demands_history(self):
        refresh=Mock(return_value={'status':'fresh'})
        for row in [None,{'status':'rejected','opportunity_type':'best_offer'},
                    {'status':'watching','opportunity_type':'best_offer'},
                    {'status':'inventory_snoozed','opportunity_type':'best_offer'},
                    {'status':'open','opportunity_type':'buy_now'}]:
            self.assertIsNone(history.demand_history(None,{},row,refresh=refresh))
        refresh.assert_not_called()
        history.demand_history(None,{},dict(status='open',opportunity_type='best_offer'),refresh=refresh)
        refresh.assert_called_once()

    def test_failed_history_is_advisory_without_claiming_verified_empty_history(self):
        row={'status':'open','opportunity_type':'best_offer','profit':12,'roi_percent':55,
             'matching_diagnostics_json':{'hard_rule_pass':True,'canonicalDecision':{
                 'businessEligibility':'eligible','policyRole':'phase3_active_stored_evidence'}},'ai_flags':[]}
        result=history.annotate_history_warning(row,{'status':'unresolved','reason':'TradingError','retry_at':'2099-01-01T08:00:00Z'})
        self.assertEqual(result['status'],'open')
        self.assertNotIn('offer_history_pending',result['matching_diagnostics_json'])
        self.assertIn('offer_history_warning',result['matching_diagnostics_json'])
        self.assertFalse(result['matching_diagnostics_json']['businessEligibilityChecks'][-1]['blocking'])
        self.assertEqual(result['matching_diagnostics_json']['canonicalDecision']['businessEligibility'],'eligible')
        self.assertEqual(result['matching_diagnostics_json']['canonicalDecision'],row['matching_diagnostics_json']['canonicalDecision'])
        self.assertNotIn('offer_history_warning',row['matching_diagnostics_json'])
        self.assertEqual(row['status'],'open')

    def test_busy_fresh_and_daily_failed_claims_do_not_call_provider(self):
        for status in ('busy','fresh','unresolved'):
            db=Mock();db.rpc.return_value.execute.return_value.data={'status':status}
            with patch.dict(os.environ,EBAY_CLIENT_ID='fixture'),patch('sync_ebay_buying_offers.fetch_offers') as fetch:
                self.assertEqual(history.ensure_history(db)['status'],status)
            fetch.assert_not_called()

    def test_partial_fetch_never_commits_successful_empty_evidence(self):
        db=Mock();db.rpc.return_value.execute.side_effect=[SimpleNamespace(data={'status':'claimed'}),SimpleNamespace(data={'status':'unresolved'})]
        with patch.dict(os.environ,EBAY_CLIENT_ID='fixture'),patch('sync_ebay_buying_offers.get_access_token',return_value='fixture'),patch('sync_ebay_buying_offers.fetch_offers',side_effect=RuntimeError('partial')):
            self.assertEqual(history.ensure_history(db)['status'],'unresolved')
        finish=db.rpc.call_args.args
        self.assertEqual(finish[0],'ebay_offer_history_finish')
        self.assertFalse(finish[1]['p_success']);self.assertEqual(finish[1]['p_declines'],[])

    def test_empty_valid_history_finishes_explicit_success(self):
        db=Mock();db.rpc.return_value.execute.side_effect=[SimpleNamespace(data={'status':'claimed'}),SimpleNamespace(data={'status':'fresh'})]
        with patch.dict(os.environ,EBAY_CLIENT_ID='fixture'),patch('sync_ebay_buying_offers.get_access_token',return_value='fixture'),patch('sync_ebay_buying_offers.fetch_offers',return_value=[]):
            self.assertEqual(history.ensure_history(db)['status'],'fresh')
        self.assertTrue(db.rpc.call_args.args[1]['p_success'])
        self.assertEqual(db.rpc.call_args.args[0],'ebay_offer_history_finish_observed')
        self.assertEqual(db.rpc.call_args.args[1]['p_seen'],[])

    def test_pending_offer_verification_cannot_mark_scoring_run_complete(self):
        from score_sourcing_opportunities import scoring_run_update
        self.assertEqual(scoring_run_update(5,False,1)['status'],'partial')
        self.assertNotIn('status',scoring_run_update(5,True,1))

    def test_quota_failure_keeps_qualified_offers_open_and_other_decisions_unchanged(self):
        from score_sourcing_opportunities import score_candidate_batches
        candidates=[{'seed_id':'s','candidate_id':status} for status in ['open','rejected','watching','open']]
        def score(candidate,*args,**kwargs):
            return {'status':candidate['candidate_id'],'opportunity_type':'best_offer','profit':10,'roi_percent':50,
                    'matching_diagnostics_json':{'hard_rule_pass':True},'ai_flags':[]}
        with patch('score_sourcing_opportunities.fetch_declines',return_value={'123':10}),\
             patch('score_sourcing_opportunities.score_candidate',side_effect=score),\
             patch.object(history,'demand_history',return_value={'status':'unresolved','reason':'EbayQuotaPaused'}) as refresh:
            rows=list(score_candidate_batches(None,candidates,{'s':{}},None,{}, {}, {}, {}))
        self.assertEqual([row['status'] for row in rows],['open','rejected','watching','open'])
        self.assertEqual(refresh.call_count,1)
        self.assertTrue(all('offer_history_pending' not in row['matching_diagnostics_json'] for row in rows))
        self.assertTrue(all('offer_history_warning' in rows[index]['matching_diagnostics_json'] for index in [0,3]))

    def test_id_only_offer_is_written_with_fenced_success_even_without_amount(self):
        db=Mock();db.rpc.return_value.execute.side_effect=[SimpleNamespace(data={'status':'claimed'}),SimpleNamespace(data={'status':'fresh'})]
        with patch.dict(os.environ,EBAY_CLIENT_ID='fixture'),patch('sync_ebay_buying_offers.get_access_token',return_value='fixture'),\
             patch('sync_ebay_buying_offers.fetch_offers',return_value=[{'ebay_legacy_item_id':'123456789012','status':'','amount':None}]):
            history.ensure_history(db)
        args=db.rpc.call_args.args[1]
        self.assertEqual(args['p_seen'],[{'ebay_legacy_item_id':'123456789012'}])
        self.assertEqual(args['p_declines'],[]);self.assertEqual(args['p_unresolved'],[])


class AvailabilityPause(unittest.TestCase):
    def test_actual_cli_subprocess_records_capacity_pause_separately_from_failure(self):
        import run_all_syncs as scheduler
        for mode,status in [('paused','skipped'),('error','failed')]:
            job=scheduler.SyncJob(name='availability fixture',command=lambda:[
                'tests/fixtures/ebay_modern_cli_probe.py',mode],groups=('fixture',),timeout_seconds=20)
            with patch.object(scheduler,'record_job'),patch.object(scheduler,'start_scheduler_job'),patch.object(scheduler,'finish_scheduler_job') as finish,redirect_stdout(io.StringIO()):
                if mode=='paused':self.assertEqual(scheduler.run_job(job,group='fixture',run_id='fixture'),'paused')
                else:
                    with self.assertRaises(RuntimeError):scheduler.run_job(job,group='fixture',run_id='fixture')
            self.assertEqual(finish.call_args.kwargs['status'],status)
            if mode=='paused':
                metadata=finish.call_args.kwargs['metrics']['metadata']
                self.assertEqual(metadata['remaining'],2);self.assertEqual(metadata['work_status'],'paused')
                self.assertIn('protected_operational_capacity',finish.call_args.kwargs['error_summary'])

    def test_capacity_pause_preserves_pending_rows_and_emits_structured_pause(self):
        import refresh_sourcing_listing_availability as refresh
        db=Mock();out=io.StringIO()
        with patch.object(refresh,'parse_args',return_value=SimpleNamespace(limit=2,apply=True,pause_seconds=0)),patch.object(refresh,'get_supabase_client',return_value=db),patch.object(refresh,'fetch_settings'),patch.object(refresh,'get_access_token',return_value='fixture'),patch.object(refresh,'fetch_active_opportunities',return_value=[{'ebay_item_id':'1','candidate_id':'a'},{'ebay_item_id':'2','candidate_id':'b'}]),patch.object(refresh,'fetch_listing',side_effect=EbayRateLimitedError('protected',reason='protected_operational_capacity',retry_at='2099-01-01T08:00:00Z')),redirect_stdout(out):
            self.assertEqual(refresh.main(),0)
        metadata=json.loads(next(l.split(': ',1)[1] for l in out.getvalue().splitlines() if l.startswith('METADATA_JSON:')))
        self.assertEqual(metadata['work_status'],'paused');self.assertEqual(metadata['completed'],0)
        self.assertEqual(metadata['remaining'],2);db.table.assert_not_called()

    def test_genuine_error_is_not_hidden_as_capacity_pause(self):
        import refresh_sourcing_listing_availability as refresh
        with patch.object(refresh,'parse_args',return_value=SimpleNamespace(limit=1,apply=True,pause_seconds=0)),patch.object(refresh,'get_supabase_client'),patch.object(refresh,'fetch_settings'),patch.object(refresh,'get_access_token'),patch.object(refresh,'fetch_active_opportunities',return_value=[{'ebay_item_id':'1','candidate_id':'a'}]),patch.object(refresh,'fetch_listing',return_value={'error':'provider unavailable'}),redirect_stdout(io.StringIO()):
            self.assertEqual(refresh.main(),1)


if __name__=='__main__':unittest.main()
