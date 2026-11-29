-- Terminal evidence reviews are not successful coverage, but must not prevent
-- future normal discovery passes. Historical review rows remain intact.
create index sourcing_catalog_review_lookup
 on public.sourcing_catalog_listing_work(asin,status)
 where status='review';

create function public.catalog_close_review_cycle(p_owner uuid,p_cycle uuid)
returns boolean language plpgsql security invoker set search_path=public as $$
declare c sourcing_coverage_cycles; reviews integer;
begin
 perform 1 from sourcing_catalog_lease where singleton and owner=p_owner and expires_at>now() for update;
 if not found then raise exception 'Catalog executor lease lost';end if;
 select * into strict c from sourcing_coverage_cycles where coverage_cycle_id=p_cycle for update;
 if c.status<>'active' then return false;end if;
 if exists(select 1 from sourcing_coverage_cycle_items i where i.coverage_cycle_id=p_cycle
   and (i.processing_status in ('pending','retryable_failed','searching')
    or (i.processing_status='paused' and (i.discovery_completed_at is null
      or not exists(select 1 from sourcing_catalog_listing_work w where w.cycle_item_id=i.cycle_item_id and w.status='review')))))
 then return false;end if;
 if exists(select 1 from sourcing_catalog_listing_work w join sourcing_coverage_cycle_items i using(cycle_item_id)
   where i.coverage_cycle_id=p_cycle and w.status='pending') then return false;end if;
 select count(*) into reviews from sourcing_catalog_listing_work w join sourcing_coverage_cycle_items i using(cycle_item_id)
  where i.coverage_cycle_id=p_cycle and w.status='review';
 if reviews=0 then return false;end if;
 update sourcing_coverage_cycles set status='failed',completed_at=now(),updated_at=now(),
  last_stop_reason='terminal_listing_review',raw_metrics_json=raw_metrics_json||
    jsonb_build_object('terminal_review_count',reviews,'closed_incomplete_at',now())
 where coverage_cycle_id=p_cycle;
 return true;
end $$;
revoke all on function public.catalog_close_review_cycle(uuid,uuid) from public,anon,authenticated;
grant execute on function public.catalog_close_review_cycle(uuid,uuid) to service_role;

-- Only changed current textual/commercial evidence can reopen an automatic
-- review in a new discovery pass. No opportunity or manual decision is changed.
create function public.catalog_reopen_review(p_owner uuid,p_cycle_item uuid,p_item text,
 p_summary jsonb,p_query text,p_fingerprint text,p_scope text)
returns boolean language plpgsql security invoker set search_path=public as $$
begin
 perform 1 from sourcing_catalog_lease where singleton and owner=p_owner and expires_at>now() for update;
 if not found then raise exception 'Catalog executor lease lost';end if;
 if p_summary->>'itemId' is distinct from p_item then raise exception 'Listing identity mismatch';end if;
 update sourcing_catalog_listing_work set status='pending',summary_json=p_summary,query=p_query,
  attempts=0,next_retry_at=null,last_attempt_at=null,updated_at=now(),diagnostics=jsonb_build_object(
   'classification','new_material_evidence','prior_review',diagnostics->'origin_review',
   'review_fingerprint',p_fingerprint,'review_scope',p_scope,'evidence_attempts',0)
 where cycle_item_id=p_cycle_item and ebay_item_id=p_item and status='review'
  and diagnostics->>'review_scope'=p_scope
  and diagnostics->>'review_fingerprint' is distinct from p_fingerprint;
 return found;
end $$;
revoke all on function public.catalog_reopen_review(uuid,uuid,text,jsonb,text,text,text) from public,anon,authenticated;
grant execute on function public.catalog_reopen_review(uuid,uuid,text,jsonb,text,text,text) to service_role;
