import { supabase } from "./_supabase";
import { isDuplicateCompaction, isWholesaleSeedCleanup, independentCatalogProvenance } from "./automaticActions";

type Listing = {
  asin: string;
  ebay_item_id?: string | null;
  status?: string | null;
  sourcing_seed_asins?: unknown;
  sourcing_ebay_candidates?: { ebay_item_id?: string | null; ebay_legacy_item_id?: string | null; seller_username?: string | null; ebay_title?: string | null } | null;
};

// Browse IDs retain variation identity. A bare legacy ID denotes the parent.
export function listingActionKey(value: string | null | undefined): string | null {
  const id = value?.trim();
  if (!id) return null;
  if (/^\d+$/.test(id)) return `v1|${id}|0`;
  return /^v1\|\d+\|\d+$/.test(id) ? id : null;
}

function rowListingKey(row: Listing) {
  return listingActionKey(row.ebay_item_id) ?? listingActionKey(row.sourcing_ebay_candidates?.ebay_item_id) ??
    listingActionKey(row.sourcing_ebay_candidates?.ebay_legacy_item_id);
}

const conditionReasons = new Set(["incomplete_product", "packaging_damage"]);

function relistingKey(asin: string, candidate: Listing["sourcing_ebay_candidates"]) {
  const seller = candidate?.seller_username?.trim().toLowerCase();
  // Keep meaningful title wording (edition, system, condition) intact.
  const title = candidate?.ebay_title?.trim().toLowerCase().replace(/\s+/g, " ");
  const listing = listingActionKey(candidate?.ebay_item_id ?? candidate?.ebay_legacy_item_id);
  // A generic variation title cannot establish the identity of a selected unit.
  if (!seller || !title || !listing?.endsWith("|0")) return null;
  return JSON.stringify([asin.trim().toUpperCase(), seller, title]);
}

async function fetchConditionRelistingKeys(rows: Listing[]) {
  const wanted = new Set(rows.filter(row => activeStatuses.has(row.status ?? ""))
    .map(row => relistingKey(row.asin, row.sourcing_ebay_candidates)).filter(Boolean));
  const excluded = new Set<string>();
  if (!wanted.size) return excluded;
  const asins = [...new Set(rows.filter(row => activeStatuses.has(row.status ?? "") && relistingKey(row.asin, row.sourcing_ebay_candidates))
    .map(row => row.asin.trim().toUpperCase()))];
  for (let offset = 0; offset < asins.length; offset += 75) {
    for (let start = 0; ; start += 1000) {
      const { data, error } = await supabase.from("sourcing_actions")
        .select("asin,sourcing_ebay_candidates(ebay_item_id,ebay_legacy_item_id,seller_username,ebay_title)")
        .in("asin", asins.slice(offset, offset + 75))
        .in("action_type", ["dismiss", "dismissed"])
        .in("dismiss_reason", [...conditionReasons])
        .order("action_id").range(start, start + 999);
      if (error) throw new Error(`Could not verify sourcing condition dismissals: ${error.message}`);
      for (const action of data ?? []) {
        const candidate = action.sourcing_ebay_candidates as unknown as Listing["sourcing_ebay_candidates"];
        const key = relistingKey(action.asin, candidate);
        if (key && wanted.has(key)) excluded.add(key);
      }
      if ((data ?? []).length < 1000) break;
    }
  }
  return excluded;
}

const activeStatuses = new Set(["open", "rejected", "watching"]);
const decisionActions = ["purchased", "dismiss", "dismissed", "confirmed_exclusion", "confirm_exclusion", "confirmed_valid_match", "mark_valid_match"];

export async function excludeActionedListings<T extends Listing>(rows: T[]): Promise<T[]> {
  const keys = [...new Set(rows.filter(row => activeStatuses.has(row.status ?? "")).map(rowListingKey).filter((key): key is string => Boolean(key)))];
  const purchased = new Set<string>();
  const conditionDismissed = new Set<string>();
  const latestByPair = new Map<string, string>();
  const independentLatestByPair = new Map<string, string>();
  for (let offset = 0; offset < keys.length; offset += 75) {
    const aliases = keys.slice(offset, offset + 75).flatMap(key => key.endsWith("|0") ? [key, key.split("|")[1]] : [key]);
    for (let start = 0; ; start += 1000) {
      const { data, error } = await supabase.from("sourcing_actions")
        .select("action_id,asin,ebay_item_id,action_type,dismiss_reason,cleanup_source:raw_action_context->>cleanup_source,kept_opportunity_id:raw_action_context->>kept_opportunity_id,created_at")
        .in("ebay_item_id", aliases)
        .in("action_type", decisionActions)
        .order("created_at", { ascending: false }).order("action_id", { ascending: false })
        .range(start, start + 999);
      if (error) throw new Error(`Could not verify sourcing listing actions: ${error.message}`);
      for (const action of data ?? []) {
        if (isDuplicateCompaction(action)) continue;
        const key = listingActionKey(action.ebay_item_id);
        if (!key) continue;
        if (action.action_type === "purchased") purchased.add(key);
        if (["dismiss", "dismissed"].includes(action.action_type) && conditionReasons.has(action.dismiss_reason)) conditionDismissed.add(key);
        // Only explicit queue decisions supersede a dismissal; notes, watches,
        // price edits, and unrelated feedback do not silently resurrect it.
        if (!["dismiss", "dismissed", "confirmed_exclusion", "confirm_exclusion", "confirmed_valid_match", "mark_valid_match"].includes(action.action_type)) continue;
        const pair = `${String(action.asin).toUpperCase()}|${key}`;
        if (!latestByPair.has(pair)) latestByPair.set(pair, action.action_type);
        if(!isWholesaleSeedCleanup(action) && !independentLatestByPair.has(pair)) independentLatestByPair.set(pair,action.action_type);
      }
      if ((data ?? []).length < 1000) break;
    }
  }
  const conditionRelistings = await fetchConditionRelistingKeys(rows);
  return rows.filter(row => {
    // Keep purchase and dismissed history visible in their own views. Never
    // mark a duplicate ASIN as purchased: that would corrupt purchase matching.
    if (!activeStatuses.has(row.status ?? "")) return true;
    const key = rowListingKey(row);
    if (!key) return true;
    if (purchased.has(key) || conditionDismissed.has(key)) return false;
    const relisting = relistingKey(row.asin, row.sourcing_ebay_candidates);
    if (relisting && conditionRelistings.has(relisting)) return false;
    const actions=independentCatalogProvenance(row.sourcing_seed_asins,row.asin)?independentLatestByPair:latestByPair;
    const action = actions.get(`${row.asin.toUpperCase()}|${key}`);
    return !action || ["confirmed_valid_match", "mark_valid_match"].includes(action);
  });
}
