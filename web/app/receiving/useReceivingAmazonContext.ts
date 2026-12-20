"use client";

import { useCallback, useEffect, useState } from "react";
import { normalizeContextAsins, type AmazonItemContext } from "../../lib/amazonItemContext";
import { receivingRequest } from "./receivingRequest";

type Result = { key: string; contexts: Record<string, AmazonItemContext>; error: string | null };

export function useReceivingAmazonContext(asins: string[]) {
  const asinsKey = normalizeContextAsins(asins).join(",");
  const [attempt, setAttempt] = useState(0);
  const [result, setResult] = useState<Result | null>(null);
  const requestKey = asinsKey ? `${asinsKey}:${attempt}` : "";
  useEffect(() => {
    if (!asinsKey) return;
    const controller = new AbortController();
    // Wait for a complete ASIN edit and batch only the dialog's visible ASINs.
    const timer = setTimeout(async () => {
      try {
        const requested = asinsKey.split(",");
        const contexts: Record<string, AmazonItemContext> = {};
        for (let start = 0; start < requested.length; start += 50) {
          if (controller.signal.aborted) return;
          const response = await receivingRequest(`/api/receiving/amazon-context?asins=${encodeURIComponent(requested.slice(start, start + 50).join(","))}`, { signal: controller.signal });
          const body = await response.json();
          if (!body || typeof body !== "object") throw new Error("Amazon reference data is temporarily unavailable.");
          if (!response.ok) throw new Error(body.error || "Amazon reference data is temporarily unavailable.");
          if (!body.contexts || typeof body.contexts !== "object" || Array.isArray(body.contexts)) throw new Error("Amazon reference data is temporarily unavailable.");
          Object.assign(contexts, body.contexts);
        }
        if (!controller.signal.aborted) setResult({ key: requestKey, contexts, error: null });
      } catch (error) {
        if (!controller.signal.aborted) setResult({ key: requestKey, contexts: {}, error: error instanceof Error ? error.message : "Amazon reference data is temporarily unavailable." });
      }
    }, 300);
    return () => { clearTimeout(timer); controller.abort(); };
  }, [asinsKey, requestKey]);
  const current = result?.key === requestKey ? result : null;
  const retry = useCallback(() => setAttempt(value => value + 1), []);
  return { contexts: current?.contexts ?? {}, loading: Boolean(requestKey && !current), error: current?.error ?? null, retry };
}
