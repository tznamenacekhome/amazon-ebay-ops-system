import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "integrations"))
from vip_outlet_ucp import capture_from_lookup, GAME_COLLECTION
from vip_outlet_pilot import validate_capture


def envelope():
    return {"business": "https://vipoutlet.com", "ucp": {"status": "success"},
        "result": {"products": [{"id": "p1", "title": "Rockstar Games Game (PS5)",
        "url": "https://vipoutlet.com/products/game", "collections": [{"id": GAME_COLLECTION}],
        "tags": ["Manufacturer-Rockstar Games"], "description": {"html": "Software Format: Physical"},
        "variants": [{"id": "gid://shopify/ProductVariant/123", "title": "New",
        "sku": "VIP045496906023MN", "options": [{"name": "CONDITION", "label": "New"}],
        "availability": {"available": True}, "price": {"amount": 1600, "currency": "USD"}}]}]}}


class UcpAdapterTests(unittest.TestCase):
    def adapt(self, e):
        return capture_from_lookup(e, "2026-12-09T00:00:00Z", ["gid://shopify/ProductVariant/123"])

    def test_minor_price_units_and_no_upc_from_sku(self):
        c = self.adapt(envelope()); v = c["pages"][0]["products"][0]["variants"][0]
        self.assertEqual(v["price"], "16")
        self.assertIsNone(v["upc"])
        self.assertEqual(v["condition"], "New")

    def test_sample_never_complete(self):
        self.assertFalse(validate_capture(self.adapt(envelope()))[1]["complete"])

    def test_live_title_prefix_and_edition(self):
        e = envelope(); e["result"]["products"][0]["tags"] = []
        e["result"]["products"][0]["title"] = "PlayStation Horizon Forbidden West Launch Edition (PS4)"
        row = validate_capture(self.adapt(e))[0][0]
        self.assertEqual(row["publisher"], "PlayStation")
        self.assertEqual(row["edition"], "Launch Edition")

    def test_structured_condition_conflict(self):
        e = envelope(); e["result"]["products"][0]["variants"][0]["options"][0]["label"] = "Like New"
        c = self.adapt(e)
        self.assertEqual(validate_capture(c)[0][0]["status"], "excluded")

    def test_shipping_is_not_physical_evidence(self):
        e = envelope(); e["result"]["products"][0]["description"] = {"html": "Ships in a box"}
        self.assertEqual(self.adapt(e)["pages"][0]["products"][0]["format"], "Unknown")

    def test_missing_requested_variant(self):
        e = envelope(); e["result"]["products"] = []
        with self.assertRaises(ValueError): self.adapt(e)

    def test_unrequested_variant(self):
        e = envelope(); e["result"]["products"][0]["variants"][0]["id"] = "wrong"
        with self.assertRaises(ValueError): self.adapt(e)

    def test_wrong_merchant(self):
        e = envelope(); e["business"] = "https://example.com"
        with self.assertRaises(ValueError): self.adapt(e)

    def test_upstream_error(self):
        e = envelope(); e["ucp"]["status"] = "error"
        with self.assertRaises(ValueError): self.adapt(e)


if __name__ == "__main__": unittest.main()
