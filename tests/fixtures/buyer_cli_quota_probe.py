"""Execute the real buyer __main__; external I/O is isolated, no live orders."""
import os,sys,runpy,json,copy
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'integrations')]
for key,value in {'EBAY_CLIENT_ID':'fixture','EBAY_CLIENT_SECRET':'fixture','EBAY_REFRESH_TOKEN':'fixture','SUPABASE_URL':'https://example.supabase.co','SUPABASE_SERVICE_ROLE_KEY':'fixture'}.items():os.environ[key]=value
from ebay_browse_budget import EbayQuotaPaused,TRADING_RESOURCE
transaction=ET.parse(Path(__file__).with_name('buyer_optional_image_quota_pause.xml')).getroot()
orders=[]
for n in range(2):
 order=ET.Element('Order');ET.SubElement(order,'OrderID').text='fixture-order-'+str(n)
 ET.SubElement(order,'TransactionArray').append(copy.deepcopy(transaction));orders.append(order)
persisted=[];scope={}
def persist(order,*args):
 tx=scope['extract_transactions'](order)[0]
 raw=scope['transaction_with_listing_images'](tx,'fixture-token',None)
 persisted.append(raw['Transaction']['OrderLineItemID']);return 'inserted'
def trace(frame,event,arg):
 if event=='call' and frame.f_code.co_name=='main' and frame.f_code.co_filename.endswith('ebay_sync_buyer_purchases.py'):
  scope.update(frame.f_globals)
  frame.f_globals.update(get_access_token=lambda:'fixture',get_buyer_orders=lambda *a,**k:orders,
   fetch_no_tracking_order_ids=lambda **k:[],get_buyer_orders_by_order_ids=lambda *a:[],create_import_batch=lambda *a:'fixture-batch',upsert_purchase=persist)
  sys.settrace(None)
 return trace
sys.argv=[str(ROOT/'integrations/ebay_sync_buyer_purchases.py')]
with patch('ebay_listing_images.listing_picture_urls',side_effect=EbayQuotaPaused('protected_operational_capacity','2099-01-01T08:00:00Z',TRADING_RESOURCE)) as lookup,patch('requests.get',side_effect=AssertionError('Live network forbidden')),patch('requests.post',side_effect=AssertionError('Live network forbidden')):
 sys.settrace(trace)
 try:namespace=runpy.run_path(sys.argv[0],run_name='__main__')
 finally:sys.settrace(None)
 assert lookup.call_count==1 and len(persisted)==2
 assert namespace['IMAGE_ENRICHMENT_PAUSE']['reason']=='protected_operational_capacity'
print('BUYER_CLI_PROBE '+json.dumps({'orders_persisted':len(persisted),'optional_lookups':lookup.call_count}))
