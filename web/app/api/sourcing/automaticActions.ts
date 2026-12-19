export function isDuplicateCompaction(action: {
  action_type?: string | null; dismiss_reason?: string | null; raw_action_context?: unknown;
  cleanup_source?: string | null; kept_opportunity_id?: string | null;
}) {
  const context = (action.raw_action_context ?? action) as Record<string, unknown>;
  return action.action_type === "dismissed" && action.dismiss_reason === "duplicate_open_asin_opportunity" &&
    context?.cleanup_source === "cleanup_sourcing_duplicate_asin_opportunities" && Boolean(context?.kept_opportunity_id);
}

export function isWholesaleSeedCleanup(action: {
  action_type?: string | null; dismiss_reason?: string | null; raw_action_context?: unknown;
  cleanup_source?: string | null;
}) {
  const context = (action.raw_action_context ?? action) as Record<string, unknown>;
  return action.action_type === 'dismissed' && action.dismiss_reason === 'wholesale_title_only_seed_removed' &&
    context?.cleanup_source === 'cleanup_wholesale_title_only_sourcing';
}

export function independentCatalogProvenance(value: unknown,expectedAsin?:string) {
  const obj = (v: unknown): Record<string, unknown> => v && typeof v === 'object' && !Array.isArray(v) ? v as Record<string, unknown> : {};
  const seed=obj(value),raw=obj(seed.raw_context_json),catalog=obj(raw.amazon_catalog_identity);
  if(expectedAsin && String(seed.asin??'').toUpperCase()!==expectedAsin.toUpperCase()) return false;
  if(catalog.asin && String(catalog.asin).toUpperCase()!==String(seed.asin??'').toUpperCase()) return false;
  const modes=[seed.source_mode,...(Array.isArray(raw.source_modes)?raw.source_modes:[])];
  if(!modes.some(mode=>['purchased_not_sent','2_purchased_not_sent','recent_sales','1_recently_sold','full_listings','3_catalog_remaining'].includes(String(mode)))) return false;
  if(raw.purchase_item_id && raw.purchase_id) return true;
  if(seed.last_sold_at && Number.isFinite(Number(seed.units_sold_90d)) && Number(seed.units_sold_90d)>0) return true;
  const listing=obj(raw.listing_source);
  return listing.source_table==='amazon_skus' && Boolean(listing.marketplace_id) &&
    ['FBA','MF'].includes(String(listing.fulfillment_method)) && Boolean(seed.seller_sku) && listing.seller_sku===seed.seller_sku;
}
