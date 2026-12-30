"""Create and run the unified daily quota-based sourcing discovery job."""

from __future__ import annotations

import argparse
import subprocess
import sys
import uuid
from pathlib import Path

from ebay_api_limits import browse_call_budget, fetch_browse_quota
from ebay_browse_budget import pending_import_reserve
from sourcing_common import get_supabase_client


ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    args = parse_args()
    step = [
        "integrations/run_daily_catalog_sourcing.py",
        "--queue-limit",
        str(args.queue_limit),
        "--seed-chunk-size",
        str(args.seed_chunk_size),
        "--max-results-per-asin",
        str(args.max_results_per_asin),
    ]
    if args.browse_quota_reserve:
        step.extend(["--browse-quota-reserve", str(args.browse_quota_reserve)])
    if args.max_api_calls is not None:
        step.extend(["--max-api-calls", str(args.max_api_calls)])
    for pass_number in range(1, args.max_daily_passes + 1):
        print(f"Daily sourcing discovery pass {pass_number}: daily_catalog_sourcing", flush=True)
        run_id = str(uuid.uuid4())
        subprocess.run([sys.executable, *step, '--run-id', run_id], cwd=ROOT, check=True)
        # Raw quota includes protected discovery/operational headroom. It cannot
        # authorize another pass after the actual evaluator has paused. Correlate
        # the exact child receipt, never another job's latest run.
        receipt = (get_supabase_client().table('sourcing_runs').select('status,stop_reason')
                   .eq('sourcing_run_id', run_id).single().execute().data)
        if not receipt or receipt.get('status') not in {'completed','partial'}:
            raise RuntimeError('Catalog child did not persist a valid terminal receipt')
        if receipt.get('stop_reason') == 'cycle_completed':
            # The catalog runner already rolls through further cycles, excluding
            # games searched/attempted in this invocation. A fresh invocation
            # forgets that set and needlessly searches the entire catalog again.
            print('Catalog discovery coverage finished; retaining listing exceptions without repeating the catalog.',flush=True)
            return 0
        if receipt.get('stop_reason') in {'ebay_rate_limited','quota_reserve_reached',
                'unresolved_listing_work','manual_chunk_limit','enrichment_headroom'}:
            print(f"Catalog pass retained as {receipt['status']}: {receipt['stop_reason']}; no immediate retry.",flush=True)
            return 0
        remaining = browse_call_budget(fetch_browse_quota(), args.browse_quota_reserve + pending_import_reserve())
        if remaining is None or remaining <= 0:
            return 0
        if args.max_api_calls is not None:
            return 0
        print(f"Browse quota still has {remaining} usable calls; starting another coverage pass.", flush=True)
    raise RuntimeError(
        f"Browse quota remained after {args.max_daily_passes} sourcing passes; refusing an unbounded loop."
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run daily MBOP sourcing discovery against the eBay Browse quota.")
    parser.add_argument("--run-type", choices=["full_listings", "recent_sales", "daily_catalog_sourcing"], default="daily_catalog_sourcing", help="Ignored compatibility option; daily sourcing is unified.")
    parser.add_argument("--seed-limit", type=int, default=5000, help="Ignored compatibility option from the old split workflow.")
    parser.add_argument("--queue-limit", type=int, default=20000)
    parser.add_argument("--seed-chunk-size", type=int, default=50)
    parser.add_argument("--max-results-per-asin", type=int, default=200)
    parser.add_argument("--browse-quota-reserve", type=int, default=0)
    parser.add_argument("--max-api-calls", type=int, default=None, help="Diagnostic cap only; production uses live quota.")
    parser.add_argument("--max-daily-passes", "--max-weekday-passes", dest="max_daily_passes", type=int, default=5, help="Bounded coverage passes per daily run, including weekends.")
    return parser.parse_args()


if __name__ == "__main__":
    raise SystemExit(main())
