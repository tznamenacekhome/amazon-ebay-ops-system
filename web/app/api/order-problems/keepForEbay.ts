// Presentation eligibility only. The transaction rechecks all conditions under lock.
export function keepForEbayBlockedReason(problem: Record<string, unknown>, currentStatus: string | null) {
  if (problem.resolved_reason === "kept_for_ebay_resale" && problem.is_open === false) {
    return "Kept for eBay resale.";
  }
  if (problem.is_open !== true || problem.workflow_state !== "return_needed"
    || !["return_needed", "not_as_listed", "buyer_choice"].includes(String(problem.problem_type))
    || !["receiving_return_pending", "manual", "derived_order_problem"].includes(String(problem.problem_source))
    || currentStatus !== "return_pending") {
    return "Available for open local Return Needed items.";
  }
  const historyFields = [
    "ebay_return_id", "ebay_inquiry_id", "ebay_case_id", "ebay_return_opened_at",
    "partial_refund_offered_at", "partial_refund_accepted_at", "partial_refund_amount",
    "actual_refund_amount", "refund_due_at", "refund_received_at",
    "label_available_at", "return_label_printed_at", "return_tracking_number",
    "return_shipped_at", "seller_received_return_at", "replacement_promised_at",
    "replacement_shipped_at", "replacement_received_at", "replacement_tracking_number",
    "escalated_at", "closed_at",
  ];
  if (historyFields.some((field) => problem[field] != null && String(problem[field]).trim() !== "")) {
    return "Resolve the existing eBay return, case, replacement or refund before choosing eBay resale.";
  }
  return null;
}
