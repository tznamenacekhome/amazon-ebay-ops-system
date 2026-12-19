import unittest
from contextlib import ExitStack
from types import SimpleNamespace
from unittest.mock import Mock,patch

import build_sourcing_seed_asins as seeds


class MfCatalogTests(unittest.TestCase):
    def build(self,listings,keepa=(),research=()):
        def page(_db,table,_columns,**kwargs):
            return {'amazon_skus':listings,'vw_latest_keepa_product_snapshot':list(keepa),
                    'wholesale_amazon_candidates':[{'asin':a} for a in research]}[table]
        with ExitStack() as stack:
            stack.enter_context(patch.object(seeds,'paginate_table',side_effect=page))
            for name,value in [('latest_listing_context_by_sku',{}),('latest_listing_context_by_asin',{}),
                               ('latest_inventory_by_asin',{}),('latest_catalog_context_by_asin',{}),
                               ('fetch_blocked_asins',set()),('latest_inventory_planning_by_asin',{})]:
                stack.enter_context(patch.object(seeds,name,return_value=value))
            stack.enter_context(patch.object(seeds,'finalize_seeds',side_effect=lambda rows,*a,**kw:list(rows)))
            return seeds.build_full_listing_seeds(object(),SimpleNamespace(min_amazon_price=20.99),100)

    def listing(self,**changes):
        return {'asin':'OWNED','seller_sku':'MF-SKU','fulfillment_channel':'DEFAULT','marketplace_id':'ATVPDKIKX0DER',
                'product_name':'Independent Quest PS4','listing_price':35,**changes}

    def test_mf_owned_listing_is_admitted_even_if_also_wholesale_research(self):
        result=self.build([self.listing()],research=['OWNED'])
        self.assertEqual([r['asin'] for r in result],['OWNED'])
        source=result[0]['listing_source']
        self.assertEqual((source['marketplace_id'],source['fulfillment_method'],source['seller_sku']),
                         ('ATVPDKIKX0DER','MF','MF-SKU'))

    def test_fba_preference_retains_its_own_sku_when_both_methods_exist(self):
        result=self.build([self.listing(),self.listing(seller_sku='FBA-SKU',fulfillment_channel='AMAZON_NA')])
        self.assertEqual(len(result),1)
        self.assertEqual(result[0]['seller_sku'],'FBA-SKU')
        self.assertEqual(result[0]['listing_source']['fulfillment_method'],'FBA')

    def test_unknown_method_scope_or_sku_never_supplies_listing_identity(self):
        for changes in [{'fulfillment_channel':'UNKNOWN_AMAZON'},{'marketplace_id':'OTHER'},
                        {'marketplace_id':None},{'seller_sku':None}]:
            with self.subTest(changes=changes):
                self.assertEqual(self.build([self.listing(**changes)]),[])

    def test_unowned_wholesale_research_still_cannot_enter_through_keepa(self):
        self.assertEqual(self.build([],keepa=[{'asin':'RESEARCH','title':'Quest PS4',
            'captured_at':'2099-01-01T00:00:00Z','buy_box_price_avg90_cents':4000}],research=['RESEARCH']),[])

    def test_conservative_price_floor_still_applies_to_owned_mf(self):
        self.assertEqual(self.build([self.listing()],keepa=[{'asin':'OWNED','buy_box_price_avg90_cents':1200}]),[])

    def test_inventory_uses_current_amazon_mf_observation_and_fba_balance(self):
        db=Mock();q=db.table.return_value
        for method in ('select','eq','in_','order','range'):getattr(q,method).return_value=q
        q.execute.side_effect=[SimpleNamespace(data=[{'id':'configured-account'}]),SimpleNamespace(data=[
            {'asin':'OWNED','amazon_listed_quantity':2},{'asin':'OWNED','amazon_listed_quantity':3},
            {'asin':'OTHER','amazon_listed_quantity':1}])]
        with patch.object(seeds,'latest_fba_inventory_by_asin',return_value={'OWNED':4}):
            self.assertEqual(seeds.latest_inventory_by_asin(db),{'OWNED':9,'OTHER':1})
        q.eq.assert_any_call('marketplace_id','ATVPDKIKX0DER')
        q.eq.assert_any_call('listing_state','in_stock')
        q.in_.assert_called_once_with('account_id',['configured-account'])
        self.assertEqual([c.args[0] for c in db.table.call_args_list],['amazon_mf_accounts','vw_mf_inventory_listings'])


if __name__=='__main__':unittest.main()
