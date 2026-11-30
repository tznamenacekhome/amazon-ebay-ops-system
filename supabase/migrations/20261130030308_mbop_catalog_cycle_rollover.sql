-- Discovery passes may close with retained listing exceptions. Full success
-- still requires every listing to finish normal evaluation and persistence.
alter table public.sourcing_coverage_cycles drop constraint sourcing_coverage_cycles_status_check;
alter table public.sourcing_coverage_cycles add constraint sourcing_coverage_cycles_status_check
 check(status in ('active','completed','completed_with_exceptions','failed'));
create index sourcing_catalog_work_origin on public.sourcing_catalog_listing_work((diagnostics->>'origin_review'))
 where diagnostics ? 'origin_review';
create index sourcing_catalog_unresolved_lookup on public.sourcing_catalog_listing_work(asin,status)
 where status<>'resolved';
create or replace function public.catalog_cycle_refresh(p_cycle uuid)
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
  completion_percentage=case when x.total>0 then least(case when x.remaining>0 then 99.99 else 100 end,round(100.0*x.searched/x.total,2)) else 0 end,
  status=case when x.total>0 and x.remaining=0 and o.n=0 then 'completed' when c.status='completed' then 'failed' else c.status end,
  completed_at=case when x.total>0 and x.remaining=0 and o.n=0 then coalesce(c.completed_at,now()) else c.completed_at end,
  updated_at=now()
 from counts x,outstanding o where c.coverage_cycle_id=p_cycle returning c.* into result;
 return to_jsonb(result);
end $$;

create or replace function public.catalog_listing_checkpoint(p_owner uuid,p_cycle_item uuid,p_item text,p_values jsonb)
returns jsonb language plpgsql security invoker set search_path=public as $$
declare result sourcing_catalog_listing_work; item sourcing_coverage_cycle_items; anchor text; affected uuid;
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
  attempts=case when p_values->>'reset_attempts'='true' then 0 else attempts end+case when p_values->>'attempt'='true' then 1 else 0 end,
  last_attempt_at=case when p_values->>'attempt'='true' then now() else last_attempt_at end,
  next_retry_at=case when p_values ? 'next_retry_at' then (p_values->>'next_retry_at')::timestamptz else next_retry_at end,
  diagnostics=jsonb_strip_nulls(jsonb_build_object('review_scope',diagnostics->'review_scope','review_fingerprint',diagnostics->'review_fingerprint'))||coalesce(p_values->'diagnostics',diagnostics)||case when diagnostics ? 'origin_review' then jsonb_build_object('origin_review',diagnostics->'origin_review') else '{}'::jsonb end,
  summary_json=case when p_values->>'status'='resolved' then '{}'::jsonb when p_values->>'replace_summary'='true' then p_values->'summary_json' else summary_json end,updated_at=now()
 where cycle_item_id=p_cycle_item and ebay_item_id=p_item returning * into strict result;
 -- Every carried row refers to one retained original checkpoint. Updating one
 -- observation updates its automatic recovery state everywhere, without deleting
 -- provenance rows or touching opportunities/manual actions. The lease serializes
 -- writers; the lookup index keeps this bounded to one listing lineage.
 anchor:=coalesce(result.diagnostics->>'origin_review',p_cycle_item::text||':'||p_item);
 update sourcing_catalog_listing_work w set status=result.status,attempts=result.attempts,
  last_attempt_at=result.last_attempt_at,next_retry_at=result.next_retry_at,summary_json=result.summary_json,
  diagnostics=(result.diagnostics-'origin_review')||case when w.cycle_item_id::text||':'||w.ebay_item_id=anchor
   then '{}'::jsonb else jsonb_build_object('origin_review',anchor) end,updated_at=now()
 where w.ebay_item_id=p_item and w.asin=result.asin and w.cycle_item_id<>p_cycle_item
  and (w.cycle_item_id=split_part(anchor,':',1)::uuid or w.diagnostics->>'origin_review'=anchor);
 if result.status='resolved' then
  for affected in
   update sourcing_coverage_cycle_items i set processing_status='searched',next_retry_at=null,last_error=null,updated_at=now()
    where i.processing_status='paused' and i.discovery_completed_at is not null
     and exists(select 1 from sourcing_catalog_listing_work w where w.cycle_item_id=i.cycle_item_id
       and w.ebay_item_id=p_item and (w.cycle_item_id=split_part(anchor,':',1)::uuid or w.diagnostics->>'origin_review'=anchor))
     and not exists(select 1 from sourcing_catalog_listing_work w where w.cycle_item_id=i.cycle_item_id and w.status<>'resolved')
    returning i.coverage_cycle_id
  loop perform catalog_cycle_refresh(affected);end loop;
 end if;
 return to_jsonb(result);
end $$;


create or replace function public.catalog_close_review_cycle(p_owner uuid,p_cycle uuid)
returns boolean language plpgsql security invoker set search_path=public as $$
declare c sourcing_coverage_cycles; reviews integer; deferred integer;
begin
 perform 1 from sourcing_catalog_lease where singleton and owner=p_owner and expires_at>now() for update;
 if not found then raise exception 'Catalog executor lease lost';end if;
 select * into strict c from sourcing_coverage_cycles where coverage_cycle_id=p_cycle for update;
 if c.status<>'active' then return false;end if;
 -- Never close unfinished discovery, in-flight work or unacknowledged scoring.
 if exists(select 1 from sourcing_coverage_cycle_items i where i.coverage_cycle_id=p_cycle
  and (i.processing_status in ('pending','retryable_failed','searching') or
   (i.processing_status='paused' and (i.discovery_completed_at is null or not exists(
     select 1 from sourcing_catalog_listing_work w where w.cycle_item_id=i.cycle_item_id and w.status<>'resolved')))))
 then return false;end if;
 if exists(select 1 from sourcing_catalog_listing_work w join sourcing_coverage_cycle_items i using(cycle_item_id)
  where i.coverage_cycle_id=p_cycle and w.status='pending' and
   (w.next_retry_at is null or w.next_retry_at<=now() or w.diagnostics->>'classification'='ready_for_scoring'
    or w.diagnostics->>'classification'='systemic')) then return false;end if;
 select count(*) filter(where w.status='review'),count(*) filter(where w.status='pending') into reviews,deferred
  from sourcing_catalog_listing_work w join sourcing_coverage_cycle_items i using(cycle_item_id)
  where i.coverage_cycle_id=p_cycle;
 if reviews+deferred=0 then return false;end if;
 perform catalog_cycle_refresh(p_cycle);
 update sourcing_coverage_cycles set status='completed_with_exceptions',completed_at=now(),updated_at=now(),
  last_stop_reason='listing_exceptions_retained',raw_metrics_json=raw_metrics_json||jsonb_build_object(
   'terminal_review_count',reviews,'deferred_listing_count',deferred,'closed_incomplete_at',now())
 where coverage_cycle_id=p_cycle;
 return true;
end $$;

create function public.catalog_carry_listing_work(p_owner uuid,p_source uuid,p_target uuid,p_item text,p_scope text)
returns jsonb language plpgsql security invoker set search_path=public as $$
declare source sourcing_catalog_listing_work; target sourcing_coverage_cycle_items; result sourcing_catalog_listing_work;
begin
 perform 1 from sourcing_catalog_lease where singleton and owner=p_owner and expires_at>now() for update;
 if not found then raise exception 'Catalog executor lease lost';end if;
 select * into strict source from sourcing_catalog_listing_work where cycle_item_id=p_source and ebay_item_id=p_item;
 select * into strict target from sourcing_coverage_cycle_items where cycle_item_id=p_target for update;
 if source.asin<>target.asin or source.diagnostics->>'review_scope' is distinct from p_scope
  or source.status='resolved' then raise exception 'Invalid retained listing scope';end if;
 insert into sourcing_catalog_listing_work(cycle_item_id,ebay_item_id,asin,query,summary_json,status,attempts,
  next_retry_at,last_attempt_at,diagnostics)
 values(p_target,p_item,source.asin,source.query,source.summary_json,source.status,source.attempts,
  source.next_retry_at,source.last_attempt_at,source.diagnostics||case when p_source=p_target then '{}'::jsonb
   else jsonb_build_object('origin_review',coalesce(source.diagnostics->>'origin_review',p_source::text||':'||p_item)) end)
 on conflict(cycle_item_id,ebay_item_id) do nothing;
 select * into strict result from sourcing_catalog_listing_work where cycle_item_id=p_target and ebay_item_id=p_item;
 return to_jsonb(result);
end $$;

create or replace function public.catalog_reopen_review(p_owner uuid,p_cycle_item uuid,p_item text,
 p_summary jsonb,p_query text,p_fingerprint text,p_scope text)
returns boolean language plpgsql security invoker set search_path=public as $$
declare previous sourcing_catalog_listing_work;
begin
 perform 1 from sourcing_catalog_lease where singleton and owner=p_owner and expires_at>now() for update;
 if not found then raise exception 'Catalog executor lease lost';end if;
 if p_summary->>'itemId' is distinct from p_item then raise exception 'Listing identity mismatch';end if;
 select * into previous from sourcing_catalog_listing_work where cycle_item_id=p_cycle_item and ebay_item_id=p_item;
 if previous.status is distinct from 'review' or previous.diagnostics->>'review_scope' is distinct from p_scope
  or previous.diagnostics->>'review_fingerprint' is not distinct from p_fingerprint then return false;end if;
 perform catalog_listing_checkpoint(p_owner,p_cycle_item,p_item,jsonb_build_object('status','pending',
  'summary_json',p_summary,'query',p_query,'replace_summary',true,'reset_attempts',true,'next_retry_at',null,
  'diagnostics',jsonb_build_object('classification','new_material_evidence','review_fingerprint',p_fingerprint,
    'review_scope',p_scope,'evidence_attempts',0)));
 return true;
end $$;

create function public.catalog_unresolved_summary()
returns jsonb language sql stable security invoker set search_path=public as $$
 select jsonb_build_object('review',count(*) filter(where status='review'),
  'deferred',count(*) filter(where status='pending' and next_retry_at>now()),
  'due',count(*) filter(where status='pending' and (next_retry_at is null or next_retry_at<=now())),
  'total',count(*),'next_retry_at',min(next_retry_at) filter(where status='pending'))
 from sourcing_catalog_listing_work where status<>'resolved' and not(diagnostics ? 'origin_review');
$$;
revoke all on function public.catalog_carry_listing_work(uuid,uuid,uuid,text,text),public.catalog_unresolved_summary() from public,anon,authenticated;
grant execute on function public.catalog_carry_listing_work(uuid,uuid,uuid,text,text),public.catalog_unresolved_summary() to service_role;
