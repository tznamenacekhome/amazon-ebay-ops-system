"""Offline, reviewable exports for the read-only MBOP VIP research pilot."""
import argparse
import collections
import csv
import json
from pathlib import Path

HEADERS = ['Product ID','VIP title','VIP price USD','Platform','Match status','Selected ASIN',
    'Amazon title','Amazon URL','Seller eligibility','Match rationale','Current new price USD',
    'Price basis','Keepa 90-day Buy Box USD','Current Amazon fees USD','Current estimated profit USD',
    'Current ROI','90-day Amazon fees USD','90-day estimated profit USD','90-day ROI',
    'Wholesale 25% ROI qualification','Current sourcing thresholds','90-day sourcing thresholds',
    'Platform buy policy','Estimated monthly sales','Keepa captured UTC','Keepa fresh',
    'Research status','Purchase decision','Supplier URL','Candidate ASINs (not approved)',
    'Unknowns / review reasons','Researched UTC']
SHORTLIST_HEADERS=['VIP title','Platform','ASIN','VIP price USD','Current new price USD',
    'Current estimated profit USD','Current ROI','90-day Buy Box USD','90-day estimated profit USD',
    '90-day ROI','Estimated monthly sales','Price basis','Threshold basis','Purchase decision',
    'Supplier URL','Amazon URL','Unknowns / review reasons']

def shortlist_rows(rows):
    selected=[r for r in rows if r[5] and r[22]=='pass' and ('pass' in (r[20],r[21]))]
    selected.sort(key=lambda r:r[14] if r[14] is not None else -1e9,reverse=True)
    return [[r[1],r[3],r[5],r[2],r[10],r[14],r[15],r[12],r[17],r[18],r[23],r[11],
        'both' if r[20]==r[21]=='pass' else 'current_only' if r[20]=='pass' else 'avg90_only',
        r[27],r[28],r[7],r[30]] for r in selected]

def number(value):
    return float(value) if value is not None and value != '' else None

def threshold_case(case, price, thresholds):
    if not case.get('complete') or price is None:
        return 'unknown'
    required = ['min_amazon_price','min_profit_dollars','min_roi_percent']
    if any(thresholds.get(k) is None for k in required):
        return 'unknown'
    return 'pass' if (number(price) >= number(thresholds['min_amazon_price']) and
        number(case['profit']) >= number(thresholds['min_profit_dollars']) and
        number(case['roi']) * 100 >= number(thresholds['min_roi_percent'])) else 'fail'

def export_rows(source, state):
    output=[]
    for src in source:
        if src['status']=='excluded_digital': continue
        pid=src['product_id']; result=state.get('results',{}).get(pid,{})
        asin=result.get('selected_asin')
        candidates=state.get('candidates',{}).get(pid,[])
        selected=next((c for c in candidates if c['asin']==asin),{})
        reasons=[]
        if not src.get('system'):
            # Repository convention: missing supplier system cannot auto-match.
            if asin: reasons.append('MBOP selected ASIN held: supplier platform missing')
            asin=None
        catalog=state.get('catalog',{}).get(asin,{})
        economics=result.get('economics',{}) if asin else {}
        current=economics.get('current',{}); avg90=economics.get('avg90',{})
        fees=result.get('fees') or [None,None]
        current_fee=(fees[0] or {}).get('total_fees_estimate') if asin else None
        avg90_fee=(fees[1] or {}).get('total_fees_estimate') if asin else None
        status=result.get('status','not_processed') if src.get('system') else 'identity_review_missing_platform'
        reasons.extend(economics.get('incomplete_reasons',[]))
        if src.get('flags'):reasons.append('source review flags: '+str(src['flags']))
        offer_check=state.get('offer_verifications',{}).get(asin,{})
        no_live_offers=offer_check.get('status')=='returned' and offer_check.get('live_new_offer_count',offer_check.get('offer_count'))==0
        if offer_check:
            reasons.append('offer check: '+str(offer_check.get('status'))+'; returned offers: '+str(offer_check.get('offer_count','unknown')))
            if offer_check.get('live_new_offer_count') is not None:reasons.append('live New offers: '+str(offer_check['live_new_offer_count']))
        if no_live_offers:reasons.append('no live offers returned; current quote is not verified executable')
        if result.get('error_type'): reasons.append('matching error: '+result['error_type'])
        if result.get('research_error_type'): reasons.append('research error: '+result['research_error_type'])
        if not result.get('keepa_is_fresh') and asin: reasons.append('fresh Keepa evidence unavailable')
        reasons.extend(['supplier UPC absent','supplier physical contents and region unverified',
            'supplier shipping and tax unknown; profit uses merchandise cost only',
            'supplier price and stock from December 10 capture; recheck before buying'])
        research=('stale_estimate' if economics and not result.get('keepa_is_fresh') else
            'complete_estimate' if current.get('complete') and avg90.get('complete') else
            'partial_estimate' if current.get('complete') or avg90.get('complete') else
            'not_evaluated_no_approved_match' if not asin else
            'research_error' if result.get('research_error_type') else 'incomplete_evidence')
        rationale=state.get('match_states',{}).get(pid,{}).get('selection_rationale',{})
        row=[pid,src['raw_title'],number(src['price']),src['system'],status,asin,
            (catalog.get('relevant_attributes_json') or {}).get('title'),
            'https://www.amazon.com/dp/'+asin if asin else None,
            selected.get('eligibility_status') if asin else None,
            json.dumps(rationale,sort_keys=True),number(result.get('market_price')) if asin else None,
            result.get('market_price_source') if asin else None,number(result.get('avg90_price')) if asin else None,
            number(current_fee),number(current.get('profit')),number(current.get('roi')),
            number(avg90_fee),number(avg90.get('profit')),number(avg90.get('roi')),
            economics.get('qualification_basis'),
            threshold_case(current,result.get('market_price'),state.get('sourcing_thresholds',{})) if result.get('keepa_is_fresh') and not no_live_offers else 'unknown',
            threshold_case(avg90,result.get('avg90_price'),state.get('sourcing_thresholds',{})) if result.get('keepa_is_fresh') else 'unknown',
            (result.get('platform_policy') or {}).get('result') if asin else None,
            number(economics.get('expected_monthly_sales')),result.get('keepa_captured_at') if asin else None,
            result.get('keepa_is_fresh') if asin else None,research,
            'HOLD: verify supplier contents, region, landed cost, live stock and operator purchase checks',
            src['url'],', '.join(c['asin'] for c in candidates if c.get('compatibility_status')!='incompatible'),
            '; '.join(reasons),result.get('researched_at') or state.get('match_states',{}).get(pid,{}).get('updated_at')]
        assert len(row)==len(HEADERS)
        output.append(row)
    return output

def cell(value):
    if value is None:return {}
    if isinstance(value,bool):return {'userEnteredValue':{'boolValue':value}}
    if isinstance(value,(int,float)):return {'userEnteredValue':{'numberValue':value}}
    return {'userEnteredValue':{'stringValue':str(value)}}

def main():
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    folder=args.output
    state=json.loads((folder/'state.json').read_text(encoding='utf-8'))
    economic_path=folder/'economics-state.json'
    if economic_path.exists():
        research=json.loads(economic_path.read_text(encoding='utf-8'))
        for key in ['keepa','fees','sourcing_thresholds','keepa_tokens_used','token_measurements','offer_verifications']:
            state[key]=research.get(key,{})
        for pid,result in research.get('results',{}).items():
            if state.get('results',{}).get(pid,{}).get('selected_asin')==result.get('selected_asin'):
                state['results'][pid].update(result)
    source=json.loads(args.input.read_text(encoding='utf-8'))
    rows=export_rows(source,state)
    with (folder/'research.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f);writer.writerow(HEADERS);writer.writerows(rows)
    records=[dict(zip(HEADERS,r)) for r in rows]
    (folder/'research.json').write_text(json.dumps(records,indent=2),encoding='utf-8')
    shortlist=shortlist_rows(rows)
    with (folder/'review-shortlist.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f);writer.writerow(SHORTLIST_HEADERS);writer.writerows(shortlist)
    (folder/'shortlist-sheet.json').write_text(json.dumps({'updateCells':{'start':{
        'sheetId':315773826,'rowIndex':7,'columnIndex':1},'rows':[
            {'values':[cell(v) for v in r]} for r in shortlist],'fields':'userEnteredValue'}}),encoding='utf-8')
    for start in range(0,len(shortlist),20):
        request={'updateCells':{'start':{'sheetId':315773826,'rowIndex':7+start,'columnIndex':1},
            'rows':[{'values':[cell(v) for v in r]} for r in shortlist[start:start+20]],'fields':'userEnteredValue'}}
        (folder/f'shortlist-sheet-{start//20}.json').write_text(json.dumps(request),encoding='utf-8')
    summary={'candidates':len(rows),'processed':len(state.get('results',{})),
        'matching_statuses':dict(collections.Counter(r[4] for r in rows)),
        'selected_asins':sum(bool(r[5]) for r in rows),
        'unique_selected_asins':len({r[5] for r in rows if r[5]}),
        'research_statuses':dict(collections.Counter(r[26] for r in rows)),
        'current_threshold_pass':sum(r[20]=='pass' for r in rows),
        'avg90_threshold_pass':sum(r[21]=='pass' for r in rows),
        'current_threshold_and_platform_pass':sum(r[20]=='pass' and r[22]=='pass' for r in rows),
        'review_shortlist':len(shortlist),
        'purchases_authorized':0,'database_writes':0,
        'sourcing_thresholds':state.get('sourcing_thresholds',{}),
        'keepa_tokens_budgeted_used':state.get('keepa_tokens_used',0),
        'keepa_measured_tokens':sum(r.get('measured_cost',0) for r in state.get('token_measurements',[])),
        'keepa_product_requests':len(state.get('token_measurements',[])),
        'matching_error_count':sum(r.get('status')=='error' for r in state.get('results',{}).values()),
        'research_error_count':sum(bool(r.get('research_error_type')) and r.get('research_error_type')!='SupplierPlatformMissing' for r in state.get('results',{}).values())}
    (folder/'export-report.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    for start in range(0,len(rows),20):
        request={'updateCells':{'start':{'sheetId':315773825,'rowIndex':7+start,'columnIndex':1},
            'rows':[{'values':[cell(v) for v in r]} for r in rows[start:start+20]],'fields':'userEnteredValue'}}
        (folder/f'sheet-{start//20}.json').write_text(json.dumps(request),encoding='utf-8')
    print(json.dumps(summary))

if __name__=='__main__':main()
