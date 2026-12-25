import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import ts from "typescript";

const source = readFileSync(new URL("../api/amazonSkuIdentity.ts", import.meta.url), "utf8");
const api = {};
new Function("exports", ts.transpileModule(source, { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 } }).outputText)(api);
const asin = "B07FYN3JDL", otherAsin = "B0051TLAZ4";
const marketplace = process.env.AMAZON_SP_API_MARKETPLACE_ID || process.env.AMAZON_MARKETPLACE_ID || "ATVPDKIKX0DER";
const fba = { asin, seller_sku: "1071454126", fulfillment_method: "FBA", condition: "11" };
const generated = api.resolveFbaExportSku([], asin, "new");
assert.equal(generated, "FBA-7855415050");
assert.match(generated, /^FBA-\d{1,10}$/);
assert.ok(generated.length <= 14);
assert.equal(generated.slice(4), api.resolveMfExportSku([], asin, "new").slice(3));
for (const condition of ["11", "new_new", "NEW"]) assert.equal(api.resolveFbaExportSku([], asin, condition), generated);
assert.equal(api.resolveFbaExportSku([], asin, "new"), generated);
assert.notEqual(api.resolveFbaExportSku([], otherAsin, "new"), generated);
assert.notEqual(api.resolveFbaExportSku([], asin, "used_good"), generated);
assert.notEqual(api.resolveFbaExportSku([], asin, "unknown"), generated);
assert.equal(api.resolveFbaExportSku([], asin, "unknown"), api.resolveFbaExportSku([], asin, null));
assert.equal(api.resolveFbaExportSku([fba], asin, "new"), fba.seller_sku);
assert.equal(api.resolveFbaExportSku([{ ...fba, seller_sku: "LEGACY-12345678901234567890" }], asin, "new"), "LEGACY-12345678901234567890");
assert.equal(api.resolveFbaExportSku([{ ...fba, seller_sku: "MF-NAMED-BUT-OBSERVED-FBA" }], asin, "new"), "MF-NAMED-BUT-OBSERVED-FBA");
assert.equal(api.resolveFbaExportSku([{ ...fba, fulfillment_method: "MF" }], asin, "new"), generated);
assert.equal(api.resolveFbaExportSku([{ ...fba, condition: "used_good" }], asin, "new"), generated);
assert.equal(api.resolveFbaExportSku([{ ...fba, asin: otherAsin }], asin, "new"), generated);
const ambiguous = [fba, { ...fba, seller_sku: "OTHER-FBA", last_sale_at: "2026-12-19T12:00:00Z" }];
assert.throws(() => api.resolveFbaExportSku(ambiguous, asin, "new"), /Multiple FBA/);
assert.equal(api.resolveFbaExportSku([{ ...fba, preferred: true }, ambiguous[1]], asin, "new"), fba.seller_sku);
assert.throws(() => api.resolveFbaExportSku([{ ...fba, preferred: true }, { ...ambiguous[1], condition: "used_good" }], asin, "unknown"), /Multiple FBA/);
assert.equal(api.resolveFbaExportSku([], asin, "new", "ORIGINAL-RETURN-FBA"), "ORIGINAL-RETURN-FBA");
assert.equal(api.resolveFbaExportSku(ambiguous, asin, "new", "ORIGINAL-RETURN-FBA"), "ORIGINAL-RETURN-FBA");
assert.throws(() => api.resolveFbaExportSku([{ ...fba, asin: otherAsin, seller_sku: generated }], asin, "new"), /conflicts/);
assert.throws(() => api.resolveFbaExportSku([{ ...fba, seller_sku: generated, fulfillment_method: "MF" }], asin, "new"), /conflicts/);

let listings = [], offers = [], failure = null;
const reads = [];
const get = (row, column) => column.split(".").reduce((value, key) => value?.[key], row);
const db = { from(table) {
  const read = { table, filters: [] }; reads.push(read);
  const query = { select() { return query; }, eq(column, value) { read.filters.push([column, "eq", value]); return query; },
    in(column, values) { read.filters.push([column, "in", values]); return query; },
    then(resolve, reject) {
      if (failure === table) return Promise.resolve({ error: { message: "Unavailable" } }).then(resolve, reject);
      const rows = table === "amazon_skus" ? listings : table === "amazon_mf_offers" ? offers : assert.fail(`Unexpected table ${table}`);
      return Promise.resolve({ data: rows.filter(row => read.filters.every(([column, op, value]) => op === "eq" ? get(row, column) === value : value.includes(get(row, column)))) }).then(resolve, reject);
    } };
  return query;
} };
const selected = [{ asin, seller_sku: generated, condition: "new" }];
await api.validateFbaExportSkus(db, selected);
assert.ok(reads.every(read => read.filters.some(([column, op]) => column === "seller_sku" && op === "in")));
assert.deepEqual(reads[0].filters[0], ["marketplace_id", "eq", marketplace]);
listings = [{ asin: otherAsin, seller_sku: generated, condition: "11", marketplace_id: marketplace, fulfillment_channel: "AMAZON_NA" }];
await assert.rejects(api.validateFbaExportSkus(db, selected), /FBA MSKU.*conflicts/);
listings[0].asin = asin; listings[0].fulfillment_channel = "DEFAULT";
await assert.rejects(api.validateFbaExportSkus(db, selected), /FBA MSKU.*conflicts/);
listings[0].fulfillment_channel = null;
await assert.rejects(api.validateFbaExportSkus(db, selected), /FBA MSKU.*conflicts/);
listings[0].fulfillment_channel = "AMAZON_NA"; listings[0].condition = "used_good";
await assert.rejects(api.validateFbaExportSkus(db, selected), /FBA MSKU.*conflicts/);
listings[0].condition = "11";
await api.validateFbaExportSkus(db, [...selected, { ...selected[0], condition: "unknown" }]);
offers = [{ asin, seller_sku: generated, condition: "new", amazon_mf_accounts: { marketplace_id: marketplace, configured: true } }];
await api.validateFbaExportSkus(db, selected); // Current observed FBA method owns fulfillment.
offers[0].asin = otherAsin;
await assert.rejects(api.validateFbaExportSkus(db, selected), /FBA MSKU.*conflicts/);
offers[0].asin = asin; listings = [];
await assert.rejects(api.validateFbaExportSkus(db, selected), /FBA MSKU.*conflicts/);
offers[0].amazon_mf_accounts.marketplace_id = "OTHER-MARKETPLACE";
await api.validateFbaExportSkus(db, selected);
listings = [{ asin: otherAsin, seller_sku: generated, condition: "11", marketplace_id: "OTHER-MARKETPLACE", fulfillment_channel: "AMAZON_NA" }];
await api.validateFbaExportSkus(db, selected);
await assert.rejects(api.validateFbaExportSkus(db, [...selected, { ...selected[0], asin: otherAsin }]), /selected item/);
await assert.rejects(api.validateFbaExportSkus(db, [...selected, { ...selected[0], condition: "used_good" }]), /selected item/);
for (const table of ["amazon_skus", "amazon_mf_offers"]) {
  failure = table;
  await assert.rejects(api.validateFbaExportSkus(db, selected), /Could not verify FBA MSKU availability/);
}
const beforeEmpty = reads.length;
await api.validateFbaExportSkus(db, []);
assert.equal(reads.length, beforeEmpty);
console.log("FBA SKU creation preserves existing/preferred/source identities, generates stable FBA- plus ten digits only when missing, keeps ambiguities unresolved, and validates scoped identity/collisions without using MF listings.");
