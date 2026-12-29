type Evidence={current_source_valid:boolean;current_physical_overlap:boolean;valuation_id:string;seller_sku:string;asin:string;fnsku:string;snapshot_at:string;quantity:number;total_cost:number|string;basis:string;source_layers:unknown;assumptions:unknown;recorded_gross_sales_cogs:number|string;modeled_gross_sales_cogs:number|string};
export function summarizeQualifiedFifo(rows:Evidence[], latest:string|null, overlaps:{seller_sku:string;asin:string}[]){
 const seen=new Set<string>();
 return rows.map(r=>{
  const total=Number(r.total_cost),recorded=Number(r.recorded_gross_sales_cogs),modeled=Number(r.modeled_gross_sales_cogs);
  if(!r.valuation_id||seen.has(r.valuation_id)||r.basis!=="dated_source_fifo"||!r.seller_sku||!r.asin||!r.fnsku||!Number.isInteger(r.quantity)||r.quantity<=0||!Number.isFinite(total)||total<=0||!Number.isFinite(recorded)||!Number.isFinite(modeled)||!Number.isFinite(Date.parse(r.snapshot_at))||!Array.isArray(r.source_layers)||!r.source_layers.length||!Array.isArray(r.assumptions))throw Error("Invalid qualified FIFO evidence");
  const layers=r.source_layers as {purchase_item_id:string;receipt_item_id:string;remaining_quantity:number;unit_cost:number|string}[];
  const sources=new Set<string>();let quantity=0,amount=0;
  for(const layer of layers){const unit=Number(layer.unit_cost);if(!layer.purchase_item_id||!layer.receipt_item_id||sources.has(layer.purchase_item_id)||!Number.isInteger(layer.remaining_quantity)||layer.remaining_quantity<=0||!Number.isFinite(unit)||unit<=0)throw Error("Invalid qualified source layer");sources.add(layer.purchase_item_id);quantity+=layer.remaining_quantity;amount+=layer.remaining_quantity*unit;}
  if(quantity!==r.quantity||Math.abs(amount-total)>0.00005)throw Error("Qualified source totals differ");
  seen.add(r.valuation_id);
  const is_latest=latest!==null&&Date.parse(latest)===Date.parse(r.snapshot_at);
  const overlap=r.current_physical_overlap||overlaps.some(x=>x.seller_sku===r.seller_sku&&x.asin===r.asin);
  return {...r,total_cost:total,recorded_gross_sales_cogs:recorded,modeled_gross_sales_cogs:modeled,gross_sales_cost_variance:Math.round((modeled-recorded)*10000)/10000,is_latest,overlap,eligible_value:is_latest&&!overlap&&r.current_source_valid===true?total:null};
 });
}
