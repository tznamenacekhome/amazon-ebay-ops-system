import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import ts from 'typescript';

const require = createRequire(import.meta.url);
function load(file) {
  const exports = {};
  const code = ts.transpileModule(readFileSync(new URL(file, import.meta.url), 'utf8'), { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022, jsx: ts.JsxEmit.ReactJSX } }).outputText;
  new Function('exports', 'require', code)(exports, require);
  return exports;
}
const { batchContents } = load('../api/amazon-listing-batches/batchContents.ts');
const { BatchContentsTable } = load('./BatchContents.tsx');
const line = (id, order, asin, quantity, cost, other = {}) => ({ id, source_key: id, purchase_id: order, quantity, listed_quantity: quantity, transferred_quantity: 0,
  snapshot: { asin, amazon_title: 'Catalog title ' + asin, title: 'Supplier title', supplier_order_id: 'Invoice-' + order, supplier: 'Supplier', order_date: '2026-12-12', unit_cost: cost, condition: 'new', seller_sku: 'MF-SKU', ...other } });
const source = { id: 'batch', status: 'completed', allocations: [
  line('1', 'order-a', 'B07D57FB1C', 2, 19.30),
  line('2', 'order-b', 'B0051TLAZ4', 1, 12.34),
  line('3', 'order-a', 'B07D57FB1C', 2, 19.31, { condition: 'used', seller_sku: 'MF-USED' }),
  line('4', 'order-c', 'B07D57FB1C', 3, 10, { supplier_order_id: 'Invoice-order-a' }),
] };
const contents = batchContents(source);
assert.equal(contents.groups.length, 2);
const game = contents.groups.find(group => group.asin === 'B07D57FB1C');
assert.equal(game.orders.length, 2, 'Identical invoice references on different purchase IDs remain distinct orders');
const order = game.orders.find(order => order.purchase_id === 'order-a');
assert.equal(order.lines.length, 2); assert.equal(order.total_cost, 77.22); assert.equal(order.quantity, 4);
assert.equal(order.lines[0].unit_cost, 19.30); assert.equal(order.lines[1].unit_cost, 19.31);
assert.equal(order.lines[1].condition, 'used'); assert.equal(order.lines[1].seller_sku, 'MF-USED');
assert.equal(game.total_cost, 107.22); assert.equal(game.quantity, 7);
assert.deepEqual(source.allocations.map(line => line.quantity), [2, 1, 2, 3]);
const html = renderToStaticMarkup(createElement(BatchContentsTable, { contents }));
assert.match(html, /Catalog title B07D57FB1C/); assert.match(html, /Invoice-order-a/);
assert.match(html, /rowSpan="2"/i); assert.match(html, /\$19\.30/); assert.match(html, /\$19\.31/); assert.match(html, /\$77\.22/);
assert.match(html, /MF-USED/); assert.match(html, /https:\/\/www.amazon.com\/dp\/B07D57FB1C/);
assert.doesNotMatch(html, />Open<|>Mark listed<|<input/);

const recovery = batchContents({ id: 'recovery', status: 'partially_listed', allocations: [{ ...line('5', 'a', 'B07D57FB1C', 5, 12.34), listed_quantity: 2, transferred_quantity: 2 }] });
assert.equal(recovery.groups[0].quantity, 3); assert.equal(recovery.groups[0].listed_quantity, 2);
assert.equal(recovery.groups[0].transferred_quantity, 2); assert.equal(recovery.groups[0].total_cost, 37.02);
const unknown = batchContents({ id: 'unknown', status: 'completed', allocations: [line('a', 'same', '', 1, null), line('b', 'same', '', 1, ''), line('c', 'zero', 'B07D57FB1C', 1, 0)] });
assert.equal(unknown.groups.length, 3, 'Missing ASINs do not merge unrelated source products');
assert.ok(unknown.groups.filter(group => !group.asin).every(group => group.total_cost === null));
assert.equal(unknown.groups.find(group => group.asin).total_cost, 0);
const fallback = batchContents({ id: 'fallback', status: 'completed', allocations: [line('x', 'a', 'B07D57FB1C', 1, 1, { amazon_title: null }), line('y', 'a', 'B07D57FB1C', 1, 1)] });
assert.equal(fallback.groups[0].title, 'Catalog title B07D57FB1C');
for (const status of ['draft', 'exported']) {
  const empty = renderToStaticMarkup(createElement(BatchContentsTable, { contents: batchContents({ id: 'empty', status, allocations: [] }) }));
  assert.match(empty, status === 'draft' ? /draft has no saved export contents/ : /No saved allocation details/);
}
console.log('Saved batch grouping and rendered contents: ASIN/order hierarchy, cost splits, duplicate references, transferred units, unknown/zero costs, historical MSKUs and empty states passed.');
