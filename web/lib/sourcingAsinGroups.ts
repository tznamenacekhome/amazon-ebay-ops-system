/** Keep every qualified listing; ASIN grouping is presentation, not exclusion. */
export function groupByAsinPriority<T extends { asin: string }>(rows: T[]): T[] {
  const groups = new Map<string, T[]>();
  for (const row of rows) {
    const asin = row.asin.trim().toUpperCase();
    const group = groups.get(asin) ?? [];
    group.push(row);
    groups.set(asin, group);
  }
  return [...groups.values()].flat();
}
