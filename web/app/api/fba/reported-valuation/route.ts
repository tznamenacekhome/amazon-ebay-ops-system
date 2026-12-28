import {NextResponse} from "next/server";
import {createServerSupabaseClient} from "../../_server";
import {summarizeExactCosts} from "./exactPhysicalCost";
export async function GET(){try{
 const db=createServerSupabaseClient();
 const [provider,costs,latest]=await Promise.all([
  db.from("vw_inventorylab_remaining_evidence").select("seller_sku,asin,provider_exported_at,snapshot_at,snapshot_quantity,provider_quantity,provider_net_quantity,reported_value,match_status,homogeneous_positive,verified_zero,snapshot_is_latest,evidence_status").order("match_status").order("seller_sku").limit(1000),
  db.from("amazon_inventory_cogs_layers").select("amazon_inventory_cogs_layer_id,seller_sku,asin,fnsku,snapshot_captured_at,quantity_assigned,unit_cogs,total_cogs,active,marketplace_id,inventory_state,allocation_method").eq("active",true).eq("allocation_method","exact_unsold_shipment_receipt").limit(1001),
  db.from("amazon_fba_inventory_snapshots").select("captured_at").order("captured_at",{ascending:false}).limit(1)
 ]);
 if(provider.error||costs.error||latest.error||costs.data.length>1000)throw Error("Evidence lookup failed");
 return NextResponse.json({rows:provider.data,physicalCosts:summarizeExactCosts(costs.data,latest.data[0]?.captured_at??null),notice:"Exact receipt costs are recorded MBOP acquisition cost layers. Provider-reported remaining values are separate evidence; do not add them to inventory totals."});
}catch{return NextResponse.json({error:"Could not load reported valuation"},{status:500});}}
