"""Synthetic closed-pool acceptance alongside the single recovery proof."""
import ast,subprocess,time,uuid,json
from pathlib import Path
from test_mf_listing_batches import DOCKER,js

def test_closed_recovery_zero_pool():
 name='mbop-pool-'+uuid.uuid4().hex[:8]
 def q(s,ok=True):
  p=subprocess.run(DOCKER+['exec','-i',name,'psql','-U','postgres','-At','-v','ON_ERROR_STOP=1'],input=s,text=True,capture_output=True)
  assert bool(p.returncode)==(not ok),p.stderr
  return p.stdout.strip()
 subprocess.run(DOCKER+['run','--rm','-d','--name',name,'-e','POSTGRES_PASSWORD=isolated-local-test','postgres:17'],check=True,capture_output=True)
 try:
  for _ in range(60):
   try:q('select 1');time.sleep(2);q('select 1');break
   except AssertionError:time.sleep(.25)
  tree=ast.parse(Path('tests/test_documented_recovery_zero.py').read_text());q(next(n.value for n in ast.walk(tree) if isinstance(n,ast.Constant) and isinstance(n.value,str) and n.value.startswith('create role anon;')))
  q(Path('supabase/migrations/20261228220400_mbop_documented_recovery_zero.sql').read_text())
  q('create table fba_shipments(fba_shipment_id uuid primary key);create table fba_shipment_source_items(fba_shipment_source_item_id uuid primary key,fba_shipment_id uuid,seller_sku text,asin text,quantity int,received_quantity int,included boolean,raw_source_json jsonb);')
  q(Path('supabase/migrations/20261228220500_mbop_closed_recovery_zero_pools.sql').read_text())
  q("insert into amazon_recovery_zero_pool_sources values('pool','original','oi','single-lpn','00000000-0000-0000-0000-000000000002',20,88,20,'{}')",False)
  q("insert into amazon_documented_recovery_zero_costs values('resale','ri','sku','asin',1,'USD','original','oi',20,'{}');update amazon_sales_profitability set cogs=null where amazon_order_id='resale';")
  single=q("select sum(cogs) from amazon_sales_profitability")
  for n in [1,2]:
   status='complete' if n==1 else 'refunded'
   q(f"insert into amazon_sales_orders values('o{n}','ATVPDKIKX0DER','AFN',false,'Shipped','2024-01-01'),('r{n}','ATVPDKIKX0DER','AFN',false,'Shipped','2026-01-01');insert into amazon_sales_order_items values('o{n}','i','sku','asin',1,'USD'),('r{n}','i','sku','asin',1,'USD');insert into amazon_sales_profitability values('o{n}','i','sku','asin',1,{n*10},'inventorylab_legacy','{status}',40,4,3,null,null),('r{n}','i','sku','asin',1,null,'missing','missing_cogs',40,4,3,null,null);")
  h='00000000-0000-0000-0000-000000000001';q(f"insert into fba_shipments values('{h}');insert into amazon_recovery_zero_pools values('pool','sku','asin','USD',2,30,'{h}','{{}}');")
  for n in [1,2]:
   sid=f'00000000-0000-0000-0000-00000000000{n+1}';q(f"insert into fba_shipment_source_items values('{sid}','{h}','sku','asin',1,1,true,"+js(dict(lpn=f'lpn{n}',amazon_order_id=f'o{n}'))+");")
   q(f"insert into amazon_recovery_zero_pool_sources values('pool','o{n}','i','lpn{n}','{sid}',{n*10},{n},{n*10},'{{}}');")
  q("insert into amazon_recovery_zero_pool_sales values('pool','r1','i');")
  q("update amazon_sales_profitability set cogs=null where amazon_order_id='r1'",False)
  q("begin;update amazon_sales_profitability set cogs=99 where amazon_order_id='r2';insert into amazon_recovery_zero_pool_sales values('pool','r2','i');rollback;",False)
  q("insert into amazon_recovery_zero_pool_sales values('pool','r2','i');select mbop_assert_closed_recovery_pool('pool');update amazon_sales_profitability set cogs=null where amazon_order_id in ('r1','r2');")
  q("insert into amazon_recovery_zero_pool_sales values('pool','r1','i') on conflict do nothing;update amazon_sales_profitability set cogs=null where amazon_order_id in ('r1','r2');")
  assert q("select sum(cogs) from amazon_sales_profitability where amazon_order_id in ('r1','r2')")=='0'
  assert q("select string_agg(data_status,',' order by amazon_order_id) from amazon_sales_profitability where amazon_order_id in ('o1','o2')")=='complete,refunded'
  for s in ["update amazon_sales_profitability set cogs=99 where amazon_order_id='r1'","update amazon_sales_profitability set cogs=0 where amazon_order_id='o1'","delete from amazon_sales_profitability where amazon_order_id='o2'","delete from amazon_recovery_zero_pool_sales","update amazon_recovery_zero_pool_sources set retained_cogs=10"]:q(s,False)
  q("begin;update fba_shipment_source_items set received_quantity=0;update amazon_sales_profitability set cogs=null where amazon_order_id='r1';rollback;",False)
  q("insert into amazon_recovery_zero_pool_sources values('pool','original','oi','single-lpn','00000000-0000-0000-0000-000000000002',20,88,20,'{}')",False)
  q("insert into amazon_documented_recovery_zero_costs values('r1','i','sku','asin',1,'USD','o2','i',20,'{}')",False)
  assert q("select sum(cogs) from amazon_sales_profitability where amazon_order_id in ('original','resale')")==single
 finally:subprocess.run(DOCKER+['rm','-f',name],capture_output=True)
