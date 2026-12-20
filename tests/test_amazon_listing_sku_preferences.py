"""Explicit local PostgreSQL checks; no production connection or published port."""
import os
import subprocess
import time
import unittest
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCKER = ['docker', '-H', 'npipe:////./pipe/dockerDesktopLinuxEngine']
MIGRATION = ROOT / 'supabase/migrations/20261220184955_mbop_amazon_listing_sku_preferences.sql'
SELECTION = ROOT / 'sql/2026-12-20_select_fifa_20_fba_msku.sql'


@unittest.skipUnless(__name__ == '__main__' or os.environ.get('MBOP_POSTGRES_TESTS') == '1', 'Run explicitly with Docker')
class SkuPreferences(unittest.TestCase):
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
        cls.container = 'mbop-sku-preference-test-' + uuid.uuid4().hex[:10]
        subprocess.run(DOCKER + ['run', '--rm', '-d', '--name', cls.container, '-e', 'POSTGRES_PASSWORD=isolated-local-test', 'postgres:17'], check=True, capture_output=True)
        cls.addClassCleanup(lambda: subprocess.run(DOCKER + ['stop', cls.container], check=True, capture_output=True))
        for _ in range(60):
            result = subprocess.run(DOCKER + ['exec', cls.container, 'psql', '-U', 'postgres', '-Atc', 'select 1'], capture_output=True)
            if not result.returncode:
                time.sleep(2)
                if not subprocess.run(DOCKER + ['exec', cls.container, 'psql', '-U', 'postgres', '-Atc', 'select 1'], capture_output=True).returncode:
                    break
            time.sleep(0.5)
        cls.sql('''create role anon; create role authenticated; create role service_role bypassrls;
          create table public.amazon_skus(seller_sku text, marketplace_id text, asin text, fulfillment_method text,
            condition text, unique(seller_sku,marketplace_id));
          insert into public.amazon_skus values
            ('1071454126','ATVPDKIKX0DER','B07XFNRHZX','FBA','11'),
            ('1071453885','ATVPDKIKX0DER','B07XFNRHZX','FBA','11');''')
        cls.sql(MIGRATION.read_text())

    def setUp(self):
        self.sql("delete from public.amazon_listing_sku_preferences; update public.amazon_skus set fulfillment_method='FBA',condition='11';")

    def test_operator_selection_is_idempotent_and_preserves_both_listings(self):
        self.sql(SELECTION.read_text())
        before = self.sql('select seller_sku||condition||selected_at from public.amazon_listing_sku_preferences')
        self.sql(SELECTION.read_text())
        self.assertEqual(before, self.sql('select seller_sku||condition||selected_at from public.amazon_listing_sku_preferences'))
        self.assertEqual(self.sql('select count(*) from public.amazon_skus'), '2')
        self.assertTrue(before.startswith('1071454126new'))

    def test_stale_fulfillment_or_condition_rejects_selection(self):
        for field, value in [('fulfillment_method', 'MF'), ('condition', 'used_good')]:
            self.sql(f"update public.amazon_skus set {field}='{value}' where seller_sku='1071454126';")
            self.sql(SELECTION.read_text(), ok=False)
            self.assertEqual(self.sql('select count(*) from public.amazon_listing_sku_preferences'), '0')
            self.sql("update public.amazon_skus set fulfillment_method='FBA',condition='11';")

    def test_unique_scope_and_foreign_key(self):
        self.sql(SELECTION.read_text())
        self.sql("insert into public.amazon_listing_sku_preferences select marketplace_id,asin,fulfillment_method,condition,'1071453885',reason,now() from public.amazon_listing_sku_preferences;", ok=False)
        self.sql("update public.amazon_listing_sku_preferences set seller_sku='missing';", ok=False)
        self.sql("update public.amazon_listing_sku_preferences set marketplace_id='OTHER';", ok=False)
        for value in ['unknown', '11', 'new_new']:
            self.sql(f"update public.amazon_listing_sku_preferences set condition='{value}';", ok=False)

    def test_server_only_access(self):
        self.sql(SELECTION.read_text())
        self.assertEqual(self.sql("select relrowsecurity from pg_class where oid='public.amazon_listing_sku_preferences'::regclass"), 't')
        for role in ['anon', 'authenticated']:
            self.sql(f'set role {role}; select * from public.amazon_listing_sku_preferences;', ok=False)
        self.assertEqual(self.sql('set role service_role; select count(*) from public.amazon_listing_sku_preferences;').splitlines()[-1], '1')


if __name__ == '__main__':
    unittest.main()
