"""Durable listing checkpoints for the existing catalog search/evaluation pipeline."""
from __future__ import annotations
import datetime as dt
import json
import hashlib

from ebay_provider_errors import EvidenceUnavailable, EbayRateLimitedError, EbayTransientError, ListingUnavailable


def now():
    return dt.datetime.now(dt.UTC)


def review_scope(settings,seed):
    return json.dumps(dict(asin=seed['asin'],marketplace='EBAY_US',
        country=getattr(settings,'buyer_country','US'),zipcode=getattr(settings,'buyer_zip',''),
        quantity=getattr(settings,'quantity_for_shipping_estimate',1),
        channel='wholesale_catalog' if seed.get('source_mode')=='wholesale_catalog' else 'catalog'),sort_keys=True)


def review_fingerprint(summary,settings,seed):
    """Automatic review reuse only; never a purchasing or manual-hold hash.

    Ignore changing delivery dates/feedback counters. Changed textual identity,
    price, condition, shipping cost, availability or request scope permits a new
    evidence attempt through the complete normal evaluator.
    """
    shipping=[{'cost':s.get('shippingCost'),'type':s.get('shippingCostType'),
               'service':s.get('shippingServiceCode')} for s in summary.get('shippingOptions') or []]
    material={k:summary.get(k) for k in ('itemId','title','conditionId','conditionDescription',
        'price','buyingOptions','itemGroupHref','estimatedAvailabilities','localizedAspects','shortDescription')}
    material.update(shipping=shipping,seller=(summary.get('seller') or {}).get('username'),scope=review_scope(settings,seed))
    return hashlib.sha256(json.dumps(material,sort_keys=True,default=str).encode()).hexdigest()


def terminal_reviews(db,seeds):
    """Canonical unresolved reviews AND deferred retries, scoped to this chunk."""
    rows=[];offset=0
    while True:
        batch=(db.table('sourcing_catalog_listing_work')
            .select('*')
            .in_('asin',[s['asin'] for s in seeds]).neq('status','resolved')
            .is_('diagnostics->>origin_review','null').order('cycle_item_id').order('ebay_item_id')
            .range(offset,offset+999).execute().data or [])
        rows.extend(batch)
        if len(batch)<1000:break
        offset+=1000
    return {(r['asin'],r['ebay_item_id'],r['diagnostics'].get('review_fingerprint')):r for r in rows}


def checkpoint(db, run, item, listing, **values):
    return db.rpc('catalog_listing_checkpoint', dict(p_owner=run, p_cycle_item=item,
                  p_item=listing, p_values=values)).execute().data


def listing_work(db, item, *, outstanding=False):
    query = db.table('sourcing_catalog_listing_work').select('*').eq('cycle_item_id', item)
    if outstanding:
        query = query.neq('status', 'resolved')
    return query.order('ebay_item_id').limit(1000).execute().data or []


def obsolete_history_wait(work):
    diagnostic=work.get('diagnostics') or {}
    return (work.get('status')=='pending' and diagnostic.get('classification')=='offer_history_pending'
            and not diagnostic.get('missing_fields') and not diagnostic.get('evidence_attempts'))


def clear_history_deadline(db,run,work):
    return checkpoint(db,run,work['cycle_item_id'],work['ebay_item_id'],status='pending',next_retry_at=None,
        diagnostics={**(work.get('diagnostics') or {}),'classification':'history_advisory_recovery',
            'retry_at':None,
            'message':'Re-evaluating saved history-only deferral under advisory policy'})


def retire_cycle_history_waits(db,run,cycle):
    """Make obsolete waits due in this active cycle without changing decisions."""
    rows=(db.table('sourcing_catalog_listing_work').select(
        'cycle_item_id,ebay_item_id,status,diagnostics,sourcing_coverage_cycle_items!inner(coverage_cycle_id)')
        .eq('sourcing_coverage_cycle_items.coverage_cycle_id',cycle).eq('status','pending')
        .in_('diagnostics->>classification',['offer_history_pending','history_advisory_recovery'])
        .order('cycle_item_id').order('ebay_item_id').limit(1000).execute().data or [])
    if len(rows)>=1000:
        raise RuntimeError('Legacy history-wait reconciliation bound reached')
    touched=set()
    for work in rows:
        if obsolete_history_wait(work):
            clear_history_deadline(db,run,work)
            touched.add(work['cycle_item_id'])
        elif (work.get('diagnostics') or {}).get('classification')=='history_advisory_recovery':
            touched.add(work['cycle_item_id'])
    for item in sorted(touched):
        if not db.rpc('catalog_executor_lease',{'p_owner':run,'p_action':'renew'}).execute().data:
            raise RuntimeError('Catalog executor lease lost')
        db.table('sourcing_coverage_cycle_items').update({'processing_status':'paused',
            'next_retry_at':now().isoformat(),'updated_at':now().isoformat()})\
            .eq('coverage_cycle_id',cycle).eq('cycle_item_id',item)\
            .in_('processing_status',['paused','retryable_failed','searched']).execute()
    return len(touched)


def defer(db, run, work, error):
    attempts = int(work.get('attempts') or 0) + 1
    evidence_attempts = int((work.get('diagnostics') or {}).get('evidence_attempts') or 0)
    evidence_attempts += int(error.classification == 'incomplete_evidence')
    retry = now() + dt.timedelta(minutes=5)
    if error.retry_at:
        retry = max(retry, dt.datetime.fromisoformat(error.retry_at.replace('Z', '+00:00')))
    error.retry_at=None if evidence_attempts>=2 else retry.isoformat()
    return checkpoint(db, run, work['cycle_item_id'], work['ebay_item_id'], attempt=True,
        status='review' if evidence_attempts >= 2 else 'pending',
        next_retry_at=None if evidence_attempts >= 2 else retry.isoformat(),
        diagnostics=dict(error.diagnostic(),evidence_attempts=evidence_attempts))


def acknowledge_scored(db, run, cycle_items, seed_ids, diagnostics=None):
    """Only the parent may acknowledge normal opportunity persistence.

    A hard interruption before this step leaves a discoverable pending listing;
    its next attempt refreshes evidence and reuses pair/idempotency safeguards.
    """
    # Called only after normal scoring/persistence succeeds. A protected old
    # opportunity may retain history diagnostics without becoming actionable.
    for item in cycle_items:
        for work in listing_work(db,item['cycle_item_id'],outstanding=True):
            diagnostic=work.get('diagnostics') or {}
            if diagnostic.get('classification')=='ready_for_scoring' and diagnostic.get('seed_id') in seed_ids:
                checkpoint(db,run,item['cycle_item_id'],work['ebay_item_id'],status='resolved',
                           next_retry_at=None,diagnostics={**diagnostic,'classification':'scored'})
    return set()


def reconcile_resolved_cycle_items(db, run, cycle):
    """Repair paused parents after all listing work was durably resolved.

    A child's completed IDs precede scoring acknowledgements. The parent can
    therefore remain paused even when those acknowledgements resolve its last
    listing. Preserve every actual review, retry and unacknowledged score.
    """
    rows=[]
    for offset in range(0, 20000, 1000):
        batch=(db.table('sourcing_coverage_cycle_items')
            .select('cycle_item_id,discovery_completed_at')
            .eq('coverage_cycle_id',cycle).eq('processing_status','paused')
            .order('cycle_item_id').range(offset,offset+999).execute().data or [])
        rows.extend(batch)
        if len(batch)<1000:
            break
    else:
        raise RuntimeError('Paused cycle reconciliation exceeded its bound')
    repaired=0
    for item in rows:
        if not item.get('discovery_completed_at'):
            continue
        if not db.rpc('catalog_executor_lease',{'p_owner':run,'p_action':'renew'}).execute().data:
            raise RuntimeError('Catalog executor lease lost')
        if listing_work(db,item['cycle_item_id'],outstanding=True):
            continue
        db.table('sourcing_coverage_cycle_items').update({'processing_status':'searched',
            'next_retry_at':None,'last_error':None,'updated_at':now().isoformat()})\
            .eq('coverage_cycle_id',cycle).eq('cycle_item_id',item['cycle_item_id'])\
            .eq('processing_status','paused').execute()
        repaired+=1
    return repaired


def run_chunk(args, db, settings, token, seeds):
    # Importing evaluator functions is safe: provider exception identity lives in
    # ebay_provider_errors, never in this executable module's identity.
    import ebay_sourcing_search as search
    from sourcing_platform_policy import platform_eligibility
    from score_sourcing_opportunities import fetch_keepa_price_context_by_asin, fetch_matching_context, identity_matching_context
    prices = fetch_keepa_price_context_by_asin(db, [s['asin'] for s in seeds])
    matching = fetch_matching_context(db)
    detail_matching = identity_matching_context(db,seeds,matching)
    prior_reviews=terminal_reviews(db,seeds)
    metrics = search.empty_metrics()
    completed, attempted, diagnostics = [], [], []
    cache = {}
    seed_metrics = {}
    stop = None
    for seed in seeds:
        if not db.rpc('catalog_executor_lease', {'p_owner':args.run_id,'p_action':'renew'}).execute().data:
            raise RuntimeError('Catalog executor lease lost')
        cid = seed['coverage_cycle_item_id']
        item = db.table('sourcing_coverage_cycle_items').select('discovery_completed_at,discovery_queries_completed').eq('cycle_item_id',cid).single().execute().data
        attempted.append(seed['seed_id'])
        before=dict(metrics)
        fresh_summaries={}
        discovery_pause=None
        try:
            if platform_eligibility(seed)['result'] != 'pass':
                completed.append(seed['seed_id'])
                continue
            if not item.get('discovery_completed_at'):
                # A listing absent from today's top search results is not proven
                # unavailable. Keep its terminal review visible in the new pass.
                retained={r['ebay_item_id']:r for r in prior_reviews.values()
                          if r['asin']==seed['asin'] and r['diagnostics'].get('review_scope')==review_scope(settings,seed)}
                for listing,prior in retained.items():
                    db.rpc('catalog_carry_listing_work',dict(p_owner=args.run_id,
                        p_source=prior['cycle_item_id'],p_target=cid,p_item=listing,
                        p_scope=review_scope(settings,seed))).execute()
                completed_queries=list(item.get('discovery_queries_completed') or [])
                for query in search.search_queries_for_seed(seed):
                    if query in completed_queries:continue
                    if args.max_api_calls is not None and search.total_browse_calls(metrics) >= args.max_api_calls:
                        raise EbayRateLimitedError('Catalog discovery budget exhausted')
                    try:
                        items, calls = search.search_ebay(token,query,settings,args.max_results_per_asin,
                            max_item_price=search.search_price_ceiling_for_seed(seed,settings,prices))
                    except EbayRateLimitedError as error:
                        # Drain persisted detail work before trying more discovery.
                        # Query checkpoints avoid paying for the same search again.
                        discovery_pause=error
                        break
                    search.add_metrics(metrics,calls)
                    metrics['search_results_returned_count'] += len(items)
                    # Save every detail-eligible discovery before enrichment. A
                    # crash cannot erase later listings already returned by search.
                    for item_payload in items:
                        summary = search.tag_search_context(item_payload,query)
                        row = search.map_item(seed,summary)
                        decision = search.candidate_decision(row,seed,settings,prices,matching)
                        if search.should_reject_summary(decision):
                            search.record_exclusion(metrics,decision,seed,row,stage='summary')
                            if summary.get('itemId') in retained:
                                checkpoint(db,args.run_id,cid,summary['itemId'],status='resolved',next_retry_at=None,
                                    diagnostics={'classification':'blocked_by_existing_discovery_rules'})
                            search.increment_summary_filter(metrics,decision)
                            continue
                        listing = summary.get('itemId')
                        if not listing:
                            continue
                        fresh_summaries[listing]=summary
                        saved=checkpoint(db,args.run_id,cid,listing,query=query,summary_json=summary)
                        fingerprint=review_fingerprint(summary,settings,seed)
                        if saved['status']=='review' and saved['diagnostics'].get('review_fingerprint')!=fingerprint:
                            reopened=db.rpc('catalog_reopen_review',dict(p_owner=args.run_id,p_cycle_item=cid,p_item=listing,
                                p_summary=summary,p_query=query,p_fingerprint=fingerprint,p_scope=review_scope(settings,seed))).execute().data
                            if not reopened:raise RuntimeError('Changed review evidence could not be safely reopened')
                        prior=prior_reviews.get((seed['asin'],listing,review_fingerprint(summary,settings,seed)))
                        if prior and prior['status']=='review' and saved['status']=='review':
                            checkpoint(db,args.run_id,cid,listing,status='review',next_retry_at=None,
                                diagnostics={**prior['diagnostics'],'origin_review':prior['cycle_item_id']+':'+listing})
                    completed_queries.append(query)
                    db.table('sourcing_coverage_cycle_items').update({'discovery_queries_completed':completed_queries}).eq('cycle_item_id',cid).execute()
                if not discovery_pause:
                    db.table('sourcing_coverage_cycle_items').update({'discovery_completed_at':now().isoformat(),
                        'last_ebay_checked_at':now().isoformat()}).eq('cycle_item_id',cid).execute()
            work_rows = listing_work(db,cid,outstanding=True)
            for work in work_rows:
                if not db.rpc('catalog_executor_lease', {'p_owner':args.run_id,'p_action':'renew'}).execute().data:
                    raise RuntimeError('Catalog executor lease lost')
                if work['status'] == 'review':
                    continue
                if obsolete_history_wait(work):
                    # Retire only the obsolete account-history deadline; the
                    # normal router must still obtain fresh listing evidence.
                    work=clear_history_deadline(db,args.run_id,work)
                if work.get('next_retry_at') and dt.datetime.fromisoformat(work['next_retry_at'].replace('Z','+00:00')) > now():
                    continue
                summary = fresh_summaries.get(work['ebay_item_id'],work['summary_json'])
                row = search.map_item(seed,summary)
                decision = search.candidate_decision(row,seed,settings,prices,matching)
                plan = search.detail_plan_for_candidate(row,decision)
                record={}
                try:
                    if args.max_api_calls is not None and search.total_browse_calls(metrics) >= args.max_api_calls:
                        raise EbayRateLimitedError('Catalog invocation Browse budget exhausted',reason='invocation_budget')
                    # Retry observations must be fresh under normal router TTLs;
                    # retained discovery context cannot authorize a stale purchase.
                    if plan['required'] or work['attempts'] or work['ebay_item_id'] not in fresh_summaries:
                        before_decision=decision
                        detail, record, calls = search.enrich_item_with_detail(token,summary,seed,work['query'],settings,
                            plan,cache,viable=lambda p: not search.should_reject_summary(search.candidate_decision(
                                search.map_item(seed,p),seed,settings,prices,detail_matching)))
                        search.add_metrics(metrics,calls)
                        row = search.map_item(seed,detail)
                        decision = search.candidate_decision(row,seed,settings,prices,detail_matching)
                        search.update_detail_outcome_metrics(metrics,record,before_decision,decision)
                    if not search.should_reject_summary(decision) and search.is_allowed_candidate(row,row.get('raw_ebay_json') or {},settings,seed):
                        # Existing pair uniqueness and normal scoring own decisions,
                        # opportunity history, holds and actionable deduplication.
                        db.table('sourcing_ebay_candidates').upsert(row,on_conflict='ebay_item_id,asin').execute()
                        if record:
                            record['final_candidate_disposition']='candidate_retained'
                            search.mark_detail_reason_retained(metrics,record)
                            search.append_detail_record(metrics,record)
                        checkpoint(db,args.run_id,cid,work['ebay_item_id'],status='pending',attempt=True,
                            next_retry_at=now().isoformat(),diagnostics={'classification':'ready_for_scoring','seed_id':seed['seed_id']})
                        continue
                    if record:
                        record['final_candidate_disposition']='excluded'
                        search.append_detail_record(metrics,record)
                    search.record_exclusion(metrics,decision,seed,row,stage='detail')
                    checkpoint(db,args.run_id,cid,work['ebay_item_id'],status='resolved',attempt=True,
                               next_retry_at=None,diagnostics={'classification':'unavailable' if record.get('unavailable') else 'evaluated',
                                   'recommendation':decision.get('recommendation'),
                                   'hard_blocks':(decision.get('hard_blocks') or [])[:3],
                                   'economic_reason':decision.get('economic_reason')})
                except ListingUnavailable as error:
                    search.add_metrics(metrics,error.metrics)
                    checkpoint(db,args.run_id,cid,work['ebay_item_id'],status='resolved',attempt=True,
                               next_retry_at=None,diagnostics={'classification':'unavailable','message':str(error)})
                except EvidenceUnavailable as error:
                    error.context.update(asin=seed['asin'],ebay_item_id=work['ebay_item_id'],cycle_item_id=cid,query=work['query'])
                    error.context['review_fingerprint']=review_fingerprint(summary,settings,seed)
                    error.context['review_scope']=review_scope(settings,seed)
                    search.add_metrics(metrics,error.metrics)
                    defer(db,args.run_id,work,error)
                    diagnostics.append(error.diagnostic())
                    continue
                except (EbayRateLimitedError,EbayTransientError) as error:
                    error.context.update(asin=seed['asin'],ebay_item_id=work['ebay_item_id'],cycle_item_id=cid,
                        review_scope=review_scope(settings,seed),review_fingerprint=review_fingerprint(summary,settings,seed))
                    defer(db,args.run_id,work,error)
                    raise
            unresolved = [w for w in listing_work(db,cid,outstanding=True)
                          if (w.get('diagnostics') or {}).get('classification')!='ready_for_scoring']
            for work in unresolved:
                if not any(d.get('ebay_item_id')==work['ebay_item_id'] for d in diagnostics):
                    diagnostics.append({**work['diagnostics'],'ebay_item_id':work['ebay_item_id'],
                        'asin':seed['asin'],'cycle_item_id':cid,'query':work['query'],
                        'retry_at':work.get('next_retry_at')})
            retries = [w['next_retry_at'] for w in unresolved if w.get('next_retry_at')]
            db.table('sourcing_coverage_cycle_items').update({
                'next_retry_at':min(retries) if retries else None,
                'last_error':json.dumps(unresolved[0]['diagnostics'])[:2000] if unresolved else None,
                'last_ebay_checked_at':now().isoformat()}).eq('cycle_item_id',cid).execute()
            if discovery_pause:raise discovery_pause
            if not unresolved:
                completed.append(seed['seed_id'])
        except (EbayRateLimitedError,EbayTransientError) as error:
            error.context.update(asin=seed['asin'],cycle_item_id=cid)
            # Discovery can pause before any listing checkpoint exists. Persist
            # its deadline on the cycle item too; listing retries alone cannot
            # make that unfinished search eligible for the next invocation.
            retry = now() + dt.timedelta(minutes=5)
            if error.retry_at:
                retry = max(retry, dt.datetime.fromisoformat(error.retry_at.replace('Z', '+00:00')))
            error.retry_at = retry.isoformat()
            db.table('sourcing_coverage_cycle_items').update({
                'next_retry_at':error.retry_at,
                'last_error':json.dumps(error.diagnostic())[:2000],
                'last_ebay_checked_at':now().isoformat(),
                'updated_at':now().isoformat()}).eq('cycle_item_id',cid).execute()
            search.add_metrics(metrics,error.metrics)
            diagnostics.append(error.diagnostic())
            if error.reason=='enrichment_headroom':
                # Other due ASINs may own the saved details consuming headroom.
                # Visit them rather than repeatedly stopping at a new search.
                continue
            stop = 'ebay_rate_limited' if isinstance(error,EbayRateLimitedError) else 'ebay_transient_error'
            break
        finally:
            seed_metrics[seed['seed_id']]={k:int(v)-int(before.get(k) or 0) for k,v in metrics.items() if isinstance(v,int)}
    summary = dict(metrics, searched_seed_count=len(completed), requested_seed_count=len(seeds),
        completed_seed_ids=completed,attempted_seed_ids=attempted,seed_metrics=seed_metrics,offset=args.offset,
        api_call_count=search.total_browse_calls(metrics),stop_reason=stop,
        rate_limited=stop=='ebay_rate_limited',diagnostics=diagnostics[:100],
        message=(diagnostics[-1].get('message') or diagnostics[-1].get('reason') or
                 diagnostics[-1].get('classification')) if diagnostics else None)
    db.table('sourcing_runs').update({'raw_summary_json':{'ebay_search':summary}}).eq('sourcing_run_id',args.run_id).execute()
    print('CATALOG_CHUNK '+json.dumps(summary,default=str),flush=True)
    return 0
