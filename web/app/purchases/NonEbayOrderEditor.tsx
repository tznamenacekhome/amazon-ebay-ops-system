"use client";

import { useEffect, useRef, useState } from "react";
import { mutationHeaders } from "../mutationHeaders";
import { blankReceiptItem, receiptButton, receiptField, type ReceiptCosts, type ReceiptData, type ReceiptItem } from "./receiptTypes";
import { SYSTEM_OPTIONS } from "./systemOptions";

const fields = [["supplier", "Source / supplier", "text"], ["order_id", "Order / invoice reference", "text"],
  ["order_date", "Purchase date", "date"], ["shipping", "Shipping ($)", "number"], ["tax", "Tax ($)", "number"],
  ["other_charges", "Other charges / packing ($)", "number"], ["discount", "Order-wide discount ($)", "number"],
  ["order_total", "Receipt grand total ($)", "number"]] as const;

export function NonEbayOrderEditor({ purchaseId, onSaved, onClose }: {
  purchaseId: string; onSaved: (warnings: string[]) => void; onClose: () => void;
}) {
  const [data, setData] = useState<ReceiptData | null>(null);
  const [version, setVersion] = useState("");
  const [costs, setCosts] = useState<ReceiptCosts | null>(null);
  const [busy, setBusy] = useState(false);
  const [calculating, setCalculating] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const attempt = useRef<{ payload: string; id: string } | null>(null);
  const closed = useRef(false);
  useEffect(() => {
    closed.current = false;
    const controller = new AbortController();
    void fetch(`/api/purchases/orders/${purchaseId}`, { cache: "no-store", signal: controller.signal })
      .then(async response => {
        const result = await response.json();
        if (!response.ok) throw new Error(result.error || "Unable to load the order.");
        if (!controller.signal.aborted) { setData(result.data); setVersion(result.version); }
      }).catch(error => { if (!controller.signal.aborted) setError(error instanceof Error ? error.message : "Unable to load the order."); });
    return () => { closed.current = true; controller.abort(); };
  }, [purchaseId]);

  useEffect(() => {
    if (!data || !version || busy) return;
    const controller = new AbortController();
    const timer = setTimeout(async () => {
      setCalculating(true);
      try {
        const response = await fetch(`/api/purchases/orders/${purchaseId}`, {
          method: "POST", headers: mutationHeaders({ "Content-Type": "application/json" }),
          body: JSON.stringify({ data, version }), signal: controller.signal,
        });
        const result = await response.json();
        if (!response.ok) throw new Error(result.error || "Unable to preview the order.");
        if (controller.signal.aborted) return;
        setCosts(result.costs); setError(""); setNotice(result.matchWarning || "");
        if (result.data && JSON.stringify(result.data) !== JSON.stringify(data)) setData(result.data);
      } catch (error) {
        if (!controller.signal.aborted) { setCosts(null); setError(error instanceof Error ? error.message : "Unable to preview the order."); }
      } finally { if (!controller.signal.aborted) setCalculating(false); }
    }, 450);
    return () => { clearTimeout(timer); controller.abort(); };
  }, [data, version, purchaseId, busy]);

  function edit(field: keyof ReceiptData, value: string) {
    setData(current => current && ({ ...current, [field]: value })); setCosts(null); setError("");
  }
  function editItem(index: number, field: keyof ReceiptItem, value: string | boolean) {
    setData(current => current && ({ ...current, items: current.items.map((item, i) => i === index
      ? { ...item, [field]: value, ...(field === "asin" ? { amazon_title: "", match_note: "" } : {}) } : item) }));
    setCosts(null); setError("");
  }
  async function save() {
    if (!data) return;
    setBusy(true); setError("");
    const payload = JSON.stringify({ data, version });
    if (attempt.current?.payload !== payload) attempt.current = { payload, id: crypto.randomUUID() };
    try {
      const response = await fetch(`/api/purchases/orders/${purchaseId}`, {
        method: "PATCH", headers: mutationHeaders({ "Content-Type": "application/json" }),
        body: JSON.stringify({ data, version, request_id: attempt.current.id }),
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || "Unable to save the order.");
      if (!closed.current) onSaved([...(result.result?.warnings || []), ...(result.matchWarning ? [result.matchWarning] : [])]);
    } catch (error) { if (!closed.current) setError(error instanceof Error ? error.message : "Unable to save the order."); }
    finally { if (!closed.current) setBusy(false); }
  }
  return <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/40 p-4" role="dialog" aria-modal="true" aria-labelledby="non-ebay-order-title" onKeyDown={event => { if (event.key === "Escape") onClose(); }}>
    <section className="flex max-h-[94vh] w-full max-w-[1600px] flex-col rounded border border-slate-300 bg-slate-100 shadow-xl">
      <header className="flex items-center justify-between border-b border-slate-300 px-4 py-3"><h2 id="non-ebay-order-title" className="text-lg font-semibold">Edit non-eBay order</h2><button type="button" className={receiptButton} onClick={onClose}>Close without saving</button></header>
      <div className="overflow-auto p-4">
        {data ? <>
          <p className="mb-3 text-sm text-slate-600">Edit the order and product details below. Blank optional charges mean $0. Existing receiving status is preserved; added units start as Ordered. Items already allocated to receiving, listing or COGS must retain enough quantity for those allocations.</p>
          <label className="mb-3 flex items-center gap-2 text-sm"><input type="checkbox" checked={data.cost_basis === "total_only"} disabled={busy} onChange={event => edit("cost_basis", event.target.checked ? "total_only" : "itemized")} />Only the grand total is known. Allocate it by quantity and leave the charge breakdown unknown.</label>
          <div className="mb-4 grid grid-cols-4 gap-3">{fields.map(([field, label, type]) => <label key={field} className="text-sm font-medium">{label}<input aria-label={label} className={receiptField} type={type} step={type === "number" ? "0.01" : undefined} min={type === "number" ? "0" : undefined} value={data[field] ?? ""} onChange={event => edit(field, event.target.value)} disabled={busy || (data.cost_basis === "total_only" && ["shipping", "tax", "other_charges", "discount"].includes(field))} /></label>)}</div>
          <div className="overflow-auto rounded border border-slate-300 bg-white"><table className="w-full text-left text-sm">
            <thead className="bg-slate-200"><tr>{["Product / supplier SKU", "ASIN / Amazon title", "Platform / condition", "Sell price ($)", "Qty", "Merchandise line ($)", "Resale", "Landed total / unit", ""].map((title, i) => <th className="p-2" key={i}>{title}</th>)}</tr></thead>
            <tbody>{data.items.map((item, i) => <tr key={item.item_id || `new-${i}`} className="border-t border-slate-200">
              <td className="min-w-60 p-2"><input aria-label={`Item ${i + 1} title`} className={receiptField} value={item.title} onChange={event => editItem(i, "title", event.target.value)} disabled={busy} /><input aria-label={`Item ${i + 1} supplier SKU`} placeholder="Supplier SKU" className={`${receiptField} mt-1`} value={item.supplier_sku} onChange={event => editItem(i, "supplier_sku", event.target.value)} disabled={busy} /><div className="mt-1 text-xs text-slate-500">{item.workflow_status || "New item — Ordered"}</div></td>
              <td className="min-w-64 p-2"><input aria-label={`Item ${i + 1} ASIN`} placeholder="ASIN" maxLength={10} className={receiptField} value={item.asin || ""} onChange={event => editItem(i, "asin", event.target.value.toUpperCase())} disabled={busy} /><input aria-label={`Item ${i + 1} Amazon title`} placeholder="Amazon title (filled from ASIN)" className={`${receiptField} mt-1`} value={item.amazon_title || ""} onChange={event => editItem(i, "amazon_title", event.target.value)} disabled={busy} />{item.match_note && <p className="mt-1 text-xs text-slate-600">{item.match_note}</p>}</td>
              <td className="min-w-36 p-2"><select aria-label={`Item ${i + 1} platform`} className={receiptField} value={item.system} onChange={event => editItem(i, "system", event.target.value)} disabled={busy}><option value="">Unspecified</option>{SYSTEM_OPTIONS.map(system => <option key={system}>{system}</option>)}</select><select aria-label={`Item ${i + 1} condition`} className={`${receiptField} mt-1`} value={item.condition} onChange={event => editItem(i, "condition", event.target.value)} disabled={busy}><option value="new">New</option><option value="used">Used</option></select></td>
              {(["sell_price", "quantity", "line_total"] as const).map(field => <td className={field === "quantity" ? "min-w-20 p-2" : "min-w-28 p-2"} key={field}><input aria-label={`Item ${i + 1} ${field === "sell_price" ? "sell price" : field === "line_total" ? "merchandise line total" : "quantity"}`} className={receiptField} type="number" min={field === "quantity" ? "1" : "0"} step={field === "quantity" ? "1" : "0.01"} value={item[field] ?? ""} onChange={event => editItem(i, field, event.target.value)} disabled={busy || (field === "line_total" && data.cost_basis === "total_only")} /></td>)}
              <td className="p-2"><input aria-label={`Item ${i + 1} is resale inventory`} type="checkbox" checked={!item.exclude_from_purchase_reporting} onChange={event => editItem(i, "exclude_from_purchase_reporting", !event.target.checked)} disabled={busy} /></td>
              <td className="min-w-36 p-2">{costs?.items[i]?.landed_total != null ? <><div>${Number(costs.items[i].landed_total).toFixed(2)}</div><div className="text-xs text-slate-500">${Number(costs.items[i].average_unit_cost).toFixed(4)} avg / unit</div></> : <span className="text-slate-500">{calculating ? "Calculating..." : "Awaiting totals"}</span>}</td>
              <td className="p-2"><button type="button" className={receiptButton} disabled={busy || data.items.length === 1} onClick={() => { setData(current => current && ({ ...current, items: current.items.filter((_, index) => index !== i) })); setCosts(null); }}>Remove</button></td>
            </tr>)}</tbody>
          </table></div>
          <button type="button" className={`${receiptButton} my-3`} disabled={busy || data.items.length >= 500} onClick={() => { setData(current => current && ({ ...current, items: [...current.items, blankReceiptItem()] })); setCosts(null); }}>Add item</button>
          <label className="block text-sm font-medium">Order notes<textarea aria-label="Order notes" className={receiptField} rows={2} maxLength={4000} value={data.notes} onChange={event => edit("notes", event.target.value)} disabled={busy} /></label>
          {costs?.order_total != null && <p className="mt-3 text-sm text-slate-600">Backend-verified order total: ${Number(costs.order_total).toFixed(2)}. Separate unit cost allocations preserve exact cents. Published listing and COGS snapshots retain their historical values.</p>}
        </> : !error && <p className="text-sm text-slate-600">Loading order...</p>}
        {error && <p role="alert" className="mt-3 rounded border border-red-200 bg-red-50 p-2 text-sm text-red-800">{error}</p>}
        {notice && <p role="status" className="mt-3 text-sm text-slate-600">{notice}</p>}
      </div>
      <footer className="flex justify-end border-t border-slate-300 p-3"><button type="button" className="rounded bg-slate-900 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50" disabled={busy || !data} onClick={() => void save()}>{busy ? "Saving..." : "Save order"}</button></footer>
    </section>
  </div>;
}
