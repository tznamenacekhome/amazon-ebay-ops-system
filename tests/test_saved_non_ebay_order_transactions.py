"""Full saved-order corrections against disposable PostgreSQL; no remote access."""
import copy
import json
import os
import subprocess
import unittest
import uuid

os.environ['MBOP_POSTGRES_TESTS'] = '1'
from test_purchase_intake_transactions import ReceiptTransactions, ROOT, DOCKER, js, lit


class SavedOrderTransactions(ReceiptTransactions):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.sql('''alter table purchase_items add column manual_title_override boolean,
          add column received_date date,add column verified_date timestamptz,add column marketplace text,
          add column current_location_id uuid;
        create table fba_shipment_items(item_id uuid,quantity integer,included boolean);
        create table amazon_listing_allocations(source_item_id uuid,quantity integer);
        create table amazon_merchant_inventory_lots(source_item_id uuid,listed_item_id uuid,quantity integer);
        create table inbound_shipment_items(item_id uuid,quantity_received_from_package integer,quantity_expected_in_package integer default 0);
        create table amazon_sales_cogs_consumption(source_reference_type text,source_reference_id text,quantity_consumed integer);
        create table amazon_inventory_cogs_layers(source_reference_type text,source_reference_id uuid,quantity_assigned integer,active boolean);
        ''')
        cls.sql((ROOT / 'supabase/migrations/20261218024223_mbop_saved_order_full_edit.sql').read_text(encoding='utf-8-sig'))

    def setUp(self):
        self.sql('truncate purchase_order_edit_events,fba_shipment_items,amazon_listing_allocations,amazon_merchant_inventory_lots,inbound_shipment_items,amazon_sales_cogs_consumption,amazon_inventory_cogs_layers;')
        super().setUp()

    def existing(self, quantity=4, amount=72, **charges):
        self.data.update(items=[self.item('Wreckfest supplier', quantity, amount)], order_total=amount)
        self.data.update(charges)
        self.order_id = json.loads(self.save())['purchase_id']
        return self.load()

    def load(self):
        self.loaded = json.loads(self.sql(f'select mbop_get_non_ebay_order({lit(self.order_id)})'))
        self.edits = copy.deepcopy(self.loaded['data'])
        return self.edits

    def edit_sql(self, request=None):
        return f'select mbop_save_non_ebay_order({lit(self.order_id)},{js(self.edits)},{lit(self.loaded["version"])},{lit(request or str(uuid.uuid4()))})'

    def edit_save(self, ok=True, request=None): return self.sql(self.edit_sql(request), ok=ok)

    def edit_preview(self):
        return json.loads(self.sql(f'select mbop_preview_non_ebay_order({lit(self.order_id)},{js(self.edits)},{lit(self.loaded["version"])})'))

    def test_all_header_and_item_fields_after_receiving(self):
        self.existing()
        self.sql("update purchase_items set current_status='received',received_date='2026-12-15',marketplace='Amazon'")
        self.load(); item_id = self.edits['items'][0]['item_id']
        self.edits.update(supplier='New source',order_id='NEW-1',order_date='2026-12-12',notes='Corrected',shipping=2,tax=1,other_charges=3,discount=2,order_total=84)
        self.edits['items'][0].update(title='Corrected title',supplier_sku='ABC',system='PS 4',condition='used',asin='B07D57FB1C',amazon_title='Wreckfest',sell_price=49.99,line_total=80,exclude_from_purchase_reporting=True)
        result=json.loads(self.edit_save())
        self.assertTrue(result['warnings'])
        self.assertEqual(self.sql('select supplier,supplier_order_id,order_date,notes,total_order_cost,shipping_cost,tax_amount from purchases'),'New source|NEW-1|2026-12-12|Corrected|84.00|2.00|1.00')
        self.assertEqual(self.sql('select item_id,title,supplier_sku,system,condition,asin,amazon_title,target_price,quantity,unit_cost,current_status,received_date,marketplace,exclude_from_purchase_reporting from purchase_items'),f'{item_id}|Corrected title|ABC|PS 4|used|B07D57FB1C|Wreckfest|49.99|4|21.00|received|2026-12-15|Amazon|t')
        self.assertEqual(self.sql("select raw_import_json#>>'{reviewed_receipt,supplier}' from purchases"),'Eastern Leaf')
        self.assertEqual(self.sql('select reviewed_data->>\'supplier\' from purchase_intake_drafts'),'Eastern Leaf')
        self.assertEqual(self.sql('select count(*) from purchase_order_edit_events'),'1')

    def test_metadata_only_preserves_uneven_unit_costs_and_links(self):
        self.existing(order_total=77.22,tax=5.22)
        self.sql("update purchase_items set current_status='listed'")
        self.sql('insert into amazon_listing_allocations select item_id,quantity from purchase_items')
        self.load(); before=self.sql('select item_id,quantity,unit_cost,current_status from purchase_items order by item_id')
        self.edits.update(order_date='2026-12-12',notes='Date only')
        self.assertFalse(self.edit_preview()['financial_changed'])
        self.edit_save()
        self.assertEqual(before,self.sql('select item_id,quantity,unit_cost,current_status from purchase_items order by item_id'))
        self.assertEqual(self.sql('select sum(quantity*unit_cost) from purchase_items'),'77.22')

    def test_increased_processed_quantity_creates_ordered_units(self):
        self.existing(); self.sql("update purchase_items set current_status='received',received_date='2026-12-15',verified_date=now(),marketplace='Amazon'")
        self.load(); old_id=self.edits['items'][0]['item_id']
        self.edits['items'][0].update(quantity=6,line_total=108);self.edits['order_total']=108
        self.edit_save()
        self.assertEqual(self.sql(f'select quantity,current_status,received_date from purchase_items where item_id={lit(old_id)}'),'4|received|2026-12-15')
        self.assertEqual(self.sql(f'select quantity,current_status,received_date is null and verified_date is null and marketplace is null from purchase_items where item_id<>{lit(old_id)}'),'2|ordered|t')
        self.assertEqual(self.sql('select sum(quantity*unit_cost) from purchase_items'),'108.00')

    def test_add_remove_preserves_history_and_exact_cents(self):
        self.existing();old_id=self.edits['items'][0]['item_id']
        self.edits['items']=[self.item('Replacement',3,10)];self.edits['order_total']=10
        self.edit_save()
        self.assertEqual(self.sql(f'select current_status,exclude_from_purchase_reporting,raw_import_json->>\'manual_order_removed\' from purchase_items where item_id={lit(old_id)}'),'cancelled|t|true')
        self.assertEqual(self.sql("select sum(quantity),sum(quantity*unit_cost) from purchase_items where current_status='ordered'"),'3|10.00')
        self.load();self.assertEqual(len(self.edits['items']),2)
        self.assertTrue(all(i['title']=='Replacement' for i in self.edits['items']))

    def test_late_failure_rolls_back_every_header_item_and_audit_change(self):
        self.existing()
        self.sql('insert into amazon_listing_allocations select item_id,quantity from purchase_items')
        self.load();self.edits.update(supplier='Should rollback',order_total=10)
        self.edits['items']=[self.item('Replacement',1,10)]
        self.edit_save(ok=False)
        self.assertEqual(self.sql('select supplier,total_order_cost from purchases'),'Eastern Leaf|72.00')
        self.assertEqual(self.sql('select title,quantity from purchase_items'),'Wreckfest supplier|4')
        self.assertEqual(self.sql('select count(*) from purchase_order_edit_events'),'0')

    def test_committed_quantity_and_cent_split_bounds(self):
        self.existing()
        self.sql('insert into inbound_shipment_items(item_id,quantity_received_from_package) select item_id,quantity from purchase_items')
        self.load();self.edits['items'][0].update(quantity=3,line_total=54);self.edits['order_total']=54
        self.edit_save(ok=False)
        self.load();self.edits['items'][0]['line_total']=72.01;self.edits['order_total']=72.01
        self.edit_save(ok=False)
        self.load();self.edits['items'][0]['line_total']=76;self.edits['order_total']=76
        self.edit_save()
        self.assertEqual(self.sql('select quantity,unit_cost from purchase_items'),'4|19.00')

    def test_cogs_types_and_consumed_plus_reserved_bound(self):
        self.existing()
        self.sql("insert into amazon_sales_cogs_consumption select 'purchase_item',item_id::text,2 from purchase_items; insert into amazon_inventory_cogs_layers select 'purchase_item',item_id,2,true from purchase_items")
        self.load();self.edits['items'][0].update(quantity=3,line_total=54);self.edits['order_total']=54
        self.edit_save(ok=False)
        self.assertEqual(self.sql('select mbop_order_committed_units(item_id) from purchase_items'),'4')

    def test_stale_workflow_foreign_ids_duplicate_ids_and_invoices(self):
        self.existing()
        self.sql("update purchase_items set current_status='received'");self.edit_save(ok=False)
        self.load();original=copy.deepcopy(self.edits)
        self.edits['items'][0]['item_id']=str(uuid.uuid4());self.edit_save(ok=False)
        self.edits=copy.deepcopy(original);self.edits['items']*=2;self.edit_save(ok=False)
        self.edits=original
        self.sql("insert into purchases(supplier,supplier_order_id) values('Other source','DUP')")
        self.edits.update(supplier='Other source',order_id='DUP');self.edit_save(ok=False)

    def test_retries_and_concurrent_saves_are_idempotent(self):
        self.existing();self.edits.update(notes='one correction');request=str(uuid.uuid4())
        query=self.edit_sql(request)
        jobs=[subprocess.Popen(DOCKER+['exec','-i',self.container,'psql','-U','postgres','-At','-v','ON_ERROR_STOP=1'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE) for _ in range(2)]
        for job in jobs:job.stdin.write(query.encode());job.stdin.close();job.stdin=None
        results=[]
        for job in jobs:
            out,err=job.communicate(timeout=30);self.assertEqual(job.returncode,0,err.decode());results.append(out)
        self.assertEqual(results[0],results[1]);self.assertEqual(self.sql('select count(*) from purchase_order_edit_events'),'1')
        self.edits['notes']='different';self.edit_save(ok=False,request=request)

    def test_unknown_cost_metadata_and_saved_total_only_allocations(self):
        self.existing();self.sql('update purchases set total_order_cost=null,shipping_cost=null,tax_amount=null; update purchase_items set unit_cost=null')
        self.load();self.edits['order_date']='2026-12-12'
        self.assertFalse(self.edit_preview()['financial_changed']);self.edit_save()
        self.assertEqual(self.sql('select unit_cost is null from purchase_items'),'t')
        self.load();self.edits.update(cost_basis='total_only',order_total=10)
        self.edit_save();self.load()
        self.assertEqual(len(self.edits['items']),1)
        self.edits['items'][0].update(quantity=3);self.edit_save();self.load()
        self.assertEqual(len(self.edits['items']),2)
        self.edits['notes']='Keep unknown breakdown';self.edit_save()
        self.assertEqual(self.sql('select sum(quantity*unit_cost) from purchase_items'),'10.00')
        self.assertEqual(self.sql('select shipping_cost is null and tax_amount is null from purchases'),'t')

    def test_rpc_permissions_ebay_and_invalid_fields(self):
        self.existing()
        for role in ['anon','authenticated']:
            self.sql(f'set role {role}; select mbop_get_non_ebay_order({lit(self.order_id)})',ok=False)
            self.sql(f'set role {role}; '+self.edit_sql(),ok=False)
        original=copy.deepcopy(self.edits)
        for field,value in [('order_date','2026-02-30'),('supplier','eBay'),('currency','CAD')]:
            self.edits=copy.deepcopy(original);self.edits[field]=value;self.edit_save(ok=False)
        self.edits=original
        self.sql("update purchases set supplier=' eBay '")
        self.sql(f'select mbop_get_non_ebay_order({lit(self.order_id)})',ok=False)

    def test_title_hydration_cannot_break_a_successful_retry(self):
        self.existing();request=str(uuid.uuid4());submitted=copy.deepcopy(self.edits)
        self.edits['items'][0]['amazon_title']='First lookup result'
        query=lambda: f'select mbop_save_non_ebay_order({lit(self.order_id)},{js(self.edits)},{lit(self.loaded["version"])},{lit(request)},{js(submitted)})'
        first=self.sql(query())
        self.edits['items'][0]['amazon_title']='Later catalog result'
        self.assertEqual(self.sql(query()),first)
        self.assertEqual(self.sql('select amazon_title from purchase_items'),'First lookup result')

    def test_blank_optional_charges_on_unknown_legacy_order_do_not_change_costs(self):
        self.existing();self.sql('update purchases set shipping_cost=null,tax_amount=null')
        self.load();self.edits.update(shipping='0',tax='0',other_charges='0',discount='0',notes='Header edit')
        self.assertFalse(self.edit_preview()['financial_changed']);self.edit_save()
        self.assertEqual(self.sql('select shipping_cost is null and tax_amount is null from purchases'),'t')
        self.assertEqual(self.sql('select quantity,unit_cost from purchase_items'),'4|18.00')

    def test_metadata_preserves_costs_even_when_reverse_shares_would_round_differently(self):
        self.existing(quantity=2,amount=.02,tax=.03,order_total=.05)
        self.load();before=self.sql('select item_id,quantity,unit_cost from purchase_items order by item_id')
        self.edits['items'][0]['supplier_sku']='Corrected SKU'
        self.assertFalse(self.edit_preview()['financial_changed']);self.edit_save()
        self.assertEqual(self.sql('select item_id,quantity,unit_cost from purchase_items order by item_id'),before)

    def test_older_order_added_units_are_visible_for_receiving(self):
        self.existing();self.sql('delete from purchase_intake_drafts; update purchases set raw_import_json=null')
        self.load();self.edits['items'][0].update(quantity=6,line_total=108);self.edits['order_total']=108
        self.edit_save()
        self.assertEqual(self.sql('select sum(quantity) from vw_purchase_intake_receiving'),'6')

    def test_different_concurrent_requests_reject_stale_second_save(self):
        self.existing();queries=[self.edit_sql() for _ in range(2)]
        jobs=[subprocess.Popen(DOCKER+['exec','-i',self.container,'psql','-U','postgres','-At','-v','ON_ERROR_STOP=1'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE) for _ in queries]
        for job,query in zip(jobs,queries):job.stdin.write(query.encode());job.stdin.close();job.stdin=None
        codes=[]
        for job in jobs:job.communicate(timeout=30);codes.append(job.returncode)
        self.assertEqual(sorted(codes),[0,3])
        self.assertEqual(self.sql('select count(*) from purchase_order_edit_events'),'1')

    def test_expected_package_units_and_published_lots_are_protected(self):
        self.existing()
        self.sql('insert into inbound_shipment_items(item_id,quantity_expected_in_package) select item_id,4 from purchase_items')
        self.load();self.edits['items'][0].update(quantity=3,line_total=54);self.edits['order_total']=54
        self.edit_save(ok=False)
        self.sql('truncate inbound_shipment_items; insert into amazon_merchant_inventory_lots select item_id,item_id,4 from purchase_items')
        self.edit_save(ok=False)
        self.assertEqual(self.sql('select quantity from amazon_merchant_inventory_lots'),'4')



if __name__ == '__main__':
    unittest.main(defaultTest='SavedOrderTransactions')
