"""Bounded read-only MF condition inventory preview. No mutation operation exists.
Run from MBOP root; uses existing Supabase service access, never prints credentials.
"""
import argparse, hashlib, json, os
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv
from supabase import create_client


def read(db,table,columns,**filters):
    q=db.table(table).select(columns)
    for k,v in filters.items():q=q.eq(k,v)
    data=q.limit(501).execute().data or []
    if len(data)>500:raise ValueError('Preview bound exceeded: '+table)
    return data


def after(a,b):
    if not a or not b:return False
    return datetime.fromisoformat(a.replace('Z','+00:00'))>=datetime.fromisoformat(b.replace('Z','+00:00'))


def preview(db):
    accounts=read(db,'amazon_mf_accounts','id,marketplace_id,offers_success_at',configured=True)
    if len(accounts)!=1 or accounts[0]['marketplace_id']!='ATVPDKIKX0DER':raise ValueError('Configured US MF account is unresolved')
    account=accounts[0]
    lots=read(db,'amazon_merchant_inventory_lots','id,allocation_id,asin,seller_sku,condition,quantity,unit_cost,listed_at',condition='unknown')
    allocations={};batches={};offers={}
    for offset in range(0,len(lots),100):
        ids=[r['allocation_id'] for r in lots[offset:offset+100]]
        if not ids:continue
        rows=db.table('amazon_listing_allocations').select('id,batch_id,snapshot').in_('id',ids).limit(101).execute().data or []
        allocations.update({r['id']:r for r in rows})
    batch_ids=sorted({r['batch_id'] for r in allocations.values()})
    for offset in range(0,len(batch_ids),100):
        rows=db.table('amazon_listing_batches').select('id,status,fulfillment_method').in_('id',batch_ids[offset:offset+100]).limit(101).execute().data or []
        batches.update({r['id']:r for r in rows})
    skus=sorted({r['snapshot'].get('seller_sku') for r in allocations.values() if r['snapshot'].get('seller_sku')})
    for offset in range(0,len(skus),100):
        rows=db.table('amazon_mf_offers').select('seller_sku,asin,condition,observed_at,listing_state,amazon_quantity').eq('account_id',account['id']).in_('seller_sku',skus[offset:offset+100]).limit(101).execute().data or []
        offers.update({r['seller_sku']:r for r in rows})
    plans=[]
    for lot in lots:
        a=allocations.get(lot['allocation_id']);b=batches.get(a['batch_id']) if a else None
        sku=(a or {}).get('snapshot',{}).get('seller_sku');o=offers.get(sku)
        status='ready'
        if not a or not b:status='missing_lineage'
        elif b['fulfillment_method']!='MF' or b['status'] not in ('completed','partially_listed'):status='batch_not_confirmed'
        elif not sku:status='missing_export_sku'
        elif lot['seller_sku'] not in (None,sku):status='sku_conflict'
        elif not o or o['asin']!=lot['asin'] or not after(o['observed_at'],account['offers_success_at']) or not after(account['offers_success_at'],lot['listed_at']) or not after(o['observed_at'],lot['listed_at']) or not (o['listing_state'] in ('in_stock','out_of_stock','unknown') or (o['listing_state']=='inactive' and (o.get('amazon_quantity') or 0)>0)):status='missing_complete_post_listing_offer'
        elif o['condition']!='new':status='condition_requires_review'
        plans.append({**lot,'exported_sku':sku,'observed_listing_condition':o['condition'] if o else None,'observed_at':o['observed_at'] if o else None,'observed_listing_state':o['listing_state'] if o else None,'observed_listing_quantity':o.get('amazon_quantity') if o else None,'status':status})
    orders=[]
    for offset in range(0,len(skus),50):
        rows=db.table('vw_mf_orders').select('id,amazon_order_id,amazon_order_item_id,seller_sku,asin,condition,ordered,shipped,baseline_shipped,reservation_demand,reserved,stock_removed,reservation_shortage,shipment_shortage').eq('account_id',account['id']).in_('seller_sku',skus[offset:offset+50]).limit(501).execute().data or []
        if len(rows)>500:raise ValueError('Order preview bound exceeded')
        orders.extend(rows)
    baseline={'shipment_shortage_units':sum(r['shipment_shortage'] for r in orders),
      'reservation_shortage_units':sum(r['reservation_shortage'] for r in orders),
      'order_lines':len(orders),'orders':orders}
    return {'mode':'read_only_preview','account_id':account['id'],'offers_success_at':account['offers_success_at'],
      'ledger_baseline':baseline,'purchase_condition_unchanged':True,'acquisition_units_are_not_on_hand':True,
      'lots':plans,'lot_count':len(plans),'acquisition_units':sum(r['quantity'] for r in plans),
      'ready_lots':sum(r['status']=='ready' for r in plans),'ready_acquisition_units':sum(r['quantity'] for r in plans if r['status']=='ready'),
      'ledger_replay_status':'NOT_APPLIED; isolated acceptance required; review shipment/event baseline before recovery'}

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True);args=parser.parse_args()
    load_dotenv();load_dotenv('.env.local',override=True)
    db=create_client(os.environ['SUPABASE_URL'],os.environ['SUPABASE_SERVICE_ROLE_KEY'])
    report=preview(db);encoded=json.dumps(report,sort_keys=True,indent=2)
    target=Path(args.output)
    with target.open('x',encoding='utf-8') as f:f.write(encoded+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ('lots','ledger_baseline')},indent=2))
    print('manifest_sha256='+hashlib.sha256(encoded.encode()).hexdigest())
