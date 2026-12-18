import { NextResponse } from "next/server";
import { createServerSupabaseClient, requireAdminApiToken } from "../../../_server";

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const COLUMNS = "purchase_id,supplier,supplier_order_id,order_date,notes,total_order_cost,order_status";
type Context = { params: Promise<{ id: string }> };

export async function GET(_request: Request, context: Context) {
  const { id } = await context.params;
  if (!UUID.test(id)) return NextResponse.json({ error: "Invalid purchase ID." }, { status: 400 });
  const { data, error } = await createServerSupabaseClient().from("purchases")
    .select(COLUMNS).eq("purchase_id", id).not("supplier", "ilike", "ebay").maybeSingle();
  if (error) return NextResponse.json({ error: "Unable to load the purchase order." }, { status: 500 });
  if (!data || String(data.supplier).trim().toLowerCase() === "ebay") return NextResponse.json({ error: "Non-eBay purchase order not found." }, { status: 404 });
  return NextResponse.json({ order: data }, { headers: { "Cache-Control": "private, no-store" } });
}

function dateOnly(value: unknown): value is string {
  if (typeof value !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return false;
  const date = new Date(`${value}T00:00:00Z`);
  return Number.isFinite(date.getTime()) && date.toISOString().slice(0, 10) === value;
}

export async function PATCH(request: Request, context: Context) {
  const denied = requireAdminApiToken(request); if (denied) return denied;
  const { id } = await context.params;
  if (!UUID.test(id)) return NextResponse.json({ error: "Invalid purchase ID." }, { status: 400 });
  try {
    const body = await request.json();
    if (!body || Object.keys(body).some(key => !["order_date", "notes", "expected"].includes(key))) {
      return NextResponse.json({ error: "Only purchase date and order notes can be changed here." }, { status: 400 });
    }
    if (!dateOnly(body.order_date)) return NextResponse.json({ error: "Enter a valid purchase date." }, { status: 400 });
    if (typeof body.notes !== "string" || body.notes.length > 10000 || !body.expected ||
        !Object.hasOwn(body.expected, "order_date") || !Object.hasOwn(body.expected, "notes")) {
      return NextResponse.json({ error: "Reload the order before saving its details." }, { status: 400 });
    }
    const db = createServerSupabaseClient();
    const current = await db.from("purchases").select(COLUMNS).eq("purchase_id", id)
      .not("supplier", "ilike", "ebay").maybeSingle();
    if (current.error) throw current.error;
    if (!current.data || String(current.data.supplier).trim().toLowerCase() === "ebay") return NextResponse.json({ error: "Non-eBay purchase order not found." }, { status: 404 });
    if (current.data.order_date !== body.expected.order_date || current.data.notes !== body.expected.notes) {
      return NextResponse.json({ error: "Order details changed. Close and reopen the order before saving." }, { status: 409 });
    }
    let update = db.from("purchases").update({ order_date: body.order_date, notes: body.notes.trim() || null })
      .eq("purchase_id", id).eq("supplier", current.data.supplier);
    // Recheck edited fields after acquiring the row lock; no item cost, stock,
    // receiving status or immutable original receipt snapshot is rewritten.
    for (const field of ["order_date", "notes"] as const) {
      update = current.data[field] == null ? update.is(field, null) : update.eq(field, current.data[field]);
    }
    const { data, error } = await update.select(COLUMNS).maybeSingle();
    if (error) throw error;
    if (!data) return NextResponse.json({ error: "Order details changed. Close and reopen the order before saving." }, { status: 409 });
    return NextResponse.json({ order: data });
  } catch {
    return NextResponse.json({ error: "Unable to save the purchase order. Try again." }, { status: 500 });
  }
}
