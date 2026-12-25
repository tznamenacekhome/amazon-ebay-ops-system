import type { createServerSupabaseClient } from "./_server";

export type FulfillmentMethod = "FBA" | "MF";
export const FBA_CHANNELS = ["Amazon", "AMAZON", "AMAZON_NA", "AFN", "FBA"];
export const MF_CHANNELS = ["DEFAULT", "MFN", "MF", "FBM", "MERCHANT", "MERCHANT_NA"];

export function fulfillmentMethod(value: string | null | undefined): FulfillmentMethod | null {
  const channel = value?.trim().toUpperCase();
  if (FBA_CHANNELS.some(item => item.toUpperCase() === channel)) return "FBA";
  if (MF_CHANNELS.includes(channel || "")) return "MF";
  return null;
}

export function skuCondition(value: string | null | undefined): string | null {
  const condition = value?.trim().toLowerCase().replace(/[ _-]/g, "");
  if (!condition || condition === "unknown") return null;
  if (["11", "new", "newnew"].includes(condition)) return "new";
  return ({ "1": "usedlikenew", "2": "usedverygood", "3": "usedgood", "4": "usedacceptable" } as Record<string, string>)[condition] || condition;
}

type SkuMapping = { asin: string; seller_sku: string; condition: string | null; fulfillment_method: FulfillmentMethod; preferred?: boolean; last_sale_at?: string | null };

function marketplaceId() {
  return process.env.AMAZON_SP_API_MARKETPLACE_ID || process.env.AMAZON_MARKETPLACE_ID || "ATVPDKIKX0DER";
}

function numericExportSku(asin: string, condition: string | null, method: FulfillmentMethod) {
  let number = BigInt("144066263297769815596495629667");
  for (const character of `${asin}:${condition || "unknown"}`) {
    number = BigInt.asUintN(96, (number ^ BigInt(character.charCodeAt(0))) * BigInt("1099511628211"));
  }
  return `${method}-${number % BigInt("10000000000")}`;
}

function validateGeneratedSku(mappings: SkuMapping[], asin: string, condition: string | null, method: FulfillmentMethod, sku: string) {
  if (sku.length > 40) throw new Error(`Generated ${method} MSKU for ${asin} exceeds Amazon's 40-character limit.`);
  if (mappings.some(row => row.seller_sku === sku &&
    (row.asin !== asin || row.fulfillment_method !== method || skuCondition(row.condition) !== condition))) {
    throw new Error(`Generated ${method} MSKU ${sku} conflicts with another listing; review before export.`);
  }
  return sku;
}

function mostRecentlySoldFbaSku(mappings: SkuMapping[], condition: string | null) {
  if (!condition && (new Set(mappings.map(row => skuCondition(row.condition))).size !== 1 || !skuCondition(mappings[0]?.condition))) return null;
  const soldBySku = new Map<string, number | null>();
  for (const row of mappings) {
    // Undefined means a lookup failed or was not performed; null confirms no sale.
    if (row.last_sale_at === undefined) return null;
    const soldAt = row.last_sale_at === null ? null : Date.parse(row.last_sale_at);
    if (soldAt !== null && !Number.isFinite(soldAt)) return null;
    const prior = soldBySku.get(row.seller_sku);
    if (prior === undefined || (soldAt !== null && (prior === null || soldAt > prior))) soldBySku.set(row.seller_sku, soldAt);
  }
  const sold = [...soldBySku].filter((entry): entry is [string, number] => entry[1] !== null).sort((a, b) => b[1] - a[1]);
  return sold.length && (sold.length === 1 || sold[0][1] > sold[1][1]) ? sold[0][0] : null;
}

/** An ASIN alone never identifies a seller listing. Unknown or ambiguous mappings stay blank. */
export function resolveListingSku(mappings: SkuMapping[], asin: string, method: FulfillmentMethod, condition?: string | null) {
  const wantedCondition = skuCondition(condition);
  const matches = mappings.filter(row => row.asin === asin && row.fulfillment_method === method &&
    (!wantedCondition || skuCondition(row.condition) === wantedCondition));
  const preferred = [...new Set(matches.filter(row => row.preferred).map(row => row.seller_sku).filter(Boolean))];
  if (preferred.length) {
    // A condition-specific choice cannot settle which condition an unknown item has.
    if (!wantedCondition && new Set(matches.map(row => skuCondition(row.condition))).size !== 1) return null;
    return preferred.length === 1 ? preferred[0] : null;
  }
  const skus = [...new Set(matches.map(row => row.seller_sku).filter(Boolean))];
  return skus.length === 1 ? skus[0] : null;
}

/** Export-only creation; never reinterpret an FBA listing as an existing MF listing. */
export function resolveMfExportSku(mappings: SkuMapping[], asin: string, condition?: string | null) {
  const wantedCondition = skuCondition(condition);
  const matches = mappings.filter(row => row.asin === asin &&
    (!wantedCondition || skuCondition(row.condition) === wantedCondition));
  const mf = matches.filter(row => row.fulfillment_method === "MF");
  if (mf.length) {
    const sku = resolveListingSku(mf, asin, "MF", condition);
    if (!sku) throw new Error(`Multiple MF MSKUs match ${asin}; review the listing mapping before export.`);
    return sku;
  }
  const fbaMappings = matches.filter(row => row.fulfillment_method === "FBA");
  const fbaSkus = [...new Set(fbaMappings.map(row => row.seller_sku).filter(Boolean))];
  const fba = fbaSkus.length === 1 ? fbaSkus[0] : mostRecentlySoldFbaSku(fbaMappings, wantedCondition);
  const sku = fba ? `MF-${fba}` : numericExportSku(asin, wantedCondition, "MF");
  return validateGeneratedSku(mappings, asin, wantedCondition, "MF", sku);
}

/** Reuse an FBA identity; create an export identifier only when no matching FBA listing exists. */
export function resolveFbaExportSku(mappings: SkuMapping[], asin: string, condition?: string | null, sourceSku?: string | null) {
  // Return recovery already identifies the original FBA listing independently of catalog lookup.
  if (sourceSku?.trim()) return sourceSku.trim();
  const wantedCondition = skuCondition(condition);
  const matches = mappings.filter(row => row.asin === asin && row.fulfillment_method === "FBA" &&
    (!wantedCondition || skuCondition(row.condition) === wantedCondition));
  const existing = resolveListingSku(matches, asin, "FBA", condition);
  if (existing) return existing;
  if (matches.length) throw new Error(`Multiple FBA MSKUs match ${asin}; review the listing mapping before export.`);
  return validateGeneratedSku(mappings, asin, wantedCondition, "FBA", numericExportSku(asin, wantedCondition, "FBA"));
}

export async function fetchListingSkuMappings(db: ReturnType<typeof createServerSupabaseClient>, asins: string[], method: FulfillmentMethod, options: { preferences?: boolean } = {}) {
  const mappings: SkuMapping[] = [];
  const marketplace = marketplaceId();
  for (let offset = 0; offset < asins.length; offset += 100) {
    const chunk = asins.slice(offset, offset + 100);
    const { data, error } = await db.from("amazon_skus")
      .select("asin,seller_sku,condition,fulfillment_channel").eq("marketplace_id", marketplace).in("asin", chunk);
    if (error) throw new Error(`Listing MSKU lookup failed: ${error.message}`);
    for (const row of data || []) {
      if (row.asin && row.seller_sku && fulfillmentMethod(row.fulfillment_channel) === method) {
        mappings.push({ asin: row.asin, seller_sku: row.seller_sku, condition: row.condition, fulfillment_method: method });
      }
    }
    if (method === "MF") {
      const { data: offers, error: offerError } = await db.from("amazon_mf_offers")
        .select("asin,seller_sku,condition,amazon_mf_accounts!inner(marketplace_id,configured)")
        .eq("amazon_mf_accounts.marketplace_id", marketplace).eq("amazon_mf_accounts.configured", true)
        .in("listing_state", ["in_stock", "out_of_stock", "unknown"]).in("asin", chunk);
      if (offerError) throw new Error(`MF listing MSKU lookup failed: ${offerError.message}`);
      for (const row of offers || []) {
        // A SKU currently observed as FBA cannot identify merchant-held stock.
        const otherMethod = (data || []).some(sku => sku.seller_sku === row.seller_sku && fulfillmentMethod(sku.fulfillment_channel) === "FBA");
        if (row.asin && row.seller_sku && !otherMethod) {
          mappings.push({ asin: row.asin, seller_sku: row.seller_sku, condition: row.condition, fulfillment_method: "MF" });
        }
      }
    }
    if (options.preferences === false) continue;
    const { data: preferences, error: preferenceError } = await db.from("amazon_listing_sku_preferences")
      .select("asin,seller_sku,condition").eq("marketplace_id", marketplace)
      .eq("fulfillment_method", method).in("asin", chunk);
    if (preferenceError) throw new Error(`Listing MSKU preference lookup failed: ${preferenceError.message}`);
    for (const preference of preferences || []) {
      const selected = mappings.filter(row => row.asin === preference.asin && row.seller_sku === preference.seller_sku &&
        row.fulfillment_method === method && skuCondition(row.condition) === preference.condition);
      if (!selected.length) {
        throw new Error(`Saved ${method} MSKU ${preference.seller_sku} no longer matches ${preference.asin} (${preference.condition}); review the listing mapping before export.`);
      }
      for (const row of selected) row.preferred = true;
    }
  }
  return mappings;
}

/** Sales are needed only for ambiguous FBA candidates during MF export preparation. */
export async function fetchMfExportSkuMappings(db: ReturnType<typeof createServerSupabaseClient>, asins: string[], existingMfMappings?: SkuMapping[]) {
  const [mf, fba] = await Promise.all([
    existingMfMappings ? Promise.resolve(existingMfMappings) : fetchListingSkuMappings(db, asins, "MF"),
    fetchListingSkuMappings(db, asins, "FBA", { preferences: false }),
  ]);
  const groups = new Map<string, SkuMapping[]>();
  for (const row of fba) {
    const condition = skuCondition(row.condition);
    if (!condition || mf.some(item => item.asin === row.asin && skuCondition(item.condition) === condition)) continue;
    const key = `${row.asin}:${condition}`;
    groups.set(key, [...(groups.get(key) || []), row]);
  }
  const ambiguous = [...groups.values()].filter(rows => new Set(rows.map(row => row.seller_sku)).size > 1).flat();
  // Bound parallel reads and use the indexed exact SKU/ASIN filters; never scan sales history in the browser.
  for (let offset = 0; offset < ambiguous.length; offset += 4) {
    await Promise.all(ambiguous.slice(offset, offset + 4).map(async row => {
      try {
        const { data, error } = await db.from("amazon_sales_order_items")
          .select("sale:amazon_sales_orders!inner(purchase_date)")
          .eq("asin", row.asin).eq("seller_sku", row.seller_sku).gt("quantity_shipped", 0)
          .eq("sale.marketplace_id", marketplaceId()).in("sale.fulfillment_channel", FBA_CHANNELS)
          .in("sale.order_status", ["Shipped", "PartiallyShipped"]).not("sale.purchase_date", "is", null)
          .order("sale(purchase_date)", { ascending: false }).limit(1);
        if (error) {
          console.warn(`FBA sale lookup unavailable for ${row.asin}/${row.seller_sku}; MF export will use its numeric fallback.`);
          return;
        }
        if (!data?.length) { row.last_sale_at = null; return; }
        const sale = (data[0] as unknown as { sale?: { purchase_date?: unknown } }).sale;
        if (typeof sale?.purchase_date === "string" && Number.isFinite(Date.parse(sale.purchase_date))) row.last_sale_at = sale.purchase_date;
      } catch {
        console.warn(`FBA sale lookup unavailable for ${row.asin}/${row.seller_sku}; MF export will use its numeric fallback.`);
      }
    }));
  }
  return [...mf, ...fba];
}

type ExportSkuItem = { asin: string; seller_sku?: string | null; condition?: string | null };

/** A generated identifier must not silently claim another known listing's SKU. */
async function validateExportSkus(db: ReturnType<typeof createServerSupabaseClient>, items: ExportSkuItem[], method: FulfillmentMethod) {
  const selected = items.filter((item): item is typeof item & { seller_sku: string } => Boolean(item.seller_sku));
  function compatible(sku: string, asin: string | null, observedMethod: FulfillmentMethod | null, condition: string | null) {
    return selected.filter(item => item.seller_sku === sku).every(item => item.asin === asin && observedMethod === method &&
      (!skuCondition(item.condition) || skuCondition(item.condition) === skuCondition(condition)));
  }
  for (const item of selected) {
    const condition = skuCondition(item.condition);
    if (selected.some(other => other.seller_sku === item.seller_sku && (other.asin !== item.asin ||
        (condition && skuCondition(other.condition) && condition !== skuCondition(other.condition))))) {
      throw new Error(`${method} MSKU ${item.seller_sku} conflicts with another selected item; review before export.`);
    }
  }
  const skus = [...new Set(selected.map(item => item.seller_sku))];
  for (let offset = 0; offset < skus.length; offset += 100) {
    const chunk = skus.slice(offset, offset + 100);
    const [listings, offers] = await Promise.all([
      db.from("amazon_skus").select("asin,seller_sku,condition,fulfillment_channel")
        .eq("marketplace_id", marketplaceId()).in("seller_sku", chunk),
      db.from("amazon_mf_offers").select("asin,seller_sku,condition,amazon_mf_accounts!inner(marketplace_id,configured)")
        .eq("amazon_mf_accounts.marketplace_id", marketplaceId()).eq("amazon_mf_accounts.configured", true).in("seller_sku", chunk),
    ]);
    if (listings.error || offers.error) throw new Error(`Could not verify ${method} MSKU availability; retry before export.`);
    for (const row of listings.data || []) {
      const observedMethod = fulfillmentMethod(row.fulfillment_channel);
      const condition = skuCondition(row.condition);
      // Match existing MF lookup behavior: an identified MF offer can fill an unknown
      // catalog field, while an explicit FBA method or different condition still conflicts.
      const identifiedOffer = method === "MF" && observedMethod !== "FBA" && (offers.data || []).find(offer =>
        offer.seller_sku === row.seller_sku && offer.asin === row.asin &&
        (!condition || condition === skuCondition(offer.condition)) &&
        compatible(offer.seller_sku, offer.asin, "MF", offer.condition));
      if (identifiedOffer) continue;
      if (!compatible(row.seller_sku, row.asin, observedMethod, row.condition)) throw new Error(`${method} MSKU ${row.seller_sku} conflicts with another listing; review before export.`);
    }
    for (const row of offers.data || []) {
      // A current explicit FBA listing supersedes an older MF offer for the same identity.
      if (method === "FBA" && (listings.data || []).some(listing => listing.seller_sku === row.seller_sku && listing.asin === row.asin &&
          compatible(listing.seller_sku, listing.asin, fulfillmentMethod(listing.fulfillment_channel), listing.condition))) continue;
      if (!compatible(row.seller_sku, row.asin, "MF", row.condition)) throw new Error(`${method} MSKU ${row.seller_sku} conflicts with another listing; review before export.`);
    }
  }
}

export async function validateMfExportSkus(db: ReturnType<typeof createServerSupabaseClient>, items: ExportSkuItem[]) {
  return validateExportSkus(db, items, "MF");
}

export async function validateFbaExportSkus(db: ReturnType<typeof createServerSupabaseClient>, items: ExportSkuItem[]) {
  return validateExportSkus(db, items, "FBA");
}
