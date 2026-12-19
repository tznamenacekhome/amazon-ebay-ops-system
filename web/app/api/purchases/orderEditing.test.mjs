import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import ts from 'typescript';

const id = 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa';
const requestId = 'bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb';
const input = { supplier: 'VIP Outlet', order_id: 'VIP77116', order_date: '2026-12-12', currency: 'USD', cost_basis: 'itemized',
  shipping: '', tax: '5.22', discount: '', other_charges: '', order_total: '77.22', notes: 'Correction',
  items: [{ item_id: id, title: 'THQ Nordic Wreckfest (PS4)', supplier_sku: 'SKU', asin: 'b07d57fb1c', amazon_title: '', sell_price: '49.99',
    quantity: 4, line_total: 72, condition: 'new', system: 'PS 4', exclude_from_purchase_reporting: false, workflow_status: 'received' }] };
let denied = null, rpcError = null, calls = [], lookups = [], lookupFailed = false;
const db = {
  from(table) {
    lookups.push(table);
    const q = { then(resolve) { return Promise.resolve({ data: table === 'amazon_catalog_item_identity_snapshots'
      ? [{ relevant_attributes_json: { title: 'Wreckfest' } }] : [], error: lookupFailed ? { message: 'unavailable' } : null }).then(resolve); } };
    for (const name of ['select', 'eq', 'in', 'order', 'limit', 'not', 'gt']) q[name] = () => q;
    q.ilike = () => { throw new Error('Saved orders cannot trigger fuzzy ASIN discovery'); };
    q.update = () => { throw new Error('Order saves must use one atomic RPC'); };
    return q;
  },
  async rpc(name, args) {
    calls.push({ name, args: structuredClone(args) });
    return { error: rpcError, data: name === 'mbop_get_non_ebay_order' ? { version: 'a'.repeat(32), data: input }
      : name === 'mbop_save_non_ebay_order' ? { purchase_id: id, warnings: ['Review historical snapshots'] }
        : { costs: { order_total: 77.22, items: args.p_data.items }, financial_changed: false } };
  },
};
const modules = new Map();
function load(file) {
  file = resolve(file); if (modules.has(file)) return modules.get(file);
  const exports = {}; modules.set(file, exports);
  const compiled = ts.transpileModule(readFileSync(file, 'utf8'), { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 } }).outputText;
  new Function('require', 'exports', compiled)(name => {
    if (name === 'next/server') return { NextResponse: { json: (body, init) => ({ body, status: init?.status ?? 200, headers: init?.headers }) } };
    if (name.endsWith('/_server')) return { createServerSupabaseClient: () => db, requireAdminApiToken: () => denied };
    if (name.startsWith('.')) return load(resolve(dirname(file), name + '.ts'));
    throw new Error(`Unexpected dependency ${name}`);
  }, exports); return exports;
}
const route = load(fileURLToPath(new URL('./orders/[id]/route.ts', import.meta.url)));
const context = { params: Promise.resolve({ id }) };
const body = () => ({ data: structuredClone(input), version: 'a'.repeat(32), request_id: requestId });
const call = (method, data = body(), ctx = context) => route[method](new Request('https://example.test/api/purchases/orders/' + id,
  { method, ...(method === 'GET' ? {} : { body: JSON.stringify(data) }) }), ctx);

assert.equal((await call('GET')).headers['Cache-Control'], 'private, no-store');
for (const method of ['POST', 'PATCH']) {
  calls = []; lookups = [];
  const response = await call(method); assert.equal(response.status, 200, JSON.stringify(response));
  const saved = calls.at(-1); assert.equal(saved.name, method === 'PATCH' ? 'mbop_save_non_ebay_order' : 'mbop_preview_non_ebay_order');
  assert.equal(saved.args.p_data.items[0].amazon_title, 'Wreckfest');
  assert.equal(saved.args.p_data.items[0].asin, 'B07D57FB1C');
  for (const field of ['title', 'supplier_sku', 'quantity', 'line_total', 'system', 'condition', 'sell_price', 'item_id'])
    assert.equal(saved.args.p_data.items[0][field], input.items[0][field]);
  assert.equal(saved.args.p_data.shipping, '0'); assert.equal(saved.args.p_data.other_charges, '0'); assert.equal(saved.args.p_data.discount, '0');
  assert.equal(saved.args.p_data.order_date, input.order_date); assert.equal(saved.args.p_data.order_total, input.order_total);
  assert.ok(lookups.includes('amazon_catalog_item_identity_snapshots'));
  if (method === 'PATCH') {
    assert.equal(saved.args.p_request, requestId); assert.equal(saved.args.p_submitted_data.items[0].amazon_title, '');
    assert.ok(response.body.result.warnings.length);
  }
}
const manual = body(); manual.data.items[0].amazon_title = 'My corrected Amazon title';
calls = []; lookups = []; assert.equal((await call('PATCH', manual)).status, 200);
assert.equal(calls.at(-1).args.p_data.items[0].amazon_title, 'My corrected Amazon title'); assert.equal(lookups.length, 0);
const totalOnly = body(); totalOnly.data.cost_basis = 'total_only'; totalOnly.data.shipping = null;
await call('PATCH', totalOnly); assert.equal(calls.at(-1).args.p_data.shipping, null);
for (const code of ['40001', '55P03', '40P01', 'P0002', 'P0001']) {
  rpcError = { code, message: 'Review current order' };
  assert.equal((await call('PATCH')).status, code === 'P0002' ? 404 : code === 'P0001' ? 400 : 409);
}
rpcError = null;
for (const invalid of [{}, { ...body(), version: '' }, { ...body(), request_id: '' }, { ...body(), data: { ...input, items: [] } },
  { ...body(), data: { ...input, items: Array(501).fill(input.items[0]) } }]) assert.equal((await call('PATCH', invalid)).status, 400);
for (const method of ['GET', 'POST', 'PATCH']) assert.equal((await call(method, body(), { params: Promise.resolve({ id: 'bad' }) })).status, 400);
denied = { status: 401 }; for (const method of ['POST', 'PATCH']) assert.equal((await call(method)).status, 401); denied = null;
const oversized = { ...body(), data: { ...input, notes: 'x'.repeat(1500000) } }; assert.equal((await call('PATCH', oversized)).status, 413);
console.log('Saved order routes: full fields, atomic RPCs, ASIN title hydration/manual edits, stable retry input, charges, conflicts, auth and limits passed.');
