import unittest
import os
import subprocess,sys
import io,contextlib,copy
from types import SimpleNamespace
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch
from ebay_browse_budget import EbayQuotaPaused,TRADING_RESOURCE
for key,value in {'EBAY_CLIENT_ID':'fixture','EBAY_CLIENT_SECRET':'fixture','EBAY_REFRESH_TOKEN':'fixture',
                  'SUPABASE_URL':'https://example.supabase.co','SUPABASE_SERVICE_ROLE_KEY':'fixture'}.items():
    os.environ.setdefault(key,value)
from integrations import ebay_sync_buyer_purchases as sync


class BuyerImageQuotaRecovery(unittest.TestCase):
    def setUp(self):
        sync.ITEM_PICTURE_CACHE.clear()
        sync.IMAGE_ENRICHMENT_PAUSE=None
        sync.IMAGE_DEFERRED_IDS.clear()
        self.transaction=ET.parse(Path(__file__).parent/'fixtures/buyer_optional_image_quota_pause.xml').getroot()

    def test_optional_image_reserve_does_not_abort_transaction(self):
        error=EbayQuotaPaused('protected_operational_capacity','2099-01-01T08:00:00Z',TRADING_RESOURCE)
        with patch.object(sync,'listing_picture_urls',side_effect=error):
            raw=sync.transaction_with_listing_images(self.transaction,'fixture-token',None)
        self.assertEqual(raw['Transaction']['OrderLineItemID'],'fixture-line-1')
        self.assertEqual(raw['Transaction']['QuantityPurchased'],'2')
        self.assertEqual(raw['mbop_listing_image_lookup']['reason'],'protected_operational_capacity')
        self.assertEqual(raw['mbop_listing_image_lookup']['retry_at'],'2099-01-01T08:00:00Z')

    def test_pause_stops_other_optional_lookups_but_preserves_saved_urls(self):
        with patch.object(sync,'listing_picture_urls',side_effect=EbayQuotaPaused('protected_operational_capacity',resource=TRADING_RESOURCE)) as lookup:
            for item in ['123456789012','123456789013','123456789012']:
                self.transaction.find('Item/ItemID').text=item
                sync.transaction_with_listing_images(self.transaction,'fixture-token',None)
            existing={'raw_import_json':{sync.IMAGE_METADATA_KEY:{'ItemID':'123456789012','PictureURL':['https://example.test/retained-url']}}}
            result=sync.transaction_with_listing_images(self.transaction,'fixture-token',existing)
        self.assertEqual(lookup.call_count,1)
        self.assertEqual(result[sync.IMAGE_METADATA_KEY],existing['raw_import_json'][sync.IMAGE_METADATA_KEY])
        self.assertNotIn('mbop_listing_image_lookup',result)
        self.assertEqual(len(sync.IMAGE_DEFERRED_IDS),2)

    def test_systemic_core_order_failure_is_not_suppressed(self):
        with patch.object(sync,'parse_args'),patch.object(sync,'get_access_token',return_value='fixture'),patch.object(sync,'get_buyer_orders',side_effect=EbayQuotaPaused('provider_server_failure',resource=TRADING_RESOURCE)):
            with self.assertRaises(EbayQuotaPaused):sync.main()

    def test_actual_cli_handles_imported_quota_pause_and_continues(self):
        root=Path(__file__).resolve().parents[1]
        result=subprocess.run([sys.executable,str(root/'tests/fixtures/buyer_cli_quota_probe.py')],cwd=root,capture_output=True,text=True,timeout=30)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertNotIn('Traceback',result.stderr)
        self.assertIn('"orders_persisted": 2',result.stdout)

    def test_malformed_optional_xml_does_not_change_core_transaction(self):
        with patch.object(sync,'listing_picture_urls',side_effect=ET.ParseError('fixture invalid image metadata')):
            raw=sync.transaction_with_listing_images(self.transaction,'fixture-token',None)
        self.assertEqual(raw['Transaction']['OrderLineItemID'],'fixture-line-1')
        self.assertIsNone(sync.IMAGE_ENRICHMENT_PAUSE)

    def test_core_persistence_failure_logs_public_identity_not_sensitive_payload(self):
        order=ET.fromstring('<Order><OrderID>fixture-order</OrderID><TransactionArray/></Order>')
        order.find('TransactionArray').append(copy.deepcopy(self.transaction))
        args=SimpleNamespace(days_back=7,missing_tracking_lookback_days=90,missing_tracking_limit=250)
        with patch.object(sync,'parse_args',return_value=args),patch.object(sync,'get_access_token',return_value='fixture-token'),patch.object(sync,'get_buyer_orders',return_value=[order]),patch.object(sync,'fetch_no_tracking_order_ids',return_value=[]),patch.object(sync,'get_buyer_orders_by_order_ids',return_value=[]),patch.object(sync,'create_import_batch',return_value='batch'),patch.object(sync,'upsert_purchase',side_effect=RuntimeError('do-not-log-provider-payload')),contextlib.redirect_stdout(io.StringIO()) as output:
            with self.assertRaises(RuntimeError):sync.main()
        self.assertIn('"stage": "persist_order"',output.getvalue())
        self.assertIn('fixture-order',output.getvalue());self.assertIn('fixture-line-1',output.getvalue())
        self.assertNotIn('do-not-log-provider-payload',output.getvalue())
        self.assertNotIn('sync complete',output.getvalue())


if __name__=='__main__':unittest.main()
