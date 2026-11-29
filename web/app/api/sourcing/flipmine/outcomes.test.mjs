import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import ts from 'typescript';
let source=[],reads=0;
const db={from:()=>({select(fields){assert(!fields.includes('select *'));return this;},eq(){return this;},order(){return this;},async range(a,b){reads++;return {data:source.slice(a,b+1),error:null};}})};
const out={};new Function('require','exports',ts.transpileModule(readFileSync(new URL('./outcomes.ts',import.meta.url),'utf8'),{compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022}}).outputText)(name=>name.endsWith('_supabase')?{supabase:db}:{cachedSourcingList:async(_key,_fresh,build)=>({body:await build()})},out);
const {summarizeImportOutcomes:summarize,importOutcomeSummary:read}=out;
const rows=[...Array.from({length:25},(_,i)=>({status:'evaluated',identity:'match',opportunity_id:`new-${i}`,eligible:true})),
 ...Array.from({length:30},()=>({status:'excluded',error:'Excluded by existing catalog eligibility, inventory/velocity or blocked-ASIN rules'})),
 ...Array.from({length:45},()=>({status:'excluded',identity:'non-match',businessChecks:[{blocking:true,result:'fail'}]}))];
let result=summarize(rows,new Set(rows.slice(0,25).map(r=>r.opportunity_id)));
assert.equal(result.evaluated,100);assert.equal(result.newlyPresented,25);assert.equal(result.businessExcluded,30);assert.equal(result.nonMatches,45);
assert.equal(Object.entries(result).filter(([k])=>k!=='evaluated').reduce((n,[,v])=>n+v,0),100);
result=summarize([
 {status:'duplicate',opportunity_id:'existing'},
 {status:'excluded',identity:'needs_review'},
 {status:'excluded',identity:'match',condition:'blocked'},
 {status:'evaluated',identity:'match',eligible:true},
 {status:'excluded',reason:'game_name_conflict'}, // headline alone is not a confirmed identity verdict
 {status:'excluded',identity:'non-match',platform:'blocked'},
 {status:'excluded',reason:'profitability'},
 {status:'invalid'},{status:'failed'},{status:'pending'}
],new Set(['existing']));
assert.equal(result.evaluated,8);assert.equal(result.newlyPresented,0);assert.equal(result.reused,1);
assert.equal(result.needsReview,1);assert.equal(result.matchChecksExcluded,1);assert.equal(result.qualifiedNotPresented,1);
assert.equal(result.otherExcluded,1);assert.equal(result.businessExcluded,2);assert.equal(result.invalid,1);
assert.equal(result.failed,1);assert.equal(result.pending,1);
assert.equal(summarize([{status:'excluded',platform:'unresolved'}],new Set()).businessExcluded,1,'Unresolved platform eligibility is a business gate, not a confirmed non-match');
source=Array.from({length:1001},(_,i)=>({row_number:i+2,status:'evaluated',identity:'match',opportunity_id:`new-${i}`}));
result=await read('tab',1001,'signature',async url=>{
 assert(url.includes('format=flipmine-summary'));
 return {ok:true,json:async()=>({summary:{total:1001},opportunityIds:source.map(r=>r.opportunity_id)})};
});
assert.equal(reads,3);assert.equal(result.newlyPresented,1001,'Summary must not truncate at the normal list page size');
await assert.rejects(read('tab',1002,'signature',async()=>{}),/reconcile/);
await assert.rejects(read('tab',1001,'signature',async()=>({ok:false,json:async()=>({})})),/presentation breakdown/);
console.log('Exclusive Flipmine outcomes reconcile, distinguish reviews/history, and retain complete presentation membership without provider calls.');
const sheet3=JSON.parse(readFileSync(new URL('../../../../../tests/fixtures/flipmine_sheet3_outcomes_20261128.json',import.meta.url),'utf8'));
assert.equal(sheet3.filter(r=>r.status==='evaluated').length,8,'Old counter represented only persisted opportunity outcomes');
const actual=summarize(sheet3,new Set());
assert.deepEqual(actual,{evaluated:25,newlyPresented:0,businessExcluded:11,nonMatches:9,needsReview:4,matchChecksExcluded:1,qualifiedNotPresented:0,reused:0,invalid:0,failed:0,pending:0,otherExcluded:0});
