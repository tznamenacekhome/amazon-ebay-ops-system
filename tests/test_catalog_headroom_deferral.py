"""No provider calls or live database: exercise actual catalog parent and selector."""
import contextlib
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'integrations'))
import run_daily_catalog_sourcing as catalog


class HeadroomDeferralTests(unittest.TestCase):
    def test_only_exact_attempted_unfinished_headroom_items_are_deferred(self):
        items = [{'cycle_item_id': str(i)} for i in range(5)]
        summary = {'attempted_seed_ids': ['a', 'b', 'c', 'd'], 'diagnostics': [
            {'cycle_item_id': '0', 'reason': 'enrichment_headroom'},
            {'cycle_item_id': '1', 'reason': 'enrichment_headroom'},
            {'cycle_item_id': '2', 'reason': 'temporary_throttle'},
            {'cycle_item_id': '4', 'reason': 'enrichment_headroom'}]}
        self.assertEqual(catalog.headroom_deferred_items(items, list('abcde'), summary, {'b'}), {'0'})

    def test_selector_visits_later_saved_work_without_mutating_deadlines(self):
        db = MagicMock(); q = db.table.return_value
        for method in ('select', 'eq', 'or_', 'order', 'range'):
            getattr(q, method).return_value = q
        rows = [{'cycle_item_id': str(i)} for i in range(100)]
        q.execute.side_effect = [SimpleNamespace(data=rows), SimpleNamespace(data=[{'cycle_item_id': 'saved'}])]
        with patch.object(catalog, 'now_iso', return_value='2026-12-30T13:00:00Z'):
            result = catalog.fetch_pending_cycle_items(db, 'cycle', 1, deferred_item_ids={str(i) for i in range(100)})
        self.assertEqual(result, [{'cycle_item_id': 'saved'}])
        self.assertEqual([c.args for c in q.range.call_args_list], [(0, 99), (100, 199)])
        self.assertIn('next_retry_at.lte.2026-12-30T13:00:00Z', q.or_.call_args.args[0])
        q.update.assert_not_called()

    def test_actual_parent_finishes_capacity_pause_after_other_work(self):
        db = MagicMock(); db.rpc.return_value.execute.return_value.data = True
        items = [{'cycle_item_id': 'blocked', 'asin': 'B000000001', 'queue_position': 1},
                 {'cycle_item_id': 'saved', 'asin': 'B000000002', 'queue_position': 2}]
        summaries = [dict(offset=0, completed_seed_ids=[], attempted_seed_ids=['a'], api_call_count=0,
                         diagnostics=[{'cycle_item_id': 'blocked', 'reason': 'enrichment_headroom',
                                       'retry_at': '2099-01-01T00:00:00Z'}]),
                     dict(offset=0, completed_seed_ids=['b'], attempted_seed_ids=['b'], api_call_count=1, diagnostics=[])]
        seen = []
        def pending(*args, deferred_item_ids):
            seen.append(set(deferred_item_ids))
            return [items[0]] if len(seen) == 1 else [items[1]] if len(seen) == 2 else []
        args = SimpleNamespace(run_id='run', queue_limit=100, browse_quota_reserve=0,
                               seed_chunk_size=1, max_results_per_asin=200, single_chunk=False)
        defaults = {'wait_for_database': None, 'fetch_fresh_restricted_asins': set(),
                    'dismiss_open_opportunities_for_restricted_asins': 0,
                    'get_or_create_active_cycle': {'coverage_cycle_id': 'cycle'},
                    'recover_abandoned_searches': 0, 'mark_restricted_cycle_items': 0,
                    'refresh_active_cycle_queue': 0, 'create_daily_run': None,
                    'create_batch': {'batch_id': 'batch'}, 'run_python': None,
                    'score_chunk': None, 'update_cycle_items_after_chunk': None,
                    'refresh_cycle_metrics': {'remaining_count': 1}, 'select_unbatched_open_opportunities': [],
                    'write_batch_items': None, 'summarize_funnel': {}, 'count_rows': 2,
                    'complete_batch': None, 'finish_daily_run': None, 'mark_items_status': None}
        with contextlib.ExitStack() as stack:
            for name, value in defaults.items():
                stack.enter_context(patch.object(catalog, name, return_value=value))
            stack.enter_context(patch.object(catalog, 'fetch_pending_cycle_items', side_effect=pending))
            stack.enter_context(patch.object(catalog, 'insert_seed_rows', side_effect=[['a'], ['b']]))
            stack.enter_context(patch.object(catalog, 'fetch_ebay_search_summary', side_effect=summaries))
            stack.enter_context(patch('sourcing_catalog_recovery.retire_cycle_history_waits', return_value=0))
            stack.enter_context(patch('sourcing_catalog_recovery.acknowledge_scored', return_value=set()))
            stack.enter_context(patch('builtins.print'))
            self.assertEqual(catalog.execute_catalog(args, db, object(), None, {}, 100), 0)
            finish = catalog.finish_daily_run.call_args
        self.assertEqual(seen, [set(), {'blocked'}, {'blocked'}])
        self.assertEqual(finish.args[4], 'enrichment_headroom')
        # Future provider deadline remains untouched, not shortened by the parent.
        updates = [c.args[0] for c in db.table.return_value.update.call_args_list]
        self.assertTrue(all('next_retry_at' not in u for u in updates))


if __name__ == '__main__':
    unittest.main()
