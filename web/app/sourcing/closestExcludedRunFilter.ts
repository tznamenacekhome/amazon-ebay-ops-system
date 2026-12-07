/** Picker values distinguish catalog coverage from persisted Flipmine membership. */
export function closestExcludedRunFilter(value: string): Record<string, string> {
  if (value === "all") return {};
  if (value === "latest_catalog") return { latestCatalog: "1" };
  if (value.startsWith("flipmine:")) return { flipmineTabId: value.slice("flipmine:".length) };
  return { coverageCycleId: value };
}
