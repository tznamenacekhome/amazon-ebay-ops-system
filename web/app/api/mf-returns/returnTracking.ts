import type { createServerSupabaseClient } from "../_server";

export type ReturnPackageTracking = {
  id: string;
  tracking_number: string;
  carrier: string | null;
  carrier_status: string | null;
  carrier_observed_at: string | null;
  carrier_error: string | null;
};

/** Enrich only the account-scoped return page; preserve every linked package. */
export async function withReturnTracking<T extends { id: string }>(
  db: ReturnType<typeof createServerSupabaseClient>, accountId: string, rows: T[],
) {
  if (!rows.length) return rows.map(row => ({ ...row, tracking_packages: [] as ReturnPackageTracking[] }));
  const { data: links, error: linkError } = await db.from("amazon_mf_return_package_items")
    .select("return_id,package_id").in("return_id", rows.map(row => row.id)).limit(1000);
  if (linkError) throw new Error(`Could not load return tracking links: ${linkError.message}`);
  if ((links ?? []).length >= 1000) throw new Error("Return tracking exceeds page capacity; narrow the return filter.");
  const ids = [...new Set((links ?? []).map(link => link.package_id as string))];
  const packages = new Map<string, ReturnPackageTracking>();
  for (let offset = 0; offset < ids.length; offset += 100) {
    const { data, error } = await db.from("amazon_mf_return_packages")
      .select("id,tracking_number,carrier,carrier_status,carrier_observed_at,carrier_error")
      .eq("account_id", accountId).in("id", ids.slice(offset, offset + 100));
    if (error) throw new Error(`Could not load return carrier status: ${error.message}`);
    for (const entry of data ?? []) packages.set(entry.id, entry);
  }
  return rows.map(row => ({ ...row, tracking_packages: [...new Set((links ?? [])
    .filter(link => link.return_id === row.id).map(link => link.package_id as string))]
    .map(id => packages.get(id)).filter((entry): entry is ReturnPackageTracking => Boolean(entry)) }));
}
