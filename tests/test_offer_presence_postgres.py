"""Offer-ID retention against real isolated PostgreSQL. No production reads/writes."""
import json
import os
import subprocess
import time
import unittest
import uuid
from pathlib import Path
from test_mf_listing_batches import DOCKER, lit, js
from test_purchase_intake_transactions import ReceiptTransactions

ROOT=Path(__file__).resolve().parents[1]

@unittest.skipUnless(__name__=='__main__' or os.environ.get('MBOP_POSTGRES_TESTS')=='1','Explicit isolated PostgreSQL test')
class OfferPresenceTransactions(unittest.TestCase):
    sql=classmethod(ReceiptTransactions.sql.__func__)
    @classmethod
    def setUpClass(cls):
        cls.container='mbop-offer-presence-'+uuid.uuid4().hex[:10]
        subprocess.run(DOCKER+['run','--rm','-d','--name',cls.container,'-e','POSTGRES_PASSWORD=isolated-test','postgres:17'],check=True,capture_output=True)
        cls.addClassCleanup(lambda:subprocess.run(DOCKER+['stop',cls.container],check=True,capture_output=True))
        for _ in range(100):
            if subprocess.run(DOCKER+['exec',cls.container,'psql','-U','postgres','-Atc','select 1'],capture_output=True).returncode==0:
                time.sleep(1)
                if subprocess.run(DOCKER+['exec',cls.container,'psql','-U','postgres','-Atc','select 1'],capture_output=True).returncode==0:break
            time.sleep(.25)
        cls.sql('''create role anon; create role authenticated; create role service_role bypassrls;
        create function sourcing_bump_cache_version() returns trigger language plpgsql as $$begin return null; end$$;
        create table sourcing_declined_ebay_offers(ebay_legacy_item_id text primary key,declined_offer_amount numeric);
        create table sourcing_unresolved_ebay_offers(ebay_legacy_item_id text primary key,offer_amount numeric);
        create function record_sourcing_declined_offers(offers jsonb) returns void language sql as $$
          insert into sourcing_declined_ebay_offers select ebay_legacy_item_id,declined_offer_amount from jsonb_to_recordset(offers) as x(ebay_legacy_item_id text,declined_offer_amount numeric) on conflict do nothing $$;
        create function record_sourcing_unresolved_offers(offers jsonb) returns void language sql as $$
          insert into sourcing_unresolved_ebay_offers select ebay_legacy_item_id,offer_amount from jsonb_to_recordset(offers) as x(ebay_legacy_item_id text,offer_amount numeric) on conflict do nothing $$;
        ''')
        old=(ROOT/'supabase/migrations/20261201050950_mbop_ebay_operational_routing_offer_demand.sql').read_text(encoding='utf-8-sig')
        cls.sql(old[old.index('create table public.ebay_offer_history_refresh'):old.index('-- Adopt an already-complete')])
        for name in ['ebay_offer_history_claim','ebay_offer_history_finish']:
            start=old.index('create function public.'+name+'(')
            stop=old.index('end $$;',start)+len('end $$;')
            cls.sql(old[start:stop])
        cls.sql((ROOT/'supabase/migrations/20261219035014_mbop_offer_presence_nonblocking_history.sql').read_text(encoding='utf-8-sig'))

    def setUp(self):
        self.sql('truncate ebay_offer_history_refresh,sourcing_ebay_offer_presence,sourcing_declined_ebay_offers,sourcing_unresolved_ebay_offers;')
        self.owner=str(uuid.uuid4())
        self.assertEqual(json.loads(self.sql(f"select ebay_offer_history_claim('app',{lit(self.owner)})"))['status'],'claimed')

    def finish(self,seen,success=True,owner=None,declines=None,ok=True):
        return self.sql(f"select ebay_offer_history_finish_observed('app',{lit(owner or self.owner)},{str(success).lower()},{js(declines or [])},'[]',null,{js(seen)})",ok=ok)

    def test_id_only_positive_evidence_and_valid_empty_refresh_do_not_erase_history(self):
        self.finish([{'ebay_legacy_item_id':'123456789012'}])
        self.assertEqual(self.sql('select ebay_legacy_item_id from vw_sourcing_prior_offer_presence'),'123456789012')
        self.assertEqual(self.sql('select count(*) from sourcing_declined_ebay_offers'),'0')
        self.sql("update ebay_offer_history_refresh set attempted_day=(now() at time zone 'America/Los_Angeles')::date-1,successful_day=(now() at time zone 'America/Los_Angeles')::date-1")
        self.owner=str(uuid.uuid4());self.sql(f"select ebay_offer_history_claim('app',{lit(self.owner)})")
        self.finish([])
        self.assertEqual(self.sql('select count(*) from sourcing_ebay_offer_presence'),'1')

    def test_existing_amount_records_are_recognized_without_backfill_or_provider_reads(self):
        self.sql("insert into sourcing_declined_ebay_offers values('111',10); insert into sourcing_unresolved_ebay_offers values('222',20)")
        self.assertEqual(self.sql('select string_agg(ebay_legacy_item_id,\',\' order by ebay_legacy_item_id) from vw_sourcing_prior_offer_presence'),'111,222')

    def test_failed_refresh_does_not_add_ids_or_claim_success(self):
        self.finish([{'ebay_legacy_item_id':'123'}],success=False)
        self.assertEqual(self.sql('select count(*) from sourcing_ebay_offer_presence'),'0')
        self.assertEqual(self.sql('select status from ebay_offer_history_refresh'),'unresolved')

    def test_bad_id_rolls_back_finish_and_all_amount_writes(self):
        self.finish([{'ebay_legacy_item_id':'bad'}],declines=[{'ebay_legacy_item_id':'123','declined_offer_amount':10}],ok=False)
        self.assertEqual(self.sql('select status from ebay_offer_history_refresh'),'running')
        self.assertEqual(self.sql('select count(*) from sourcing_declined_ebay_offers'),'0')
        self.assertEqual(self.sql('select count(*) from sourcing_ebay_offer_presence'),'0')

    def test_wrong_or_expired_lease_never_writes_ids(self):
        self.finish([{'ebay_legacy_item_id':'123'}],owner=str(uuid.uuid4()),ok=False)
        self.sql("update ebay_offer_history_refresh set lease_until=now()-interval '1 second'")
        self.finish([{'ebay_legacy_item_id':'123'}],ok=False)
        self.assertEqual(self.sql('select count(*) from sourcing_ebay_offer_presence'),'0')

    def test_duplicate_ids_and_retried_finish_do_not_duplicate_evidence(self):
        self.finish([{'ebay_legacy_item_id':'123'}]*2)
        self.assertEqual(self.sql('select count(*) from sourcing_ebay_offer_presence'),'1')
        self.finish([{'ebay_legacy_item_id':'123'}],ok=False)
        self.assertEqual(self.sql('select count(*) from sourcing_ebay_offer_presence'),'1')

    def test_access_and_schema_bound(self):
        for role in ['anon','authenticated']:
            self.sql(f'set role {role}; select * from vw_sourcing_prior_offer_presence',ok=False)
            self.sql(f"set role {role}; select ebay_offer_history_finish_observed('app',{lit(self.owner)},true,'[]','[]',null,'[]')",ok=False)
        self.finish([{'ebay_legacy_item_id':str(i)} for i in range(2001)],ok=False)
        self.assertEqual(self.sql('select status from ebay_offer_history_refresh'),'running')

if __name__=='__main__':unittest.main(defaultTest='OfferPresenceTransactions')
