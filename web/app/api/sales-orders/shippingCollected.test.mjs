import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import ts from 'typescript';
const source = readFileSync(new URL('./route.ts', import.meta.url), 'utf8') + '\nexport { withShippingCollected };';
let failure = false;
const db = { from(table) {
  assert.equal(table, 'amazon_sales_order_items');
  return { select(columns) {
    assert.equal(columns, 'amazon_order_id,amazon_order_item_id,shipping_price_amount,ship_promotion_discount_amount');
    return { in(key, ids) {
      assert.equal(key, 'amazon_order_id');
      assert.deepEqual(ids, ['A', 'B']);
      return failure ? { error: { message: 'offline' } } : { data: [
        { amazon_order_id: 'A', amazon_order_item_id: 'one', shipping_price_amount: 4.99, ship_promotion_discount_amount: 1 },
        { amazon_order_id: 'A', amazon_order_item_id: 'two', shipping_price_amount: 0 },
        { amazon_order_id: 'B', amazon_order_item_id: 'one', shipping_price_amount: null },
      ] };
    } };
  } };
} };
const api = {};
new Function('require', 'exports', ts.transpileModule(source, { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 } }).outputText)(name => {
  if (name === 'next/server') return {};
  if (name === '../_server') return { createServerSupabaseClient: () => db };
  throw Error(name);
}, api);
const rows = [
  { amazon_order_id: 'A', amazon_order_item_id: 'one', net_profit: 12.34 },
  { amazon_order_id: 'A', amazon_order_item_id: 'two', net_profit: 8 },
  { amazon_order_id: 'B', amazon_order_item_id: 'one' },
  { amazon_order_id: 'B', amazon_order_item_id: 'missing' },
];
const result = await api.withShippingCollected(rows);
assert.deepEqual(result.map(r => r.shipping_collected), [3.99, 0, null, null]);
assert.deepEqual(result.map(({shipping_collected, ...r}) => r), rows);
failure = true;
await assert.rejects(api.withShippingCollected(rows), /Could not load customer shipping charges/);
assert.deepEqual(await api.withShippingCollected([]), []);
console.log('Customer shipping uses exact order/item amounts; zero, unknown, multiple lines and unchanged profit verified.');
