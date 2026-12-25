import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import ts from "typescript";
function module(file,require=()=>{throw Error("Unexpected import");}){const out={};new Function("exports","require",ts.transpileModule(readFileSync(new URL(file,import.meta.url),"utf8"),{compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022}}).outputText)(out,require);return out;}
const helpers=module("./listingBatch.ts"),exporter=module("../api/fba-shipments/inventoryLabExport.ts");
const skuIdentity=module("../api/amazonSkuIdentity.ts");
const contentsHelper=module("../api/amazon-listing-batches/batchContents.ts");
const id="00000000-0000-0000-0000-000000000001",item="00000000-0000-0000-0000-000000000002",other="00000000-0000-0000-0000-000000000003";
const detail={item_id:item,purchase_id:other,source_type:"purchase_item",asin:"B07RCCHQLD",amazon_title:"Game",quantity:3,unit_cost:12.34,order_date:"2026-01-01",received_date:"2026-01-05",condition:"new",supplier:"eBay"};
let existing=null,calls=[],preparations=0,history=[],missingSku=false,lookupMappings=[],contentsFixture=null,readTables=[],draftSourceRows=[],validationError=null,skuValidations=[],fbaSkuValidations=[];
const db={from:(table)=>{readTables.push(table);return {select(){return this;},eq(){return this;},order(){return this;},async in(){return {data:draftSourceRows};},async single(){return {data:contentsFixture};},async limit(){return {data:history};},async maybeSingle(){return {data:existing};}};},async rpc(name,args){calls.push({name,args});return {data:{id,export_csv:args.p_csv}};}};
const route=module("../api/amazon-listing-batches/route.ts",name=>{
 if(name==="next/server")return {NextRequest:class{constructor(url){this.url=String(url);}},NextResponse:{json:(body,options)=>({status:options?.status||200,json:async()=>body})}};
 if(name==="../_server")return {createServerSupabaseClient:()=>db,requireAdminApiToken:()=>null};
 if(name==="../fba-shipments/route")return {GET:async request=>{preparations++;const method=new URL(request.url).searchParams.get("method"),sku=detail.seller_sku||(missingSku?null:method==="MF"?"MF-ONLY-SKU":"FBA-ONLY-SKU");return {ok:true,json:async()=>({rows:[{asin:detail.asin,fulfillment_method:method,msku:sku,title:"Game",system:"PS 4",sell_price:47.99,details:[{...detail,fulfillment_method:method,seller_sku:sku},{...detail,fulfillment_method:method,seller_sku:sku,item_id:other,unit_cost:20}]}]})};}};
 if(name.endsWith("amazonSkuIdentity"))return {...skuIdentity,fetchListingSkuMappings:async(_db,_asins,method)=>lookupMappings.filter(row=>row.fulfillment_method===method),fetchMfExportSkuMappings:async()=>lookupMappings,validateMfExportSkus:async(_db,items)=>{skuValidations.push(items.map(item=>({...item})));if(validationError)throw Error(validationError);},validateFbaExportSkus:async(_db,items)=>{fbaSkuValidations.push(items.map(item=>({...item})));if(validationError)throw Error(validationError);}};
 if(name==="./batchContents")return contentsHelper;
 if(name.endsWith("inventoryLabExport"))return exporter;
 if(name.endsWith("listingBatch"))return helpers;
 throw Error(name);
});
async function request(body){return route.POST({url:"https://mbop.example/api/amazon-listing-batches",json:async()=>({id,local:"2026-01-17T17:42",method:"MF",...body})});}
let response=await request({action:"export",quantities:{[item]:"2",[other]:"0"}});assert.equal(response.status,200);
let call=calls.at(-1);assert.equal(call.args.p_reference,"MF 2026-01-17 05:42 PM");assert.equal(call.args.p_allocations.length,1);assert.equal(call.args.p_allocations[0].quantity,2);assert.equal(call.args.p_allocations[0].purchase_id,other);assert.equal(call.args.p_allocations[0].condition,"new");assert.equal(call.args.p_allocations[0].unit_cost,12.34);assert.ok(!call.args.p_csv.includes("FBA-ONLY-SKU"));assert.ok(call.args.p_csv.includes('"12.34","47.99","2"'));
assert.ok(call.args.p_csv.includes("MF-ONLY-SKU"));
assert.equal(call.args.p_allocations[0].fulfillment_method,"MF");
const csv=call.args.p_csv;calls=[];existing={id,export_csv:csv,fulfillment_method:"MF"};const before=preparations;response=await request({action:"export",quantities:{[item]:"99"}});assert.equal(response.status,200);assert.equal((await response.json()).export_csv,csv);assert.equal(preparations,before);assert.equal(calls.length,0);
response=await request({action:"export",method:"FBA",quantities:{[item]:"1"}});assert.equal(response.status,400);assert.match((await response.json()).error,/different fulfillment method/);
existing=null;response=await request({action:"draft",quantities:{[item]:"0",[other]:"1"}});assert.equal(response.status,200);assert.deepEqual(calls.at(-1).args.p_selection,{[item]:"0",[other]:"1"});
response=await request({action:"export",quantities:{[item]:"1.5"}});assert.equal(response.status,400);
response=await request({action:"export",quantities:{"00000000-0000-0000-0000-000000000099":"1"}});assert.equal(response.status,400);
history = [
 {fulfillment_method:"MF",allocations:[{quantity:3,listed_quantity:1,snapshot:{unit_cost:"12.34"}},{quantity:2,listed_quantity:2,snapshot:{unit_cost:20}}]},
 {fulfillment_method:"MF",allocations:[{quantity:1,listed_quantity:1,snapshot:{unit_cost:0}}]},
 {fulfillment_method:"MF",allocations:[{quantity:1,listed_quantity:0,snapshot:{unit_cost:null}}]},
 {fulfillment_method:"MF",allocations:[]},
 {fulfillment_method:"MF",allocations:[{quantity:3,listed_quantity:1,transferred_quantity:2,snapshot:{unit_cost:"12.34"}}]},
 {fulfillment_method:"FBA",allocations:[{quantity:1,listed_quantity:1,snapshot:{unit_cost:20}}]},
];
const listed = await route.GET({nextUrl:new URL("https://mbop.example/api/amazon-listing-batches")});
assert.equal(listed.status,200);
const listedRows = (await listed.json()).rows;
assert.deepEqual(listedRows.map(row=>row.total_cost),[77.02,0,null,null,12.34,null]);
assert.deepEqual(listedRows[0].allocations[0],{quantity:3,listed_quantity:1,transferred_quantity:0});
console.log("Listing API checks passed: selected allocation snapshots, exact CSV, MF reference, FBA SKU exclusion, draft zeroes, stale/invalid selections, immutable retry.");
existing=null;missingSku=true;
lookupMappings=[{asin:detail.asin,seller_sku:"123456",condition:"new",fulfillment_method:"FBA"}];
response=await request({action:"export",quantities:{[item]:"1"}});
assert.equal(response.status,200);
assert.ok(calls.at(-1).args.p_csv.includes('"MF-123456"'));
assert.equal(calls.at(-1).args.p_allocations[0].seller_sku,"MF-123456");
lookupMappings=[];
response=await request({action:"export",quantities:{[item]:"1",[other]:"1"}});
assert.equal(response.status,200);
const generatedSku=calls.at(-1).args.p_allocations[0].seller_sku;
assert.match(generatedSku,/^MF-\d{1,10}$/);
assert.equal(calls.at(-1).args.p_allocations[1].seller_sku,generatedSku);
assert.ok(calls.at(-1).args.p_csv.includes(`"${generatedSku}"`));
console.log("Missing MF MSKUs use prefixed FBA or generated numeric identities in both CSV and saved allocations.");
// Ambiguous FBA identities fall back without sales, then use the most recently sold one.
const originalAsin = detail.asin;
detail.asin = "B07XFNRHZX";
lookupMappings = ["1071453885", "1071454126"].map(seller_sku => ({ asin: detail.asin, seller_sku, condition: "11", fulfillment_method: "FBA" }));
response = await request({action:"export", quantities:{[item]:"1"}});
assert.equal(response.status, 200);
assert.match(calls.at(-1).args.p_allocations[0].seller_sku, /^MF-\d{1,10}$/);
lookupMappings = lookupMappings.map(row => ({ ...row, preferred: row.seller_sku === "1071453885", last_sale_at: row.seller_sku === "1071454126" ? "2026-09-26T23:40:21Z" : "2026-08-01T12:00:00Z" }));
response = await request({action:"export", quantities:{[item]:"1"}});
assert.equal(response.status, 200);
assert.ok(calls.at(-1).args.p_csv.includes('"MF-1071454126"'));
assert.equal(calls.at(-1).args.p_allocations[0].seller_sku, "MF-1071454126");
assert.equal(calls.at(-1).args.p_allocations[0].fulfillment_method, "MF");
assert.equal(skuValidations.at(-1)[0].seller_sku, "MF-1071454126");
existing = {id, export_csv:calls.at(-1).args.p_csv, fulfillment_method:"MF"};
lookupMappings = [];
const writesBeforeRetry = calls.length, preparationBeforeRetry = preparations, validationsBeforeRetry = skuValidations.length;
response = await request({action:"export", quantities:{[item]:"1"}});
assert.equal(response.status, 200);
assert.ok((await response.json()).export_csv.includes('"MF-1071454126"'));
assert.equal(calls.length, writesBeforeRetry);
assert.equal(preparations, preparationBeforeRetry);
assert.equal(skuValidations.length, validationsBeforeRetry);
existing = null; detail.asin = originalAsin;
validationError = "MF MSKU conflicts with another listing";
const writesBeforeConflict = calls.length;
response = await request({action:"export", quantities:{[item]:"1"}});
assert.equal(response.status, 400); assert.match((await response.json()).error, /conflicts/);
assert.equal(calls.length, writesBeforeConflict); validationError = null;
console.log("Latest sold FBA identity or short fallback reaches MF CSV/snapshots, conflicts block saving, and saved exports remain immutable.");

detail.amazon_title=null;
response=await request({action:"export",quantities:{[item]:"1"}});
assert.equal(response.status,200);
assert.equal(calls.at(-1).args.p_allocations[0].amazon_title,"Game");
console.log("Allocation snapshots retain the catalog game title when the purchase title is missing.");
for (const local of ["", null, undefined]) {
 existing=null;
 response=await request({action:"export",local,quantities:{[item]:"1"}});
 assert.equal(response.status,200);
 assert.equal(calls.at(-1).args.p_local,null);
 assert.equal(calls.at(-1).args.p_reference,"Pending InventoryLab batch");
}
response=await request({action:"draft",local:"",quantities:{[item]:"1"}});
assert.equal(response.status,200);
assert.equal(calls.at(-1).args.p_local,null);
for (const action of ["complete","reference"]) {
 const before=calls.length;
 response=await request({action,local:"",items:[],request_id:other});
 assert.equal(response.status,400);assert.equal(calls.length,before);
}
response=await request({action:"export",local:"invalid",quantities:{[item]:"1"}});
assert.equal(response.status,400);
response=await request({action:"complete",local:"2026-11-29T15:58",items:[{allocation_id:item,quantity:1,seller_sku:null}],request_id:other});
assert.equal(response.status,200);
assert.equal(calls.at(-1).name,"mbop_complete_mf_listing");
assert.equal(calls.at(-1).args.p_local,"2026-11-29T15:58");
console.log("Blank dates are accepted only before IL confirmation; listing requires the actual date.");

contentsFixture={id,status:"completed",allocations:[{id:item,source_key:item,purchase_id:other,quantity:3,listed_quantity:2,transferred_quantity:1,
 snapshot:{asin:detail.asin,amazon_title:"Saved game title",supplier_order_id:"SAVED-ORDER",supplier:"eBay",order_date:"2026-11-01",unit_cost:12.34,seller_sku:"SAVED-MF-SKU"}}]};
readTables=[];const writesBefore=calls.length,prepBefore=preparations;
const expanded=await route.GET({nextUrl:new URL(`https://mbop.example/api/amazon-listing-batches?id=${id}&contents=1`)});
assert.equal(expanded.status,200);const expandedBody=await expanded.json();
assert.equal(expandedBody.groups[0].title,"Saved game title");assert.equal(expandedBody.groups[0].orders[0].reference,"SAVED-ORDER");
assert.equal(expandedBody.groups[0].orders[0].lines[0].seller_sku,"SAVED-MF-SKU");assert.equal(expandedBody.groups[0].total_cost,24.68);
assert.deepEqual(readTables,["amazon_listing_batches"]);assert.equal(calls.length,writesBefore);assert.equal(preparations,prepBefore);
for(const invalid of ["", "invalid"]) {
 readTables=[];
 assert.equal((await route.GET({nextUrl:new URL(`https://mbop.example/api/amazon-listing-batches?id=${invalid}&contents=1`)})).status,400);
 assert.equal(readTables.length,0);
}
console.log("Batch contents use only the saved batch snapshot, retain historical order/MSKU/cost, validate IDs and never query Prep Queue or write inventory.");
contentsFixture={id,status:"draft",selection:{[item]:"2",[other]:"0"},allocations:[]};
draftSourceRows=[{item_id:item,purchase_id:other,asin:detail.asin,amazon_title:"Draft game",unit_cost:12.34,purchases:{supplier_order_id:"DRAFT-ORDER",supplier:"Vendor",order_date:"2026-12-01"}}];
readTables=[];
const draftContents=await (await route.GET({nextUrl:new URL(`https://mbop.example/api/amazon-listing-batches?id=${id}&contents=1`)})).json();
assert.equal(draftContents.basis,"draft_selection");assert.equal(draftContents.groups.length,1);
assert.equal(draftContents.groups[0].quantity,2);assert.equal(draftContents.groups[0].orders[0].reference,"DRAFT-ORDER");
assert.deepEqual(readTables,["amazon_listing_batches","purchase_items"]);assert.equal(preparations,prepBefore);assert.equal(calls.length,writesBefore);
console.log("Draft contents preserve saved selected quantities, omit exclusions and explicitly use bounded current source details before export.");

existing = null; missingSku = false; lookupMappings = []; detail.amazon_title = "Game";
response = await request({action:"export",method:"FBA",quantities:{[item]:"1"}});
assert.equal(response.status, 200);
assert.equal(calls.at(-1).args.p_allocations[0].seller_sku, "FBA-ONLY-SKU");
assert.ok(calls.at(-1).args.p_csv.includes('"FBA-ONLY-SKU"'));
missingSku = true;
response = await request({action:"export",method:"FBA",quantities:{[item]:"1",[other]:"1"}});
assert.equal(response.status, 200);
const newFbaSku = calls.at(-1).args.p_allocations[0].seller_sku;
assert.match(newFbaSku, /^FBA-\d{1,10}$/);
assert.ok(newFbaSku.length <= 14);
assert.equal(calls.at(-1).args.p_allocations[1].seller_sku, newFbaSku);
assert.equal(calls.at(-1).args.p_allocations[0].fulfillment_method, "FBA");
assert.equal(fbaSkuValidations.at(-1)[0].seller_sku, newFbaSku);
assert.ok(calls.at(-1).args.p_csv.includes(`"${newFbaSku}"`));
const savedFbaCsv = calls.at(-1).args.p_csv;
existing = {id, fulfillment_method:"FBA", export_csv:savedFbaCsv};
const beforeFbaRetry = [calls.length,preparations,fbaSkuValidations.length];
response = await request({action:"export",method:"FBA",quantities:{[item]:"3"}});
assert.equal(response.status, 200); assert.equal((await response.json()).export_csv, savedFbaCsv);
assert.deepEqual([calls.length,preparations,fbaSkuValidations.length], beforeFbaRetry);
existing = {id, fulfillment_method:"FBA", export_csv:'"ASIN","MSKU"\n"B07RCCHQLD",""'};
response = await request({action:"export",method:"FBA",quantities:{[item]:"1"}});
assert.equal((await response.json()).export_csv, existing.export_csv); // Old exports with blank MSKUs stay frozen.
existing = null;
lookupMappings = [{asin:detail.asin,seller_sku:"1071454126",condition:"11",fulfillment_method:"FBA"}];
response = await request({action:"export",method:"FBA",quantities:{[item]:"1"}});
assert.equal(response.status, 200); assert.equal(calls.at(-1).args.p_allocations[0].seller_sku, "1071454126");
lookupMappings.push({...lookupMappings[0],seller_sku:"OTHER-FBA"});
const beforeFbaAmbiguity = calls.length;
response = await request({action:"export",method:"FBA",quantities:{[item]:"1"}});
assert.equal(response.status, 400); assert.match((await response.json()).error, /Multiple FBA/);
assert.equal(calls.length, beforeFbaAmbiguity);
lookupMappings = []; validationError = "FBA MSKU conflicts with another listing";
response = await request({action:"export",method:"FBA",quantities:{[item]:"1"}});
assert.equal(response.status, 400); assert.match((await response.json()).error, /conflicts/);
assert.equal(calls.length, beforeFbaAmbiguity);
validationError = null;
detail.source_type = "amazon_return_recovery"; detail.source_status = "Ready for Send to Amazon"; detail.seller_sku = "ORIGINAL-RETURN-FBA";
response = await request({action:"export",method:"FBA",quantities:{[item]:"1"}});
assert.equal(response.status, 200); assert.equal(calls.at(-1).args.p_allocations[0].seller_sku, "ORIGINAL-RETURN-FBA");
console.log("FBA export creates missing SKUs, reuses existing/source identities, validates collisions, freezes CSV/allocation identities, and preserves old blank-MSKU exports.");
