import unittest
from decimal import Decimal
from integrations.sale_cost_identity_review import review_identity,review_cost_basis,complete_quantity_group
class SaleCostIdentity(unittest.TestCase):
 def setUp(self):
  self.item=dict(amazon_order_id='ORDER',seller_sku='SKU',asin='ASIN',quantity_shipped=1)
  self.row={'Order ID':'ORDER','MSKU':'SKU','ASIN':'ASIN','Quantity Shipped':'1','Buy Cost':'(12.34)'}
 def test_cost_disagreement_does_not_destroy_exact_identity(self):
  self.assertEqual(review_identity(self.item,[self.row])['identity'],'exact');r=review_cost_basis('9.99','9.99','(12.34)');self.assertEqual(r['status'],'recognized_consumption_agree_export_differs');self.assertEqual(r['recognized'],Decimal('9.99'))
 def test_one_cent_difference_remains_explicit(self):
  self.assertEqual(review_cost_basis('12.35','12.35','(12.34)')['status'],'one_cent_basis_difference')
 def test_distinct_quantity_siblings_are_complete_not_ambiguous(self):
  other=dict(self.row,**{'Quantity Shipped':'2','Buy Cost':'(24.68)'})
  self.assertTrue(complete_quantity_group([self.item,dict(self.item,quantity_shipped=2)],[self.row,other]));self.assertEqual(review_identity(self.item,[self.row,other])['identity'],'exact')
 def test_duplicate_identity_and_partial_group_stay_pending(self):
  self.assertEqual(review_identity(self.item,[self.row,dict(self.row)])['identity'],'ambiguous_same_quantity');self.assertFalse(complete_quantity_group([dict(self.item,quantity_shipped=2)],[self.row]))
 def test_quoted_sku_needs_review_and_cannot_hide_real_quoted_variant(self):
  item=dict(self.item,seller_sku='0123');row=dict(self.row,MSKU='"0123"');self.assertEqual(review_identity(item,[row])['identity'],'missing');self.assertEqual(review_identity(item,[row],reviewed_leading_zero_wrapper=True)['identity'],'exact');self.assertEqual(review_identity(item,[row],reviewed_leading_zero_wrapper=True,quoted_variant_exists=True)['identity'],'missing')
 def test_missing_and_nonfinite_money_fail_closed(self):
  self.assertEqual(review_cost_basis(None,None,'(12.34)')['status'],'missing_monetary_evidence')
  with self.assertRaises(ValueError):review_cost_basis('NaN','1','1')
if __name__=='__main__':unittest.main()
