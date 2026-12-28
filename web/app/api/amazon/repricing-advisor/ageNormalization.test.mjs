import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import ts from "typescript";

const root = fileURLToPath(new URL("../../../../../", import.meta.url));
const python = process.env.MBOP_TEST_PYTHON || fileURLToPath(new URL("../../../../../.venv/Scripts/python.exe", import.meta.url));
const pipeline = JSON.parse(execFileSync(python, ["tests/test_amazon_inventory_planning_age.py", "--pipeline-json"], { cwd: root, encoding: "utf8" }));
function load(path, names, requireMock) {
  const source = readFileSync(path, "utf8") + `\nexport { ${names.join(", ")} };`;
  const exports = {};
  new Function("require", "exports", ts.transpileModule(source, { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022, jsx: ts.JsxEmit.ReactJSX } }).outputText)(requireMock, exports);
  return exports;
}
const api = load(new URL("route.ts", import.meta.url), ["buildAdvisorRows", "keyBySku", "summarizeRows", "planningAgeStatus"], name => {
  if (name === "next/server") return { NextResponse: { json: value => value } };
  if (name === "../../_server") return { createServerSupabaseClient: () => ({ from() { throw new Error("Unexpected DB access"); } }) };
  throw new Error(`Unexpected import: ${name}`);
});
const ui = load(new URL("../../../repricing/page.tsx", import.meta.url), ["inAgeBucket", "ageDisplay", "summarizeAdvisorRows"], () => ({}));

function advise(planning, overrides = {}) {
  const seller_sku = planning?.seller_sku || "age-fixture";
  const marketplace_id = planning?.marketplace_id || "ATVPDKIKX0DER";
  const asin = planning?.asin || "B000000001";
  const inventory = { seller_sku, marketplace_id, asin, fulfillable_quantity: Math.max(1, planning?.available_quantity || 0), condition: "new" };
  const sku = { seller_sku, marketplace_id, asin, listing_status: "ACTIVE", listing_price: 30 };
  const informed = { seller_sku, current_price: 30, buy_box_price: 30, repricing_enabled: true, raw_row_json: {} };
  const fallback = { seller_sku, active_cost_per_unit: 10, active_date_purchased: new Date().toISOString().slice(0, 10) };
  return api.buildAdvisorRows([inventory], api.keyBySku([sku]), new Map(), api.keyBySku(planning ? [planning] : []),
    new Map([[seller_sku, { ...informed, ...overrides }]]), new Map(), new Map([[seller_sku, fallback]]),
    new Map([[asin, { asin, captured_at: new Date().toISOString(), buy_box_price_current_cents: 3000 }]]), new Map(), new Map());
}
for (const name of ["split", "legacy", "both", "partial_with_legacy", "mixed"]) {
  const [row] = advise(pipeline.cases[name]);
  assert.equal(row.amazon_age_bucket, "365+", name);
  assert.equal(row.inv_age_365_plus_days, 5);
  assert.equal(row.planning_age_data_status, "complete");
  assert.equal(row.recommendation_tier, "Liquidate");
  assert.equal(ui.ageDisplay(row), "365+");
  assert.equal(ui.inAgeBucket(row, "365+"), true);
  assert.deepEqual(ui.summarizeAdvisorRows([row]), api.summarizeRows([row]));
}
for (const name of ["missing", "partial", "partial_zero", "blank", "invalid", "missing_middle", "all_missing", "ca_split_only"]) {
  const [row] = advise(pipeline.cases[name]);
  assert.equal(row.recommendation_tier, "Needs Data", name);
  assert.equal(row.amazon_age_bucket, null);
  assert.equal(row.amazon_age_source, "Missing");
  assert.equal(row.recommended_target_price, null);
  assert.equal(ui.inAgeBucket(row, "Missing"), true);
  assert.equal(ui.inAgeBucket(row, "0-90"), false);
  assert.notEqual(ui.ageDisplay(row), "0d");
  assert.deepEqual(ui.summarizeAdvisorRows([row]), api.summarizeRows([row]));
}
assert.equal(api.planningAgeStatus(pipeline.cases.zero), "complete");
assert.equal(pipeline.cases.zero.inv_age_365_plus_days, 0);
assert.equal(pipeline.cases.both_zero.inv_age_365_plus_days, 0);
assert.equal(advise(pipeline.cases.zero).length, 0); // Existing fallback-date policy, no invented oldest bucket.
assert.equal(advise(pipeline.cases.fresh).length, 0); // True fresh stock stays out of the actionable queue.
assert.equal(advise(undefined).length, 0); // No planning row retains the existing purchase-date fallback.
assert.equal(advise(pipeline.cases.mixed, { raw_row_json: { "current-velocity": "1" } }).length, 0); // Existing recent-sales exclusion remains authoritative.
const [mixed] = advise(pipeline.cases.mixed);
assert.equal(api.summarizeRows([mixed]).aged_capital_over_90_days, 50);
assert.equal(api.summarizeRows([mixed]).aged_capital_over_180_days, 50);
assert.equal(api.summarizeRows([mixed]).total_units, 105);

const saved = pipeline.saved.flatMap(row => advise(row));
assert.equal(saved.length, 10);
assert.equal(saved.reduce((sum, row) => sum + row.inv_age_365_plus_days, 0), 55);
assert.ok(saved.every(row => row.amazon_age_bucket === "365+"));
assert.deepEqual(ui.summarizeAdvisorRows(saved), api.summarizeRows(saved));
assert.equal(api.summarizeRows(saved).aged_capital_over_180_days, 580); // 55 recovered + three already-known older units.
console.log("Saved TSV -> snapshot insert payload -> advisor tiers, mixed-stock capital, UI summaries/filters passed; no provider requests or writes.");
