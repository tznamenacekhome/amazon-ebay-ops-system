export function isDuplicateCompaction(action: {
  action_type?: string | null; dismiss_reason?: string | null; raw_action_context?: unknown;
  cleanup_source?: string | null; kept_opportunity_id?: string | null;
}) {
  const context = (action.raw_action_context ?? action) as Record<string, unknown>;
  return action.action_type === "dismissed" && action.dismiss_reason === "duplicate_open_asin_opportunity" &&
    context?.cleanup_source === "cleanup_sourcing_duplicate_asin_opportunities" && Boolean(context?.kept_opportunity_id);
}
