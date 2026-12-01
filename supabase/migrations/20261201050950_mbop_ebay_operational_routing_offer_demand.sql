-- Fixed Browse reserve; Trading retains its existing 500/5000 safety floor.
alter table public.ebay_api_quota_policy add column essential_calls integer check(essential_calls>=0);
update public.ebay_api_quota_policy set essential_calls=250,essential_percent=5,discovery_percent=0 where resource='buy.browse';
-- Discovery resumes per query, allowing saved detail work to drain first.
alter table public.sourcing_coverage_cycle_items add column discovery_queries_completed text[] not null default '{}';

create table public.ebay_offer_history_refresh (
 app_key text primary key,
 attempted_day date,
 successful_day date,
 owner uuid,
 lease_until timestamptz,
 status text not null default 'unresolved' check(status in ('running','fresh','unresolved')),
 attempted_at timestamptz,
 completed_at timestamptz,
 error_category text
);
alter table public.ebay_offer_history_refresh enable row level security;
revoke all on public.ebay_offer_history_refresh from public,anon,authenticated;
grant all on public.ebay_offer_history_refresh to service_role;
create trigger sourcing_cache_changed after insert or update or delete on public.ebay_offer_history_refresh
for each row execute function public.sourcing_bump_cache_version();

-- Adopt an already-complete legacy refresh from this Pacific day, rather than
-- spending quota to repeat it during rollout. Production was verified to have
-- one application and an intact, strict successful --apply job. Ambiguous
-- multi-application installations receive no inferred success.
insert into public.ebay_offer_history_refresh(app_key,attempted_day,successful_day,status,attempted_at,completed_at)
select a.app_key,(j.started_at at time zone 'America/Los_Angeles')::date,
 (j.started_at at time zone 'America/Los_Angeles')::date,'fresh',j.started_at,j.finished_at
from (select min(app_key) app_key from public.ebay_api_resource_limits having count(distinct app_key)=1) a
cross join lateral (
 select started_at,finished_at from public.scheduler_run_jobs
 where job_name='eBay buyer declined offers' and status='ok' and finished_at is not null
 and command like '%sync_ebay_buying_offers.py%--apply%'
 and (started_at at time zone 'America/Los_Angeles')::date=(now() at time zone 'America/Los_Angeles')::date
 order by started_at desc limit 1
) j;

create function public.ebay_offer_history_claim(p_app text,p_owner uuid)
returns jsonb language plpgsql security invoker set search_path=public as $$
declare r ebay_offer_history_refresh; today date:=(now() at time zone 'America/Los_Angeles')::date;
 next_day timestamptz:=(((now() at time zone 'America/Los_Angeles')::date+1)::timestamp at time zone 'America/Los_Angeles');
begin
 insert into ebay_offer_history_refresh(app_key) values(p_app) on conflict do nothing;
 select * into r from ebay_offer_history_refresh where app_key=p_app for update;
 if r.successful_day=today then return jsonb_build_object('status','fresh');end if;
 if r.status='running' and r.lease_until>now() then
  return jsonb_build_object('status','busy','reason','offer_history_refresh_running','retry_at',least(r.lease_until,now()+interval '1 minute'));
 end if;
 if r.attempted_day=today then
  return jsonb_build_object('status','unresolved','reason',coalesce(r.error_category,'interrupted_offer_history_refresh'),'retry_at',next_day);
 end if;
 update ebay_offer_history_refresh set attempted_day=today,owner=p_owner,status='running',
  lease_until=now()+interval '30 minutes',attempted_at=now(),error_category=null where app_key=p_app;
 return jsonb_build_object('status','claimed');
end $$;

create function public.ebay_offer_history_finish(p_app text,p_owner uuid,p_success boolean,
 p_declines jsonb,p_unresolved jsonb,p_error text)
returns jsonb language plpgsql security invoker set search_path=public as $$
declare r ebay_offer_history_refresh;
begin
 select * into r from ebay_offer_history_refresh where app_key=p_app for update;
 if r.owner is distinct from p_owner or r.status<>'running' or r.lease_until<=now() then
  raise exception 'Offer history refresh lease lost';
 end if;
 if p_success then
  perform record_sourcing_declined_offers(p_declines);
  perform record_sourcing_unresolved_offers(p_unresolved);
 end if;
 update ebay_offer_history_refresh set successful_day=case when p_success then r.attempted_day else successful_day end,
  status=case when p_success then 'fresh' else 'unresolved' end,completed_at=now(),lease_until=null,owner=null,
  error_category=case when p_success then null else left(coalesce(p_error,'offer_history_failed'),100) end where app_key=p_app;
 return jsonb_build_object('status',case when p_success then 'fresh' else 'unresolved' end,
  'reason',case when p_success then null else coalesce(p_error,'offer_history_failed') end,
  'retry_at',((r.attempted_day+1)::timestamp at time zone 'America/Los_Angeles'));
end $$;
revoke all on function public.ebay_offer_history_claim(text,uuid) from public,anon,authenticated;
revoke all on function public.ebay_offer_history_finish(text,uuid,boolean,jsonb,jsonb,text) from public,anon,authenticated;
grant execute on function public.ebay_offer_history_claim(text,uuid) to service_role;
grant execute on function public.ebay_offer_history_finish(text,uuid,boolean,jsonb,jsonb,text) to service_role;

create function public.ebay_catalog_detail_backlog() returns bigint
language sql stable security invoker set search_path=public as $$
 select count(*) from sourcing_catalog_listing_work w
 join sourcing_coverage_cycle_items i on i.cycle_item_id=w.cycle_item_id
 join sourcing_coverage_cycles c on c.coverage_cycle_id=i.coverage_cycle_id
 where c.status='active' and w.status='pending' and (w.next_retry_at is null or w.next_retry_at<=now())
 and w.diagnostics->>'classification' is distinct from 'ready_for_scoring'
 and w.diagnostics->>'classification' is distinct from 'offer_history_pending'
 and w.diagnostics->>'origin_review' is null
$$;
revoke all on function public.ebay_catalog_detail_backlog() from public,anon,authenticated;
grant execute on function public.ebay_catalog_detail_backlog() to service_role;

create or replace function public.ebay_quota_admit(p_app text,p_resource text,p_job text,p_operation text,p_priority text,p_peek boolean default false)
returns jsonb language plpgsql security invoker set search_path=public as $$
declare q ebay_api_resource_limits; policy ebay_api_quota_policy; floor_calls bigint:=0; class_used bigint; class_cap bigint; detail_backlog bigint;
begin
 insert into ebay_api_resource_limits(app_key,resource) values(p_app,p_resource) on conflict do nothing;
 select * into q from ebay_api_resource_limits where app_key=p_app and resource=p_resource for update;
 if q.blocked_until>now() then return jsonb_build_object('allowed',false,'retry_at',q.blocked_until,'reason',q.reason);end if;
 if q.refresh_until>now() then return jsonb_build_object('allowed',false,'retry_at',q.refresh_until,'reason','quota_refresh_in_progress');end if;
 if q.observed_at is null or q.reset_at<=now() or q.observed_at<now()-interval '5 minutes' then
  update ebay_api_resource_limits set refresh_until=now()+interval '45 seconds' where app_key=p_app and resource=p_resource;
  return jsonb_build_object('refresh',true);
 end if;
 if q.remaining<=0 then return jsonb_build_object('allowed',false,'retry_at',q.reset_at,'reason','daily_quota_exhausted');end if;
 select * into policy from ebay_api_quota_policy where resource=p_resource;
 if found and p_priority<>'essential' then
  -- Preserve essential headroom and Browse discovery independently of enrichment.
  floor_calls:=coalesce(policy.essential_calls,ceil(q.quota_limit*policy.essential_percent/100.0));
  if p_resource='buy.browse' and p_operation<>'search' then floor_calls:=floor_calls+ceil(q.quota_limit*policy.discovery_percent/100.0);end if;
  if q.remaining<=floor_calls then return jsonb_build_object('allowed',false,'retry_at',q.reset_at,'reason','protected_operational_capacity');end if;
  -- When an import is outstanding, neither sourcing class can consume the other's
  -- share. Unused allocations are released when the saved import finishes.
  if p_priority in ('manual','catalog','background') and exists(
   select 1 from sourcing_flipmine_runs where status in ('running','paused')) then
   select coalesce(sum(attempts),0) into class_used from ebay_api_usage
   where app_key=p_app and resource=p_resource and day=(now() at time zone 'America/Los_Angeles')::date
    and (case when p_priority='manual' then job_name='import_flipmine.py' else job_name<>'import_flipmine.py' and job_name not like 'essential:%' end);
   class_cap:=floor((q.quota_limit-coalesce(policy.essential_calls,ceil(q.quota_limit*policy.essential_percent/100.0))) *
     (case when p_priority='manual' then policy.sourcing_share_percent else 100-policy.sourcing_share_percent end)/100.0);
   if class_used>=class_cap then return jsonb_build_object('allowed',false,'retry_at',q.reset_at,'reason','sourcing_fair_share_reached');end if;
  end if;
 end if;
 if p_resource='buy.browse' and p_operation='search' and p_priority<>'essential' then
  -- Dynamic work headroom, not a fixed discovery pool. Saved detail work drains
  -- before additional searches. Every real request still reserves atomically.
  detail_backlog:=ebay_catalog_detail_backlog();
  if q.remaining-floor_calls<=greatest(detail_backlog,1) then
   return jsonb_build_object('allowed',false,'retry_at',now()+interval '5 minutes','reason','enrichment_headroom');
  end if;
 end if;
 if p_peek then return jsonb_build_object('allowed',true,'remaining',q.remaining,'reset',q.reset_at,'protected',floor_calls);end if;
 update ebay_api_resource_limits set remaining=remaining-1,calls_used=calls_used+1 where app_key=p_app and resource=p_resource;
 insert into ebay_api_usage values(p_app,p_resource,left(p_job,150),(now() at time zone 'America/Los_Angeles')::date,1)
 on conflict(app_key,resource,job_name,day) do update set attempts=ebay_api_usage.attempts+1;
 perform ebay_api_event(p_app,p_resource,p_job,p_operation);
 delete from ebay_listing_detail_cache where ctid in(select ctid from ebay_listing_detail_cache where app_key=p_app and expires_at<now() order by expires_at limit 10);
 return jsonb_build_object('allowed',true,'remaining',q.remaining-1,'reset',q.reset_at,'protected',floor_calls);
end $$;

