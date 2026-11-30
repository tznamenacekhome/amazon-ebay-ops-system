export type CoverageItemState = {
  processing_status: string | null;
  discovery_completed_at?: string | null;
  next_retry_at?: string | null;
  sourcing_catalog_listing_work?: Array<{ status: string; next_retry_at: string | null }>;
};

export function coveragePercent(searched: number, total: number, remaining: number) {
  if (!total) return 0;
  return Math.min(remaining > 0 ? 99.99 : 100, Math.round(10000 * searched / total) / 100);
}

export function coverageItemState(item: CoverageItemState, now = Date.now()) {
  const work = (item.sourcing_catalog_listing_work ?? []).filter(w => w.status !== "resolved");
  const unfinished = ["pending", "retryable_failed", "paused", "searching"].includes(item.processing_status ?? "") || work.length > 0;
  const due = (value: string | null | undefined) => !value || Date.parse(value) <= now;
  const review = work.some(w => w.status === "review");
  const deferred = work.some(w => w.status === "pending" && !due(w.next_retry_at));
  const parentReady = ["pending", "retryable_failed"].includes(item.processing_status ?? "") ||
    item.processing_status === "paused" && !!item.next_retry_at && due(item.next_retry_at);
  const runnable = unfinished && parentReady &&
    (!item.discovery_completed_at ? true :
      work.some(w => w.status === "pending" && due(w.next_retry_at)));
  return { unfinished, review, deferred, runnable,
    discoveryComplete: !!item.discovery_completed_at || item.processing_status === "searched" };
}

export function coverageStatusMessage(status: unknown, runnable: number, review: number, deferred: number, remaining: number) {
  if (status === "completed_with_exceptions") return `Discovery pass closed with listing exceptions retained: ${review} ASINs need review, ${deferred} deferred. Later passes remain available.`;
  if (status === "completed") return "Cycle complete; next run starts a fresh pass";
  if (runnable) return `${runnable.toLocaleString()} ASINs runnable; ${review} need listing review; ${deferred} deferred`;
  if (remaining) return `No next runnable item: ${review} ASINs need listing review, ${deferred} deferred; other work may be in progress or awaiting recovery. Completed discovery can roll over with retained exceptions.`;
  return "No runnable work in this pass";
}
