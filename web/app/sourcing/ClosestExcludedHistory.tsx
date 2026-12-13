export function ClosestExcludedHistory({ includePreviouslySeen, onChange, funnel }: {
  includePreviouslySeen: boolean; onChange: (value: boolean) => void;
  funnel: Record<string, number> | null;
}) {
  return <div className="mb-2 text-xs text-slate-600">
    <label className="inline-flex cursor-pointer items-center gap-2">
      <input type="checkbox" checked={includePreviouslySeen} onChange={event => onChange(event.target.checked)} />
      Include previously seen, unreviewed listings
    </label>
    <div className="mt-1">Run picker counts show new exclusions. Existing review/presentation rules still apply. Profitability-only failures and unresolved evidence work remain outside this queue.</div>
    {funnel ? <div className="mt-1">Fetched {funnel.fetched ?? 0} rows · after workflow filters {funnel.afterWorkflow ?? 0} · near misses {funnel.nearMisses ?? 0} · after prior-cycle filter {funnel.afterPriorCycle ?? 0} · after review/presentation history {funnel.afterHistory ?? 0}</div> : null}
  </div>;
}
