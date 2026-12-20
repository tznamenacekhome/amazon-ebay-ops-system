import type { AmazonItemContext } from "../../lib/amazonItemContext";

type Sales = Pick<AmazonItemContext, "lastSalePrice" | "lastSoldAt" | "unitsSold90d" | "unitsSold120d" | "unitsSold365d">;
type Listing = Pick<AmazonItemContext, "myPrice" | "myQuantity" | "myPipelineQuantity" | "myPurchasedQuantity" | "myReceivedQuantity" | "myOutboundQuantity">;

function money(value: number | null) {
  return typeof value === "number" && Number.isFinite(value) ? `$${value.toFixed(2)}` : "--";
}

export function LastSoldDetails({ context }: { context: Sales }) {
  const date = context.lastSoldAt ? new Date(context.lastSoldAt) : null;
  return <>
    <div className="font-medium text-slate-900">{money(context.lastSalePrice)}</div>
    <div className="text-xs text-slate-500">{date && Number.isFinite(date.valueOf()) ? date.toLocaleDateString(undefined, { timeZone: "America/Los_Angeles" }) : "--"}</div>
    <div className="mt-1 text-[11px] leading-tight text-slate-500">
      {context.unitsSold90d}<span className="text-slate-400"> / </span>
      {context.unitsSold120d}<span className="text-slate-400"> / </span>{context.unitsSold365d}
    </div>
    <div className="text-[10px] uppercase leading-tight text-slate-400">90 / 120 / 365</div>
  </>;
}

export function MyPriceDetails({ context }: { context: Listing }) {
  const pipelineTitle = [
    context.myPurchasedQuantity > 0 ? `${context.myPurchasedQuantity} purchased/not received` : null,
    context.myReceivedQuantity > 0 ? `${context.myReceivedQuantity} received/not sent` : null,
    context.myOutboundQuantity > 0 ? `${context.myOutboundQuantity} outbound to Amazon` : null,
  ].filter(Boolean).join("; ");
  return <>
    <div className="font-medium text-slate-900">{money(context.myPrice)}</div>
    <div className={`text-xs ${context.myQuantity > 0 ? "text-slate-500" : "text-slate-400"}`}>
      {context.myQuantity > 0 ? `${context.myQuantity} in stock` : "not in stock"}
    </div>
    {context.myPipelineQuantity > 0 ? <div className="text-xs font-medium text-blue-700" title={pipelineTitle}>
      +{context.myPipelineQuantity} pipeline
    </div> : null}
  </>;
}
