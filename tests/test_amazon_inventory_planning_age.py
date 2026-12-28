"""Saved-data-only planning import -> persisted payload fixtures for the advisor."""
import copy
import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "integrations"))
from amazon_sync_inventory_planning import (  # noqa: E402
    age_quantity, build_snapshot_row, insert_snapshots, parse_planning_report,
)

US = "ATVPDKIKX0DER"
FIELDS = ["inv-age-0-to-90-days", "inv-age-91-to-180-days", "inv-age-181-to-270-days",
          "inv-age-271-to-365-days"]


def pipeline(row, marketplace=US):
    # Exercise actual TSV header normalization, row mapping and insert payload.
    original = copy.deepcopy(row)
    parsed = parse_planning_report("\t".join(row) + "\n" + "\t".join(str(v) for v in row.values()) + "\n")[0]
    snapshot = build_snapshot_row(row=parsed, marketplace_id=marketplace, report_run_id="fixture-run")
    saved = []

    class Table:
        def insert(self, rows):
            saved.extend(copy.deepcopy(rows))
            return self

        def execute(self):
            return SimpleNamespace(data=saved)

    class DB:
        def table(self, name):
            assert name == "amazon_inventory_planning_snapshots"
            return Table()

    assert insert_snapshots(DB(), [snapshot]) == 1
    assert row == original
    assert saved[0]["raw_planning_json"] == parsed
    return saved[0]


def cases():
    base = {"sku": "age-fixture", "asin": "B000000001", "snapshot-date": "2026-12-25",
            "available": "5", **{key: "0" for key in FIELDS}}
    rows = {
        "split": {"inv-age-366-to-455-days": "2", "inv-age-456-plus-days": "3"},
        "legacy": {"inv-age-365-plus-days": "5"},
        "both": {"inv-age-365-plus-days": "99", "inv-age-366-to-455-days": "2", "inv-age-456-plus-days": "3"},
        "both_zero": {"inv-age-365-plus-days": "99", "inv-age-366-to-455-days": "0", "inv-age-456-plus-days": "0"},
        "missing": {},
        "partial": {"inv-age-366-to-455-days": "2"},
        "partial_zero": {"inv-age-366-to-455-days": "0"},
        "zero": {"inv-age-366-to-455-days": "0", "inv-age-456-plus-days": "0"},
        "fresh": {"inv-age-0-to-90-days": "5", "inv-age-365-plus-days": "0"},
        "mixed": {"available": "105", "inv-age-0-to-90-days": "100", "inv-age-366-to-455-days": "2", "inv-age-456-plus-days": "3"},
        "partial_with_legacy": {"inv-age-365-plus-days": "5", "inv-age-366-to-455-days": "2"},
        "blank": {"inv-age-366-to-455-days": "", "inv-age-456-plus-days": "3"},
        "invalid": {"inv-age-366-to-455-days": "-2", "inv-age-456-plus-days": "3"},
    }
    result = {name: pipeline({**base, **changes}) for name, changes in rows.items()}
    result["ca_legacy"] = pipeline({**base, **rows["both"]}, "A2EUQ1WTGCTBG2")
    result["ca_split_only"] = pipeline({**base, **rows["split"]}, "A2EUQ1WTGCTBG2")
    result["all_missing"] = pipeline({"sku": "age-fixture", "asin": "B000000001"})
    result["missing_middle"] = pipeline({**base, **rows["split"], FIELDS[2]: ""})
    return result


class PlanningAgeTests(unittest.TestCase):
    def test_representations(self):
        rows = cases()
        for name in ["split", "legacy", "both", "mixed", "partial_with_legacy"]:
            self.assertEqual(rows[name]["inv_age_365_plus_days"], 5, name)
        self.assertEqual(rows["ca_legacy"]["inv_age_365_plus_days"], 99)
        self.assertIsNone(rows["ca_split_only"]["inv_age_365_plus_days"])

    def test_unknown_is_not_zero(self):
        for name in ["missing", "partial", "partial_zero", "blank", "invalid", "all_missing"]:
            self.assertIsNone(cases()[name]["inv_age_365_plus_days"], name)
        self.assertEqual(cases()["zero"]["inv_age_365_plus_days"], 0)
        self.assertEqual(cases()["both_zero"]["inv_age_365_plus_days"], 0)
        self.assertIsNone(cases()["missing_middle"]["inv_age_181_to_270_days"])

    def test_strict_quantities_and_aliases(self):
        for value in [None, "", " ", "N/A", "nan", "inf", "1.5", "-1", True]:
            self.assertIsNone(age_quantity(value), value)
        self.assertEqual(age_quantity("1,200"), 1200)
        self.assertEqual(age_quantity("0.0"), 0)
        row = build_snapshot_row(row={"inv_age_366_to_455_days": "2", "inv_age_456_plus_days": "3"}, marketplace_id=US, report_run_id="fixture")
        self.assertEqual(row["inv_age_365_plus_days"], 5)

    def test_saved_december_25_report(self):
        rows = json.loads((ROOT / "tests/fixtures/amazon_planning_age_2026_12_25.json").read_text())
        snapshots = [pipeline(row["raw_age_json"]) for row in rows]
        self.assertEqual(len(snapshots), 10)
        self.assertEqual(sum(row["inv_age_365_plus_days"] for row in snapshots), 55)
        self.assertEqual(sum(int(row["raw_planning_json"]["inv-age-366-to-455-days"]) for row in snapshots), 21)
        self.assertEqual(sum(int(row["raw_planning_json"]["inv-age-456-plus-days"]) for row in snapshots), 34)
        self.assertTrue(all(row["previous_365_plus"] == 0 for row in rows))


if __name__ == "__main__":
    if "--pipeline-json" in sys.argv:
        print(json.dumps({"cases": cases(), "saved": [pipeline(row["raw_age_json"]) for row in json.loads((ROOT / "tests/fixtures/amazon_planning_age_2026_12_25.json").read_text())]}))
    else:
        unittest.main()
