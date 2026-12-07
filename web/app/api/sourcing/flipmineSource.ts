import { supabase } from './_supabase';

export type FlipmineBatchOption = {
  tabId: string; tabName: string; status: string;
  startedAt: string | null; completedAt: string | null;
};

export async function fetchFlipmineBatchOptions(since?: string): Promise<FlipmineBatchOption[]> {
  let query = supabase.from('sourcing_flipmine_tabs')
    .select('tab_id,tab_name,status,started_at,completed_at')
    .order('started_at', { ascending: false }).order('tab_id').limit(100);
  if (since) query = query.gte('started_at', since);
  const { data, error } = await query;
  if (error) throw new Error(`Flipmine batch options: ${error.message}`);
  return (data ?? []).map(row => ({ tabId: row.tab_id, tabName: row.tab_name,
    status: row.status, startedAt: row.started_at ?? null, completedAt: row.completed_at ?? null }));
}

export const flipmineSourceStatuses = ['running', 'paused', 'partial', 'evaluated', 'completed'];

/** Source membership only; qualification/ranking remain in the normal list builder. */
export async function flipmineOpportunityIds(tabId?: string | null): Promise<string[]> {
  if (tabId && !/^[0-9a-f-]{36}$/i.test(tabId)) throw new Error('Invalid Flipmine tab reference.');
  const ids = new Set<string>();
  for (let start = 0; start <= 10000; start += 500) {
    let query = supabase.from('sourcing_flipmine_rows')
      .select(tabId ? 'opportunity_id' : 'opportunity_id,sourcing_flipmine_tabs!inner(status)')
      .not('opportunity_id', 'is', null).order('tab_id').order('row_number').range(start, start + 499);
    query = tabId ? query.eq('tab_id', tabId) : query.in('sourcing_flipmine_tabs.status', flipmineSourceStatuses);
    const { data, error } = await query;
    if (error) throw new Error(`Flipmine source membership unavailable: ${error.message}`);
    if (start === 10000 && data?.length) throw new Error('Flipmine presentation bound reached; narrow the source tab.');
    for (const row of (data ?? []) as unknown as { opportunity_id: string | null }[]) if (row.opportunity_id) ids.add(row.opportunity_id);
    if (!data || data.length < 500) return [...ids];
  }
  return [...ids];
}
