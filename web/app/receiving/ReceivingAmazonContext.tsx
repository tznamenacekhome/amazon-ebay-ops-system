import type { AmazonItemContext } from "../../lib/amazonItemContext";
import { LastSoldDetails, MyPriceDetails } from "../components/AmazonItemContext";

export function ReceivingAmazonContext({ context, loading, error, validAsin, retry }: {
  context?: AmazonItemContext; loading: boolean; error: string | null; validAsin: boolean; retry: () => void;
}) {
  return <section className="grid grid-cols-2 gap-x-4 gap-y-2 sm:col-span-3" aria-label="Amazon sales and inventory references">
    <div>
      <div className="mb-2 text-sm font-medium uppercase tracking-wide text-slate-500">Last Sold</div>
      {context ? <LastSoldDetails context={context} /> : <div className="text-slate-400">--</div>}
    </div>
    <div>
      <div className="mb-2 text-sm font-medium uppercase tracking-wide text-slate-500">My Price</div>
      {context ? <MyPriceDetails context={context} /> : <div className="text-slate-400">--</div>}
    </div>
    {loading ? <p role="status" className="col-span-2 text-xs text-slate-500">Loading Amazon history…</p>
      : error ? <p role="status" className="col-span-2 text-xs text-amber-700">{error} <button type="button" onClick={retry} className="underline">Retry</button></p>
      : !validAsin ? <p className="col-span-2 text-xs text-slate-500">Add an ASIN to load Amazon history.</p> : null}
  </section>;
}
