"""Explicit disposable database acceptance tests; no production connectivity."""
import concurrent.futures
import json
import os
import subprocess
import time
import unittest
import uuid
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
DOCKER=['docker','-H','npipe:////./pipe/dockerDesktopLinuxEngine']


@unittest.skipUnless(__name__=='__main__' or os.environ.get('MBOP_POSTGRES_TESTS')=='1','Explicit disposable PostgreSQL suite')
class CatalogPersistence(unittest.TestCase):
    @classmethod
    def sql(cls,query,ok=True):
        result=subprocess.run(DOCKER+['exec','-i',cls.container,'psql','-U','postgres','-At','-v','ON_ERROR_STOP=1'],input=query,text=True,capture_output=True,timeout=30)
        if ok and result.returncode:raise AssertionError(result.stderr)
        if not ok and not result.returncode:raise AssertionError('Expected rejection')
        return result.stdout.strip()
    @classmethod
    def setUpClass(cls):
        cls.container='mbop-catalog-test-'+uuid.uuid4().hex[:10]
        subprocess.run(DOCKER+['run','--pull=never','--rm','-d','--name',cls.container,'-e','POSTGRES_PASSWORD=isolated-test','postgres:17'],check=True,capture_output=True,timeout=30)
        cls.addClassCleanup(lambda:subprocess.run(DOCKER+['stop',cls.container],check=True,capture_output=True,timeout=30))
        for _ in range(60):
            # The initialization server exposes a temporary Unix socket before
            # restarting; TCP readiness identifies the final disposable server.
            if subprocess.run(DOCKER+['exec',cls.container,'pg_isready','-h','127.0.0.1','-U','postgres'],capture_output=True,timeout=5).returncode==0:break
            time.sleep(.25)
        cls.sql("create role service_role;create role anon;create role authenticated;create table sourcing_runs(sourcing_run_id uuid primary key,started_at timestamptz,status text constraint sourcing_runs_status_check check(status in ('planned','running','completed','failed')));create table sourcing_seed_asins(seed_id uuid primary key);")
        cls.sql((ROOT/'supabase/migrations/20260712000000_mbop_add_sourcing_coverage_cycles.sql').read_text())
        cls.sql((ROOT/'supabase/migrations/20261129060000_mbop_catalog_listing_recovery.sql').read_text())
        cls.sql((ROOT/'supabase/migrations/20261129064500_mbop_catalog_terminal_review_cycles.sql').read_text())
        cls.sql((ROOT/'supabase/migrations/20261130030308_mbop_catalog_cycle_rollover.sql').read_text())
    def setUp(self):
        self.sql('truncate sourcing_coverage_cycles cascade;update sourcing_catalog_lease set owner=null,expires_at=null;')
        self.owner=str(uuid.uuid4());self.cycle=str(uuid.uuid4());self.item=str(uuid.uuid4())
        self.sql(f"insert into sourcing_coverage_cycles(coverage_cycle_id) values('{self.cycle}');insert into sourcing_coverage_cycle_items(cycle_item_id,coverage_cycle_id,asin,queue_position,priority_bucket) values('{self.item}','{self.cycle}','B000000001',1,'3_catalog_remaining');")
        self.assertEqual(self.sql(f"select catalog_executor_lease('{self.owner}','claim');"),'t')
    def checkpoint(self,**v):
        value=json.dumps(dict(query='fixture query',summary_json={'itemId':'v1|123|0'},**v)).replace("'","''")
        return json.loads(self.sql(f"select catalog_listing_checkpoint('{self.owner}','{self.item}','v1|123|0','{value}'::jsonb);"))
    def refresh(self):return json.loads(self.sql(f"select catalog_cycle_refresh('{self.cycle}');"))
    def test_concurrent_lease_claims_do_not_steal_and_expired_claim_is_recoverable(self):
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            results=list(pool.map(lambda _:self.sql(f"select catalog_executor_lease('{uuid.uuid4()}','claim');"),range(2)))
        self.assertEqual(results,['f','f'])
        self.sql("update sourcing_catalog_lease set expires_at=now()-interval '1 second';")
        owner=str(uuid.uuid4());self.assertEqual(self.sql(f"select catalog_executor_lease('{owner}','claim');"),'t')
        self.sql(f"select catalog_listing_checkpoint('{self.owner}','{self.item}','bad','{{}}');",ok=False)
    def test_checkpoint_replay_is_unique_and_keeps_attempt_diagnostics(self):
        self.checkpoint(attempt=True,diagnostics={'classification':'incomplete_evidence','missing_fields':['availability']})
        row=self.checkpoint()
        self.assertEqual(row['attempts'],1);self.assertIsNotNone(row['last_attempt_at'])
        self.assertEqual(row['diagnostics']['missing_fields'],['availability'])
        self.assertEqual(self.sql('select count(*) from sourcing_catalog_listing_work;'),'1')
    def test_candidate_ready_is_not_completed_before_scoring_acknowledgment(self):
        self.checkpoint(status='pending',diagnostics={'classification':'ready_for_scoring','seed_id':'fixture'})
        self.sql("update sourcing_coverage_cycle_items set processing_status='searched';")
        result=self.refresh()
        self.assertEqual(result['remaining_count'],1);self.assertEqual(result['status'],'active')
        self.checkpoint(status='resolved',diagnostics={'classification':'scored'})
        result=self.refresh()
        self.assertEqual(result['remaining_count'],0);self.assertEqual(result['status'],'completed')
    def test_inflight_deferred_and_pending_prevent_completion(self):
        for status in ('pending','retryable_failed','searching','paused'):
            self.sql(f"update sourcing_coverage_cycle_items set processing_status='{status}',next_retry_at=now()+interval '1 day';")
            result=self.refresh()
            self.assertEqual(result['status'],'active');self.assertEqual(result['remaining_count'],1)
            self.assertEqual(result['completion_percentage'],0)
    def test_terminal_review_cannot_be_disguised_as_complete(self):
        self.checkpoint(status='review',diagnostics={'classification':'incomplete_evidence'})
        self.sql("update sourcing_coverage_cycle_items set processing_status='paused',next_retry_at=null;")
        self.assertEqual(self.refresh()['status'],'active')
        self.sql("update sourcing_coverage_cycle_items set processing_status='searched';")
        result=self.refresh()
        self.assertEqual(result['remaining_count'],1)
        self.assertEqual(result['searched_count'],0)
        self.assertEqual(result['status'],'active')
    def test_more_than_one_page_reconciles_then_completes(self):
        self.sql(f"insert into sourcing_coverage_cycle_items(coverage_cycle_id,asin,queue_position,priority_bucket,processing_status) select '{self.cycle}','TEST'||n,n+1,'3_catalog_remaining','searched' from generate_series(1,1100) n;")
        result=self.refresh();self.assertEqual(result['total_eligible_asins'],1101)
        self.assertEqual(result['searched_count'],1100);self.assertEqual(result['remaining_count'],1)
        self.sql("update sourcing_coverage_cycle_items set processing_status='searched';")
        result=self.refresh();self.assertEqual(result['status'],'completed');self.assertEqual(result['completion_percentage'],100)
    def test_reappearing_unfinished_work_invalidates_completed_status(self):
        self.sql("update sourcing_coverage_cycle_items set processing_status='searched';")
        self.assertEqual(self.refresh()['status'],'completed')
        self.sql("update sourcing_coverage_cycle_items set processing_status='searching';")
        result=self.refresh();self.assertNotEqual(result['status'],'completed');self.assertEqual(result['remaining_count'],1)
    def test_retry_timing_survives_rollover_and_resolved_work_replays_without_duplicates(self):
        row=self.checkpoint(attempt=True,next_retry_at='2099-01-02T08:00:00Z',diagnostics={'classification':'incomplete_evidence'})
        self.assertTrue(row['next_retry_at'].startswith('2099-01-02'))
        self.assertEqual(self.sql("select count(*) from sourcing_catalog_listing_work where status='pending' and next_retry_at<=now();"),'0')
        self.checkpoint(status='resolved',next_retry_at=None)
        self.checkpoint()
        self.assertEqual(self.sql("select count(*) from sourcing_catalog_listing_work where status<>'resolved';"),'0')
        self.assertEqual(self.sql('select count(*) from sourcing_catalog_listing_work;'),'1')
    def test_unprivileged_roles_cannot_read_or_claim(self):
        self.sql('set role anon;select * from sourcing_catalog_listing_work;',ok=False)
        self.sql(f"set role authenticated;select catalog_executor_lease('{self.owner}','claim');",ok=False)

    def test_terminal_review_closes_incomplete_without_blocking_future_passes(self):
        self.checkpoint(status='review',diagnostics={'classification':'incomplete_evidence','evidence_attempts':2})
        self.sql("update sourcing_coverage_cycle_items set processing_status='paused',discovery_completed_at=now();")
        self.assertEqual(self.sql(f"select catalog_close_review_cycle('{self.owner}','{self.cycle}');"),'t')
        result=self.refresh();self.assertEqual(result['status'],'completed_with_exceptions');self.assertEqual(result['remaining_count'],1)
        self.assertEqual(result['completion_percentage'],0)
        self.assertEqual(result['raw_metrics_json']['terminal_review_count'],1)
        self.sql('insert into sourcing_coverage_cycles default values;')
        self.assertEqual(self.sql('select count(*) from sourcing_catalog_listing_work;'),'1')

    def test_non_due_pending_can_close_but_unfinished_discovery_and_inflight_cannot(self):
        self.checkpoint(status='pending',next_retry_at='2099-01-01T00:00:00Z')
        self.sql("update sourcing_coverage_cycle_items set processing_status='paused',discovery_completed_at=now();")
        self.assertEqual(self.sql(f"select catalog_close_review_cycle('{self.owner}','{self.cycle}');"),'t')
        self.sql("update sourcing_coverage_cycles set status='active';")
        self.checkpoint(status='review')
        self.sql("update sourcing_coverage_cycle_items set processing_status='searching';")
        self.assertEqual(self.sql(f"select catalog_close_review_cycle('{self.owner}','{self.cycle}');"),'f')
        self.sql("update sourcing_coverage_cycle_items set processing_status='paused',discovery_completed_at=null;")
        self.assertEqual(self.sql(f"select catalog_close_review_cycle('{self.owner}','{self.cycle}');"),'f')

    def test_review_reopen_requires_new_material_and_same_scope_and_identity(self):
        self.checkpoint(status='review',diagnostics={'classification':'incomplete_evidence','review_scope':'scope','review_fingerprint':'old'})
        def reopen(fingerprint,scope='scope',item='v1|123|0'):
            return self.sql(f"select catalog_reopen_review('{self.owner}','{self.item}','v1|123|0','{{\"itemId\":\"{item}\"}}','query','{fingerprint}','{scope}');")
        self.assertEqual(reopen('old'),'f')
        self.assertEqual(reopen('new','other-scope'),'f')
        self.assertEqual(reopen('new'),'t')
        self.assertEqual(self.sql("select status from sourcing_catalog_listing_work;"),'pending')

    def test_mixed_review_and_capacity_retries_roll_multiple_cycles_then_recover(self):
        self.checkpoint(status='pending',attempt=True,next_retry_at='2099-01-02T08:00:00Z',
            diagnostics={'classification':'capacity','review_scope':'scope','review_fingerprint':'old','evidence_attempts':1})
        review=str(uuid.uuid4())
        self.sql(f"insert into sourcing_coverage_cycle_items(cycle_item_id,coverage_cycle_id,asin,queue_position,priority_bucket,processing_status,discovery_completed_at) values('{review}','{self.cycle}','B000000002',2,'3_catalog_remaining','paused',now());select catalog_listing_checkpoint('{self.owner}','{review}','review','{{\"query\":\"kept\",\"summary_json\":{{\"title\":\"retained evidence\"}},\"status\":\"review\",\"diagnostics\":{{\"missing_fields\":[\"shipping\"]}}}}');update sourcing_coverage_cycle_items set discovery_completed_at=now(),processing_status='paused';")
        original=self.item
        for _ in range(3):
            self.assertEqual(self.sql(f"select catalog_close_review_cycle('{self.owner}','{self.cycle}');"),'t')
            self.assertEqual(self.refresh()['status'],'completed_with_exceptions')
            self.cycle=str(uuid.uuid4());self.item=str(uuid.uuid4())
            self.sql(f"insert into sourcing_coverage_cycles(coverage_cycle_id) values('{self.cycle}');insert into sourcing_coverage_cycle_items(cycle_item_id,coverage_cycle_id,asin,queue_position,priority_bucket,processing_status,discovery_completed_at) values('{self.item}','{self.cycle}','B000000001',1,'3_catalog_remaining','paused',now());")
            for replay in range(2):
                row=json.loads(self.sql(f"select catalog_carry_listing_work('{self.owner}','{original}','{self.item}','v1|123|0','scope');"))
                self.assertEqual(row['attempts'],1);self.assertEqual(row['summary_json']['itemId'],'v1|123|0')
                self.assertTrue(row['next_retry_at'].startswith('2099-01-02T08:00'))
        self.assertEqual(self.sql("select count(*) from sourcing_catalog_listing_work where ebay_item_id='v1|123|0';"),'4')
        self.assertEqual(json.loads(self.sql('select catalog_unresolved_summary();'))['total'],2)
        # Simulate reaching reset, then ordinary scoring acknowledgment from the
        # current cycle. Original and carried references resolve atomically.
        self.sql("update sourcing_catalog_listing_work set next_retry_at=now()-interval '1 second' where status='pending';")
        self.assertEqual(self.sql(f"select catalog_close_review_cycle('{self.owner}','{self.cycle}');"),'f')
        self.checkpoint(status='pending',diagnostics={'classification':'ready_for_scoring'})
        self.assertEqual(self.sql(f"select catalog_close_review_cycle('{self.owner}','{self.cycle}');"),'f')
        self.checkpoint(status='resolved',next_retry_at=None,diagnostics={'classification':'scored'})
        self.checkpoint() # harmless replay must not duplicate or resurrect work
        self.assertEqual(self.sql("select count(*) from sourcing_catalog_listing_work where ebay_item_id='v1|123|0' and status='resolved';"),'4')
        self.assertEqual(json.loads(self.sql('select catalog_unresolved_summary();'))['total'],1)
        self.assertEqual(self.sql("select summary_json->>'title' from sourcing_catalog_listing_work where ebay_item_id='review';"),'retained evidence')

    def test_carried_review_new_material_resolves_original_without_stealing_scope(self):
        self.checkpoint(status='review',diagnostics={'review_scope':'scope','review_fingerprint':'old','evidence_attempts':2})
        target=str(uuid.uuid4())
        new_cycle=str(uuid.uuid4())
        self.sql(f"update sourcing_coverage_cycles set status='completed_with_exceptions';insert into sourcing_coverage_cycles(coverage_cycle_id) values('{new_cycle}');insert into sourcing_coverage_cycle_items(cycle_item_id,coverage_cycle_id,asin,queue_position,priority_bucket) values('{target}','{new_cycle}','B000000001',2,'3_catalog_remaining');")
        self.sql(f"select catalog_carry_listing_work('{self.owner}','{self.item}','{target}','v1|123|0','wrong');",ok=False)
        self.sql(f"select catalog_carry_listing_work('{self.owner}','{self.item}','{target}','v1|123|0','scope');")
        self.assertEqual(self.sql(f"select catalog_reopen_review('{self.owner}','{target}','v1|123|0','{{\"itemId\":\"v1|123|0\",\"title\":\"fresh\"}}','query','new','scope');"),'t')
        self.assertEqual(self.sql("select count(*) from sourcing_catalog_listing_work where status='pending' and attempts=0 and summary_json->>'title'='fresh';"),'2')
        self.sql(f"select catalog_listing_checkpoint('{self.owner}','{target}','v1|123|0','{{\"status\":\"resolved\",\"diagnostics\":{{\"classification\":\"scored\"}}}}');")
        self.assertEqual(self.sql("select count(*) from sourcing_catalog_listing_work where status='resolved';"),'2')

    def test_unfinished_percentage_never_rounds_to_full_coverage(self):
        self.sql(f"insert into sourcing_coverage_cycle_items(coverage_cycle_id,asin,queue_position,priority_bucket,processing_status) select '{self.cycle}','TEST'||n,n+1,'3_catalog_remaining','searched' from generate_series(1,1853) n;")
        self.sql(f"insert into sourcing_coverage_cycle_items(coverage_cycle_id,asin,queue_position,priority_bucket) select '{self.cycle}','WAIT'||n,n+1855,'3_catalog_remaining' from generate_series(1,6)n;")
        self.assertEqual(self.refresh()['completion_percentage'],99.62)

    def test_systemic_failure_and_ready_for_scoring_cannot_hide_behind_future_retry(self):
        for classification in ('systemic','ready_for_scoring'):
            self.checkpoint(status='pending',next_retry_at='2099-01-01T00:00:00Z',diagnostics={'classification':classification})
            self.sql("update sourcing_coverage_cycle_items set processing_status='paused',discovery_completed_at=now();")
            self.assertEqual(self.sql(f"select catalog_close_review_cycle('{self.owner}','{self.cycle}');"),'f')


if __name__=='__main__':unittest.main()
