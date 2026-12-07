"use client";

import { useEffect } from "react";
import { useClosestExcludedRuns } from "./useClosestExcludedRuns";

export function ClosestExcludedRunPicker({ value, onChange }: { value: string; onChange: (value: string) => void }) {
  const { coverageCycles, flipmineBatches, counts, loaded, error } = useClosestExcludedRuns();
  useEffect(() => {
    if (!loaded || value === "latest_catalog") return;
    if (!coverageCycles.some(row => row.coverageCycleId === value) && !flipmineBatches.some(row => `flipmine:${row.tabId}` === value)) onChange("latest_catalog");
  }, [loaded, value, coverageCycles, flipmineBatches, onChange]);
  const selected = value === "latest_catalog" ? coverageCycles[0]?.coverageCycleId ?? "latest_catalog" : value;
  const count = (key: string) => counts[key] === undefined ? "counting…" : counts[key] === null ? "count unavailable" : `${counts[key]} ${counts[key] === 1 ? "opportunity" : "opportunities"}`;
  const date = (value: string | null) => value ? new Date(value).toLocaleString() : "Unknown date";
  return <div>
    <select aria-label="Sourcing run" title="Closest Excluded opportunities before search, reason and inventory filters. Runs from the last 7 days." value={selected} onChange={event => onChange(event.target.value)} className="h-9 rounded-md border border-slate-300 bg-white px-2 text-sm">
      {!coverageCycles.length ? <option value="latest_catalog">{loaded ? "No catalog runs in the last 7 days" : "Loading recent sourcing runs…"}</option> : null}
      <optgroup label="Catalog · last 7 days">{coverageCycles.map(cycle => <option key={cycle.coverageCycleId} value={cycle.coverageCycleId}>Cycle {cycle.cycleNumber ?? cycle.coverageCycleId} · {date(cycle.startedAt)} · {count(cycle.coverageCycleId)}</option>)}</optgroup>
      <optgroup label="Flipmine · last 7 days">{flipmineBatches.map(tab => <option key={tab.tabId} value={`flipmine:${tab.tabId}`}>Flipmine · {tab.tabName} · {date(tab.startedAt)} · {tab.status.replaceAll("_", " ")} · {count(`flipmine:${tab.tabId}`)}</option>)}</optgroup>
    </select>
    {error ? <div role="status" className="mt-1 text-xs text-amber-800">{error}</div> : null}
  </div>;
}
