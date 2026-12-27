import { TrackingLink } from "../components/TrackingLink";
import type { ReturnPackageTracking } from "../api/mf-returns/returnTracking";
import { date, type Row } from "./ReturnForms";

export const followUpGuide = [
  { key: "unresolved_claim", label: "Unresolved claim", explanation: "A recorded claim remains open or unresolved. Check its case status and the next follow-up date." },
  { key: "refunded_unreceived", label: "Refunded, not received", explanation: "A posted order-level refund exists, but MBOP has not recorded the return contents as received. Check the return and refund evidence; this flag does not establish reimbursement eligibility." },
  { key: "delivered_unreceived", label: "Delivered, not received", explanation: "A delivery is reported, but the package has no MBOP receipt. Locate and receive it; carrier delivery does not verify contents." },
  { key: "contents_exception", label: "Contents exception", explanation: "Inspection recorded wrong, damaged or missing contents. Review the finding and supporting evidence." },
  { key: "carrier_error", label: "Tracking refresh issue", explanation: "The latest carrier refresh failed. The displayed carrier status is the last saved observation, not a newly confirmed update." },
  { key: "identity_warning", label: "Item identity review", explanation: "The source return has conflicting item or quantity evidence. Review it before inspection or restocking." },
];

export function carrierStatusLabel(status: string | null) {
  if (!status) return "Carrier status unknown";
  if (status === "pre_transit") return "Pre-transit / awaiting carrier scan";
  return status.replaceAll("_", " ").replace(/^./, letter => letter.toUpperCase());
}

export function ReturnTracking({ packages }: { packages: ReturnPackageTracking[] }) {
  if (!packages.length) return <span className="text-slate-500">No return tracking recorded</span>;
  return <div className="space-y-2">{packages.map(p => <div key={p.id}>
    <TrackingLink trackingNumber={p.tracking_number} carrier={p.carrier} />
    <div>{p.carrier || "Carrier unknown"} | {carrierStatusLabel(p.carrier_status)}</div>
    <div className="text-xs text-slate-500">Carrier checked {date(p.carrier_observed_at)}</div>
    {p.carrier_error && <div className="text-xs text-red-700">Tracking refresh issue: {p.carrier_error}</div>}
  </div>)}</div>;
}

export function followUpItems(row: Row) {
  return followUpGuide.filter(item => Boolean(row[item.key]));
}

export function ReturnFollowUp({ row }: { row: Row }) {
  const flags = followUpItems(row);
  const ordinary = row.manual_returnless ? "Returnless refund recorded"
    : row.physical_status === "awaiting_return" ? "Awaiting return"
    : row.physical_status === "received_awaiting_inspection" ? "Inspection pending"
    : row.physical_status === "partially_received" ? "Remaining contents pending" : "No exception flagged";
  return <div>{flags.length ? <ul>{flags.map(item => <li key={item.key} title={item.explanation}>{item.label}</li>)}</ul> : <div>{ordinary}</div>}
    <div className="text-xs">Next follow-up: {row.next_follow_up ? date(row.next_follow_up) : "Not scheduled"}</div>
    <div className="text-xs" title={row.deadline_source ? String(row.deadline_source) : "A deadline is shown only when recorded with a source; no date is inferred."}>Claim deadline: {row.deadline_at ? date(row.deadline_at) : "Not recorded"}</div>
  </div>;
}

export function FollowUpGuide() {
  return <details className="text-sm"><summary className="cursor-pointer font-medium">What the Follow-up column means</summary>
    <p className="my-2">Awaiting return is a normal workflow state. Flags below identify specific follow-up work; they do not file a claim, issue a refund or change inventory. Next follow-up and claim deadlines appear only when recorded.</p>
    <dl>{followUpGuide.map(item => <div className="mb-1" key={item.key}><dt className="font-medium">{item.label}</dt><dd>{item.explanation}</dd></div>)}</dl>
  </details>;
}
