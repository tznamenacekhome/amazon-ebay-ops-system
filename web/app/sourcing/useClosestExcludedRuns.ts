"use client";

import { useEffect, useState } from "react";
import { sourcingResources } from "./sourcingResourceCache";
import { closestExcludedRunFilter } from "./closestExcludedRunFilter";

type CatalogOption = { coverageCycleId: string; cycleNumber: number | null; startedAt: string | null };
type FlipmineOption = { tabId: string; tabName: string; status: string; startedAt: string | null };
type Options = { coverageCycles: CatalogOption[]; flipmineBatches: FlipmineOption[] };
const empty: Options = { coverageCycles: [], flipmineBatches: [] };

/** Two auxiliary count requests at a time, independent of table and metadata refreshes. */
export function useClosestExcludedRuns() {
  const [options, setOptions] = useState<Options>(empty);
  const [counts, setCounts] = useState<Record<string, number | null>>({});
  const [loaded, setLoaded] = useState(false);
  const [metadataError, setMetadataError] = useState<string | null>(null);
  const [countError, setCountError] = useState<string | null>(null);
  const [revision, setRevision] = useState(0);
  const [minute, setMinute] = useState(() => Math.floor(Date.now() / 60_000));
  useEffect(() => {
    const unsubscribe = sourcingResources.subscribe(() => setRevision(value => value + 1));
    const timer = setInterval(() => setMinute(Math.floor(Date.now() / 60_000)), 60_000);
    return () => { unsubscribe(); clearInterval(timer); };
  }, []);
  useEffect(() => {
    let cancelled = false;
    async function loadMetadata() {
      setMetadataError(null);
      const cutoff = Date.now() - 7 * 86400_000;
      const recent = (row: { startedAt: string | null }) => row.startedAt !== null && Date.parse(row.startedAt) >= cutoff;
      setOptions(current => ({ coverageCycles: current.coverageCycles.filter(recent), flipmineBatches: current.flipmineBatches.filter(recent) }));
      try {
        const response = await sourcingResources.get(`/api/sourcing/opportunities?format=run-options&window=${minute}`);
        const payload = await response.json();
        if (!response.ok) throw new Error(payload.error ?? "Could not load recent sourcing runs.");
        if (cancelled) return;
        setOptions({ coverageCycles: (payload.coverageCycles ?? []).filter(recent), flipmineBatches: (payload.flipmineBatches ?? []).filter(recent) });
        setLoaded(true);
      } catch (error) {
        if (!cancelled) setMetadataError(error instanceof Error ? error.message : "Could not load recent sourcing runs.");
      }
    }
    void loadMetadata();
    return () => { cancelled = true; };
  }, [revision, minute]);

  const optionKeys = JSON.stringify([...options.coverageCycles.map(row => row.coverageCycleId), ...options.flipmineBatches.map(row => `flipmine:${row.tabId}`)]);
  useEffect(() => {
    let cancelled = false;
    const values = JSON.parse(optionKeys) as string[];
    setCountError(null);
    // Retain known counts during refresh. A clock tick with unchanged run IDs
    // must not cancel this queue or starve the older Catalog/Flipmine entries.
    setCounts(current => Object.fromEntries(Object.entries(current).filter(([key]) => values.includes(key))));
    let index = 0;
    async function worker() {
      while (!cancelled && index < values.length) {
        const value = values[index++];
        try {
          const params = new URLSearchParams({ format: "run-count", scope: "closest_excluded", status: "all", type: "all", limit: "50", ...closestExcludedRunFilter(value) });
          const response = await sourcingResources.get(`/api/sourcing/opportunities?${params}`, { background: true });
          const payload = await response.json();
          if (!response.ok || !Number.isFinite(payload.summary?.total)) throw new Error(payload.error ?? "Run count unavailable.");
          if (!cancelled) setCounts(current => ({ ...current, [value]: payload.summary.total }));
        } catch {
          if (!cancelled) { setCounts(current => ({ ...current, [value]: null })); setCountError("Some opportunity counts are unavailable. Reload this page to retry."); }
        }
      }
    }
    void Promise.all([worker(), worker()]);
    return () => { cancelled = true; };
  }, [revision, optionKeys]);
  return { ...options, counts, loaded, error: metadataError ?? countError };
}
