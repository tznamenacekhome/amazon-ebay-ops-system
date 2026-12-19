import { NextResponse } from "next/server";
import { createServerSupabaseClient, requireAdminApiToken } from "../../../_server";
import { matchReceiptItems } from "../../../purchase-intake/receiptPreparation";
import { receiptChargeOrZero, type ReceiptData } from "../../../../purchases/receiptTypes";

export const dynamic = "force-dynamic";
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
type Context = { params: Promise<{ id: string }> };
type RpcError = { code?: string; message: string };
function failure(error: RpcError) {
  const status = error.code === "P0002" ? 404 : ["40001", "55P03", "40P01"].includes(error.code || "") ? 409 : 400;
  const message = ["55P03", "40P01"].includes(error.code || "")
    ? "Another workflow is updating these items. Close and reopen the order after it finishes." : error.message;
  return NextResponse.json({ error: message }, { status });
}

export async function GET(_request: Request, context: Context) {
  const { id } = await context.params;
  if (!UUID.test(id)) return NextResponse.json({ error: "Invalid purchase ID." }, { status: 400 });
  const { data, error } = await createServerSupabaseClient().rpc("mbop_get_non_ebay_order", { p_id: id });
  if (error) return failure(error);
  return NextResponse.json(data, { headers: { "Cache-Control": "private, no-store" } });
}

async function review(request: Request, context: Context, save: boolean) {
  const denied = requireAdminApiToken(request); if (denied) return denied;
  const { id } = await context.params;
  if (!UUID.test(id)) return NextResponse.json({ error: "Invalid purchase ID." }, { status: 400 });
  try {
    const text = await request.text();
    if (text.length > 1500000) return NextResponse.json({ error: "Order is too large." }, { status: 413 });
    const body = JSON.parse(text);
    if (!body?.data || !Array.isArray(body.data.items) || body.data.items.length < 1 || body.data.items.length > 500 ||
        typeof body.version !== "string" || !/^[a-f0-9]{32}$/.test(body.version) ||
        (save && (typeof body.request_id !== "string" || !UUID.test(body.request_id)))) {
      return NextResponse.json({ error: "Reload the order before saving its details." }, { status: 400 });
    }
    const data: ReceiptData = structuredClone(body.data);
    // Saved lines already represent stock allocations. Draft fee detection
    // must not silently remove stock when a product title is corrected.
    for (const field of ["shipping", "tax", "other_charges", "discount"] as const) {
      if (data.cost_basis !== "total_only") data[field] = receiptChargeOrZero(data[field]);
    }
    data.items = data.items.map(item => ({ ...item, asin: String(item.asin || "").trim().toUpperCase(),
      amazon_title: String(item.amazon_title || ""), sell_price: item.sell_price ?? "" }));
    const db = createServerSupabaseClient();
    // Explicitly edited Amazon titles and sell prices take precedence over the
    // same cached Amazon title lookup used by receipt intake.
    let prepared = data;
    let matchWarning: string | undefined;
    try { prepared = await matchReceiptItems(db, data, { discoverMissing: false, refreshTitles: false }); }
    catch { matchWarning = "Amazon title lookup is unavailable. Enter the title manually or retry."; }
    const { data: result, error } = await db.rpc(save ? "mbop_save_non_ebay_order" : "mbop_preview_non_ebay_order", {
      p_id: id, p_data: prepared, p_version: body.version, ...(save ? { p_request: body.request_id, p_submitted_data: data } : {}),
    });
    if (error) return failure(error);
    return NextResponse.json(save ? { result, matchWarning } : { ...result, data: prepared, matchWarning });
  } catch {
    return NextResponse.json({ error: "Unable to read the order edits. Check the fields and try again." }, { status: 400 });
  }
}

export async function POST(request: Request, context: Context) { return review(request, context, false); }
export async function PATCH(request: Request, context: Context) { return review(request, context, true); }
