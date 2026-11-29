import { supabase } from '../_supabase';
import { cachedSourcingList } from '../readCache';

export type ImportOutcomes = {
  evaluated: number; newlyPresented: number; businessExcluded: number; nonMatches: number;
  needsReview: number; matchChecksExcluded: number; qualifiedNotPresented: number;
  reused: number; invalid: number; failed: number; pending: number; otherExcluded: number;
};
type SourceRow = { status: string; opportunity_id?: string | null; error?: string | null;
  identity?: string | null; identityFallback?: string | null; platform?: string | null;
  condition?: string | null; conditionReview?: string | null; contents?: string | null;
  reason?: string | null; eligible?: boolean | null; hardBlocks?: unknown; businessChecks?: unknown };
const businessReasons = new Set(['profitability','shipping_unknown','shipping','minimum_profit','minimum_roi',
  'offer_floor','seller_policy','listing_availability','listing_ended','sales_velocity_suppression',
  'asin_blocked','inventory_hold','roi_hold','declined_offer','duplicate_history','historical_exact_negative']);

/** Mutually exclusive source outcomes, not a count of persisted opportunity records. */
export function summarizeImportOutcomes(rows: SourceRow[], presented: Set<string>): ImportOutcomes {
  const result: ImportOutcomes = { evaluated:0,newlyPresented:0,businessExcluded:0,nonMatches:0,
    needsReview:0,matchChecksExcluded:0,qualifiedNotPresented:0,reused:0,invalid:0,failed:0,pending:0,otherExcluded:0 };
  for (const row of rows) {
    if (row.status==='pending') { result.pending++; continue; }
    if (row.status==='failed') { result.failed++; continue; }
    result.evaluated++;
    if (row.status==='invalid') { result.invalid++; continue; }
    if (row.status==='duplicate') { result.reused++; continue; }
    if (!['evaluated','excluded'].includes(row.status)) throw new Error('Unknown Flipmine source outcome');
    if (row.status==='evaluated' && row.opportunity_id && presented.has(row.opportunity_id)) { result.newlyPresented++; continue; }
    // Catalog/location/availability exclusions are business gates, not identity failures.
    if (['blocked','unresolved'].includes(row.platform??'') || /^(?:Cartridge-based platform excluded|Platform excluded|ListingUnavailable:|Excluded by existing catalog eligibility|Excluded by existing sourcing location)/.test(row.error??'')) {
      result.businessExcluded++; continue;
    }
    const identity=row.identity??row.identityFallback;
    if (identity==='non-match') { result.nonMatches++; continue; }
    if (row.condition==='blocked') { result.matchChecksExcluded++; continue; }
    if (identity==='needs_review' || row.conditionReview==='review' || row.contents==='review' || row.reason==='review_threshold') {
      result.needsReview++; continue;
    }
    if (Array.isArray(row.hardBlocks) && row.hardBlocks.length) { result.matchChecksExcluded++; continue; }
    // A qualified item can later disappear through operator actions/deduplication.
    // Do not relabel that historical success as a business failure.
    if (row.eligible===true) { result.qualifiedNotPresented++; continue; }
    const businessChecks=Array.isArray(row.businessChecks)?row.businessChecks as Array<Record<string,unknown>>:[];
    if (businessReasons.has(row.reason??'') || businessChecks.some(c=>c.blocking===true && ['fail','unknown'].includes(String(c.result)))) {
      result.businessExcluded++; continue;
    }
    result.otherExcluded++;
  }
  return result;
}

const fields='row_number,status,error,opportunity_id,'+
  'identity:evaluation->static_rules->identity_comparison->evidenceDecision->>productIdentityVerdict,'+
  'identityFallback:evaluation->identity_comparison->evidenceDecision->>productIdentityVerdict,'+
  'platform:evaluation->static_rules->sourcing_platform_policy->>result,'+
  'condition:evaluation->static_rules->condition_mismatch->>result,'+
  'conditionReview:evaluation->static_rules->condition_review->>result,'+
  'contents:evaluation->static_rules->contents_review->>result,'+
  'reason:evaluation->presentationDecision->primaryReason->>code,'+
  'eligible:evaluation->presentationDecision->eligible,'+
  'hardBlocks:evaluation->static_rules->hard_blocks,businessChecks:evaluation->businessEligibilityChecks';

export async function importOutcomeSummary(tabId:string,total:number,signature:string,read:(url:string)=>Promise<Response>) {
  // Only called after processing stops. Existing revision-aware caching avoids
  // repeated source scans, and invalidates when opportunity presentation changes.
  const cached=await cachedSourcingList(`flipmine-outcomes:${tabId}:${signature}`,false,async()=>{
    const rows:SourceRow[]=[];
    for(let start=0;start<=10000;start+=500){
      const {data,error}=await supabase.from('sourcing_flipmine_rows').select(fields).eq('tab_id',tabId).order('row_number').range(start,start+499);
      if(error)throw new Error('Flipmine outcome breakdown unavailable');
      if(start===10000&&data?.length)throw new Error('Flipmine source bound exceeded');
      rows.push(...(data??[]) as unknown as SourceRow[]);
      if(!data||data.length<500)break;
    }
    if(rows.length!==total)throw new Error('Flipmine outcome rows do not reconcile');
    const query=new URLSearchParams({flipmineTabId:tabId,scope:'all_open',status:'open',sourceMode:'all',format:'flipmine-summary'});
    const response=await read(`/api/sourcing/opportunities?${query}`);const body=await response.json();
    if(!response.ok || !Array.isArray(body.opportunityIds) || body.opportunityIds.length!==body.summary?.total)throw new Error('Flipmine presentation breakdown unavailable');
    return {outcomes:summarizeImportOutcomes(rows,new Set<string>(body.opportunityIds))};
  });
  return (cached.body as {outcomes:ImportOutcomes}).outcomes;
}
