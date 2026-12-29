"""Detached cost evidence stays separate from mixed-currency profitability."""
import subprocess,time,uuid
from pathlib import Path
from test_mf_listing_batches import DOCKER

def test_detached_currency_cost_evidence():
 name='mbop-currency-cost-'+uuid.uuid4().hex[:8]
 def q(s,ok=True):
  p=subprocess.run(DOCKER+['exec','-i',name,'psql','-U','postgres','-At','-v','ON_ERROR_STOP=1'],input=s,text=True,capture_output=True)
  assert bool(p.returncode)==(not ok),p.stderr
  return p.stdout.strip()
 subprocess.run(DOCKER+['run','--rm','-d','--name',name,'-e','POSTGRES_PASSWORD=isolated-local-test','postgres:17'],check=True,capture_output=True)
 try:
  for _ in range(60):
   try:q('select 1');break
   except AssertionError:time.sleep(.25)
  q("create role anon;create role authenticated;create role service_role;create table amazon_sales_order_items(amazon_order_id text,amazon_order_item_id text,seller_sku text,asin text,quantity_shipped int,item_price_currency text);create table amazon_sales_orders(amazon_order_id text,is_replacement_order boolean,order_status text,purchase_date timestamptz);create table non_ebay_purchase_cogs_sources(non_ebay_purchase_cogs_source_id uuid primary key,asin text,unit_cost numeric,supplier_order_number text,quantity integer,order_date date);create table amazon_sales_profitability(cogs numeric,net_profit numeric);insert into amazon_sales_profitability values(null,null);")
  q(Path('supabase/migrations/20261228220300_mbop_detached_currency_cost_evidence.sql').read_text())
  q("insert into amazon_sales_orders values('order',false,'Shipped','2025-01-01Z');insert into amazon_sales_order_items values('order','item','sku','asin',1,'BRL');insert into non_ebay_purchase_cogs_sources values('00000000-0000-0000-0000-000000000001','asin',12.34,'supplier-order',5,'2024-01-01');")
  insert="insert into amazon_sale_currency_cost_evidence(amazon_order_id,amazon_order_item_id,seller_sku,asin,quantity,unit_cost,line_cost,cost_currency,sale_currency,source_id,supplier_order_reference,authorization_reference,evidence) values('order','item','sku','asin',1,12.34,12.34,'USD','BRL','00000000-0000-0000-0000-000000000001','supplier-order','synthetic authorization','{}') on conflict do nothing;"
  q(insert);q(insert);assert q('select count(*) from amazon_sale_currency_cost_evidence')=='1'
  assert q('select (cogs is null and net_profit is null)::text from amazon_sales_profitability')=='true'
  assert q('select canonical_profit_currency_resolved::text from vw_amazon_sale_currency_cost_coverage')=='false'
  q('update amazon_sale_currency_cost_evidence set unit_cost=12.34',False);q('delete from amazon_sale_currency_cost_evidence',False)
  for change in ["update amazon_sales_order_items set item_price_currency='USD'","update amazon_sales_order_items set seller_sku='different'","update amazon_sales_order_items set quantity_shipped=2","update amazon_sales_orders set is_replacement_order=true","update non_ebay_purchase_cogs_sources set order_date='2026-01-01'","update non_ebay_purchase_cogs_sources set unit_cost=99"]:
   q('begin;'+change+';'+insert+'rollback;',False)
 finally:subprocess.run(DOCKER+['rm','-f',name],capture_output=True)
