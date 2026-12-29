import {NextResponse} from "next/server";
import {createServerSupabaseClient} from "../../_server";
import {summarizeExactCosts} from "./exactPhysicalCost";
import {summarizeOwnerEstimates} from "./ownerEstimates";
import {summarizeQualifiedFifo} from "./qualifiedFifoCost";
async function paged<T>(query:()=>{range:(from:number,to:number)=>PromiseLike<{data:T[]|null;error:unknown}>}):Promise<T[]>{
 const rows:T[]=[];for(let offset=0;offset<10000;offset+=500){const result=await query().range(offset,offset+499);if(result.error||!result.data)throw Error("Evidence lookup failed");rows.push(...result.data);if(result.data.length<500)return rows;}throw Error("Evidence exceeds bounded lookup");
}
export async function GET(){try{
 const db=createServerSupabaseClient();
 const [provider,costs,latest,qualified,estimates]=await Promise.all([
  paged(()=>db.from("vw_inventorylab_remaining_evidence").select("seller_sku,asin,provider_exported_at,snapshot_at,snapshot_quantity,provider_quantity,provider_net_quantity,reported_value,match_status,homogeneous_positive,verified_zero,snapshot_is_latest,evidence_status").order("match_status").order("seller_sku")),
  paged(()=>db.from("amazon_inventory_cogs_layers").select("amazon_inventory_cogs_layer_id,seller_sku,asin,fnsku,snapshot_captured_at,quantity_assigned,unit_cogs,total_cogs,active,marketplace_id,inventory_state,allocation_method").eq("active",true).eq("allocation_method","exact_unsold_shipment_receipt").order("amazon_inventory_cogs_layer_id")),
  db.from("amazon_fba_inventory_snapshots").select("captured_at").order("captured_at",{ascending:false}).limit(1),
  paged(()=>db.from("vw_qualified_fifo_valuation_evidence").select("current_source_valid,current_physical_overlap,valuation_id,seller_sku,asin,fnsku,snapshot_at,quantity,total_cost,basis,source_layers,assumptions,recorded_gross_sales_cogs,modeled_gross_sales_cogs").order("valuation_id")),
  paged(()=>db.from("vw_owner_inventory_estimate_evidence").select("*").order("estimate_id"))
 ]);
 if(latest.error)throw Error("Evidence lookup failed");
 return NextResponse.json({ownerEstimates:summarizeOwnerEstimates(estimates),rows:provider,qualifiedFifoCosts:summarizeQualifiedFifo(qualified,latest.data[0]?.captured_at??null,[]),physicalCosts:summarizeExactCosts(costs,latest.data[0]?.captured_at??null),notice:"Exact receipt costs are recorded MBOP acquisition cost layers. Provider-reported remaining values are separate evidence; do not add them to inventory totals."});
}catch{return NextResponse.json({error:"Could not load reported valuation"},{status:500});}}
