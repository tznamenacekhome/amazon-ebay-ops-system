"""Retired ASIN-level cleanup, retained as a safe compatibility entry point.

Sharing an ASIN is never a reason to dismiss a qualified eBay listing.
Historical compaction actions remain audit evidence, not operator exclusions.
"""
import argparse


def enforce_one_open_opportunity_per_asin(supabase):
    """Compatibility no-op: never read or mutate operational decisions."""
    return {'eligible_open_unreviewed': 0, 'asins_with_open_opportunities': 0,
            'asins_with_duplicates': 0, 'dismissed_duplicate_opportunities': 0}


def plan_duplicate_cleanup(supabase):
    return {**enforce_one_open_opportunity_per_asin(supabase), 'keepers': {}, 'duplicates': []}


def apply_duplicate_cleanup(supabase, result):
    return 0


def main():
    parser = argparse.ArgumentParser(description='Retired: retain all qualified eBay listings per ASIN.')
    parser.add_argument('--apply', action='store_true', help='Compatibility flag; no changes are made.')
    parser.add_argument('--sample', type=int, default=25)
    parser.parse_args()
    print('ASIN-level cleanup is retired. All qualified listing options are retained; no changes made.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
