import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import ts from 'typescript';
const out={};
new Function('exports',ts.transpileModule(readFileSync(new URL('./coverageProgress.ts',import.meta.url),'utf8'),{
  compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022}
}).outputText)(out);
const {coverageItemState:state,coveragePercent:pct,coverageStatusMessage:message}=out;
assert.equal(pct(1853,1860,7),99.62);
assert.equal(pct(99999,100000,1),99.99);
assert.equal(pct(1860,1860,0),100);
const now=Date.parse('2026-11-30T07:59:00Z');
const base={processing_status:'paused',discovery_completed_at:'2026-11-29T20:00:00Z'};
const review={...base,sourcing_catalog_listing_work:[{status:'review',next_retry_at:null}]};
assert.deepEqual(state(review,now),{unfinished:true,review:true,deferred:false,runnable:false,discoveryComplete:true});
const deferred={...base,next_retry_at:'2026-11-30T08:00:00Z',sourcing_catalog_listing_work:[{status:'pending',next_retry_at:'2026-11-30T08:00:00Z'}]};
assert.equal(state(deferred,now).runnable,false);
assert.equal(state(deferred,now+61000).runnable,true);
const mixed={...deferred,sourcing_catalog_listing_work:[...deferred.sourcing_catalog_listing_work,{status:'pending',next_retry_at:null}]};
assert.equal(state(mixed,now).runnable,false); // untouched listings inherit the parent's capacity pause
assert.equal(state(mixed,now+61000).runnable,true);
assert.equal(state({...base,processing_status:'searching'},now).runnable,false);
assert.equal(state({processing_status:'pending'},now).runnable,true);
assert.match(message('active',0,5,2,7),/No next runnable item: 5.*2 deferred/);
assert.match(message('completed_with_exceptions',0,5,2,7),/exceptions retained/);
const page=readFileSync(new URL('../app/sourcing/page.tsx',import.meta.url),'utf8');
assert.ok(!page.includes('Math.round(cycle.completion_percentage'));
assert.ok(page.includes('toFixed(2)}%'));
console.log('Coverage precision, status, review, future/due capacity and UI formatting passed.');
