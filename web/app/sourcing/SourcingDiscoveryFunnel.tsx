function record(value: unknown): Record<string, unknown> {
  return value && typeof value === 'object' && !Array.isArray(value) ? value as Record<string, unknown> : {};
}
const count = (value: unknown) => typeof value === 'number' && Number.isFinite(value) ? value.toLocaleString() : '—';

export function SourcingDiscoveryFunnel({ runSummary }: { runSummary: unknown }) {
  const metrics = record(record(runSummary).ebay_search);
  const reasons = Object.entries(record(metrics.exclusion_reason_counts))
    .filter((entry): entry is [string, number] => typeof entry[1] === 'number' && Number.isFinite(entry[1]))
    .sort((a,b) => b[1] - a[1]);
  return <details className="rounded-md border border-slate-200 bg-white p-3 text-xs text-slate-600">
    <summary className="cursor-pointer font-medium">Latest discovery run: exclusions before candidate scoring</summary>
    <div className="mt-2">Search response rows {count(metrics.search_results_returned_count)} · matching exclusions {count(metrics.summary_filtered_count)} · economic exclusions {count(metrics.summary_profitability_filtered_count)} · sent for details {count(metrics.detail_eligible_count)}</div>
    <div className="mt-1">Response rows may repeat listings. These exclusions happen before the Closest Excluded queue. Browse call totals exclude Trading calls; the eBay capacity ledger tracks each resource separately.</div>
    {reasons.length ? <ul className="mt-2 space-y-1">{reasons.map(([reason,n]) => <li key={reason}>{reason}: {n.toLocaleString()}</li>)}</ul> : <div className="mt-2">Detailed reasons were not recorded for this run. They will appear on new runs after the scheduler update.</div>}
  </details>;
}
