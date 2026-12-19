"""MF profitability uses existing shipment allocations, never an ASIN cost guess."""
import copy
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from integrations import amazon_sales_profitability as profit


class MemoryQuery:
    def __init__(self, db, table):
        self.db, self.name, self.filters = db, table, []
        self.maximum = None
        self.action, self.payload = "select", None

    def select(self, *_): return self
    def eq(self, key, value):
        self.filters.append(lambda row: row.get(key) == value)
        return self
    def in_(self, key, values):
        self.filters.append(lambda row: row.get(key) in values)
        return self
    def limit(self, count):
        self.maximum = count
        return self
    def delete(self):
        self.action = "delete"
        return self
    def insert(self, rows):
        self.action, self.payload = "insert", rows
        return self
    def execute(self):
        rows = self.db.rows.setdefault(self.name, [])
        matches = [r for r in rows if all(f(r) for f in self.filters)]
        if self.action == "delete":
            self.db.rows[self.name] = [r for r in rows if r not in matches]
        elif self.action == "insert":
            rows.extend(copy.deepcopy(self.payload))
        return SimpleNamespace(data=copy.deepcopy(matches[:self.maximum]))


class MemoryDB:
    def __init__(self):
        self.rows = {
            "amazon_mf_accounts": [{"id": "account", "marketplace_id": "US", "configured": True}],
            "amazon_mf_order_items": [{"id": "mf-item", "account_id": "account",
                "amazon_order_id": "order", "amazon_order_item_id": "item", "asin": "ASIN",
                "seller_sku": "MF-SKU", "condition": "new", "shipped": 2, "anomaly": None}],
            "amazon_mf_shipment_events": [{"id": "event", "order_item_id": "mf-item"}],
            "amazon_mf_shipment_allocations": [
                {"event_id": "event", "lot_id": "lot1", "quantity": 1},
                {"event_id": "event", "lot_id": "lot2", "quantity": 1}],
            "amazon_mf_lots": [{"id": "lot1", "account_id": "account", "asin": "ASIN",
                "condition": "new", "unit_cost": "8.6455"},
                {"id": "lot2", "account_id": "account", "asin": "ASIN",
                "condition": "new", "unit_cost": "12.3400"}],
        }
    def table(self, name): return MemoryQuery(self, name)


class MFCogsTests(unittest.TestCase):
    def setUp(self):
        self.db = MemoryDB()
        self.order = {"amazon_order_id": "order", "marketplace_id": "US", "fulfillment_channel": "MFN"}
        self.item = {"amazon_order_item_id": "item", "asin": "ASIN", "seller_sku": "MF-SKU",
                     "condition_id": "New", "quantity_ordered": 2, "item_price_amount": 70}

    def lookup(self): return profit.lookup_mf_shipment_cogs(self.db, self.order, self.item, 2)

    def test_exact_multilot_cost_with_precise_provenance_and_no_stock_writes(self):
        original = copy.deepcopy(self.db.rows)
        cost, rows = self.lookup()
        self.assertEqual(cost, 20.99)
        self.assertAlmostEqual(sum(r["total_cogs"] for r in rows), 20.9855)
        self.assertEqual({r["source_reference_id"] for r in rows}, {"lot1", "lot2"})
        self.assertTrue(all(r["source_reference_type"] == "amazon_mf_lot" for r in rows))
        self.assertEqual(self.db.rows, original)

    def test_unknown_invalid_or_negative_cost_never_becomes_zero(self):
        for cost in (None, "NaN", "Infinity", "bad", -1):
            with self.subTest(cost=cost):
                self.db.rows["amazon_mf_lots"][0]["unit_cost"] = cost
                self.assertEqual(self.lookup(), (None, []))

    def test_explicit_zero_cost_is_valid(self):
        self.db.rows["amazon_mf_lots"][0]["unit_cost"] = 0
        self.assertEqual(self.lookup()[0], 12.34)

    def test_partial_overallocated_duplicate_or_unshipped_remains_missing(self):
        original = copy.deepcopy(self.db.rows)
        for allocations, shipped in (([], 2), ([{"event_id": "event", "lot_id": "lot1", "quantity": 1}], 2),
                                     (original["amazon_mf_shipment_allocations"] * 2, 2),
                                     (original["amazon_mf_shipment_allocations"], 0)):
            self.db.rows["amazon_mf_shipment_allocations"] = allocations
            self.db.rows["amazon_mf_order_items"][0]["shipped"] = shipped
            self.assertEqual(self.lookup(), (None, []))

    def test_scope_and_identity_must_agree(self):
        for table, field, value in (("amazon_mf_accounts", "configured", False),
                ("amazon_mf_accounts", "marketplace_id", "OTHER"),
                ("amazon_mf_order_items", "account_id", "OTHER"),
                ("amazon_mf_order_items", "seller_sku", "FBA-SKU"),
                ("amazon_mf_order_items", "asin", "OTHER"),
                ("amazon_mf_order_items", "condition", "used"),
                ("amazon_mf_order_items", "anomaly", "conflicting observation"),
                ("amazon_mf_lots", "account_id", "OTHER"),
                ("amazon_mf_lots", "asin", "OTHER"),
                ("amazon_mf_lots", "condition", "used")):
            with self.subTest(table=table, field=field):
                self.db = MemoryDB()
                self.db.rows[table][0][field] = value
                self.assertEqual(self.lookup(), (None, []))

    def test_ambiguous_configured_account_fails_closed(self):
        self.db.rows["amazon_mf_accounts"].append({"id": "other", "configured": True, "marketplace_id": "US"})
        self.assertEqual(self.lookup(), (None, []))

    def test_unknown_condition_or_missing_marketplace_is_not_a_cost_match(self):
        self.item["condition_id"] = None
        self.assertEqual(self.lookup(), (None, []))
        self.item["condition_id"] = "New"
        self.order["marketplace_id"] = None
        self.assertEqual(self.lookup(), (None, []))

    def test_durable_allocation_survives_later_lot_sku_reconciliation(self):
        self.db.rows["amazon_mf_lots"][0]["seller_sku"] = "MF-RENAMED"
        self.assertEqual(self.lookup()[0], 20.99)

    def build(self):
        with patch.object(profit, "fetch_order_items", return_value=[self.item]), \
             patch.object(profit, "fetch_financial_events", return_value=[{"fee_type": "Commission", "amount": -7}]), \
             patch.object(profit, "fetch_veeqo_label_cost", return_value=5), \
             patch.object(profit, "fetch_fulfillment_cost_override", return_value=None):
            return profit.build_order_profitability(self.db, self.order)

    def test_full_profitability_and_replay_preserve_shipping_fees_and_stock(self):
        inventory = copy.deepcopy(self.db.rows)
        for _ in range(2):
            rows, consumption = self.build()
            self.assertEqual(rows[0]["net_profit"], 37.01)
            self.assertEqual(rows[0]["data_status"], "complete")
            self.assertEqual(rows[0]["fulfillment_cost_source"], "veeqo_label")
            self.assertEqual(rows[0]["amazon_fees_excluding_fulfillment"], 7)
            profit.refresh_consumption_rows(self.db, "order", [self.order], consumption)
            self.assertEqual(len(self.db.rows["amazon_sales_cogs_consumption"]), 2)
        for key, value in inventory.items(): self.assertEqual(self.db.rows[key], value)

    def test_legacy_fifo_is_preserved_without_allocating_again(self):
        self.db.rows["amazon_sales_cogs_consumption"] = [{
            "amazon_order_item_id": "item", "quantity_consumed": 2, "unit_cogs": 9,
            "total_cogs": 18, "cost_source": "mbop_fifo", "source_reference_type": "purchase_item",
            "source_reference_id": "original"}]
        with patch.object(profit, "lookup_mf_shipment_cogs", side_effect=AssertionError("must preserve")):
            rows, consumption = self.build()
        self.assertEqual(rows[0]["cogs"], 18)
        self.assertEqual(consumption[0]["source_reference_id"], "original")

    def test_mf_projection_is_revalidated_and_incomplete_evidence_stays_missing(self):
        _, consumption = self.build()
        profit.refresh_consumption_rows(self.db, "order", [self.order], consumption)
        self.db.rows["amazon_mf_shipment_allocations"].pop()
        rows, consumption = self.build()
        self.assertIsNone(rows[0]["cogs"])
        self.assertIsNone(rows[0]["net_profit"])
        self.assertEqual(rows[0]["data_status"], "missing_cogs")
        self.assertEqual(consumption, [])

    def test_fba_continues_using_existing_fba_lookup(self):
        self.order["fulfillment_channel"] = "AFN"
        with patch.object(profit, "lookup_mf_shipment_cogs", side_effect=AssertionError("not MF")), \
             patch.object(profit, "lookup_cogs", return_value=(18, "inventorylab_legacy", None)) as lookup:
            rows, _ = self.build()
        lookup.assert_called_once()
        self.assertEqual(rows[0]["cogs"], 18)


if __name__ == "__main__": unittest.main()
