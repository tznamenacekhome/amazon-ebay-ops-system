"""Exercise the proposed bounded recovery in disposable PostgreSQL, never live."""
import json
import os
import subprocess
import time
import unittest
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCKER = ["docker", "-H", "npipe:////./pipe/dockerDesktopLinuxEngine"]


@unittest.skipUnless(__name__ == "__main__" or os.environ.get("MBOP_POSTGRES_TESTS") == "1", "Run explicitly with Docker")
class RecoveryTests(unittest.TestCase):
    @classmethod
    def sql(cls, text, ok=True):
        result = subprocess.run(DOCKER + ["exec", "-i", cls.container, "psql", "-U", "postgres", "-At", "-v", "ON_ERROR_STOP=1"], input=text, text=True, capture_output=True)
        if ok and result.returncode:
            raise AssertionError(result.stderr)
        if not ok and not result.returncode:
            raise AssertionError("Expected guarded rejection")
        return result.stdout.strip()

    @classmethod
    def setUpClass(cls):
        cls.container = "mbop-age-recovery-test-" + uuid.uuid4().hex[:10]
        subprocess.run(DOCKER + ["run", "--rm", "-d", "--name", cls.container, "-e", "POSTGRES_PASSWORD=isolated-local-test", "postgres:17"], check=True, capture_output=True)
        cls.addClassCleanup(lambda: subprocess.run(DOCKER + ["stop", cls.container], capture_output=True, check=True))
        for _ in range(60):
            if not subprocess.run(DOCKER + ["exec", cls.container, "psql", "-U", "postgres", "-Atc", "select 1"], capture_output=True).returncode:
                time.sleep(1)
                break
            time.sleep(.5)
        cls.sql("""create table public.amazon_inventory_planning_snapshots (
          amazon_inventory_planning_snapshot_id uuid primary key, amazon_report_run_id uuid,
          marketplace_id text, snapshot_date date, seller_sku text, inv_age_365_plus_days integer,
          inv_age_0_to_90_days integer default 0, inv_age_91_to_180_days integer default 0,
          inv_age_181_to_270_days integer default 0, inv_age_271_to_365_days integer default 0,
          raw_planning_json jsonb, captured_at timestamptz default '2026-12-26T04:34Z',
          available_quantity integer, estimated_storage_cost_next_month numeric default 12.34);""")
        cls.fixture = json.loads((ROOT / "tests/fixtures/amazon_planning_age_2026_12_25.json").read_text())
        cls.draft = (ROOT / "sql/2026-12-26_reconcile_saved_inventory_planning_age.sql").read_text()

    def setUp(self):
        self.sql("truncate public.amazon_inventory_planning_snapshots;")
        self.script = self.draft
        for row in self.fixture:
            # The public regression fixture is an age-only projection, not the
            # full saved raw row. Bind its PostgreSQL JSON hash for local tests.
            raw = json.dumps(row["raw_age_json"]).replace("'", "''")
            digest = self.sql(f"select md5('{raw}'::jsonb::text)")
            self.script = self.script.replace(row["raw_md5"], digest)
            self.sql(f"""insert into public.amazon_inventory_planning_snapshots
              (amazon_inventory_planning_snapshot_id,amazon_report_run_id,marketplace_id,snapshot_date,seller_sku,inv_age_365_plus_days,raw_planning_json,available_quantity)
              values ('{row['amazon_inventory_planning_snapshot_id']}','{row['amazon_report_run_id']}',
              '{row['marketplace_id']}','{row['snapshot_date']}','{row['seller_sku']}',0,'{raw}',{row['raw_age_json']['available']});""")
        self.sql("""insert into public.amazon_inventory_planning_snapshots
          (amazon_inventory_planning_snapshot_id,amazon_report_run_id,marketplace_id,snapshot_date,seller_sku,inv_age_365_plus_days,raw_planning_json,available_quantity)
          select md5('filler-'||i)::uuid,'dfa3bb43-3560-47b4-8d7b-c3a853a78e71','ATVPDKIKX0DER','2026-12-25','filler-'||i,0,
          case when i<=956 then '{}'::jsonb else '{"inv-age-366-to-455-days":"0","inv-age-456-plus-days":"0"}'::jsonb end,0
          from generate_series(1,1200) i;""")
        self.before = self.sql("select jsonb_agg(to_jsonb(s) order by seller_sku) from public.amazon_inventory_planning_snapshots s")

    def test_rehearsal_rolls_back(self):
        self.sql(self.script)
        self.assertEqual(self.before, self.sql("select jsonb_agg(to_jsonb(s) order by seller_sku) from public.amazon_inventory_planning_snapshots s"))

    def test_apply_changes_only_age_total_and_retry_rejects(self):
        self.sql(self.script.replace("\nrollback;", "\ncommit;"))
        self.assertEqual(self.sql("select count(*)||'/'||sum(inv_age_365_plus_days)||'/'||count(*) filter(where inv_age_365_plus_days is null) from public.amazon_inventory_planning_snapshots"), "1210/55/956")
        before = [{key: value for key, value in row.items() if not key.startswith('inv_age_')} for row in json.loads(self.before)]
        after = json.loads(self.sql("select jsonb_agg(to_jsonb(s)-array['inv_age_365_plus_days','inv_age_0_to_90_days','inv_age_91_to_180_days','inv_age_181_to_270_days','inv_age_271_to_365_days'] order by seller_sku) from public.amazon_inventory_planning_snapshots s"))
        self.assertEqual(before, after)
        self.sql(self.script, ok=False)

    def test_missing_row_aborts_all(self):
        self.sql(f"delete from public.amazon_inventory_planning_snapshots where seller_sku='{self.fixture[0]['seller_sku']}'")
        self.sql(self.script, ok=False)
        self.assertEqual(self.sql("select sum(inv_age_365_plus_days) from public.amazon_inventory_planning_snapshots"), "0")

    def test_stale_raw_aborts_all(self):
        self.sql(f"update public.amazon_inventory_planning_snapshots set raw_planning_json=raw_planning_json||'{{\"changed\":true}}'::jsonb where seller_sku='{self.fixture[0]['seller_sku']}'")
        self.sql(self.script, ok=False)
        self.assertEqual(self.sql("select sum(inv_age_365_plus_days) from public.amazon_inventory_planning_snapshots"), "0")

    def test_unknown_row_change_rolls_back_positive_recovery_too(self):
        self.sql("update public.amazon_inventory_planning_snapshots set inv_age_0_to_90_days=1 where seller_sku='filler-1'")
        self.sql(self.script, ok=False)
        self.assertEqual(self.sql("select sum(inv_age_365_plus_days) from public.amazon_inventory_planning_snapshots"), "0")


if __name__ == "__main__":
    unittest.main()
