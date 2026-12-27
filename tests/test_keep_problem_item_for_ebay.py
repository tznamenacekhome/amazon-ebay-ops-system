"""Exercise the real migration in isolated PostgreSQL; no production writes."""
import json
import os
import subprocess
import time
import unittest
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCKER = ['docker', '-H', 'npipe:////./pipe/dockerDesktopLinuxEngine']
MIGRATION = ROOT / 'supabase/migrations/20261221213944_mbop_keep_problem_item_for_ebay.sql'
ITEM = '00000000-0000-0000-0000-000000000001'
CASE = '00000000-0000-0000-0000-000000000002'
PURCHASE = '00000000-0000-0000-0000-000000000003'
CALL = f"select public.mbop_keep_problem_item_for_ebay('{CASE}', 'Keep this copy');"


@unittest.skipUnless(__name__ == '__main__' or os.environ.get('MBOP_POSTGRES_TESTS') == '1', 'Run explicitly with Docker')
class KeepForEbay(unittest.TestCase):
    @classmethod
    def sql(cls, query, ok=True):
        result = subprocess.run(DOCKER + ['exec', '-i', cls.container, 'psql', '-U', 'postgres', '-At', '-v', 'ON_ERROR_STOP=1'],
                                input=query, text=True, capture_output=True)
        if ok and result.returncode:
            raise AssertionError(result.stderr)
        if not ok and not result.returncode:
            raise AssertionError('Expected rejection')
        return result.stdout.strip()

    @classmethod
    def setUpClass(cls):
        cls.container = 'mbop-keep-ebay-test-' + uuid.uuid4().hex[:10]
        subprocess.run(DOCKER + ['run', '--rm', '-d', '--name', cls.container, '-e', 'POSTGRES_PASSWORD=isolated-local-test', 'postgres:17'], check=True, capture_output=True)
        cls.addClassCleanup(lambda: subprocess.run(DOCKER + ['stop', cls.container], check=True, capture_output=True))
        for _ in range(60):
            result = subprocess.run(DOCKER + ['exec', cls.container, 'psql', '-U', 'postgres', '-Atc', 'select 1'], capture_output=True)
            if not result.returncode:
                time.sleep(1)
                if not subprocess.run(DOCKER + ['exec', cls.container, 'psql', '-U', 'postgres', '-Atc', 'select 1'], capture_output=True).returncode:
                    break
            time.sleep(0.5)
        cls.sql('''create role anon; create role authenticated; create role service_role bypassrls;
          create table public.purchases(purchase_id uuid primary key);
          create table public.purchase_items(item_id uuid primary key, purchase_id uuid references public.purchases,
            current_status text, marketplace text, exclude_from_purchase_reporting boolean default false,
            quantity integer, unit_cost numeric, received_date timestamptz, verified_date timestamptz, asin text);
          create table public.inbound_shipment_items(item_id uuid references public.purchase_items,
            received_verified boolean, resolution_status text, resolved_at timestamptz,
            resolution_reason text, resolved_by text, quantity_received_from_package integer);''')
        foundation = (ROOT / 'sql/2026-06-02_add_order_problem_return_workflow.sql').read_text()
        cls.sql(foundation[foundation.index('create table if not exists public.order_problem_cases'):foundation.index('create unique index')])
        cls.sql(foundation[foundation.index('create table if not exists public.order_problem_events'):foundation.index('create index if not exists order_problem_events_case_event_at_idx')])
        cls.sql('''alter table public.order_problem_cases add column resolved_reason text,
          add column return_label_printed_at timestamptz, add column return_tracking_number text;
          grant all on all tables in schema public to service_role;''')
        cls.sql(MIGRATION.read_text())
        # Reproduce the deployed episode constraint. Omitting it in the original
        # test schema concealed the production failure of the otherwise atomic RPC.
        cls.sql("""alter table public.order_problem_cases add constraint
          order_problem_cases_resolved_reason_check check(resolved_reason is null or
          resolved_reason in ('tracking_resumed','delivered','received_ok',
          'replacement_received','refund_received','seller_cancelled_refunded',
          'operator_closed','superseded','no_refund','no_action'));""")
        cls.sql((ROOT / 'supabase/migrations/20261227043226_mbop_allow_kept_for_ebay_resale_resolution.sql').read_text())

    def setUp(self):
        self.sql(f'''truncate public.purchases, public.purchase_items, public.order_problem_cases,
          public.order_problem_events, public.inbound_shipment_items;
          insert into public.purchases values ('{PURCHASE}');
          insert into public.purchase_items values ('{ITEM}','{PURCHASE}','return_pending',null,false,1,28,
            '2026-12-20T12:00Z',null,'B0051TLC9I');
          insert into public.purchase_items(item_id,purchase_id,current_status,quantity,unit_cost)
            values ('00000000-0000-0000-0000-000000000004','{PURCHASE}','return_pending',2,19);
          insert into public.order_problem_cases(problem_case_id,purchase_item_id,purchase_id,
            problem_source,problem_type,workflow_state,notes,needs_response,next_action)
            values ('{CASE}','{ITEM}','{PURCHASE}','receiving_return_pending','not_as_listed','return_needed','Original note',true,'Return');
          insert into public.inbound_shipment_items values ('{ITEM}',false,'return_pending',now(),'return','operator',1);
          insert into public.inbound_shipment_items values ('{ITEM}',true,'received',now(),'received','operator',1);''')

    def state(self):
        return self.sql('''select jsonb_build_object(
          'items',(select jsonb_agg(i order by item_id) from public.purchase_items i),
          'cases',(select jsonb_agg(c order by problem_case_id) from public.order_problem_cases c),
          'links',(select jsonb_agg(s order by received_verified) from public.inbound_shipment_items s),
          'events',(select jsonb_agg(e order by event_at) from public.order_problem_events e));''')

    def test_routes_only_selected_item_preserves_cost_quantity_and_receiving_evidence(self):
        result = json.loads(self.sql('set role service_role; ' + CALL).splitlines()[-1])
        state = json.loads(self.state())
        item, sibling = state['items']
        self.assertEqual((item['current_status'], item['marketplace'], item['unit_cost'], item['quantity']), ('delivered', 'eBay', 28, 1))
        self.assertEqual(item['asin'], 'B0051TLC9I')
        self.assertIsNotNone(item['received_date'])
        self.assertIsNone(item['verified_date'])
        self.assertEqual((sibling['current_status'], sibling['marketplace']), ('return_pending', None))
        self.assertFalse(result['case']['is_open'])
        self.assertFalse(result['case']['needs_response'])
        self.assertEqual(result['case']['workflow_state'], 'closed_no_refund')
        self.assertEqual(result['case']['resolved_reason'], 'kept_for_ebay_resale')
        self.assertEqual(result['case']['notes'], 'Original note\nKeep this copy')
        self.assertEqual(result['event']['event_type'], 'close_no_refund')
        self.assertEqual(result['event']['raw_json']['action'], 'keep_for_ebay')
        self.assertEqual([(s['resolution_status'], s['received_verified'], s['quantity_received_from_package']) for s in state['links']], [('open', False, 1), ('received', True, 1)])

    def test_retry_after_receiving_or_listing_does_not_reset_inventory_or_duplicate_event(self):
        self.sql(CALL)
        for status in ['received', 'listed']:
            self.sql(f"update public.purchase_items set current_status='{status}' where item_id='{ITEM}';")
            before = self.state()
            self.sql(CALL)
            self.assertEqual(self.state(), before)

    def test_external_activity_and_invalid_dispositions_rejected_without_writes(self):
        for assignment in ["ebay_return_id='return'", "ebay_inquiry_id='inquiry'", "ebay_case_id='case'",
                           'ebay_return_opened_at=now()', 'return_shipped_at=now()', 'refund_received_at=now()',
                           'partial_refund_amount=0', "return_tracking_number='tracking'", 'label_available_at=now()',
                           'replacement_promised_at=now()', "problem_source='ebay_return_sync'",
                           "workflow_state='return_opened'", 'is_open=false']:
            with self.subTest(assignment=assignment):
                self.setUp()
                self.sql(f"update public.order_problem_cases set {assignment};")
                before = self.state()
                self.sql(CALL, ok=False)
                self.assertEqual(self.state(), before)
        for assignment in ["current_status='cancelled'", "current_status='received'", 'exclude_from_purchase_reporting=true']:
            self.setUp()
            self.sql(f"update public.purchase_items set {assignment} where item_id='{ITEM}';")
            before = self.state()
            self.sql(CALL, ok=False)
            self.assertEqual(self.state(), before)

    def test_scope_other_open_episode_and_long_notes_rejected(self):
        self.sql(f"insert into public.order_problem_cases(purchase_item_id,purchase_id,problem_source,problem_type,workflow_state) values ('{ITEM}','{PURCHASE}','manual','missing_items','candidate');")
        before = self.state()
        self.sql(CALL, ok=False)
        self.assertEqual(self.state(), before)
        self.setUp()
        self.sql(f"update public.order_problem_cases set purchase_id=null where problem_case_id='{CASE}';")
        self.sql(CALL, ok=False)
        self.setUp()
        self.sql(f"select public.mbop_keep_problem_item_for_ebay('{CASE}',repeat('x',4001));", ok=False)

    def test_event_failure_rolls_back_entire_action(self):
        self.sql("alter table public.order_problem_events add constraint reject_test_event check (event_type <> 'close_no_refund');")
        try:
            before = self.state()
            self.sql(CALL, ok=False)
            self.assertEqual(self.state(), before)
        finally:
            self.sql('alter table public.order_problem_events drop constraint reject_test_event;')

    def test_server_only(self):
        for role in ['anon', 'authenticated']:
            self.sql(f'set role {role}; ' + CALL, ok=False)

    def test_resolution_vocabulary_preserves_existing_reasons(self):
        self.sql("""do $$ declare reason text; begin
          foreach reason in array array['tracking_resumed','delivered','received_ok',
            'replacement_received','refund_received','seller_cancelled_refunded',
            'operator_closed','superseded','no_refund','no_action','kept_for_ebay_resale'] loop
            update public.order_problem_cases set resolved_reason=reason;
          end loop;
        end $$;""")
        self.sql("update public.order_problem_cases set resolved_reason='invalid_reason';", ok=False)


if __name__ == '__main__':
    unittest.main()
