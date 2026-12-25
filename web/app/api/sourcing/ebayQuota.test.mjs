import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import ts from 'typescript';
const source=readFileSync(new URL('./ebayQuota.ts',import.meta.url),'utf8');
const resource={resource:'trading',quota_limit:5000,calls_used:200,remaining:4800,observed_count:180,observed_remaining:4820,
 reset_at:'2099-01-01T08:00:00Z',observed_at:new Date().toISOString(),blocked_until:null,reason:null};
let activeImports=[];let backlog=0;let jobs=[];
const db={rpc:async()=>({data:backlog,error:null}),from(name){
 const data=()=>name==='ebay_api_resource_limits'?[resource]:name==='ebay_api_quota_policy'?[{resource:'trading',essential_percent:10,discovery_percent:0,sourcing_share_percent:50},{resource:'buy.browse',essential_calls:250,essential_percent:5,discovery_percent:0,sourcing_share_percent:50}]:name==='sourcing_flipmine_runs'?activeImports:name==='ebay_api_usage'?jobs:[];
 const q={select(){return q;},eq(){return q;},in(){return q;},order(){return q;},limit(){return Promise.resolve({data:data(),error:null});},then(resolve){return Promise.resolve({data:data(),error:null}).then(resolve);}};return q;
}};
const out={};new Function('require','exports',ts.transpileModule(source,{compilerOptions:{module:ts.ModuleKind.CommonJS}}).outputText)(()=>({supabase:db}),out);
let result=await out.ebayQuotaOverview();
assert.equal(result.resources.length,1);assert.equal(result.resources[0].locallyReserved,20);
assert.equal(result.resources[0].utilization,4);assert.equal(result.resources[0].status,'Available');
assert.equal(result.resources[0].observed_remaining,4820);
assert.equal(result.resources[0].catalogAvailable,4300);
assert.equal(result.resources[0].operationalReserve,500);
assert.equal(result.resources[0].operationalAvailable,4800);
activeImports=[{run_id:'pending'}];jobs=[{resource:'trading',job_name:'catalog',attempts:2250}];
result=await out.ebayQuotaOverview();assert.equal(result.resources[0].catalogAvailable,0);
assert.equal(result.resources[0].flipmineAvailable,2250);
assert.equal(result.resources[0].backgroundAvailable,4300);
assert.match(result.resources[0].status,/protected/);
activeImports=[];jobs=[];resource.resource='buy.browse';resource.remaining=300;backlog=40;
result=await out.ebayQuotaOverview();assert.equal(result.resources[0].operationalReserve,250);
assert.equal(result.resources[0].discoveryReserve,0);assert.equal(result.resources[0].catalogAvailable,50);
assert.equal(result.resources[0].catalogSearchAvailable,10);
resource.blocked_until='2099-01-01T08:00:00Z';resource.reason='daily_quota_exhausted';
result=await out.ebayQuotaOverview();assert.equal(result.resources[0].status,'Paused');
resource.blocked_until=null;resource.reset_at='2000-01-01T08:00:00Z';
result=await out.ebayQuotaOverview();assert.equal(result.resources[0].status,'Needs quota refresh');
assert.equal(result.resources[0].catalogAvailable,null);

// Collapse repeated evaluations only within the same ASIN/listing/variation.
const route=readFileSync(new URL('./opportunities/route.ts',import.meta.url),'utf8');
const start=route.indexOf('function dedupeExactEbayListings');
const functions=route.slice(start,route.indexOf('function mergeFlags',start));
const compiled=ts.transpileModule(functions,{compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022}}).outputText;
const dedupe=new Function(compiled+';return dedupeExactEbayListings;')();
const base={ebayItemId:'v1|123456789012|0',ebayLegacyItemId:'123456789012',ebayUrl:null,status:'open',createdAt:'2026-11-23'};
assert.equal(dedupe([{...base,asin:'B000000001',score:70},{...base,asin:'B000000002',score:90}]).length,2);
assert.equal(dedupe([{...base,asin:'B000000001',score:70},{...base,asin:'B000000001',score:90}]).length,1);
assert.equal(dedupe([{...base,asin:'B000000001',score:70},{...base,asin:'B000000001',score:90,ebayItemId:'v1|123456789012|1'}]).length,2);
assert.equal(dedupe([{...base,asin:'B000000001',score:70},{...base,asin:'B000000001',score:90,ebayItemId:'123456789012'}]).length,1);
console.log('Quota display and ASIN/listing/variation-scoped deduplication passed');
