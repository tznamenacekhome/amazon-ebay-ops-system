"""Research saved matches concurrently; keep remote data read-only and checkpoints separate."""
from vip_outlet_research import *
from keepa_sync_products import measured_tokens_used



def main():
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--watch',action='store_true');args=p.parse_args();ROOT=args.output
    path=ROOT/'economics-state.json'
    state=json.loads(path.read_text()) if path.exists() else {}
    db=ReadOnlyClient(get_supabase_client());repo=LocalRepository(db,{},state)
    amazon=PacedAmazon();keepa=KeepaClient.from_env()
    settings=fetch_settings(db)
    state['sourcing_thresholds']={k:getattr(settings,k) for k in ['min_amazon_price','min_roi_percent','min_profit_dollars']}
    source=json.loads(args.input.read_text(encoding='utf-8'))
    source={r['product_id']:r for r in source if r['status']!='excluded_digital'}
    spent=int(state.get('keepa_tokens_used',0))
    while True:
        match=json.loads((ROOT/'state.json').read_text())
        pending=[(pid,r) for pid,r in match['results'].items() if r.get('selected_asin') and pid not in state['results']]
        for pid,matched in pending:
            src=source[pid];asin=matched['selected_asin'];result=dict(matched)
            if not src.get('system'):
                result['research_error_type']='SupplierPlatformMissing';state['results'][pid]=result;save(path,state);continue
            try:
                snapshot=state['keepa'].get(asin) or repo.latest_keepa_snapshot(asin) or {}
                stamp=snapshot.get('captured_at')
                fresh=bool(stamp and parse_time(stamp)>dt.datetime.now(dt.UTC)-dt.timedelta(days=3))
                if not fresh:
                    before=keepa.get_token_status();tokens=before.get('tokens_left')
                    # Conservative admission; charge actual API cost or MBOP's measured balance estimate.
                    if spent+12<=150 and tokens is not None and tokens-150>=12:
                        started=time.monotonic()
                        payload=keepa.get_products([asin],stats_days=90,history=True,rating=False,wait=False)
                        cost=measured_tokens_used(token_status_before=before,tokens_left_after=payload.get('tokensLeft'),
                            elapsed_seconds=time.monotonic()-started,api_reported_cost=token_cost_from_payload(payload))
                        charged=cost if cost>0 else 12
                        spent+=charged
                        state.setdefault('token_measurements',[]).append({'asin':asin,'before':tokens,'after':payload.get('tokensLeft'),
                            'measured_cost':cost,'budget_charge':charged})
                        if payload.get('products'):
                            snapshot=build_snapshot_row(product=payload['products'][0],captured_at=now(),domain_id=1,
                                token_cost=cost,tokens_left=payload.get('tokensLeft'),source='vip_readonly_pilot')
                            fresh=True
                state['keepa'][asin]=snapshot;state['keepa_tokens_used']=spent
                current=keepa_current_price_context(snapshot);avg=money_from_cents(snapshot.get('buy_box_price_avg90_cents'))
                fee_rows=[]
                for price in [current['price'],avg]:
                    if price is None:fee_rows.append(None);continue
                    key=asin+':'+str(price)
                    fee=state['fees'].get(key) or repo.fee_estimate(asin,amazon.config.marketplace_id,float(price))
                    if not fee or parse_time(fee.get('updated_at') or fee['requested_at'])<dt.datetime.now(dt.UTC)-dt.timedelta(days=7):
                        payload=amazon.get_my_fees_estimate_for_asin(asin,listing_price=float(price))
                        fee=build_fee_estimate_row(payload=payload,request_row=fee_request(asin,float(price)),
                            marketplace_id=amazon.config.marketplace_id,requested_at=now())
                    state['fees'][key]=fee;fee_rows.append(fee if fee.get('estimate_status')=='ok' else None)
                economics=evaluate_economics(EconomicsInput(supplier_cost=Decimal(src['price']),current_buy_box=current['price'],
                    keepa_avg90=avg,current_fees=fee_evidence(fee_rows[0]),avg90_fees=fee_evidence(fee_rows[1]),
                    is_accessory=False,sales_rank_drops90=snapshot.get('sales_rank_drops90')))
                catalog=match['catalog'].get(asin,{})
                policy=platform_eligibility({'asin':asin,'system':src['system'],
                    'amazon_title':(catalog.get('relevant_attributes_json') or {}).get('title'),
                    'raw_context_json':{'amazon_catalog_identity':catalog}})
                result.update(economics=economics,market_price=str(current['price']) if current['price'] is not None else None,
                    market_price_source=current['label'],avg90_price=str(avg) if avg is not None else None,
                    keepa_captured_at=snapshot.get('captured_at'),keepa_is_fresh=fresh,fees=fee_rows,platform_policy=policy,
                    researched_at=now(),buy_decision='HOLD: supplier contents, region, landed cost and live stock unverified')
            except Exception as e:
                result['research_error_type']=type(e).__name__
                if isinstance(e,(ValueError,KeyError,TypeError)):result['research_error_message']=str(e)[:200]
            state['results'][pid]=result;state['last_api_calls']=dict(amazon.calls)
            save(path,state)
            print(json.dumps({'research_done':len(state['results']),'asin':asin,'tokens_budgeted':spent,
                'error':result.get('research_error_type')}),flush=True)
        if not args.watch or len(match['results'])>=len(source):
            break
        time.sleep(10)
    print(json.dumps({'research_finished':len(state['results']),'tokens_budgeted':spent}),flush=True)

if __name__=='__main__':
    logging.basicConfig(level=logging.ERROR)
    main()
