import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import ts from "typescript";
const require = createRequire(import.meta.url);
function load(file) {
    const exports = {};
    const code = ts.transpileModule(readFileSync(new URL(file, import.meta.url), "utf8"), { compilerOptions: { module: ts.ModuleKind.CommonJS, jsx: ts.JsxEmit.ReactJSX } }).outputText;
    new Function("exports", "require", code)(exports, name => {
        if (name === "../mutationHeaders") return { mutationHeaders: () => ({}) };
        if (name.startsWith("./")) return load(name + ".ts");
        return require(name);
    });
    return exports;
}
const { ListingBatches } = load("./ListingBatches.tsx");
const props = { quantities: {}, method: "MF", setMethod() {}, onRestore() {}, onBatch() {}, async onCompleted() {}, batch: null, shipmentId: "" };
let html = renderToStaticMarkup(createElement(ListingBatches, props));
assert.match(html, /placeholder="MM\/DD\/YYYY h:mm AM\/PM"[^>]*value=""/);
assert.doesNotMatch(html, /<button[^>]* disabled=[^>]*>Export selected CSV/);
assert.doesNotMatch(html, /aria-invalid="true"/);
const batch = { id: "saved", fulfillment_method: "MF", status: "exported", selection: {}, il_batch_local: null, export_csv: "SAVED CSV", external_reference: "Pending InventoryLab batch" };
html = renderToStaticMarkup(createElement(ListingBatches, { ...props, batch }));
assert.match(html, />Mark listed<\/button>/);
assert.match(html, />Download saved export<\/button>/);
assert.match(html, /value=""/);
html = renderToStaticMarkup(createElement(ListingBatches, { ...props, batch: { ...batch, il_batch_local: "2026-11-29T15:58:00" } }));
assert.match(html, /value="11\/29\/2026 03:58 PM"/);
console.log("MF form starts blank, allows CSV export before IL date, restores unnamed exports and preserves existing dates.");
