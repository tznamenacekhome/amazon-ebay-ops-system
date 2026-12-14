import contextlib
import io
import json
import os
from pathlib import Path
import runpy
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'integrations'))
from ebay_browse_budget import EbayQuotaPaused


class RecoveryPlanTests(unittest.TestCase):
    def test_explicit_pairs_are_validated_deduplicated_and_bounded(self):
        script=runpy.run_path(str(ROOT/'scripts/recover-sourcing-miss-examples.py'))
        targets=script['recovery_targets']
        self.assertEqual(script['TARGETS'],targets(None))
        self.assertEqual([('B072QG6SWN','164189861018')],targets(['b072qg6swn:164189861018']*2))
        for value in ['B072QG6SWN:bad','ASIN:164189861018','B072QG6SWN:164189861018:extra']:
            with self.assertRaises(ValueError):targets([value])
        with self.assertRaises(ValueError):targets([f'B072QG6SWN:{164189861000+i}' for i in range(11)])

    def test_plan_has_no_provider_or_workflow_writes_and_capacity_pause_precedes_writes(self):
        script=runpy.run_path(str(ROOT/'scripts/recover-sourcing-miss-examples.py'))
        writes=[];leases=[]
        class Query:
            def select(self,*args):return self
            def eq(self,*args):return self
            def order(self,*args,**kwargs):return self
            def limit(self,*args):return self
            def execute(self):return SimpleNamespace(data=[{'asin':'ASIN','amazon_title':'Game','coverage_cycle_id':'cycle'}])
            def insert(self,*args):writes.append(args);raise AssertionError('Workflow write before quota admission')
        class DB:
            def table(self,name):return Query()
            def rpc(self,name,args):
                self.assert_lease(name,args)
                return SimpleNamespace(execute=lambda:SimpleNamespace(data=True))
            def assert_lease(self,name,args):
                assert name=='catalog_executor_lease';leases.append(args['p_action'])
        class PausedBudget:
            def __init__(self,*args,**kwargs):pass
            def reserve(self,*args,**kwargs):raise EbayQuotaPaused('protected_operational_capacity')
        with tempfile.TemporaryDirectory() as directory:
            with patch.dict(os.environ,{'SUPABASE_URL':'https://froeucjkcepuhgwisped.supabase.co'}), \
                 patch('sourcing_common.get_supabase_client',return_value=DB()), \
                 patch('sourcing_common.fetch_settings',return_value=SimpleNamespace()), \
                 patch('sourcing_database_guard.wait_for_database'), \
                 patch('ebay_browse_budget.BrowseBudget',PausedBudget), \
                 patch('ebay_sourcing_search.get_access_token',side_effect=AssertionError('No token request before admission')):
                with patch.object(sys,'argv',['recovery','--output',directory]),contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(0,script['main']())
                self.assertFalse(writes);self.assertFalse(leases)
                with patch.object(sys,'argv',['recovery','--apply','--output',directory]),contextlib.redirect_stdout(io.StringIO()):
                    with self.assertRaises(EbayQuotaPaused):script['main']()
                self.assertFalse(writes)
                self.assertEqual(['claim','release'],leases)
                receipt=json.loads((Path(directory)/'receipt.json').read_text())
                self.assertEqual('paused',receipt['status'])
                self.assertNotIn('run_created',receipt)


if __name__=='__main__':unittest.main()
