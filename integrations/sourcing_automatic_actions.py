"""Automatic queue compaction is not an operator rejection of a listing."""
import math


def is_wholesale_seed_cleanup(action):
    context=action.get('raw_action_context') or action
    return (action.get('action_type')=='dismissed'
            and action.get('dismiss_reason')=='wholesale_title_only_seed_removed'
            and isinstance(context,dict)
            and context.get('cleanup_source')=='cleanup_wholesale_title_only_sourcing')


def independent_catalog_provenance(seed,expected_asin=None):
    if not isinstance(seed,dict):
        return False
    if expected_asin and str(seed.get('asin') or '').upper()!=str(expected_asin).upper():
        return False
    raw=seed.get('raw_context_json') or {}
    if not isinstance(raw,dict):
        return False
    catalog=raw.get('amazon_catalog_identity') or {}
    if not isinstance(catalog,dict):
        return False
    if catalog.get('asin') and str(catalog['asin']).upper()!=str(seed.get('asin') or '').upper():
        return False
    modes=[seed.get('source_mode'),*(raw.get('source_modes') if isinstance(raw.get('source_modes'),list) else [])]
    if not any(isinstance(mode,str) and mode in {'purchased_not_sent','2_purchased_not_sent','recent_sales','1_recently_sold','full_listings','3_catalog_remaining'} for mode in modes):
        return False
    if raw.get('purchase_item_id') and raw.get('purchase_id'):
        return True
    try:
        sold_units=float(seed.get('units_sold_90d') or 0)
    except (TypeError,ValueError):
        sold_units=0
    if seed.get('last_sold_at') and math.isfinite(sold_units) and sold_units>0:
        return True
    listing=raw.get('listing_source') or {}
    if not isinstance(listing,dict):
        return False
    return (listing.get('source_table')=='amazon_skus' and bool(listing.get('marketplace_id'))
            and listing.get('fulfillment_method') in {'FBA','MF'} and bool(seed.get('seller_sku'))
            and listing.get('seller_sku')==seed['seller_sku'])


def is_duplicate_compaction(action):
    context = action.get('raw_action_context') or action
    return (action.get('action_type') == 'dismissed'
            and action.get('dismiss_reason') == 'duplicate_open_asin_opportunity'
            and isinstance(context, dict)
            and context.get('cleanup_source') == 'cleanup_sourcing_duplicate_asin_opportunities'
            and bool(context.get('kept_opportunity_id')))


def automatically_dismissed(existing):
    """Only reconsider fresh scoring; never mass-reopen stored decisions.

    An explicit decision at the same time or later takes precedence. Notes and
    snapshots are not queue decisions. A plain dismissed row stays dismissed.
    """
    decisions = [a for a in existing.get('sourcing_actions', [])
                 if a.get('action_type') in {'dismiss', 'dismissed', 'watch', 'watching',
                    'purchased', 'inventory_snoozed', 'roi_snoozed', 'confirmed_exclusion',
                    'confirm_exclusion', 'confirmed_valid_match', 'mark_valid_match',
                    'matching_feedback', 'block_asin', 'seller_listing_mismatch'}]
    if not decisions:
        return False
    last = max(decisions, key=lambda a: (a.get('created_at') or '', not is_duplicate_compaction(a)))
    return is_duplicate_compaction(last)
