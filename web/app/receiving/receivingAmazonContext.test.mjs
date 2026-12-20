import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createRequire} from 'node:module';
import ts from 'typescript';
const require=createRequire(import.meta.url),slots=[],pending=[],timers=new Map(),requests=[];
let cursor=0,asins=[],state,nextTimer=0;
const originalTimeout=setTimeout,originalClear=clearTimeout;
globalThis.setTimeout=fn=>{const id=++nextTimer;timers.set(id,fn);return id;};
globalThis.clearTimeout=id=>timers.delete(id);
const same=(a,b)=>a&&b&&a.length===b.length&&a.every((v,i)=>Object.is(v,b[i]));
const hooks={
 useState(initial){const i=cursor++;if(!slots[i])slots[i]={value:initial};return [slots[i].value,next=>{slots[i].value=typeof next==='function'?next(slots[i].value):next;}];},
 useEffect(fn,deps){const i=cursor++;if(!slots[i]||!same(slots[i].deps,deps)){const old=slots[i];slots[i]={deps};pending.push(()=>{old?.cleanup?.();slots[i].cleanup=fn();});}},
 useCallback(fn){return fn;},
};
const lib={};new Function('exports',ts.transpileModule(readFileSync(new URL('../../lib/amazonItemContext.ts',import.meta.url),'utf8'),{compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022}}).outputText)(lib);
const api={};new Function('require','exports',ts.transpileModule(readFileSync(new URL('./useReceivingAmazonContext.ts',import.meta.url),'utf8'),{compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022}}).outputText)(name=>{
 if(name==='react')return hooks;
 if(name.endsWith('/amazonItemContext'))return lib;
 if(name==='./receivingRequest')return {receivingRequest:(url,options)=>new Promise(resolve=>requests.push({url,options,resolve}))};
 throw Error('Unexpected dependency '+name);
},api);
function render(next=asins){asins=next;cursor=0;state=api.useReceivingAmazonContext(asins);pending.splice(0).forEach(fn=>fn());return state;}
function fire(){const callbacks=[...timers.values()];timers.clear();callbacks.forEach(fn=>fn());}
async function settle(){await new Promise(setImmediate);return render();}
function response(index,contexts,status=200){requests[index].resolve(Response.json(status===200?{contexts}:{error:'Reference unavailable'},{status}));}
const A='B000000001',B='B000000002';
render([]);fire();assert.equal(requests.length,0);
render([A,A.toLowerCase(),B]);assert(state.loading);assert.equal(timers.size,1);
render(['B000']);fire();assert.equal(requests.length,0,'Incomplete ASIN edits must cancel the pending read');assert.deepEqual(state.contexts,{});
render([A,A.toLowerCase()]);fire();assert.equal(requests.length,1);assert.equal(new URL(requests[0].url,'https://mbop.test').searchParams.get('asins'),A);
render([B]);assert(requests[0].options.signal.aborted);assert.deepEqual(state.contexts,{});fire();
response(1,{[B]:{myPrice:35}});await settle();assert.equal(state.contexts[B].myPrice,35);
response(0,{[A]:{myPrice:99}});await settle();assert.equal(state.contexts[B].myPrice,35);assert(!state.contexts[A],'Late old-ASIN response cannot replace current references');
render([A]);fire();response(2,null,503);await settle();assert.equal(state.error,'Reference unavailable');assert.deepEqual(state.contexts,{});
state.retry();render();assert(state.loading);assert.equal(state.error,null);fire();response(3,{[A]:{myPrice:40}});await settle();assert.equal(state.contexts[A].myPrice,40);
render([B]);fire();const closing=requests.length-1;render([]);assert(requests[closing].options.signal.aborted);response(closing,{[B]:{myPrice:100}});await settle();assert.deepEqual(state.contexts,{});assert(!state.loading);
const many=Array.from({length:51},(_,i)=>'B'+String(i+100).padStart(9,'0'));
render(many);fire();let start=requests.length-1;assert.equal(new URL(requests[start].url,'https://mbop.test').searchParams.get('asins').split(',').length,50);
response(start,Object.fromEntries(many.slice(0,50).map(asin=>[asin,{myPrice:1}])));await settle();assert.equal(requests.length,start+2);assert.equal(new URL(requests[start+1].url,'https://mbop.test').searchParams.get('asins').split(',').length,1);
response(start+1,{[many[50]]:{myPrice:2}});await settle();assert.equal(Object.keys(state.contexts).length,51);
assert(requests.every(r=>!r.options.method),'Reference loading must never save receiving or listing changes');
globalThis.setTimeout=originalTimeout;globalThis.clearTimeout=originalClear;

const modules=new Map();function component(file){if(modules.has(file))return modules.get(file);const out={};modules.set(file,out);
 new Function('require','exports',ts.transpileModule(readFileSync(new URL(file,import.meta.url),'utf8'),{compilerOptions:{module:ts.ModuleKind.CommonJS,jsx:ts.JsxEmit.ReactJSX}}).outputText)(name=>name==='../components/AmazonItemContext'?component('../components/AmazonItemContext.tsx'):require(name),out);return out;}
const ui=component('./ReceivingAmazonContext.tsx'),{renderToStaticMarkup}=require('react-dom/server');
const context={lastSalePrice:60,lastSoldAt:'2026-12-20T02:00:00Z',unitsSold90d:2,unitsSold120d:5,unitsSold365d:9,myPrice:18,myQuantity:7,myPipelineQuantity:6,myPurchasedQuantity:2,myReceivedQuantity:1,myOutboundQuantity:3};
let html=renderToStaticMarkup(ui.ReceivingAmazonContext({context,validAsin:true,loading:false,error:null,retry(){}}));
for(const expected of ['Last Sold','My Price','$60.00','$18.00','12/19/2026','7 in stock','+6 pipeline','2 purchased/not received; 1 received/not sent; 3 outbound to Amazon','90 / 120 / 365'])assert(html.includes(expected),expected);
assert(!html.includes('<input'),'References must not edit the sell price or receiving values');
html=renderToStaticMarkup(ui.ReceivingAmazonContext({validAsin:false,loading:false,error:null,retry(){}}));assert(html.includes('Add an ASIN'));assert(!html.includes('not in stock'),'Unknown data is not confirmed zero stock');
console.log('Receiving references: debounce, deduplication, ASIN edits, stale replies, cancellation, retries, 50-ASIN batching, read-only rendering, sales counts, stock and pipeline detail passed.');
