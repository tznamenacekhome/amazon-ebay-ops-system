"""Re-evaluate a bounded run's automatic ASIN-compaction dismissals.

Uses normal stored-evidence matching/business evaluation and guarded writes.
Never blindly opens historical rows or overrides operator decisions.
"""
import argparse
import json
from collections import Counter

from sourcing_common import get_supabase_client
from sourcing_database_guard import wait_for_database
from sourcing_automatic_actions import automatically_dismissed
from sourcing_phase3_refresh import Rpc, evaluate_capture, refresh_existing


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-id', required=True)
    parser.add_argument('--apply', action='store_true')
    parser.add_argument('--limit', type=int, default=250)
    args=parser.parse_args()
    if not 1 <= args.limit <= 500:
        raise ValueError('Recovery limit must be between 1 and 500')
    db=get_supabase_client()
    wait_for_database(db)
    rows=(db.table('sourcing_opportunities')
        .select('opportunity_id,asin,status,sourcing_actions(action_type,dismiss_reason,created_at,cleanup_source:raw_action_context->>cleanup_source,kept_opportunity_id:raw_action_context->>kept_opportunity_id)')
        .eq('sourcing_run_id',args.run_id).eq('status','dismissed')
        .order('opportunity_id').limit(args.limit+1).execute().data or [])
    if len(rows)>args.limit:
        raise RuntimeError('Recovery bound reached; select a smaller explicit run/cohort before applying')
    selected=[row for row in rows if automatically_dismissed(row)]
    outcomes=Counter()
    rpc=Rpc()
    for offset in range(0,len(selected),20):
        wait_for_database(db)
        ids=[row['opportunity_id'] for row in selected[offset:offset+20]]
        captures=rpc('sourcing_closeout_capture',{'p_ids':ids})
        for capture in captures:
            if capture['protected']:
                outcomes['protected_'+capture['protected']]+=1
                continue
            patch=evaluate_capture(capture)
            if patch is None:
                outcomes['insufficient_evidence']+=1
                continue
            outcomes['qualified_'+patch['status']]+=1
            if args.apply:
                # Recapture at write time; CAS and active holds remain enforced.
                result=refresh_existing(capture['state']['opportunity']['opportunity_id'])
                outcomes['apply_'+result['result']]+=1
        print('LISTING_OPTIONS_RECOVERY '+json.dumps({'apply':args.apply,'selected':len(selected),
            'processed':min(offset+20,len(selected)),'outcomes':dict(outcomes)}),flush=True)
    print('LISTING_OPTIONS_RECOVERY_COMPLETE '+json.dumps({'apply':args.apply,
        'selected':len(selected),'outcomes':dict(outcomes)}),flush=True)
    return 0


if __name__=='__main__':
    raise SystemExit(main())
