import copy
import datetime as dt
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch,Mock

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'integrations'))
import sourcing_catalog_recovery as recovery
import ebay_sourcing_search as search
from ebay_provider_errors import EvidenceUnavailable,EbayRateLimitedError,EbayTransientError
from catalog_recovery_fake import FakeDB
from test_ebay_sourcing_search import settings


def fixture():
    seeds=[dict(seed_id='seed'+str(i),coverage_cycle_item_id='cycle'+str(i),asin='ASIN'+str(i)) for i in (1,2)]
    db=FakeDB();db.rows['sourcing_coverage_cycle_items']=[dict(cycle_item_id=s['coverage_cycle_item_id'],discovery_completed_at=None,asin=s['asin'],queue_position=i+1) for i,s in enumerate(seeds)]
    return seeds,db


class RecoveryTests(unittest.TestCase):
    def test_resolved_parent_reconciliation_preserves_reviews_retries_and_unfinished_searches(self):
        db=FakeDB()
        db.rows['sourcing_coverage_cycle_items']=[dict(cycle_item_id=key,asin=key,
            coverage_cycle_id='cycle',processing_status='paused',
            discovery_completed_at=None if key=='unfinished' else '2026-12-23T20:00:00Z')
            for key in ('resolved','empty','review','retry','score','unfinished')]
        db.rows['sourcing_catalog_listing_work']=[dict(cycle_item_id=key,ebay_item_id=key,
            status=status,diagnostics={}) for key,status in
            [('resolved','resolved'),('review','review'),('retry','pending'),('score','pending')]]
        self.assertEqual(recovery.reconcile_resolved_cycle_items(db,'run','cycle'),2)
        self.assertEqual([r['processing_status'] for r in db.rows['sourcing_coverage_cycle_items']],
            ['searched','searched','paused','paused','paused','paused'])
        self.assertEqual(recovery.reconcile_resolved_cycle_items(db,'run','cycle'),0)

    def test_discovery_pause_without_listing_work_saves_retry_and_resumes(self):
        for reason in ('enrichment_headroom', 'daily_quota'):
            with self.subTest(reason=reason):
                seeds,db=fixture();seeds=seeds[:1]
                paused_at=dt.datetime(2026,12,22,8,15,tzinfo=dt.UTC)
                provider_retry=paused_at+dt.timedelta(hours=1)
                error=EbayRateLimitedError('Search capacity paused',reason=reason,
                    retry_at=provider_retry.isoformat())
                with patch.object(recovery,'now',return_value=paused_at):
                    self.run_chunk(seeds,db,Mock(),ack=False,search_error=error)
                item=db.rows['sourcing_coverage_cycle_items'][0]
                self.assertEqual(item['next_retry_at'],provider_retry.isoformat())
                self.assertIsNone(item['discovery_completed_at'])
                self.assertEqual(json.loads(item['last_error'])['reason'],reason)
                self.assertEqual(db.rows.get('sourcing_catalog_listing_work',[]),[])
                self.run_chunk(seeds,db,Mock(),detail_required=False)
                self.assertIsNotNone(item['discovery_completed_at'])
                self.assertEqual(len(db.rows['sourcing_ebay_candidates']),2)

    def test_discovery_pause_without_provider_deadline_has_bounded_retry(self):
        seeds,db=fixture();seeds=seeds[:1]
        paused_at=dt.datetime(2026,12,22,8,15,tzinfo=dt.UTC)
        with patch.object(recovery,'now',return_value=paused_at):
            self.run_chunk(seeds,db,Mock(),ack=False,
                search_error=EbayTransientError('Temporary search failure'))
        self.assertEqual(db.rows['sourcing_coverage_cycle_items'][0]['next_retry_at'],
            (paused_at+dt.timedelta(minutes=5)).isoformat())

    def test_durable_discovery_derives_price_boundary_per_seed(self):
        seeds, db = fixture()
        with patch.object(search, 'search_price_ceiling_for_seed', return_value='33.34') as boundary:
            self.run_chunk(seeds, db, Mock(), detail_required=False)
        self.assertEqual([c.args[0]['asin'] for c in boundary.call_args_list], ['ASIN1', 'ASIN2'])

    def test_old_offer_history_diagnostic_does_not_prevent_scoring_ack(self):
        seeds,db=fixture();seed=seeds[0]
        recovery.checkpoint(db,'run',seed['coverage_cycle_item_id'],'listing',status='pending',query='fixture',summary_json={},
            diagnostics={'classification':'ready_for_scoring','seed_id':seed['seed_id']})
        db.rows['sourcing_opportunities']=[{'sourcing_run_id':'run','seed_id':seed['seed_id'],
            'ebay_item_id':'listing','matching_diagnostics_json':{'offer_history_pending':{'retry_at':'2099-01-01T08:00:00Z'}}}]
        deferred=recovery.acknowledge_scored(db,'run',[{'cycle_item_id':seed['coverage_cycle_item_id']}],{seed['seed_id']})
        self.assertEqual(deferred,set())
        work=db.rows['sourcing_catalog_listing_work'][0]
        self.assertEqual(work['status'],'resolved');self.assertIsNone(work['next_retry_at'])
        self.assertIn('offer_history_pending',db.rows['sourcing_opportunities'][0]['matching_diagnostics_json'])

    def test_scoring_ack_preserves_independent_listing_waits(self):
        seeds,db=fixture()
        for classification in ('ready_for_scoring','incomplete_evidence','history_advisory_recovery'):
            recovery.checkpoint(db,'run','cycle1',classification,status='pending',query='fixture',summary_json={},
                next_retry_at='2099-01-01T08:00:00Z',diagnostics={'classification':classification,'seed_id':'seed1'})
        recovery.acknowledge_scored(db,'run',[{'cycle_item_id':'cycle1'}],{'seed1'})
        self.assertEqual([w['status'] for w in db.rows['sourcing_catalog_listing_work']],['resolved','pending','pending'])

    def test_legacy_history_deadline_is_revisited_with_fresh_listing_evidence(self):
        seeds,db=fixture();seeds=seeds[:1]
        db.rows['sourcing_coverage_cycle_items'][0]['discovery_completed_at']='2000-01-01T00:00:00Z'
        recovery.checkpoint(db,'run','cycle1','saved',status='pending',query='retained',summary_json={'itemId':'saved'},
            next_retry_at='2099-01-01T08:00:00Z',diagnostics={'classification':'offer_history_pending','seed_id':'old-seed'})
        enrich=Mock(side_effect=lambda token,item,*a,**kw:(item,{},{}))
        self.run_chunk(seeds,db,enrich,detail_required=False)
        self.assertEqual(enrich.call_count,1)
        self.assertEqual(db.rows['sourcing_catalog_listing_work'][0]['status'],'resolved')

    def test_future_evidence_diagnostic_without_message_cannot_crash_summary(self):
        seeds,db=fixture();seeds=seeds[:1]
        db.rows['sourcing_coverage_cycle_items'][0]['discovery_completed_at']='2000-01-01T00:00:00Z'
        recovery.checkpoint(db,'run','cycle1','saved',status='pending',query='retained',summary_json={'itemId':'saved'},
            next_retry_at='2099-01-01T08:00:00Z',diagnostics={'classification':'incomplete_evidence','reason':'missing_evidence'})
        enrich=Mock();self.run_chunk(seeds,db,enrich,ack=False)
        enrich.assert_not_called()
        summary=db.updates[-1][1]['raw_summary_json']['ebay_search']
        self.assertEqual(summary['message'],'missing_evidence')
        self.assertEqual(db.rows['sourcing_catalog_listing_work'][0]['status'],'pending')

    def test_startup_reconciles_only_history_waits_and_survives_interruption(self):
        db=Mock();q=db.table.return_value
        for method in ('select','eq','in_','order','limit','update'):getattr(q,method).return_value=q
        old={'cycle_item_id':'a','ebay_item_id':'one','status':'pending',
             'diagnostics':{'classification':'offer_history_pending'}}
        interrupted={'cycle_item_id':'b','ebay_item_id':'two','status':'pending',
                     'diagnostics':{'classification':'history_advisory_recovery'}}
        evidence={'cycle_item_id':'c','ebay_item_id':'three','status':'pending',
                  'diagnostics':{'classification':'offer_history_pending','missing_fields':['shipping']}}
        q.execute.return_value=SimpleNamespace(data=[old,interrupted,evidence])
        db.rpc.return_value.execute.return_value=SimpleNamespace(data=True)
        with patch.object(recovery,'clear_history_deadline') as clear:
            self.assertEqual(recovery.retire_cycle_history_waits(db,'owner','cycle'),2)
        clear.assert_called_once_with(db,'owner',old)
        q.eq.assert_any_call('sourcing_coverage_cycle_items.coverage_cycle_id','cycle')
        self.assertEqual(q.update.call_count,2)
        for call in q.update.call_args_list:
            self.assertEqual(call.args[0]['processing_status'],'paused')
        self.assertEqual(db.rpc.call_count,2)

    def test_legacy_startup_bound_fails_before_any_mutation(self):
        db=Mock();q=db.table.return_value
        for method in ('select','eq','in_','order','limit'):getattr(q,method).return_value=q
        q.execute.return_value=SimpleNamespace(data=[{}]*1000)
        with patch.object(recovery,'clear_history_deadline') as clear:
            with self.assertRaisesRegex(RuntimeError,'bound reached'):
                recovery.retire_cycle_history_waits(db,'owner','cycle')
        clear.assert_not_called();q.update.assert_not_called()

    def test_retry_wait_survives_utc_midnight(self):
        seeds,db=fixture()
        before=dt.datetime(2026,11,28,23,59,tzinfo=dt.UTC)
        fail=Mock(side_effect=EvidenceUnavailable('Unknown availability'))
        with patch.object(recovery,'now',return_value=before):self.run_chunk(seeds,db,fail)
        self.assertEqual(fail.call_count,4)
        fail.reset_mock()
        with patch.object(recovery,'now',return_value=before+dt.timedelta(minutes=2)):self.run_chunk(seeds,db,fail)
        fail.assert_not_called()
        with patch.object(recovery,'now',return_value=before+dt.timedelta(hours=2)):self.run_chunk(seeds,db,fail)
        self.assertEqual(fail.call_count,4)
    def run_chunk(self,seeds,db,enrich,**kw):
        args=SimpleNamespace(run_id='run',offset=0,max_api_calls=kw.get('budget',100),max_results_per_asin=200)
        with patch('score_sourcing_opportunities.fetch_keepa_price_context_by_asin',return_value={}),patch('score_sourcing_opportunities.fetch_matching_context',return_value={}),\
             patch('sourcing_platform_policy.platform_eligibility',return_value={'result':'pass'}),\
             patch.object(search,'search_queries_for_seed',side_effect=lambda s:[s['asin']]),\
             patch.object(search,'search_ebay',side_effect=kw.get('search_error') or (lambda token,q,*a,**opts:([x for x in [dict(itemId=q+'bad',**({'title':'changed material'} if kw.get('material_change') else {})),{'itemId':q+'good'}] if not(kw.get('omit_reviewed') and x['itemId']=='ASIN1bad')],{'search_call_count':1}))),\
             patch.object(search,'map_item',side_effect=lambda s,p:dict(asin=s['asin'],ebay_item_id=p['itemId'],seed_id=s['seed_id'],sourcing_run_id='run',raw_ebay_json=p)),\
             patch.object(search,'candidate_decision',return_value={}),patch.object(search,'should_reject_summary',return_value=False),\
             patch.object(search,'detail_plan_for_candidate',return_value={'required':kw.get('detail_required',True)}),patch.object(search,'is_allowed_candidate',return_value=True),\
             patch.object(search,'enrich_item_with_detail',side_effect=enrich),patch('builtins.print'):
            recovery.run_chunk(args,db,settings(),'token',seeds)
            if kw.get('ack',True):
                recovery.acknowledge_scored(db,'run',[{'cycle_item_id':s['coverage_cycle_item_id']} for s in seeds],{s['seed_id'] for s in seeds})
        return db.rows['sourcing_runs'] if 'sourcing_runs' in db.rows else []

    def test_interrupted_before_scoring_ack_retains_work_and_refreshes_on_replay(self):
        seeds,db=fixture()
        enrich=Mock(side_effect=lambda token,item,*a,**kw:(item,{},{}))
        self.run_chunk(seeds,db,enrich,ack=False)
        self.assertTrue(all(w['status']=='pending' for w in db.rows['sourcing_catalog_listing_work']))
        self.assertTrue(all(w['diagnostics']['classification']=='ready_for_scoring' for w in db.rows['sourcing_catalog_listing_work']))
        for seed in seeds:seed['seed_id']+='-recovery'
        enrich.reset_mock()
        self.run_chunk(seeds,db,enrich)
        self.assertEqual(enrich.call_count,4)
        self.assertEqual(len(db.rows['sourcing_ebay_candidates']),4)
        self.assertTrue(all(w['status']=='resolved' for w in db.rows['sourcing_catalog_listing_work']))

    def test_never_attempted_retained_discovery_is_not_fresh_purchase_evidence(self):
        seeds,db=fixture();seeds=seeds[:1]
        db.rows['sourcing_coverage_cycle_items'][0]['discovery_completed_at']='2000-01-01T00:00:00Z'
        recovery.checkpoint(db,'run','cycle1','saved',summary_json={'itemId':'saved'},query='retained')
        enrich=Mock(side_effect=lambda token,item,*a,**kw:(item,{},{}))
        # Even an originally sufficient summary must be refreshed on recovery.
        self.run_chunk(seeds,db,enrich,detail_required=False)
        self.assertEqual(enrich.call_count,1)

    def test_current_sufficient_search_evidence_avoids_unneeded_detail_calls(self):
        seeds,db=fixture();enrich=Mock()
        self.run_chunk(seeds,db,enrich,detail_required=False)
        enrich.assert_not_called()
        self.assertEqual(len(db.rows['sourcing_ebay_candidates']),4)

    def test_invocation_budget_is_checked_between_listing_requests(self):
        seeds,db=fixture()
        enrich=Mock(side_effect=lambda token,item,*a,**kw:(item,{}, {'detail_call_count':1}))
        self.run_chunk(seeds,db,enrich,budget=2)
        self.assertEqual(enrich.call_count,1)
        self.assertEqual(len(db.rows['sourcing_ebay_candidates']),1)
        self.assertTrue(any(w['status']=='pending' for w in db.rows['sourcing_catalog_listing_work']))

    def test_capacity_waits_do_not_exhaust_missing_evidence_attempts(self):
        seeds,db=fixture()
        work=dict(cycle_item_id='cycle1',ebay_item_id='listing',attempts=20,diagnostics={'evidence_attempts':1})
        recovery.checkpoint(db,'run','cycle1','listing',summary_json={},query='fixture')
        result=recovery.defer(db,'run',work,EbayRateLimitedError('Protected capacity'))
        self.assertEqual(result['status'],'pending');self.assertEqual(result['diagnostics']['evidence_attempts'],1)

    def test_parent_consumes_real_child_receipt_and_acknowledges_only_after_scoring(self):
        import contextlib
        import run_daily_catalog_sourcing as parent
        seeds,db=fixture()
        db.rows['sourcing_runs']=[{'sourcing_run_id':'run'}]
        db.rows['sourcing_seed_asins']=[dict(s,sourcing_run_id='run') for s in seeds]
        for row in db.rows['sourcing_coverage_cycle_items']:row['processing_status']='pending'
        def enrich(token,item,*a,**kw):
            if item['itemId']=='ASIN1bad':raise EvidenceUnavailable('Missing shipping',context={'missing_fields':['buyer_shipping']})
            return item,{}, {'detail_call_count':1}
        def child(_):self.run_chunk(seeds,db,enrich,ack=False)
        def score(*_):
            self.assertTrue(any(w['diagnostics'].get('classification')=='ready_for_scoring' for w in db.rows['sourcing_catalog_listing_work']))
        args=SimpleNamespace(run_id='run',queue_limit=100,browse_quota_reserve=0,seed_chunk_size=2,max_results_per_asin=200,single_chunk=True)
        bucket={k:{'searched':0,'remaining':0} for k in ['1_recently_sold','2_purchased_not_sent','3_catalog_remaining']}
        overrides={'wait_for_database':None,'refresh_buyer_offer_history':None,'fetch_fresh_restricted_asins':set(),
          'dismiss_open_opportunities_for_restricted_asins':0,'get_or_create_active_cycle':{'coverage_cycle_id':'cycle'},
          'recover_abandoned_searches':0,'mark_restricted_cycle_items':0,'refresh_active_cycle_queue':0,'create_daily_run':None,
          'create_batch':{'batch_id':'batch'},'fetch_pending_cycle_items':db.rows['sourcing_coverage_cycle_items'],
          'insert_seed_rows':[s['seed_id'] for s in seeds],'refresh_cycle_metrics':{'searched_count':1,'remaining_count':1,'completion_percentage':50},
          'select_unbatched_open_opportunities':[],'write_batch_items':None,'summarize_funnel':{},'count_rows':2,'complete_batch':None,
          'fetch_bucket_progress':bucket,'fetch_opportunity_type_counts':{},'fetch_browse_quota':None,'quota_summary':{'remaining':100}}
        with contextlib.ExitStack() as stack:
            for name,value in overrides.items():stack.enter_context(patch.object(parent,name,return_value=value))
            stack.enter_context(patch.object(parent,'run_python',side_effect=child))
            scored=stack.enter_context(patch.object(parent,'score_chunk',side_effect=score))
            stack.enter_context(patch('builtins.print'))
            self.assertEqual(parent.execute_catalog(args,db,settings(),None,{'remaining':100},100),0)
        scored.assert_called_once()
        self.assertEqual(db.rows['sourcing_runs'][0]['status'],'partial')
        self.assertEqual(db.rows['sourcing_runs'][0]['error_message'],'Missing shipping')
        self.assertEqual([r['processing_status'] for r in db.rows['sourcing_coverage_cycle_items']],['paused','searched'])
        self.assertEqual(sum(w['status']=='pending' for w in db.rows['sourcing_catalog_listing_work']),1)

    def test_parent_failure_keeps_child_receipt_and_retries_only_its_claims(self):
        import run_daily_catalog_sourcing as parent
        seeds,db=fixture();db.rows['sourcing_runs']=[{'sourcing_run_id':'run','raw_summary_json':{'child':'retained'}}]
        db.rows['sourcing_seed_asins']=[dict(seeds[0],sourcing_run_id='run')]
        for item in db.rows['sourcing_coverage_cycle_items']:item['processing_status']='searching'
        parent.record_catalog_failure(db,'run',KeyError('offset'))
        run=db.rows['sourcing_runs'][0]
        self.assertEqual(run['status'],'failed');self.assertEqual(run['raw_summary_json'],{'child':'retained'})
        self.assertIn('offset',run['error_message'])
        self.assertEqual([r['processing_status'] for r in db.rows['sourcing_coverage_cycle_items']],['retryable_failed','searching'])

    def test_incomplete_first_listing_does_not_block_same_or_later_asin_and_replay_dedupes(self):
        seeds,db=fixture()
        def enrich(token,item,*a,**kw):
            if item['itemId']=='ASIN1bad':raise EvidenceUnavailable('Missing shipping',{'detail_call_count':1},context={'missing_fields':['buyer_shipping']})
            return item,{}, {'detail_call_count':1}
        self.run_chunk(seeds,db,enrich)
        self.assertEqual(len(db.rows['sourcing_ebay_candidates']),3)
        unfinished=[r for r in db.rows['sourcing_catalog_listing_work'] if r['status']=='pending']
        self.assertEqual(len(unfinished),1)
        self.assertEqual(unfinished[0]['ebay_item_id'],'ASIN1bad')
        self.assertIsNotNone(db.rows['sourcing_coverage_cycle_items'][0]['next_retry_at'])
        calls=Mock(side_effect=enrich)
        self.run_chunk(seeds,db,calls)
        calls.assert_not_called() # retry window respected; completed listings skipped
        retained=db.updates[-1][1]['raw_summary_json']['ebay_search']
        self.assertEqual(retained['message'],'Missing shipping')
        self.assertIsNotNone(retained['diagnostics'][0]['retry_at'])
        future=dt.datetime.now(dt.UTC)+dt.timedelta(days=1)
        with patch.object(recovery,'now',return_value=future):
            self.run_chunk(seeds,db,lambda token,item,*a,**kw:(item,{},{}))
        self.assertEqual(len(db.rows['sourcing_ebay_candidates']),4)
        self.assertTrue(all(w['status']=='resolved' for w in db.rows['sourcing_catalog_listing_work']))

    def test_bounded_exhaustion_preserves_terminal_review(self):
        seeds,db=fixture()
        def error(token,item,*a,**kw):raise EvidenceUnavailable('Missing availability')
        for n in range(3):
            with patch.object(recovery,'now',return_value=dt.datetime.now(dt.UTC)+dt.timedelta(days=2*n)):
                self.run_chunk(seeds,db,error)
        self.assertTrue(all(w['status']=='review' and w['attempts']==2 for w in db.rows['sourcing_catalog_listing_work']))
        self.assertNotIn('sourcing_ebay_candidates',db.rows)

    def test_terminal_review_survives_a_new_cycle_without_repeated_detail_calls(self):
        seeds,db=fixture()
        def enrich(token,item,*a,**kw):
            if item['itemId']=='ASIN1bad':raise EvidenceUnavailable('Missing Game Name')
            return item,{},{}
        start=dt.datetime.now(dt.UTC)
        for n in range(2):
            with patch.object(recovery,'now',return_value=start+dt.timedelta(minutes=10*n)):
                self.run_chunk(seeds,db,enrich)
        fresh=[dict(s,seed_id=s['seed_id']+'next',coverage_cycle_item_id=s['coverage_cycle_item_id']+'next') for s in seeds]
        db.rows['sourcing_coverage_cycle_items'] += [dict(cycle_item_id=s['coverage_cycle_item_id'],asin=s['asin'],queue_position=i+3,discovery_completed_at=None) for i,s in enumerate(fresh)]
        attempt=Mock(side_effect=lambda token,item,*a,**kw:(item,{},{}))
        self.run_chunk(fresh,db,attempt,omit_reviewed=True)
        self.assertEqual(attempt.call_count,3) # unchanged reviewed listing is not hammered
        self.assertEqual(len(db.rows['sourcing_ebay_candidates']),3)
        reviews=[w for w in db.rows['sourcing_catalog_listing_work'] if w['status']=='review']
        self.assertEqual(len(reviews),2)
        self.assertTrue(any(w['diagnostics'].get('origin_review') for w in reviews))
        changed=[dict(s,seed_id=s['seed_id']+'changed',coverage_cycle_item_id=s['coverage_cycle_item_id']+'changed') for s in seeds]
        db.rows['sourcing_coverage_cycle_items'] += [dict(cycle_item_id=s['coverage_cycle_item_id'],asin=s['asin'],queue_position=i+5,discovery_completed_at=None) for i,s in enumerate(changed)]
        attempt.reset_mock()
        self.run_chunk(changed,db,attempt,material_change=True)
        self.assertEqual(attempt.call_count,4) # changed evidence returns to normal evaluation

    def test_capacity_checkpoint_is_carried_after_utc_rollover_without_early_retry(self):
        seeds,db=fixture();seeds=seeds[:1]
        before=dt.datetime(2026,11,29,23,59,tzinfo=dt.UTC)
        def enrich(token,item,*a,**kw):
            if item['itemId']=='ASIN1bad':raise EvidenceUnavailable('Capacity with incomplete evidence',
                retry_at='2026-11-30T08:00:00Z')
            return item,{},{}
        with patch.object(recovery,'now',return_value=before):self.run_chunk(seeds,db,enrich)
        fresh=[dict(seeds[0],seed_id='next-seed',coverage_cycle_item_id='next-cycle')]
        db.rows['sourcing_coverage_cycle_items'].append(dict(cycle_item_id='next-cycle',asin='ASIN1',discovery_completed_at=None))
        calls=Mock(side_effect=enrich)
        with patch.object(recovery,'now',return_value=before+dt.timedelta(minutes=2)):
            self.run_chunk(fresh,db,calls)
        self.assertEqual(calls.call_count,1) # only the independent good listing
        work=next(w for w in db.rows['sourcing_catalog_listing_work'] if w['cycle_item_id']=='next-cycle' and w['ebay_item_id']=='ASIN1bad')
        self.assertEqual(work['attempts'],1)
        self.assertTrue(work['next_retry_at'].startswith('2026-11-30T08:00'))
        self.assertEqual(work['diagnostics']['origin_review'],'cycle1:ASIN1bad')
        calls.reset_mock()
        with patch.object(recovery,'now',return_value=dt.datetime(2026,11,30,8,1,tzinfo=dt.UTC)):
            self.run_chunk(fresh,db,lambda token,item,*a,**kw:(item,{},{}))
            self.run_chunk(fresh,db,calls)
        calls.assert_not_called()
        self.assertEqual(len(db.rows['sourcing_ebay_candidates']),2)

    def test_review_reuse_is_scoped_to_asin_buyer_and_source_channel(self):
        summary={'itemId':'listing','title':'Game','price':{'value':'20','currency':'USD'}}
        a=recovery.review_fingerprint(summary,settings(),{'asin':'ASIN1'})
        self.assertNotEqual(a,recovery.review_fingerprint(summary,settings(),{'asin':'ASIN2'}))
        self.assertNotEqual(a,recovery.review_fingerprint(summary,settings(),{'asin':'ASIN1','source_mode':'wholesale_catalog'}))
        self.assertNotEqual(a,recovery.review_fingerprint(summary,SimpleNamespace(buyer_country='US',buyer_zip='99999'),{'asin':'ASIN1'}))

    def test_capacity_and_systemic_stop_preserve_listing_and_metrics(self):
        for cls in (EbayRateLimitedError,EbayTransientError):
            seeds,db=fixture()
            def error(*a,**kw):raise cls('Provider stopped',{'trading_get_item_count':2},retry_at='2099-01-01T08:00:00Z')
            self.run_chunk(seeds,db,error)
            pending=db.rows['sourcing_catalog_listing_work']
            self.assertEqual(len(pending),2) # all discoveries persisted before first attempt
            self.assertEqual(pending[0]['diagnostics']['classification'],cls.classification)
            summary=db.updates[-1][1]['raw_summary_json']['ebay_search']
            self.assertEqual(summary['trading_get_item_count'],2)
            self.assertTrue(summary['stop_reason'])


class CliBoundaryTests(unittest.TestCase):
    def test_actual_parent_cli_rolls_exceptions_even_when_browse_capacity_is_zero(self):
        result=subprocess.run([sys.executable,str(ROOT/'tests/fixtures/catalog_rollover_cli_probe.py'),'zero'],cwd=ROOT,text=True,capture_output=True,timeout=30)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertIn('Stop reason: quota_reserve_reached',result.stdout)
        payload=json.loads(next(l[6:] for l in result.stdout.splitlines() if l.startswith('PROBE ')))
        self.assertEqual(payload['new_search_chunks'],0)

    def test_actual_parent_cli_rolls_exceptions_and_does_useful_work_on_successive_runs(self):
        result=subprocess.run([sys.executable,str(ROOT/'tests/fixtures/catalog_rollover_cli_probe.py')],cwd=ROOT,text=True,capture_output=True,timeout=30)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertNotIn('Traceback',result.stderr)
        payload=json.loads(next(l[6:] for l in result.stdout.splitlines() if l.startswith('PROBE ')))
        self.assertEqual(payload['invocations'],3);self.assertEqual(payload['new_search_chunks'],3)

    def test_actual_cli_router_exceptions_have_canonical_identity(self):
        for mode in ('capacity','systemic','evidence','saved-diagnostic'):
            result=subprocess.run([sys.executable,str(ROOT/'tests/fixtures/catalog_cli_probe.py'),mode],cwd=ROOT,text=True,capture_output=True,timeout=30)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertNotIn('Traceback',result.stderr)
            payload=json.loads(next(l[6:] for l in result.stdout.splitlines() if l.startswith('PROBE ')))
            self.assertEqual(payload['classification'],mode)
            self.assertTrue(payload['checkpoint'])


if __name__=='__main__':unittest.main()
