import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import ts from 'typescript';
const require=createRequire(import.meta.url);
let effects=[],payload={coverageCycles:[{coverageCycleId:'latest',cycleNumber:191,startedAt:'2026-12-07T12:00:00Z'},{coverageCycleId:'older',cycleNumber:190,startedAt:'2026-12-06T12:00:00Z'}],flipmineBatches:[{tabId:'fm',tabName:'Sheet9',startedAt:'2026-12-07T11:00:00Z',status:'completed'}],counts:{latest:7,older:0,'flipmine:fm':2},loaded:true,error:null};
const mod={};new Function('require','exports',ts.transpileModule(readFileSync(new URL('./ClosestExcludedRunPicker.tsx',import.meta.url),'utf8'),{compilerOptions:{module:ts.ModuleKind.CommonJS,jsx:ts.JsxEmit.ReactJSX,target:ts.ScriptTarget.ES2022}}).outputText)(name=>name==='react'?{useEffect:fn=>effects.push(fn)}:name==='./useClosestExcludedRuns'?{useClosestExcludedRuns:()=>payload}:require(name),mod);
function descendants(node){if(!node||typeof node!=='object')return [];return [node,...[node.props?.children].flat(Infinity).flatMap(descendants)];}
function text(node){if(node===null||node===undefined||typeof node==='boolean')return '';if(Array.isArray(node))return node.map(text).join('');if(typeof node!=='object')return String(node);return text(node.props?.children);}
const changed=[];
let view=mod.ClosestExcludedRunPicker({value:'latest_catalog',onChange:value=>changed.push(value)});
const select=descendants(view).find(node=>node.type==='select');assert.equal(select.props.value,'latest');
const labels=descendants(view).filter(node=>node.type==='option').map(text);
assert(labels.some(label=>label.includes('Cycle 191')&&label.includes('7 opportunities')));
assert(labels.some(label=>label.includes('Cycle 190')&&label.includes('0 opportunities')));
assert(labels.some(label=>label.includes('Sheet9')&&label.includes('2 opportunities')));
assert(!labels.some(label=>label.includes('Latest sourcing runs')),'No aggregate fallback outside the seven-day picker');
assert.equal(mod.ClosestExcludedRunPicker({value:'flipmine:fm',onChange:()=>{}}).props.children[0].props.value,'flipmine:fm');
payload={...payload,counts:{latest:null},error:'Counts unavailable'};
view=mod.ClosestExcludedRunPicker({value:'older',onChange:()=>{}});assert(text(view).includes('count unavailable'));assert(text(view).includes('counting…'));assert(text(view).includes('Counts unavailable'));
effects=[];mod.ClosestExcludedRunPicker({value:'expired',onChange:value=>changed.push(value)});effects.forEach(effect=>effect());assert.deepEqual(changed,['latest_catalog'],'Expired selection returns to latest catalog');
console.log('Picker rendered labels: nonzero/zero/loading/error counts, latest catalog default, explicit Flipmine selection and expired-selection fallback passed.');
