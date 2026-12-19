"""Read-only VIP pilot adapter around MBOP's existing matching and economics."""
import argparse
import collections
import datetime as dt
import json
import logging
import time
from decimal import Decimal
from pathlib import Path
import sys


from sourcing_common import get_supabase_client, fetch_settings
from wholesale_repository import WholesaleRepository
from wholesale_enrichment import WholesaleEnrichmentService, parse_time
from amazon_spapi_client import AmazonSPAPIClient
from amazon_sync_catalog_items import normalize_catalog_item
from keepa_client import KeepaClient
from keepa_sync_products import build_snapshot_row, token_cost_from_payload
from amazon_sync_fee_estimates import build_fee_estimate_row, fee_request
from wholesale_evaluate_opportunities import keepa_current_price_context, money_from_cents, fee_evidence
from wholesale_economics import EconomicsInput, evaluate_economics
from sourcing_platform_policy import platform_eligibility

def now(): return dt.datetime.now(dt.UTC).isoformat()

class ReadOnlyQuery:
    def __init__(self, query): self.query=query
    def __getattr__(self, name):
        if name in {'insert','upsert','update','delete','rpc'}:
            raise RuntimeError('Pilot database writes are disabled')
        method=getattr(self.query,name)
        if not callable(method): return method
        def call(*args,**kwargs):
            result=method(*args,**kwargs)
            return result if name=='execute' else ReadOnlyQuery(result)
        return call

class ReadOnlyClient:
    def __init__(self, client): self.client=client
    def table(self, name): return ReadOnlyQuery(self.client.table(name))
    def rpc(self,*args,**kwargs): raise RuntimeError('Pilot database RPCs are disabled')

class LocalRepository(WholesaleRepository):
    def __init__(self, client, products, state):
        super().__init__(client)
        self.products=products; self.state=state
        for k in ['searches','catalog','eligibility','candidates','match_states','results','keepa','fees']:
            self.state.setdefault(k,{})
    def get_product(self,pid): return self.products[pid]
    def get_matching_detail(self,pid,market):
        return {'product':self.products[pid],'match_state':self.state['match_states'].get(pid),
                'candidates':self.state['candidates'].get(pid,[])}
    def active_product_classification(self,pid): return None
    def set_product_classification(self,*args): return {}
    def fresh_search(self,pid,market,kind,fingerprint):
        key=market+':'+fingerprint
        if key in self.state['searches']: return self.state['searches'][key]
        rows=(self.client.table('wholesale_catalog_searches').select('*').eq('marketplace_id',market)
            .eq('query_fingerprint',fingerprint).gt('expires_at',now()).limit(1).execute().data or [])
        if rows:self.state['searches'][key]=rows[0];return rows[0]
    def save_search(self,row): self.state['searches'][row['marketplace_id']+':'+row['query_fingerprint']]=row
    def catalog_snapshots(self,asins):
        missing=[a for a in asins if a not in self.state['catalog']]
        if missing:self.state['catalog'].update(super().catalog_snapshots(missing))
        return {a:self.state['catalog'][a] for a in asins if a in self.state['catalog']}
    def save_catalog_snapshot(self,row):self.state['catalog'][row['asin']]=row
    def fresh_eligibility(self,seller,market,asins,condition_type='new_new'):
        missing=[a for a in asins if a not in self.state['eligibility']]
        if missing:self.state['eligibility'].update(super().fresh_eligibility(seller,market,missing))
        return {a:self.state['eligibility'][a] for a in asins if a in self.state['eligibility']}
    def save_eligibility(self,row):self.state['eligibility'][row['asin']]=row
    def replace_candidates(self,pid,market,rows):
        for r in rows:r['candidate_id']=r['asin']
        self.state['candidates'][pid]=rows;return rows
    def upsert_match_state(self,row):self.state['match_states'][row['supplier_product_id']]=row;return row
    def ensure_opportunity(self,*args):return {}

class Service(WholesaleEnrichmentService):
    def _search(self,*args,**kwargs):
        if len(kwargs.get('keywords') or [])>20:
            # Bound only discovery; full supplier identity still gates compatibility.
            args=list(args)
            context=dict(kwargs.get('query_context') or {})
            context['pilot_original_query']=args[2]
            platform=str(context.get('platform_term') or '').split()
            keywords=kwargs['keywords'][:20-len(platform)]+platform
            args[2]=' '.join(keywords)
            context['pilot_keyword_limit']=20
            kwargs.update(keywords=keywords,query_context=context)
        items=super()._search(*args,**kwargs)
        for item in items:
            if item.get('attributes') or item.get('summaries'):
                self.repository.save_catalog_snapshot(normalize_catalog_item(item['asin'],item,self.marketplace_id))
        return items

class PacedAmazon:
    def __init__(self):self.inner=AmazonSPAPIClient.from_env();self.config=self.inner.config;self.calls=collections.Counter()
    def __getattr__(self,name):
        method=getattr(self.inner,name)
        def call(*args,**kwargs):
            time.sleep(0.6 if name!='get_my_fees_estimate_for_asin' else 1.1)
            self.calls[name]+=1
            return method(*args,**kwargs)
        return call

def save(path,state):
    tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(state,default=str),encoding='utf-8')
    for attempt in range(8):
        try:
            tmp.replace(path)
            return
        except PermissionError:
            if attempt==7:raise
            time.sleep(0.1*(attempt+1))

def main():
    p=argparse.ArgumentParser();p.add_argument('--limit',type=int,default=455);p.add_argument('--retry-errors',action='store_true');p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    root=args.output;root.mkdir(parents=True,exist_ok=True)
    path=root/'state.json';state=json.loads(path.read_text()) if path.exists() else {}
    if args.retry_errors:
        state['results']={k:v for k,v in state.get('results',{}).items() if v.get('status')!='error'}
    rows=json.loads(args.input.read_text(encoding='utf-8'))
    candidates=[r for r in rows if r['status']!='excluded_digital']
    state['expected_candidates']=len(candidates)
    products={r['product_id']:{'supplier_product_id':r['product_id'],'raw_title':r['game_title'],
        'raw_system':r['system'],'normalized_identifier':r.get('upc') or None,'latest_observation':{}} for r in candidates}
    db=ReadOnlyClient(get_supabase_client());repo=LocalRepository(db,products,state);amazon=PacedAmazon()
    service=Service(repo,amazon,seller_id=amazon.config.seller_id,marketplace_id=amazon.config.marketplace_id)
    processed=0
    for r in candidates:
        pid=r['product_id']
        if pid in state['results']:continue
        if processed>=args.limit:break
        try:
            result=service.enrich_product(pid)
        except Exception as e:
            result={'status':'error','selected_asin':None,'error_type':type(e).__name__,
                'error_message':str(e)[:200] if isinstance(e,(ValueError,KeyError)) else None}
        state['results'][pid]=result;processed+=1
        state['last_updated']=now();state['last_api_calls']=dict(amazon.calls)
        save(path,state)
        print(json.dumps({'done':len(state['results']),'status':result['status'],'asin':result.get('selected_asin'),'calls':sum(amazon.calls.values())}),flush=True)
        recent=list(state['results'].values())[-3:]
        if len(recent)==3 and all(x.get('status')=='error' for x in recent):
            print('STOP: three consecutive provider errors',flush=True);break
    report={'processed':len(state['results']),'statuses':dict(collections.Counter(r['status'] for r in state['results'].values())),'economics':sum('economics' in r for r in state['results'].values()),'keepa_tokens_used':state.get('keepa_tokens_used',0),'database_writes':0,'amazon_calls_this_run':dict(amazon.calls)}
    (root/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report),flush=True)

if __name__=='__main__':
    logging.basicConfig(level=logging.ERROR)
    main()
