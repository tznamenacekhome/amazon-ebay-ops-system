import "server-only";
import { createServerSupabaseClient } from "./_server";
import type { AmazonItemContext } from "../../lib/amazonItemContext";

const supabase = createServerSupabaseClient();


type AmazonSkuListingRow = {
  asin: string | null;
  fulfillment_channel: string | null;
  listing_status: string | null;
  item_status: string | null;
  listing_price: number | null;
  landed_price: number | null;
  total_quantity: number | null;
  fulfillable_quantity: number | null;
  inbound_working_quantity: number | null;
  inbound_shipped_quantity: number | null;
  inbound_receiving_quantity: number | null;
  reserved_quantity: number | null;
  unfulfillable_quantity: number | null;
  updated_at: string | null;
};


type MyListingContext = {
  price: number | null;
  quantity: number;
  pipelineQuantity: number;
  purchasedQuantity: number;
  receivedQuantity: number;
  outboundQuantity: number;
  fulfillment: "fba" | "mf" | null;
};


type PurchasePipelineContext = {
  purchasedQuantity: number;
  receivedQuantity: number;
  outboundQuantity: number;
};


type PurchasePipelineRow = {
  item_id: string | null;
  asin: string | null;
  quantity: number | null;
  current_status: string | null;
  marketplace: string | null;
  exclude_from_purchase_reporting?: boolean | null;
};


type FbaShipmentPipelineRow = {
  item_id: string | null;
  quantity: number | null;
  included: boolean | null;
  outbound_remaining_quantity: number | null;
  received_quantity: number | null;
  available_quantity: number | null;
  fba_shipments:
    | {
        shipment_code: string | null;
        workflow_status: string | null;
        amazon_status_normalized: string | null;
      }
    | Array<{
        shipment_code: string | null;
        workflow_status: string | null;
        amazon_status_normalized: string | null;
      }>
    | null;
};


type LastSaleContext = {
  salePrice: number | null;
  soldAt: string | null;
  unitsSold90d: number;
  unitsSold120d: number;
  unitsSold365d: number;
  salesCountSource: "amazon_orders";
};


type AmazonProfitabilitySaleRow = {
  amazon_order_id: string | null;
  asin: string | null;
  quantity: number | null;
  sale_price: number | null;
};


type AmazonOrderDateRow = {
  amazon_order_id: string | null;
  purchase_date: string | null;
  order_status?: string | null;
};


type AmazonSalesOrderItemRow = {
  amazon_order_id: string | null;
  asin: string | null;
  quantity_ordered: number | null;
  quantity_shipped: number | null;
  item_price_amount: number | null;
};

export async function fetchMyListingContextByAsin(asins: string[]) {
  const uniqueAsins = [...new Set(asins.map((asin) => asin?.toUpperCase()).filter(Boolean))];
  if (!uniqueAsins.length) return new Map<string, MyListingContext>();
  const [inventoryQuantityByAsin, mfQuantityByAsin, pipelineQuantityByAsin] = await Promise.all([
    fetchLatestFbaInventoryQuantityByAsin(uniqueAsins),
    fetchMfInventoryQuantityByAsin(uniqueAsins),
    fetchPipelineQuantityByAsin(uniqueAsins),
  ]);
  const byAsin = new Map<string, MyListingContext>();

  for (const [asin, pipeline] of pipelineQuantityByAsin.entries()) {
    byAsin.set(asin, {
      price: null,
      quantity: 0,
      pipelineQuantity: pipelineQuantity(pipeline),
      purchasedQuantity: pipeline.purchasedQuantity,
      receivedQuantity: pipeline.receivedQuantity,
      outboundQuantity: pipeline.outboundQuantity,
      fulfillment: null,
    });
  }

  // Stock is aggregated independently of price/listing selection. In particular,
  // an MF-only ASIN need not have a legacy amazon_skus row to count as in stock.
  for (const asin of uniqueAsins) {
    const quantity = (inventoryQuantityByAsin.get(asin) ?? 0) + (mfQuantityByAsin.get(asin) ?? 0);
    const existing = byAsin.get(asin);
    if (existing) existing.quantity = quantity;
    else byAsin.set(asin, {
      price: null,
      quantity,
      pipelineQuantity: 0,
      purchasedQuantity: 0,
      receivedQuantity: 0,
      outboundQuantity: 0,
      fulfillment: null,
    });
  }

  for (let index = 0; index < uniqueAsins.length; index += 200) {
    const chunk = uniqueAsins.slice(index, index + 200);
    const { data, error } = await supabase
      .from("amazon_skus")
      .select(
        [
          "asin",
          "fulfillment_channel",
          "listing_status",
          "item_status",
          "listing_price",
          "landed_price",
          "updated_at",
        ].join(",")
      )
      .in("asin", chunk);

    if (error) throw new Error(`Amazon SKU listings: ${error.message}`);

    for (const row of (data ?? []) as unknown as AmazonSkuListingRow[]) {
      const asin = row.asin?.toUpperCase();
      if (!asin || isInactiveListing(row)) continue;

      const quantity = byAsin.get(asin)?.quantity ?? 0;
      const price = toNumber(row.landed_price) ?? toNumber(row.listing_price);
      if (quantity <= 0 && price === null) continue;

      const fulfillment = fulfillmentKind(row.fulfillment_channel);
      const existing = byAsin.get(asin);
      if (!existing) {
        byAsin.set(asin, {
          price,
          quantity,
          pipelineQuantity: 0,
          purchasedQuantity: 0,
          receivedQuantity: 0,
          outboundQuantity: 0,
          fulfillment,
        });
        continue;
      }

      if (
        price !== null &&
        (existing.price === null ||
          price < existing.price ||
          (Math.abs(price - existing.price) < 0.01 &&
            existing.fulfillment !== "fba" &&
            fulfillment === "fba"))
      ) {
        existing.price = price;
        existing.fulfillment = fulfillment;
      }
    }
  }

  return byAsin;
}


async function fetchPipelineQuantityByAsin(asins: string[]) {
  const byAsin = new Map<string, PurchasePipelineContext>();
  const asinByListedItemId = new Map<string, string>();

  for (let index = 0; index < asins.length; index += 200) {
    const chunk = asins.slice(index, index + 200);
    const { data, error } = await supabase
      .from("purchase_items")
      .select("item_id,asin,quantity,current_status,marketplace,exclude_from_purchase_reporting")
      .in("asin", chunk);

    if (error) throw new Error(`Purchase pipeline quantities: ${error.message}`);

    for (const row of (data ?? []) as unknown as PurchasePipelineRow[]) {
      const asin = row.asin?.toUpperCase();
      const itemId = row.item_id;
      if (!asin || !itemId || isExcludedPipelinePurchase(row)) continue;

      const quantity = purchaseItemQuantity(row.quantity);
      const status = normalizedStatus(row.current_status);
      if (PURCHASED_NOT_RECEIVED_STATUSES.has(status)) {
        addPipelineQuantity(byAsin, asin, "purchasedQuantity", quantity);
      } else if (status === "received") {
        addPipelineQuantity(byAsin, asin, "receivedQuantity", quantity);
      } else if (status === "listed") {
        asinByListedItemId.set(itemId, asin);
      }
    }
  }

  const listedItemIds = [...asinByListedItemId.keys()];
  for (let index = 0; index < listedItemIds.length; index += 200) {
    const chunk = listedItemIds.slice(index, index + 200);
    const { data, error } = await supabase
      .from("fba_shipment_items")
      .select(
        [
          "item_id",
          "quantity",
          "included",
          "outbound_remaining_quantity",
          "received_quantity",
          "available_quantity",
          "fba_shipments(shipment_code,workflow_status,amazon_status_normalized)",
        ].join(",")
      )
      .in("item_id", chunk);

    if (error) throw new Error(`FBA outbound pipeline quantities: ${error.message}`);

    for (const row of (data ?? []) as unknown as FbaShipmentPipelineRow[]) {
      const itemId = row.item_id;
      const asin = itemId ? asinByListedItemId.get(itemId) : null;
      if (!asin || row.included === false || !isActiveOutboundShipment(row.fba_shipments)) continue;

      const quantity = outboundPipelineQuantity(row);
      if (quantity > 0) addPipelineQuantity(byAsin, asin, "outboundQuantity", quantity);
    }
  }

  return byAsin;
}


async function fetchMfInventoryQuantityByAsin(asins: string[]) {
  const quantityByAsin = new Map<string, number>();
  const marketplace = process.env.AMAZON_SP_API_MARKETPLACE_ID || process.env.AMAZON_MARKETPLACE_ID || "ATVPDKIKX0DER";
  const { data: accounts, error: accountError } = await supabase
    .from("amazon_mf_accounts").select("id").eq("configured", true).eq("marketplace_id", marketplace);
  if (accountError) throw new Error(`MF inventory accounts: ${accountError.message}`);
  const accountIds = (accounts ?? []).map(account => account.id);
  if (!accountIds.length) return quantityByAsin;

  for (let index = 0; index < asins.length; index += 200) {
    const chunk = asins.slice(index, index + 200);
    for (let offset = 0; ; offset += 1000) {
      // This view excludes inactive offers and offers absent from the latest
      // successful sync. Use Amazon-listed stock, not unreconciled physical lots.
      const { data, error } = await supabase.from("vw_mf_inventory_listings")
        .select("account_id,seller_sku,condition,asin,amazon_listed_quantity")
        .in("account_id", accountIds).in("asin", chunk).eq("listing_state", "in_stock")
        .order("account_id").order("seller_sku").order("condition")
        .range(offset, offset + 999);
      if (error) throw new Error(`MF inventory quantities: ${error.message}`);
      for (const row of data ?? []) {
        const asin = row.asin?.toUpperCase();
        if (!asin) continue;
        const quantity = Math.max(0, Math.floor(toNumber(row.amazon_listed_quantity) ?? 0));
        quantityByAsin.set(asin, (quantityByAsin.get(asin) ?? 0) + quantity);
      }
      if ((data ?? []).length < 1000) break;
    }
  }
  return quantityByAsin;
}


async function fetchLatestFbaInventoryQuantityByAsin(asins: string[]) {
  const quantityByAsin = new Map<string, number>();
  const latest = await supabase
    .from("amazon_fba_inventory_snapshots")
    .select("captured_at")
    .order("captured_at", { ascending: false })
    .limit(1);

  if (latest.error) throw new Error(`FBA inventory latest snapshot: ${latest.error.message}`);

  const capturedAt = latest.data?.[0]?.captured_at;
  if (!capturedAt) return quantityByAsin;

  for (let index = 0; index < asins.length; index += 200) {
    const chunk = asins.slice(index, index + 200);
    const { data, error } = await supabase
      .from("amazon_fba_inventory_snapshots")
      .select(
        [
          "asin",
          "total_quantity",
          "fulfillable_quantity",
          "inbound_working_quantity",
          "inbound_shipped_quantity",
          "inbound_receiving_quantity",
          "reserved_quantity",
          "unfulfillable_quantity",
        ].join(",")
      )
      .eq("captured_at", capturedAt)
      .in("asin", chunk);

    if (error) throw new Error(`FBA inventory quantities: ${error.message}`);

    for (const row of (data ?? []) as unknown as AmazonSkuListingRow[]) {
      const asin = row.asin?.toUpperCase();
      if (!asin) continue;
      quantityByAsin.set(asin, (quantityByAsin.get(asin) ?? 0) + inventoryQuantity(row));
    }
  }

  return quantityByAsin;
}


const PURCHASED_NOT_RECEIVED_STATUSES = new Set([
  "ordered",
  "no_tracking",
  "shipped_no_tracking",
  "awaiting_carrier_scan",
  "in_transit",
  "delivered",
]);


const EXCLUDED_PIPELINE_STATUSES = new Set([
  "cancelled",
  "return_opened",
  "return_pending",
]);


const CLOSED_OUTBOUND_SHIPMENT_STATUSES = new Set([
  "cancelled",
  "canceled",
  "closed",
  "deleted",
  "voided",
  "abandoned",
]);


function addPipelineQuantity(
  byAsin: Map<string, PurchasePipelineContext>,
  asin: string,
  key: keyof PurchasePipelineContext,
  quantity: number,
) {
  const current = byAsin.get(asin) ?? emptyPurchasePipelineContext();
  current[key] += quantity;
  byAsin.set(asin, current);
}


function emptyPurchasePipelineContext(): PurchasePipelineContext {
  return {
    purchasedQuantity: 0,
    receivedQuantity: 0,
    outboundQuantity: 0,
  };
}


function pipelineQuantity(context: PurchasePipelineContext) {
  return context.purchasedQuantity + context.receivedQuantity + context.outboundQuantity;
}


function purchaseItemQuantity(value: number | string | null | undefined) {
  const quantity = toNumber(value);
  return Math.max(1, Math.floor(quantity ?? 1));
}


function normalizedStatus(value: string | null | undefined) {
  return String(value ?? "").trim().toLowerCase();
}


function isExcludedPipelinePurchase(row: PurchasePipelineRow) {
  if (row.exclude_from_purchase_reporting === true) return true;
  if (EXCLUDED_PIPELINE_STATUSES.has(normalizedStatus(row.current_status))) return true;
  return String(row.marketplace ?? "").trim().toLowerCase() === "ebay";
}


function isActiveOutboundShipment(value: FbaShipmentPipelineRow["fba_shipments"]) {
  const shipment = Array.isArray(value) ? value[0] : value;
  const shipmentCode = String(shipment?.shipment_code ?? "").trim().toLowerCase();
  if (!shipmentCode || shipmentCode === "legacy_listed_no_shipment_id") return false;

  const statuses = [shipment?.workflow_status, shipment?.amazon_status_normalized]
    .map(normalizedStatus)
    .filter(Boolean);
  return !statuses.some((status) => CLOSED_OUTBOUND_SHIPMENT_STATUSES.has(status));
}


function outboundPipelineQuantity(row: FbaShipmentPipelineRow) {
  const outboundRemaining = toNumber(row.outbound_remaining_quantity);
  if (outboundRemaining !== null) return Math.max(0, Math.floor(outboundRemaining));

  const quantity = Math.max(0, Math.floor(toNumber(row.quantity) ?? 0));
  const received = Math.max(0, Math.floor(toNumber(row.received_quantity) ?? 0));
  const available = Math.max(0, Math.floor(toNumber(row.available_quantity) ?? 0));
  return Math.max(0, quantity - received - available);
}


function inventoryQuantity(row: {
  total_quantity?: number | string | null;
  fulfillable_quantity?: number | string | null;
  inbound_working_quantity?: number | string | null;
  inbound_shipped_quantity?: number | string | null;
  inbound_receiving_quantity?: number | string | null;
  reserved_quantity?: number | string | null;
  unfulfillable_quantity?: number | string | null;
}) {
  const total = toNumber(row.total_quantity);
  if (total !== null) return Math.max(0, Math.floor(total));

  return [
    row.fulfillable_quantity,
    row.inbound_working_quantity,
    row.inbound_shipped_quantity,
    row.inbound_receiving_quantity,
    row.reserved_quantity,
    row.unfulfillable_quantity,
  ].reduce<number>((sum, value) => sum + Math.max(0, Math.floor(toNumber(value) ?? 0)), 0);
}


function fulfillmentKind(value: string | null) {
  const normalized = String(value ?? "").trim().toLowerCase();
  if (["amazon", "amazon_na", "afn", "fba"].includes(normalized)) return "fba" as const;
  if (["default", "merchant", "merchant_na", "mfn", "mf"].includes(normalized)) return "mf" as const;
  return null;
}


function isInactiveListing(row: AmazonSkuListingRow) {
  const status = [row.listing_status, row.item_status]
    .map((value) => String(value ?? "").trim().toLowerCase())
    .filter(Boolean);
  return status.some((value) =>
    ["inactive", "deleted", "closed", "suppressed", "incomplete"].includes(value)
  );
}

export async function fetchLastSaleContextByAsin(asins: string[]) {
  const uniqueAsins = [...new Set(asins.map((asin) => asin?.toUpperCase()).filter(Boolean))];
  const byAsin = new Map<string, LastSaleContext>();
  const orderItemRows: AmazonSalesOrderItemRow[] = [];

  for (let index = 0; index < uniqueAsins.length; index += 100) {
    const chunk = uniqueAsins.slice(index, index + 100);
    const { data, error } = await supabase
      .from("amazon_sales_order_items")
      .select("amazon_order_id,asin,quantity_ordered,quantity_shipped,item_price_amount")
      .in("asin", chunk)
      .not("amazon_order_id", "is", null);
    if (error) throw new Error(`Amazon sales order items: ${error.message}`);
    orderItemRows.push(...((data ?? []) as AmazonSalesOrderItemRow[]));
  }

  const orderIds = [...new Set(orderItemRows.map((row) => row.amazon_order_id).filter(Boolean))] as string[];
  const [orderById, priceByAsinOrder] = await Promise.all([
    fetchAmazonOrderContextById(orderIds), fetchProfitabilityUnitPriceByAsinOrder(uniqueAsins),
  ]);
  const cutoff90 = soldSinceIso(90);
  const cutoff120 = soldSinceIso(120);
  const cutoff365 = soldSinceIso(365);

  for (const row of orderItemRows) {
    const asin = row.asin?.toUpperCase();
    const order = row.amazon_order_id ? orderById.get(row.amazon_order_id) ?? null : null;
    const soldAt = order?.purchase_date ?? null;
    if (!asin || !soldAt || isCancelledAmazonOrder(order?.order_status ?? null)) continue;

    const quantity = salesUnitQuantity(row.quantity_ordered, row.quantity_shipped);
    const current = byAsin.get(asin) ?? {
      salePrice: null,
      soldAt: null,
      unitsSold90d: 0,
      unitsSold120d: 0,
      unitsSold365d: 0,
      salesCountSource: "amazon_orders" as const,
    };
    if (soldAt >= cutoff90) current.unitsSold90d += quantity;
    if (soldAt >= cutoff120) current.unitsSold120d += quantity;
    if (soldAt >= cutoff365) current.unitsSold365d += quantity;

    const profitPrice = row.amazon_order_id ? priceByAsinOrder.get(`${asin}|${row.amazon_order_id}`) ?? null : null;
    const itemPrice = unitSalePrice(row.item_price_amount, quantity);
    const salePrice = profitPrice ?? itemPrice;
    if (!current.soldAt || soldAt > current.soldAt) {
      current.soldAt = soldAt;
      current.salePrice = salePrice;
    } else if (soldAt === current.soldAt && current.salePrice === null && salePrice !== null) {
      current.salePrice = salePrice;
    }
    byAsin.set(asin, current);
  }

  return byAsin;
}


async function fetchProfitabilityUnitPriceByAsinOrder(asins: string[]) {
  const saleRows: AmazonProfitabilitySaleRow[] = [];

  for (let index = 0; index < asins.length; index += 100) {
    const chunk = asins.slice(index, index + 100);
    const { data, error } = await supabase
      .from("amazon_sales_profitability")
      .select("amazon_order_id,asin,quantity,sale_price")
      .in("asin", chunk)
      .not("sale_price", "is", null);
    if (error) throw new Error(`Amazon last sale profitability: ${error.message}`);
    saleRows.push(...((data ?? []) as AmazonProfitabilitySaleRow[]));
  }

  const byAsinOrder = new Map<string, number>();
  for (const row of saleRows) {
    const asin = row.asin?.toUpperCase();
    const salePrice = unitSalePrice(row.sale_price, row.quantity);
    if (asin && row.amazon_order_id && salePrice !== null) {
      byAsinOrder.set(`${asin}|${row.amazon_order_id}`, salePrice);
    }
  }
  return byAsinOrder;
}


async function fetchAmazonOrderContextById(orderIds: string[]) {
  const byId = new Map<string, { purchase_date: string | null; order_status: string | null }>();
  for (let index = 0; index < orderIds.length; index += 100) {
    const chunk = orderIds.slice(index, index + 100);
    const { data, error } = await supabase
      .from("amazon_sales_orders")
      .select("amazon_order_id,purchase_date,order_status")
      .in("amazon_order_id", chunk);
    if (error) throw new Error(`Amazon last sale order dates: ${error.message}`);
    for (const row of (data ?? []) as AmazonOrderDateRow[]) {
      if (row.amazon_order_id) {
        byId.set(row.amazon_order_id, {
          purchase_date: row.purchase_date ?? null,
          order_status: row.order_status ?? null,
        });
      }
    }
  }
  return byId;
}


function salesUnitQuantity(quantityOrdered: number | null | undefined, quantityShipped: number | null | undefined) {
  const ordered = typeof quantityOrdered === "number" && quantityOrdered > 0 ? quantityOrdered : null;
  const shipped = typeof quantityShipped === "number" && quantityShipped > 0 ? quantityShipped : null;
  return ordered ?? shipped ?? 1;
}


function isCancelledAmazonOrder(status: string | null) {
  return status?.toLowerCase() === "canceled" || status?.toLowerCase() === "cancelled";
}


function soldSinceIso(days: number) {
  const date = new Date();
  date.setUTCDate(date.getUTCDate() - days);
  return date.toISOString();
}


function unitSalePrice(salePrice: number | null | undefined, quantity: number | null | undefined) {
  if (typeof salePrice !== "number" || salePrice <= 0) return null;
  const divisor = typeof quantity === "number" && quantity > 0 ? quantity : 1;
  return Math.round((salePrice / divisor) * 100) / 100;
}

function toNumber(value: unknown): number | null {
  if (value == null || (typeof value === "string" && !value.trim())) return null;
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : null;
}

export async function fetchAmazonItemContextByAsin(asins: string[]) {
  const uniqueAsins = [...new Set(asins.map(asin => asin.toUpperCase()))];
  const [listings, sales] = await Promise.all([fetchMyListingContextByAsin(uniqueAsins), fetchLastSaleContextByAsin(uniqueAsins)]);
  return new Map<string, AmazonItemContext>(uniqueAsins.map(asin => {
    const listing = listings.get(asin);
    const sale = sales.get(asin);
    return [asin, {
      lastSalePrice: sale?.salePrice ?? null, lastSoldAt: sale?.soldAt ?? null,
      unitsSold90d: sale?.unitsSold90d ?? 0, unitsSold120d: sale?.unitsSold120d ?? 0, unitsSold365d: sale?.unitsSold365d ?? 0,
      salesCountSource: sale?.salesCountSource ?? null,
      myPrice: listing?.price ?? null, myQuantity: listing?.quantity ?? 0,
      myPipelineQuantity: listing?.pipelineQuantity ?? 0, myPurchasedQuantity: listing?.purchasedQuantity ?? 0,
      myReceivedQuantity: listing?.receivedQuantity ?? 0, myOutboundQuantity: listing?.outboundQuantity ?? 0,
      myPriceFulfillment: listing?.fulfillment ?? null,
    }];
  }));
}
