import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import ts from 'typescript';
import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
const require = createRequire(import.meta.url);
function load(url, mock) {
  const result = {};
  new Function('require', 'exports', ts.transpileModule(readFileSync(url, 'utf8'), { compilerOptions: {
    module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022, jsx: ts.JsxEmit.ReactJSX,
  } }).outputText)(mock, result);
  return result;
}
const api = load(new URL('./returnTracking.ts', import.meta.url), require);
const calls = [];
let fail = false;
const db = { from(table) {
  const query = { select(){return query;}, eq(key,value){calls.push([table,key,value]); return query;}, in(key,ids){calls.push([table,key,ids]); return query;}, limit(){return query;},
    then(resolve) { return Promise.resolve(fail ? {error:{message:'offline'}} : {data:table==='amazon_mf_return_package_items' ? [
      {return_id:'r1',package_id:'p1'}, {return_id:'r1',package_id:'p2'}, {return_id:'r1',package_id:'p2'}, {return_id:'r2',package_id:'p1'},
    ] : [
      {id:'p1',tracking_number:'9302020798390299756769',carrier:'USPS',carrier_status:'pre_transit',carrier_observed_at:'2026-12-27T22:53:14Z',carrier_error:null},
      {id:'p2',tracking_number:'1ZRETURN',carrier:'UPS',carrier_status:null,carrier_observed_at:null,carrier_error:'Temporary failure'},
    ]}).then(resolve); }
  }; return query;
} };
const input=[{id:'r1',physical_status:'awaiting_return'}, {id:'r2'}, {id:'r3'}];
const result=await api.withReturnTracking(db,'account',input);
assert.deepEqual(result.map(row=>row.tracking_packages.length),[2,1,0]);
assert.deepEqual(input,[{id:'r1',physical_status:'awaiting_return'}, {id:'r2'}, {id:'r3'}]);
assert.ok(calls.some(c=>c[0]==='amazon_mf_return_packages'&&c[1]==='account_id'&&c[2]==='account'));
assert.equal(result[0].tracking_packages[0].carrier_status,'pre_transit');
assert.deepEqual(await api.withReturnTracking(db,'account',[]),[]);
fail=true;await assert.rejects(api.withReturnTracking(db,'account',input),/tracking links/);

const ui=load(new URL('../../mf-returns/ReturnTracking.tsx',import.meta.url),name=>{
  if(name==='../components/TrackingLink')return {TrackingLink:({trackingNumber})=>React.createElement('a',null,trackingNumber)};
  if(name==='./ReturnForms')return {date:v=>v?String(v):'Unknown'};
  return require(name);
});
const render=(component,props)=>renderToStaticMarkup(React.createElement(component,props));
const tracking=render(ui.ReturnTracking,{packages:result[0].tracking_packages});
assert.match(tracking,/9302020798390299756769/);assert.match(tracking,/Pre-transit \/ awaiting carrier scan/);
assert.match(tracking,/Carrier checked/);assert.match(tracking,/Carrier status unknown/);assert.match(tracking,/Temporary failure/);
assert.match(render(ui.ReturnTracking,{packages:[]}),/No return tracking recorded/);
const ordinary=render(ui.ReturnFollowUp,{row:{id:'r',physical_status:'awaiting_return'}});
assert.match(ordinary,/Awaiting return/);assert.match(ordinary,/Not scheduled/);assert.match(ordinary,/Not recorded/);assert.doesNotMatch(ordinary,/Needs review/);
const flagged={id:'r',unresolved_claim:true,refunded_unreceived:true,delivered_unreceived:true,contents_exception:true,carrier_error:'error',identity_warning:'conflict'};
assert.equal(ui.followUpItems(flagged).length,6);
assert.match(render(ui.ReturnFollowUp,{row:flagged}),/Unresolved claim/);
assert.match(render(ui.FollowUpGuide,{}),/does not establish reimbursement eligibility/);
console.log('Account-scoped multi-package tracking, unknown/error states, ordinary follow-up and all six explanations passed.');
