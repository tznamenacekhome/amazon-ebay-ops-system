import { useState } from "react";
import type { PurchaseRow } from "./types";

type Props = {
  row: PurchaseRow;
  notes: string;
  onAction?: (action: string, payload?: { notes?: string }) => void | Promise<void>;
};

export function KeepForEbayAction({ row, notes, onAction }: Props) {
  const [saving, setSaving] = useState(false);
  if (!onAction) return null;

  async function keepForEbay() {
    if (saving || !row.problem_can_keep_for_ebay) return;
    setSaving(true);
    try {
      await onAction?.("keep_for_ebay", { notes });
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="mt-3 border-t border-amber-200 pt-3">
      <button
        type="button"
        disabled={saving || !row.problem_can_keep_for_ebay}
        onClick={keepForEbay}
        className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm font-semibold text-slate-900 disabled:cursor-not-allowed disabled:opacity-50"
      >
        {saving ? "Saving eBay resale decision…" : "List on eBay instead of return"}
      </button>
      <p className="mt-1 text-xs text-slate-600">
        {row.problem_can_keep_for_ebay
          ? "Closes this problem and sends this item to Receiving with eBay selected. Complete receiving before listing."
          : row.problem_keep_for_ebay_blocked_reason || "Reload Order Problems to check availability."}
      </p>
    </div>
  );
}
