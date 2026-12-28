"""Synthetic PostgreSQL safety tests for proven historical proxy-cost recovery."""
import unittest,uuid
from unittest.mock import patch
from test_reported_lot_source_matches_postgres import LotSourceMatches
from test_reported_sale_lot_links_postgres import ReportedLotLinks
from test_mf_listing_batches import ROOT,lit,js
import sys
sys.path.insert(0,str(ROOT))
class ProvenProxyRecovery(unittest.TestCase):
 sql=classmethod(LotSourceMatches.sql.__func__)
 @classmethod
 def setUpClass(cls):
  LotSourceMatches.setUpClass.__func__(cls)
  cls.sql("alter table purchase_items add column current_status text default 'received';alter table purchases add column raw_import_json jsonb;alter table amazon_sales_orders add column order_total_currency text default 'USD';alter table amazon_sales_cogs_consumption add column cost_source text default 'inventorylab_legacy';alter table amazon_sales_profitability add column seller_sku text,add column asin text,add column quantity integer,add column cogs_source text,add column sale_price numeric,add column amazon_fees_excluding_fulfillment numeric,add column fulfillment_cost numeric,add column net_profit numeric,add column roi numeric,add column data_status text;create table inventorylab_inventory_valuation_snapshots(inventorylab_inventory_valuation_snapshot_id uuid primary key,source_file text,seller_sku text,cost_per_unit numeric);create table amazon_inventorylab_sale_costs(amazon_order_id text,amazon_order_item_id text,line_cost numeric);")
  cls.sql((ROOT/'supabase/migrations/20261228160000_mbop_proven_legacy_proxy_cost_recovery.sql').read_text())
 def setUp(self):
  self.sql('truncate amazon_proxy_cost_reconciliations,inventorylab_inventory_valuation_snapshots,amazon_inventorylab_sale_costs;');ReportedLotLinks.setUp(self);self.val=str(uuid.uuid4())
  raw={'QTY':'1','ASIN':'ASIN','Cost':'$12.34','Total':'$12.34','Supplier':'eBay','Order Number':'SOURCE-ORDER','Purchased Date':'1/1/2025'}
  self.sql(f"update purchases set order_date='2025-01-01',supplier_order_id='SOURCE-ORDER',raw_import_json={js(raw)};update amazon_reported_acquisition_lots set purchase_date='2025-01-01',listed_date='2025-01-02',raw_source=raw_source||'{{\"Date Purchased\":\"01/01/2025\",\"Origin\":\"Listed on 01/02/2025\"}}'::jsonb;update amazon_acquisition_reported_demands set sale_day='2025-01-10',raw_source=raw_source||'{{\"order_placed\":\"1/10/2025 2:00:00 AM\"}}'::jsonb,source_refs={js([{'report_sha256':'b'*64,'source_row':2}])};update amazon_sales_orders set purchase_date='2025-01-10Z';insert into inventorylab_inventory_valuation_snapshots values({lit(self.val)},'docs/Inventory Valuation 5-26-26 0_0.csv','SKU',20);update amazon_sales_cogs_consumption set source_reference_type='inventorylab_legacy_valuation',source_reference_id={lit(self.val)},unit_cogs=20,total_cogs=20;update amazon_sales_profitability set seller_sku='SKU',asin='ASIN',quantity=1,cogs=20,cogs_source='inventorylab_legacy',sale_price=100,amazon_fees_excluding_fulfillment=10,fulfillment_cost=5,net_profit=65,roi=2.6,data_status='complete';")
  self.records=[dict(order_id='ORDER',item_id='ITEM',source_item_id=self.item,report_sha256=self.sha,source_row=2,demand_set_sha256=self.dsha,signature_sha256=self.sig,expected_old_cost='20')]
 def call(self,apply=True,ok=True):return self.sql('select mbop_reconcile_pre_snapshot_proxy_costs('+js(self.records)+','+str(apply).lower()+');',ok)
 def reject(self,mutation):self.sql('begin;'+mutation+';select mbop_reconcile_pre_snapshot_proxy_costs('+js(self.records)+',true);',False)
 def test_preview_apply_replay_and_immutable_before_state(self):
  self.call(False);self.assertEqual(self.sql('select cogs from amazon_sales_profitability'),'20');self.assertEqual(self.sql('select count(*) from amazon_proxy_cost_reconciliations'),'0');self.call();self.call();self.assertEqual(self.sql('select cogs from amazon_sales_profitability'),'12.34');self.assertEqual(self.sql('select net_profit from amazon_sales_profitability'),'72.66');self.assertEqual(self.sql("select before_profitability->>'cogs' from amazon_proxy_cost_reconciliations"),'20');self.assertEqual(self.sql('select quantity_consumed from amazon_sales_cogs_consumption'),'1');self.assertEqual(self.sql('select source_reference_id from amazon_sales_cogs_consumption'),self.item)
 def test_manual_source_and_owned_units_never_overwritten(self):
  self.reject("update amazon_sales_profitability set cogs_source='manual'");self.reject("update purchase_items set manual_unit_cost_override=true");self.reject(f"insert into amazon_inventory_cogs_layers values(true,1,'purchase_item',{lit(self.item)},null)")
 def test_original_money_and_future_snapshot_scope_fail_closed(self):
  self.reject("update purchases set raw_import_json=jsonb_set(raw_import_json,'{Total}','\"12.35\"')");self.reject("update inventorylab_inventory_valuation_snapshots set source_file='other.csv'");self.reject("update amazon_sales_orders set purchase_date='2026-06-01Z'")
 def test_refunded_sale_preserves_missing_net_profit_and_quantity(self):
  self.sql("update amazon_sales_profitability set data_status='refunded',net_profit=null,roi=null");self.call();self.assertEqual(self.sql("select data_status||':'||(net_profit is null)::text||':'||(roi is null)::text from amazon_sales_profitability"),'refunded:true:true');self.assertEqual(self.sql('select quantity_consumed from amazon_sales_cogs_consumption'),'1')
 def test_competing_actual_source_claim_prevents_double_consumption(self):
  self.reject(f"insert into amazon_sales_cogs_consumption values(gen_random_uuid(),'OTHER','OTHERITEM','purchase_item',{lit(self.item)},'SKU','ASIN',1,12.34,12.34,'mbop_fifo')")
 def test_matching_cost_is_not_enough_when_FIFO_selects_older_lot(self):
  raw={'MSKU':'SKU','ASIN':'ASIN','Supplier':'eBay','Date Purchased':'01/01/2025','Origin':'Listed on 01/02/2025','Cost/Unit':'9','Initial Quantity':'1','Remaining':'0'}
  other={'order_id':'LATER','seller_sku':'SKU','asin':'ASIN','quantity':1,'line_cost':'9','supplier_norm':'ebay','order_placed':'1/12/2025 2:00:00 AM'}
  self.sql(f"update purchases set order_date='2025-01-03',raw_import_json=jsonb_set(raw_import_json,'{{Purchased Date}}',to_jsonb('1/3/2025'::text));update amazon_reported_acquisition_lots set purchase_date='2025-01-03',listed_date='2025-01-04',raw_source=raw_source||jsonb_build_object('Date Purchased','01/03/2025','Origin','Listed on 01/04/2025');update amazon_acquisition_lot_reports set source_row_count=2;insert into amazon_reported_acquisition_lots values({lit(self.sha)},3,'SKU','ASIN','ebay','2025-01-01','2025-01-02',null,1,0,9,{js(raw)});insert into amazon_sales_orders(amazon_order_id,purchase_date,order_status,fulfillment_channel,marketplace_id,is_replacement_order) values('LATER','2025-01-12Z','Shipped','AFN','ATVPDKIKX0DER',false);insert into amazon_sales_order_items(amazon_order_id,amazon_order_item_id,seller_sku,asin,quantity_shipped) values('LATER','LATERITEM','SKU','ASIN',1);update amazon_acquisition_demand_sets set signature_count=2;insert into amazon_acquisition_reported_demands values({lit(self.dsha)},{lit('e'*64)},'LATER','SKU','ASIN',1,9,'ebay','2025-01-12',1,{js(other)},{js([{'report_sha256':'b'*64,'source_row':3}])});")
  self.call(ok=False);self.assertEqual(self.sql('select cogs from amazon_sales_profitability'),'20');self.assertEqual(self.sql('select count(*) from amazon_proxy_cost_reconciliations'),'0')
 def test_unresolved_exported_demand_is_not_ignored(self):
  other={'order_id':'UNRESOLVED','seller_sku':'SKU','asin':'ASIN','quantity':1,'line_cost':'12.34','supplier_norm':'ebay','order_placed':'1/12/2025 2:00:00 AM'}
  self.sql(f"update amazon_acquisition_demand_sets set signature_count=2;insert into amazon_acquisition_reported_demands values({lit(self.dsha)},{lit('e'*64)},'UNRESOLVED','SKU','ASIN',1,12.34,'ebay','2025-01-12',1,{js(other)},{js([{'report_sha256':'b'*64,'source_row':3}])});")
  self.call(ok=False);self.assertEqual(self.sql('select cogs from amazon_sales_profitability'),'20')
 def test_operational_profitability_entry_preserves_actual_source_after_replay(self):
  self.call();self.sql('update amazon_sales_cogs_consumption set consumption_id=gen_random_uuid()');self.call()
  import json
  from integrations import amazon_sales_profitability as mod
  c=json.loads(self.sql('select to_jsonb(c) from amazon_sales_cogs_consumption c'));item=dict(amazon_order_id='ORDER',amazon_order_item_id='ITEM',seller_sku='SKU',asin='ASIN',quantity_ordered=1,quantity_shipped=1,item_price_amount=100)
  from contextlib import ExitStack
  with ExitStack() as st:
   for name,value in [('fetch_order_items',[item]),('fetch_financial_events',[]),('fetch_veeqo_label_cost',None),('fetch_fulfillment_cost_override',None),('fulfillment_cost_for_order',(5,'fixture')),('fetch_existing_mbop_fifo_consumption',[c]),('split_fee_totals',dict(fba_fulfillment_fee=5,amazon_fees_excluding_fulfillment=10,fees_present=True)),('data_status_for_row','complete')]:st.enter_context(patch.object(mod,name,return_value=value))
   st.enter_context(patch.object(mod,'lookup_cogs',side_effect=AssertionError('Legacy proxy must not replace proven source')));rows,consumption=mod.build_order_profitability(None,dict(amazon_order_id='ORDER',fulfillment_channel='AFN',order_status='Shipped'))
  self.assertEqual(rows[0]['cogs'],12.34);self.assertEqual(consumption[0]['source_reference_id'],self.item);self.assertEqual(consumption[0]['quantity_consumed'],1)
if __name__=='__main__':unittest.main()
