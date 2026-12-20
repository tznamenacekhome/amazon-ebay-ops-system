import { NextResponse } from "next/server";
import { fetchAmazonItemContextByAsin } from "../../_amazonItemContext";
import { normalizeContextAsins } from "../../../../lib/amazonItemContext";

export const dynamic = "force-dynamic";
const headers = { "Cache-Control": "no-store" };

export async function GET(request: Request) {
  const requested = (new URL(request.url).searchParams.get("asins") ?? "").split(",");
  if (!requested.length || requested.length > 50 || requested.some(asin => !/^[A-Z0-9]{10}$/.test(asin.trim().toUpperCase()))) {
    return NextResponse.json({ error: "Provide 1–50 valid ASINs." }, { status: 400, headers });
  }
  try {
    const contexts = await fetchAmazonItemContextByAsin(normalizeContextAsins(requested));
    return NextResponse.json({ contexts: Object.fromEntries(contexts) }, { headers });
  } catch (error) {
    console.error("Receiving Amazon reference data:", error);
    return NextResponse.json({ error: "Amazon reference data is temporarily unavailable." }, { status: 503, headers });
  }
}
