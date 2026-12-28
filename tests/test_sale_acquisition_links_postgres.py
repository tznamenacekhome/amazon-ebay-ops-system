"""Disposable PostgreSQL regressions; synthetic identities and amounts only."""
import unittest,subprocess,time,uuid
from test_mf_listing_batches import DOCKER,ROOT,lit,js
class AcquisitionLinks(unittest.TestCase):
 @classmethod
 def sql(cls,q,ok=True):
  r=subprocess.run(DOCKER+['exec','-i',cls.container,'psql','-U','postgres','-At','-v','ON_ERROR_STOP=1'],input=q,text=True,capture_output=True)
  if ok and r.returncode:raise AssertionError(r.stderr)
  if not ok and not r.returncode:raise AssertionError('Expected guard rejection')
  return r.stdout.strip()
 @classmethod
 def setUpClass(cls):
  cls.container='mbop-acquisition-test-'+uuid.uuid4().hex[:8];subprocess.run(DOCKER+['run','--rm','-d','--name',cls.container,'-e','POSTGRES_PASSWORD=isolated-test','postgres:17'],check=True,capture_output=True);cls.addClassCleanup(lambda:subprocess.run(DOCKER+['stop',cls.container],check=True,capture_output=True))
  for _ in range(90):
   try:cls.sql('select 1');time.sleep(2);cls.sql('select 1');break
   except AssertionError:time.sleep(.5)
  cls.sql("""create role anon;create role authenticated;create role service_role;
  create table purchase_items(item_id uuid primary key,purchase_id uuid,asin text,quantity integer,unit_cost numeric,condition text,manual_split_child boolean,manual_unit_cost_override boolean,notes text);
  create table purchases(purchase_id uuid primary key,order_date date);
  create table amazon_mf_openings(id uuid primary key,account_id uuid,condition text,unit_cost numeric,added_quantity integer,confirmed_at timestamptz,notes text);
  create table amazon_mf_lots(id uuid primary key,account_id uuid,listing_lot_id uuid,opening_id uuid,seller_sku text,asin text,condition text,quantity integer,unit_cost numeric,acquired_at timestamptz,stock_start_at timestamptz);
  create table amazon_mf_accounts(id uuid,marketplace_id text,configured boolean);
  create table amazon_mf_order_items(id uuid,account_id uuid,amazon_order_id text,amazon_order_item_id text,seller_sku text,asin text,condition text,anomaly text,shipped integer);
  create table amazon_merchant_inventory_lots(id uuid,source_item_id uuid,quantity integer,asin text,condition text,unit_cost numeric,allocation_id uuid,listing_condition_evidence jsonb,listed_at timestamptz);
  create table amazon_sales_orders(amazon_order_id text,purchase_date timestamptz,order_status text,fulfillment_channel text,marketplace_id text,is_replacement_order boolean);
  create table amazon_sales_order_items(amazon_order_id text,amazon_order_item_id text,condition_id text,seller_sku text,asin text,quantity_shipped integer);
  create table amazon_sales_cogs_consumption(consumption_id uuid,amazon_order_id text,amazon_order_item_id text,source_reference_type text,source_reference_id text,seller_sku text,asin text,quantity_consumed integer,unit_cogs numeric,total_cogs numeric);
  create table amazon_sales_profitability(amazon_order_id text,amazon_order_item_id text,cogs numeric);
  create table amazon_mf_shipment_events(id uuid,order_item_id uuid);
  create table amazon_mf_shipment_allocations(event_id uuid,lot_id uuid,quantity integer);
  create table non_ebay_purchase_cogs_sources(non_ebay_purchase_cogs_source_id uuid,received_by_prep_center_quantity integer,quantity integer,damaged_quantity integer);
  create table amazon_inventory_cogs_layers(active boolean,quantity_assigned integer,source_reference_type text,source_reference_id uuid,raw_allocation_json jsonb);
  """)
  base=(ROOT/'supabase/migrations/20261108042001_mbop_mf_inventory_orders.sql').read_text();start=base.index('create function public.mbop_mf_condition(');cls.sql(base[start:base.index('$$;',start)+3]);cls.sql((ROOT/'supabase/migrations/20261228040000_mbop_sale_acquisition_links.sql').read_text())
 def setUp(self):
  self.sql('truncate amazon_acquisition_lineage_reviews,non_ebay_purchase_cogs_sources,amazon_sale_acquisition_links,amazon_sales_cogs_consumption,amazon_sales_order_items,amazon_sales_orders,amazon_sales_profitability,amazon_mf_shipment_allocations,amazon_mf_shipment_events,amazon_merchant_inventory_lots,amazon_mf_order_items,amazon_mf_accounts,amazon_mf_lots,amazon_mf_openings,purchase_items,purchases,amazon_inventory_cogs_layers cascade;')
  self.ids=[str(uuid.uuid4()) for _ in range(8)];p,item,account,lot,merchant,mi,event,c=self.ids;v=list(map(lit,self.ids))
  self.sql(f"""insert into purchases values({v[0]},'2026-01-01');insert into purchase_items values({v[1]},{v[0]},'ASIN',1,12.34,'unknown',false,false,null);
  insert into amazon_mf_accounts values({v[2]},'US',true);insert into amazon_mf_lots values({v[3]},{v[2]},{v[4]},null,'CURRENT-ALIAS','ASIN','new',1,12.34,'2026-01-01Z','2026-01-05Z');
  insert into amazon_merchant_inventory_lots values({v[4]},{v[1]},1,'ASIN','new',12.34,{v[4]},null,'2026-01-05Z');
  insert into amazon_sales_orders values('ORDER','2026-01-10Z','Shipped','MFN','US',false);insert into amazon_sales_order_items values('ORDER','ITEM','New','SOLD-SKU','ASIN',1);
  insert into amazon_mf_order_items values({v[5]},{v[2]},'ORDER','ITEM','SOLD-SKU','ASIN','new',null,1);insert into amazon_mf_shipment_events values({v[6]},{v[5]});insert into amazon_mf_shipment_allocations values({v[6]},{v[3]},1);
  insert into amazon_sales_cogs_consumption values({v[7]},'ORDER','ITEM','amazon_mf_lot',{v[3]},'SOLD-SKU','ASIN',1,12.34,12.34);insert into amazon_sales_profitability values('ORDER','ITEM',12.34);""")
 def call(self,apply=True,ok=True):return self.sql(f"select mbop_link_mf_acquisitions(array[{lit(self.ids[7])}::uuid],{'true' if apply else 'false'});",ok)
 def test_unknown_condition_alias_and_noop_preserve_facts(self):
  self.call(False);self.assertEqual(self.sql('select count(*) from amazon_sale_acquisition_links'),'0');self.call();self.call();self.assertEqual(self.sql("select quantity||':'||condition_status||':'||source_condition||':'||accounting_condition from amazon_sale_acquisition_links"),'1:purchase_condition_unknown:unknown:new');self.assertEqual(self.sql('select condition from purchase_items'),'unknown');self.assertEqual(self.sql('select count(*) from amazon_sale_acquisition_links'),'1');self.assertEqual(self.sql('select sum(total_cogs) from amazon_sales_cogs_consumption'),'12.34')
 def test_known_mismatch_and_source_supply_fail_closed(self):
  self.sql("update purchase_items set condition='used_good'");self.call(ok=False);self.sql("update purchase_items set condition='unknown',quantity=0");self.call(ok=False);self.assertEqual(self.sql('select count(*) from amazon_sale_acquisition_links'),'0')
 def test_immutable_event_chronology_replacement_and_cost_guards(self):
  for statement,undo in [("update amazon_mf_shipment_allocations set quantity=2","update amazon_mf_shipment_allocations set quantity=1"),("update amazon_mf_lots set stock_start_at='2026-02-01Z'","update amazon_mf_lots set stock_start_at='2026-01-05Z'"),("update amazon_sales_orders set is_replacement_order=true","update amazon_sales_orders set is_replacement_order=false"),("update amazon_sales_profitability set cogs=99","update amazon_sales_profitability set cogs=12.34")]:self.sql(statement);self.call(ok=False);self.sql(undo)
 def test_documented_zero_requires_manual_provenance(self):
  self.sql('update purchase_items set unit_cost=0;update amazon_mf_lots set unit_cost=0;update amazon_merchant_inventory_lots set unit_cost=0;update amazon_sales_cogs_consumption set unit_cogs=0,total_cogs=0;update amazon_sales_profitability set cogs=0;');self.call(ok=False);self.sql("update purchase_items set manual_unit_cost_override=true,notes='Operator confirmed free acquisition; invoice retained'");self.call();self.assertEqual(self.sql('select line_cost from amazon_sale_acquisition_links'),'0')
 def test_unknown_merchant_condition_requires_exact_recorded_listing_evidence(self):
  evidence={'source':'exact_export_and_complete_post_listing_mf_offer','account_id':self.ids[2],'marketplace_id':'US','seller_sku':'CURRENT-ALIAS','asin':'ASIN','condition':'new','observed_at':'2026-01-06T00:00:00Z','offers_success_at':'2026-01-06T00:00:00Z'}
  self.sql("update amazon_merchant_inventory_lots set condition='unknown'");self.call(ok=False)
  self.sql('update amazon_merchant_inventory_lots set listing_condition_evidence='+js(evidence));self.call();self.assertEqual(self.sql('select source_condition from amazon_sale_acquisition_links'),'unknown')
  self.sql('truncate amazon_sale_acquisition_links');evidence['seller_sku']='OTHER';self.sql('update amazon_merchant_inventory_lots set listing_condition_evidence='+js(evidence));self.call(ok=False)
 def test_source_supply_conflict_isolated_without_inventing_quantity(self):
  source=str(uuid.uuid4());self.sql(f"insert into non_ebay_purchase_cogs_sources values({lit(source)},1,1,0);insert into amazon_sales_cogs_consumption values(gen_random_uuid(),'OTHER','LINE','non_ebay_purchase_cogs_source',{lit(source)},'OTHER-SKU','ASIN',2,8.99,17.98)")
  call=f"select mbop_isolate_source_supply_conflicts(array[{lit(source)}::uuid],true)";self.sql(call);self.sql(call);self.assertEqual(self.sql('select count(*) from amazon_acquisition_lineage_reviews'),'1');self.assertEqual(self.sql('select quantity from non_ebay_purchase_cogs_sources'),'1');self.assertEqual(self.sql("select quantity_consumed from amazon_sales_cogs_consumption where source_reference_type='non_ebay_purchase_cogs_source'"),'2')
 def test_normal_consumption_regeneration_does_not_break_lineage(self):
  self.call();replacement=str(uuid.uuid4());self.sql(f"update amazon_sales_cogs_consumption set consumption_id={lit(replacement)}");self.ids[7]=replacement;self.call();self.assertEqual(self.sql('select current_consumption_still_matches::text from vw_amazon_sale_acquisition_links'),'true');self.assertEqual(self.sql('select count(*) from amazon_sale_acquisition_links'),'1')
 def test_opening_lot_is_not_invented_purchase(self):
  opening=str(uuid.uuid4());self.sql(f"insert into amazon_mf_openings values({lit(opening)},{lit(self.ids[2])},'new',12.34,1,'2026-01-02Z','Operator confirmed opening cost and count');update amazon_mf_lots set listing_lot_id=null,opening_id={lit(opening)}");self.call();self.assertEqual(self.sql("select condition_status||':'||(source_item_id is null)::text from amazon_sale_acquisition_links"),'documented_opening_condition:true')
if __name__=='__main__':unittest.main()
