"""Explicit disposable PostgreSQL acceptance: python tests/test_amazon_sales_mf_cogs_postgres.py."""
import json
import os
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import test_amazon_sales_mf_cogs as fixtures
import test_mf_listing_batches as listing_tests
from integrations import amazon_sales_profitability as profit


class PostgresQuery:
    def __init__(self, host, table):
        self.host, self.table = host, table
        self.filters, self.fields, self.maximum = [], "*", ""
        self.action, self.rows = "select", []
    def select(self, fields):
        self.fields = fields
        return self
    def eq(self, key, value):
        self.filters.append(f"{key}={literal(value)}")
        return self
    def in_(self, key, values):
        self.filters.append(f"{key} in ({','.join(literal(v) for v in values)})")
        return self
    def limit(self, count):
        self.maximum = f" limit {count}"
        return self
    def delete(self):
        self.action = "delete"
        return self
    def insert(self, rows):
        self.action, self.rows = "insert", rows
        return self
    def execute(self):
        where = " where " + " and ".join(self.filters) if self.filters else ""
        if self.action == "insert":
            for row in self.rows:
                self.host.sql(f"insert into {self.table}({','.join(row)}) values ({','.join(literal(v) for v in row.values())});")
            return SimpleNamespace(data=[])
        if self.action == "delete":
            self.host.sql(f"delete from {self.table}{where};")
            return SimpleNamespace(data=[])
        data = self.host.sql(f"select coalesce(json_agg(r),'[]') from (select {self.fields} from {self.table}{where}{self.maximum}) r;")
        return SimpleNamespace(data=json.loads(data))


def literal(value):
    if value is None: return "null"
    if isinstance(value, bool): return "true" if value else "false"
    return listing_tests.lit(value)


@unittest.skipUnless(__name__ == "__main__" or os.environ.get("MBOP_POSTGRES_TESTS") == "1", "Explicit disposable PostgreSQL test")
class MFCogsPostgres(unittest.TestCase):
    sql = classmethod(listing_tests.ListingTransactions.sql.__func__)

    @classmethod
    def setUpClass(cls):
        # Reuse the existing isolated Docker lifecycle; no published ports or remote DB.
        listing_tests.ListingTransactions.setUpClass.__func__(cls)
        cls.sql((ROOT / "sql/2026-05-31_add_amazon_sales_orders_foundation.sql").read_text())
        cls.sql((ROOT / "supabase/migrations/20261204185015_mbop_mf_sales_cogs_reference.sql").read_text())
        # Only the read contract is needed for unchanged operational MF tables.
        cls.sql("""
          create table amazon_mf_accounts(id text, marketplace_id text, configured boolean);
          create table amazon_mf_order_items(id text, account_id text, amazon_order_id text,
            amazon_order_item_id text, asin text, seller_sku text, condition text, shipped integer, anomaly text);
          create table amazon_mf_shipment_events(id text, order_item_id text);
          create table amazon_mf_shipment_allocations(event_id text, lot_id text, quantity integer);
          create table amazon_mf_lots(id text, account_id text, asin text, condition text, unit_cost numeric(14,4));
          insert into amazon_sales_orders(amazon_order_id, fulfillment_channel,marketplace_id)
            values ('order','MFN','US');
        """)

    def setUp(self):
        self.db = SimpleNamespace(table=lambda name: PostgresQuery(self, name))
        self.sql("truncate amazon_sales_cogs_consumption, amazon_sales_profitability, amazon_mf_accounts, amazon_mf_order_items, amazon_mf_shipment_events, amazon_mf_shipment_allocations, amazon_mf_lots;")
        for table, rows in fixtures.MemoryDB().rows.items(): self.db.table(table).insert(rows).execute()
        self.case = fixtures.MFCogsTests()
        self.case.setUp()
        self.case.db = self.db

    def test_repeated_full_evaluation_persists_exact_costs_without_duplicates(self):
        for _ in range(2):
            rows, consumption = self.case.build()
            self.sql("delete from amazon_sales_profitability where amazon_order_id='order';")
            self.db.table("amazon_sales_profitability").insert(rows).execute()
            profit.refresh_consumption_rows(self.db, "order", [self.case.order], consumption)
            self.assertEqual(self.sql("select cogs||':'||net_profit||':'||data_status from amazon_sales_profitability"), "20.99:37.01:complete")
            self.assertEqual(self.sql("select count(*)||':'||sum(quantity_consumed)||':'||sum(total_cogs) from amazon_sales_cogs_consumption"), "2:2:20.9855")
        self.assertEqual(self.sql("select sum(quantity) from amazon_mf_shipment_allocations"), "2")
        # The deployed older worker also preserves mbop_fifo + this new lot reference.
        self.assertEqual(len(profit.fetch_existing_mbop_fifo_consumption(self.db, "item")), 2)

    def test_unknown_and_incomplete_allocations_remain_missing(self):
        self.sql("update amazon_mf_lots set unit_cost=null where id='lot1';")
        self.assertEqual(profit.lookup_mf_shipment_cogs(self.db, self.case.order, self.case.item, 2), (None, []))
        self.sql("update amazon_mf_lots set unit_cost=0 where id='lot1';delete from amazon_mf_shipment_allocations where lot_id='lot2';")
        self.assertEqual(profit.lookup_mf_shipment_cogs(self.db, self.case.order, self.case.item, 2), (None, []))


if __name__ == "__main__": unittest.main()
