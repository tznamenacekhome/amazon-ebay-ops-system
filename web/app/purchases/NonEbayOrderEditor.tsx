"use client";

import { useEffect, useState } from "react";
import { mutationHeaders } from "../mutationHeaders";
import { receiptButton, receiptField } from "./receiptTypes";

type OrderDetails = {
  purchase_id: string; supplier: string; supplier_order_id: string | null;
  order_date: string | null; notes: string | null; total_order_cost: number | null; order_status: string;
};

export function NonEbayOrderEditor({ purchaseId, onSaved, onClose }: {
  purchaseId: string; onSaved: () => void; onClose: () => void;
}) {
  const [order, setOrder] = useState<OrderDetails | null>(null);
  const [date, setDate] = useState("");
  const [notes, setNotes] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  useEffect(() => {
    const controller = new AbortController();
    void fetch(`/api/purchases/orders/${purchaseId}`, { cache: "no-store", signal: controller.signal })
      .then(async response => {
        const result = await response.json();
        if (!response.ok) throw new Error(result.error || "Unable to load the order.");
        if (!controller.signal.aborted) {
          setOrder(result.order); setDate(result.order.order_date || ""); setNotes(result.order.notes || "");
        }
      }).catch(error => { if (!controller.signal.aborted) setError(error instanceof Error ? error.message : "Unable to load the order."); });
    return () => controller.abort();
  }, [purchaseId]);
  async function save() {
    if (!order) return;
    setBusy(true); setError("");
    try {
      const response = await fetch(`/api/purchases/orders/${purchaseId}`, {
        method: "PATCH", headers: mutationHeaders({ "Content-Type": "application/json" }),
        body: JSON.stringify({ order_date: date, notes, expected: { order_date: order.order_date, notes: order.notes } }),
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || "Unable to save the order.");
      onSaved();
    } catch (error) { setError(error instanceof Error ? error.message : "Unable to save the order."); }
    finally { setBusy(false); }
  }
  return <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/40 p-4" role="dialog" aria-modal="true" aria-labelledby="non-ebay-order-title" onKeyDown={event => { if (event.key === "Escape") onClose(); }}>
    <section className="w-full max-w-2xl rounded border border-slate-300 bg-slate-100 shadow-xl">
      <header className="flex items-center justify-between border-b border-slate-300 p-4"><h2 id="non-ebay-order-title" className="text-lg font-semibold">Edit non-eBay order</h2><button type="button" className={receiptButton} onClick={onClose}>Close without saving</button></header>
      <div className="space-y-4 p-4">
        {order ? <>
          <p className="text-sm">{order.supplier} · {order.supplier_order_id || "No order reference"}</p>
          <label className="block text-sm font-medium">Purchase date<input aria-label="Purchase date" className={receiptField} type="date" value={date} onChange={event => setDate(event.target.value)} disabled={busy} /></label>
          <label className="block text-sm font-medium">Order notes<textarea aria-label="Order notes" className={receiptField} rows={4} value={notes} onChange={event => setNotes(event.target.value)} disabled={busy} /></label>
        </> : !error && <p className="text-sm text-slate-600">Loading order...</p>}
        {error && <p role="alert" className="text-sm text-red-800">{error}</p>}
      </div>
      <footer className="flex justify-end border-t border-slate-300 p-4"><button type="button" className="rounded bg-slate-900 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50" disabled={busy || !order} onClick={() => void save()}>{busy ? "Saving..." : "Save order"}</button></footer>
    </section>
  </div>;
}
