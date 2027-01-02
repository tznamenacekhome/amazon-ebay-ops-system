import { supabase } from "./_supabase";

type OfferOpportunity = {
  matching_diagnostics_json?: unknown;
  opportunity_type: string | null;
  max_offer_price: number | null;
  sourcing_ebay_candidates?: {
    ebay_item_id: string | null;
    ebay_legacy_item_id: string | null;
    raw_ebay_json: unknown;
  } | null;
};

export function declinedOfferListingId(row: OfferOpportunity): string | null {
  const candidate = row.sourcing_ebay_candidates;
  const browseId = candidate?.ebay_item_id ?? "";
  // A parent listing's offer cannot safely suppress a different variation.
  const parts = browseId.split("|");
  if (parts.length === 3 && parts[2] !== "0") return null;
  const raw = candidate?.raw_ebay_json as { price?: { currency?: string; convertedFromCurrency?: string } } | null;
  if (raw?.price?.convertedFromCurrency && raw.price.convertedFromCurrency !== "USD") return null;
  if (raw?.price?.currency && raw.price.currency !== "USD") return null;
  const id = candidate?.ebay_legacy_item_id || (parts.length === 3 ? parts[1] : browseId);
  return /^\d+$/.test(id) ? id : null;
}

export function isDeclinedOfferSuppressed(row: OfferOpportunity, declined: Map<string, number>): boolean {
  const id = declinedOfferListingId(row);
  const amount = id ? declined.get(id) : undefined;
  if (amount === undefined || !Number.isFinite(amount) || amount <= 0) return false;
  const diagnostics = row.matching_diagnostics_json as { repeat_offer_max_price?: number | null } | null;
  const cap = diagnostics?.repeat_offer_max_price;
  // Old scores and missing Keepa averages cannot establish eligibility.
  if (cap == null || !Number.isFinite(cap)) return true;
  return Math.round(cap * 100) < Math.round(amount * 100) + 100;
}

export async function excludeDeclinedOffers<T extends OfferOpportunity>(rows: T[]): Promise<T[]> {
  const ids = [...new Set(rows.map(declinedOfferListingId).filter((id): id is string => id !== null))];
  const declined = new Map<string, number>();
  for (let offset = 0; offset < ids.length; offset += 100) {
    const { data, error } = await supabase.from("vw_sourcing_offer_limits")
      .select("ebay_legacy_item_id,declined_offer_amount").in("ebay_legacy_item_id", ids.slice(offset, offset + 100));
    if (error) throw new Error(`Could not verify declined eBay offers: ${error.message}`);
    for (const row of data ?? []) declined.set(row.ebay_legacy_item_id, Number(row.declined_offer_amount));
  }
  // Presentation-only suppression preserves Watch, matching feedback, and
  // purchase history. Every new run is checked against the same listing record.
  return rows.filter((row) => !isDeclinedOfferSuppressed(row, declined));
}
