-- MBOP pending release: retain proof of a buyer offer independently of its
-- amount, currency or outcome. No remote application while deployment is held.
create table public.sourcing_ebay_offer_presence (
 ebay_legacy_item_id text primary key check(ebay_legacy_item_id ~ '^[0-9]+$'),
 first_seen_at timestamptz not null default now(),
 last_seen_at timestamptz not null default now()
);
alter table public.sourcing_ebay_offer_presence enable row level security;
revoke all on public.sourcing_ebay_offer_presence from public,anon,authenticated;
grant select,insert,update on public.sourcing_ebay_offer_presence to service_role;
comment on table public.sourcing_ebay_offer_presence is 'Positive listing-level evidence from a complete GetMyeBayBuying BestOfferList response. No inferred amount, decline, pending state or absence of prior offers.';

create view public.vw_sourcing_prior_offer_presence with(security_invoker=true) as
 select ebay_legacy_item_id from public.sourcing_ebay_offer_presence
 union select ebay_legacy_item_id from public.sourcing_declined_ebay_offers
 union select ebay_legacy_item_id from public.sourcing_unresolved_ebay_offers;
revoke all on public.vw_sourcing_prior_offer_presence from public,anon,authenticated;
grant select on public.vw_sourcing_prior_offer_presence to service_role;

create function public.ebay_offer_history_finish_observed(p_app text,p_owner uuid,p_success boolean,
 p_declines jsonb,p_unresolved jsonb,p_error text,p_seen jsonb) returns jsonb
language plpgsql security invoker set search_path=public,pg_temp as $$
declare v_state jsonb;
begin
 -- The existing finish function owns the lease/day fences. All evidence writes
 -- and completion remain one transaction; a partial/failed download adds no IDs.
 v_state:=public.ebay_offer_history_finish(p_app,p_owner,p_success,p_declines,p_unresolved,p_error);
 if p_success then
   if jsonb_typeof(p_seen) is distinct from 'array' or jsonb_array_length(p_seen)>2000 then raise exception 'Invalid observed offer list'; end if;
   insert into public.sourcing_ebay_offer_presence(ebay_legacy_item_id)
   select distinct value->>'ebay_legacy_item_id' from jsonb_array_elements(p_seen)
   on conflict(ebay_legacy_item_id) do update set last_seen_at=now();
 end if;
 return v_state;
end $$;
revoke all on function public.ebay_offer_history_finish_observed(text,uuid,boolean,jsonb,jsonb,text,jsonb) from public,anon,authenticated;
grant execute on function public.ebay_offer_history_finish_observed(text,uuid,boolean,jsonb,jsonb,text,jsonb) to service_role;
create trigger sourcing_cache_changed after insert or update or delete on public.sourcing_ebay_offer_presence
for each statement execute function public.sourcing_bump_cache_version();
