type Layer = {amazon_inventory_cogs_layer_id:string;seller_sku:string;asin:string;fnsku:string;snapshot_captured_at:string;quantity_assigned:number;unit_cogs:number|string;total_cogs:number|string;active:boolean;marketplace_id:string;inventory_state:string;allocation_method:string};
export function summarizeExactCosts(layers:Layer[],latestSnapshotAt:string|null){
 const groups=new Map<string,{seller_sku:string;asin:string;fnsku:string;snapshot_at:string;quantity:number;cost:number;is_latest:boolean}>();
 const seen=new Set<string>();
 for(const r of layers){
  const unit=Number(r.unit_cogs),total=Number(r.total_cogs),stamp=Date.parse(r.snapshot_captured_at);
  if(!r.active||r.marketplace_id!=="ATVPDKIKX0DER"||r.inventory_state!=="fulfillable"||r.allocation_method!=="exact_unsold_shipment_receipt"||!r.amazon_inventory_cogs_layer_id||seen.has(r.amazon_inventory_cogs_layer_id)||!r.seller_sku||!r.asin||!r.fnsku||!Number.isFinite(stamp)||!Number.isInteger(r.quantity_assigned)||r.quantity_assigned<=0||!Number.isFinite(unit)||unit<=0||!Number.isFinite(total)||Math.abs(unit*r.quantity_assigned-total)>0.00005)throw Error("Invalid exact receipt cost evidence");
  seen.add(r.amazon_inventory_cogs_layer_id);
  const key=JSON.stringify([r.seller_sku,r.asin,r.fnsku,stamp]);
  const group=groups.get(key)??{seller_sku:r.seller_sku,asin:r.asin,fnsku:r.fnsku,snapshot_at:r.snapshot_captured_at,quantity:0,cost:0,is_latest:latestSnapshotAt!==null&&stamp===Date.parse(latestSnapshotAt)};
  group.quantity+=r.quantity_assigned;group.cost+=total;groups.set(key,group);
 }
 return [...groups.values()].map(r=>({...r,cost:Math.round(r.cost*10000)/10000})).sort((a,b)=>a.seller_sku.localeCompare(b.seller_sku));
}
