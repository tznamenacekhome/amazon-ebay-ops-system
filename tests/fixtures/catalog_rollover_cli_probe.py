"""Execute the real parent CLI; isolate only persistence/provider boundaries."""
import contextlib
import json
import runpy
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'integrations'),str(ROOT/'tests')]
from catalog_recovery_fake import FakeDB
from test_ebay_sourcing_search import settings

db=FakeDB();rpc=db.rpc
def rpc_with_close(name,args):
    if name=='catalog_close_review_cycle':return SimpleNamespace(execute=lambda:SimpleNamespace(data=True))
    return rpc(name,args)
db.rpc=rpc_with_close
bucket={k:{'searched':0,'remaining':0} for k in ['1_recently_sold','2_purchased_not_sent','3_catalog_remaining']}
zero='zero' in sys.argv[1:]
for invocation in range(3):
    run='run'+str(invocation)
    db.rows['sourcing_runs']=[{'sourcing_run_id':run}]
    db.rows['sourcing_catalog_listing_work']=[{'cycle_item_id':'original','ebay_item_id':'retained','status':'review','diagnostics':{}}]
    current={'coverage_cycle_id':'closed'+str(invocation)}
    next_cycle={'coverage_cycle_id':'next'+str(invocation),'total_eligible_asins':1}
    pending={'cycle_item_id':'fresh'+str(invocation),'queue_position':1,'asin':'B000000001'}
    db.rows['sourcing_coverage_cycle_items']=[pending]
    calls=[]
    def fetch_pending(_db,cycle,limit,*,deferred_item_ids=None):
        if cycle==current['coverage_cycle_id'] or calls or pending['cycle_item_id'] in (deferred_item_ids or set()):return []
        return [pending]
    def child(command):calls.append(command)
    overrides={'get_supabase_client':db,'fetch_settings':settings(),'fetch_browse_quota':None,
      'quota_summary':{'remaining':0 if zero else 100},'browse_call_budget':0 if zero else 100,'wait_for_database':None,
      'refresh_budget_from_live_quota':(0,0),
      'refresh_buyer_offer_history':None,'fetch_fresh_restricted_asins':set(),
      'dismiss_open_opportunities_for_restricted_asins':0,'get_or_create_active_cycle':current,
      'recover_abandoned_searches':0,'mark_restricted_cycle_items':0,'refresh_active_cycle_queue':0,
      'create_daily_run':None,'create_batch':{'batch_id':'batch'},'insert_seed_rows':['seed'],
      'fetch_ebay_search_summary':{'offset':0,'completed_seed_ids':['seed'],'attempted_seed_ids':['seed'],'api_call_count':1},
      'score_chunk':None,'update_cycle_items_after_chunk':None,'select_unbatched_open_opportunities':[],
      'write_batch_items':None,'summarize_funnel':{},'count_rows':1,'complete_batch':None,
      'fetch_bucket_progress':bucket,'fetch_opportunity_type_counts':{}}
    def trace(frame,event,arg):
        if event=='call' and frame.f_code.co_name=='main' and frame.f_code.co_filename.endswith('run_daily_catalog_sourcing.py'):
            ns=frame.f_globals
            for name,value in overrides.items():ns[name]=lambda *a,_v=value,**kw:_v
            ns['fetch_pending_cycle_items']=fetch_pending
            ns['create_new_cycle']=lambda *a,**kw:next_cycle if not calls else None
            ns['run_python']=child
            ns['refresh_cycle_metrics']=lambda _db,cycle,**kw:dict(remaining_count=1 if cycle==current['coverage_cycle_id'] else 0,searched_count=0 if cycle==current['coverage_cycle_id'] else 1,completion_percentage=0 if cycle==current['coverage_cycle_id'] else 100)
            sys.settrace(None)
        return trace
    with patch('requests.get',side_effect=AssertionError('Live request forbidden')),patch('requests.post',side_effect=AssertionError('Live request forbidden')):
        sys.argv=[str(ROOT/'integrations/run_daily_catalog_sourcing.py'),'--run-id',run]
        sys.settrace(trace)
        try:
            runpy.run_path(sys.argv[0],run_name='__main__')
        except SystemExit as result:
            assert result.code==0,result.code
        finally:sys.settrace(None)
    assert len(calls)==(0 if zero else 1),calls
    result=db.rows['sourcing_runs'][0]
    assert result['status']=='partial',result
    assert result['raw_summary_json']['daily_catalog_sourcing']['cycles_touched'][0]['status']=='completed_with_exceptions'
print('PROBE '+json.dumps({'invocations':3,'new_search_chunks':0 if zero else 3,'retained_unresolved':True,'exit_code':0}))
