import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import ts from 'typescript';

const id = 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa';
const input = { supplier: 'VIP Outlet', order_id: 'VIP77116', order_date: '2026-12-12', currency: 'USD', cost_basis: 'itemized', shipping: '0', tax: '5.22', discount: '0', other_charges: '0', order_total: '77.22', notes: '', items: [{ title: 'THQ Nordic Wreckfest (PS4)', asin: 'B07D57FB1C', amazon_title: '', sell_price: '49.99', quantity: 4, line_total: 72, condition: 'new', system: 'PS 4', exclude_from_purchase_reporting: false }] };
let persisted = null;
const db = {
  from(table) {
    let update = null;
    const data = () => table === 'purchase_intake_drafts' ? { status: 'review', extracted_data: structuredClone(input) }
      : table === 'amazon_catalog_item_identity_snapshots' ? [{ relevant_attributes_json: { title: 'Wreckfest' } }] : [];
    const q = {
      then(resolve) { return Promise.resolve({ data: data(), error: null }).then(resolve); },
      async single() { return { data: data(), error: null }; },
      async maybeSingle() { if (update) persisted = update.reviewed_data; return { data: { id }, error: null }; },
      update(value) { update = value; return q; },
    };
    for (const method of ['select', 'eq', 'in', 'order', 'limit', 'not', 'gt']) q[method] = () => q;
    q.ilike = () => { throw new Error('Explicit-ASIN saves must not launch fuzzy discovery'); };
    return q;
  },
  async rpc(name, values) {
    persisted = values.p_data;
    return { data: name === 'mbop_save_purchase_intake' ? { purchase_id: 'saved-purchase' } : { order_total: 77.22, items: values.p_data.items }, error: null };
  },
};
const modules = new Map();
function load(file) {
  file = resolve(file);
  if (modules.has(file)) return modules.get(file);
  const exports = {}; modules.set(file, exports);
  const compiled = ts.transpileModule(readFileSync(file, 'utf8'), { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 } }).outputText;
  new Function('require', 'exports', compiled)(name => {
    if (name === 'next/server') return { NextResponse: { json: (body, init) => ({ body, status: init?.status ?? 200 }) } };
    if (name === '../../_server') return { createServerSupabaseClient: () => db, requireAdminApiToken: () => null };
    if (name === '../_shared') return { UUID: /^[0-9a-f-]{36}$/i };
    if (name.startsWith('.')) return load(resolve(dirname(file), name + '.ts'));
    throw new Error(`Unexpected dependency ${name}`);
  }, exports);
  return exports;
}
const route = load(fileURLToPath(new URL('./[id]/route.ts', import.meta.url)));
for (const action of ['preview', 'draft', 'save']) {
  persisted = null;
  const response = await route.POST(new Request(`https://example.test/api/purchase-intake/${id}`, { method: 'POST', body: JSON.stringify({ action, data: structuredClone(input) }) }), { params: Promise.resolve({ id }) });
  assert.equal(response.status, 200, JSON.stringify(response.body));
  assert.equal(persisted.items[0].amazon_title, 'Wreckfest', `${action} hydrates the manual ASIN before persistence/preview`);
  assert.equal(persisted.items[0].asin, 'B07D57FB1C');
  assert.equal(persisted.items[0].sell_price, '49.99');
  assert.equal(persisted.items[0].title, 'THQ Nordic Wreckfest (PS4)');
  assert.equal(persisted.items[0].quantity, 4); assert.equal(persisted.items[0].line_total, 72);
}
console.log('Actual receipt POST: manually added ASIN title reaches preview, saved draft and final purchase RPC; supplier title and manual price/cost inputs are retained.');
