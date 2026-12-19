import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import ts from 'typescript';
let data=[{status:'fresh'}],error=null,calls=0,presence=[],presenceError=null,queries=[];
const db={from(table){calls++;return {select(){return {
 limit:async()=>({data,error}),
 in:async(key,ids)=>{queries.push({table,key,ids});return {data:presence.filter(row=>ids.includes(row.ebay_legacy_item_id)),error:presenceError};},
};}};}};
const mod={};new Function('require','exports',ts.transpileModule(readFileSync(new URL('./offerHistory.ts',import.meta.url),'utf8'),{
 compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022}}).outputText)(()=>({supabase:db}),mod);
const offer={status:'open',opportunity_type:'best_offer'},buy={status:'open',opportunity_type:'buy_now'},
 hold={status:'inventory_snoozed',opportunity_type:'best_offer'};
assert.deepEqual((await mod.guardOfferHistory([offer,buy,hold])).rows,[offer,buy,hold]);
for (const state of ['running','unresolved']) {
 data=[{status:state}];const result=await mod.guardOfferHistory([offer,buy,hold]);
 assert.deepEqual(result.rows,[offer,buy,hold]);assert.match(result.warning,/remain available/);
}
data=[];assert.deepEqual((await mod.guardOfferHistory([offer,buy])).rows,[offer,buy]);
error={message:'offline'};assert.deepEqual((await mod.guardOfferHistory([offer,buy])).rows,[offer,buy]);
const before=calls;await mod.guardOfferHistory([buy,hold]);assert.equal(calls,before);
presence=[{ebay_legacy_item_id:'123456789012'}];
let found=await mod.fetchPriorOfferPresence(['123456789012','123456789012','999999999999',null,'bad']);
assert.equal(found.available,true);assert.deepEqual([...found.known],['123456789012']);
assert.equal(queries.length,1);assert.deepEqual(queries[0],{table:'vw_sourcing_prior_offer_presence',key:'ebay_legacy_item_id',ids:['123456789012','999999999999']});
queries=[];await mod.fetchPriorOfferPresence(Array.from({length:205},(_,i)=>String(100000000000+i)));
assert.deepEqual(queries.map(q=>q.ids.length),[100,100,5]);
presenceError={message:'temporarily unavailable'};found=await mod.fetchPriorOfferPresence(['123456789012']);
assert.equal(found.available,false);assert.equal(found.known.size,0,'A failed read is unknown, not verified absence or positive proof');
queries=[];await mod.fetchPriorOfferPresence([]);assert.equal(queries.length,0);
console.log('Offer history refresh never removes recommendations or holds; listing-only prior-offer flags use bounded local reads with unknown availability on failure.');
