import sys, unittest, xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'integrations'))
from ebay_purchase_condition import ConditionResolver, KEY, NS

def transaction(condition=None, variation=False):
    return ET.fromstring('<Transaction xmlns="'+NS['e']+'"><TransactionID>42</TransactionID><CreatedDate>2026-12-19T00:00:00Z</CreatedDate><Item><ItemID>298485678151</ItemID>'+('<ConditionID>'+condition+'</ConditionID>' if condition else '')+('<Variation/>' if variation else '')+'</Item></Transaction>')

def response(condition='1000', item='298485678151'):
    return Mock(content=('<GetItemResponse xmlns="'+NS['e']+'"><Ack>Success</Ack><Item><ItemID>'+item+'</ItemID><ConditionID>'+condition+'</ConditionID><ConditionDisplayName>Brand New</ConditionDisplayName></Item></GetItemResponse>').encode())

class EvidenceTests(unittest.TestCase):
    def test_unnamespaced_orders(self):
        tx=ET.fromstring('<Transaction><TransactionID>42</TransactionID><Item><ItemID>298485678151</ItemID><ConditionID>1000</ConditionID></Item></Transaction>')
        self.assertEqual(ConditionResolver(Mock()).resolve(tx,'token')['condition'],'new')
    def test_fixture_contract(self):
        import json
        cases=json.loads((Path(__file__).parent/'fixtures/mf_condition_evidence_cases.json').read_text())['cases']
        self.assertEqual(len(cases),3)
        for row in cases:
            self.assertIn(row.get('expected',row.get('expected_purchase_condition')),('unknown','used_good'))
    def test_direct_orders(self):
        post=Mock();r=ConditionResolver(post).resolve(transaction('1000'),'token')
        self.assertEqual(r['condition'],'new');post.assert_not_called()
    def test_known_override(self):
        post=Mock();r=ConditionResolver(post).resolve(transaction('1000'),'token',{'condition':'used_good'})
        self.assertEqual(r['condition'],'used_good');post.assert_not_called()
    def test_purchase_getitem_cached_bounded(self):
        post=Mock(return_value=response());resolver=ConditionResolver(post,limit=1)
        for _ in range(2):self.assertEqual(resolver.resolve(transaction(),'token')['condition'],'new')
        self.assertEqual(post.call_count,1);args=post.call_args.kwargs
        root=ET.fromstring(args['data']);self.assertEqual(root.findtext('e:TransactionID',namespaces=NS),'42')
        self.assertEqual(args['priority'],'background')
        other=transaction();other.find('e:TransactionID',NS).text='43'
        self.assertEqual(resolver.resolve(other,'token')['condition'],'unknown');self.assertEqual(post.call_count,1)
    def test_exact_snapshot_before_network(self):
        post=Mock();lookup=Mock(return_value={'ebay_condition_id':'1000','captured_at':'2026-12-18T00:00:00Z','listing_snapshot_id':'synthetic','transaction_id':'42'})
        r=ConditionResolver(post,snapshot_lookup=lookup).resolve(transaction(),'token')
        self.assertEqual(r['condition'],'new');self.assertEqual(r['evidence']['source'],'ebay_sourcing_purchase_snapshot');post.assert_not_called()
    def test_two_purchases_same_listing_after_revision(self):
        post=Mock(side_effect=[response('1000'),response('5000')])
        resolver=ConditionResolver(post,snapshot_lookup=Mock(return_value={'ebay_condition_id':'1000'}))
        first=transaction();second=transaction();second.find('e:TransactionID',NS).text='43'
        a=resolver.resolve(first,'token');b=resolver.resolve(second,'token')
        self.assertEqual((a['condition'],b['condition']),('new','used_good'))
        self.assertEqual((a['evidence']['transaction_id'],b['evidence']['transaction_id']),('42','43'))
        self.assertEqual(post.call_count,2)
        self.assertEqual(resolver.resolve(first,'token')['condition'],'new')
    def test_listing_wide_cache_is_not_purchase_time_proof(self):
        lookup=Mock(return_value={'ebay_condition_id':'1000','captured_at':'2026-12-18T00:00:00Z'})
        r=ConditionResolver(Mock(return_value=response('5000')),snapshot_lookup=lookup).resolve(transaction(),'token')
        self.assertEqual(r['condition'],'used_good')
        self.assertEqual(r['evidence']['source'],'ebay_getitem_transaction')
    def test_wrong_identity_unknown(self):
        self.assertEqual(ConditionResolver(Mock(return_value=response(item='999999999999'))).resolve(transaction(),'token')['condition'],'unknown')
    def test_variation_without_direct_evidence_is_pending(self):
        post=Mock();self.assertEqual(ConditionResolver(post).resolve(transaction(variation=True),'token')['condition'],'unknown');post.assert_not_called()
    def test_quota_pause_stops_optional_calls(self):
        class EbayQuotaPaused(Exception):resource='trading'
        post=Mock(side_effect=EbayQuotaPaused());resolver=ConditionResolver(post)
        self.assertEqual(resolver.resolve(transaction(),'token')['condition'],'unknown')
        self.assertEqual(resolver.resolve(transaction(),'token')['condition'],'unknown');self.assertEqual(post.call_count,1)
    def test_unknown_id_not_guessed_from_display(self):
        self.assertEqual(ConditionResolver(Mock(return_value=response(condition='9999'))).resolve(transaction(),'token')['condition'],'unknown')
    def test_saved_evidence_requires_transaction(self):
        saved={'condition':'unknown','raw_import_json':{KEY:{'item_id':'298485678151','transaction_id':'different','condition_id':'1000','normalized':'new','source':'ebay_getitem_transaction'}}}
        post=Mock(return_value=response(condition='9999'));self.assertEqual(ConditionResolver(post).resolve(transaction(),'token',saved)['condition'],'unknown')

if __name__=='__main__':unittest.main()
