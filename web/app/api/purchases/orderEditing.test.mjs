import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import ts from 'typescript';

const id = 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa';
const original = { purchase_id: id, supplier: 'VIP Outlet', supplier_order_id: 'VIP77116', order_date: '2027-12-12', notes: null, total_order_cost: 77.22, order_status: 'received' };
let row = structuredClone(original), denied = null, concurrent = false, writes = [];
const db = { from(table) {
  assert.equal(table, 'purchases', 'Order corrections cannot rewrite item costs, inventory or receipt snapshots');
  let patch = null;
  const filters = [];
  const q = {
    select() { return q; },
    eq(key, value) { filters.push(r => r[key] === value); return q; },
    is(key, value) { filters.push(r => r[key] === value); return q; },
    not(key, operator, value) { assert.equal(operator, 'ilike'); filters.push(r => r[key]?.toLowerCase() !== value); return q; },
    update(value) { patch = value; return q; },
    async maybeSingle() {
      if (patch && concurrent) row.notes = 'newer operator correction';
      if (!row || !filters.every(filter => filter(row))) return { data: null, error: null };
      if (patch) { writes.push(patch); row = { ...row, ...patch }; }
      return { data: structuredClone(row), error: null };
    },
  }; return q;
} };
const route = {};
const compiled = ts.transpileModule(readFileSync(new URL('./orders/[id]/route.ts', import.meta.url), 'utf8'), { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 } }).outputText;
new Function('require', 'exports', compiled)(name => {
  if (name === 'next/server') return { NextResponse: { json: (body, init) => ({ body, status: init?.status ?? 200 }) } };
  if (name === '../../../_server') return { createServerSupabaseClient: () => db, requireAdminApiToken: () => denied };
  throw new Error(`Unexpected dependency ${name}`);
}, route);
const context = { params: Promise.resolve({ id }) };
const valid = () => ({ order_date: '2026-12-12', notes: '', expected: { order_date: original.order_date, notes: original.notes } });
const patch = (body, ctx = context) => route.PATCH(new Request('https://example.test/api/purchases/orders/' + id, { method: 'PATCH', body: JSON.stringify(body) }), ctx);
assert.equal((await route.GET(new Request('https://example.test'), context)).body.order.order_date, '2027-12-12');
for (const status of ['ordered', 'received', 'listed']) {
  row = { ...original, order_status: status }; writes = [];
  assert.equal((await patch(valid())).status, 200);
  assert.equal(row.order_date, '2026-12-12'); assert.equal(row.order_status, status); assert.equal(row.total_order_cost, 77.22);
  assert.deepEqual(writes, [{ order_date: '2026-12-12', notes: null }]);
}
row = { ...original }; writes = [];
for (const date of ['', '2026-02-30', '12/12/2026', 'bad']) assert.equal((await patch({ ...valid(), order_date: date })).status, 400);
assert.equal((await patch({ ...valid(), unit_cost: 1 })).status, 400); assert.equal(writes.length, 0);
row = { ...original, notes: 'newer edit' }; assert.equal((await patch(valid())).status, 409);
row = { ...original }; concurrent = true; writes = [];
assert.equal((await patch(valid())).status, 409); assert.equal(writes.length, 0); concurrent = false;
for (const supplier of ['eBay', 'EBAY', ' eBay ']) {
  row = { ...original, supplier };
  assert.equal((await patch(valid())).status, 404);
  assert.equal((await route.GET(new Request('https://example.test'), context)).status, 404);
}
denied = { status: 401 }; assert.equal((await patch(valid())).status, 401); denied = null;
assert.equal((await patch(valid(), { params: Promise.resolve({ id: 'invalid' }) })).status, 400);
row = { ...original, order_date: null, notes: 'previous notes' };
assert.equal((await patch({ order_date: '2026-12-12', notes: 'updated notes', expected: { order_date: null, notes: 'previous notes' } })).status, 200);
console.log('Actual order GET/PATCH: processed orders, date-only validation, isolated writes, auth/eBay guards, nullable originals and concurrent edits passed.');
