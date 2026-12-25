import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import ts from "typescript";
const source = readFileSync(new URL("../api/amazonSkuIdentity.ts", import.meta.url), "utf8");
const api = {};
new Function("exports", ts.transpileModule(source, { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 } }).outputText)(api);
for (const value of ["DEFAULT", "MFN", "MF", "FBM", "MERCHANT_NA"]) assert.equal(api.fulfillmentMethod(value), "MF");
for (const value of ["Amazon", "AMAZON_NA", "AFN", "FBA"]) assert.equal(api.fulfillmentMethod(value), "FBA");
assert.equal(api.fulfillmentMethod("AMAZON_NA,DEFAULT"), null);
const mappings = [
  { asin: "ASIN", seller_sku: "FBA-SKU", fulfillment_method: "FBA", condition: "11" },
  { asin: "ASIN", seller_sku: "MF-SKU", fulfillment_method: "MF", condition: "new_new" },
];
assert.equal(api.resolveListingSku(mappings, "ASIN", "FBA", "new"), "FBA-SKU");
assert.equal(api.resolveListingSku(mappings, "ASIN", "MF", "11"), "MF-SKU");
assert.equal(api.resolveListingSku(mappings, "ASIN", "MF", "unknown"), "MF-SKU");
assert.equal(api.resolveListingSku(mappings.slice(0, 1), "ASIN", "MF", "new"), null);
assert.equal(api.resolveListingSku([...mappings, { ...mappings[1], seller_sku: "MF-OTHER" }], "ASIN", "MF", "new"), null);
console.log("Fulfillment-scoped MSKU selection, DEFAULT normalization, conditions, missing and ambiguous mappings passed.");
assert.equal(api.resolveMfExportSku(mappings, "ASIN", "new"), "MF-SKU");
assert.equal(api.resolveMfExportSku(mappings.slice(0, 1), "ASIN", "new"), "MF-FBA-SKU");
const generated = api.resolveMfExportSku([], "B07FYN3JDL", "new");
assert.match(generated, /^MF-\d{1,10}$/);
assert.ok(generated.length <= 13);
assert.equal(api.resolveMfExportSku([], "B07FYN3JDL", "11"), generated);
assert.notEqual(api.resolveMfExportSku([], "B07FYN3JDL", "used_good"), generated);
assert.notEqual(api.resolveMfExportSku([], "B07FYN3JDM", "new"), generated);
assert.throws(() => api.resolveMfExportSku([...mappings, { ...mappings[1], seller_sku: "OTHER" }], "ASIN", "new"), /Multiple MF/);
assert.throws(() => api.resolveMfExportSku([{ ...mappings[0], seller_sku: "X".repeat(38) }], "ASIN", "new"), /40-character/);
assert.throws(() => api.resolveMfExportSku([{ ...mappings[0], asin: "OTHER", seller_sku: generated }], "B07FYN3JDL", "new"), /conflicts/);
console.log("MF export fallback, stable numeric SKUs, condition separation, ambiguity and collision checks passed.");

const asin = "B07XFNRHZX";
const fbaChoices = ["1071453885", "1071454126"].map(seller_sku => ({ asin, seller_sku, fulfillment_method: "FBA", condition: "11", last_sale_at: seller_sku === "1071454126" ? "2026-09-26T23:40:21Z" : null }));
assert.equal(api.resolveListingSku(fbaChoices, asin, "FBA", "new"), null);
assert.equal(api.resolveMfExportSku(fbaChoices, asin, "unknown"), "MF-1071454126");
const selectedChoices = fbaChoices.map(row => ({ ...row, preferred: row.seller_sku === "1071454126" }));
for (const condition of ["new", "11", "unknown"]) {
  assert.equal(api.resolveListingSku(selectedChoices, asin, "FBA", condition), "1071454126");
  assert.equal(api.resolveMfExportSku(selectedChoices, asin, condition), "MF-1071454126");
}
assert.equal(api.resolveListingSku(selectedChoices, asin, "MF", "new"), null);
assert.equal(api.resolveListingSku(selectedChoices, asin, "FBA", "used_good"), null);
assert.equal(api.resolveListingSku(selectedChoices, "OTHER", "FBA", "new"), null);
const usedChoice = { asin, seller_sku: "USED", fulfillment_method: "FBA", condition: "used_good" };
assert.equal(api.resolveListingSku([...selectedChoices, usedChoice], asin, "FBA", "unknown"), null);
assert.match(api.resolveMfExportSku([...selectedChoices, usedChoice], asin, "unknown"), /^MF-\d{1,10}$/);
assert.equal(api.resolveListingSku([...selectedChoices, usedChoice], asin, "FBA", "used_good"), "USED");
assert.equal(api.resolveMfExportSku([...selectedChoices, { asin, seller_sku: "EXISTING-MF", condition: "new", fulfillment_method: "MF" }], asin, "new"), "EXISTING-MF");
assert.equal(api.resolveListingSku(fbaChoices.map(row => ({ ...row, preferred: true })), asin, "FBA", "new"), null);

const marketplace = process.env.AMAZON_SP_API_MARKETPLACE_ID || process.env.AMAZON_MARKETPLACE_ID || "ATVPDKIKX0DER";
let observations = fbaChoices.map(row => ({ ...row, marketplace_id: marketplace, fulfillment_channel: "AMAZON_NA" }));
let preferences = [{ asin, seller_sku: "1071454126", marketplace_id: marketplace, fulfillment_method: "FBA", condition: "new" }];
let preferenceError = null;
const reads = [];
const db = { from(table) {
  const filters = [];
  const includes = [];
  reads.push({ table, filters });
  return { select() { return this; }, eq(column, value) { filters.push([column, value]); return this; },
    in(column, values) { includes.push([column, values]); return this; },
    then(resolve, reject) {
      if (table === "amazon_mf_offers") return Promise.resolve({ data: [] }).then(resolve, reject);
      if (table === "amazon_listing_sku_preferences" && preferenceError) return Promise.resolve({ error: { message: preferenceError } }).then(resolve, reject);
      const rows = table === "amazon_skus" ? observations : preferences;
      return Promise.resolve({ data: rows.filter(row => includes.every(([key, values]) => values.includes(row[key])) && filters.every(([key, value]) => row[key] === value)) }).then(resolve, reject);
    } };
} };
const fetched = await api.fetchListingSkuMappings(db, [asin], "FBA");
assert.equal(fetched.length, 2);
assert.equal(api.resolveListingSku(fetched, asin, "FBA", "new"), "1071454126");
assert.match(api.resolveMfExportSku(fetched, asin, "unknown"), /^MF-\d{1,10}$/); // Sales were not loaded by the ordinary FBA lookup.
assert.deepEqual(reads[0].filters, [["marketplace_id", marketplace]]);
assert.deepEqual(reads[1].filters, [["marketplace_id", marketplace], ["fulfillment_method", "FBA"]]);
preferences = [{ ...preferences[0], marketplace_id: "OTHER-MARKETPLACE" }];
assert.equal(api.resolveListingSku(await api.fetchListingSkuMappings(db, [asin], "FBA"), asin, "FBA", "new"), null);
preferences = [{ ...preferences[0], marketplace_id: marketplace }];
assert.deepEqual(await api.fetchListingSkuMappings(db, [asin], "MF"), []);
for (const changed of [
  observations.filter(row => row.seller_sku !== "1071454126"),
  observations.map(row => row.seller_sku === "1071454126" ? { ...row, asin: "B000000000" } : row),
  observations.map(row => row.seller_sku === "1071454126" ? { ...row, condition: "used_good" } : row),
  observations.map(row => row.seller_sku === "1071454126" ? { ...row, fulfillment_channel: "DEFAULT" } : row),
]) {
  const original = observations; observations = changed;
  await assert.rejects(api.fetchListingSkuMappings(db, [asin], "FBA"), /Saved FBA MSKU 1071454126 no longer matches/);
  observations = original;
}
preferenceError = "unavailable";
await assert.rejects(api.fetchListingSkuMappings(db, [asin], "FBA"), /preference lookup failed/);
const readsBefore = reads.length;
assert.deepEqual(await api.fetchListingSkuMappings(db, [], "FBA"), []);
assert.equal(reads.length, readsBefore);
console.log("Persisted operator choices resolve the actual ambiguity, preserve method/marketplace/condition scope, and reject stale choices without guessing.");
