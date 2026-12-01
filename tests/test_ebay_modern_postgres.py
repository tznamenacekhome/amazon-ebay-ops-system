"""Atomic offer/day and coordinated Browse admission in disposable PostgreSQL."""
import json
import os
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import test_flipmine_postgres as fixture
from test_mf_listing_batches import lit,js

ROOT=Path(__file__).resolve().parents[1]
MIGRATION='20261201050950_mbop_ebay_operational_routing_offer_demand.sql'

@unittest.skipUnless(os.environ.get('MBOP_POSTGRES_TESTS')=='1','Explicit disposable PostgreSQL suite')
class ModernApiPersistence(unittest.TestCase):
    sql=classmethod(fixture.FlipmineTransactions.sql.__func__)
    @classmethod
    def setUpClass(cls):
        fixture.FlipmineTransactions.setUpClass.__func__(cls)
        cls.sql("alter table sourcing_runs add column started_at timestamptz;alter table sourcing_runs add constraint sourcing_runs_status_check check(status in ('planned','running','completed','failed'));create table scheduler_run_jobs(job_name text,status text,command text,started_at timestamptz,finished_at timestamptz);")
        # Apply the real cache functions without unrelated projection triggers.
        cls.sql((ROOT/'supabase/migrations/20260914193000_mbop_sourcing_read_cache.sql').read_text().split('create trigger sourcing_cache_changed')[0])
        for name in ('20260712000000_mbop_add_sourcing_coverage_cycles.sql',
                     '20260908000000_mbop_declined_buying_offers.sql',
                     '20261102011542_mbop_sourcing_unresolved_buyer_offers.sql',
                     '20261124043618_mbop_shared_ebay_trading_enrichment.sql',
                     '20261129060000_mbop_catalog_listing_recovery.sql',
                     '20261129064500_mbop_catalog_terminal_review_cycles.sql',
                     '20261130030308_mbop_catalog_cycle_rollover.sql',MIGRATION):
            cls.sql((ROOT/'supabase/migrations'/name).read_text())

    def setUp(self):
        self.sql('truncate scheduler_run_jobs,ebay_offer_history_refresh,sourcing_declined_ebay_offers,sourcing_unresolved_ebay_offers,ebay_api_resource_limits,ebay_api_usage,ebay_api_events,sourcing_flipmine_runs,sourcing_coverage_cycles cascade;')
        self.owner=str(uuid.uuid4())

    def claim(self,owner=None):
        return json.loads(self.sql(f"select ebay_offer_history_claim('app',{lit(owner or self.owner)});"))

    def finish(self,success=True,declines=None,unresolved=None,owner=None,ok=True):
        value=self.sql(f"select ebay_offer_history_finish('app',{lit(owner or self.owner)},{str(success).lower()},{js(declines or [])},{js(unresolved or [])},'fixture_failure');",ok=ok)
        return json.loads(value) if ok else None

    def observe(self,remaining,resource='buy.browse'):
        self.sql(f"select ebay_quota_observe('app',{lit(resource)},{js(dict(limit=5000,count=5000-remaining,remaining=remaining,reset='2099-01-01T08:00:00Z',timeWindow=86400))});")

    def admit(self,operation='detail',priority='catalog',resource='buy.browse'):
        return json.loads(self.sql(f"select ebay_quota_admit('app',{lit(resource)},'catalog',{lit(operation)},{lit(priority)},false);"))

    def test_concurrent_demand_only_one_worker_can_fetch(self):
        with ThreadPoolExecutor(max_workers=6) as pool:
            results=list(pool.map(lambda _:self.claim(str(uuid.uuid4())),range(6)))
        self.assertEqual(sum(r['status']=='claimed' for r in results),1)
        self.assertEqual(sum(r['status']=='busy' for r in results),5)

    def test_offer_state_invalidates_presentation_cache_without_fresh_claim_churn(self):
        before=json.loads(self.sql('select sourcing_cache_version();'))['revision']
        self.claim();claimed=json.loads(self.sql('select sourcing_cache_version();'))['revision']
        self.assertGreater(claimed,before)
        self.finish();completed=json.loads(self.sql('select sourcing_cache_version();'))['revision']
        self.assertGreater(completed,claimed)
        self.assertEqual(self.claim()['status'],'fresh')
        self.assertEqual(json.loads(self.sql('select sourcing_cache_version();'))['revision'],completed)

    def test_rollout_adopts_only_verified_same_day_complete_history(self):
        self.observe(1000)
        self.sql("insert into scheduler_run_jobs values('eBay buyer declined offers','failed','python integrations/sync_ebay_buying_offers.py --apply',now(),now());")
        migration=(ROOT/'supabase/migrations'/MIGRATION).read_text()
        seed=migration[migration.index('insert into public.ebay_offer_history_refresh'):migration.index('create function public.ebay_offer_history_claim')]
        self.sql(seed);self.assertEqual(self.sql('select count(*) from ebay_offer_history_refresh;'),'0')
        self.sql("update scheduler_run_jobs set status='ok';")
        self.sql(seed);self.assertEqual(self.claim()['status'],'fresh')

    def test_rollout_does_not_infer_success_for_ambiguous_application_scope(self):
        self.observe(1000)
        self.sql("insert into ebay_api_resource_limits(app_key,resource) values('other','trading');insert into scheduler_run_jobs values('eBay buyer declined offers','ok','python integrations/sync_ebay_buying_offers.py --apply',now(),now());")
        migration=(ROOT/'supabase/migrations'/MIGRATION).read_text()
        self.sql(migration[migration.index('insert into public.ebay_offer_history_refresh'):migration.index('create function public.ebay_offer_history_claim')])
        self.assertEqual(self.sql('select count(*) from ebay_offer_history_refresh;'),'0')

    def test_valid_empty_is_fresh_but_retained_declines_and_unknowns_survive(self):
        self.sql("select record_sourcing_declined_offers('[{\"ebay_legacy_item_id\":\"123\",\"declined_offer_amount\":20}]');select record_sourcing_unresolved_offers('[{\"ebay_legacy_item_id\":\"456\",\"offer_amount\":12}]');")
        self.claim();self.assertEqual(self.finish()['status'],'fresh')
        self.assertEqual(self.claim()['status'],'fresh')
        self.assertEqual(self.sql('select sum(declined_offer_amount) from vw_sourcing_offer_limits;'),'32.00')

    def test_failed_partial_and_interrupted_attempts_are_not_retried_same_pacific_day(self):
        self.claim();self.assertEqual(self.finish(False)['status'],'unresolved')
        self.assertEqual(self.claim()['status'],'unresolved')
        self.sql("update ebay_offer_history_refresh set status='running',lease_until=now()-interval '1 second',error_category=null;")
        self.assertEqual(self.claim()['reason'],'interrupted_offer_history_refresh')

    def test_utc_rollover_is_not_a_new_pacific_refresh_day(self):
        self.claim();self.finish()
        self.sql("update ebay_offer_history_refresh set attempted_at=((attempted_day+1)::timestamp at time zone 'UTC');")
        self.assertEqual(self.claim()['status'],'fresh')
        self.assertEqual(self.sql("select attempted_day=(now() at time zone 'America/Los_Angeles')::date from ebay_offer_history_refresh;"),'t')
        self.sql("update ebay_offer_history_refresh set attempted_day=attempted_day-1,successful_day=successful_day-1;")
        self.assertEqual(self.claim()['status'],'claimed')

    def test_lease_fence_and_atomic_evidence_writes(self):
        self.claim();self.finish(owner=str(uuid.uuid4()),ok=False)
        self.finish(declines=[{'ebay_legacy_item_id':'123','declined_offer_amount':20}],
                    unresolved=[{'ebay_legacy_item_id':'bad','offer_amount':10}],ok=False)
        self.assertEqual(self.sql('select count(*) from sourcing_declined_ebay_offers;'),'0')
        self.assertEqual(self.sql('select status from ebay_offer_history_refresh;'),'running')
        self.finish(declines=[{'ebay_legacy_item_id':'123','declined_offer_amount':20}])
        self.finish(ok=False)
        self.assertEqual(self.sql('select count(*) from sourcing_declined_ebay_offers;'),'1')

    def test_fixed_browse250_preserved_while_trading500_remains(self):
        self.observe(251);self.assertTrue(self.admit()['allowed'])
        self.assertEqual(self.admit()['reason'],'protected_operational_capacity')
        self.assertTrue(self.admit(priority='essential')['allowed'])
        self.observe(500,'trading')
        self.assertFalse(self.admit(resource='trading')['allowed'])
        self.assertTrue(self.admit(priority='essential',resource='trading')['allowed'])

    def test_search_drains_saved_enrichment_before_spending_last_headroom(self):
        cycle=str(uuid.uuid4());item=str(uuid.uuid4())
        self.sql(f"insert into sourcing_coverage_cycles(coverage_cycle_id) values('{cycle}');insert into sourcing_coverage_cycle_items(cycle_item_id,coverage_cycle_id,asin,queue_position,priority_bucket) values('{item}','{cycle}','B000000001',1,'3_catalog_remaining');insert into sourcing_catalog_listing_work(cycle_item_id,asin,ebay_item_id,query,summary_json) select '{item}','B000000001','v1|'||x||'|0','fixture','{{}}' from generate_series(1,3) x;")
        self.observe(253)
        self.assertEqual(self.admit('search')['reason'],'enrichment_headroom')
        self.assertTrue(self.admit()['allowed'])
        self.sql("update sourcing_catalog_listing_work set status='resolved';")
        self.assertTrue(self.admit('search')['allowed'])
        self.assertFalse(self.admit('search')['allowed'])
        self.assertTrue(self.admit()['allowed'])

    def test_operational_background_is_not_a_source_class_or_essential_reserve_bypass(self):
        self.observe(251)
        self.sql(f"select flipmine_begin('{uuid.uuid4()}');insert into ebay_api_usage values('app','buy.browse','catalog',(now() at time zone 'America/Los_Angeles')::date,2375);")
        self.assertEqual(self.admit()['reason'],'sourcing_fair_share_reached')
        self.assertTrue(self.admit(priority='operational')['allowed'])
        self.assertEqual(self.admit(priority='operational')['reason'],'protected_operational_capacity')
        self.assertTrue(self.admit(priority='essential')['allowed'])

    def test_new_state_and_helpers_are_service_only(self):
        self.assertEqual(self.sql("select has_table_privilege('authenticated','ebay_offer_history_refresh','SELECT');"),'f')
        for signature in ('ebay_offer_history_claim(text,uuid)','ebay_offer_history_finish(text,uuid,boolean,jsonb,jsonb,text)','ebay_catalog_detail_backlog()'):
            self.assertEqual(self.sql(f"select has_function_privilege('anon',{lit(signature)},'EXECUTE');"),'f')

if __name__=='__main__':unittest.main()
