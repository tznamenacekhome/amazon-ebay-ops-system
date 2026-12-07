"use client";

import { useEffect, useState } from "react";
import { sourcingResources } from "./sourcingResourceCache";
import { closestExcludedRunFilter } from "./closestExcludedRunFilter";

type CatalogOption = { coverageCycleId: string; cycleNumber: number | null; startedAt: string | null };
type FlipmineOption = { tabId: string; tabName: string; status: string; startedAt: string | null };
type Options = { coverageCycles: CatalogOption[]; flipmineBatches: FlipmineOption[] };
const empty: Options = { coverageCycles: [], flipmineBatches: [] };

/** Counts load with two bounded requests at a time; the selected table loads independently. */
export function useClosestExcludedRuns() {
  const [options, setOptions] = useState<Options>(empty);
  const [counts, setCounts] = useState<Record<string, number | null>>({});
  const [loaded, setLoaded] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [revision, setRevision] = useState(0);
  useEffect(() => {
    const unsubscribe = sourcingResources.subscribe(() => setRevision(value => value + 1));
    const timer = setInterval(() => setRevision(value => value + 1), 60_000);
    return () => { unsubscribe(); clearInterval(timer); };
  }, []);
  useEffect(() => {
    let cancelled = false;
    async function load() {
      setError(null);
      const cutoff = Date.now() - 7 * 86400_000;
      setOptions(current => ({ coverageCycles: current.coverageCycles.filter(row => row.startedAt && Date.parse(row.startedAt) >= cutoff), flipmineBatches: current.flipmineBatches.filter(row => row.startedAt && Date.parse(row.startedAt) >= cutoff) }));
      try {
        const response = await sourcingResources.get(`/api/sourcing/opportunities?format=run-options&window=${Math.floor(Date.now() / 60_000)}`);
        const payload = await response.json();
        if (!response.ok) throw new Error(payload.error ?? "Could not load recent sourcing runs.");
        if (cancelled) return;
        const since = Date.now() - 7 * 86400_000;
        const recent = (row: { startedAt: string | null }) => row.startedAt !== null && Date.parse(row.startedAt) >= since;
        const next: Options = { coverageCycles: (payload.coverageCycles ?? []).filter(recent), flipmineBatches: (payload.flipmineBatches ?? []).filter(recent) };
        setOptions(next); setLoaded(true); setCounts({});
        const values = [...next.coverageCycles.map(row => row.coverageCycleId), ...next.flipmineBatches.map(row => `flipmine:${row.tabId}`)];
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
              if (!cancelled) { setCounts(current => ({ ...current, [value]: null })); setError("Some opportunity counts are unavailable. Reload this page to retry."); }
            }
          }
        }
        await Promise.all([worker(), worker()]);
      } catch (error) {
        if (!cancelled) setError(error instanceof Error ? error.message : "Could not load recent sourcing runs.");
      }
    }
    void load();
    return () => { cancelled = true; };
  }, [revision]);
  return { ...options, counts, loaded, error };
}
