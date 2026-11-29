import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "integrations"))
from ebay_api_limits import EbayBrowseQuota
from run_daily_catalog_sourcing import daily_run_failed, refresh_budget_from_live_quota
from score_sourcing_opportunities import scoring_run_update, fetch_candidates


class CatalogCompletionTests(unittest.TestCase):
    def test_bucket_counts_include_second_page_and_inflight(self):
        import run_daily_catalog_sourcing as catalog
        db=MagicMock();q=db.table.return_value
        for method in ('select','eq','order','range'):getattr(q,method).return_value=q
        q.execute.side_effect=[SimpleNamespace(data=[{'priority_bucket':'3_catalog_remaining','processing_status':'searched'} for _ in range(1000)]),
            SimpleNamespace(data=[{'priority_bucket':'3_catalog_remaining','processing_status':'searching'}])]
        counts=catalog.fetch_bucket_progress(db,'cycle')
        self.assertEqual(counts['3_catalog_remaining'],{'total':1001,'searched':1000,'remaining':1})
        q.order.assert_called_with('cycle_item_id')
    def test_parent_preserves_provider_counters_and_failure_context(self):
        from run_daily_catalog_sourcing import empty_ebay_search_summary,merge_ebay_search_summary
        summary=empty_ebay_search_summary()
        merge_ebay_search_summary(summary,{'trading_get_item_count':3,'trading_get_shipping_count':2,
            'offset':250,'max_api_calls':5000,'rate_limited':False,
            'failed_enrichment_count':1,'message':'Missing shipping','stop_reason':'ebay_transient_error',
            'diagnostics':[{'asin':'B000000001','ebay_item_id':'v1|123|0','retry_at':'2099-01-01T00:00:00Z'}]})
        self.assertEqual(summary['trading_get_item_count'],3)
        self.assertEqual(summary['trading_get_shipping_count'],2)
        self.assertEqual(summary['message'],'Missing shipping')
        self.assertEqual(summary['diagnostics'][0]['ebay_item_id'],'v1|123|0')
        self.assertNotIn('offset',summary)
        self.assertEqual(summary['chunks'][0]['offset'],250)
    def test_candidates_are_fetched_lazily_without_skipping_page_boundary(self):
        db = MagicMock()
        query = db.table.return_value
        for method in ("select", "eq", "order", "range"):
            getattr(query, method).return_value = query
        query.execute.side_effect = [SimpleNamespace(data=[{"candidate_id": i} for i in range(100)]),
                                     SimpleNamespace(data=[{"candidate_id": 100}])]
        rows = fetch_candidates(db, "run")
        query.execute.assert_not_called()
        self.assertEqual(next(rows), {"candidate_id": 0})
        self.assertEqual(query.execute.call_count, 1)
        self.assertEqual([r["candidate_id"] for r in rows], list(range(1, 101)))
        self.assertEqual([call.args for call in query.range.call_args_list], [(0, 99), (100, 199)])
        query.order.assert_called_with("candidate_id")

    def test_failed_search_is_not_successful_completion(self):
        for reason in ("ebay_rate_limited", "ebay_transient_error", "ebay_child_failed"):
            self.assertTrue(daily_run_failed(reason))
        for reason in ("quota_reserve_reached", "manual_chunk_limit", "cycle_completed"):
            self.assertFalse(daily_run_failed(reason))

    def test_live_quota_refresh_reports_no_budget_at_daily_limit(self):
        refreshes = []
        with patch(
            "run_daily_catalog_sourcing.fetch_browse_quota",
            return_value=EbayBrowseQuota(
                resource="buy.browse",
                limit=5000,
                count=5000,
                remaining=0,
                reset="2026-10-05T07:00:00Z",
                time_window_seconds=86400,
            ),
        ):
            budget, remaining = refresh_budget_from_live_quota(
                0,
                api_calls_used=5924,
                current_budget=5920,
                quota_refreshes=refreshes,
                reason="child_rate_limited",
            )

        self.assertEqual(budget, 5924)
        self.assertEqual(remaining, 0)
        self.assertEqual(refreshes[0]["reason"], "child_rate_limited")

    def test_zero_live_quota_discards_stale_parent_headroom(self):
        refreshes = []
        with patch(
            "run_daily_catalog_sourcing.fetch_browse_quota",
            return_value=EbayBrowseQuota(
                resource="buy.browse",
                limit=5000,
                count=5000,
                remaining=0,
                reset="2026-10-07T07:00:00Z",
                time_window_seconds=86400,
            ),
        ):
            budget, remaining = refresh_budget_from_live_quota(
                0,
                api_calls_used=5418,
                current_budget=5420,
                quota_refreshes=refreshes,
                reason="child_rate_limited",
            )

        self.assertEqual(budget, 5418)
        self.assertEqual(remaining, 0)

    def test_chunk_and_historical_rescore_preserve_owner_status_and_time(self):
        self.assertEqual(scoring_run_update(123, True), {"opportunity_count": 123})
        update = scoring_run_update(123, False)
        self.assertEqual(update["status"], "completed")
        self.assertIn("completed_at", update)
