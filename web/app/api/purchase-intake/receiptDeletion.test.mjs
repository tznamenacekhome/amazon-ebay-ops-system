import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import ts from 'typescript';

const id = 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa';
let denied = null;
let draft = null;
let concurrentSave = false;
let databaseError = null;
let calls = 0;
let removed = false;
const db = { from(table) {
  assert.equal(table, 'purchase_intake_drafts', 'Deletion cannot touch purchases, items or storage');
  calls++;
  const filters = [];
  const query = {
    delete() { return query; },
    eq(key, value) { filters.push(row => row[key] === value); return query; },
    is(key, value) { filters.push(row => row[key] === value); return query; },
    in(key, values) { filters.push(row => values.includes(row[key])); return query; },
    select() { return query; },
    async maybeSingle() {
      // Recheck the final row state, as PostgreSQL does after waiting on a save.
      if (concurrentSave && draft) draft = { ...draft, status: 'saved', purchase_id: 'recorded-purchase' };
      if (databaseError) return { data: null, error: databaseError };
      if (!draft || !filters.every(filter => filter(draft))) return { data: null, error: null };
      removed = true;
      return { data: { id: draft.id }, error: null };
    },
  };
  return query;
} };
const route = {};
const compiled = ts.transpileModule(readFileSync(new URL('./[id]/route.ts', import.meta.url), 'utf8'), {
  compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 },
}).outputText;
new Function('require', 'exports', compiled)(name => {
  if (name === 'next/server') return { NextResponse: { json: (body, init) => ({ body, status: init?.status ?? 200 }) } };
  if (name === '../../_server') return { createServerSupabaseClient: () => db, requireAdminApiToken: () => denied };
  if (name === '../_shared') return { UUID: /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i };
  if (name === '../receiptPreparation') return {};
  throw new Error(`Unexpected dependency ${name}`);
}, route);
const remove = (value = id) => route.DELETE(new Request(`https://example.test/api/purchase-intake/${value}`, { method: 'DELETE' }), { params: Promise.resolve({ id: value }) });

denied = { status: 401 };
assert.equal((await remove()).status, 401); assert.equal(calls, 0);
denied = null;
assert.equal((await remove('bad-id')).status, 400); assert.equal(calls, 0);
for (const status of ['uploaded', 'review', 'failed']) {
  draft = { id, status, purchase_id: null }; removed = false;
  assert.deepEqual(await remove(), { status: 200, body: { deleted: true } });
  assert.equal(removed, true, `${status} draft with missing date, ASIN and prices is deletable`);
}
for (const [status, purchase_id] of [['saved', 'purchase'], ['extracting', null], ['review', 'purchase']]) {
  draft = { id, status, purchase_id }; removed = false;
  assert.equal((await remove()).status, 409); assert.equal(removed, false);
}
draft = { id, status: 'review', purchase_id: null }; concurrentSave = true; removed = false;
assert.equal((await remove()).status, 409); assert.equal(removed, false, 'Concurrent saved purchase is protected');
concurrentSave = false;
draft = null; assert.equal((await remove()).status, 409);
databaseError = new Error('database unavailable');
assert.equal((await remove()).status, 500);
console.log('Actual draft DELETE: auth, IDs, incomplete drafts, saved/in-progress protection, concurrent save and database errors passed.');
