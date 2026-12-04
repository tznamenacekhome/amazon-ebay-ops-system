from __future__ import annotations

import sys
import os
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "integrations"))

from ebay_sourcing_search import (  # noqa: E402
    EBAY_US_VIDEO_GAMES_CATEGORY_ID,
    candidate_decision,
    detail_plan_for_candidate,
    enrich_item_with_detail,
    search_ebay,
    search_price_ceiling_for_seed,
    search_queries_for_seed,
    should_reject_summary,
)
from score_sourcing_opportunities import matching_diagnostics_for_candidate  # noqa: E402
from sourcing_match_rules import evaluate_static_match_rules  # noqa: E402


def seed(title: str, system: str | None = None) -> dict:
    raw_context = {"estimated_fee_cost": 5}
    if system:
        raw_context["inferred_system"] = system
    return {
        "sourcing_run_id": "run-1",
        "coverage_cycle_id": "cycle-1",
        "seed_id": "seed-1",
        "asin": "B000TEST",
        "amazon_title": title,
        "target_sale_price": 40,
        "raw_context_json": raw_context,
    }


def settings() -> SimpleNamespace:
    return SimpleNamespace(
        item_location_countries=["US", "CA"],
        delivery_country="US",
        buyer_country="US",
        buyer_zip="93022",
        min_profit_dollars=5,
        min_roi_percent=40,
        best_offer_min_ask_percent=60,
        excluded_keywords=["download", "steam", "disc only"],
    )


def mapped_candidate(
    title: str,
    *,
    price: float = 15,
    shipping_cost: float | None = 5,
    buying_options: list[str] | None = None,
    platform: str | None = "Nintendo Switch",
    category_id: str = EBAY_US_VIDEO_GAMES_CATEGORY_ID,
) -> dict:
    raw = {
        "itemId": "v1|123|0",
        "title": title,
        "localizedAspects": [{"name": "Platform", "value": platform}] if platform else [],
        "categories": [{"categoryId": category_id, "categoryName": "Video Games"}],
    }
    if shipping_cost is not None:
        raw["shippingOptions"] = [{"shippingCost": {"value": str(shipping_cost)}}]
    return {
        "sourcing_run_id": "run-1",
        "seed_id": "seed-1",
        "asin": "B000TEST",
        "ebay_item_id": "v1|123|0",
        "ebay_title": title,
        "item_location_country": "US",
        "condition": "Brand New",
        "price": price,
        "shipping_cost": shipping_cost,
        "landed_cost": None if shipping_cost is None else price + shipping_cost,
        "buying_options": buying_options or ["FIXED_PRICE"],
        "best_offer_enabled": "BEST_OFFER" in (buying_options or []),
        "raw_ebay_json": raw,
    }


class EbaySourcingSearchTests(unittest.TestCase):
    def setUp(self):
        enabled=patch.dict(os.environ,{'MBOP_EBAY_SEARCH_PRICE_BOUNDARY':'true'})
        enabled.start();self.addCleanup(enabled.stop)

    def test_price_filter_can_be_disabled_for_rollback(self):
        with patch.dict(os.environ,{'MBOP_EBAY_SEARCH_PRICE_BOUNDARY':'false'}),\
             patch('ebay_sourcing_search.requests.get',return_value=FakeResponse(200,{'itemSummaries':[]})) as request:
            search_ebay('token','game PS3',settings(),200,max_item_price='33.34')
        self.assertNotIn('price:[',request.call_args.kwargs['params']['filter'])
        self.assertIn('buyingOptions:{FIXED_PRICE|AUCTION}',request.call_args.kwargs['params']['filter'])

    def test_single_country_filter_is_scalar_and_multiple_countries_remain_local(self):
        for countries,expected in [(['US'],'itemLocationCountry:US'),(['US','CA'],None)]:
            s=settings();s.item_location_countries=countries
            with patch('ebay_sourcing_search.requests.get',return_value=FakeResponse(200,{'itemSummaries':[]})) as request:
                search_ebay('token','game PS3',s,200)
            value=request.call_args.kwargs['params']['filter']
            if expected:self.assertIn(expected,value)
            else:self.assertNotIn('itemLocationCountry:',value)
            self.assertNotIn('itemLocationCountry:{',value)

    def test_one_combined_platform_search_query_per_asin(self) -> None:
        self.assertEqual(
            search_queries_for_seed(seed("Mario Kart 8 Deluxe - Nintendo Switch [Nintendo Switch]")),
            ["mario kart 8 deluxe Switch"],
        )

    def test_unsourced_platforms_are_not_searched(self) -> None:
        self.assertEqual(search_queries_for_seed(seed("Brain Age [Nintendo DS]", "DS")), [])
        self.assertEqual(search_queries_for_seed(seed("Halo Combat Evolved [Original Xbox]", "Xbox")), [])
        self.assertEqual(search_queries_for_seed(seed("Mario Sunshine [GameCube]", "Gamecube")), [])

    def test_approved_platform_suffixes(self) -> None:
        self.assertEqual(search_queries_for_seed(seed("Nintendo Land [Wii U]", "Wii U")), ["nintendo land (Wii U,wiiu)"])
        self.assertEqual(
            search_queries_for_seed(seed("Forza Motorsport 4 [Xbox 360]", "Xbox 360")),
            ["forza motorsport 4 (Xbox 360,X360,XB360,Xbox360)"],
        )
        self.assertEqual(
            search_queries_for_seed(seed("Persona 4 Golden [PlayStation Vita]", "PS Vita")),
            ["persona 4 golden (PlayStation Vita,PSVita)"],
        )

    def test_search_uses_video_games_category_and_200_result_limit(self) -> None:
        calls = []

        def fake_get(_url, **kwargs):
            calls.append(kwargs)
            return FakeResponse(200, {"itemSummaries": []})

        with patch("ebay_sourcing_search.requests.get", side_effect=fake_get):
            results, metrics = search_ebay("token", "mario kart Switch", settings(), 200)

        self.assertEqual(results, [])
        self.assertEqual(metrics["search_call_count"], 1)
        self.assertEqual(calls[0]["params"]["limit"], 200)
        self.assertEqual(calls[0]["params"]["category_ids"], EBAY_US_VIDEO_GAMES_CATEGORY_ID)
        self.assertNotIn("offset", calls[0]["params"])

    def test_search_cap_uses_existing_conservative_fees_and_keepa_reference(self):
        # $40 reference, $12.80 conservative fees, 40% ROI -> $19.43
        # landed cap; a 60%-of-ask offer can qualify up to $32.3833...
        self.assertEqual(search_price_ceiling_for_seed(seed('Game'), settings(), {}), '32.39')
        self.assertEqual(search_price_ceiling_for_seed(seed('Game'), settings(),
            {'B000TEST': {'current_price': 30, 'avg90_price': 35}}), '23.10')

    def test_search_cap_preserves_best_offer_and_rounds_outward(self):
        with patch('ebay_sourcing_search.price_context_for_seed', return_value={'max_profitable_landed_cost': 20}):
            self.assertEqual(search_price_ceiling_for_seed(seed('Game'), settings(), {}), '33.34')
            s = settings(); s.best_offer_min_ask_percent = 100
            self.assertEqual(search_price_ceiling_for_seed(seed('Game'), s, {}), '20.00')

    def test_unknown_or_invalid_pricing_leaves_search_unbounded(self):
        for cap in (None, 0, -1, float('nan'), float('inf')):
            with self.subTest(cap=cap), patch('ebay_sourcing_search.price_context_for_seed',
                    return_value={'max_profitable_landed_cost': cap}):
                self.assertIsNone(search_price_ceiling_for_seed(seed('Game'), settings(), {}))
        for percent in (0, -1, 101, None, float('nan')):
            s = settings(); s.best_offer_min_ask_percent = percent
            with self.subTest(percent=percent):
                self.assertIsNone(search_price_ceiling_for_seed(seed('Game'), s, {}))

    def test_price_bounded_search_keeps_buying_formats_and_one_call(self):
        # Do not post-filter a returned auction by its higher Buy It Now price.
        auction = {'itemId': 'v1|1|0', 'buyingOptions': ['AUCTION', 'FIXED_PRICE'],
                   'price': {'value': '200', 'currency': 'USD'},
                   'currentBidPrice': {'value': '5', 'currency': 'USD'}}
        offer = {'itemId': 'v1|2|0', 'buyingOptions': ['FIXED_PRICE', 'BEST_OFFER'],
                 'price': {'value': '30', 'currency': 'USD'}}
        with patch('ebay_sourcing_search.requests.get', return_value=FakeResponse(200,
                {'itemSummaries': [auction, offer]})) as request:
            items, metrics = search_ebay('token', 'game PS3', settings(), 200, max_item_price='33.34')
        self.assertEqual([i['itemId'] for i in items], [auction['itemId'], offer['itemId']])
        self.assertEqual(items[0]['currentBidPrice'], auction['currentBidPrice'])
        self.assertEqual(items[0]['_mbopSearchObservation']['buyer'],
                         {'country':'US','postalCode':'93022','quantity':1})
        self.assertEqual(request.call_count, 1)
        self.assertEqual(metrics['search_call_count'], 1)
        filters = request.call_args.kwargs['params']['filter']
        self.assertIn('price:[..33.34],priceCurrency:USD', filters)
        self.assertIn('buyingOptions:{FIXED_PRICE|AUCTION}', filters)
        self.assertEqual(request.call_args.kwargs['headers']['X-EBAY-C-ENDUSERCTX'],
                         'contextualLocation=country%3DUS%2Czip%3D93022')

    def test_price_cap_survives_delivery_country_compatibility_retry(self):
        invalid = FakeResponse(400, {}); invalid.text = 'deliveryCountry unsupported'
        with patch('ebay_sourcing_search.requests.get', side_effect=[invalid, FakeResponse(200,
                {'itemSummaries': []})]) as request:
            _, metrics = search_ebay('token', 'game PS3', settings(), 200, max_item_price='33.34')
        first, second = [c.kwargs['params']['filter'] for c in request.call_args_list]
        self.assertIn('deliveryCountry:US', first)
        self.assertNotIn('deliveryCountry:', second)
        self.assertIn('price:[..33.34],priceCurrency:USD', second)
        self.assertEqual(metrics['search_call_count'], 2)

    def test_summary_blocks_wrong_platform_digital_accessory_and_incomplete_before_detail(self) -> None:
        for candidate in [
            mapped_candidate("Mario Kart 8 Deluxe PS5", platform="Sony PlayStation 5"),
            mapped_candidate("Mario Kart 8 Deluxe Switch Download Code"),
            mapped_candidate("Mario Kart 8 Deluxe Switch Controller", category_id="171833"),
            mapped_candidate("Mario Kart 8 Deluxe Switch Disc Only"),
        ]:
            decision = candidate_decision(candidate, seed("Mario Kart 8 Deluxe", "Switch"), settings(), {}, {})
            self.assertTrue(should_reject_summary(decision))

    def test_regular_listing_above_landed_cap_rejects_before_detail(self) -> None:
        decision = candidate_decision(
            mapped_candidate("Mario Kart 8 Deluxe Switch", price=30, shipping_cost=None),
            seed("Mario Kart 8 Deluxe", "Switch"),
            settings(),
            {},
            {},
        )
        self.assertTrue(decision["economic_reject"])

    def test_best_offer_above_regular_cap_can_remain_detail_eligible(self) -> None:
        decision = candidate_decision(
            mapped_candidate("Mario Kart 8 Deluxe Switch", price=28, shipping_cost=None, buying_options=["FIXED_PRICE", "BEST_OFFER"]),
            seed("Mario Kart 8 Deluxe", "Switch"),
            settings(),
            {},
            {},
        )
        self.assertFalse(decision["economic_reject"])
        self.assertIn("shipping_missing", detail_plan_for_candidate(mapped_candidate("Mario Kart 8 Deluxe Switch", shipping_cost=None), decision)["reasons"])

    def test_best_offer_requiring_too_low_offer_rejects_before_detail(self) -> None:
        decision = candidate_decision(
            mapped_candidate("Mario Kart 8 Deluxe Switch", price=50, shipping_cost=None, buying_options=["FIXED_PRICE", "BEST_OFFER"]),
            seed("Mario Kart 8 Deluxe", "Switch"),
            settings(),
            {},
            {},
        )
        self.assertTrue(decision["economic_reject"])

    def test_best_offer_floor_discounts_item_only_and_reserves_shipping(self) -> None:
        for shipping, cap, rejected in [(0, 60, False), (10, 60, True), (10, 70, False), (None, 60, False)]:
            with self.subTest(shipping=shipping, cap=cap), patch(
                "ebay_sourcing_search.price_context_for_seed",
                return_value={"max_profitable_landed_cost": cap},
            ):
                candidate = mapped_candidate("Mario Kart 8 Deluxe Switch", price=100,
                    shipping_cost=shipping, buying_options=["FIXED_PRICE", "BEST_OFFER"])
                decision = candidate_decision(candidate, seed("Mario Kart 8 Deluxe", "Switch"), settings(), {}, {})
                self.assertEqual(decision["economic_reject"], rejected)

    def test_auction_current_price_above_cap_rejects_before_detail(self) -> None:
        candidate = mapped_candidate("Mario Kart 8 Deluxe Switch", price=35, shipping_cost=None, buying_options=["AUCTION"])
        candidate["current_bid"] = 35
        decision = candidate_decision(candidate, seed("Mario Kart 8 Deluxe", "Switch"), settings(), {}, {})
        self.assertTrue(decision["economic_reject"])

    def test_known_shipping_prevents_shipping_detail(self) -> None:
        candidate = mapped_candidate("Mario Kart 8 Deluxe Switch", shipping_cost=5)
        decision = candidate_decision(candidate, seed("Mario Kart 8 Deluxe", "Switch"), settings(), {}, {})
        self.assertNotIn("shipping_missing", detail_plan_for_candidate(candidate, decision)["reasons"])

    def test_missing_shipping_on_plausible_candidate_triggers_reason(self) -> None:
        candidate = mapped_candidate("Mario Kart 8 Deluxe Switch", shipping_cost=None)
        decision = candidate_decision(candidate, seed("Mario Kart 8 Deluxe", "Switch"), settings(), {}, {})
        plan = detail_plan_for_candidate(candidate, decision)
        self.assertTrue(plan["required"])
        self.assertIn("shipping_missing", plan["reasons"])

    def test_multiple_detail_reasons_can_be_stored(self) -> None:
        candidate = mapped_candidate("Mario Kart 8 Deluxe", shipping_cost=None, platform=None)
        decision = candidate_decision(candidate, seed("Mario Kart 8 Deluxe", "Switch"), settings(), {}, {})
        plan = detail_plan_for_candidate(candidate, decision)
        self.assertIn("shipping_missing", plan["reasons"])
        self.assertIn("platform_confirmation_needed", plan["reasons"])

    def test_successful_detail_records_populated_fields_and_cache_prevents_duplicate_call(self) -> None:
        item = {"itemId": "v1|123|0", "title": "Mario Kart 8 Deluxe Switch"}
        plan = {"required": True, "reasons": ["shipping_missing"], "fields_missing_before": ["shipping_cost"]}
        calls = []

        def fake_get(_url, **kwargs):
            calls.append(kwargs)
            return FakeResponse(200, {"itemId": "v1|123|0", "shippingOptions": [{"shippingCost": {"value": "4.99"}}]})

        cache = {}
        with patch("ebay_sourcing_search.requests.get", side_effect=fake_get):
            _merged, record, metrics = enrich_item_with_detail("token", item, seed("Mario Kart 8 Deluxe", "Switch"), "query", settings(), plan, cache)
            _merged2, record2, metrics2 = enrich_item_with_detail("token", item, seed("Mario Kart 8 Deluxe", "Switch"), "query", settings(), plan, cache)

        self.assertEqual(len(calls), 1)
        self.assertEqual(metrics["detail_call_count"], 1)
        self.assertEqual(metrics2["duplicate_detail_calls_prevented_count"], 1)
        self.assertTrue(record["success"])
        self.assertIn("shipping_cost", record["fields_populated"])
        self.assertEqual(record2["outcome"], "cache_hit")

    def test_post_detail_game_name_conflict_blocks_candidate(self) -> None:
        summary_candidate = mapped_candidate("Mario Kart 8 Deluxe Switch", price=10)
        summary_decision = candidate_decision(summary_candidate, seed("Mario Kart 8 Deluxe", "Switch"), settings(), {}, {})
        self.assertFalse(should_reject_summary(summary_decision))

        detail_candidate = mapped_candidate("Mario Kart 8 Deluxe Switch", price=10)
        detail_candidate["raw_ebay_json"]["localizedAspects"].append({"name": "Game Name", "value": "Sonic Frontiers"})
        detail_decision = candidate_decision(detail_candidate, seed("Mario Kart 8 Deluxe", "Switch"), settings(), {}, {})

        self.assertTrue(should_reject_summary(detail_decision))
        self.assertIn("game name", "; ".join(detail_decision["hard_blocks"]).casefold())

    def test_exact_historical_negative_memory_blocks_candidate(self) -> None:
        candidate = mapped_candidate("Mario Kart 8 Deluxe Switch")
        diagnostics = matching_diagnostics_for_candidate(
            candidate,
            seed("Mario Kart 8 Deluxe", "Switch"),
            {
                "examples_by_key": {
                    ("B000TEST", "v1|123|0"): [
                        {
                            "match_label": "non_match",
                            "dismiss_reason": "wrong_product",
                            "created_at": "2026-08-01T00:00:00+00:00",
                        }
                    ]
                },
                "examples_by_asin": {},
                "sellers": {},
            },
            settings(),
        )

        self.assertEqual(diagnostics["recommendation"], "Blocked")
        self.assertFalse(diagnostics["hard_rule_pass"])
        self.assertTrue(any("historical non_match" in flag for flag in diagnostics["flags"]))

    def test_xbox_one_and_series_cross_generation_is_not_blocked(self) -> None:
        diagnostics = evaluate_static_match_rules(
            mapped_candidate("Halo Infinite Xbox One", platform="Microsoft Xbox One"),
            seed("Halo Infinite", "Xbox Series X"),
        )
        self.assertNotEqual("Blocked", diagnostics["recommendation"])


class FakeResponse:
    def __init__(self, status_code: int, payload: dict):
        self.status_code = status_code
        self._payload = payload
        self.text = ""

    @property
    def ok(self) -> bool:
        return 200 <= self.status_code < 300

    def json(self):
        return self._payload

    def raise_for_status(self) -> None:
        if not self.ok:
            raise RuntimeError(f"HTTP {self.status_code}")


if __name__ == "__main__":
    unittest.main()
