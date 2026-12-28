import copy, datetime as dt, sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from integrations.inventorylab_sale_cost_evidence import review_dates,match_exact_group,line_cost,REPORT_SOURCE,reported_refund_identity
class EvidenceTests(unittest.TestCase):
 def setUp(self):
  self.order=dict(amazon_order_id="order",purchase_date="2024-07-01T23:00:00+00:00",source=REPORT_SOURCE,raw_order_json={"purchase-date":"2024-07-01T23:00:00+00:00"},fulfillment_channel="Amazon",is_replacement_order=False)
  self.row={"Order ID":"order","MSKU":"sku","ASIN":"asin","Quantity Shipped":"2","Buy Cost":"(20.50)","Order Placed":"7/3/2024 2:00:00 AM","Order Shipped":"7/3/2024 2:00:00 AM","Date Posted":"7/3/2024 2:00:00 AM"}
  self.item=dict(amazon_order_id="order",amazon_order_item_id="item",seller_sku="sku",asin="asin",quantity_ordered=2,quantity_shipped=2,raw_order_item_json={"item-status":"Shipped"})
  self.export=dict(row=self.row,line=2,file_sha256="a"*64,channel="FBA")
 def dates(self):return review_dates(self.order,self.row,reviewed_collapsed_accounting_basis=True,exported_at=dt.datetime(2026,12,27,tzinfo=dt.timezone.utc))
 def test_collapsed_accounting_dates_preserved(self):
  before=copy.deepcopy(self.order);r=self.dates();self.assertEqual(r["canonical_purchase_date"],before["purchase_date"]);self.assertEqual(self.order,before);self.assertIn("accounting",r["basis"])
 def test_review_required(self):
  with self.assertRaises(ValueError):review_dates(self.order,self.row,exported_at=dt.datetime.now(dt.timezone.utc))
 def test_unexplained_dates_and_raw_conflict_rejected(self):
  self.row["Date Posted"]="7/4/2024 2:00:00 AM"
  with self.assertRaises(ValueError):self.dates()
  self.row["Date Posted"]=self.row["Order Placed"];self.order["raw_order_json"]["purchase-date"]="2024-07-02T23:00:00+00:00"
  with self.assertRaises(ValueError):self.dates()
 def test_before_purchase_and_future_rejected(self):
  for date in ["6/1/2024 2:00:00 AM","7/1/2027 2:00:00 AM"]:
   for k in ["Order Placed","Order Shipped","Date Posted"]:self.row[k]=date
   with self.assertRaises(ValueError):self.dates()
 def test_pacific_summer_and_winter_exact(self):
  for purchase,local in [("2024-07-01T23:00:00+00:00","7/1/2024 4:00:00 PM"),("2024-12-01T23:00:00+00:00","12/1/2024 3:00:00 PM")]:
   self.order["purchase_date"]=purchase;self.row["Order Placed"]=local;self.assertEqual(self.dates()["basis"],"exact_pacific_purchase_timestamp")
 def test_line_total_not_multiplied(self):
  pairs=match_exact_group(self.order,[self.item],[self.export]);self.assertEqual(line_cost(pairs[0][1]["row"]),20.50)
 def test_canceled_zero_sibling_excluded(self):
  canceled=copy.deepcopy(self.item);canceled.update(amazon_order_item_id="canceled",quantity_ordered=0,quantity_shipped=0,raw_order_item_json={"item-status":"Cancelled"});self.assertEqual(len(match_exact_group(self.order,[canceled,self.item],[self.export])),1)
 def test_unique_quantity_split(self):
  second=copy.deepcopy(self.item);second.update(amazon_order_item_id="second",quantity_ordered=1,quantity_shipped=1);e=copy.deepcopy(self.export);e["line"]=3;e["row"].update({"Quantity Shipped":"1","Buy Cost":"(10.25)"});self.assertEqual(len(match_exact_group(self.order,[self.item,second],[self.export,e])),2)
 def test_identity_quantity_channel_positive_cost_fail_closed(self):
  for field,value in [("ASIN","wrong"),("MSKU","wrong"),("Quantity Shipped","3"),("Buy Cost","0")]:
   e=copy.deepcopy(self.export);e["row"][field]=value
   with self.assertRaises(ValueError):match_exact_group(self.order,[self.item],[e])
  e=copy.deepcopy(self.export);e["channel"]="MFN"
  with self.assertRaises(ValueError):match_exact_group(self.order,[self.item],[e])
  with self.assertRaises(ValueError):match_exact_group(self.order,[self.item],[self.export],positive_item_ids=["item"])
 def test_identical_quantities_require_equal_cost_and_unique_source(self):
  second=copy.deepcopy(self.item);second["amazon_order_item_id"]="second";e=copy.deepcopy(self.export);e["line"]=3
  self.assertEqual(len(match_exact_group(self.order,[self.item,second],[self.export,e])),2)
  e["row"]["Buy Cost"]="(30.00)"
  with self.assertRaises(ValueError):match_exact_group(self.order,[self.item,second],[self.export,e])
  with self.assertRaises(ValueError):match_exact_group(self.order,[self.item,second],[self.export,self.export])
 def test_reviewed_leading_zero_quote_wrapper_preserves_source(self):
  self.item['seller_sku']='0SKU';self.row['MSKU']='"0SKU"';before=copy.deepcopy(self.row)
  with self.assertRaises(ValueError):match_exact_group(self.order,[self.item],[self.export])
  self.assertEqual(len(match_exact_group(self.order,[self.item],[self.export],reviewed_leading_zero_wrapper=True)),1)
  self.assertEqual(self.row,before)
  with self.assertRaises(ValueError):match_exact_group(self.order,[self.item],[self.export],reviewed_leading_zero_wrapper=True,quoted_variant_exists=True)
 def test_quote_wrapper_not_arbitrary_identity_normalization(self):
  for canonical,source in [('sku','"sku"'),('0SKU','""0SKU""'),('0SKU','"0sku"'),('0SKU',' "0SKU"'),('0SKU','"0SKU" '),('0S"KU','"0S"KU"')]:
   self.item['seller_sku']=canonical;self.row['MSKU']=source
   with self.assertRaises(ValueError):match_exact_group(self.order,[self.item],[self.export],reviewed_leading_zero_wrapper=True)
 def test_literal_quoted_canonical_identity_not_stripped(self):
  self.item['seller_sku']='"sku"';self.row['MSKU']='"sku"';self.assertEqual(len(match_exact_group(self.order,[self.item],[self.export])),1)
 def test_partial_refund_identity_ignores_only_explicit_canceled_zero(self):
  canceled=copy.deepcopy(self.item);canceled.update(amazon_order_item_id='canceled',quantity_ordered=0,quantity_shipped=0,raw_order_item_json={'item-status':'Cancelled'})
  self.assertEqual(reported_refund_identity([canceled,self.item],1),self.item)
  canceled['raw_order_item_json']={};self.assertIsNone(reported_refund_identity([canceled,self.item],1))
 def test_refund_overage_and_placeholder_identity_quarantined(self):
  self.assertIsNone(reported_refund_identity([self.item],3));self.item['amazon_order_item_id']='0';self.assertIsNone(reported_refund_identity([self.item],1))
if __name__=="__main__":unittest.main()
