"""Synthetic acceptance for zero incremental recovery cost and retained basis."""
import subprocess,time,uuid
from pathlib import Path
from test_mf_listing_batches import DOCKER

def test_documented_recovery_zero():
 name='mbop-recovery-zero-'+uuid.uuid4().hex[:8]
 def q(s,ok=True):
  p=subprocess.run(DOCKER+['exec','-i',name,'psql','-U','postgres','-At','-v','ON_ERROR_STOP=1'],input=s,text=True,capture_output=True)
  assert bool(p.returncode)==(not ok),p.stderr
  return p.stdout.strip()
 subprocess.run(DOCKER+['run','--rm','-d','--name',name,'-e','POSTGRES_PASSWORD=isolated-local-test','postgres:17'],check=True,capture_output=True)
 try:
  for _ in range(60):
   try:q('select 1');time.sleep(2);q('select 1');break
   except AssertionError:time.sleep(.25)
  q("create role anon;create role authenticated;create role service_role;create table amazon_sales_order_items(amazon_order_id text,amazon_order_item_id text,seller_sku text,asin text,quantity_shipped int,item_price_currency text);create table amazon_sales_orders(amazon_order_id text,marketplace_id text,fulfillment_channel text,is_replacement_order boolean,order_status text,purchase_date timestamptz);create table amazon_sales_profitability(amazon_order_id text,amazon_order_item_id text,seller_sku text,asin text,quantity int,cogs numeric,cogs_source text,data_status text,sale_price numeric,amazon_fees_excluding_fulfillment numeric,fulfillment_cost numeric,net_profit numeric,roi numeric,constraint amazon_sales_profitability_cogs_source_check check(cogs_source in ('mbop_fifo','inventorylab_legacy','manual','missing','documented_user_purchase_cost','user_comparable_estimate')));insert into amazon_sales_orders values('original','ATVPDKIKX0DER','AFN',false,'Shipped','2025-01-01'),('resale','ATVPDKIKX0DER','AFN',false,'Shipped','2026-01-01');insert into amazon_sales_order_items values('original','oi','sku','asin',1,'USD'),('resale','ri','sku','asin',1,'USD');insert into amazon_sales_profitability values('original','oi','sku','asin',1,20,'inventorylab_legacy','refunded',50,5,3,null,null),('resale','ri','sku','asin',1,null,'missing','missing_cogs',40,4,3,null,null);")
  q(Path('supabase/migrations/20261228220400_mbop_documented_recovery_zero.sql').read_text())
  ins="insert into amazon_documented_recovery_zero_costs(amazon_order_id,amazon_order_item_id,seller_sku,asin,quantity,currency,original_order_id,original_order_item_id,original_retained_cogs,evidence) values('resale','ri','sku','asin',1,'USD','original','oi',20,'{}') on conflict do nothing;"
  q("begin;update amazon_sales_profitability set cogs=10 where amazon_order_id='resale';"+ins+'rollback;',False)
  q(ins);q("update amazon_sales_profitability set cogs=null where amazon_order_id='resale';");assert q("select cogs::text||':'||cogs_source||':'||net_profit::text from amazon_sales_profitability where amazon_order_id='resale'")=='0:documented_return_recovery_zero:33.00'
  q(ins);q("update amazon_sales_profitability set cogs=null where amazon_order_id='resale';");assert q('select count(*) from amazon_documented_recovery_zero_costs')=='1'
  q("update amazon_sales_profitability set cogs=99 where amazon_order_id='resale'",False)
  q("insert into amazon_sales_profitability values('resale','ri','sku','asin',1,99,'manual','complete',40,4,3,null,null)",False)
  q("update amazon_sales_profitability set cogs=0 where amazon_order_id='original'",False);q("delete from amazon_sales_profitability where amazon_order_id='original'",False)
  q('update amazon_documented_recovery_zero_costs set quantity=1',False);q('delete from amazon_documented_recovery_zero_costs',False)
  q("begin;update amazon_sales_order_items set quantity_shipped=2 where amazon_order_id='resale';update amazon_sales_profitability set cogs=null where amazon_order_id='resale';rollback;",False)
  assert q("select cogs::text from amazon_sales_profitability where amazon_order_id='original'")=='20'
 finally:subprocess.run(DOCKER+['rm','-f',name],capture_output=True)
