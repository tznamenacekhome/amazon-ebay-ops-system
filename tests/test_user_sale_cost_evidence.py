"""Disposable PostgreSQL acceptance tests; synthetic identities only."""
import subprocess,time,uuid
from pathlib import Path
from test_mf_listing_batches import DOCKER

def test_user_sale_cost_evidence():
 name='mbop-user-cost-'+uuid.uuid4().hex[:8]
 def q(s,ok=True):
  p=subprocess.run(DOCKER+['exec','-i',name,'psql','-U','postgres','-At','-v','ON_ERROR_STOP=1'],input=s,text=True,capture_output=True)
  assert bool(p.returncode)==(not ok),p.stderr
  return p.stdout.strip()
 subprocess.run(DOCKER+['run','--rm','-d','--name',name,'-e','POSTGRES_PASSWORD=isolated-local-test','postgres:17'],check=True,capture_output=True)
 try:
  for _ in range(60):
   try:q('select 1');break
   except AssertionError:time.sleep(.25)
  q('create role anon;create role authenticated;create role service_role; create table amazon_sales_order_items(amazon_order_id text,amazon_order_item_id text,seller_sku text,asin text,quantity_shipped int);create table amazon_sales_orders(amazon_order_id text,is_replacement_order boolean,fulfillment_channel text,marketplace_id text,order_status text,sales_channel text,raw_order_json jsonb,source text,order_total_currency text);create table amazon_sales_profitability(amazon_order_id text,amazon_order_item_id text,seller_sku text,asin text,quantity int,cogs numeric,cogs_source text,data_status text,sale_price numeric,amazon_fees_excluding_fulfillment numeric,fulfillment_cost numeric,net_profit numeric,roi numeric);')
  q("alter table amazon_sales_profitability add constraint amazon_sales_profitability_cogs_source_check check(cogs_source in ('mbop_fifo','inventorylab_legacy','manual','missing'));")
  q(Path('supabase/migrations/20261228220000_mbop_user_sale_cost_evidence.sql').read_text())
  q(Path('supabase/migrations/20261228220100_mbop_user_sale_cost_legacy_us_scope.sql').read_text())
  q(Path('supabase/migrations/20261228220200_mbop_user_sale_cost_source_labels.sql').read_text())
  for n in range(9):
   cost='5.34' if n<4 else '9.71' if n<8 else '7.53';kind='documented_user_purchase_cost' if n<8 else 'user_comparable_estimate'
   q(f"insert into amazon_sales_orders values('o{n}',false,'MFN','ATVPDKIKX0DER','Shipped','Amazon.com','{{}}','amazon_spapi_orders','USD');insert into amazon_sales_order_items values('o{n}','i{n}','s','a',1);insert into amazon_user_sale_cost_evidence values('o{n}','i{n}','s','a',1,{cost},{cost},'{kind}','USD','synthetic authorization','{{}}');insert into amazon_sales_profitability values('o{n}','i{n}','s','a',1,null,'missing','missing_cogs',null,null,null,null,null);")
  assert q('select sum(cogs) from amazon_sales_profitability')=='67.73'
  q('update amazon_sales_profitability set cogs=null;');assert q('select sum(cogs) from amazon_sales_profitability')=='67.73'
  q("update amazon_sales_profitability set data_status='refunded' where amazon_order_id='o0';");assert q("select data_status||':'||(net_profit is null)::text from amazon_sales_profitability where amazon_order_id='o0'")=='refunded:true'
  q("begin;update amazon_sales_orders set marketplace_id=null,sales_channel='Amazon.com',raw_order_json='{\"sales-channel\":\"Amazon.com\"}',source='amazon_spapi_report_GET_FLAT_FILE_ALL_ORDERS_DATA_BY_ORDER_DATE_GENERAL',order_total_currency=null;update amazon_sales_profitability set cogs=null;rollback;")
  for column,value in [('order_total_currency',"'BRL'"),('marketplace_id',"'other'"),('order_status',"'Pending'"),('is_replacement_order','true')]:
   q(f'begin;update amazon_sales_orders set {column}={value};update amazon_sales_profitability set cogs=null;rollback;',False)
  q("begin;update amazon_sales_order_items set quantity_shipped=2;update amazon_sales_profitability set cogs=null;rollback;",False)
  q("alter table amazon_sales_profitability disable trigger mbop_user_sale_cost;update amazon_sales_profitability set cogs=99,cogs_source='manual' where amazon_order_id='o2';alter table amazon_sales_profitability enable trigger mbop_user_sale_cost;update amazon_sales_profitability set cogs=null,sale_price=123,amazon_fees_excluding_fulfillment=2,fulfillment_cost=3 where amazon_order_id='o2';")
  assert q("select cogs::text||':'||net_profit::text from amazon_sales_profitability where amazon_order_id='o2'")=='99:19.00'
  q("delete from amazon_sales_profitability where amazon_order_id='o3';insert into amazon_sales_profitability values('o3','i3','s','a',1,44,'mbop_fifo','complete',100,2,3,null,null);")
  assert q("select cogs::text||':'||net_profit::text from amazon_sales_profitability where amazon_order_id='o3'")=='44:51.00'
 finally:subprocess.run(DOCKER+['rm','-f',name],capture_output=True)
