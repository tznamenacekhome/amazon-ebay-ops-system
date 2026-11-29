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
    db=FakeDB();db.rows['sourcing_coverage_cycle_items']=[dict(cycle_item_id=s['coverage_cycle_item_id'],discovery_completed_at=None) for s in seeds]
    return seeds,db


class RecoveryTests(unittest.TestCase):
    def test_retry_wait_survives_utc_midnight(self):
        seeds,db=fixture()
        before=dt.datetime(2026,11,28,23,55,tzinfo=dt.UTC)
        fail=Mock(side_effect=EvidenceUnavailable('Unknown availability'))
        with patch.object(recovery,'now',return_value=before):self.run_chunk(seeds,db,fail)
        self.assertEqual(fail.call_count,4)
        fail.reset_mock()
        with patch.object(recovery,'now',return_value=before+dt.timedelta(minutes=10)):self.run_chunk(seeds,db,fail)
        fail.assert_not_called()
        with patch.object(recovery,'now',return_value=before+dt.timedelta(hours=2)):self.run_chunk(seeds,db,fail)
        self.assertEqual(fail.call_count,4)
    def run_chunk(self,seeds,db,enrich,**kw):
        args=SimpleNamespace(run_id='run',offset=0,max_api_calls=kw.get('budget',100),max_results_per_asin=200)
        with patch('score_sourcing_opportunities.fetch_keepa_price_context_by_asin',return_value={}),patch('score_sourcing_opportunities.fetch_matching_context',return_value={}),\
             patch('sourcing_platform_policy.platform_eligibility',return_value={'result':'pass'}),\
             patch.object(search,'search_queries_for_seed',side_effect=lambda s:[s['asin']]),\
             patch.object(search,'search_ebay',side_effect=lambda token,q,*a:([{'itemId':q+'bad'},{'itemId':q+'good'}],{'search_call_count':1})),\
             patch.object(search,'map_item',side_effect=lambda s,p:dict(asin=s['asin'],ebay_item_id=p['itemId'],seed_id=s['seed_id'],raw_ebay_json=p)),\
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
        future=dt.datetime.now(dt.UTC)+dt.timedelta(days=1)
        with patch.object(recovery,'now',return_value=future):
            self.run_chunk(seeds,db,lambda token,item,*a,**kw:(item,{},{}))
        self.assertEqual(len(db.rows['sourcing_ebay_candidates']),4)
        self.assertTrue(all(w['status']=='resolved' for w in db.rows['sourcing_catalog_listing_work']))

    def test_bounded_exhaustion_preserves_terminal_review(self):
        seeds,db=fixture()
        def error(token,item,*a,**kw):raise EvidenceUnavailable('Missing availability')
        for n in range(7):
            with patch.object(recovery,'now',return_value=dt.datetime.now(dt.UTC)+dt.timedelta(days=2*n)):
                self.run_chunk(seeds,db,error)
        self.assertTrue(all(w['status']=='review' and w['attempts']==6 for w in db.rows['sourcing_catalog_listing_work']))
        self.assertNotIn('sourcing_ebay_candidates',db.rows)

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
    def test_actual_cli_router_exceptions_have_canonical_identity(self):
        for mode in ('capacity','systemic','evidence'):
            result=subprocess.run([sys.executable,str(ROOT/'tests/fixtures/catalog_cli_probe.py'),mode],cwd=ROOT,text=True,capture_output=True,timeout=30)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertNotIn('Traceback',result.stderr)
            payload=json.loads(next(l[6:] for l in result.stdout.splitlines() if l.startswith('PROBE ')))
            self.assertEqual(payload['classification'],mode)
            self.assertTrue(payload['checkpoint'])


if __name__=='__main__':unittest.main()
