import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import ts from 'typescript';
const cache = new Map();
function load(file) {
  if (cache.has(file)) return cache.get(file);
  const exports = {}; cache.set(file, exports);
  const source = readFileSync(file, 'utf8');
  new Function('require', 'exports', ts.transpileModule(source, { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 } }).outputText)(
    (name) => { assert.ok(name.startsWith('.')); return load(resolve(dirname(file), `${name}.ts`)); }, exports);
  return exports;
}
const { prepareReceipt, chooseReceiptAsin, matchReceiptItems } = load(fileURLToPath(new URL('./receiptPreparation.ts', import.meta.url)));
const product = { title: 'Tilly Tacker 3.7 oz', quantity: 50, line_total: 300, supplier_sku: 'H10030', condition: 'new', system: '', exclude_from_purchase_reporting: false, asin: '', sell_price: '' };
const packing = { ...product, title: 'Packing', quantity: 2, line_total: 10, supplier_sku: 'H11450', exclude_from_purchase_reporting: true };
const original = { currency: 'USD', supplier: 'Rainforest Flora Inc', order_date: '2026-11-04', order_id: 'INV/2026/00714', order_total: 333, shipping: 23, tax: 0, discount: 0, items: [product, packing], cost_basis: 'itemized' };
const prepared = prepareReceipt(original, original);
const charges = prepareReceipt({ ...original, shipping: '', tax: null, discount: '  ', other_charges: undefined, order_total: 300, items: [product] }, null);
assert.equal(charges.shipping, '0'); assert.equal(charges.tax, '0'); assert.equal(charges.discount, '0'); assert.equal(charges.other_charges, '0.00');
assert.deepEqual(prepareReceipt(charges, null), charges, 'Defaulting blank charges is idempotent');
const explicit = prepareReceipt({ ...original, shipping: '23.00', tax: '5.22', discount: '2.00', other_charges: '1.50', items: [product] }, null);
assert.equal(explicit.shipping, '23.00'); assert.equal(explicit.tax, '5.22'); assert.equal(explicit.discount, '2.00'); assert.equal(explicit.other_charges, '1.50');
const missingProduct = prepareReceipt({ ...original, order_date: '', order_total: '', items: [{ ...product, quantity: '', line_total: '', sell_price: '' }] }, null);
assert.equal(missingProduct.order_date, ''); assert.equal(missingProduct.order_total, ''); assert.equal(missingProduct.items[0].quantity, ''); assert.equal(missingProduct.items[0].line_total, ''); assert.equal(missingProduct.items[0].sell_price, '');
const totalOnly = prepareReceipt({ ...original, cost_basis: 'total_only', shipping: '', tax: '', discount: '', other_charges: '', items: [product] }, null);
assert.equal(totalOnly.shipping, ''); assert.equal(totalOnly.tax, ''); assert.equal(totalOnly.discount, '');
const invalid = prepareReceipt({ ...original, shipping: 'unknown', tax: '-5', discount: 'bad', other_charges: 'bad', items: [product] }, null);
assert.equal(invalid.shipping, 'unknown'); assert.equal(invalid.tax, '-5'); assert.equal(invalid.discount, 'bad'); assert.equal(invalid.other_charges, 'bad');
assert.equal(prepared.items.length, 1); assert.equal(prepared.items[0].quantity, 50);
assert.equal(prepared.other_charges, '10.00'); assert.equal(prepared.charge_lines[0].amount, '10.00');
assert.deepEqual(prepareReceipt(prepared, original), prepared, 'Preparing/reopening must not duplicate charges');
const removed = prepareReceipt({ ...original, items: [product] }, original);
assert.equal(removed.other_charges, '10.00', 'Known removed packing fee is recovered as a charge');
const unknown = prepareReceipt({ ...original, items: [product] }, { ...original, items: [product, { ...packing, title: 'Second product' }] });
assert.equal(unknown.other_charges, '0.00', 'An arbitrary missing product must not become a fee');
const supply = prepareReceipt({ ...original, items: [product, { ...packing, title: 'Packing tape' }] }, null);
assert.equal(supply.items.length, 2, 'Real non-resale supplies stay separate receipt items');
const multiple = prepareReceipt({ ...original, order_total: 343, items: [product, packing, packing] }, original);
assert.equal(multiple.other_charges, '20.00');
assert.deepEqual(prepareReceipt(multiple, original), multiple);
const removedMultiple = prepareReceipt({ ...original, order_total: 343, items: [product] }, { ...original, items: [product, packing, packing] });
assert.equal(removedMultiple.other_charges, '20.00');
const candidate = { asin: 'B092FLB415', title: 'Tilly Tacker, 3.7 oz', system: null };
assert.equal(chooseReceiptAsin(product, [candidate]), 'B092FLB415');
assert.equal(chooseReceiptAsin(product, [candidate, { ...candidate, asin: 'B000000001' }]), null, 'Ambiguous matches stay unresolved');
assert.equal(chooseReceiptAsin({ ...product, title: 'Minecraft', system: 'Switch' }, [{ asin: 'B000000002', title: 'Minecraft', system: 'PS 4' }]), null, 'Never cross game platforms');
assert.equal(chooseReceiptAsin({ ...product, title: 'Minecraft', system: '' }, [{ asin: 'B000000002', title: 'Minecraft', system: 'Switch' }]), null, 'Unknown platform never auto-matches a platform-specific record');
function fakeDb() {
  return { from(table) {
    const rows = table === 'amazon_skus' ? [{ asin: 'B092FLB415', product_name: 'Tilly Tacker, 3.7 oz', listing_price: 31.99 }]
      : table === 'amazon_mf_offers' ? [{ asin: 'B092FLB415', title: 'Tilly Tacker, 3.7 oz' }] : [];
    const builder = { then(resolve) { return Promise.resolve({ data: rows, error: null }).then(resolve); } };
    for (const method of ['select', 'ilike', 'eq', 'order', 'limit', 'not', 'gt']) builder[method] = () => builder;
    return builder;
  } };
}
const matched = await matchReceiptItems(fakeDb(), prepared);
assert.equal(matched.items[0].asin, 'B092FLB415'); assert.equal(matched.items[0].sell_price, 31.99);
const manual = await matchReceiptItems(fakeDb(), { ...prepared, items: [{ ...product, asin: 'B000000003', sell_price: '24.99' }] });
assert.equal(manual.items[0].asin, 'B000000003'); assert.equal(manual.items[0].sell_price, '24.99');
const catalogDb = fakeDb();
const previousFrom = catalogDb.from;
let calls = 0;
catalogDb.from = table => {
  calls++;
  if (table !== 'amazon_catalog_item_identity_snapshots') return previousFrom(table);
  const q = { then(resolve) { return Promise.resolve({ data: [{ relevant_attributes_json: { title: 'Wreckfest' } }], error: null }).then(resolve); } };
  for (const method of ['select', 'eq', 'limit']) q[method] = () => q;
  return q;
};
const explicitAsin = { ...product, title: 'Supplier Wreckfest PS4', asin: 'b07d57fb1c', amazon_title: '', sell_price: '49.99' };
const titled = await matchReceiptItems(catalogDb, { ...prepared, items: [explicitAsin] }, { discoverMissing: false, refreshTitles: false });
assert.equal(titled.items[0].asin, 'B07D57FB1C'); assert.equal(titled.items[0].amazon_title, 'Wreckfest');
assert.equal(titled.items[0].title, 'Supplier Wreckfest PS4'); assert.equal(titled.items[0].sell_price, '49.99');
const singleCalls = calls; calls = 0;
const many = await matchReceiptItems(catalogDb, { ...prepared, items: Array.from({ length: 40 }, () => ({ ...explicitAsin })) }, { discoverMissing: false });
assert.equal(many.items[39].amazon_title, 'Wreckfest', 'Explicit ASIN title lookup applies beyond the 30-line fuzzy discovery limit');
assert.equal(calls, singleCalls, 'Repeated ASINs share one metadata lookup per request');
const unresolved = await matchReceiptItems(catalogDb, { ...prepared, items: [{ ...product, asin: '' }, { ...product, asin: 'bad' }] }, { discoverMissing: false });
assert.equal(unresolved.items[0].asin, ''); assert.equal(unresolved.items[1].asin, 'bad', 'Preview must not invent or replace an ASIN');
const { editableReceipt } = load(fileURLToPath(new URL('../../purchases/receiptTypes.ts', import.meta.url)));
const reopened = editableReceipt({ extracted_data: { shipping: '', tax: null, discount: '', other_charges: '' } });
assert.equal(reopened.shipping, '0'); assert.equal(reopened.tax, '0'); assert.equal(reopened.discount, '0'); assert.equal(reopened.other_charges, '0'); assert.equal(reopened.order_date, ''); assert.equal(reopened.order_total, '');
assert.equal(editableReceipt({ extracted_data: { cost_basis: 'total_only', shipping: '', tax: '' } }).tax, '');
console.log('Receipt blank-charge defaults, required/invalid fields, total-only unknowns, packing charges, retries, exact ASIN matching, platform guards and manual prices passed.');
