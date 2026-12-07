import { createHash } from "node:crypto";
import { SourcingCacheEntries } from "../../../lib/sourcingCacheEntries";
import { supabase } from "./_supabase";

export async function sourcingCacheVersion() {
  const { data, error } = await supabase.rpc("sourcing_cache_version");
  if (error) throw new Error(`Sourcing freshness: ${error.message}`);
  if (!data || typeof data.revision !== "number") throw new Error("Sourcing cache version is unavailable.");
  return {
    version: createHash("sha256").update(JSON.stringify([process.env.MBOP_BUILD_SHA ?? "local", new Date().toISOString().slice(0,10), data.revision])).digest("hex"),
    running: data.running === true,
  };
}

// Process-local accelerator only: every request verifies the database revision.
// Restarts/multiple ECS tasks affect hit rate, never cache correctness.
const views = new SourcingCacheEntries<object>(24, 32 * 1024 * 1024);
const picker = new SourcingCacheEntries<object>(256, 1024 * 1024);
const pending = new Map<string, Promise<unknown>>();
let generation = "";
export async function cachedSourcingList(key: string, fresh: boolean, build: () => Promise<unknown>, group: "view" | "picker" = "view") {
  const before = await sourcingCacheVersion();
  if (generation !== before.version) { views.clear(); picker.clear(); generation = before.version; }
  const cacheKey = `${before.version}:${key}`;
  const entries = group === "picker" ? picker : views;
  const hit = !fresh ? entries.get(cacheKey) : null;
  if (hit) return { body: hit, hit: true };
  if (!fresh && pending.has(cacheKey)) return { body: await pending.get(cacheKey), hit: true };
  const task = (async () => {
    const value = await build();
    const after = await sourcingCacheVersion();
    const stable = before.version === after.version;
    const body = { ...(value as object), cacheVersion: stable ? before.version : null };
    if (stable && generation === before.version) {
      entries.set(cacheKey, body, Buffer.byteLength(JSON.stringify(body)));
    }
    return body;
  })();
  pending.set(cacheKey, task);
  try { return { body: await task, hit: false }; }
  finally { if (pending.get(cacheKey) === task) pending.delete(cacheKey); }
}
