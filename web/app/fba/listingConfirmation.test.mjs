import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import ts from "typescript";
const mod = {};
new Function("exports", ts.transpileModule(readFileSync(new URL("./listingConfirmation.ts", import.meta.url), "utf8"), { compilerOptions: { module: ts.ModuleKind.CommonJS } }).outputText)(mod);
const { confirmationSelection, allocationTitle } = mod;
const rows = [
    { id: "export-a", source_key: "purchase-a", quantity: 9, listed_quantity: 0, snapshot: { amazon_title: "Game A" } },
    { id: "export-b", source_key: "purchase-b", quantity: 2, listed_quantity: 0, snapshot: { amazon_title: "Game B" } },
];
// After CSV export, the operator unchecks B and reduces A in the Prep Queue.
const current = { "purchase-a": "3", "purchase-b": "0", "not-exported": "5" };
let selected = confirmationSelection(rows, current);
assert.equal(selected["export-a"].quantity, "3");
assert.equal(selected["export-b"].quantity, "0");
assert.equal(selected["not-exported"], undefined);
assert.deepEqual(Object.entries(selected).filter(([, row]) => Number(row.quantity) > 0).map(([id]) => id), ["export-a"]);
assert.equal(rows[1].quantity, 2); // Frozen export and saved allocation stay intact.
assert.equal(current["purchase-b"], "0");
// A reopened partially listed batch cannot confirm already consumed/transferred units.
selected = confirmationSelection([{ ...rows[0], listed_quantity: 4, transferred_quantity: 2 }], { "purchase-a": "9" });
assert.equal(selected["export-a"].quantity, "3");
for (const value of ["0", "", "-1", "1.5", "invalid"]) {
    assert.equal(confirmationSelection(rows, { "purchase-a": value })["export-a"].quantity, "0");
}
assert.equal(confirmationSelection([{ ...rows[0], listed_quantity: 9 }], current)["export-a"].quantity, "0");
assert.equal(allocationTitle(rows[0]), "Game A");
assert.equal(allocationTitle({ ...rows[0], snapshot: { title: "Legacy game" } }), "Legacy game");
assert.equal(allocationTitle({ ...rows[0], snapshot: { amazon_title: " ", title: "" } }), "Title unavailable");
console.log("Confirmation respects post-export deselection, partial quantities, frozen exports, allocation bounds and titles.");
