import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import ts from "typescript";

const source = readFileSync(new URL("../api/amazonSkuIdentity.ts", import.meta.url), "utf8");
const api = {};
new Function("exports", ts.transpileModule(source, { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 } }).outputText)(api);
const asin = "B07XFNRHZX", otherAsin = "B0051TLAZ4";
const marketplace = process.env.AMAZON_SP_API_MARKETPLACE_ID || process.env.AMAZON_MARKETPLACE_ID || "ATVPDKIKX0DER";
const fba = (sku, soldAt = null, condition = "new") => ({ asin, seller_sku: sku, fulfillment_method: "FBA", condition, last_sale_at: soldAt });
const older = fba("1071453885", "2026-04-07T12:00:00Z"), newer = fba("1071454126", "2026-09-26T23:40:21Z");
const fallback = api.resolveMfExportSku([], asin, "new");
assert.match(fallback, /^MF-\d{1,10}$/);
assert.ok(fallback.length <= 13);
for (const condition of ["11", "new_new", "NEW"]) assert.equal(api.resolveMfExportSku([], asin, condition), fallback);
assert.equal(api.resolveMfExportSku([], asin, "new"), fallback);
assert.notEqual(api.resolveMfExportSku([], otherAsin, "new"), fallback);
assert.notEqual(api.resolveMfExportSku([], asin, "used_good"), fallback);

const legacyMf = { asin, seller_sku: "MF-144066263297769815596495629667", condition: "11", fulfillment_method: "MF" };
assert.equal(api.resolveMfExportSku([older, newer, legacyMf], asin, "new"), legacyMf.seller_sku);
assert.equal(api.resolveMfExportSku([{ ...legacyMf, seller_sku: "EXISTING-UNPREFIXED" }], asin, "new"), "EXISTING-UNPREFIXED");
assert.throws(() => api.resolveMfExportSku([legacyMf, { ...legacyMf, seller_sku: "OTHER-MF" }], asin, "new"), /Multiple MF/);
assert.equal(api.resolveMfExportSku([fba("ALPHANUMERIC-1234567890")], asin, "new"), "MF-ALPHANUMERIC-1234567890");
assert.equal(api.resolveMfExportSku([older, newer], asin, "new"), "MF-1071454126");
assert.equal(api.resolveMfExportSku([newer, older], asin, "new"), "MF-1071454126");
assert.equal(api.resolveMfExportSku([{ ...older, preferred: true }, newer], asin, "new"), "MF-1071454126");
assert.equal(api.resolveMfExportSku([fba("NO-SALES"), newer], asin, "new"), "MF-1071454126");
assert.equal(api.resolveMfExportSku([newer, { ...newer }, older], asin, "new"), "MF-1071454126");
assert.equal(api.resolveMfExportSku([fba("NO-SALES"), fba("NO-SALES-2")], asin, "new"), fallback);
assert.equal(api.resolveMfExportSku([older, { ...newer, last_sale_at: older.last_sale_at }], asin, "new"), fallback);
assert.equal(api.resolveMfExportSku([older, { ...newer, last_sale_at: "2026-04-07T05:00:00-07:00" }], asin, "new"), fallback);
assert.equal(api.resolveMfExportSku([older, { ...newer, last_sale_at: "invalid" }], asin, "new"), fallback);
assert.equal(api.resolveMfExportSku([older, { ...newer, last_sale_at: undefined }], asin, "new"), fallback);
assert.equal(api.resolveMfExportSku([fba("USED", newer.last_sale_at, "used_good")], asin, "new"), fallback);
assert.match(api.resolveMfExportSku([older, fba("USED", newer.last_sale_at, "used_good")], asin, "unknown"), /^MF-\d{1,10}$/);

const reads = [];
let listings = [older, newer].map(row => ({ ...row, marketplace_id: marketplace, fulfillment_channel: "AMAZON_NA" }));
let offers = [], preferences = [{ asin, seller_sku: "STALE-FBA-CHOICE", condition: "new", marketplace_id: marketplace, fulfillment_method: "FBA" }];
const sale = (sku, at, changes = {}) => ({ asin, seller_sku: sku, quantity_shipped: 1,
  sale: { purchase_date: at, marketplace_id: marketplace, fulfillment_channel: "AFN", order_status: "Shipped" }, ...changes });
let sales = [sale(newer.seller_sku, newer.last_sale_at), sale(older.seller_sku, older.last_sale_at), sale(newer.seller_sku, "2026-08-01T12:00:00Z")];
for (const [key, value] of [["marketplace_id", "OTHER"], ["fulfillment_channel", "MFN"], ["order_status", "Canceled"], ["order_status", "Pending"]]) {
  const invalid = sale(older.seller_sku, "2026-12-19T23:00:00Z"); invalid.sale[key] = value; sales.push(invalid);
}
sales.push(sale(older.seller_sku, "2026-12-19T23:00:00Z", { asin: otherAsin }));
sales.push(sale(older.seller_sku, "2026-12-19T23:00:00Z", { quantity_shipped: 0 }));
let failedSaleSku = null, rejectedSaleSku = null, availabilityFailure = false;
function valueAt(row, column) { return column.split(".").reduce((value, key) => value?.[key], row); }
const db = { from(table) {
  const read = { table, filters: [], ordering: null, limit: null, selection: null }; reads.push(read);
  const query = { select(columns) { read.selection = columns; return query; },
    eq(column, value) { read.filters.push([column, "eq", value]); return query; },
    gt(column, value) { read.filters.push([column, "gt", value]); return query; },
    in(column, values) { read.filters.push([column, "in", values]); return query; },
    not(column, op, value) { assert.equal(op, "is"); assert.equal(value, null); read.filters.push([column, "not-null"]); return query; },
    order(column, options) { read.ordering = [column, options]; return query; },
    limit(count) { read.limit = count; return query; },
    then(resolve, reject) {
      const sku = read.filters.find(([column]) => column === "seller_sku")?.[2];
      if (table === "amazon_sales_order_items" && sku === rejectedSaleSku) return Promise.reject(Error("Network unavailable")).then(resolve, reject);
      if ((table === "amazon_sales_order_items" && sku === failedSaleSku) || (availabilityFailure && table === "amazon_skus")) return Promise.resolve({ error: { message: "Unavailable" } }).then(resolve, reject);
      const rows = ({ amazon_skus: listings, amazon_mf_offers: offers, amazon_listing_sku_preferences: preferences, amazon_sales_order_items: sales })[table];
      assert.ok(rows, `Unexpected table ${table}`);
      let result = rows.filter(row => read.filters.every(([column, op, value]) => {
        const actual = valueAt(row, column);
        return op === "eq" ? actual === value : op === "gt" ? actual > value : op === "in" ? value.includes(actual) : actual !== null && actual !== undefined;
      }));
      if (read.ordering) {
        assert.deepEqual(read.ordering, ["sale(purchase_date)", { ascending: false }]);
        result = result.toSorted((a, b) => Date.parse(b.sale.purchase_date) - Date.parse(a.sale.purchase_date));
      }
      if (read.limit !== null) result = result.slice(0, read.limit);
      return Promise.resolve({ data: result }).then(resolve, reject);
    } };
  return query;
} };

let mappings = await api.fetchMfExportSkuMappings(db, [asin]);
assert.equal(api.resolveMfExportSku(mappings, asin, "new"), "MF-1071454126");
assert.equal(reads.filter(row => row.table === "amazon_listing_sku_preferences").length, 1); // FBA preferences do not replace the sales rule.
const saleReads = reads.filter(row => row.table === "amazon_sales_order_items");
assert.equal(saleReads.length, 2);
for (const read of saleReads) {
  assert.equal(read.limit, 1);
  assert.equal(read.selection, "sale:amazon_sales_orders!inner(purchase_date)");
  assert.ok(read.filters.some(([column, op, value]) => column === "asin" && op === "eq" && value === asin));
  assert.ok(read.filters.some(([column, op, value]) => column === "sale.marketplace_id" && op === "eq" && value === marketplace));
}
const beforeExistingMf = reads.length;
await api.fetchMfExportSkuMappings(db, [asin], [legacyMf]);
assert.equal(reads.slice(beforeExistingMf).filter(row => row.table === "amazon_sales_order_items").length, 0);
const originalListings = listings;
listings = listings.slice(0, 1);
const beforeSingleFba = reads.length;
mappings = await api.fetchMfExportSkuMappings(db, [asin]);
assert.equal(api.resolveMfExportSku(mappings, asin, "new"), `MF-${older.seller_sku}`);
assert.equal(reads.slice(beforeSingleFba).filter(row => row.table === "amazon_sales_order_items").length, 0);
listings = originalListings;
const originalWarn = console.warn; let warnings = 0;
console.warn = () => warnings++;
try {
  failedSaleSku = older.seller_sku;
  mappings = await api.fetchMfExportSkuMappings(db, [asin]);
  assert.equal(api.resolveMfExportSku(mappings, asin, "new"), fallback);
  assert.equal(warnings, 1);
  failedSaleSku = null; rejectedSaleSku = older.seller_sku;
  mappings = await api.fetchMfExportSkuMappings(db, [asin]);
  assert.equal(api.resolveMfExportSku(mappings, asin, "new"), fallback);
  assert.equal(warnings, 2);
} finally { console.warn = originalWarn; failedSaleSku = null; rejectedSaleSku = null; }
sales = [];
mappings = await api.fetchMfExportSkuMappings(db, [asin]);
assert.equal(api.resolveMfExportSku(mappings, asin, "new"), fallback);

const selected = [{ asin, seller_sku: fallback, condition: "new" }];
await api.validateMfExportSkus(db, selected);
listings = [{ asin: otherAsin, seller_sku: fallback, condition: "11", marketplace_id: marketplace, fulfillment_channel: "DEFAULT" }];
await assert.rejects(api.validateMfExportSkus(db, selected), /conflicts with another listing/);
listings[0].asin = asin; listings[0].fulfillment_channel = "AMAZON_NA";
await assert.rejects(api.validateMfExportSkus(db, selected), /conflicts with another listing/);
listings[0].fulfillment_channel = "DEFAULT"; listings[0].condition = "used_good";
await assert.rejects(api.validateMfExportSkus(db, selected), /conflicts with another listing/);
listings[0].condition = "11";
await api.validateMfExportSkus(db, [...selected, { ...selected[0], condition: "unknown" }]);
offers = [{ asin, seller_sku: fallback, condition: "new", amazon_mf_accounts: { marketplace_id: marketplace, configured: true } }];
listings[0].fulfillment_channel = null;
await api.validateMfExportSkus(db, selected); // Existing identified MF offers retain their reuse rules.
listings[0].fulfillment_channel = "DEFAULT"; listings[0].condition = null;
await api.validateMfExportSkus(db, selected);
listings[0].fulfillment_channel = "AMAZON_NA";
await assert.rejects(api.validateMfExportSkus(db, selected), /conflicts with another listing/);
listings = [];
await assert.rejects(api.validateMfExportSkus(db, [...selected, { ...selected[0], asin: otherAsin }]), /selected item/);
await assert.rejects(api.validateMfExportSkus(db, [...selected, { ...selected[0], condition: "used_good" }]), /selected item/);
listings = [];
offers = [{ asin: otherAsin, seller_sku: fallback, condition: "new", amazon_mf_accounts: { marketplace_id: marketplace, configured: true } }];
await assert.rejects(api.validateMfExportSkus(db, selected), /conflicts with another listing/);
availabilityFailure = true;
await assert.rejects(api.validateMfExportSkus(db, selected), /Could not verify/);
const beforeEmpty = reads.length;
await api.validateMfExportSkus(db, []);
assert.equal(reads.length, beforeEmpty);
console.log("MF generation follows all four rules: existing reuse, unique FBA prefix, unique latest shipped FBA sale, and deterministic 10-digit fallback; scoped reads, ties, failures and known-listing collisions passed.");
