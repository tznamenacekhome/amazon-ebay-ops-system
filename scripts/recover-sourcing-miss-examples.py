"""Fresh, bounded recovery of explicit sourcing ASIN/listing pairs.

Plan-only by default. Uses normal matching, holds, offer verification, snapshots
and duplicate compaction. Never clears history or changes old opportunity rows.
"""
import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import json
import os
import re
from pathlib import Path
import sys
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'integrations'))
TARGETS = [('B0051TLAZ4','840217712935'), ('B0051TLAZ4','257741464924'), ('B004JSDQPU','128213347323')]


def recovery_targets(values):
    if not values:
        return list(TARGETS)
    targets = []
    for value in values:
        parts = value.upper().split(':')
        if len(parts) != 2 or not re.fullmatch(r'[A-Z0-9]{10}', parts[0]) or not re.fullmatch(r'\d{12}', parts[1]):
            raise ValueError('Targets must be ASIN:12-digit-eBay-item-ID')
        pair = tuple(parts)
        if pair not in targets:
            targets.append(pair)
    if len(targets) > 10:
        raise ValueError('Recovery permits at most ten explicit pairs')
    return targets


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply',action='store_true')
    parser.add_argument('--allow-protected',action='store_true',help='Only with explicit operator permission for this recovery')
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--target',action='append',help='Explicit ASIN:12-digit-eBay-item-ID; repeat for up to ten pairs. Defaults to the three audit examples.')
    args=parser.parse_args()
    targets = recovery_targets(args.target)
    from sourcing_common import get_supabase_client,fetch_settings
    from sourcing_database_guard import wait_for_database
    from ebay_browse_budget import BrowseBudget,EbayQuotaPaused
    import ebay_browse_budget
    import ebay_sourcing_search as search
    import score_sourcing_opportunities as score
    from ebay_listing_evidence import ListingRouter
    from sourcing_automatic_actions import is_duplicate_compaction
    db=get_supabase_client()
    if os.environ.get('SUPABASE_URL','').rstrip('/')!='https://froeucjkcepuhgwisped.supabase.co':
        raise RuntimeError('Unexpected project')
    os.environ.update(CLOUD_DEPLOYMENT='true',LOCAL_SYNC_ENABLED='false',MBOP_SOURCING_PHASE3='1',MBOP_EBAY_QUOTA_GUARD='true')
    wait_for_database(db,attempts=1)
    settings=fetch_settings(db)
    asins=sorted({a for a,_ in targets})
    templates={}
    for asin in asins:
        rows=db.table('sourcing_seed_asins').select('*').eq('asin',asin).order('created_at',desc=True).limit(1).execute().data
        if not rows:raise RuntimeError('Missing seed '+asin)
        templates[asin]=rows[0]
    plan={'targets':targets,'template_titles':{a:s['amazon_title'] for a,s in templates.items()},'apply':args.apply,
          'allow_protected':args.allow_protected,'provider_request_cap':10,'output':str(args.output)}
    print(json.dumps(plan),flush=True)
    if not args.apply:return 0
    args.output.mkdir(parents=True,exist_ok=True)
    receipt_path=args.output/'receipt.json'
    if receipt_path.exists():raise RuntimeError('Receipt exists; inspect it before starting another recovery')
    run=str(uuid.uuid4())
    receipt={**plan,'run_id':run,'started_at':datetime.now(timezone.utc).isoformat(),'results':[]}
    def save():receipt_path.write_text(json.dumps(receipt,indent=2),encoding='utf-8')
    save()
    class RecoveryBudget(BrowseBudget):
        requests=0
        analytics_requests=0
        def refresh(self):
            if self.analytics_requests>=2:raise EbayQuotaPaused('recovery_analytics_cap')
            self.analytics_requests+=1
            return super().refresh()
        def reserve(self,resource='buy.browse',*,peek=False,operation='detail',priority=None):
            if not peek and self.requests>=10:raise EbayQuotaPaused('recovery_call_cap',resource=resource)
            value=super().reserve(resource,peek=peek,operation=operation,priority='essential' if args.allow_protected else priority)
            if not peek:
                self.requests+=1
                self.resource_counts[resource]=self.resource_counts.get(resource,0)+1
            return value
    gate=RecoveryBudget(db,job='recover_sourcing_miss_examples.py')
    gate.resource_counts={}
    ebay_browse_budget._budget=gate
    if not db.rpc('catalog_executor_lease',{'p_owner':run,'p_action':'claim'}).execute().data:
        raise RuntimeError('Catalog executor is busy; no recovery writes performed')
    try:
        # No run/seed/candidate writes if ordinary admission is unavailable.
        gate.reserve(peek=True,operation='detail')
        token=search.get_access_token()
        db.table('sourcing_runs').insert(dict(sourcing_run_id=run,run_type='daily_catalog_sourcing',status='running',
            started_at=receipt['started_at'],settings_snapshot=asdict(settings),source_count=len(asins),
            coverage_cycle_id=next(iter(templates.values())).get('coverage_cycle_id'),
            raw_summary_json={'targeted_recovery':plan})).execute()
        receipt['run_created']=True;save()
        seed_by_asin={}
        for asin,template in templates.items():
            seed={k:v for k,v in template.items() if k not in {'seed_id','created_at','sourcing_run_id','coverage_cycle_item_id'}}
            seed.update(seed_id=str(uuid.uuid4()),sourcing_run_id=run,coverage_cycle_item_id=None)
            seed['raw_context_json']={**(seed.get('raw_context_json') or {}),'targeted_recovery':True}
            seed['raw_context_json'].pop('coverage_cycle_item_id',None)
            db.table('sourcing_seed_asins').insert(seed).execute();seed_by_asin[asin]=seed
        examples=db.table('matching_intelligence_examples').select('asin,amazon_system,detected_system,ebay_item_id,ebay_legacy_item_id,ebay_title,match_label,label_type,dismiss_reason,source_weight,evidence_strength,created_at,review_feedback:raw_context_json->matchingFeedback').in_('asin',asins).limit(1000).execute().data or []
        actions=db.table('sourcing_actions').select('*').in_('asin',asins).order('created_at').limit(1000).execute().data or []
        if len(examples)==1000 or len(actions)==1000:raise RuntimeError('Scoped history bound reached')
        context={'examples_by_asin':{},'examples_by_key':{},'sellers':{}}
        for example in examples:
            context['examples_by_asin'].setdefault(example['asin'],[]).append(example)
            for key in score.ebay_identity_values(example):context['examples_by_key'].setdefault((example['asin'],key),[]).append(example)
        history={}
        statuses={'dismissed':'dismissed','watching':'watching','purchased':'purchased_pending_match','roi_snoozed':'roi_snoozed','inventory_snoozed':'inventory_snoozed'}
        for action in actions:
            if is_duplicate_compaction(action):continue
            status=statuses.get(action.get('action_type'))
            if not status:continue
            if status=='roi_snoozed' and score.is_inventory_snooze_action(action):status='inventory_snoozed'
            if status=='inventory_snoozed':history[(action['asin'],'*')]={**action,'status':status}
            for key in score.ebay_identity_values(action):history[(action['asin'],key)]={**action,'status':status}
        prices=score.fetch_keepa_price_context_by_asin(db,asins)
        owned=score.fetch_owned_units_by_asin(db,list(seed_by_asin.values()))
        candidates=[]
        router=ListingRouter(token,settings,gate=gate)
        for asin,item in targets:
            if not db.rpc('catalog_executor_lease',{'p_owner':run,'p_action':'renew'}).execute().data:raise RuntimeError('Lease lost')
            response,_=search.get_with_retries(search.EBAY_BROWSE_ITEM_URL+'/get_item_by_legacy_id',call_type='detail',
                priority='essential' if args.allow_protected else None,bypass_cache=True,
                params={'legacy_item_id':item},headers={'Authorization':'Bearer '+token,'X-EBAY-C-MARKETPLACE-ID':'EBAY_US',
                    'X-EBAY-C-ENDUSERCTX':search.end_user_context_header(settings)},timeout=30)
            response.raise_for_status();payload=response.json()
            if payload.get('itemId')!='v1|'+item+'|0':raise RuntimeError('Unexpected listing identity')
            missing=router.missing(payload,['localizedAspects.Platform','localizedAspects.Game Name'])
            if missing or not router.shipping_verified(payload) or router.terminal(payload):
                receipt['results'].append({'asin':asin,'item':item,'result':'evidence_deferred','missing':missing});save();continue
            payload=router.remember(router.key(payload['itemId']),payload)
            row=search.map_item(seed_by_asin[asin],payload)
            if not search.is_allowed_candidate(row,payload,settings,seed_by_asin[asin]):
                receipt['results'].append({'asin':asin,'item':item,'result':'ineligible_listing'});save();continue
            seller=row.get('seller_username')
            if seller:
                sellers=db.table('sourcing_seller_intelligence').select('*').eq('seller_username',seller).limit(1).execute().data or []
                if sellers:context['sellers'][seller.casefold()]=sellers[0]
            saved=db.table('sourcing_ebay_candidates').upsert(row,on_conflict='ebay_item_id,asin').execute().data
            if not saved:raise RuntimeError('Candidate persistence missing')
            candidates.append(saved[0])
        seed_by_id={s['seed_id']:s for s in seed_by_asin.values()}
        scored=list(score.score_candidate_batches(db,candidates,seed_by_id,settings,prices,history,context,owned))
        # Existing scorer owns normal decisions and offer-history verification.
        for row in scored:
            db.table('sourcing_opportunities').insert(row).execute()
            receipt['results'].append({k:row.get(k) for k in ('asin','ebay_item_id','status','opportunity_type','profit','roi_percent','max_offer_price')})
        from cleanup_sourcing_duplicate_asin_opportunities import plan_duplicate_cleanup,apply_duplicate_cleanup
        compaction=plan_duplicate_cleanup(db)
        compaction['duplicates']=[r for r in compaction['duplicates'] if r.get('asin') in asins]
        apply_duplicate_cleanup(db,compaction)
        score.snapshot_new_opportunities(db,run)
        from run_sourcing_workflow import create_batch,select_unbatched_open_opportunities,write_batch_items,summarize_funnel,complete_batch
        batch=create_batch(db,run,1,len(targets))
        selected=select_unbatched_open_opportunities(db,run,len(targets))
        write_batch_items(db,batch['batch_id'],run,selected)
        funnel=summarize_funnel(db,run,batch['batch_id'])
        complete_batch(db,batch['batch_id'],run,1,len(targets),selected,funnel,0,0,0,gate.resource_counts.get('buy.browse',0),
                       'targeted_recovery_completed',preserve_run_status=True)
        receipt['batch_id']=batch['batch_id']
        receipt['qualifying_rows']=len(selected)
        receipt['persisted_results']=db.table('sourcing_opportunities').select('opportunity_id,asin,ebay_item_id,status,opportunity_type').eq('sourcing_run_id',run).execute().data
        receipt['provider_requests']=gate.requests
        receipt['analytics_requests']=gate.analytics_requests
        db.table('sourcing_runs').update(dict(status='completed',completed_at=datetime.now(timezone.utc).isoformat(),
            candidate_count=len(candidates),opportunity_count=len(scored),api_call_count=gate.resource_counts.get('buy.browse',0),
            stop_reason='targeted_recovery_completed',raw_summary_json={'targeted_recovery':receipt})).eq('sourcing_run_id',run).execute()
        receipt['status']='completed';save()
    except Exception as error:
        receipt.update(status='paused' if isinstance(error,EbayQuotaPaused) else 'failed',error=str(error)[:800],provider_requests=gate.requests);save()
        if receipt.get('run_created'):
            db.table('sourcing_runs').update(dict(status='partial',completed_at=datetime.now(timezone.utc).isoformat(),
                stop_reason='targeted_recovery_paused',error_message=receipt['error'],raw_summary_json={'targeted_recovery':receipt})).eq('sourcing_run_id',run).execute()
        raise
    finally:
        db.rpc('catalog_executor_lease',{'p_owner':run,'p_action':'release'}).execute()
    print(json.dumps(receipt),flush=True)
    return 0


if __name__=='__main__':raise SystemExit(main())
