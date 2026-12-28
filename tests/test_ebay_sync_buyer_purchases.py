import os
import unittest
import xml.etree.ElementTree as ET
from unittest.mock import patch, Mock

os.environ.setdefault("EBAY_CLIENT_ID", "test-client-id")
os.environ.setdefault("EBAY_CLIENT_SECRET", "test-client-secret")
os.environ.setdefault("EBAY_REFRESH_TOKEN", "test-refresh-token")
os.environ.setdefault("SUPABASE_URL", "https://example.supabase.co")
os.environ.setdefault("SUPABASE_SERVICE_ROLE_KEY", "test-service-role-key")

from integrations import ebay_sync_buyer_purchases as sync  # noqa: E402


class EbayBuyerPurchaseCostTests(unittest.TestCase):
    def setUp(self):
        network_patch=patch('requests.sessions.Session.request',side_effect=AssertionError('Network forbidden in buyer regression tests'))
        network=network_patch.start();self.addCleanup(network_patch.stop);self.addCleanup(network.assert_not_called)
        condition_post=Mock();resolver_patch=patch.object(sync,'CONDITION_RESOLVER',sync.ConditionResolver(condition_post))
        resolver_patch.start();self.addCleanup(resolver_patch.stop);self.addCleanup(condition_post.assert_not_called)
        for name,value in [('get_browse_item_details',{}),('listing_picture_urls',[])]:
            optional=patch.object(sync,name,return_value=value);optional.start();self.addCleanup(optional.stop)

    def test_tracked_unknown_uses_only_metadata_rpc_and_keeps_skip_outcome(self):
        order=ET.fromstring('<Order><OrderID>synthetic</OrderID><TransactionArray><Transaction><TransactionID>42</TransactionID><Item><ItemID>298485678151</ItemID><ConditionID>1000</ConditionID></Item></Transaction></TransactionArray></Order>')
        row={'item_id':'synthetic-item','condition':'unknown','unit_cost':12.34,'quantity':4,'raw_import_json':{'Transaction':{'TransactionID':'42','Item':{'Item':{'ItemID':'298485678151'}}}}}
        database=Mock();database.rpc.return_value.execute.return_value.data=True
        with patch.object(sync,'SKIP_EXISTING_ORDERS_WITH_TRACKING',True), patch.object(sync,'order_is_incomplete_unpaid_checkout',return_value=False), patch.object(sync,'get_existing_purchase_for_order',return_value={'purchase_id':'synthetic-purchase'}), patch.object(sync,'extract_tracking_candidates',return_value=[{'tracking_number':'retained'}]), patch.object(sync,'order_is_cancelled_or_refunded',return_value=False), patch.object(sync,'order_refund_total',return_value=sync.Decimal('0')), patch.object(sync,'purchase_has_all_tracking',return_value=True), patch.object(sync,'get_existing_purchase_items',return_value=[row]), patch.object(sync,'supabase',database):
            self.assertEqual(sync.upsert_purchase(order,'synthetic-batch','test'),'skipped_existing_with_tracking')
        database.table.assert_not_called()
        database.rpc.assert_called_once()
        name,args=database.rpc.call_args.args
        self.assertEqual(name,'mbop_record_purchase_condition_lookup')
        self.assertEqual(args['p_condition'],'new')
        self.assertEqual(args['p_expected_raw'],row['raw_import_json'])
        self.assertEqual(row['unit_cost'],12.34)
        self.assertEqual(row['quantity'],4)

    def test_receiving_correction_survives_sync_and_replay(self):
        evidence={'source':'operator_receiving','condition':'used_good','observed_at':'2026-12-27T10:00:00Z'}
        existing={'condition':'used_good','raw_import_json':{'mbop_receiving_condition':evidence}}
        tx=ET.fromstring('<Transaction><TransactionID>42</TransactionID><Item><ItemID>298485678151</ItemID><ConditionID>1000</ConditionID></Item></Transaction>')
        with patch.object(sync,'transaction_with_listing_images',return_value={}):
            for _ in range(2):
                payload=sync.build_item_payload(transaction=tx,purchase_id='synthetic',tracking={},dates={},import_batch_id='synthetic',access_token='test',existing_item=existing,calculated_unit_cost=17)
                self.assertEqual(payload['condition'],'used_good')
                self.assertEqual(payload['raw_import_json']['mbop_receiving_condition'],evidence)
                existing=payload

    def test_refund_adjusted_payload_is_fifo_source_cost(self):
        from integrations import apply_ebay_purchase_fifo_cogs as fifo
        transactions = [ET.fromstring(f'<Transaction><QuantityPurchased>1</QuantityPurchased><TransactionPrice>{price}</TransactionPrice><Item><Title>Game PS4</Title></Item></Transaction>') for price in (20, 30)]
        order = ET.fromstring('<Order><PaymentAmount>50</PaymentAmount><RefundAmount>-5</RefundAmount></Order>')
        costs = sync.transaction_unit_costs(order, transactions)
        rows = []
        for index, (transaction, cost) in enumerate(zip(transactions, costs)):
            payload = sync.build_item_payload(transaction=transaction, purchase_id='purchase',
                tracking={}, dates={}, import_batch_id='batch', access_token='test',
                existing_item={'system': 'PS 4', 'asin': 'B000000001'}, calculated_unit_cost=cost)
            self.assertEqual(payload['unit_cost'], [18, 27][index])
            rows.append({**payload, 'item_id': str(index), 'order_date': '2026-09-01', 'supplier': 'eBay', 'supplier_order_id': 'order'})
        with patch.object(fifo, 'fetch_all', return_value=rows), patch.object(fifo, 'fetch_excluded_purchase_item_ids', return_value=set()):
            lots = fifo.fetch_source_lots(object())
        self.assertEqual([lot.unit_cost for lot in lots], [sync.Decimal('18'), sync.Decimal('27')])

    def refund_costs(self, lines, refund, payment="100.00"):
        order = ET.fromstring(f"<Order><PaymentAmount>{payment}</PaymentAmount><RefundAmount>-{refund}</RefundAmount></Order>")
        transactions = [ET.fromstring(
            f'<Transaction><QuantityPurchased>{qty}</QuantityPurchased>'
            f'<TransactionPrice currencyID="USD">{price}</TransactionPrice>'
            f'<ActualShippingCost>{shipping}</ActualShippingCost></Transaction>'
        ) for qty, price, shipping in lines]
        return sync.transaction_unit_costs(order, transactions)

    def test_partial_order_refund_is_proportional_to_merchandise(self):
        self.assertEqual(self.refund_costs([(1, 20, 0), (1, 30, 0)], 5), [18, 27])

    def test_shipping_does_not_change_refund_weights(self):
        self.assertEqual(self.refund_costs([(1, 20, 10), (1, 30, 0)], 5), [28, 27])

    def test_refund_weights_include_quantity_and_return_per_unit_cost(self):
        self.assertEqual(self.refund_costs([(2, 20, 0), (1, 30, 0)], 7), [18, 27])

    def test_repeated_refund_calculation_does_not_subtract_twice(self):
        for _ in range(2):
            self.assertEqual(self.refund_costs([(1, 20, 0), (1, 30, 0)], 5), [18, 27])

    def test_existing_per_unit_cent_rounding_is_retained(self):
        self.assertEqual(self.refund_costs([(1, 20, 0), (1, 30, 0)], 1.01), [19.60, 29.39])

    def test_invalid_refund_does_not_create_negative_cost(self):
        with self.assertRaises(ValueError):
            self.refund_costs([(1, 20, 0), (1, 30, 0)], 60)

    def test_single_transaction_multi_unit_refund_still_uses_net_payment(self):
        self.assertEqual(self.refund_costs([(2, 20, 0)], 10, payment="40"), [15])

    def test_transaction_unit_costs_handles_missing_payment_and_refund_totals(self):
        order = ET.fromstring("<Order />")
        transaction = ET.fromstring(
            """
            <Transaction>
              <QuantityPurchased>1</QuantityPurchased>
              <TransactionPrice currencyID="USD">19.99</TransactionPrice>
              <ActualShippingCost currencyID="USD">4.50</ActualShippingCost>
              <ActualHandlingCost currencyID="USD">0.00</ActualHandlingCost>
            </Transaction>
            """,
        )

        self.assertEqual(sync.transaction_unit_costs(order, [transaction]), [24.49])

    def test_order_payment_and_refund_totals_default_to_decimal_zero(self):
        order = ET.fromstring("<Order />")

        self.assertEqual(sync.order_payment_total(order), sync.Decimal("0.00"))
        self.assertEqual(sync.order_refund_total(order), sync.Decimal("0.00"))

    def test_cancel_status_marks_order_cancelled_before_refund_confirmation(self):
        order = ET.fromstring(
            """
            <Order>
              <OrderStatus>Completed</OrderStatus>
              <CancelStatus>CancelPending</CancelStatus>
              <AmountPaid>12.48</AmountPaid>
              <MonetaryDetails>
                <Payments>
                  <Payment>
                    <PaymentAmount>12.48</PaymentAmount>
                  </Payment>
                </Payments>
              </MonetaryDetails>
            </Order>
            """,
        )

        self.assertTrue(sync.order_is_cancelled_or_refunded(order))

    def test_cancelled_order_with_tracking_is_not_skipped_before_status_update(self):
        order = ET.fromstring(
            """
            <Order>
              <OrderID>07-14983-88088</OrderID>
              <OrderStatus>Cancelled</OrderStatus>
              <CancelStatus>CancelClosedWithRefund</CancelStatus>
              <AmountPaid>0.0</AmountPaid>
              <CreatedTime>2026-08-02T20:07:07.000Z</CreatedTime>
              <MonetaryDetails>
                <Payments>
                  <Payment>
                    <PaymentAmount>12.48</PaymentAmount>
                  </Payment>
                </Payments>
                <Refunds>
                  <Refund>
                    <RefundAmount>-12.48</RefundAmount>
                  </Refund>
                </Refunds>
              </MonetaryDetails>
              <TransactionArray>
                <Transaction>
                  <TransactionID>10087917895407</TransactionID>
                  <OrderLineItemID>137408517550-10087917895407</OrderLineItemID>
                  <QuantityPurchased>1</QuantityPurchased>
                  <TransactionPrice>7.00</TransactionPrice>
                  <ActualShippingCost>5.48</ActualShippingCost>
                  <ActualHandlingCost>0.00</ActualHandlingCost>
                  <Item>
                    <ItemID>137408517550</ItemID>
                    <Title>Star Wars Battlefront - Microsoft Xbox One</Title>
                  </Item>
                  <ShippingDetails>
                    <ShipmentTrackingDetails>
                      <ShipmentTrackingNumber>9400108106244392775893</ShipmentTrackingNumber>
                      <ShippingCarrierUsed>USPS</ShippingCarrierUsed>
                    </ShipmentTrackingDetails>
                  </ShippingDetails>
                </Transaction>
              </TransactionArray>
            </Order>
            """,
        )

        original_get_existing = sync.get_existing_purchase_for_order
        original_upsert_shipment = sync.upsert_inbound_shipment
        original_get_items = sync.get_existing_purchase_items
        original_get_details = sync.get_browse_item_details
        original_link = sync.link_shipment_item
        original_has_all_tracking = sync.purchase_has_all_tracking
        original_supabase = sync.supabase

        class TableStub:
            def __init__(self):
                self.updated_payload = None

            def update(self, payload):
                self.updated_payload = payload
                return self

            def eq(self, *_args):
                return self

            def execute(self):
                return type("Response", (), {"data": []})()

        class SupabaseStub:
            def __init__(self):
                self.purchase_items = TableStub()
                self.purchases = TableStub()

            def table(self, name):
                return getattr(self, name)

        stub = SupabaseStub()

        try:
            sync.get_existing_purchase_for_order = lambda *_args: {"purchase_id": "purchase-1"}
            sync.upsert_inbound_shipment = lambda **_kwargs: None
            sync.get_existing_purchase_items = lambda _purchase_id: [
                {
                    "item_id": "item-1",
                    "supplier_sku": "137408517550-10087917895407",
                    "current_status": "awaiting_carrier_scan",
                    "manual_title_override": False,
                    "manual_unit_cost_override": False,
                    "manual_split_child": False,
                }
            ]
            sync.get_browse_item_details = lambda *_args: None
            sync.link_shipment_item = lambda **_kwargs: None
            sync.purchase_has_all_tracking = lambda *_args: True
            sync.supabase = stub

            result = sync.upsert_purchase(order, "batch-1", "token")
        finally:
            sync.get_existing_purchase_for_order = original_get_existing
            sync.upsert_inbound_shipment = original_upsert_shipment
            sync.get_existing_purchase_items = original_get_items
            sync.get_browse_item_details = original_get_details
            sync.link_shipment_item = original_link
            sync.purchase_has_all_tracking = original_has_all_tracking
            sync.supabase = original_supabase

        self.assertEqual(result, "updated")
        self.assertEqual(stub.purchase_items.updated_payload["current_status"], "cancelled")


if __name__ == "__main__":
    unittest.main()
