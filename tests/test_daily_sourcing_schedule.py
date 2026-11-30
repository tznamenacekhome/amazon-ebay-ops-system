import datetime as dt
import sys
import unittest
from unittest.mock import patch,MagicMock
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "integrations"))

import run_daily_sourcing_discovery as discovery
import run_all_syncs


class DailySourcingScheduleTests(unittest.TestCase):
    def database(self, status='completed', stop='cycle_completed'):
        db=MagicMock();db.table.return_value.select.return_value.eq.return_value.single.return_value.execute.return_value.data={'status':status,'stop_reason':stop}
        return db

    def test_discovery_runs_on_both_weekend_days(self):
        for day in (10, 11):
            with self.subTest(day=day):
                with patch("sys.argv", ["discovery"]), \
                     patch("time.time", return_value=dt.datetime(2026, 10, day, 19, tzinfo=dt.UTC).timestamp()), \
                     patch.object(discovery.subprocess, "run") as run, \
                     patch.object(discovery, 'get_supabase_client',return_value=self.database()), \
                     patch.object(discovery, 'pending_import_reserve',return_value=0), \
                     patch.object(discovery, "fetch_browse_quota", return_value={}), \
                     patch.object(discovery, "browse_call_budget", return_value=0):
                    self.assertEqual(discovery.main(), 0)
                    run.assert_called_once()
                    self.assertIn("integrations/run_daily_catalog_sourcing.py", run.call_args.args[0])

    def test_capacity_partial_does_not_retry_protected_raw_quota(self):
        for reason in ('ebay_rate_limited','quota_reserve_reached','unresolved_listing_work'):
            db=self.database('partial',reason)
            with patch('sys.argv',['discovery']),patch.object(discovery,'get_supabase_client',return_value=db),\
                 patch.object(discovery.subprocess,'run') as child,patch.object(discovery,'fetch_browse_quota') as quota:
                self.assertEqual(discovery.main(),0)
            child.assert_called_once();quota.assert_not_called()
            command=child.call_args.args[0]
            db.table.return_value.select.return_value.eq.assert_called_once_with('sourcing_run_id',command[-1])
            self.assertEqual(command[-2],'--run-id')

    def test_missing_or_failed_receipt_does_not_look_successful(self):
        for receipt in (None,{'status':'failed','stop_reason':'catalog_parent_failed'},{'status':'running'}):
            db=self.database();db.table.return_value.select.return_value.eq.return_value.single.return_value.execute.return_value.data=receipt
            with patch('sys.argv',['discovery']),patch.object(discovery,'get_supabase_client',return_value=db),patch.object(discovery.subprocess,'run'):
                with self.assertRaisesRegex(RuntimeError,'terminal receipt'):discovery.main()

    def test_review_exceptions_do_not_block_normal_next_pass_when_capacity_remains(self):
        db=self.database('partial','cycle_completed')
        with patch('sys.argv',['discovery']),patch.object(discovery,'get_supabase_client',return_value=db),\
             patch.object(discovery.subprocess,'run') as child,patch.object(discovery,'fetch_browse_quota'),\
             patch.object(discovery,'browse_call_budget',side_effect=[100,0]),patch.object(discovery,'pending_import_reserve',return_value=0):
            self.assertEqual(discovery.main(),0)
        self.assertEqual(child.call_count,2)
        self.assertNotEqual(child.call_args_list[0].args[0][-1],child.call_args_list[1].args[0][-1])

    def test_production_group_does_not_skip_weekends(self):
        job = next(job for job in run_all_syncs.JOBS if job.name == "Daily catalog sourcing")
        self.assertIn("sourcing-catalog", job.groups)
        self.assertNotIn("--skip-weekends", job.command())


if __name__ == "__main__":
    unittest.main()
