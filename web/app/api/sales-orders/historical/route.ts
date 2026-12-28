import { NextResponse } from "next/server";
import { createServerSupabaseClient } from "../../_server";
export async function GET(request: Request) {
 const url=new URL(request.url);const page=Math.max(1,Number(url.searchParams.get("page"))||1);
 try {
  const {data,error,count}=await createServerSupabaseClient().from("vw_inventorylab_reported_sales")
   .select("order_id,seller_sku,asin,channel,source_order_date,quantity,reported_cogs,evidence_status",{count:"exact"})
   .order("source_order_date").order("order_id").range((page-1)*100,page*100-1);
  if(error) throw error;
  return NextResponse.json({rows:data,total:count,page,notice:"Reported historical evidence only. Canonical orders are automatically excluded. Refunds, currency and net profitability are not certified."});
 }catch { return NextResponse.json({error:"Historical evidence could not be loaded"},{status:500}); }
}
