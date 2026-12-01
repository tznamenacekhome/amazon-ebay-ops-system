"""Actual availability CLI entry point, isolated from production and providers."""
import runpy
import sys
from pathlib import Path
from unittest.mock import Mock,patch
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'integrations')]
from ebay_provider_errors import EbayRateLimitedError

mode=sys.argv[1]
listing=Mock(side_effect=EbayRateLimitedError('protected',reason='protected_operational_capacity',
    resource='buy.browse',retry_at='2099-01-01T08:00:00Z')) if mode=='paused' else Mock(return_value={'error':'fixture provider failure'})
def trace(frame,event,arg):
    if event=='call' and frame.f_code.co_name=='main' and frame.f_code.co_filename.endswith('refresh_sourcing_listing_availability.py'):
        frame.f_globals.update(get_supabase_client=lambda:Mock(),fetch_settings=lambda _:Mock(),
            get_access_token=lambda:'fixture',fetch_active_opportunities=lambda *a:[
                {'ebay_item_id':'123456789012','candidate_id':'fixture-1'},
                {'ebay_item_id':'123456789013','candidate_id':'fixture-2'}],fetch_listing=listing)
        sys.settrace(None)
    return trace

sys.argv=[str(ROOT/'integrations/refresh_sourcing_listing_availability.py'),'--apply','--limit','2','--pause-seconds','0']
with patch('requests.sessions.Session.request',side_effect=AssertionError('Live network forbidden in fixture')):
    sys.settrace(trace)
    try:runpy.run_path(sys.argv[0],run_name='__main__')
    finally:sys.settrace(None)
