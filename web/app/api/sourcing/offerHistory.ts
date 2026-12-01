import { supabase } from './_supabase';

// A failed account refresh also blocks an older actionable recommendation.
// This is a read-only presentation guard; it does not rewrite evaluation history,
// operator holds or decisions, or retrieve account history from the web process.
export async function guardOfferHistory<T extends {status:string|null;opportunity_type:string|null}>(rows:T[]) {
  const needsHistory=(row:T)=>row.status==='open' && row.opportunity_type==='best_offer';
  if (!rows.some(needsHistory)) return {rows,warning:null};
  const {data,error}=await supabase.from('ebay_offer_history_refresh').select('status,successful_day,error_category').limit(2);
  if (!error && data?.length===1 && data[0].status==='fresh') return {rows,warning:null};
  return {rows:rows.filter(row=>!needsHistory(row)),warning:
    'Best Offer recommendations are paused while buyer offer history is unverified. Saved evaluations and holds are retained; other opportunities remain available.'};
}
