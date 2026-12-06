"""Reassociate saved eBay return artifacts to their exact purchase lines.

Dry run by default. Uses stored eBay snapshots only; no provider calls or DDL.
"""
import argparse
import json
import sys
import os
from urllib.parse import urlparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'integrations'))
from dotenv import load_dotenv
import ebay_sync_order_problem_returns as sync


def repair(db, order_id, expected_purchase_id, apply=False):
    purchase = sync.find_purchase_for_order(db, order_id)
    if not purchase or purchase['purchase_id'] != expected_purchase_id:
        raise ValueError('Purchase identity did not match the expected target')
    cases = db.table('order_problem_cases').select('problem_case_id,raw_ebay_json,updated_at').eq('purchase_id', expected_purchase_id).execute().data or []
    snapshots = []
    for case in cases:
        # Load only this order's case history, with a hard bound and deterministic paging.
        for offset in range(0, 10001, 500):
            events = (db.table('order_problem_events').select('event_at,raw_json').eq('problem_case_id', case['problem_case_id'])
                      .order('event_at').order('problem_event_id').range(offset, offset+499).execute().data or [])
            if offset == 10000 and events:
                raise ValueError('Order history exceeds the repair bound')
            snapshots.extend((event['event_at'], event.get('raw_json') or {}) for event in events)
            if len(events) < 500: break
        snapshots.append((case['updated_at'], case.get('raw_ebay_json') or {}))
    latest = {}
    for timestamp, raw in sorted(snapshots, key=lambda row: row[0]):
        if raw.get('returnId') and (raw.get('orderId') or (raw.get('_searchSummary') or {}).get('orderId')) == order_id:
            latest[str(raw['returnId'])] = raw
    if not latest:
        raise ValueError('No saved return artifacts found for target order')
    mapped = [sync.map_return(raw, db) for raw in latest.values()]
    if any(row is None for row in mapped):
        raise ValueError('A saved return could not be mapped; no repair applied')
    if len({row['purchase_item_id'] for row in mapped}) != len(mapped):
        raise ValueError('Multiple returns map to one item; no repair applied')
    # Validate every episode before performing the first update.
    for row in mapped:
        sync.find_existing_case(db, row)
    preview = [{key: row.get(key) for key in ('supplier_order_id','purchase_item_id','ebay_return_id','workflow_state','return_tracking_number','ebay_action_url')} for row in mapped]
    print(json.dumps({'mode':'apply' if apply else 'dry-run','returns':preview}, indent=2))
    if apply:
        for row in mapped:
            print(row['ebay_return_id'], sync.upsert_order_problem_case(db, row))
    return preview


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--order-id', required=True)
    parser.add_argument('--expected-purchase-id', required=True)
    parser.add_argument('--expected-project-ref', required=True)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    load_dotenv(ROOT / '.env')
    load_dotenv(ROOT / '.env.local')
    load_dotenv(ROOT / 'web' / '.env.local')
    if urlparse(os.environ.get('SUPABASE_URL', '')).hostname != f'{args.expected_project_ref}.supabase.co':
        raise ValueError('Supabase project does not match the expected target')
    repair(sync.get_supabase_client(), args.order_id, args.expected_purchase_id, args.apply)
