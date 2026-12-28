create table public.amazon_inventorylab_remaining_evidence (
 report_sha256 text not null check(report_sha256 ~ '^[0-9a-f]{64}$'),seller_sku text not null,asin text not null,
 provider_exported_at timestamptz not null,snapshot_at timestamptz not null,snapshot_quantity integer not null check(snapshot_quantity>=0),provider_quantity integer not null check(provider_quantity>=0),provider_net_quantity integer not null,reported_value numeric check(reported_value>=0),
 match_status text not null check(match_status in ('matched','quantity_mismatch','provider_only','source_conflict')),homogeneous_positive boolean not null,verified_zero boolean not null default false,evidence jsonb not null,
 primary key(report_sha256,seller_sku,asin),
 check(match_status<>'source_conflict' or (reported_value is null and evidence ? 'negative_remaining_rows')),
 check(not homogeneous_positive or (provider_quantity>0 and reported_value is not null and reported_value>0)),
 check(match_status<>'provider_only' or (snapshot_quantity=0 and provider_quantity>0)),
 check(match_status<>'quantity_mismatch' or snapshot_quantity<>provider_quantity),
 check(match_status<>'matched' or (snapshot_quantity=provider_quantity and provider_net_quantity=provider_quantity and snapshot_quantity>0)),
 check(not verified_zero or (reported_value is not null and reported_value=0 and evidence ? 'zero_provenance')));
 alter table public.amazon_inventorylab_remaining_evidence enable row level security;
 revoke all on public.amazon_inventorylab_remaining_evidence from public,anon,authenticated;
 grant select,insert on public.amazon_inventorylab_remaining_evidence to service_role;
 create view public.vw_inventorylab_remaining_evidence with(security_invoker=true) as
 select e.*,e.snapshot_at=(select max(captured_at) from public.amazon_fba_inventory_snapshots) as snapshot_is_latest,
 'Provider-reported remaining value only; physical lot/state allocation and currency not certified'::text evidence_status
 from public.amazon_inventorylab_remaining_evidence e where e.report_sha256=(select report_sha256 from public.amazon_inventorylab_remaining_evidence order by provider_exported_at desc,report_sha256 desc limit 1);
 revoke all on public.vw_inventorylab_remaining_evidence from public,anon,authenticated;
 grant select on public.vw_inventorylab_remaining_evidence to service_role;
