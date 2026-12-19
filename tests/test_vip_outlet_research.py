import unittest
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'integrations'))
from vip_outlet_research_export import export_rows, threshold_case, cell, HEADERS, shortlist_rows
from vip_outlet_research import ReadOnlyClient
from vip_outlet_research import Service, WholesaleEnrichmentService
from unittest.mock import patch
import tempfile
from pathlib import Path
from vip_outlet_research import save

class ExportTests(unittest.TestCase):
    def test_checkpoint_recovers_from_transient_windows_file_lock(self):
        original=Path.replace
        calls=[]
        def replace(path,target):
            calls.append(target)
            if len(calls)==1:raise PermissionError('temporary file lock')
            return original(path,target)
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'state.json'
            with patch.object(Path,'replace',replace),patch('vip_outlet_research.time.sleep'):
                save(path,{'processed':455})
            self.assertIn('455',path.read_text())
            self.assertEqual(len(calls),2)
    def test_thresholds_require_all_evidence(self):
        self.assertEqual(threshold_case({},30,{}),'unknown')
        self.assertEqual(threshold_case({'complete':True},30,{}),'unknown')
    def test_threshold_roi_is_percent(self):
        limits={'min_amazon_price':20.99,'min_profit_dollars':5,'min_roi_percent':40}
        self.assertEqual(threshold_case({'complete':True,'profit':8,'roi':.4},30,limits),'pass')
        self.assertEqual(threshold_case({'complete':True,'profit':8,'roi':.399},30,limits),'fail')
        self.assertEqual(threshold_case({'complete':True,'profit':4,'roi':.8},30,limits),'fail')
    def test_missing_supplier_platform_never_exports_approved_asin(self):
        src={'status':'research_candidate_needs_detail_verification','product_id':'1',
             'system':'','raw_title':'Unknown game','price':'5','url':'https://vipoutlet.com/x'}
        rows=export_rows([src],{'results':{'1':{'status':'matched','selected_asin':'B000000001'}}})
        self.assertEqual(len(rows[0]),len(HEADERS))
        self.assertIsNone(rows[0][5]);self.assertEqual(rows[0][4],'identity_review_missing_platform')
    def test_digital_excluded(self):
        self.assertEqual(export_rows([{'status':'excluded_digital'}],{}),[])
    def test_literal_cells_preserve_strings(self):
        self.assertEqual(cell('=unsafe')['userEnteredValue'],{'stringValue':'=unsafe'})
        self.assertEqual(cell('001234')['userEnteredValue'],{'stringValue':'001234'})
        self.assertEqual(cell(False)['userEnteredValue'],{'boolValue':False})
        self.assertEqual(cell(None),{})
    def test_database_guard_rejects_mutations_and_rpc(self):
        class Fake:
            def table(self,name):return self
            def select(self,*args):return self
            def eq(self,*args):return self
            def execute(self):return 'read'
        db=ReadOnlyClient(Fake())
        self.assertEqual(db.table('x').select('*').eq('asin','x').execute(),'read')
        for name in ['insert','upsert','update','delete']:
            with self.assertRaises(RuntimeError):getattr(db.table('x'),name)({})
        with self.assertRaises(RuntimeError):db.rpc('write')
    def test_long_search_preserves_platform_and_full_identity(self):
        service=Service.__new__(Service)
        title=' '.join('word'+str(i) for i in range(25))
        product={'raw_title':title}
        with patch.object(WholesaleEnrichmentService,'_search',return_value=[]) as base:
            service._search(product,'title_platform',title+' PlayStation 5',
                keywords=(title+' PlayStation 5').split(),query_context={'platform_term':'PlayStation 5'})
        args,kwargs=base.call_args
        self.assertEqual(len(kwargs['keywords']),20)
        self.assertEqual(kwargs['keywords'][-2:],['PlayStation','5'])
        self.assertEqual(args[0]['raw_title'],title)
        self.assertEqual(kwargs['query_context']['pilot_original_query'],title+' PlayStation 5')
    def test_stale_profitable_prices_do_not_pass_sourcing_thresholds(self):
        src={'status':'research_candidate_needs_detail_verification','product_id':'1',
             'system':'PS 5','raw_title':'Game','price':'5','url':'https://vipoutlet.com/x'}
        state={'results':{'1':{'status':'matched','selected_asin':'B000000001',
            'keepa_is_fresh':False,'market_price':'30','avg90_price':'30',
            'economics':{'current':{'complete':True,'profit':'15','roi':'3'},
                         'avg90':{'complete':True,'profit':'15','roi':'3'}}}},
            'sourcing_thresholds':{'min_amazon_price':20.99,'min_profit_dollars':5,'min_roi_percent':40}}
        row=export_rows([src],state)[0]
        self.assertEqual(row[26],'stale_estimate')
        self.assertEqual(row[20:22],['unknown','unknown'])
        self.assertEqual(shortlist_rows([row]),[])
    def test_empty_offer_check_holds_current_quote(self):
        src={'status':'research_candidate_needs_detail_verification','product_id':'1',
             'system':'PS 5','raw_title':'Game','price':'5','url':'https://vipoutlet.com/x'}
        state={'results':{'1':{'status':'matched','selected_asin':'B000000001',
            'keepa_is_fresh':True,'market_price':'30','avg90_price':'30','platform_policy':{'result':'pass'},
            'economics':{'current':{'complete':True,'profit':'15','roi':'3'},
                         'avg90':{'complete':True,'profit':'15','roi':'3'}}}},
            'offer_verifications':{'B000000001':{'status':'returned','offer_count':0}},
            'sourcing_thresholds':{'min_amazon_price':20.99,'min_profit_dollars':5,'min_roi_percent':40}}
        row=export_rows([src],state)[0]
        self.assertEqual(row[20:22],['unknown','pass'])
        self.assertEqual(shortlist_rows([row])[0][12],'avg90_only')

if __name__=='__main__':unittest.main()
