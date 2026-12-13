"""Automatic queue compaction is not an operator rejection of a listing."""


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
