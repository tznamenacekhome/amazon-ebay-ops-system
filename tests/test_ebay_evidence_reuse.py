"""Source-independent observation reuse; no network or production writes."""
import copy
import datetime as dt
import json
import os
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch
import requests

sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'integrations'),str(Path(__file__).resolve().parent)]
import ebay_listing_evidence as evidence
import ebay_browse_budget as budget
import import_flipmine as flipmine
from test_ebay_listing_evidence import payload, SETTINGS, xml


class CacheQuery:
    def __init__(self,db):self.db=db;self.filters={};self.write=None
    def select(self,*a):return self
    def eq(self,k,v):self.filters[k]=v;return self
    def limit(self,*a):return self
    def upsert(self,row,**kw):self.write=copy.deepcopy(row);return self
    def execute(self):
        if self.write:
            key=tuple(self.write[k] for k in ('app_key','marketplace','item_id','buyer_context'))
            self.db.rows[key]=self.write
            return SimpleNamespace(data=[copy.deepcopy(self.write)])
        return SimpleNamespace(data=[copy.deepcopy(r) for r in self.db.rows.values() if all(r[k]==v for k,v in self.filters.items())])


class CacheDB:
    def __init__(self):self.rows={}
    def table(self,name):
        assert name=='ebay_listing_detail_cache'
        return CacheQuery(self)


def gate(db,job):
    g=budget.BrowseBudget(db,job)
    g.reserve=Mock(return_value={'remaining':5000,'protected':500})
    g.event=Mock()
    return g


class SharedEvidenceReuseTests(unittest.TestCase):
    def setUp(self):
        self.env=patch.dict(os.environ,{'EBAY_CLIENT_ID':'offline-fixture','MBOP_EBAY_TRADING_ENRICHMENT':'true',
                                       'MBOP_EBAY_EVIDENCE_TTL_SECONDS':'900'})
        self.env.start();self.addCleanup(self.env.stop)
        self.db=CacheDB()

    def router(self,job,settings=SETTINGS):
        g=gate(self.db,job)
        r=evidence.ListingRouter('offline-token',settings,gate=g)
        item=evidence.normalize_item(xml(),settings)
        r.trading=Mock(return_value=item);r.browse=Mock(return_value=(item,{}))
        return r,g

    def test_catalog_then_flipmine_uses_persisted_evidence_even_without_quota(self):
        catalog,_=self.router('ebay_sourcing_search.py')
        catalog.get('123456789012')
        fm,g=self.router('import_flipmine.py')
        g.reserve.side_effect=AssertionError('A fresh cache hit cannot require quota')
        with patch.object(flipmine,'router_for',return_value=fm), \
             patch('refresh_sourcing_listing_availability_trading_fallback.get_access_token') as token:
            item=flipmine.fetch_listing('another-token','123456789012',SETTINGS)
        token.assert_not_called()
        self.assertEqual(item['itemId'],'v1|123456789012|0')
        fm.trading.assert_not_called();fm.browse.assert_not_called()
        self.assertEqual(len(self.db.rows),1)

    def test_flipmine_tab_does_not_preflight_away_a_fresh_cache_hit(self):
        catalog,_=self.router('catalog');catalog.get('123456789012')
        fm,g=self.router('import_flipmine.py')
        g.reserve.side_effect=AssertionError('Cached row must not require admission')
        fm.check=Mock(side_effect=AssertionError('Preflight skips usable evidence'))
        worker=Mock();worker.settings=SETTINGS;worker.sheet.spreadsheet_id='fixture'
        worker.run_id='fixture';worker.deadline=None
        def process(tab,row):
            flipmine.fetch_listing('offline','123456789012',SETTINGS)
            return 'evaluated'
        worker.process_row.side_effect=process
        tab={'tab_id':'saved','source_hash':'immutable','sourcing_run_id':'source'}
        with patch.object(flipmine,'rpc',side_effect=lambda db,name,**kw:tab if name=='flipmine_claim_tab' else {'failed':0}),\
             patch.object(flipmine,'read_rows',return_value=[{'status':'pending'}]),\
             patch.object(flipmine,'router_for',return_value=fm),patch.object(flipmine,'wait_for_database'),\
             patch.object(flipmine,'enforce_one_open_opportunity_per_asin'),patch.object(flipmine,'snapshot_new_opportunities'):
            flipmine.FlipmineImporter.process_tab(worker,{'sheet_id':0,'tab_name':'Saved'})
        worker.process_row.assert_called_once();fm.check.assert_not_called();fm.trading.assert_not_called()

    def test_preliminary_exclusion_is_an_observation_not_a_shared_pair_verdict(self):
        first,_=self.router('ebay_sourcing_search.py')
        item=payload();item['shippingOptions']=[];item['mbopEvidence']['shippingType']='Calculated'
        first.trading.return_value=item
        first.get('123456789012',viable=lambda _:False)
        second,_=self.router('import_flipmine.py')
        quote=requests.Response();quote.status_code=200
        quote._content=b'<Response xmlns="urn:ebay:apis:eBLBaseComponents"><Ack>Success</Ack><ShippingDetails><ShippingServiceOptions><ShippingService>USPS</ShippingService><ShippingServiceCost currencyID="USD">5</ShippingServiceCost></ShippingServiceOptions></ShippingDetails></Response>'
        with patch('refresh_sourcing_listing_availability_trading_fallback.get_access_token',return_value='offline-user') as token, \
             patch('ebay_trading.post',return_value=quote) as post:
            result,_=second.get('123456789012',viable=lambda _:True)
        token.assert_called_once();second.trading.assert_not_called();post.assert_called_once()
        self.assertEqual(post.call_args.kwargs['headers']['X-EBAY-API-CALL-NAME'],'GetItemShipping')
        self.assertEqual(post.call_args.kwargs['headers']['X-EBAY-API-IAF-TOKEN'],'offline-user')
        self.assertIn('<DestinationPostalCode>93022</DestinationPostalCode>',post.call_args.kwargs['data'])
        self.assertIn('<QuantitySold>1</QuantitySold>',post.call_args.kwargs['data'])
        self.assertEqual(result['shippingOptions'][0]['shippingCost']['value'],'5')

    def test_cached_shipping_token_failure_uses_verified_browse_fallback(self):
        first,_=self.router('catalog')
        item=payload();item['shippingOptions']=[];item['mbopEvidence']['shippingType']='Calculated'
        first.trading.return_value=item
        first.get('123456789012',viable=lambda _:False)
        second,_=self.router('catalog-retry')
        with patch('refresh_sourcing_listing_availability_trading_fallback.get_access_token',side_effect=requests.HTTPError('offline authorization failure')), \
             patch('ebay_trading.post') as post:
            result,_=second.get('123456789012',viable=lambda _:True)
        post.assert_not_called();second.trading.assert_not_called();second.browse.assert_called_once()
        self.assertEqual(result['shippingOptions'][0]['shippingCost']['value'],'4.25')

    def test_cached_shipping_token_failure_cannot_invent_shipping(self):
        first,_=self.router('catalog')
        item=payload();item['shippingOptions']=[];item['mbopEvidence']['shippingType']='Calculated'
        first.trading.return_value=item
        first.get('123456789012',viable=lambda _:False)
        second,_=self.router('catalog-retry');second.browse.return_value=(item,{})
        with patch('refresh_sourcing_listing_availability_trading_fallback.get_access_token',side_effect=requests.HTTPError('offline authorization failure')), \
             patch('ebay_trading.post') as post:
            with self.assertRaises(evidence.EbayTransientError) as failure:
                second.get('123456789012',viable=lambda _:True)
        post.assert_not_called();second.trading.assert_not_called();second.browse.assert_called_once()
        self.assertIn('buyer_shipping',failure.exception.context['missing_fields'])
        self.assertEqual(item['shippingOptions'],[])

    def test_fresh_getitem_and_shipping_share_one_loaded_token(self):
        router=evidence.ListingRouter('offline-browse',SETTINGS,gate=gate(self.db,'catalog'))
        detail=requests.Response();detail.status_code=200
        detail._content=ET.tostring(xml(shipping='<ShippingType>Calculated</ShippingType>'))
        quote=requests.Response();quote.status_code=200
        quote._content=b'<Response xmlns="urn:ebay:apis:eBLBaseComponents"><Ack>Success</Ack><ShippingDetails><ShippingServiceOptions><ShippingService>USPS</ShippingService><ShippingServiceCost currencyID="USD">5</ShippingServiceCost></ShippingServiceOptions></ShippingDetails></Response>'
        with patch('refresh_sourcing_listing_availability_trading_fallback.get_access_token',return_value='offline-user') as token, \
             patch('ebay_trading.post',side_effect=[detail,quote]) as post:
            result,_=router.get('123456789012',viable=lambda _:True)
        token.assert_called_once()
        self.assertEqual([c.kwargs['headers']['X-EBAY-API-CALL-NAME'] for c in post.call_args_list],['GetItem','GetItemShipping'])
        self.assertTrue(all(c.kwargs['headers']['X-EBAY-API-IAF-TOKEN']=='offline-user' for c in post.call_args_list))
        self.assertEqual(result['shippingOptions'][0]['shippingCost']['value'],'5')

    def test_cached_exclusion_can_be_rechecked_without_capacity_or_shipping(self):
        first,_=self.router('catalog')
        item=payload();item['shippingOptions']=[]
        first.trading.return_value=item
        first.get('123456789012',viable=lambda _:False)
        second,g=self.router('flipmine')
        g.reserve.side_effect=AssertionError('No provider request required')
        decision=Mock(return_value=False)
        _,metrics=second.get('123456789012',viable=decision)
        decision.assert_called_once();second.trading.assert_not_called()
        self.assertEqual(metrics['duplicate_detail_calls_prevented_count'],1)

    def test_reuse_never_restarts_expiration(self):
        first,g=self.router('catalog');key=first.key('v1|123456789012|0')
        original=dt.datetime.now(dt.UTC)-dt.timedelta(minutes=14)
        response=requests.Response();response.status_code=200;response._content=json.dumps(payload()).encode()
        with patch.object(budget,'utcnow',return_value=original):g.save(key,response)
        row=next(iter(self.db.rows.values()));expiry=row['expires_at']
        cached=g.cached(key)
        g.save(key,cached)
        second,_=self.router('flipmine');second.get('123456789012')
        self.assertEqual(next(iter(self.db.rows.values()))['expires_at'],expiry)
        second.trading.assert_not_called()
        with patch.object(budget,'utcnow',return_value=original+dt.timedelta(seconds=901)):
            self.assertIsNone(g.cached(key))

    def test_expired_cache_or_other_destination_requires_fresh_observation(self):
        first,_=self.router('catalog');first.get('123456789012')
        row=next(iter(self.db.rows.values()))
        row['expires_at']=(dt.datetime.now(dt.UTC)-dt.timedelta(seconds=1)).isoformat()
        second,_=self.router('flipmine');second.get('123456789012')
        second.trading.assert_called_once()
        third,_=self.router('flipmine',SimpleNamespace(buyer_country='US',buyer_zip='10001'))
        third.get('123456789012');third.trading.assert_called_once()
        self.assertEqual(len(self.db.rows),2)

    def test_future_or_over_ttl_cache_is_not_reused_even_with_later_expiration(self):
        r,g=self.router('catalog');r.get('123456789012');key=r.key('v1|123456789012|0')
        row=next(iter(self.db.rows.values()))
        row['expires_at']=(dt.datetime.now(dt.UTC)+dt.timedelta(hours=1)).isoformat()
        for offset in (-901,60):
            row['fetched_at']=(dt.datetime.now(dt.UTC)+dt.timedelta(seconds=offset)).isoformat()
            self.assertIsNone(g.cached(key))

    def test_legacy_writer_timestamp_cannot_rejuvenate_original_evidence(self):
        r,g=self.router('catalog');r.get('123456789012');key=r.key('v1|123456789012|0')
        row=next(iter(self.db.rows.values()))
        row['payload']['mbopObservation']['fetchedAt']=(dt.datetime.now(dt.UTC)-dt.timedelta(seconds=901)).isoformat()
        self.assertIsNone(g.cached(key))

    def test_partial_trading_cache_cannot_satisfy_its_own_browse_fallback(self):
        r,g=self.router('catalog');r.browse=evidence.ListingRouter.browse.__get__(r)
        incomplete=payload();incomplete['localizedAspects']=[]
        r.trading.return_value=incomplete
        response=requests.Response();response.status_code=200;response._content=json.dumps(payload()).encode()
        with patch.object(budget,'production_budget',return_value=g),\
             patch('ebay_sourcing_search.requests.get',return_value=response) as http:
            result,_=r.get('123456789012',required=['localizedAspects.Game Name'])
        http.assert_called_once()
        self.assertTrue(result['localizedAspects'])

    def test_contradictory_search_requires_actual_browse_refresh(self):
        first,_=self.router('catalog');first.get('123456789012')
        r,g=self.router('flipmine');r.browse=evidence.ListingRouter.browse.__get__(r)
        def admission(resource=budget.RESOURCE,**kwargs):
            if resource==budget.TRADING_RESOURCE:raise budget.EbayQuotaPaused('protected','2099-01-01T08:00:00Z')
            return {'remaining':5000}
        g.reserve.side_effect=admission
        revised=payload();revised['price']['value']='25'
        response=requests.Response();response.status_code=200;response._content=json.dumps(revised).encode()
        with patch.object(budget,'production_budget',return_value=g),\
             patch('ebay_sourcing_search.requests.get',return_value=response) as http:
            result,_=r.get('123456789012',summary={'price':revised['price']})
        http.assert_called_once();self.assertEqual(result['price']['value'],'25')

    def test_shipping_capacity_pause_keeps_the_completed_getitem_for_another_job(self):
        first,_=self.router('catalog')
        p=payload();p['shippingOptions']=[];p['mbopEvidence']['shippingType']='Calculated'
        first.trading.return_value=p;first.user_token='offline'
        pause=budget.EbayQuotaPaused('protected_operational_capacity','2099-01-01T08:00:00Z')
        first.browse.side_effect=pause
        with patch.object(evidence,'call',side_effect=pause):
            with self.assertRaises(evidence.EbayRateLimitedError):first.get('123456789012')
        second,g=self.router('flipmine')
        g.reserve.side_effect=AssertionError('Completed identity evidence is reusable')
        second.get('123456789012',viable=lambda _:False)
        second.trading.assert_not_called()

    def test_changed_seller_quantity_condition_shipping_or_price_invalidates_cache(self):
        changes=[{'seller':{'username':'different-seller'}},
                 {'estimatedAvailabilities':[{'estimatedAvailableQuantity':0}]},
                 {'conditionId':'3000'},{'price':{'value':'25','currency':'USD'}},
                 {'shippingOptions':[{'shippingCost':{'value':'8','currency':'USD'}}]}]
        for change in changes:
            with self.subTest(change=change):
                r,_=self.router('catalog');r.get('123456789012');r.trading.reset_mock()
                r.get('123456789012',summary=change)
                r.trading.assert_called_once()

    def test_equivalent_money_formatting_does_not_invalidate_cache(self):
        r,_=self.router('catalog');r.get('123456789012')
        r.get('123456789012',summary={'price':{'value':'20.00','currency':'USD'}})
        r.trading.assert_called_once()


class SearchShippingReuseTests(unittest.TestCase):
    def setUp(self):
        self.env=patch.dict(os.environ,{'MBOP_EBAY_TRADING_ENRICHMENT':'true'})
        self.env.start();self.addCleanup(self.env.stop)
        self.item=payload();self.item['shippingOptions']=[]
        self.item['mbopEvidence']['shippingType']='Calculated'
        self.summary=payload();self.summary['shippingOptions'][0]['shippingCostType']='FIXED'
        self.summary['_mbopSearchObservation']={'fetchedAt':dt.datetime.now(dt.UTC).isoformat(),
            'marketplace':'EBAY_US','buyer':{'country':'US','postalCode':'93022','quantity':1}}

    def test_fresh_search_quote_avoids_getitemshipping_and_keeps_oldest_age(self):
        g=Mock();g.app='fixture';g.cached.return_value=None
        r=evidence.ListingRouter('offline',SETTINGS,gate=g)
        r.trading=Mock(return_value=copy.deepcopy(self.item));r.browse=Mock()
        at=(dt.datetime.now(dt.UTC)-dt.timedelta(minutes=2)).isoformat()
        self.summary['_mbopSearchObservation']['fetchedAt']=at
        with patch.object(evidence,'call',side_effect=AssertionError('Redundant quote')):
            result,_=r.get('123456789012',summary=self.summary)
        r.browse.assert_not_called()
        self.assertEqual(result['shippingOptions'][0]['shippingCost']['value'],'4.25')
        self.assertEqual(result['mbopObservation']['fetchedAt'],at)

    def test_missing_or_conflicting_scope_never_supplies_shipping(self):
        changes=[lambda s:s.pop('_mbopSearchObservation'),
            lambda s:s['_mbopSearchObservation'].update(fetchedAt='2000-01-01T00:00:00Z'),
            lambda s:s['_mbopSearchObservation']['buyer'].update(postalCode='10001'),
            lambda s:s['_mbopSearchObservation']['buyer'].update(quantity=2),
            lambda s:s['_mbopSearchObservation'].update(marketplace='EBAY_GB'),
            lambda s:s.update(itemId='v1|999999999999|0'),
            lambda s:s.update(itemGroupHref='parent'),lambda s:s.update(conditionId='3000'),
            lambda s:s['price'].update(value='19'),
            lambda s:s['shippingOptions'][0]['shippingCost'].update(currency='GBP'),
            lambda s:s['shippingOptions'][0]['shippingCost'].update(value='NaN'),
            lambda s:s['shippingOptions'][0].update(shippingCostType='CALCULATED'),
            lambda s:s['shippingOptions'][0].update(shipToLocationUsedForEstimate={'postalCode':'10001'}),
            lambda s:s.update(buyingOptions=['AUCTION'])]
        r=evidence.ListingRouter('offline',SETTINGS,gate=Mock())
        for change in changes:
            s=copy.deepcopy(self.summary);change(s)
            with self.subTest(summary=s):
                self.assertFalse(r.reuse_search_shipping(copy.deepcopy(self.item),s))

    def test_unknown_shipping_and_restrictions_do_not_become_free(self):
        r=evidence.ListingRouter('offline',SETTINGS,gate=Mock())
        for change in ({'shipToLocations':{'regionExcluded':[{'regionName':'US'}]}},
                       {'itemLocation':{'country':'CA'}}):
            item=copy.deepcopy(self.item);item.update(change)
            self.assertFalse(r.reuse_search_shipping(item,self.summary))
        s=copy.deepcopy(self.summary);s['shippingOptions'][0].pop('shippingCost')
        self.assertFalse(r.reuse_search_shipping(copy.deepcopy(self.item),s))

    def test_incomplete_trading_identity_requires_fallback_before_exclusion(self):
        g=Mock();g.app='fixture';g.cached.return_value=None
        r=evidence.ListingRouter('offline',SETTINGS,gate=g)
        incomplete=payload();incomplete['localizedAspects']=[]
        r.trading=Mock(return_value=incomplete)
        r.browse=Mock(return_value=(payload(),{'detail_call_count':1}))
        viability=Mock(return_value=True)
        r.get('123456789012',required=['localizedAspects.Game Name'],viable=viability)
        r.browse.assert_called_once();viability.assert_called_once()
        self.assertTrue(viability.call_args.args[0]['localizedAspects'])


class PreliminaryPolicyTests(unittest.TestCase):
    def test_same_identity_context_rejects_before_shipping_and_preserves_reviews(self):
        from score_sourcing_opportunities import identity_matching_context,matching_diagnostics_for_candidate
        from sourcing_match_rules import evaluate_static_match_rules
        fixture=json.loads((Path(__file__).parent/'fixtures/quota_ea_sports_active2_20261203.json').read_text())
        c,s=fixture['candidate'],fixture['seed']
        legacy=evaluate_static_match_rules(c,s)
        self.assertNotEqual(legacy['recommendation'],'Blocked')
        review={'fixture':'scoped-operator-decision'}
        with patch.dict(os.environ,{'MBOP_SOURCING_PHASE3':'1'}),\
             patch('sourcing_phase3_refresh.scoped_reviews_for_candidates',return_value=[]) as read:
            context=identity_matching_context(Mock(),[s],{'sellers':{},'examples_by_key':{}})
            actual=matching_diagnostics_for_candidate(c,s,context)
        read.assert_called_once()
        self.assertEqual(context['offline_identity_policy'],'phase3_shadow')
        self.assertEqual(actual['recommendation'],'Blocked')
        with patch.dict(os.environ,{'MBOP_SOURCING_PHASE3':'1'}),\
             patch('sourcing_phase3_refresh.scoped_reviews_for_candidates',return_value=[review]):
            context=identity_matching_context(Mock(),[s],{'sellers':{'fixture':'preserve'}})
        self.assertEqual(context['offline_scoped_reviews'],[review])
        self.assertEqual(context['sellers'],{'fixture':'preserve'})
        self.assertTrue(context['offline_review_cutoff'])

    def test_legacy_mode_does_not_add_review_queries(self):
        from score_sourcing_opportunities import identity_matching_context
        with patch.dict(os.environ,{'MBOP_SOURCING_PHASE3':'0'}),\
             patch('sourcing_phase3_refresh.scoped_reviews_for_candidates') as read:
            self.assertEqual(identity_matching_context(Mock(),[{'asin':'fixture'}],{'sellers':{}}),{'sellers':{}})
        read.assert_not_called()


if __name__=='__main__':unittest.main()
