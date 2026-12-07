"use client";

import { SourcingCacheEntries } from "../../lib/sourcingCacheEntries";
import { sourcingRequest } from "./sourcingRequest";

type Stored = { text: string; status: number };
export class SourcingResourceCache {
  private views = new SourcingCacheEntries<Stored>(24, 16 * 1024 * 1024);
  private picker = new SourcingCacheEntries<Stored>(256, 1024 * 1024);
  private invalidationListeners = new Set<() => void>();
  private pending = new Map<string, Promise<Stored>>();
  private generation = 0;
  private version: string | null = null;
  private checking: Promise<void> | null = null;
  private listeners = new Set<() => void>();
  private freshnessListeners = new Set<() => void>();
  private freshnessError: string | null = null;
  private consecutiveFreshnessFailures = 0;
  constructor(private transport: typeof fetch = (...args) => fetch(...args)) {}
  subscribe = (listener: () => void) => { this.listeners.add(listener); return () => { this.listeners.delete(listener); }; };
  subscribeInvalidation = (listener: () => void) => { this.invalidationListeners.add(listener); return () => { this.invalidationListeners.delete(listener); }; };
  snapshot = () => this.generation;
  subscribeFreshness = (listener: () => void) => { this.freshnessListeners.add(listener); return () => { this.freshnessListeners.delete(listener); }; };
  getFreshnessError = () => this.freshnessError;
  private setFreshnessError(value: string | null) {
    if (this.freshnessError === value) return;
    this.freshnessError = value;
    this.freshnessListeners.forEach(listener => listener());
  }
  invalidate(notify = false) {
    this.generation++; this.version = null; this.views.clear(); this.picker.clear();
    this.invalidationListeners.forEach(listener => listener());
    if (notify) this.listeners.forEach(listener => listener());
  }
  async checkVersion() {
    if (this.checking) return this.checking;
    this.checking = (async () => {
      try {
        const generation = this.generation;
        const response = await sourcingRequest("/api/sourcing/cache-version", { cache: "no-store", signal: AbortSignal.timeout(20_000) }, this.transport);
        const body = await response.json();
        if (!response.ok || typeof body.version !== "string") throw new Error(body.error ?? "Sourcing freshness unavailable.");
        if (generation !== this.generation) return; // An operator changed data during this check.
        const changed = this.version !== null && this.version !== body.version;
        if (changed) this.invalidate(true);
        this.version = body.version;
        this.consecutiveFreshnessFailures = 0;
        this.setFreshnessError(null);
      } catch (error) {
        this.consecutiveFreshnessFailures++;
        // A single background timeout must not alarm the operator or discard a
        // usable cache. Initial loads and repeated failures remain visible.
        if (this.version !== null && this.consecutiveFreshnessFailures === 1) return;
        this.setFreshnessError(`Could not check for sourcing updates. Showing the last loaded data. ${error instanceof Error ? error.message : "Freshness check failed."}`);
        throw error;
      } finally {
        this.checking = null;
      }
    })();
    return this.checking;
  }
  start() {
    // Focus is a freshness probe, not evidence of a change. Network/auth failures
    // retain the last loaded view and show a warning instead of purging all tabs.
    const check = () => { void this.checkVersion().catch(() => {}); };
    check();
    const timer = setInterval(() => { if (typeof document === "undefined" || document.visibilityState === "visible") check(); }, 30_000);
    if (typeof window !== "undefined") window.addEventListener("focus", check);
    return () => { clearInterval(timer); if (typeof window !== "undefined") window.removeEventListener("focus", check); };
  }
  async get(url: string, options: { fresh?: boolean } = {}): Promise<Response> {
    if (this.checking) await this.checking;
    if (this.version === null) await this.checkVersion();
    const parsed = new URL(url, "https://mbop.invalid");
    parsed.searchParams.delete("_"); parsed.searchParams.delete("fresh"); parsed.searchParams.sort();
    const key = parsed.pathname + (parsed.search ? parsed.search : "");
    const isPicker = parsed.pathname === "/api/sourcing/opportunities" && ["run-count", "run-options"].includes(parsed.searchParams.get("format") ?? "");
    const entries = isPicker ? this.picker : this.views;
    const cached = !options.fresh ? entries.get(key) : null;
    if (cached) return new Response(cached.text, { status: cached.status });
    const generation = this.generation;
    const requestKey = `${generation}:${key}${options.fresh ? ":fresh" : ""}`;
    let task = this.pending.get(requestKey);
    if (!task) {
      task = (async () => {
        const response = await sourcingRequest(key + (options.fresh ? `${parsed.search ? "&" : "?"}fresh=1` : ""), { cache: "no-store", signal: AbortSignal.timeout(60_000) }, this.transport);
        const stored = { text: await response.text(), status: response.status };
        if (response.ok && generation === this.generation) {
          const body = JSON.parse(stored.text);
          const stable = !("cacheVersion" in body) || body.cacheVersion === this.version;
          if (stable) entries.set(key, stored, stored.text.length * 2);
        }
        return stored;
      })();
      this.pending.set(requestKey, task);
      void task.finally(() => { if (this.pending.get(requestKey) === task) this.pending.delete(requestKey); }).catch(()=>{});
    }
    const result = await task;
    if (generation !== this.generation) throw new Error("Sourcing data changed while loading. Reloading the current view.");
    return new Response(result.text, { status: result.status });
  }
}
export const sourcingResources = new SourcingResourceCache();
export const fetchSourcing = (url: string, fresh = false) => sourcingResources.get(url, { fresh });
