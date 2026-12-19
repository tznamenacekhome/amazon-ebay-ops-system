"use client";

import { Fragment, useEffect, useState } from "react";
import { ChevronDown, ChevronRight } from "lucide-react";
import { BatchContentsPanel } from "./BatchContents";
import type { ListingBatch } from "./ListingBatches";

export function ListedBatches({ refreshKey }: { refreshKey: number }) {
  const [rows, setRows] = useState<ListingBatch[]>([]);
  const [loading, setLoading] = useState(true);
  const [expanded, setExpanded] = useState<Set<string>>(() => new Set());
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    async function load() {
      setLoading(true);
      setError(null);
      try {
        const response = await fetch("/api/amazon-listing-batches", { cache: "no-store", signal: controller.signal });
        const payload = await response.json();
        if (!response.ok) throw new Error(payload.error || "Failed to load listing batches.");
        if (!controller.signal.aborted) setRows(payload.rows);
      } catch (err) {
        if (!controller.signal.aborted) setError(err instanceof Error ? err.message : "Failed to load listing batches.");
      } finally {
        if (!controller.signal.aborted) setLoading(false);
      }
    }
    void load();
    return () => controller.abort();
  }, [refreshKey]);

  function toggle(id: string) {
    setExpanded(current => {
      const next = new Set(current);
      if (next.has(id)) next.delete(id); else next.add(id);
      return next;
    });
  }

  return <section className="mb-4 overflow-x-auto rounded-lg border border-slate-200 bg-white">
    <div className="border-b px-3 py-2">
      <h2 className="font-semibold">FBA and MF listing batches</h2>
      <p className="text-xs text-slate-500">Latest 100 batches. Expand a row to see its saved contents by ASIN and source order.</p>
    </div>
    {error && <p role="alert" className="px-3 py-2 text-sm text-red-700">{error}</p>}
    <table className="w-full text-left text-sm">
      <thead className="bg-slate-50 text-xs uppercase text-slate-500"><tr>
        <th className="w-10 px-2 py-2"><span className="sr-only">Expand batch</span></th>
        <th className="px-3 py-2">Method</th><th className="px-3 py-2">Batch</th><th className="px-3 py-2">Status</th>
        <th className="px-3 py-2 text-right">Selected units</th><th className="px-3 py-2 text-right">Exported units</th><th className="px-3 py-2 text-right">Listed units</th>
        <th className="px-3 py-2 text-right">Moved to recovery</th>
        <th className="px-3 py-2 text-right" title="Total saved cost of active exported MF units, including units awaiting listing">Total Cost</th>
        <th className="px-3 py-2">Exported</th><th className="px-3 py-2">Completed</th>
      </tr></thead>
      <tbody>{loading && !rows.length ? <tr><td colSpan={11} className="px-3 py-6 text-center text-slate-500">Loading listing batches...</td></tr>
        : rows.length === 0 ? <tr><td colSpan={11} className="px-3 py-6 text-center text-slate-500">No listing batches found.</td></tr>
        : rows.map(row => <Fragment key={row.id}><tr className="border-t border-slate-100">
          <td className="px-2 py-2"><button type="button" aria-label={`${expanded.has(row.id) ? "Collapse" : "Expand"} batch ${row.external_reference}`} aria-expanded={expanded.has(row.id)} aria-controls={`batch-contents-${row.id}`} onClick={() => toggle(row.id)} className="rounded p-1 text-slate-600 hover:bg-slate-100 focus-visible:outline-2 focus-visible:outline-slate-600">{expanded.has(row.id) ? <ChevronDown aria-hidden="true" className="h-4 w-4" /> : <ChevronRight aria-hidden="true" className="h-4 w-4" />}</button></td>
          <td className="px-3 py-2 font-medium">{row.fulfillment_method}</td>
          <td className="px-3 py-2">{row.external_reference}</td>
          <td className="px-3 py-2 capitalize">{row.status.replaceAll("_", " ")}</td>
          <td className="px-3 py-2 text-right">{Object.values(row.selection).reduce((sum, quantity) => sum + Number(quantity || 0), 0)}</td>
          <td className="px-3 py-2 text-right">{row.allocations?.reduce((sum, allocation) => sum + allocation.quantity - (allocation.transferred_quantity || 0), 0) || 0}</td>
          <td className="px-3 py-2 text-right">{row.allocations?.reduce((sum, allocation) => sum + allocation.listed_quantity, 0) || 0}</td>
          <td className="px-3 py-2 text-right">{row.allocations?.reduce((n, a) => n + (a.transferred_quantity || 0), 0) || 0}</td>
          <td className="px-3 py-2 text-right">{row.total_cost == null ? "—" : row.total_cost.toLocaleString("en-US", { style: "currency", currency: "USD" })}</td>
          <td className="px-3 py-2">{row.exported_at ? new Date(row.exported_at).toLocaleString() : "—"}</td>
          <td className="px-3 py-2">{row.completed_at ? new Date(row.completed_at).toLocaleString() : "—"}</td>
        </tr>{expanded.has(row.id) && <tr className="border-y border-slate-200 bg-slate-50"><td colSpan={11} className="p-2"><div id={`batch-contents-${row.id}`} role="region" aria-label={`Contents of batch ${row.external_reference}`} className="overflow-hidden rounded border border-slate-200 bg-white"><BatchContentsPanel batchId={row.id} refreshKey={refreshKey} /></div></td></tr>}</Fragment>)}</tbody>
    </table>
  </section>;
}
