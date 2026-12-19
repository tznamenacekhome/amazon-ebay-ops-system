import { supabase } from './_supabase';

// Account refresh failures are advisory. Listing-specific retained offer floors
// remain enforced by declinedOffers; lack of fresh history is never a global veto.
export async function guardOfferHistory<T extends {status:string|null;opportunity_type:string|null}>(rows:T[]) {
  const needsHistory=(row:T)=>row.status==='open' && row.opportunity_type==='best_offer';
  if (!rows.some(needsHistory)) return {rows,warning:null};
  const {data,error}=await supabase.from('ebay_offer_history_refresh').select('status,successful_day,error_category').limit(2);
  if (!error && data?.length===1 && data[0].status==='fresh') return {rows,warning:null};
  return {rows,warning:
    'Buyer offer history has not been refreshed. Best Offer recommendations remain available; recorded prior offers still apply, and newer offers may be missing.'};
}

export async function fetchPriorOfferPresence(listingIds: Array<string | null | undefined>) {
  const ids = [...new Set(listingIds.filter((id): id is string => typeof id === 'string' && /^\d+$/.test(id)))];
  const known = new Set<string>();
  for (let offset = 0; offset < ids.length; offset += 100) {
    const { data, error } = await supabase.from('vw_sourcing_prior_offer_presence')
      .select('ebay_legacy_item_id').in('ebay_legacy_item_id', ids.slice(offset, offset + 100));
    if (error) return { known, available: false };
    for (const row of data || []) known.add(row.ebay_legacy_item_id);
  }
  return { known, available: true };
}
