import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {resolve,dirname} from 'node:path';
import {createRequire} from 'node:module';
import {fileURLToPath} from 'node:url';
import ts from 'typescript';

const require=createRequire(import.meta.url),base=dirname(fileURLToPath(import.meta.url));
const A='B000000001',B='B000000002',C='B000000003';
const now=new Date('2026-12-20T18:00:00Z'),NativeDate=Date;
globalThis.Date=class extends NativeDate{constructor(...args){super(...(args.length?args:[now]));}};
const tables={
 amazon_mf_accounts:[{id:'us',configured:true,marketplace_id:'ATVPDKIKX0DER'},{id:'foreign',configured:true,marketplace_id:'OTHER'}],
 vw_mf_inventory_listings:[{account_id:'us',seller_sku:'mf-a',condition:'new',asin:A,listing_state:'in_stock',amazon_listed_quantity:3},
   {account_id:'us',seller_sku:'mf-b',condition:'new',asin:B,listing_state:'in_stock',amazon_listed_quantity:4},
   {account_id:'foreign',asin:A,listing_state:'in_stock',amazon_listed_quantity:99},
   {account_id:'us',asin:A,listing_state:'inactive',amazon_listed_quantity:99}],
 amazon_skus:[{asin:A,landed_price:null,listing_price:18,fulfillment_channel:'DEFAULT',listing_status:'Active'},
   {asin:A,landed_price:25,listing_price:25,fulfillment_channel:'AMAZON_NA',listing_status:'Active'},
   {asin:A,landed_price:1,listing_price:1,fulfillment_channel:'AMAZON_NA',listing_status:'Inactive'}],
 amazon_fba_inventory_snapshots:[{asin:A,captured_at:'2026-12-20',total_quantity:null,fulfillable_quantity:2,inbound_working_quantity:1,reserved_quantity:1},
   {asin:A,captured_at:'2026-12-19',total_quantity:99}],
 purchase_items:[{item_id:'p',asin:A,quantity:2,current_status:'delivered',marketplace:'Amazon'},
   {item_id:'r',asin:A,quantity:1,current_status:'received',marketplace:'Amazon'},
   {item_id:'o',asin:A,quantity:5,current_status:'listed',marketplace:'Amazon'},
   {item_id:'personal',asin:A,quantity:99,current_status:'received',exclude_from_purchase_reporting:true},
   {item_id:'return',asin:A,quantity:99,current_status:'return_pending'},
   {item_id:'ebay',asin:A,quantity:99,current_status:'received',marketplace:'eBay'}],
 fba_shipment_items:[{item_id:'o',quantity:5,received_quantity:1,available_quantity:1,outbound_remaining_quantity:null,included:true,
   fba_shipments:{shipment_code:'valid',workflow_status:'shipped'}},
   {item_id:'o',quantity:99,included:false,fba_shipments:{shipment_code:'excluded'}},
   {item_id:'o',quantity:99,fba_shipments:{shipment_code:'legacy_listed_no_shipment_id'}}],
 amazon_sales_order_items:[{amazon_order_id:'latest',asin:A,quantity_ordered:2,item_price_amount:100},
   {amazon_order_id:'mid',asin:A,quantity_ordered:3,item_price_amount:90},
   {amazon_order_id:'old',asin:A,quantity_ordered:4,item_price_amount:80},
   {amazon_order_id:'ancient',asin:A,quantity_ordered:5,item_price_amount:50},
   {amazon_order_id:'cancelled',asin:A,quantity_ordered:99,item_price_amount:9900}],
 amazon_sales_orders:[{amazon_order_id:'latest',purchase_date:'2026-12-19T12:00:00Z',order_status:'Shipped'},
   {amazon_order_id:'mid',purchase_date:'2026-09-10T12:00:00Z',order_status:'Shipped'},
   {amazon_order_id:'old',purchase_date:'2026-05-01T12:00:00Z',order_status:'Shipped'},
   {amazon_order_id:'ancient',purchase_date:'2025-01-01T12:00:00Z',order_status:'Shipped'},
   {amazon_order_id:'cancelled',purchase_date:'2026-12-20T12:00:00Z',order_status:'Canceled'}],
 amazon_sales_profitability:[{amazon_order_id:'latest',asin:A,quantity:2,sale_price:120}],
};
let reads=[],failure=false;
const db={from(table){const filters=[],orders=[];let range,limit;const q=new Proxy({}, {get(_,method){
 if(method==='then')return done=>{
  reads.push({table,filters});let rows=[...(tables[table]??[])];
  for(const [op,key,value,other] of filters){if(op==='in')rows=rows.filter(r=>value.includes(r[key]));if(op==='eq')rows=rows.filter(r=>r[key]===value);if(op==='not'&&value==='is'&&other===null)rows=rows.filter(r=>r[key]!=null);}
  for(const [key,opt] of [...orders].reverse())rows.sort((a,b)=>String(a[key]).localeCompare(String(b[key]))*(opt?.ascending===false?-1:1));
  if(range)rows=rows.slice(range[0],range[1]+1);if(limit)rows=rows.slice(0,limit);
  return Promise.resolve(done({data:rows,error:failure?{message:'offline fixture'}:null}));
 };
 if(['select','eq','in','not','order','limit','range'].includes(method))return (...args)=>{if(method==='order')orders.push(args);else if(method==='range')range=args;else if(method==='limit')limit=args[0];else if(method!=='select')filters.push([method,...args]);return q;};
 throw Error('Unexpected write/query method '+String(method));
 }});return q;}};
const cache=new Map();
function load(file){file=resolve(file);if(cache.has(file))return cache.get(file);const out={};cache.set(file,out);
 new Function('require','exports',ts.transpileModule(readFileSync(file,'utf8'),{compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022}}).outputText)(name=>{
  if(name==='server-only')return {};
  if(name.endsWith('/_server'))return {createServerSupabaseClient:()=>db};
  if(name==='next/server')return {NextResponse:{json:(body,options={})=>({body,status:options.status??200,headers:new Headers(options.headers)})}};
  if(name.startsWith('.'))return load(resolve(dirname(file),name+'.ts'));return require(name);
 },out);return out;}
const shared=load(resolve(base,'../../_amazonItemContext.ts')),route=load(resolve(base,'route.ts'));
const invoke=asins=>route.GET(new Request('https://mbop.midnightblueenterprises.com/api/receiving/amazon-context'+(asins==null?'':'?asins='+encodeURIComponent(asins))));
for(const bad of [null,'','BAD',A+',BAD',Array(51).fill(A).join(',')]){reads=[];assert.equal((await invoke(bad)).status,400);assert.equal(reads.length,0);}
reads=[];const result=await invoke(` ${A.toLowerCase()} ,${A},${B},${C}`);
assert.equal(result.status,200);assert.equal(result.headers.get('cache-control'),'no-store');
const a=result.body.contexts[A];
assert.equal(a.myPrice,18,'Missing landed price falls back to the observed listing price');
assert.equal(a.myPriceFulfillment,'mf','Amazon DEFAULT is MF');
assert.equal(a.myQuantity,7,'FBA fallback components plus configured current MF stock');
assert.equal(a.myPipelineQuantity,6);assert.deepEqual([a.myPurchasedQuantity,a.myReceivedQuantity,a.myOutboundQuantity],[2,1,3]);
assert.equal(a.lastSalePrice,60,'Normalize profitability line amount per unit');
assert.equal(a.lastSoldAt,'2026-12-19T12:00:00Z','Cancelled newer order must be excluded');
assert.deepEqual([a.unitsSold90d,a.unitsSold120d,a.unitsSold365d],[2,5,9]);
assert.equal(result.body.contexts[B].myQuantity,4);assert.equal(result.body.contexts[B].myPrice,null);
assert.equal(result.body.contexts[C].lastSalePrice,null);assert.equal(result.body.contexts[C].myPrice,null);
assert.equal(result.body.contexts[C].myQuantity,0);
assert.deepEqual(Object.fromEntries(await shared.fetchAmazonItemContextByAsin([A,B,C])),result.body.contexts,'Receiving uses the same reference owner as Opportunities');
assert(reads.filter(r=>!['amazon_mf_accounts','amazon_fba_inventory_snapshots'].includes(r.table)).every(r=>r.filters.some(([op,key])=>op==='in'&&['asin','item_id','amazon_order_id','account_id'].includes(key))),'Detail lookups remain scoped');
tables.amazon_skus[1].landed_price=18;assert.equal((await invoke(A)).body.contexts[A].myPriceFulfillment,'fba','Equal prices retain the existing FBA tie preference');
failure=true;const log=console.error;console.error=()=>{};assert.equal((await invoke(A)).status,503);console.error=log;
globalThis.Date=NativeDate;
console.log('Amazon reference API: shared results, per-unit sales, cancelled orders, 90/120/365 counts, FBA/MF stock, pipeline, missing-price fallback, explicit fulfillment, ASIN bounds and read failures passed.');
