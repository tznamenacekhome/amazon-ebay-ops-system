"""Cross-worker cache persistence in disposable PostgreSQL; no published ports."""
import json
import os
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock,patch

sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'integrations'),str(Path(__file__).resolve().parent)]
from test_flipmine_postgres import FlipmineTransactions
from test_mf_listing_batches import lit,js
from test_ebay_evidence_reuse import CacheQuery,SharedEvidenceReuseTests
import ebay_browse_budget as budget


class PostgresCacheQuery(CacheQuery):
    def execute(self):
        if self.write:
            r=self.write
            self.db.sql('insert into ebay_listing_detail_cache(app_key,marketplace,item_id,buyer_context,payload,fetched_at,expires_at) values ('+
                ','.join([lit(r[k]) for k in ('app_key','marketplace','item_id','buyer_context')]+[js(r['payload']),lit(r['fetched_at']),lit(r['expires_at'])])+
                ') on conflict(app_key,marketplace,item_id,buyer_context) do update set payload=excluded.payload,fetched_at=excluded.fetched_at,expires_at=excluded.expires_at;')
            return SimpleNamespace(data=[r])
        where=' and '.join(k+'='+lit(v) for k,v in self.filters.items())
        rows=self.db.sql('select coalesce(jsonb_agg(t),\'[]\'::jsonb) from (select * from ebay_listing_detail_cache where '+where+') t;')
        return SimpleNamespace(data=json.loads(rows))


class PostgresCacheDB:
    def __init__(self,sql):self.sql=sql
    def table(self,name):
        assert name=='ebay_listing_detail_cache'
        return PostgresCacheQuery(self)


@unittest.skipUnless(os.environ.get('MBOP_POSTGRES_TESTS')=='1' or __name__=='__main__','Explicit disposable PostgreSQL suite')
class CachePersistenceTests(unittest.TestCase):
    sql=classmethod(FlipmineTransactions.sql.__func__)
    router=SharedEvidenceReuseTests.router
    @classmethod
    def setUpClass(cls):FlipmineTransactions.setUpClass.__func__(cls)
    def setUp(self):
        self.sql('truncate ebay_listing_detail_cache;')
        self.db=PostgresCacheDB(self.sql)
        self.env=patch.dict(os.environ,{'EBAY_CLIENT_ID':'disposable-fixture','MBOP_EBAY_TRADING_ENRICHMENT':'true',
                                       'MBOP_EBAY_EVIDENCE_TTL_SECONDS':'900'})
        self.env.start();self.addCleanup(self.env.stop)

    def test_catalog_to_flipmine_is_one_persisted_observation_without_quota(self):
        first,_=self.router('ebay_sourcing_search.py');first.get('123456789012')
        before=self.sql('select fetched_at::text from ebay_listing_detail_cache;')
        second,g=self.router('import_flipmine.py')
        g.reserve.side_effect=AssertionError('Fresh cache must not spend quota')
        _,metrics=second.get('123456789012',required=['localizedAspects.Game Name'])
        second.trading.assert_not_called();second.browse.assert_not_called()
        self.assertEqual(metrics['duplicate_detail_calls_prevented_count'],1)
        self.assertEqual(self.sql('select count(*) from ebay_listing_detail_cache'),'1')
        self.assertEqual(self.sql('select fetched_at::text from ebay_listing_detail_cache'),before)

    def test_resaving_cached_evidence_does_not_extend_database_expiration(self):
        first,g=self.router('catalog');first.get('123456789012')
        self.sql("update ebay_listing_detail_cache set fetched_at=now()-interval '14 minutes',expires_at=now()+interval '1 minute';")
        # Use precisely fetched_at+TTL, avoiding separate now() rounding.
        self.sql("update ebay_listing_detail_cache set expires_at=fetched_at+interval '15 minutes';")
        expiry=self.sql('select expires_at::text from ebay_listing_detail_cache')
        key=first.key('v1|123456789012|0')
        g.save(key,g.cached(key))
        self.assertEqual(self.sql('select expires_at::text from ebay_listing_detail_cache'),expiry)
        self.sql("update ebay_listing_detail_cache set expires_at=now()-interval '1 second';")
        second,_=self.router('flipmine');second.get('123456789012')
        second.trading.assert_called_once()

    def test_shipping_contexts_remain_separate_and_replay_is_duplicate_free(self):
        first,_=self.router('catalog');first.get('123456789012')
        for _ in range(2):
            other,_=self.router('flipmine',SimpleNamespace(buyer_country='US',buyer_zip='10001'))
            other.get('123456789012')
        self.assertEqual(self.sql('select count(*) from ebay_listing_detail_cache'),'2')
        self.assertEqual(self.sql('select count(distinct buyer_context) from ebay_listing_detail_cache'),'2')


if __name__=='__main__':unittest.main()
