import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "integrations"))
from vip_outlet_pilot import export_capture, normalize_variant, valid_upc, validate_capture


def capture():
    return {"provenance": {"observed_at": "2026-12-09T00:00:00Z", "filter_evidence": "fixture",
        "auth_evidence": "fixture", "robots_evidence": "fixture", "terms_evidence": "fixture",
        "filters": {"condition": "New", "category": "Video Games", "in_stock": True}},
        "expected_product_count": 1, "pages": [{"cursor": None, "next_cursor": None,
        "products": [{"id": "p1", "title": "Electronic Arts FIFA 22 Standard Edition (PS5)",
        "product_type": "Video Game", "format": "Physical", "region": "US", "edition": "Standard",
        "variants": [{"id": "v1", "condition": "New", "available": True, "upc": "045496906023",
        "price": "12.00", "currency": "USD", "url": "https://vipoutlet.com/products/fifa-22?variant=v1"}]}]}]}


class VipPilotTests(unittest.TestCase):
    def row(self, c):
        return validate_capture(c)[0][0]

    def test_new_physical(self):
        c = capture()
        rows, report = validate_capture(c)
        self.assertTrue(report["complete"])
        self.assertEqual(rows[0]["status"], "validated")
        self.assertEqual(rows[0]["publisher"], "Electronic Arts")
        self.assertEqual(rows[0]["system"], "PS 5")
        self.assertEqual(rows[0]["raw_title"], c["pages"][0]["products"][0]["title"])

    def test_exact_condition(self):
        for condition in ["Like New", "New Damaged Box", "Open Box", "Refurbished", None]:
            c = capture(); c["pages"][0]["products"][0]["variants"][0]["condition"] = condition
            self.assertEqual(self.row(c)["status"], "excluded")

    def test_stock(self):
        for value in [False, None, "true", 1]:
            c = capture(); c["pages"][0]["products"][0]["variants"][0]["available"] = value
            self.assertEqual(self.row(c)["status"], "excluded")

    def test_upc(self):
        self.assertTrue(valid_upc("045496906023"))
        for value in [45496906023, "045496906024", "123", None]:
            self.assertFalse(valid_upc(value))

    def test_invalid_prices(self):
        for value in ["NaN", "Infinity", "-1", "0", "1.001", 12, None]:
            c = capture(); c["pages"][0]["products"][0]["variants"][0]["price"] = value
            self.assertIn("invalid_price", self.row(c)["reasons"])

    def test_no_physical_assumption(self):
        for value in [None, "Digital"]:
            c = capture(); c["pages"][0]["products"][0]["format"] = value
            self.assertEqual(self.row(c)["status"], "excluded")

    def test_missing_filter_evidence(self):
        c = capture(); del c["provenance"]["filter_evidence"]
        self.assertFalse(validate_capture(c)[1]["complete"])

    def test_pagination_gap(self):
        c = capture(); c["pages"][0]["cursor"] = "wrong"
        self.assertFalse(validate_capture(c)[1]["complete"])

    def test_missing_last_page(self):
        c = capture(); c["pages"][0]["next_cursor"] = "page2"
        self.assertIn("pagination_incomplete", validate_capture(c)[1]["errors"])

    def test_total_mismatch(self):
        c = capture(); c["expected_product_count"] = 2
        self.assertFalse(validate_capture(c)[1]["complete"])

    def test_deduplication_and_conflicts(self):
        c = capture(); p = c["pages"][0]["products"][0]; p["variants"].append(copy.deepcopy(p["variants"][0]))
        self.assertEqual(len(validate_capture(c)[0]), 1)
        p["variants"][1]["price"] = "13.00"
        self.assertFalse(validate_capture(c)[1]["complete"])

    def test_platform_conflict(self):
        c = capture(); c["pages"][0]["products"][0]["platform"] = "Xbox One"
        self.assertIn("platform_conflict", self.row(c)["reasons"])

    def test_unknown_publisher_preserved(self):
        c = capture(); c["pages"][0]["products"][0]["title"] = "Unknown Studios New Game (PS5)"
        self.assertEqual(self.row(c)["publisher"], "")
        self.assertIn("Unknown Studios", self.row(c)["game_title"])

    def test_bad_url(self):
        c = capture(); c["pages"][0]["products"][0]["variants"][0]["url"] = "https://evil.example/products/fifa"
        self.assertIn("invalid_product_url", self.row(c)["reasons"])

    def test_export_raw_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as root:
            source = Path(root) / "source.json"; source.write_text(json.dumps(capture()), encoding="utf-8")
            out = Path(root) / "run"
            report = export_capture(source, out)
            self.assertEqual((out / "raw.json").read_bytes(), source.read_bytes())
            self.assertEqual(report["keepa_tokens_used"], 0)
            self.assertTrue((out / "normalized.csv").exists())
            with self.assertRaises(FileExistsError): export_capture(source, out)


if __name__ == "__main__": unittest.main()
