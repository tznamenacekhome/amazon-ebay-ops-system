import { ExternalLink, Plus, RotateCcw, Save, X } from "lucide-react";
import { useState } from "react";

import { TrackingLink } from "../components/TrackingLink";
import { SYSTEM_OPTIONS } from "./systemOptions";
import { KeepForEbayAction } from "./KeepForEbayAction";
import type { PurchaseRow } from "./types";
import {
  formatDate,
  formatMoney,
  getDisplayDeliveryDate,
  getEbayTitle,
  getOperationalStatus,
  getShipmentStatus,
  rowKey,
} from "./utils";

type PurchaseDetailDrawerProps = {
  row: PurchaseRow;
  drawerAsin: string;
  drawerAmazonTitle: string;
  drawerSellPrice: string;
  drawerEbayTitle: string;
  drawerUnitCost: string;
  drawerSystem: string;
  drawerOperatorNotes: string;
  savingKey: string | null;
  onAsinChange: (value: string) => void;
  onAmazonTitleChange: (value: string) => void;
  onSellPriceChange: (value: string) => void;
  onEbayTitleChange: (value: string) => void;
  onUnitCostChange: (value: string) => void;
  onSystemChange: (value: string) => void;
  onOperatorNotesChange: (value: string) => void;
  onSaveOperatorNotes: () => void;
  onSavePurchaseUse: (reason: string | null) => void;
  onAddSplitItem: () => void;
  onMarkReturnPending: () => void;
  onProblemAction?: (action: string, payload?: { notes?: string; amount?: number | null; tracking_number?: string | null; problem_type?: string | null }) => void | Promise<void>;
  onSave: () => void;
  onClose: () => void;
};

export function PurchaseDetailDrawer({
  row,
  drawerAsin,
  drawerAmazonTitle,
  drawerSellPrice,
  drawerEbayTitle,
  drawerUnitCost,
  drawerSystem,
  drawerOperatorNotes,
  savingKey,
  onAsinChange,
  onAmazonTitleChange,
  onSellPriceChange,
  onEbayTitleChange,
  onUnitCostChange,
  onSystemChange,
  onOperatorNotesChange,
  onSaveOperatorNotes,
  onSavePurchaseUse,
  onAddSplitItem,
  onMarkReturnPending,
  onProblemAction,
  onSave,
  onClose,
}: PurchaseDetailDrawerProps) {
  const savedPurchaseUse = row.exclude_from_purchase_reporting ? row.exclusion_reason || "other" : "";
  const [purchaseUse, setPurchaseUse] = useState(savedPurchaseUse);
  const [problemNotes, setProblemNotes] = useState("");
  const [problemAmount, setProblemAmount] = useState("");
  const [problemTracking, setProblemTracking] = useState("");
  const operationalStatus = getOperationalStatus(row);
  const sameAsin = drawerAsin.trim().toUpperCase() === (row.asin || "").trim().toUpperCase();
  const displayAmazonTitle = drawerAsin ? drawerAmazonTitle || (sameAsin ? row.amazon_title : null) || "--" : "--";
  const isSaving = savingKey === rowKey(row);
  const isReturnPending = operationalStatus.value === "return_pending";
  const hasProblemEpisode = Boolean(row.problem_case_id);
  const problemSummary = hasProblemEpisode ? orderProblemSummary(row) : "";

  function runProblemAction(action: string) {
    const amount = problemAmount.trim() === "" ? null : Number(problemAmount);
    onProblemAction?.(action, {
      notes: problemNotes,
      amount: Number.isFinite(amount) ? amount : null,
      tracking_number: problemTracking,
    });
    setProblemNotes("");
    setProblemAmount("");
    setProblemTracking("");
  }

  return (
    <div className="fixed inset-0 z-40">
      <button
        className="absolute inset-0 bg-slate-900/30"
        onClick={onClose}
        aria-label="Close details drawer overlay"
      />

      <aside className="absolute right-0 top-0 h-full w-full max-w-md overflow-y-auto bg-white p-5 shadow-2xl">
        <div className="mb-5 flex items-start justify-between gap-4">
          <div>
            <h2 className="text-lg font-semibold">Purchase Details</h2>
            <p className="text-sm text-slate-500">
              ASIN review and item details
            </p>
          </div>

          <button
            onClick={onClose}
            className="rounded-lg border border-slate-300 p-2 hover:bg-slate-50"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="space-y-5">
          <section>
            <div className="text-xs uppercase tracking-wide text-slate-500">
              Amazon Title
            </div>

            <div className="mt-1 font-medium">{displayAmazonTitle}</div>

            {getEbayTitle(row) && (
              <>
                <div className="mt-4 text-xs uppercase tracking-wide text-slate-500">
                  {row.supplier && row.supplier.toLowerCase() !== "ebay" ? "Supplier Title" : "eBay Title"}
                </div>

                <div className="mt-1 text-sm text-slate-700">
                  {getEbayTitle(row)}
                </div>
              </>
            )}
          </section>

          <section className="rounded-xl border border-slate-200 p-4">
            <label className="grid gap-1 text-xs font-medium uppercase tracking-wide text-slate-500">
              Purchase use
              <select
                value={purchaseUse}
                onChange={(event) => setPurchaseUse(event.target.value)}
                disabled={isSaving}
                className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm font-normal normal-case tracking-normal text-slate-900"
              >
                <option value="">Resale</option>
                <option value="Personal purchase">Personal purchase</option>
                <option value="Business supply / non-resale">Supply</option>
                {purchaseUse !== "" && purchaseUse !== "Personal purchase" && purchaseUse !== "Business supply / non-resale" && (
                  <option value={purchaseUse}>Excluded: {row.exclusion_reason || "Other"}</option>
                )}
              </select>
            </label>
            <p className="mt-2 text-xs text-slate-500">
              Personal purchases and supplies are excluded from resale reporting and the Purchases, Receiving, and FBA queues after saving.
            </p>
            <button
              type="button"
              onClick={() => onSavePurchaseUse(purchaseUse || null)}
              disabled={isSaving || purchaseUse === savedPurchaseUse}
              className="mt-2 inline-flex items-center justify-center gap-2 rounded-lg bg-slate-900 px-3 py-2 text-sm font-medium text-white hover:bg-slate-800 disabled:opacity-60"
            >
              <Save className="h-4 w-4" />
              {isSaving ? "Saving" : "Save Purchase Use"}
            </button>
          </section>

          <section className="rounded-xl border border-slate-200 p-4">
            <div className="mb-2 text-xs uppercase tracking-wide text-slate-500">
              Operator Notes
            </div>
            <textarea
              value={drawerOperatorNotes}
              onChange={(event) => onOperatorNotesChange(event.target.value)}
              className="min-h-24 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900"
              placeholder="Add a reminder or context for this item"
            />
            <button
              type="button"
              onClick={onSaveOperatorNotes}
              disabled={isSaving}
              className="mt-2 inline-flex items-center justify-center gap-2 rounded-lg bg-slate-900 px-3 py-2 text-sm font-medium text-white hover:bg-slate-800 disabled:opacity-60"
            >
              <Save className="h-4 w-4" />
              {isSaving ? "Saving" : "Save Note"}
            </button>
          </section>

          {hasProblemEpisode && (
            <section className="rounded-xl border border-amber-200 bg-amber-50/50 p-4">
              <div className="mb-3">
                <div className="text-xs uppercase tracking-wide text-amber-700">
                  Order Problem Episode
                </div>
                <div className="mt-1 text-sm text-slate-700">
                  {episodeLabel(row)} / {workflowStateLabel(row.workflow_state)} / {problemTypeLabel(row.problem_type)}
                </div>
                {problemSummary && (
                  <div className="mt-3 rounded-lg border border-amber-200 bg-white px-3 py-2 text-sm font-medium text-slate-900">
                    {problemSummary}
                  </div>
                )}
                {row.problem_next_action && (
                  <div className="mt-1 text-sm font-medium text-slate-900">
                    {row.problem_next_action}
                  </div>
                )}
                {row.ebay_action_url && (
                  <a
                    href={row.ebay_action_url}
                    target="_blank"
                    rel="noreferrer"
                    className="mt-2 inline-flex items-center gap-1 text-sm font-medium text-blue-700 hover:underline"
                  >
                    <ExternalLink className="h-4 w-4" />
                    Open eBay action
                  </a>
                )}
              </div>

              <div className="mb-3 grid gap-2">
                <label className="grid gap-1 text-xs font-medium uppercase tracking-wide text-amber-700">
                  Episode Type
                  <select
                    value={row.problem_type || ""}
                    onChange={(event) =>
                      onProblemAction?.("update_problem_type", {
                        problem_type: event.target.value,
                      })
                    }
                    className="rounded-lg border border-amber-200 bg-white px-3 py-2 text-sm font-normal normal-case tracking-normal text-slate-900"
                  >
                    {PROBLEM_TYPE_OPTIONS.map((option) => (
                      <option key={option.value} value={option.value}>
                        {option.label}
                      </option>
                    ))}
                  </select>
                </label>

                <div className="grid grid-cols-2 gap-2 text-sm">
                  <Detail label="eBay Status" value={row.ebay_return_status || row.ebay_return_state || ""} />
                  <Detail label="eBay Type" value={titleCase(row.ebay_current_type || "")} />
                  <Detail label="Expected Refund" value={formatMoney(row.expected_refund_amount)} />
                  <Detail label="Refund Received" value={formatMoney(row.actual_refund_amount)} />
                  <Detail label="Partial Refund" value={formatMoney(row.partial_refund_amount)} />
                  <Detail label="Currency" value={row.refund_currency || ""} />
                  <Detail label="Replacement Carrier" value={row.problem_replacement_carrier || ""} />
                  <Detail label="Replacement Status" value={titleCase(row.problem_replacement_carrier_status || "")} />
                  <Detail label="Return Carrier" value={row.problem_return_tracking_carrier || ""} />
                  <Detail label="Return Status" value={titleCase(row.problem_return_tracking_status || "")} />
                </div>

                <div className="grid grid-cols-2 gap-2 text-sm">
                  {problemDateDetails(row).map((detail) => (
                    <Detail key={detail.label} label={detail.label} value={formatDate(detail.value)} />
                  ))}
                </div>

                <div className="grid gap-1 text-xs text-slate-600">
                  <Identifier label="Return ID" value={row.ebay_return_id} />
                  <Identifier label="Inquiry ID" value={row.ebay_inquiry_id} />
                  <Identifier label="eBay Case ID" value={row.ebay_case_id} />
                  {row.return_tracking_number && (
                    <div className="break-all">
                      Return Tracking:{" "}
                      <TrackingLink
                        trackingNumber={row.return_tracking_number}
                        carrier={row.problem_return_tracking_carrier}
                        trackingUrl={row.problem_return_tracking_url}
                      />
                    </div>
                  )}
                </div>
              </div>

              <div className="grid gap-2">
                <textarea
                  value={problemNotes}
                  onChange={(event) => setProblemNotes(event.target.value)}
                  className="min-h-16 rounded-lg border border-amber-200 bg-white px-3 py-2 text-sm"
                  placeholder="Optional workflow note"
                />
                <div className="grid grid-cols-2 gap-2">
                  <CurrencyInput value={problemAmount} onChange={setProblemAmount} />
                  <input
                    value={problemTracking}
                    onChange={(event) => setProblemTracking(event.target.value)}
                    className="rounded-lg border border-amber-200 bg-white px-3 py-2 text-sm"
                    placeholder="Return/replacement tracking"
                  />
                </div>
              </div>

              <KeepForEbayAction row={row} notes={problemNotes} onAction={onProblemAction} />

              <div className="mt-3 grid grid-cols-2 gap-2">
                <WorkflowButton label="Return Needed" onClick={() => runProblemAction("mark_return_needed")} />
                <WorkflowButton label="Return Opened" onClick={() => runProblemAction("mark_return_opened")} />
                <WorkflowButton label="Seller Messaged" onClick={() => runProblemAction("mark_seller_messaged")} />
                <WorkflowButton label="I Responded" onClick={() => runProblemAction("mark_operator_responded")} />
                <WorkflowButton label="Partial Offered" onClick={() => runProblemAction("mark_partial_refund_offered")} />
                <WorkflowButton label="Partial Accepted" onClick={() => runProblemAction("mark_partial_refund_accepted")} />
                <WorkflowButton label="Label Available" onClick={() => runProblemAction("mark_label_available")} />
                <WorkflowButton label="Return Shipped" onClick={() => runProblemAction("mark_return_shipped")} />
                <WorkflowButton label="Seller Received" onClick={() => runProblemAction("mark_seller_received_return")} />
                <WorkflowButton label="Refund Pending" onClick={() => runProblemAction("mark_refund_pending")} />
                <WorkflowButton label="Refund Received" onClick={() => runProblemAction("mark_refund_received")} />
                <WorkflowButton label="Missing Pending" onClick={() => runProblemAction("mark_missing_item_pending")} />
                <WorkflowButton label="Replacement Shipped" onClick={() => runProblemAction("mark_replacement_shipped")} />
                <WorkflowButton label="Missing Received" onClick={() => runProblemAction("mark_missing_item_received")} />
                <WorkflowButton label="Escalation Available" onClick={() => runProblemAction("mark_escalation_available")} />
                <WorkflowButton label="Escalated" onClick={() => runProblemAction("mark_escalated")} />
                <WorkflowButton label="Close No Refund" onClick={() => runProblemAction("close_no_refund")} />
                <WorkflowButton label="Close" onClick={() => runProblemAction("close_resolve")} />
              </div>

              {row.problem_notes && (
                <div className="mt-3 whitespace-pre-wrap rounded-lg bg-white p-3 text-sm text-slate-700">
                  {row.problem_notes}
                </div>
              )}

              <div className="mt-4">
                <div className="text-xs uppercase tracking-wide text-amber-700">
                  Timeline
                </div>
                <div className="mt-2 space-y-2">
                  {(row.problem_events ?? []).length > 0 ? (
                    (row.problem_events ?? []).map((event, index) => (
                      <div
                        key={event.problem_event_id || `${event.event_at}-${index}`}
                        className="rounded-lg bg-white p-3 text-sm"
                      >
                        <div className="flex items-start justify-between gap-3">
                          <div className="font-medium text-slate-800">
                            {event.message || titleCase(event.event_type || "Event")}
                          </div>
                          <div className="shrink-0 text-xs text-slate-500">
                            {formatDateTime(event.event_at || event.created_at)}
                          </div>
                        </div>
                        <div className="mt-1 flex flex-wrap gap-x-3 gap-y-1 text-xs text-slate-500">
                          {event.event_source && <span>{titleCase(event.event_source)}</span>}
                          {event.amount !== null && event.amount !== undefined && (
                            <span>{formatMoney(event.amount)}</span>
                          )}
                          {event.tracking_number && (
                            <TrackingLink
                              trackingNumber={event.tracking_number}
                              carrier={trackingCarrierForRow(row, event.tracking_number)}
                              trackingUrl={trackingUrlForRow(row, event.tracking_number)}
                            />
                          )}
                        </div>
                      </div>
                    ))
                  ) : (
                    <div className="rounded-lg bg-white p-3 text-sm text-slate-500">
                      No timeline events captured yet.
                    </div>
                  )}
                </div>
              </div>
            </section>
          )}

          <section className="rounded-xl border border-slate-200 p-4">
            <div className="grid gap-3">
              <label className="grid gap-1 text-xs font-medium uppercase tracking-wide text-slate-500">
                {row.supplier && row.supplier.toLowerCase() !== "ebay" ? "Supplier Title" : "eBay Title"}
                <textarea
                  value={drawerEbayTitle}
                  onChange={(event) => onEbayTitleChange(event.target.value)}
                  className="min-h-20 rounded-lg border border-slate-300 px-3 py-2 text-sm font-normal normal-case tracking-normal text-slate-900"
                  placeholder="Enter supplier listing title"
                />
              </label>

              <label className="grid gap-1 text-xs font-medium uppercase tracking-wide text-slate-500">
                Purchase Price
                <CurrencyInput
                  value={drawerUnitCost}
                  onChange={onUnitCostChange}
                />
              </label>

              <label className="grid gap-1 text-xs font-medium uppercase tracking-wide text-slate-500">
                System
                <select
                  value={drawerSystem}
                  onChange={(event) => onSystemChange(event.target.value)}
                  className="rounded-lg border border-slate-300 px-3 py-2 text-sm font-normal normal-case tracking-normal text-slate-900"
                >
                  <option value="">Select system</option>
                  {SYSTEM_OPTIONS.map((system) => (
                    <option key={system} value={system}>
                      {system}
                    </option>
                  ))}
                </select>
              </label>

              <label className="grid gap-1 text-xs font-medium uppercase tracking-wide text-slate-500">
                ASIN
                <input
                  value={drawerAsin}
                  onChange={(event) => onAsinChange(event.target.value)}
                  className="rounded-lg border border-slate-300 px-3 py-2 text-sm font-normal normal-case tracking-normal text-slate-900"
                  placeholder="Enter ASIN"
                />
              </label>

              <label className="grid gap-1 text-xs font-medium uppercase tracking-wide text-slate-500">
                Amazon Title
                <input
                  value={drawerAmazonTitle}
                  onChange={(event) => onAmazonTitleChange(event.target.value)}
                  className="rounded-lg border border-slate-300 px-3 py-2 text-sm font-normal normal-case tracking-normal text-slate-900"
                  placeholder="Enter Amazon title"
                />
              </label>

              <label className="grid gap-1 text-xs font-medium uppercase tracking-wide text-slate-500">
                Sell Price
                <CurrencyInput
                  value={drawerSellPrice}
                  onChange={onSellPriceChange}
                />
              </label>

              <div className="flex flex-wrap gap-2">
                <button
                  onClick={onSave}
                  disabled={isSaving}
                  className="inline-flex flex-1 items-center justify-center gap-2 rounded-lg bg-slate-900 px-3 py-2 text-sm font-medium text-white hover:bg-slate-800 disabled:opacity-60"
                >
                  <Save className="h-4 w-4" />
                  {isSaving ? "Saving" : "Save"}
                </button>

                <button
                  onClick={onAddSplitItem}
                  disabled={isSaving}
                  className="inline-flex items-center justify-center gap-2 rounded-lg border border-slate-300 px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-60"
                >
                  <Plus className="h-4 w-4" />
                  Split Item
                </button>

                <button
                  onClick={onMarkReturnPending}
                  disabled={isSaving || isReturnPending}
                  className="inline-flex w-full items-center justify-center gap-2 rounded-lg border border-amber-300 bg-amber-50 px-3 py-2 text-sm font-medium text-amber-800 hover:bg-amber-100 disabled:opacity-60"
                  type="button"
                >
                  <RotateCcw className="h-4 w-4" />
                  {isReturnPending ? "Return Pending" : "Mark Return Pending"}
                </button>
              </div>
            </div>
          </section>

          <section className="grid grid-cols-2 gap-3 text-sm">
            <Detail label="Order Date" value={formatDate(row.order_date)} />
            <Detail label="ETA" value={formatDate(getDisplayDeliveryDate(row))} />
            <Detail label="Order ID" value={row.supplier_order_id || ""} />
            <Detail label="System" value={drawerSystem || row.system || ""} />
            <Detail label="Quantity" value={String(row.quantity ?? "")} />
            <Detail label="Unit Cost" value={formatMoney(row.unit_cost)} />
            <Detail label="Carrier" value={row.carrier || ""} />
            <Detail label="Delivered" value={formatDate(row.delivered_date)} />
            <Detail label="Status" value={operationalStatus.label} />
            <Detail label="Carrier Status" value={getShipmentStatus(row)} />
            <Detail label="eBay Status" value={row.order_status || ""} />
          </section>

          <section>
            <div className="text-xs uppercase tracking-wide text-slate-500">
              Tracking
            </div>

            <div className="mt-1 break-all rounded-lg bg-slate-50 p-3 text-sm">
              <TrackingLink
                trackingNumber={row.tracking_number}
                carrier={row.carrier}
                trackingUrl={row.tracking_url}
                emptyLabel="No tracking number"
              />
            </div>
          </section>
        </div>
      </aside>
    </div>
  );
}

const PROBLEM_TYPE_OPTIONS = [
  { value: "not_as_listed", label: "Wrong Item / Not as Listed" },
  { value: "buyer_choice", label: "Changed Plan / Return Anyway" },
  { value: "missing_items", label: "Missing Item / Incomplete Order" },
  { value: "cancelled_refund_followup", label: "Cancelled / Refund Follow-Up" },
  { value: "return_needed", label: "Return Needed" },
  { value: "late_delivery_candidate", label: "Late Delivery Candidate" },
  { value: "carrier_exception_candidate", label: "Carrier Exception Candidate" },
  { value: "stale_tracking_candidate", label: "Stale Tracking Candidate" },
] as const;

function WorkflowButton({
  label,
  onClick,
}: {
  label: string;
  onClick: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      className="rounded-lg border border-amber-300 bg-white px-2 py-2 text-xs font-medium text-slate-700 hover:bg-amber-100"
    >
      {label}
    </button>
  );
}

function CurrencyInput({
  value,
  onChange,
}: {
  value: string;
  onChange: (value: string) => void;
}) {
  return (
    <div className="relative">
      <span className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-sm font-normal normal-case tracking-normal text-slate-500">
        $
      </span>
      <input
        value={value}
        onChange={(event) => onChange(event.target.value)}
        className="w-full rounded-lg border border-slate-300 py-2 pl-7 pr-3 text-sm font-normal normal-case tracking-normal text-slate-900"
        inputMode="decimal"
        placeholder="0.00"
      />
    </div>
  );
}

function Detail({
  label,
  value,
}: {
  label: string;
  value: string;
}) {
  return (
    <div className="rounded-lg bg-slate-50 p-3">
      <div className="text-xs uppercase tracking-wide text-slate-500">
        {label}
      </div>

      <div className="mt-1 font-medium text-slate-800">{value || "--"}</div>
    </div>
  );
}

function Identifier({ label, value, href }: { label: string; value?: string | null; href?: string | null }) {
  if (!value) return null;
  return (
    <div className="break-all">
      <span className="font-medium text-slate-700">{label}: </span>
      {href ? (
        <a href={href} target="_blank" rel="noreferrer" className="text-blue-700 hover:underline">
          {value}
        </a>
      ) : (
        value
      )}
    </div>
  );
}

function trackingUrlForRow(row: PurchaseRow, trackingNumber: string) {
  if (trackingNumber === row.return_tracking_number) return row.problem_return_tracking_url;
  if (trackingNumber === row.replacement_tracking_number) return row.problem_replacement_tracking_url;
  if (trackingNumber === row.tracking_number) return row.tracking_url;
  return null;
}

function trackingCarrierForRow(row: PurchaseRow, trackingNumber: string) {
  if (trackingNumber === row.return_tracking_number) return row.problem_return_tracking_carrier;
  if (trackingNumber === row.replacement_tracking_number) return row.problem_replacement_carrier;
  if (trackingNumber === row.tracking_number) return row.carrier;
  return null;
}

function problemDateDetails(row: PurchaseRow) {
  return [
    { label: "First Detected", value: row.problem_first_detected_at },
    { label: "Last Detected", value: row.problem_last_detected_at },
    { label: "Return Needed", value: row.problem_return_needed_at },
    { label: "Return Opened", value: row.problem_ebay_return_opened_at },
    { label: "Seller Message", value: row.problem_seller_message_last_at },
    { label: "I Responded", value: row.problem_operator_responded_at },
    { label: "Partial Offered", value: row.problem_partial_refund_offered_at },
    { label: "Partial Accepted", value: row.problem_partial_refund_accepted_at },
    { label: "Label Available", value: row.problem_label_available_at },
    { label: "Label Printed", value: row.problem_return_label_printed_at },
    { label: "Return Shipped", value: row.problem_return_shipped_at },
    { label: "Return Delivered", value: row.problem_return_tracking_delivered_at },
    { label: "Seller Received", value: row.problem_seller_received_return_at },
    { label: "Refund Due", value: row.problem_refund_due_at },
    { label: "Refund Received", value: row.problem_refund_received_at },
    { label: "Replacement Promised", value: row.problem_replacement_promised_at },
    { label: "Replacement Shipped", value: row.problem_replacement_shipped_at },
    { label: "Replacement ETA", value: row.problem_replacement_estimated_delivery_date },
    { label: "Replacement Delivered", value: row.problem_replacement_delivered_date },
    { label: "Carrier Sync", value: row.problem_replacement_last_tracking_sync },
    { label: "Missing Received", value: row.problem_replacement_received_at },
    { label: "Escalation Available", value: row.problem_escalation_available_at },
    { label: "Escalated", value: row.problem_escalated_at },
    { label: "Closed", value: row.problem_closed_at },
  ].filter((detail) => detail.value);
}

function formatDateTime(value?: string | null) {
  if (!value) return "";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return formatDate(value);
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  const year = String(date.getFullYear()).slice(2);
  const hours = String(date.getHours()).padStart(2, "0");
  const minutes = String(date.getMinutes()).padStart(2, "0");
  return `${month}/${day}/${year} ${hours}:${minutes}`;
}

function episodeLabel(row: PurchaseRow) {
  const sequence = row.problem_episode_sequence ? `Episode ${row.problem_episode_sequence}` : "Episode";
  const kind = episodeKindLabel(row.problem_episode_kind);
  return kind ? `${sequence} - ${kind}` : sequence;
}

function episodeKindLabel(value?: string | null) {
  const labels: Record<string, string> = {
    delivery_delay: "Delivery Delay",
    carrier_stall: "Carrier Stall",
    carrier_exception: "Carrier Exception",
    item_not_received: "Item Not Received",
    replacement_tracking: "Replacement Tracking",
    damaged_item: "Damaged Item",
    incomplete_item: "Incomplete Item",
    cancelled_refund: "Cancelled Refund",
    return_request: "Return Request",
    refund_followup: "Refund Follow-Up",
  };
  return labels[value || ""] || titleCase(value || "");
}

function workflowStateLabel(value?: string | null) {
  return titleCase(value || "unknown");
}

function problemTypeLabel(value?: string | null) {
  const labels: Record<string, string> = {
    late_delivery_candidate: "Late Delivery Candidate",
    stale_tracking_candidate: "Stale Tracking Candidate",
    carrier_exception_candidate: "Carrier Exception Candidate",
    return_needed: "Return Needed",
    not_as_listed: "Wrong Item / Not as Listed",
    buyer_choice: "Changed Plan / Return Anyway",
    missing_items: "Missing Item / Incomplete Order",
    cancelled_refund_followup: "Cancelled / Refund Follow-Up",
  };
  return labels[value || ""] || titleCase(value || "Unknown");
}

function orderProblemSummary(row: PurchaseRow) {
  const problemType = row.problem_type || "";
  const workflowState = row.workflow_state || "";
  const episodeKind = row.problem_episode_kind || "";
  const source = row.problem_source || "";
  const quantity = Math.max(1, Math.trunc(Number(row.quantity ?? 1)));
  const unitLabel = quantity === 1 ? "unit" : "units";

  if (problemType === "missing_items" || episodeKind === "incomplete_item") {
    return `${quantity} ${unitLabel} missing from received package.`;
  }

  if (problemType === "cancelled_refund_followup" || workflowState === "refund_pending") {
    return "Cancelled or refunded order needs refund confirmation.";
  }

  if (problemType === "stale_tracking_candidate") {
    return "Tracking is stale and needs order or seller follow-up.";
  }

  if (problemType === "late_delivery_candidate") {
    return "Delivery is late and needs order or seller follow-up.";
  }

  if (problemType === "carrier_exception_candidate") {
    return "Carrier tracking shows an exception that needs review.";
  }

  if (source === "receiving_return_pending" || workflowState === "return_needed") {
    return "Receiving marked this item for return or refund follow-up.";
  }

  return row.problem_next_action || problemTypeLabel(problemType);
}

function titleCase(value: string) {
  return value
    .split("_")
    .filter(Boolean)
    .map((part) => `${part.charAt(0).toUpperCase()}${part.slice(1)}`)
    .join(" ");
}
