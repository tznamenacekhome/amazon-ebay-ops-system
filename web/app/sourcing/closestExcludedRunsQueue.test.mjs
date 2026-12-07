import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import ts from 'typescript';
const states=[],effects=[];let si=0,ei=0,dirty=false,pending=[],result,listener,timer;
const originalNow=Date.now,originalInterval=globalThis.setInterval,originalClear=globalThis.clearInterval;
let now=Date.parse('2026-12-07T12:00:00Z');Date.now=()=>now;
globalThis.setInterval=fn=>(timer=fn,1);globalThis.clearInterval=()=>{};
const react={useState(initial){const i=si++;if(!(i in states))states[i]=typeof initial==='function'?initial():initial;return [states[i],value=>{states[i]=typeof value==='function'?value(states[i]):value;dirty=true;}];},useEffect(fn,deps){const i=ei++;if(!effects[i]||deps.some((value,j)=>!Object.is(value,effects[i].deps[j])))pending.push(()=>{effects[i]?.cleanup?.();effects[i]={deps,cleanup:fn()};});}};
const metadata={coverageCycles:[{coverageCycleId:'new',cycleNumber:2,startedAt:'2026-12-07T10:00:00Z'},{coverageCycleId:'old',cycleNumber:1,startedAt:'2026-12-06T10:00:00Z'}],flipmineBatches:[{tabId:'fm',tabName:'Sheet',status:'completed',startedAt:'2026-12-07T09:00:00Z'}]};
let active=0,maxActive=0,metadataRequests=0;const requests=[];
const resources={subscribeInvalidation(fn){listener=fn;return()=>{};},async get(url){if(url.includes('run-options')){metadataRequests++;return Response.json(metadata);}active++;maxActive=Math.max(maxActive,active);return new Promise(resolve=>requests.push({url,finish(body,status=200){active--;resolve(Response.json(body,{status}));}}));}};
const filter={};new Function('exports',ts.transpileModule(readFileSync(new URL('./closestExcludedRunFilter.ts',import.meta.url),'utf8'),{compilerOptions:{module:ts.ModuleKind.CommonJS}}).outputText)(filter);
const mod={};new Function('require','exports',ts.transpileModule(readFileSync(new URL('./useClosestExcludedRuns.ts',import.meta.url),'utf8'),{compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022}}).outputText)(name=>name==='react'?react:name==='./sourcingResourceCache'?{sourcingResources:resources}:filter,mod);
function render(){si=0;ei=0;dirty=false;result=mod.useClosestExcludedRuns();const todo=pending;pending=[];todo.forEach(fn=>fn());}
async function flush(){for(let i=0;i<30;i++){if(dirty)render();await Promise.resolve();}}
try{
 render();await flush();assert.equal(requests.length,2);assert.equal(maxActive,2);
 now+=60_000;timer();await flush();assert.equal(metadataRequests,2);assert.equal(requests.length,2,'Metadata timer does not restart pending count requests');
 requests[0].finish({summary:{total:3}});await flush();assert.equal(requests.length,3,'Older/Flipmine queue progresses after a metadata clock tick');assert.equal(result.counts.new,3);
 requests[1].finish({summary:{total:0}});requests[2].finish({summary:{total:2}});await flush();assert.deepEqual(result.counts,{new:3,old:0,'flipmine:fm':2});
 now+=60_000;timer();await flush();assert.equal(requests.length,3,'Unchanged run IDs reuse completed counts');assert.equal(result.counts.new,3,'Clock refresh retains known labels');
 listener();await flush();assert.equal(requests.length,5,'Source revision refreshes counts');assert.equal(result.counts.new,3,'Known counts remain during source refresh');
 requests[3].finish({summary:{total:1}});requests[4].finish({summary:{total:0}});await flush();requests[5].finish({error:'offline'},500);await flush();
 assert.equal(result.counts['flipmine:fm'],null,'Failed count is unavailable, never a false zero');assert(result.error.includes('unavailable'));assert.equal(maxActive,2);
 console.log('Run-count queue: two-request bound, progress across minute ticks, retained counts, revision refresh and honest errors passed.');
}finally{effects.forEach(effect=>effect?.cleanup?.());Date.now=originalNow;globalThis.setInterval=originalInterval;globalThis.clearInterval=originalClear;}
