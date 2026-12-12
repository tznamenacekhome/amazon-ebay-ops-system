import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import ts from "typescript";

const source = readFileSync(new URL("../api/sourcing/opportunities/route.ts", import.meta.url), "utf8");
const contextSource = source.slice(source.indexOf("async function fetchMyListingContextByAsin("), source.indexOf("async function fetchPipelineQuantityByAsin("));
const mfSource = source.slice(source.indexOf("async function fetchMfInventoryQuantityByAsin("), source.indexOf("async function fetchLatestFbaInventoryQuantityByAsin("));
const queries = [];
let configured = true;
let failOffers = false;
const db = { from(table) {
  const filters = {};
  const query = {
    select() { return query; },
    eq(key, value) { filters[key] = value; return query; },
    in(key, value) { filters[key] = value; return query; },
    order() { return query; },
    range() { return query; },
    then(resolve) {
      queries.push({ table, filters });
      if (table === "amazon_mf_accounts") return Promise.resolve(resolve({ data: configured ? [{ id: "account" }] : [], error: null }));
      if (table === "amazon_skus") return Promise.resolve(resolve({ data: [
        { asin: "BOTH", listing_price: 20, fulfillment_channel: "DEFAULT" },
        { asin: "BOTH", listing_price: 25, fulfillment_channel: "AMAZON_NA" },
      ], error: null }));
      assert.equal(table, "vw_mf_inventory_listings");
      assert.equal(filters.listing_state, "in_stock");
      assert.deepEqual(filters.account_id, ["account"]);
      return Promise.resolve(resolve({ data: [
        { asin: "BOTH", amazon_listed_quantity: 3 },
        { asin: "BOTH", amazon_listed_quantity: 2 },
        { asin: "MFONLY", amazon_listed_quantity: 4 },
        { asin: "ZERO", amazon_listed_quantity: null },
      ], error: failOffers ? { message: "unavailable" } : null }));
    },
  };
  return query;
} };
const code = ts.transpileModule(contextSource + mfSource + "\nreturn { fetchMyListingContextByAsin, fetchMfInventoryQuantityByAsin };", {
  compilerOptions: { target: ts.ScriptTarget.ES2022, module: ts.ModuleKind.CommonJS },
}).outputText;
const api = new Function("supabase", "fetchLatestFbaInventoryQuantityByAsin", "fetchPipelineQuantityByAsin", "pipelineQuantity", "toNumber", "isInactiveListing", "fulfillmentKind", code)(
  db, async () => new Map([["BOTH", 7], ["FBAONLY", 2]]), async () => new Map(),
  () => 0, value => value == null ? null : Number(value), () => false,
  value => value === "DEFAULT" ? "mf" : "fba",
);
const rows = await api.fetchMyListingContextByAsin(["BOTH", "MFONLY", "FBAONLY", "ZERO"]);
assert.equal(rows.get("BOTH").quantity, 12, "Sum FBA and multiple MF SKUs once, independently of price listings");
assert.equal(rows.get("MFONLY").quantity, 4, "MF stock counts without a legacy SKU row");
assert.equal(rows.get("FBAONLY").quantity, 2);
assert.equal(rows.get("ZERO").quantity, 0);
assert.equal(rows.get("BOTH").price, 20);
failOffers = true;
await assert.rejects(api.fetchMfInventoryQuantityByAsin(["BOTH"]), /MF inventory quantities: unavailable/);
configured = false;
queries.length = 0;
assert.equal((await api.fetchMfInventoryQuantityByAsin(["BOTH"])).size, 0);
assert.deepEqual(queries.map(query => query.table), ["amazon_mf_accounts"]);
console.log("Opportunity inventory: combined FBA/MF, MF-only ASINs, multiple SKUs, missing quantities, and errors passed");
