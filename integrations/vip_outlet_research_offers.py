"""Bounded offer-data check of the largest preliminary margins, using existing Keepa client."""
from vip_outlet_research import *
from vip_outlet_research_export import threshold_case
from keepa_sync_products import measured_tokens_used



def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args();ROOT=args.output
    path=ROOT/'economics-state.json';state=json.loads(path.read_text())
    match=json.loads((ROOT/'state.json').read_text())
    if len(match.get('results',{}))!=match['expected_candidates']:raise RuntimeError('Finish matching before offer verification')
    # Shared bootstrap loads the repository's existing provider environment.
    get_supabase_client()
    keepa=KeepaClient.from_env();spent=int(state.get('keepa_tokens_used',0))
    targets={}
    for pid,result in state['results'].items():
        asin=result.get('selected_asin');economics=result.get('economics',{})
        if not asin or not result.get('keepa_is_fresh') or (result.get('platform_policy') or {}).get('result')!='pass':continue
        current=threshold_case(economics.get('current',{}),result.get('market_price'),state['sourcing_thresholds'])
        avg=threshold_case(economics.get('avg90',{}),result.get('avg90_price'),state['sourcing_thresholds'])
        if current!='pass' and avg!='pass':continue
        if state.get('offer_verifications',{}).get(asin):continue
        profit=float(economics.get('current',{}).get('profit') or -100000)
        targets[asin]=max(targets.get(asin,-100000),profit)
    for asin in sorted(targets,key=targets.get,reverse=True):
        before=keepa.get_token_status();tokens=before.get('tokens_left')
        if spent+12>150 or tokens is None or tokens-150<12:break
        started=time.monotonic()
        try:
            payload=keepa.get_products([asin],stats_days=90,history=True,offers=20,
                only_live_offers=True,rating=False,wait=False)
            cost=measured_tokens_used(token_status_before=before,tokens_left_after=payload.get('tokensLeft'),
                elapsed_seconds=time.monotonic()-started,api_reported_cost=token_cost_from_payload(payload))
            charge=cost if cost>0 else 12;spent+=charge
            state.setdefault('token_measurements',[]).append({'asin':asin,'mode':'offers20','before':tokens,
                'after':payload.get('tokensLeft'),'measured_cost':cost,'budget_charge':charge})
            record={'requested_at':now(),'status':'product_missing','budget_charge':charge}
            if payload.get('products'):
                product=payload['products'][0]
                snapshot=build_snapshot_row(product=product,captured_at=now(),domain_id=1,token_cost=cost,
                    tokens_left=payload.get('tokensLeft'),source='vip_readonly_pilot_offers20')
                record.update(status='returned',prior_price=str(keepa_current_price_context(state['keepa'].get(asin,{}))['price']),
                    offer_count=len(product.get('offers') or []),
                    live_new_offer_count=sum(o.get('condition')==1 and o.get('isShippable') is not False for o in product.get('offers') or []),
                    price=str(keepa_current_price_context(snapshot)['price']))
                state['keepa'][asin]=snapshot
                # Existing worker will recompute every cost row against refreshed prices and exact fees.
                state['results']={pid:r for pid,r in state['results'].items() if r.get('selected_asin')!=asin}
            state.setdefault('offer_verifications',{})[asin]=record
            state['keepa_tokens_used']=spent;save(path,state)
            print(json.dumps({'asin':asin,**record,'total_tokens_budgeted':spent}),flush=True)
        except Exception as e:
            state.setdefault('offer_verifications',{})[asin]={'status':'error','error_type':type(e).__name__}
            save(path,state);print(json.dumps({'asin':asin,'error_type':type(e).__name__}),flush=True)
            break
    print(json.dumps({'offer_checks':len(state.get('offer_verifications',{})),'tokens_budgeted':spent}),flush=True)

if __name__=='__main__':
    logging.basicConfig(level=logging.ERROR)
    main()
