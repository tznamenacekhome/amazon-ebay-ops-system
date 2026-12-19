"""Actual __main__ CLI in a subprocess; all external boundaries are isolated."""
import contextlib
import json
import runpy
import sys
from pathlib import Path
from unittest.mock import Mock,patch

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'integrations'),str(ROOT/'tests')]
import ebay_listing_evidence as evidence
import ebay_sourcing_search as imported
from ebay_provider_errors import EbayTransientError
from ebay_browse_budget import EbayQuotaPaused
from test_ebay_listing_evidence import payload
from test_ebay_sourcing_search import settings
from test_catalog_listing_recovery import fixture

mode=sys.argv[1]
seeds,db=fixture();seeds=seeds[:1]
seeds[0].update(sourcing_run_id='run',amazon_title='Dead or Alive 5 PS3',source_mode='3_catalog_remaining')
if mode=='saved-diagnostic':
    from sourcing_catalog_recovery import checkpoint
    db.rows['sourcing_coverage_cycle_items'][0]['discovery_completed_at']='2000-01-01T00:00:00Z'
    checkpoint(db,'run','cycle1','saved',status='pending',query='retained',summary_json={'itemId':'saved'},
        next_retry_at='2099-01-01T08:00:00Z',diagnostics={'classification':'incomplete_evidence','reason':'missing_evidence'})
gate=Mock();gate.app='test';gate.cached.return_value=None
router=evidence.ListingRouter('test',settings(),gate=gate)
if mode=='capacity':
    gate.reserve.side_effect=EbayQuotaPaused('protected_operational_capacity','2099-01-01T08:00:00Z')
elif mode=='systemic':
    router.trading=Mock(side_effect=EbayTransientError('Simulated transport failure'))
    router.browse=Mock(side_effect=EbayTransientError('Simulated provider failure'))
else:
    item=payload();item.pop('estimatedAvailabilities',None)
    router.trading=Mock(return_value=item);router.browse=Mock(return_value=(item,{'detail_call_count':1}))

def trace(frame,event,arg):
    if event=='call' and frame.f_code.co_name=='main' and frame.f_code.co_filename.endswith('ebay_sourcing_search.py'):
        frame.f_globals.update(get_supabase_client=lambda:db,fetch_settings=lambda _:settings(),
            get_access_token=lambda:'test',fetch_seeds=lambda *a:seeds)
        sys.settrace(None)
    return trace

with contextlib.ExitStack() as stack:
    for name,kwargs in [
        ('score_sourcing_opportunities.fetch_keepa_price_context_by_asin',{'return_value':{}}),
        ('score_sourcing_opportunities.fetch_matching_context',{'return_value':{}}),
        ('sourcing_platform_policy.platform_eligibility',{'return_value':{'result':'pass'}}),
        ('requests.get',{'side_effect':AssertionError('Unexpected live network')}),
        ('requests.post',{'side_effect':AssertionError('Unexpected live network')}),
        ('ebay_listing_evidence.router_for',{'return_value':router}),
        ('ebay_sourcing_search.search_queries_for_seed',{'return_value':['fixture']}),
        ('ebay_sourcing_search.search_ebay',{'return_value':([payload()],{'search_call_count':1})}),
        ('ebay_sourcing_search.candidate_decision',{'return_value':{}}),
        ('ebay_sourcing_search.should_reject_summary',{'return_value':False}),
        ('ebay_sourcing_search.detail_plan_for_candidate',{'return_value':{'required':True,'fields_missing_before':[]}}),
    ]:stack.enter_context(patch(name,**kwargs))
    stack.enter_context(patch.dict('os.environ',{'MBOP_EBAY_TRADING_ENRICHMENT':'true'}))
    sys.argv=[str(ROOT/'integrations/ebay_sourcing_search.py'),'--run-id','run']
    sys.settrace(trace)
    try:
        runpy.run_path(sys.argv[0],run_name='__main__')
    except SystemExit as exit:
        if exit.code:raise
    finally:sys.settrace(None)
summary=db.updates[-1][1]['raw_summary_json']['ebay_search']
assert summary['diagnostics'],summary
assert db.rows['sourcing_catalog_listing_work'][0]['status']=='pending'
print('PROBE '+json.dumps({'classification':mode,'checkpoint':bool(db.rows['sourcing_catalog_listing_work'])}))
