import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import ts from 'typescript';

const require = createRequire(import.meta.url);
function load(relative, mocks, append='') {
  const source=readFileSync(new URL(relative,import.meta.url),'utf8');
  const js=ts.transpileModule(source,{compilerOptions:{target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.CommonJS,jsx:ts.JsxEmit.ReactJSX}}).outputText;
  const exports={};
  new Function('require','exports',js+append)(name=>name in mocks?mocks[name]:require(name),exports);
  return exports;
}
const {keepForEbayBlockedReason: reason}=load('./keepForEbay.ts',{});
const eligible={is_open:true,workflow_state:'return_needed',problem_source:'receiving_return_pending',problem_type:'not_as_listed'};
assert.equal(reason(eligible,'return_pending'),null);
for(const patch of [{is_open:false},{workflow_state:'return_opened'},{problem_source:'ebay_return_sync'},
  {ebay_return_id:'id'},{ebay_inquiry_id:'id'},{ebay_case_id:'id'},{return_shipped_at:'now'},
  {partial_refund_amount:0},{refund_received_at:'now'},{label_available_at:'now'}]) {
  assert(reason({...eligible,...patch},'return_pending'));
}
assert(reason(eligible,'cancelled'));

let authError=null, rpcError=null, found=true;
const calls=[];
const supabase={
  from(table){calls.push(['from',table]);return {select(){return this;},eq(){return this;},limit(){return Promise.resolve({data:found?[{problem_case_id:'case',purchase_item_id:'item'}]:[],error:null});}};},
  async rpc(name,params){calls.push(['rpc',name,params]);return {data:{case:{is_open:false,workflow_state:'closed_no_refund'},event:{event_type:'close_no_refund'}},error:rpcError};}
};
const {POST}=load('./[id]/actions/route.ts',{'../../../_server':{
  createServerSupabaseClient:()=>supabase,requireAdminApiToken:()=>authError
}});
const request=body=>new Request('https://mbop.test/api/order-problems/case/actions',{method:'POST',body:JSON.stringify(body)});
const context={params:Promise.resolve({id:'case'})};
let response=await POST(request({action:'keep_for_ebay',notes:' Keep it ',amount:999,tracking_number:'ignored'}),context);
assert.equal(response.status,200);
assert.equal((await response.json()).case.is_open,false);
assert.deepEqual(calls,[['from','order_problem_cases'],['rpc','mbop_keep_problem_item_for_ebay',{p_case_id:'case',p_notes:'Keep it'}]]);
rpcError={code:'22023',message:'Return opened; reload'};
response=await POST(request({action:'keep_for_ebay'}),context);
assert.equal(response.status,409);
assert.equal((await response.json()).error,'Return opened; reload');
rpcError={code:'XX000',message:'Database failed'};
assert.equal((await POST(request({action:'keep_for_ebay'}),context)).status,500);
rpcError=null;found=false;
assert.equal((await POST(request({action:'keep_for_ebay'}),context)).status,404);
found=true;
const before=calls.filter(c=>c[0]==='rpc').length;
assert.equal((await POST(request({action:'keep_for_ebay',notes:17}),context)).status,400);
assert.equal(calls.filter(c=>c[0]==='rpc').length,before);
authError=Response.json({error:'Unauthorized'},{status:401});
calls.length=0;
assert.equal((await POST(request({action:'keep_for_ebay'}),context)).status,401);
assert.equal(calls.length,0);

let busy=false;
const {KeepForEbayAction}=load('../../purchases/KeepForEbayAction.tsx',{
  react:{useState:()=>[busy,next=>{busy=next;}]}
});
const nodes=el=>!el||typeof el!=='object'?[]:[el,...[el.props?.children].flat(Infinity).flatMap(nodes)];
let resolveAction;
const actions=[];
const props={row:{problem_can_keep_for_ebay:true},notes:'Preserve my note',onAction:(...args)=>{
  actions.push(args);return new Promise(resolve=>{resolveAction=resolve;});
}};
let tree=KeepForEbayAction(props);
assert.equal(actions.length,0,'Opening a detail must not record the disposition');
const saving=nodes(tree).find(n=>n.type==='button').props.onClick();
tree=KeepForEbayAction(props);
assert(nodes(tree).find(n=>n.type==='button').props.disabled,'Disable duplicate clicks while saving');
assert.deepEqual(actions,[['keep_for_ebay',{notes:'Preserve my note'}]]);
resolveAction();await saving;
assert.equal(busy,false);
const blocked=KeepForEbayAction({...props,row:{problem_can_keep_for_ebay:false,problem_keep_for_ebay_blocked_reason:'Return already opened'}});
assert(nodes(blocked).find(n=>n.type==='button').props.disabled);
assert(nodes(blocked).some(n=>n.type==='p'&&n.props.children==='Return already opened'));
await nodes(blocked).find(n=>n.type==='button').props.onClick();
assert.equal(actions.length,1);
assert.equal(KeepForEbayAction({...props,onAction:undefined}),null);
console.log('eBay resale action passed: eligibility, authenticated atomic RPC, stale conflicts, errors, explicit action and busy state.');
