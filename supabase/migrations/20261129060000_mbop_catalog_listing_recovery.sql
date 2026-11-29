-- Listing-specific recovery cannot safely live in candidate rows: unresolved
-- evidence must never be consumed as a scored purchase candidate. ASIN cycle
-- items lack exact listing identity, provider diagnostics and discovery context.
alter table public.sourcing_runs drop constraint sourcing_runs_status_check;
alter table public.sourcing_runs add constraint sourcing_runs_status_check
 check(status in ('planned','running','completed','partial','failed'));
create table public.sourcing_catalog_listing_work (
  cycle_item_id uuid not null references public.sourcing_coverage_cycle_items(cycle_item_id),
  ebay_item_id text not null,
  asin text not null,
  query text not null,
  summary_json jsonb not null,
  status text not null default 'pending' check(status in ('pending','resolved','review')),
  attempts integer not null default 0,
  next_retry_at timestamptz,
  last_attempt_at timestamptz,
  diagnostics jsonb not null default '{}',
  updated_at timestamptz not null default now(),
  primary key(cycle_item_id,ebay_item_id)
);
create index sourcing_catalog_listing_work_due on public.sourcing_catalog_listing_work(next_retry_at)
  where status='pending';
alter table public.sourcing_coverage_cycle_items
  add column discovery_completed_at timestamptz,
  add column next_retry_at timestamptz;

-- Single catalog executor; source-specific Flipmine leases remain independent.
create table public.sourcing_catalog_lease (
  singleton boolean primary key default true check(singleton),
  owner uuid,
  expires_at timestamptz
);
insert into public.sourcing_catalog_lease(singleton) values(true);
create function public.catalog_executor_lease(p_owner uuid,p_action text)
returns boolean language plpgsql security invoker set search_path=public as $$
declare held sourcing_catalog_lease;
begin
 select * into held from sourcing_catalog_lease where singleton for update;
 if p_action='release' then
  update sourcing_catalog_lease set owner=null,expires_at=null where singleton and owner=p_owner;
  return found;
 end if;
 if p_action not in ('claim','renew') then raise exception 'Invalid lease action';end if;
 if held.owner=p_owner or (p_action='claim' and (held.owner is null or held.expires_at<now())) then
  update sourcing_catalog_lease set owner=p_owner,expires_at=now()+interval '30 minutes' where singleton;
  return true;
 end if;
 return false;
end $$;

create function public.catalog_listing_checkpoint(p_owner uuid,p_cycle_item uuid,p_item text,p_values jsonb)
returns jsonb language plpgsql security invoker set search_path=public as $$
declare result sourcing_catalog_listing_work; item sourcing_coverage_cycle_items;
begin
 perform 1 from sourcing_catalog_lease where singleton and owner=p_owner and expires_at>now() for update;
 if not found then
  raise exception 'Catalog executor lease lost';
 end if;
 select * into strict item from sourcing_coverage_cycle_items where cycle_item_id=p_cycle_item for update;
 if p_values ? 'summary_json' then
  insert into sourcing_catalog_listing_work(cycle_item_id,ebay_item_id,asin,query,summary_json)
   values(p_cycle_item,p_item,item.asin,p_values->>'query',p_values->'summary_json')
   on conflict(cycle_item_id,ebay_item_id) do nothing;
 end if;
 update sourcing_catalog_listing_work set
  status=coalesce(p_values->>'status',status),
  attempts=attempts+case when p_values->>'attempt'='true' then 1 else 0 end,
  last_attempt_at=case when p_values->>'attempt'='true' then now() else last_attempt_at end,
  next_retry_at=case when p_values ? 'next_retry_at' then (p_values->>'next_retry_at')::timestamptz else next_retry_at end,
  diagnostics=coalesce(p_values->'diagnostics',diagnostics),
  summary_json=case when p_values->>'status'='resolved' then '{}'::jsonb else summary_json end,updated_at=now()
 where cycle_item_id=p_cycle_item and ebay_item_id=p_item returning * into strict result;
 return to_jsonb(result);
end $$;

-- A single statement takes one MVCC snapshot for counts. The executor lease
-- serializes the normal catalog writers; searching is explicitly unfinished.
create function public.catalog_cycle_refresh(p_cycle uuid)
returns jsonb language plpgsql security invoker set search_path=public as $$
declare result sourcing_coverage_cycles;
begin
 perform 1 from sourcing_coverage_cycles where coverage_cycle_id=p_cycle for update;
 with counts as (
  select count(*) total,
   count(*) filter(where processing_status='searched' and not exists(
    select 1 from sourcing_catalog_listing_work w where w.cycle_item_id=i.cycle_item_id and w.status<>'resolved')) searched,
   count(*) filter(where processing_status in ('pending','retryable_failed','paused','searching') or exists(
    select 1 from sourcing_catalog_listing_work w where w.cycle_item_id=i.cycle_item_id and w.status<>'resolved')) remaining,
   count(*) filter(where processing_status='retryable_failed') failed,
   coalesce(sum(browse_calls_used),0) calls,
   coalesce(sum(candidate_count),0) candidates,
   coalesce(sum(qualifying_opportunity_count),0) opportunities,
   count(*) filter(where priority_bucket='1_recently_sold') p1,
   count(*) filter(where priority_bucket='2_purchased_not_sent') p2,
   count(*) filter(where priority_bucket='3_catalog_remaining') p3
  from sourcing_coverage_cycle_items i where coverage_cycle_id=p_cycle
 ), outstanding as (
  select count(*) n from sourcing_catalog_listing_work w join sourcing_coverage_cycle_items i using(cycle_item_id)
  where i.coverage_cycle_id=p_cycle and w.status<>'resolved'
 )
 update sourcing_coverage_cycles c set
  total_eligible_asins=x.total,searched_count=x.searched,remaining_count=x.remaining,
  failed_count=x.failed,total_browse_calls=x.calls,total_candidates_found=x.candidates,
  total_qualifying_opportunities=x.opportunities,priority_1_count=x.p1,priority_2_count=x.p2,priority_3_count=x.p3,
  completion_percentage=case when x.total>0 then round(100.0*x.searched/x.total,2) else 0 end,
  status=case when x.total>0 and x.remaining=0 and o.n=0 then 'completed' when c.status='completed' then 'failed' else c.status end,
  completed_at=case when x.total>0 and x.remaining=0 and o.n=0 then coalesce(c.completed_at,now()) else c.completed_at end,
  updated_at=now()
 from counts x,outstanding o where c.coverage_cycle_id=p_cycle returning c.* into result;
 return to_jsonb(result);
end $$;

alter table public.sourcing_catalog_listing_work enable row level security;
alter table public.sourcing_catalog_lease enable row level security;
revoke all on public.sourcing_catalog_listing_work, public.sourcing_catalog_lease from public,anon,authenticated;
grant all on public.sourcing_catalog_listing_work, public.sourcing_catalog_lease to service_role;
revoke all on function public.catalog_executor_lease(uuid,text), public.catalog_listing_checkpoint(uuid,uuid,text,jsonb), public.catalog_cycle_refresh(uuid) from public,anon,authenticated;
grant execute on function public.catalog_executor_lease(uuid,text), public.catalog_listing_checkpoint(uuid,uuid,text,jsonb), public.catalog_cycle_refresh(uuid) to service_role;
