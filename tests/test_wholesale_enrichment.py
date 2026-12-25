import sys
import unittest
import datetime as dt
from unittest.mock import MagicMock, patch
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "integrations"))

from amazon_spapi_client import AmazonSPAPIClient, AmazonSPAPIError  # noqa: E402
from wholesale_enrichment import (  # noqa: E402
    WholesaleEnrichmentService, effective_product_identity, explicit_non_na_region, process_work_batch,
)
from wholesale_repository import WholesaleRepository, alternate_oldest_newest, round_robin_queues
from wholesale_matching import identity_signature
from wholesale_evaluate_opportunities import evaluate_product  # noqa: E402


class FakeRepository:
    def __init__(self, cached=None, snapshots=None):
        self.cached = cached
        self.snapshots = snapshots or {}
        self.saved = []

    def fresh_search(self, *_args):
        return self.cached

    def save_search(self, row):
        self.saved.append(row)

    def catalog_snapshots(self, asins):
        return {asin: self.snapshots[asin] for asin in asins if asin in self.snapshots}

    def save_catalog_snapshot(self, row):
        self.snapshots[row["asin"]] = row


class FakeAmazon:
    def __init__(self):
        self.calls = []

    def search_catalog_items(self, **kwargs):
        self.calls.append(kwargs)
        return {"items": [{"asin": "B000000001"}, {"asin": "B000000002"}]}


class WholesaleEnrichmentTests(unittest.TestCase):
    def test_search_cache_reuse_avoids_amazon_call(self):
        repository = FakeRepository({"candidate_asins": ["B000000001"]})
        amazon = FakeAmazon()
        service = WholesaleEnrichmentService(repository, amazon, seller_id="seller", marketplace_id="US")
        rows = service._search({"supplier_product_id": "p1"}, "identifier", "012345678905", identifiers=["012345678905"], identifiers_type="UPC")
        self.assertEqual(rows, [{"asin": "B000000001"}])
        self.assertEqual(amazon.calls, [])

    def test_uncached_search_persists_result_set(self):
        repository = FakeRepository()
        amazon = FakeAmazon()
        service = WholesaleEnrichmentService(repository, amazon, seller_id="seller", marketplace_id="US")
        rows = service._search({"supplier_product_id": "p1"}, "title_platform", "Game PS 5", keywords=["Game", "PS", "5"])
        self.assertEqual(len(rows), 2)
        self.assertEqual(repository.saved[0]["search_status"], "success")
        self.assertEqual(repository.saved[0]["candidate_asins"], ["B000000001", "B000000002"])

    def test_search_context_is_persisted_for_human_evidence(self):
        repository = FakeRepository()
        service = WholesaleEnrichmentService(repository, FakeAmazon(), seller_id="seller", marketplace_id="US")
        service._search({"supplier_product_id": "p1"}, "title_platform", "Game PS 5",
                        query_context={"title_terms": "Game", "platform_term": "PS 5"}, keywords=["Game", "PS", "5"])
        self.assertEqual(repository.saved[0]["query_context"], {"title_terms": "Game", "platform_term": "PS 5"})

    def test_strategy_version_bypasses_legacy_empty_cache_fingerprint(self):
        repository = FakeRepository()
        amazon = FakeAmazon()
        service = WholesaleEnrichmentService(repository, amazon, seller_id="seller", marketplace_id="US")
        service._search({"supplier_product_id": "p1"}, "title_platform", "Atomic Heart PS4",
                        strategy_version="wholesale-title-v2", keywords=["Atomic", "Heart", "PS4"])
        self.assertEqual(len(amazon.calls), 1)
        self.assertEqual(repository.saved[0]["query_value"], "Atomic Heart PS4")

    def test_fallback_continues_when_results_are_different_installments(self):
        repository = FakeRepository(snapshots={"B000000001": {
            "normalized_platform": "Xbox Series X", "product_type": "VIDEO_GAME",
            "relevant_attributes_json": {"title": "Call of Duty Black Ops III - Xbox Series X"},
        }})
        service = WholesaleEnrichmentService(repository, FakeAmazon(), seller_id="seller", marketplace_id="US")
        plausible = service._has_plausible_title_result(
            {"raw_title": "XBOX Call of Duty Black Ops 7", "raw_system": "XBOX"},
            [{"asin": "B000000001"}],
        )
        self.assertFalse(plausible)

    def test_catalog_snapshot_hydration_batches_twenty_asins(self):
        class BatchAmazon:
            def __init__(self):
                self.searches = []
                self.exact = []

            def search_catalog_items(self, **kwargs):
                self.searches.append(kwargs)
                return {"items": [
                    {"asin": asin, "summaries": [{"marketplaceId": "US", "itemName": asin}]}
                    for asin in kwargs["identifiers"]
                ]}

            def get_catalog_item(self, asin, **_kwargs):
                self.exact.append(asin)
                return {"asin": asin}

        repository = FakeRepository()
        amazon = BatchAmazon()
        service = WholesaleEnrichmentService(repository, amazon, seller_id="seller", marketplace_id="US")
        asins = [f"B{index:09d}" for index in range(25)]
        snapshots = service._catalog_snapshots(asins)
        self.assertEqual([len(call["identifiers"]) for call in amazon.searches], [20, 5])
        self.assertEqual(amazon.exact, [])
        self.assertEqual(set(snapshots), set(asins))

    def test_enrich_source_always_invokes_both_discovery_branches(self):
        source = (Path(__file__).resolve().parents[1] / "integrations/wholesale_enrichment.py").read_text(encoding="utf-8")
        identifier_position = source.index('self._search(product, "identifier"')
        title_position = source.index("for variant in title_search_variants")
        merge_position = source.index("merge_candidates(identifier_items, title_platform_items, title_only_items)")
        self.assertLess(identifier_position, title_position)
        self.assertLess(title_position, merge_position)

    def test_explicit_rematch_bypasses_fresh_search_cache(self):
        repository = FakeRepository({"candidate_asins": ["B000000009"], "search_status": "success"})
        amazon = FakeAmazon()
        service = WholesaleEnrichmentService(repository, amazon, seller_id="seller", marketplace_id="US")
        rows = service._search({"supplier_product_id": "p1"}, "identifier", "012345678905",
                               force_refresh=True, identifiers=["012345678905"], identifiers_type="UPC")
        self.assertEqual([row["asin"] for row in rows], ["B000000001", "B000000002"])
        self.assertEqual(len(amazon.calls), 1)

    def test_latest_observation_drives_identity_but_price_is_ignored(self):
        row = effective_product_identity({"raw_title": "Old", "raw_system": "SW", "latest_observation": {
            "raw_title": "New", "raw_system": "PS5", "supplier_price": "99.00"
        }})
        self.assertEqual((row["raw_title"], row["raw_system"]), ("New", "PS5"))
        self.assertNotIn("supplier_price", row)

    def test_non_na_classification_requires_explicit_low_ambiguity_marker(self):
        self.assertEqual(explicit_non_na_region("Game EU Version"), "eu")
        self.assertEqual(explicit_non_na_region("Jeu French Language"), "fr")
        self.assertEqual(explicit_non_na_region("Assassin's Creed Mirage LATAM"), "latam")
        self.assertEqual(explicit_non_na_region("Batman Arkham Knight Asia"), "asia")
        self.assertIsNone(explicit_non_na_region("It Takes Two"))
        self.assertIsNone(explicit_non_na_region("Friday the 13th"))

    def test_catalog_identifier_and_keyword_requests_use_same_client_method(self):
        client = AmazonSPAPIClient.__new__(AmazonSPAPIClient)
        client.config = SimpleNamespace(marketplace_id="US")
        calls = []
        client.request = lambda method, path, params=None: calls.append((method, path, params)) or {}
        client.search_catalog_items(identifiers=["012345678905"], identifiers_type="UPC")
        client.search_catalog_items(keywords=["Game", "PS5"])
        self.assertEqual(calls[0][2]["identifiersType"], "UPC")
        self.assertEqual(calls[1][2]["keywords"], "Game PS5")
        self.assertTrue(all(call[1] == "/catalog/2022-04-01/items" for call in calls))

    def test_catalog_search_rejects_ambiguous_mode(self):
        client = AmazonSPAPIClient.__new__(AmazonSPAPIClient)
        client.config = SimpleNamespace(marketplace_id="US")
        with self.assertRaises(ValueError):
            client.search_catalog_items(identifiers=["012345678905"], identifiers_type="UPC", keywords=["Game"])

    def test_bounded_work_batch_is_resumable_after_item_failure(self):
        class WorkRepository:
            def __init__(self):
                self.updates = []
            def update_work(self, work_item_id, values):
                self.updates.append((work_item_id, values["work_status"]))
        class Service:
            def enrich_product(self, product_id, **_kwargs):
                if product_id == "bad":
                    raise RuntimeError("temporary provider error")
                return {"status": "matched"}
        repository = WorkRepository()
        counters = process_work_batch(repository, Service(), [
            {"work_item_id": "w1", "supplier_product_id": "bad", "attempt_count": 0},
            {"work_item_id": "w2", "supplier_product_id": "good", "attempt_count": 1},
        ])
        self.assertEqual(counters, {"processed": 2, "matched": 1, "review": 0, "errors": 1})
        self.assertIn(("w1", "retry"), repository.updates)
        self.assertIn(("w2", "completed"), repository.updates)

    def test_fair_work_selection_interleaves_old_and_new_runs(self):
        selected = round_robin_queues([
            [{"id": "old-1"}, {"id": "old-2"}, {"id": "old-3"}],
            [{"id": "new-1"}, {"id": "new-2"}],
        ], 4)
        self.assertEqual([row["id"] for row in selected], ["old-1", "new-1", "old-2", "new-2"])
        ordered = alternate_oldest_newest([{"id": index} for index in range(5)])
        self.assertEqual([row["id"] for row in ordered], [0, 4, 1, 3, 2])

class SelectedRoyalEligibilityTests(unittest.TestCase):
    def build(self, expiry, status="eligible", present=True):
        product={"raw_title":"Game","raw_system":"SW","present_in_latest_list":present,
                 "latest_observation":{"observation_id":"latest"}}
        candidate={"candidate_id":"c1","asin":"B000000001","compatibility_status":"compatible",
                   "eligibility_status":status,"eligibility_expires_at":expiry,
                   "compatibility_reason_codes":["identifier_and_platform_compatible"]}
        state={"match_status":"matched","selection_source":"manual","selected_candidate_id":"c1",
               "identity_signature":identity_signature(product)}
        repository=MagicMock()
        repository.get_product.return_value=product
        repository.active_product_classification.return_value=None
        repository.get_matching_detail.return_value={"match_state":state,"candidates":[candidate]}
        repository.fresh_eligibility.return_value={}
        def update(_p,_market,_candidate,_asin,evidence):
            candidate.update(eligibility_status=evidence["eligibility_status"],
                             eligibility_expires_at=evidence["expires_at"],
                             eligibility_checked_at=evidence["checked_at"])
        repository.update_selected_candidate_eligibility.side_effect=update
        amazon=MagicMock()
        amazon.get_listings_restrictions.return_value={"restrictions":[]}
        service=WholesaleEnrichmentService(repository,amazon,seller_id="seller",marketplace_id="US")
        return service,repository,amazon,candidate

    def test_expired_selected_refreshes_exact_candidate_and_replay_uses_fresh_evidence(self):
        service,repo,amazon,candidate=self.build("2026-01-01T00:00:00Z")
        result=service.enrich_product("p1",reuse_existing=True)
        self.assertEqual((result["status"],result["eligibility_refreshed"]),("matched",True))
        amazon.get_listings_restrictions.assert_called_once_with("B000000001",condition_type="new_new")
        amazon.search_catalog_items.assert_not_called()
        repo.update_selected_candidate_eligibility.assert_called_once()
        repo.ensure_opportunity.assert_called_with("p1","US","c1","latest")
        self.assertEqual(service.enrich_product("p1",reuse_existing=True)["eligibility_refreshed"],False)
        self.assertEqual(amazon.get_listings_restrictions.call_count,1)
        repo.replace_candidates.assert_not_called()

    def test_fresh_selected_uses_no_amazon_or_search_call(self):
        expiry=(dt.datetime.now(dt.UTC)+dt.timedelta(days=1)).isoformat()
        service,repo,amazon,_=self.build(expiry)
        result=service.enrich_product("p1",reuse_existing=True)
        self.assertEqual(result["status"],"matched")
        amazon.get_listings_restrictions.assert_not_called()
        amazon.search_catalog_items.assert_not_called()
        repo.update_selected_candidate_eligibility.assert_not_called()

    def test_expired_selected_reuses_fresh_seller_condition_cache(self):
        service,repo,amazon,_=self.build("2026-01-01T00:00:00Z")
        now=dt.datetime.now(dt.UTC)
        repo.fresh_eligibility.return_value={"B000000001":{"eligibility_status":"eligible",
            "checked_at":now.isoformat(),"expires_at":(now+dt.timedelta(days=7)).isoformat(),"reason_codes":[]}}
        self.assertEqual(service.enrich_product("p1",reuse_existing=True)["status"],"matched")
        repo.fresh_eligibility.assert_called_once_with("seller","US",["B000000001"])
        amazon.get_listings_restrictions.assert_not_called()
        repo.update_selected_candidate_eligibility.assert_called_once()

    def test_restricted_and_unknown_selected_never_become_buyable(self):
        for payload,expected,reported in (({"restrictions":[{"reasons":[{"reasonCode":"APPROVAL_REQUIRED"}]}]},"restricted","restricted_selected"),
                                          ({}, "unknown", "eligibility_pending")):
            service,repo,amazon,candidate=self.build("2026-01-01T00:00:00Z")
            amazon.get_listings_restrictions.return_value=payload
            self.assertEqual(service.enrich_product("p1",reuse_existing=True)["status"],reported)
            self.assertEqual(candidate["eligibility_status"],expected)
            repo.ensure_opportunity.assert_called_with("p1","US","c1","latest")
            repo.replace_candidates.assert_not_called()
            self.assertEqual(service.enrich_product("p1",reuse_existing=True)["status"],reported)
            self.assertEqual(amazon.get_listings_restrictions.call_count,1)

    def test_provider_throttle_remains_error_pending_with_bounded_cache_ttl(self):
        service,repo,amazon,candidate=self.build("2026-01-01T00:00:00Z")
        amazon.get_listings_restrictions.side_effect=AmazonSPAPIError("429 after standard retries")
        result=service.enrich_product("p1",reuse_existing=True)
        self.assertEqual(result["status"],"eligibility_pending")
        self.assertEqual(candidate["eligibility_status"],"error")
        evidence=repo.save_eligibility.call_args.args[0]
        self.assertEqual(dt.datetime.fromisoformat(evidence["expires_at"])-dt.datetime.fromisoformat(evidence["checked_at"]),dt.timedelta(hours=6))
        self.assertEqual(service.enrich_product("p1",reuse_existing=True)["status"],"eligibility_pending")
        self.assertEqual(amazon.get_listings_restrictions.call_count,1)

    def test_restricted_and_unknown_current_evaluation_are_not_financially_qualified(self):
        future=(dt.datetime.now(dt.UTC)+dt.timedelta(days=1)).isoformat()
        for eligibility,expected in (("restricted","restricted"),("unknown","pending_eligibility"),("error","pending_eligibility")):
            service,repo,amazon,candidate=self.build(future,status=eligibility)
            repo.get_matching_detail.return_value["product"]={"supplier_product_id":"p1"}
            repo.observation_history.return_value=[{"observation_id":"latest","currency":"USD"}]
            repo.ensure_opportunity.return_value={"opportunity_id":"opp"}
            repo.catalog_snapshots.return_value={}
            with patch("sourcing_platform_policy.platform_eligibility",return_value={"result":"pass"}):
                evaluate_product(repo,"p1","US")
            evaluation=repo.save_evaluation.call_args.args[1]
            self.assertFalse(evaluation["is_financially_qualified"])
            self.assertEqual(evaluation["evaluation_status"],expected)
            repo.latest_keepa_snapshot.assert_not_called()

    def test_old_absent_product_skips_all_provider_work(self):
        service,repo,amazon,_=self.build("2026-01-01T00:00:00Z",present=False)
        self.assertEqual(service.enrich_product("p1",reuse_existing=True)["status"],"not_in_latest_catalog")
        repo.get_matching_detail.assert_not_called()
        amazon.get_listings_restrictions.assert_not_called()

    def test_spare_selection_is_current_catalog_compatible_selected_only_and_no_active_duplicates(self):
        client=MagicMock();repo=WholesaleRepository(client);tables={}
        for name in ("wholesale_suppliers","wholesale_imports","wholesale_supplier_observations",
                     "wholesale_match_states","wholesale_amazon_candidates","wholesale_enrichment_work_items"):
            tables[name]=MagicMock()
        client.table.side_effect=lambda name:tables[name]
        tables["wholesale_suppliers"].select.return_value.eq.return_value.limit.return_value.execute.return_value.data=[{"supplier_id":"royal"}]
        tables["wholesale_imports"].select.return_value.eq.return_value.eq.return_value.order.return_value.order.return_value.limit.return_value.execute.return_value.data=[{"import_id":"latest"}]
        obs=tables["wholesale_supplier_observations"].select.return_value.eq.return_value
        obs.order.return_value.range.return_value.execute.return_value.data=[{"supplier_product_id":f"p{i}"} for i in range(1,5)]
        states=tables["wholesale_match_states"].select.return_value.eq.return_value.eq.return_value.in_.return_value
        states.execute.return_value.data=[{"supplier_product_id":f"p{i}","selected_candidate_id":f"c{i}"} for i in range(1,5)]
        candidates=tables["wholesale_amazon_candidates"].select.return_value.eq.return_value.eq.return_value.in_.return_value
        future=(dt.datetime.now(dt.UTC)+dt.timedelta(days=1)).isoformat()
        candidates.execute.return_value.data=[{"supplier_product_id":"p1","candidate_id":"c1","eligibility_expires_at":None},
                {"supplier_product_id":"p2","candidate_id":"c2","eligibility_expires_at":future},
                {"supplier_product_id":"p3","candidate_id":"c3","eligibility_expires_at":None}]
        active=tables["wholesale_enrichment_work_items"].select.return_value.in_.return_value.in_.return_value
        active.execute.return_value.data=[{"supplier_product_id":"p3"}]
        self.assertEqual(repo.stale_selected_royal_products("US",50),("royal",["p1"]))
        tables["wholesale_supplier_observations"].select.return_value.eq.assert_called_once_with("import_id","latest")
        tables["wholesale_amazon_candidates"].select.return_value.eq.return_value.eq.assert_called_once_with("compatibility_status","compatible")


if __name__ == "__main__":
    unittest.main()
