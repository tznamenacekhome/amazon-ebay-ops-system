/** Read-only Amazon sales and owned-inventory references shared by workspaces. */
export type AmazonItemContext = {
  lastSalePrice: number | null;
  lastSoldAt: string | null;
  unitsSold90d: number;
  unitsSold120d: number;
  unitsSold365d: number;
  salesCountSource: "amazon_orders" | null;
  myPrice: number | null;
  myQuantity: number;
  myPipelineQuantity: number;
  myPurchasedQuantity: number;
  myReceivedQuantity: number;
  myOutboundQuantity: number;
  myPriceFulfillment: "fba" | "mf" | null;
};

export function normalizeContextAsins(asins: string[]) {
  return [...new Set(asins.map(asin => asin.trim().toUpperCase()).filter(asin => /^[A-Z0-9]{10}$/.test(asin)))].sort();
}
