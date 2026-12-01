import { supabase } from './_supabase';
export async function ebayQuotaOverview() {
  const day = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/Los_Angeles', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date());
  const [limits, usage, events, policy, imports, backlog] = await Promise.all([
    supabase.from('ebay_api_resource_limits').select('app_key,resource,quota_limit,calls_used,remaining,observed_count,observed_remaining,reset_at,window_seconds,observed_at,blocked_until,reason').order('resource').limit(50),
    supabase.from('ebay_api_usage').select('app_key,resource,job_name,day,attempts').eq('day', day).order('attempts', { ascending: false }).limit(1000),
    supabase.from('ebay_api_events').select('resource,job_name,event,total').eq('day', day).order('total', { ascending: false }).limit(100),
    supabase.from('ebay_api_quota_policy').select('*'),
    supabase.from('sourcing_flipmine_runs').select('run_id').in('status', ['running','paused']).limit(1),
    supabase.rpc('ebay_catalog_detail_backlog'),
  ]);
  if (limits.error || usage.error || policy.error || imports.error || backlog.error || (usage.data?.length ?? 0)>=1000)
    return { available: false, resources: [], jobs: [] };
  return { available: true, resources: (limits.data ?? []).map(q => {
    const p=(policy.data ?? []).find(p => p.resource===q.resource);
    const operationalReserve=p ? Number(p.essential_calls ?? Math.ceil(q.quota_limit*p.essential_percent/100)) : 0;
    const discoveryReserve=p && q.resource==='buy.browse' ? Math.ceil(q.quota_limit*p.discovery_percent/100) : 0;
    const needsRefresh=!q.observed_at || Date.now()-Date.parse(q.observed_at)>300_000 || !q.reset_at || Date.parse(q.reset_at)<=Date.now();
    const paused=Boolean(q.blocked_until && Date.parse(q.blocked_until)>Date.now());
    const capacity=(reserve:number) => needsRefresh || paused ? null : Math.max(q.remaining-reserve,0);
    const fairShare=Boolean(p && imports.data?.length);
    const classCapacity=(manual:boolean) => {
      if (!fairShare || !p) return Number.POSITIVE_INFINITY;
      const used=(usage.data ?? []).filter(u=>u.resource===q.resource && u.app_key===q.app_key &&
        (manual ? u.job_name==='import_flipmine.py' : u.job_name!=='import_flipmine.py' && !u.job_name.startsWith('essential:')))
        .reduce((n,u)=>n+Number(u.attempts),0);
      return Math.max(Math.floor((q.quota_limit-operationalReserve)*(manual?p.sourcing_share_percent:100-p.sourcing_share_percent)/100)-used,0);
    };
    const detail=capacity(operationalReserve+discoveryReserve);
    const catalogAvailable=detail===null ? null : Math.min(detail,classCapacity(false));
    const flipmineAvailable=detail===null ? null : Math.min(detail,classCapacity(true));
    const searchHeadroom=q.resource==='buy.browse' ? Math.max(Number(backlog.data ?? 0),1) : 0;
    const search=capacity(operationalReserve);
    return { ...q, operationalReserve, discoveryReserve, fairShare, detailBacklog:Number(backlog.data ?? 0),
    operationalAvailable:capacity(0), backgroundAvailable:catalogAvailable, catalogAvailable, flipmineAvailable,
    catalogSearchAvailable:search===null ? null : Math.min(Math.max(search-searchHeadroom,0),classCapacity(false)),
    locallyReserved: Math.max(Number(q.calls_used) - Number(q.observed_count ?? 0), 0),
    utilization: q.quota_limit ? Math.round(100 * (q.quota_limit - q.remaining) / q.quota_limit) : null,
    status:paused?'Paused':needsRefresh?'Needs quota refresh':q.remaining<=0?'Exhausted':
      catalogAvailable===0?(flipmineAvailable ? 'Catalog share protected; Flipmine capacity available' : 'Operational reserve / sourcing share protected'):'Available',
  }; }), jobs: usage.data ?? [], events: events.data ?? [], eventsAvailable: !events.error };
}
