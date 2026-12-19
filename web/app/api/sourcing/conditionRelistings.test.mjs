import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import ts from 'typescript';
let actions=[],failure=false,queries=[];
const db={from(table){assert.equal(table,'sourcing_actions');let filters=[],start=0,end=999;const q={
 select(){return q;},in(k,v){filters.push([k,v]);return q;},order(){return q;},range(a,b){start=a;end=b;return q;},then(done){queries.push({filters,start,end});return Promise.resolve(done(failure?{error:{message:'offline'}}:{data:actions.filter(a=>filters.every(([k,v])=>v.includes(a[k]))).slice(start,end+1),error:null}));}};return q;}};
const automatic={};new Function('exports',ts.transpileModule(readFileSync(new URL('./automaticActions.ts',import.meta.url),'utf8'),{compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022}}).outputText)(automatic);
const api={};new Function('require','exports',ts.transpileModule(readFileSync(new URL('./actionedListings.ts',import.meta.url),'utf8'),{compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022}}).outputText)(name=>name==='./automaticActions'?automatic:({supabase:db}),api);
const current=(change={})=>({asin:'B00000G16I',status:'open',ebay_item_id:'v1|801012968571|0',sourcing_ebay_candidates:{ebay_item_id:'v1|801012968571|0',seller_username:'god.tier.loot',ebay_title:'Sim City 3000 - PC Sealed New'},...change});
const prior=(reason='incomplete_product',change={})=>({asin:'B00000G16I',action_type:'dismissed',dismiss_reason:reason,ebay_item_id:'v1|800983138098|0',sourcing_ebay_candidates:{ebay_item_id:'v1|800983138098|0',seller_username:'god.tier.loot',ebay_title:'Sim City 3000 - PC Sealed New'},...change});
for(const reason of ['incomplete_product','packaging_damage']){
 actions=[prior(reason)];assert.deepEqual(await api.excludeActionedListings([current()]),[],reason+' follows relisting');
 assert.deepEqual(await api.excludeActionedListings([current({status:'rejected'}),current({status:'watching'})]),[],'Closest Excluded and watch candidates are suppressed');
 assert.equal((await api.excludeActionedListings([current({status:'dismissed'})])).length,1,'History remains visible');
 const other=current();other.sourcing_ebay_candidates.seller_username='another-seller';assert.equal((await api.excludeActionedListings([other])).length,1,'Other seller remains eligible');
 const edition=current();edition.sourcing_ebay_candidates.ebay_title+=' Deluxe Edition';assert.equal((await api.excludeActionedListings([edition])).length,1,'Changed product wording is not guessed equivalent');
 assert.equal((await api.excludeActionedListings([current({asin:'DIFFERENT'})])).length,1,'No cross-ASIN suppression');
 const variant=current({ebay_item_id:'v1|801012968571|123'});variant.sourcing_ebay_candidates.ebay_item_id=variant.ebay_item_id;assert.equal((await api.excludeActionedListings([variant])).length,1,'Do not infer variation identity from generic title');
 const normalized=current();normalized.sourcing_ebay_candidates.seller_username=' GOD.TIER.LOOT ';normalized.sourcing_ebay_candidates.ebay_title=' Sim City 3000 - PC   Sealed New ';assert.equal((await api.excludeActionedListings([normalized])).length,0);
 actions=[prior(reason,{ebay_item_id:'v1|801012968571|0'})];assert.equal((await api.excludeActionedListings([current({asin:'OTHER-ASIN'})])).length,0,'Physical listing condition applies across duplicate ASIN proposals');
}
actions=[prior('wrong_product')];assert.equal((await api.excludeActionedListings([current()])).length,1,'Only requested condition reasons carry to relistings');
actions=Array.from({length:1000},()=>prior('incomplete_product',{sourcing_ebay_candidates:{ebay_item_id:'v1|800983138098|0',seller_username:'other',ebay_title:'Other'}}));actions.push(prior());queries=[];assert.equal((await api.excludeActionedListings([current()])).length,0);assert(queries.some(q=>q.start===1000),'Paginate dismissal history');
failure=true;await assert.rejects(api.excludeActionedListings([current()]),/Could not verify sourcing/);
console.log('Condition relisting suppression: reported Sim City case, both reasons, source-neutral active scopes, history, seller/ASIN/title/variation boundaries, normalization, pagination and errors passed.');
