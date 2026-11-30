"""Run explicitly: real buyer normalization/persistence against disposable PG."""
import os,subprocess,time,unittest,uuid,io,contextlib
import xml.etree.ElementTree as ET
from types import SimpleNamespace
from unittest.mock import patch
from buyer_postgres_fixture import Database,DOCKER,literal
from test_buyer_image_quota_recovery import sync,EbayQuotaPaused,TRADING_RESOURCE

@unittest.skipUnless(__name__=='__main__' or os.getenv('MBOP_POSTGRES_TESTS')=='1','Disposable PostgreSQL only')
class BuyerPersistence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.container='mbop-buyer-test-'+uuid.uuid4().hex[:10]
        subprocess.run(DOCKER+['run','--rm','-d','--name',cls.container,'-e','POSTGRES_PASSWORD=isolated-test','postgres:17'],check=True,capture_output=True,timeout=30)
        cls.addClassCleanup(lambda:subprocess.run(DOCKER+['stop',cls.container],check=True,capture_output=True,timeout=30))
        for _ in range(120):
            if subprocess.run(DOCKER+['exec',cls.container,'pg_isready','-h','127.0.0.1','-U','postgres'],capture_output=True).returncode==0:break
            time.sleep(.25)
        cls.db=Database(cls.container)
        cls.db.sql('''create table import_batches(import_batch_id uuid primary key default gen_random_uuid(),source_name text,notes text);
        create table purchases(purchase_id uuid primary key default gen_random_uuid(),supplier text,supplier_order_id text unique,order_date date,total_order_cost numeric,shipping_cost numeric,tax_amount numeric,order_status text,import_batch_id uuid references import_batches,raw_import_json jsonb);
        create table purchase_items(item_id uuid primary key default gen_random_uuid(),purchase_id uuid references purchases,supplier_sku text unique,title text,quantity integer check(quantity>0),unit_cost numeric,asin text,target_price numeric,system text,current_status text,condition text,tracking_number text,supplier_listing_url text,manual_title_override boolean,manual_unit_cost_override boolean,manual_split_child boolean,import_batch_id uuid references import_batches,raw_import_json jsonb,created_at timestamptz default now());
        create table inbound_shipments(inbound_shipment_id uuid primary key default gen_random_uuid(),purchase_id uuid references purchases,tracking_number text,carrier text,shipment_status text,normalized_status text,estimated_delivery_date timestamptz,delivered_date timestamptz,updated_at timestamptz,unique(purchase_id,tracking_number));
        create table inbound_shipment_items(inbound_shipment_item_id uuid primary key default gen_random_uuid(),inbound_shipment_id uuid references inbound_shipments,item_id uuid references purchase_items,quantity_expected_in_package integer,quantity_received_from_package integer,received_verified boolean,notes text,unique(inbound_shipment_id,item_id));
        create table receipt_history(id uuid primary key default gen_random_uuid(),item_id uuid references purchase_items,quantity integer);
        ''')
    def setUp(self):
        self.db.sql('truncate import_batches,purchases,purchase_items,inbound_shipments,inbound_shipment_items,receipt_history cascade;')
        self.db.fail_line=None;sync.ITEM_PICTURE_CACHE.clear();sync.IMAGE_ENRICHMENT_PAUSE=None;sync.IMAGE_DEFERRED_IDS.clear()
        self.patch=patch.object(sync,'supabase',self.db);self.patch.start();self.addCleanup(self.patch.stop)
    def order(self,oid,lines,tracking=''):
        tx=''.join(f'<Transaction><OrderLineItemID>{line}</OrderLineItemID><QuantityPurchased>{q}</QuantityPurchased><TransactionPrice currencyID="USD">10</TransactionPrice><Item><ItemID>{123456789010+i}</ItemID><Title>Fixture Game PS4</Title></Item></Transaction>' for i,(line,q) in enumerate(lines))
        shipment=f'<ShippingDetails><ShipmentTrackingDetails><ShipmentTrackingNumber>{tracking}</ShipmentTrackingNumber><ShippingCarrierUsed>USPS</ShippingCarrierUsed></ShipmentTrackingDetails></ShippingDetails>' if tracking else ''
        return ET.fromstring(f'<Order><OrderID>{oid}</OrderID><OrderStatus>Completed</OrderStatus><CreatedTime>2026-11-29T12:00:00Z</CreatedTime><Total>{sum(q*10 for _,q in lines)}</Total>{shipment}<TransactionArray>{tx}</TransactionArray></Order>')
    def run_sync(self,orders):
        args=SimpleNamespace(days_back=7,missing_tracking_lookback_days=90,missing_tracking_limit=250)
        with patch.object(sync,'parse_args',return_value=args),patch.object(sync,'get_access_token',return_value='fixture'),patch.object(sync,'get_buyer_orders',return_value=orders),patch.object(sync,'fetch_no_tracking_order_ids',return_value=[]),patch.object(sync,'get_buyer_orders_by_order_ids',return_value=[]),patch.object(sync,'listing_picture_urls',side_effect=EbayQuotaPaused('protected_operational_capacity','2099-01-01T08:00:00Z',TRADING_RESOURCE)) as image_lookup,contextlib.redirect_stdout(io.StringIO()) as output:
            sync.main()
        return image_lookup.call_count,output.getvalue()
    def test_new_multiple_lines_tracking_and_duplicate_free_replay(self):
        orders=[self.order('order-a',[('line-a',2),('line-b',1)],'9400108106244392775001'),self.order('order-b',[('line-c',1)])]
        count,output=self.run_sync(orders)
        self.assertEqual(count,1);self.assertIn('Inserted: 2',output)
        self.assertEqual(self.db.sql('select count(*) from purchases'),'2')
        self.assertEqual(self.db.sql('select count(*) from purchase_items'),'3')
        self.assertEqual(self.db.sql('select sum(quantity*unit_cost) from purchase_items'),'40.0')
        self.assertEqual(self.db.sql('select count(*) from inbound_shipment_items'),'2')
        self.run_sync(orders)
        self.assertEqual(self.db.sql('select count(*) from purchases'),'2');self.assertEqual(self.db.sql('select count(*) from purchase_items'),'3')
        self.assertEqual(self.db.sql('select count(*) from purchase_items where raw_import_json ? \'mbop_listing_image_lookup\''),'3')
    def test_refresh_preserves_manual_receiving_and_associations(self):
        order=self.order('existing',[('existing-line',2)])
        self.run_sync([order])
        self.db.sql("update purchase_items set title='Manual title',asin='B000000001',system='PS 4',unit_cost=7,manual_title_override=true,manual_unit_cost_override=true,current_status='received';insert into receipt_history(item_id,quantity) select item_id,2 from purchase_items;")
        identity=self.db.sql('select item_id from purchase_items')
        self.run_sync([self.order('existing',[('existing-line',2)],'9400108106244392775002')])
        self.assertEqual(self.db.sql('select item_id from purchase_items'),identity)
        self.assertEqual(self.db.sql("select title||':'||asin||':'||unit_cost||':'||current_status from purchase_items"),'Manual title:B000000001:7:received')
        self.assertEqual(self.db.sql('select count(*) from receipt_history'),'1')
        self.assertEqual(self.db.sql('select count(*) from inbound_shipment_items'),'1')
    def test_interrupted_partial_order_is_visible_and_recovers_without_duplicates(self):
        orders=[self.order('partial',[('first-line',1),('failed-line',1)]),self.order('later',[('later-line',1)])]
        self.db.fail_line='failed-line'
        with self.assertRaises(RuntimeError):self.run_sync(orders)
        self.assertEqual(self.db.sql('select count(*) from purchases'),'1');self.assertEqual(self.db.sql('select count(*) from purchase_items'),'1')
        self.db.fail_line=None;self.run_sync(orders);self.run_sync(orders)
        self.assertEqual(self.db.sql('select count(*) from purchases'),'2');self.assertEqual(self.db.sql('select count(*) from purchase_items'),'3')

if __name__=='__main__':unittest.main()
