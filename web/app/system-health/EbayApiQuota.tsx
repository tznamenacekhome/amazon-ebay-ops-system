export type EbayQuotaOverview = {
  available: boolean;
  resources: Array<{ resource: string; quota_limit: number; calls_used: number; remaining: number;
    locallyReserved: number; utilization: number | null; reset_at: string | null;
    observed_at: string | null; observed_remaining: number | null; blocked_until: string | null; reason: string | null; status: string;
    operationalReserve: number; discoveryReserve: number; operationalAvailable: number | null;
    backgroundAvailable: number | null;
    catalogAvailable: number | null; flipmineAvailable: number | null; catalogSearchAvailable: number | null; fairShare: boolean }>;
  jobs: Array<{ resource: string; job_name: string; attempts: number }>;
  events?: Array<{ resource: string; job_name: string; event: string; total: number }>;
};

const pacific = (value: string | null) => value ? new Date(value).toLocaleString('en-US', {
  timeZone: 'America/Los_Angeles', month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit', timeZoneName: 'short',
}) : 'Unknown';

const resourcePurpose: Record<string, string> = {
  'buy.browse': 'Search eBay listings and retrieve item details for sourcing and Flipmine.',
  'buy.browse.item.bulk': 'Retrieve item details in bulk through the Browse API.',
  'developer.analytics.app_rate_limit': 'Check eBay API usage, remaining capacity, and reset times.',
  trading: 'Retrieve listing and shipping details; shared with purchase and return workflows.',
};

export function EbayApiQuota({ data }: { data?: EbayQuotaOverview }) {
  return <section className="mt-4 overflow-x-auto rounded-lg border border-slate-200 bg-white p-4">
    <h2 className="font-semibold">eBay API capacity</h2>
    <p className="mt-1 text-xs text-slate-500">Usage and remaining capacity include local request reservations. Protected calls are included in remaining capacity. Reset times are Pacific; figures reflect the last recorded quota window.</p>
    {!data?.available ? <p className="mt-2 text-sm">Quota telemetry unavailable.</p> : <>
      <table className="mt-3 w-full text-left text-sm"><thead><tr>
        {['Resource', 'Used for', 'Limit', 'Used since last reset', 'Remaining', 'Protected', 'Next reset (Pacific)'].map(v => <th key={v} className="p-2">{v}</th>)}
      </tr></thead><tbody>{data.resources.map(q => <tr key={q.resource} className="border-t">
        <td className="p-2">{q.resource === 'trading' ? 'Trading (shared)' : q.resource}</td>
        <td className="p-2">{resourcePurpose[q.resource] ?? 'Other eBay API requests.'}</td>
        <td className="p-2">{q.quota_limit.toLocaleString()}</td>
        <td className="p-2">{q.calls_used.toLocaleString()}</td>
        <td className="p-2">{q.remaining.toLocaleString()}</td>
        <td className="p-2">{(q.operationalReserve + q.discoveryReserve).toLocaleString()}
          {q.operationalReserve > 0 ? <div className="text-xs text-slate-500">{q.operationalReserve.toLocaleString()} operations</div> : null}
          {q.discoveryReserve > 0 ? <div className="text-xs text-slate-500">{q.discoveryReserve.toLocaleString()} discovery</div> : null}
        </td>
        <td className="p-2">{pacific(q.reset_at)}</td>
      </tr>)}</tbody></table>
      <details className="mt-2 text-xs"><summary className="cursor-pointer">Usage by job and operation today</summary>
        {data.jobs.map(j => <div key={`${j.resource}:${j.job_name}`} className="mt-1">{j.job_name}: {j.attempts} {j.resource} requests</div>)}
        {data.events?.map(e => <div key={`${e.resource}:${e.job_name}:${e.event}`} className="mt-1">{e.job_name} · {e.resource} · {e.event}: {e.total}</div>)}
      </details>
    </>}
  </section>;
}
