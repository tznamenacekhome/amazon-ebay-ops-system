import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import ts from "typescript";
const mod = {};
new Function("exports", ts.transpileModule(readFileSync(new URL("./closestExcludedRunFilter.ts", import.meta.url), "utf8"), { compilerOptions: { module: ts.ModuleKind.CommonJS } }).outputText)(mod);
const { closestExcludedRunFilter } = mod;
const tab = "97fc964e-a4f2-43bb-a5ca-90381d1352b8";
assert.deepEqual(closestExcludedRunFilter("all"), {});
assert.deepEqual(closestExcludedRunFilter("latest_catalog"), { latestCatalog: "1" });
assert.deepEqual(closestExcludedRunFilter("cycle-180"), { coverageCycleId: "cycle-180" });
assert.deepEqual(closestExcludedRunFilter(`flipmine:${tab}`), { flipmineTabId: tab });
// Switching the single picker must never combine a catalog cycle with a tab.
assert.equal(new URLSearchParams(closestExcludedRunFilter(`flipmine:${tab}`)).has("coverageCycleId"), false);
assert.equal(new URLSearchParams(closestExcludedRunFilter("cycle-180")).has("flipmineTabId"), false);
console.log("Closest Excluded picker selects latest runs, catalog cycles or exact Flipmine tabs without mixing filters.");
