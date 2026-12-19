"use client";

import { Fragment, useEffect, useState } from "react";
import type { BatchContents } from "../api/amazon-listing-batches/batchContents";

function dollars(value: number | null) {
  return value == null ? "Unknown" : value.toLocaleString("en-US", { style: "currency", currency: "USD" });
}

export function BatchContentsTable({ contents }: { contents: BatchContents }) {
  if (!contents.groups.length) return <p className="p-3 text-sm text-slate-600">{contents.status === "draft"
    ? "This draft has no saved export contents yet." : "No saved allocation details are available for this batch."}</p>;
  return <div className="max-h-[65vh] overflow-auto">
    <p className="px-3 py-2 text-xs text-slate-500">{contents.basis === "draft_selection"
      ? "Saved draft selection with current source details. Export freezes the batch contents; missing source details remain unavailable."
      : "Saved batch contents. Units and cost exclude quantities moved to recovery; those quantities are shown separately."}</p>
    <table className="w-full text-left text-sm">
      <thead className="bg-slate-100 text-xs text-slate-600"><tr>
        <th className="px-3 py-2">Source order</th><th className="px-3 py-2">Purchase date</th><th className="px-3 py-2">Condition / source item</th><th className="px-3 py-2">Saved MSKU</th>
        <th className="px-3 py-2 text-right">Units</th><th className="px-3 py-2 text-right">Listed</th><th className="px-3 py-2 text-right">Moved to recovery</th>
        <th className="px-3 py-2 text-right">Cost / unit</th><th className="px-3 py-2 text-right">Total cost</th>
      </tr></thead>
      {contents.groups.map(group => <tbody key={group.key}>
        <tr className="border-t border-slate-300 bg-slate-200/70">
          <th colSpan={4} scope="rowgroup" className="px-3 py-2"><div>{group.title}</div>{group.asin
            ? <a href={`https://www.amazon.com/dp/${group.asin}`} target="_blank" rel="noreferrer" className="text-xs font-normal text-blue-700 underline">{group.asin}</a>
            : <span className="text-xs font-normal text-slate-500">ASIN unavailable</span>}</th>
          <td className="px-3 py-2 text-right font-semibold">{group.quantity}</td><td className="px-3 py-2 text-right">{group.listed_quantity}</td><td className="px-3 py-2 text-right">{group.transferred_quantity}</td>
          <td /><td className="px-3 py-2 text-right font-semibold">{dollars(group.total_cost)}</td>
        </tr>
        {group.orders.map(order => <Fragment key={order.key}>{order.lines.map((line, index) => <tr key={line.id} className={`border-slate-200 ${index === 0 ? "border-t" : ""}`}>
          {index === 0 && <>
            <th rowSpan={order.lines.length} scope="rowgroup" className="min-w-40 px-5 py-2 align-top font-medium"><div>{order.reference || "Order reference unavailable"}</div><div className="text-xs font-normal text-slate-500">{order.supplier || "Source unavailable"}</div></th>
            <td rowSpan={order.lines.length} className="whitespace-nowrap px-3 py-2 align-top">{order.order_date || "Unknown"}</td>
          </>}
          <td className="max-w-sm px-3 py-2 align-top"><div className="capitalize">{line.condition || "Unspecified"}</div>{line.title && <div className="text-xs text-slate-500">{line.title}</div>}</td>
          <td className="px-3 py-2 align-top text-xs">{line.seller_sku || "Not recorded"}</td>
          <td className="px-3 py-2 text-right align-top">{line.quantity}</td><td className="px-3 py-2 text-right align-top">{line.listed_quantity}</td><td className="px-3 py-2 text-right align-top">{line.transferred_quantity}</td>
          <td className="whitespace-nowrap px-3 py-2 text-right align-top">{dollars(line.unit_cost)}</td>
          {index === 0 && <td rowSpan={order.lines.length} className="whitespace-nowrap px-3 py-2 text-right align-top">{dollars(order.total_cost)}</td>}
        </tr>)}</Fragment>)}
      </tbody>)}
    </table>
  </div>;
}

export function BatchContentsPanel({ batchId, refreshKey }: { batchId: string; refreshKey: number }) {
  const [contents, setContents] = useState<BatchContents | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [retry, setRetry] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    async function load() {
      setLoading(true); setError("");
      try {
        const response = await fetch(`/api/amazon-listing-batches?id=${encodeURIComponent(batchId)}&contents=1`, { cache: "no-store", signal: controller.signal });
        const result = await response.json();
        if (!response.ok) throw new Error(result.error || "Unable to load batch contents.");
        if (!controller.signal.aborted) setContents(result);
      } catch (error) {
        if (!controller.signal.aborted) setError(error instanceof Error ? error.message : "Unable to load batch contents.");
      } finally { if (!controller.signal.aborted) setLoading(false); }
    }
    void load();
    return () => controller.abort();
  }, [batchId, refreshKey, retry]);
  if (error) return <div className="flex items-center gap-3 p-3 text-sm"><p role="alert" className="text-red-700">{error}</p><button type="button" className="rounded border border-slate-300 bg-white px-3 py-1" onClick={() => setRetry(value => value + 1)}>Retry</button></div>;
  if (loading) return <p role="status" className="p-3 text-sm text-slate-500">Loading batch contents...</p>;
  return contents && <BatchContentsTable contents={contents} />;
}
