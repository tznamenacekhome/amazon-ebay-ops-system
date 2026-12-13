import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import ts from "typescript";

const source = readFileSync(new URL("./page.tsx", import.meta.url), "utf8");
const component = source.slice(source.indexOf("function CoverageCyclePanel()"), source.indexOf("function CompletedCycleCard("));
let cursor = 0;
const slots = [];
let subscribed;
let mounted = false;
const requests = [];
const useState = initial => {
  const i = cursor++;
  if (!(i in slots)) slots[i] = initial;
  return [slots[i], value => { slots[i] = typeof value === "function" ? value(slots[i]) : value; }];
};
const useEffect = callback => { if (!mounted) { mounted = true; callback(); } };
const React = { createElement: (type, props, ...children) => ({ type, props, children }) };
const names = ["React", "useState", "useEffect", "fetchSourcing", "sourcingResources", "EbayApiQuota", "Metric", "RefreshCw", "date", "label", "stopReasonLabel", "CompletedCycleCard", "SourcingDiscoveryFunnel"];
const code = ts.transpileModule(component, { compilerOptions: { jsx: ts.JsxEmit.React, target: ts.ScriptTarget.ES2022 } }).outputText;
const Panel = new Function(...names, code + "\nreturn CoverageCyclePanel;")(
  React, useState, useEffect,
  url => new Promise(resolve => requests.push({ url, resolve })),
  { subscribe: callback => { subscribed = callback; return () => {}; } },
  "EbayApiQuota", "Metric", "RefreshCw", () => "date", value => value, () => "reason", "CompletedCycleCard", "SourcingDiscoveryFunnel",
);
const render = () => { cursor = 0; return Panel(); };
const text = tree => JSON.stringify(tree);
const finish = async (start, number, fail = false) => {
  const payloads = [{ cycle: { cycle_number: number }, statusMessage: `Cycle ${number}` }, { items: [] }, { runs: [] }];
  for (let i = 0; i < 3; i++) requests[start + i].resolve({ ok: !fail, json: async () => fail ? { error: "Network failure" } : payloads[i] });
  await new Promise(resolve => setImmediate(resolve));
};
assert.match(text(render()), /Loading coverage cycle/);
await finish(0, 1);
assert.match(text(render()), /Cycle 1/);
subscribed();
let tree = render();
assert.equal(tree.props["aria-busy"], true);
assert.match(text(tree), /Cycle 1/);
assert.doesNotMatch(text(tree), /Loading coverage cycle/);
await finish(3, 2);
assert.match(text(render()), /Cycle 2/);
subscribed();
await finish(6, 3, true);
tree = render();
assert.match(text(tree), /Cycle 2/);
assert.match(text(tree), /Showing previously loaded data/);
assert.equal(tree.props["aria-busy"], false);
subscribed();
await finish(9, 4);
assert.match(text(render()), /Cycle 4/);
assert.doesNotMatch(text(render()), /Network failure/);
console.log("Coverage Cycle retains content during refresh and errors, then recovers with fresh data");
