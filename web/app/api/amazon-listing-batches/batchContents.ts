// Read-only projection of the saved export. Current purchase/Prep Queue rows
// must not replace historical allocations after stock is split or listed.
type SavedAllocation = {
  id: string; source_key: string; purchase_id?: string | null;
  quantity: number; listed_quantity: number; transferred_quantity?: number | null;
  snapshot: Record<string, unknown> | null;
};
type Totals = { quantity: number; listed_quantity: number; transferred_quantity: number; total_cost: number | null };
export type BatchContentLine = Omit<Totals, "total_cost"> & {
  id: string; title: string | null; condition: string | null; seller_sku: string | null;
  unit_cost: number | null; received_date: string | null;
};
export type BatchContentOrder = Totals & {
  key: string; purchase_id: string | null; reference: string | null;
  supplier: string | null; order_date: string | null; lines: BatchContentLine[];
};
export type BatchContentGroup = Totals & {
  key: string; asin: string | null; title: string; orders: BatchContentOrder[];
};
export type BatchContents = {
  batch_id: string; status: string; basis: "saved_export" | "draft_selection"; groups: BatchContentGroup[];
};
const text = (value: unknown): string | null => typeof value === "string" && value.trim() ? value.trim() : null;
function money(value: unknown): number | null {
  if (!["number", "string"].includes(typeof value) || !String(value).trim() || !Number.isFinite(Number(value)) || Number(value) < 0) return null;
  return Number(value);
}
function totals(lines: BatchContentLine[]): Totals {
  return {
    quantity: lines.reduce((n, line) => n + line.quantity, 0),
    listed_quantity: lines.reduce((n, line) => n + line.listed_quantity, 0),
    transferred_quantity: lines.reduce((n, line) => n + line.transferred_quantity, 0),
    total_cost: lines.some(line => line.unit_cost == null) ? null
      : lines.reduce((cents, line) => cents + Math.round(line.quantity * line.unit_cost! * 100), 0) / 100,
  };
}

export function batchContents(batch: { id: string; status: string; allocations: SavedAllocation[] }): BatchContents {
  const groups = new Map<string, { asin: string | null; title: string | null; fallbackTitle: string | null; orders: Map<string, BatchContentOrder> }>();
  for (const allocation of batch.allocations) {
    const snapshot = allocation.snapshot || {};
    const rawAsin = text(snapshot.asin)?.toUpperCase();
    const asin = rawAsin && /^[A-Z0-9]{10}$/.test(rawAsin) ? rawAsin : null;
    // Unknown ASINs remain separate instead of conflating unrelated products.
    const key = asin || `unresolved:${allocation.id}`;
    const group = groups.get(key) || { asin, title: null, fallbackTitle: null, orders: new Map<string, BatchContentOrder>() };
    group.title ||= text(snapshot.amazon_title);
    group.fallbackTitle ||= text(snapshot.title);
    const purchaseId = text(allocation.purchase_id) || text(snapshot.purchase_id);
    const reference = text(snapshot.supplier_order_id);
    const orderKey = purchaseId || `${text(snapshot.source_type) || "unknown"}:${reference || allocation.source_key || allocation.id}`;
    const order = group.orders.get(orderKey) || {
      key: orderKey, purchase_id: purchaseId, reference, supplier: text(snapshot.supplier),
      order_date: text(snapshot.order_date), lines: [], quantity: 0, listed_quantity: 0, transferred_quantity: 0, total_cost: null,
    };
    const transferred = allocation.transferred_quantity || 0;
    order.lines.push({ id: allocation.id, title: text(snapshot.title), condition: text(snapshot.condition),
      seller_sku: text(snapshot.seller_sku), received_date: text(snapshot.received_date), unit_cost: money(snapshot.unit_cost),
      quantity: allocation.quantity - transferred, listed_quantity: allocation.listed_quantity, transferred_quantity: transferred });
    group.orders.set(orderKey, order);
    groups.set(key, group);
  }
  return { batch_id: batch.id, status: batch.status, basis: batch.status === "draft" ? "draft_selection" : "saved_export", groups: [...groups].sort(([a], [b]) => a.localeCompare(b)).map(([key, group]) => {
    const orders = [...group.orders.values()].sort((a, b) => (a.order_date || "").localeCompare(b.order_date || "")
      || (a.reference || a.key).localeCompare(b.reference || b.key)).map(order => ({ ...order, ...totals(order.lines) }));
    return { key, asin: group.asin, title: group.title || group.fallbackTitle || "Title unavailable", orders,
      ...totals(orders.flatMap(order => order.lines)) };
  }) };
}

export function draftAllocations(selection: Record<string, string>, items: Record<string, unknown>[]): SavedAllocation[] {
  const byId = new Map(items.map(item => [item.item_id, item]));
  return Object.entries(selection).map(([id, quantity]) => {
    const item = byId.get(id);
    const parent = item?.purchases;
    const order = (Array.isArray(parent) ? parent[0] : parent) as Record<string, unknown> | undefined;
    return { id, source_key: id, purchase_id: text(item?.purchase_id), quantity: Number(quantity), listed_quantity: 0,
      snapshot: { asin: item?.asin, amazon_title: item?.amazon_title, title: item?.title, condition: item?.condition,
        unit_cost: item?.unit_cost, received_date: item?.received_date, purchase_id: item?.purchase_id,
        supplier_order_id: order?.supplier_order_id, supplier: order?.supplier, order_date: order?.order_date } };
  });
}
