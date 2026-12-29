-- Owner-approved estimates are valuation evidence, never acquisitions or sales COGS.
create function public.mbop_owner_estimate_state(s jsonb) returns jsonb language sql immutable as $$
 select coalesce(jsonb_object_agg(key,value),'{}'::jsonb) || jsonb_build_object('provider_last_updated',s#>'{raw_inventory_json,lastUpdatedTime}')
 from jsonb_each(s) where key in ('marketplace_id','seller_sku','asin','fnsku','condition') or key like '%\_quantity' escape '\';
$$;
create function public.mbop_owner_estimate_cost_hash(sku text,a text) returns text language sql stable security invoker set search_path=public as $$
 select md5(coalesce(jsonb_agg(to_jsonb(c) order by c.amazon_inventory_cogs_layer_id)::text,'[]')) from amazon_inventory_cogs_layers c where c.active and c.seller_sku=sku and c.asin=a;
$$;
create table public.amazon_owner_inventory_estimates(
 estimate_id uuid primary key default gen_random_uuid(),
 approval_reference text not null, approved_at timestamptz not null,
 snapshot_id uuid not null references amazon_fba_inventory_snapshots(amazon_fba_inventory_snapshot_id),
 snapshot_at timestamptz not null, marketplace_id text not null check(marketplace_id='ATVPDKIKX0DER'),
 seller_sku text not null,asin text not null,fnsku text not null,observed_condition text not null,
 quantity integer not null check(quantity>0),total_cost numeric(14,2) not null check(total_cost>0),currency text not null check(currency='USD'),
 basis text not null check(basis='owner_approved_provisional_estimate'),
 approved_state jsonb not null,prior_cost_evidence_hash text not null check(prior_cost_evidence_hash ~ '^[0-9a-f]{32}$'),
 provenance jsonb not null,evidence_sha256 text not null unique check(evidence_sha256 ~ '^[0-9a-f]{64}$'),
 created_at timestamptz not null default now(), unique(approval_reference,marketplace_id,seller_sku,asin,fnsku), unique(snapshot_id,seller_sku,asin,fnsku)
);
create function public.mbop_guard_owner_inventory_estimate() returns trigger language plpgsql security invoker set search_path=public as $$
declare s record;
begin
 if TG_OP<>'INSERT' then raise exception 'Owner approval evidence is immutable';end if;
 perform pg_advisory_xact_lock(hashtext('owner_inventory_estimate'));
 select * into strict s from amazon_fba_inventory_snapshots where amazon_fba_inventory_snapshot_id=new.snapshot_id;
 if new.snapshot_at is distinct from s.captured_at or s.captured_at<>(select max(captured_at) from amazon_fba_inventory_snapshots) or s.marketplace_id is distinct from new.marketplace_id or s.seller_sku is distinct from new.seller_sku or s.asin is distinct from new.asin or s.fnsku is distinct from new.fnsku or s.condition is distinct from new.observed_condition or s.total_quantity is distinct from new.quantity or new.approved_state is distinct from mbop_owner_estimate_state(to_jsonb(s)) then raise exception 'Approved cohort identity quantity or state changed';end if;
 if exists(select 1 from amazon_owner_inventory_estimates e where e.marketplace_id=new.marketplace_id and e.seller_sku=new.seller_sku and e.asin=new.asin and e.fnsku=new.fnsku and not exists(select 1 from amazon_owner_inventory_estimate_invalidations i where i.estimate_id=e.estimate_id)) then raise exception 'Existing approval requires reviewed supersession';end if;
 if new.approved_at<new.snapshot_at or new.approved_at>now() or length(new.approval_reference)<8 or new.provenance->>'owner_statement' is distinct from 'Yes, apply the estimates' or new.provenance->>'classification' is distinct from 'owner_approved_provisional_estimate' or coalesce(new.provenance->>'decision_csv_sha256','')!~'^[0-9a-f]{64}$' or coalesce(new.provenance->>'rationale','')='' or (new.provenance#>>'{approved_line,quantity}')::integer is distinct from new.quantity or (new.provenance#>>'{approved_line,total_cost}')::numeric is distinct from new.total_cost or new.provenance#>>'{approved_line,seller_sku}' is distinct from new.seller_sku then raise exception 'Exact owner approval provenance required';end if;
 if new.prior_cost_evidence_hash is distinct from mbop_owner_estimate_cost_hash(new.seller_sku,new.asin) then raise exception 'Prior cost evidence changed';end if;
 if exists(select 1 from amazon_inventory_cogs_layers c where c.active and c.seller_sku=new.seller_sku and c.asin=new.asin and c.snapshot_captured_at=new.snapshot_at) or exists(select 1 from vw_qualified_fifo_valuation_evidence v where v.seller_sku=new.seller_sku and v.asin=new.asin and v.snapshot_at=new.snapshot_at and v.current_source_valid and not v.current_physical_overlap) then raise exception 'Current recorded or qualified cost overlap';end if;
 return new;
end$$;
create trigger mbop_owner_estimate_guard before insert or update or delete on amazon_owner_inventory_estimates for each row execute function mbop_guard_owner_inventory_estimate();
create table public.amazon_owner_inventory_estimate_invalidations(
 estimate_id uuid primary key references amazon_owner_inventory_estimates(estimate_id),reason text not null check(length(reason)>5),evidence_sha256 text not null check(evidence_sha256 ~ '^[0-9a-f]{64}$'),created_at timestamptz not null default now()
);
create function public.mbop_guard_owner_estimate_invalidation() returns trigger language plpgsql as $$begin if TG_OP<>'INSERT' then raise exception 'Cohort invalidations are immutable';end if;return new;end$$;
create trigger mbop_owner_estimate_invalidation_guard before update or delete on amazon_owner_inventory_estimate_invalidations for each row execute function mbop_guard_owner_estimate_invalidation();
create view public.vw_owner_inventory_estimate_evidence with(security_invoker=true) as
select e.*,s.captured_at as current_snapshot_at,
 (s.amazon_fba_inventory_snapshot_id is not null and s.total_quantity=e.quantity and mbop_owner_estimate_state(to_jsonb(s))=e.approved_state and (select count(*) from amazon_fba_inventory_snapshots z where z.captured_at=s.captured_at and z.marketplace_id=e.marketplace_id and z.seller_sku=e.seller_sku and z.asin=e.asin and z.fnsku=e.fnsku)=1) as current_cohort_matches,
 mbop_owner_estimate_cost_hash(e.seller_sku,e.asin)=e.prior_cost_evidence_hash as prior_cost_evidence_unchanged,
 exists(select 1 from amazon_owner_inventory_estimate_invalidations i where i.estimate_id=e.estimate_id) as known_cohort_change,
 exists(select 1 from amazon_inventory_cogs_layers c where c.active and c.seller_sku=e.seller_sku and c.asin=e.asin and c.snapshot_captured_at=s.captured_at) or exists(select 1 from vw_qualified_fifo_valuation_evidence v where v.seller_sku=e.seller_sku and v.asin=e.asin and v.snapshot_at=s.captured_at and v.current_source_valid and not v.current_physical_overlap) as current_cost_overlap
from amazon_owner_inventory_estimates e left join amazon_fba_inventory_snapshots s on s.captured_at=(select max(captured_at) from amazon_fba_inventory_snapshots) and s.marketplace_id=e.marketplace_id and s.seller_sku=e.seller_sku and s.asin=e.asin and s.fnsku=e.fnsku;
alter table amazon_owner_inventory_estimates enable row level security;
alter table amazon_owner_inventory_estimate_invalidations enable row level security;
revoke all on amazon_owner_inventory_estimates,amazon_owner_inventory_estimate_invalidations,vw_owner_inventory_estimate_evidence from public,anon,authenticated;
grant select,insert on amazon_owner_inventory_estimates,amazon_owner_inventory_estimate_invalidations to service_role;
grant select on vw_owner_inventory_estimate_evidence to service_role;
revoke all on function mbop_guard_owner_inventory_estimate(),mbop_guard_owner_estimate_invalidation(),mbop_owner_estimate_state(jsonb),mbop_owner_estimate_cost_hash(text,text) from public,anon,authenticated;
grant execute on function mbop_owner_estimate_state(jsonb),mbop_owner_estimate_cost_hash(text,text) to service_role;
