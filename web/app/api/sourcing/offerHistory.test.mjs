import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import ts from 'typescript';
let data=[{status:'fresh'}],error=null,calls=0;
const db={from(){calls++;return {select(){return {limit:async()=>({data,error})};}};}};
const mod={};new Function('require','exports',ts.transpileModule(readFileSync(new URL('./offerHistory.ts',import.meta.url),'utf8'),{
 compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022}}).outputText)(()=>({supabase:db}),mod);
const offer={status:'open',opportunity_type:'best_offer'},buy={status:'open',opportunity_type:'buy_now'},
 hold={status:'inventory_snoozed',opportunity_type:'best_offer'};
assert.deepEqual((await mod.guardOfferHistory([offer,buy,hold])).rows,[offer,buy,hold]);
for (const state of ['running','unresolved']) {
 data=[{status:state}];const result=await mod.guardOfferHistory([offer,buy,hold]);
 assert.deepEqual(result.rows,[buy,hold]);assert.match(result.warning,/unverified/);
}
data=[];assert.deepEqual((await mod.guardOfferHistory([offer,buy])).rows,[buy]);
error={message:'offline'};assert.deepEqual((await mod.guardOfferHistory([offer,buy])).rows,[buy]);
const before=calls;await mod.guardOfferHistory([buy,hold]);assert.equal(calls,before);
console.log('Offer history guard preserves Buy Now/holds and blocks stale actionable Best Offers after failed refresh.');
