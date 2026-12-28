-- REVIEW DRAFT: saved December 25 snapshot only. No Amazon request or price write.
-- Default ROLLBACK makes this a rehearsal, not an applied recovery.
-- After explicit approval, change only the final ROLLBACK to COMMIT.
-- Preserve snapshot identity, captured_at, raw JSON and every non-age column.
-- Also restore null age evidence for exactly 956 all-blank source rows.
begin;

do $recovery$
declare
  v_count integer;
  v_units integer;
  v_changed integer;
begin
  -- Exact IDs and raw hashes captured during the read-only reconciliation.
  create temporary table age_recovery_manifest (
    snapshot_id uuid primary key, recovered_units integer, raw_md5 text
  ) on commit drop;
  insert into age_recovery_manifest values
    ('db13d5bd-3c9e-4401-9812-b86ff1fc8af7'::uuid, 10, '97a1588bb683f0bdcfb3898b8265a85a'),
    ('9bbe0a41-35ec-477f-b48f-dc457dae1098'::uuid, 1, '70abd8d958dc69e206058f841bc4f169'),
    ('03ccf899-78bf-446d-bce0-a36be035bc56'::uuid, 1, '1198aedd81ef678c081e83a1cc79c349'),
    ('407cc766-7843-4390-b55e-7cf6c020cead'::uuid, 10, '95b0fb0f783498c8655f02866933c526'),
    ('5ba6cf97-2826-495e-a52d-e83046345ff4'::uuid, 4, '7fdb02d39306b86308be26f33da5b34b'),
    ('7c495b3f-29f5-49c8-9286-0d54e3b4192c'::uuid, 4, '8cda0b79290c95f3813bb373e2463d77'),
    ('0ec2225d-4562-447e-a0f4-e78700f2956a'::uuid, 17, 'da182704f232d9e1894f766ea8d8b267'),
    ('b447ccb6-d9e7-4b72-937c-77e203d6fc2d'::uuid, 3, '5ae2aa9a49d26b796e415b821ef225d7'),
    ('af3ed7c0-9103-4caf-a29f-22fefef48534'::uuid, 3, '00a2495d604c0d19b162b01e3e4e6fe2'),
    ('5df3258e-6e93-481b-baad-9752d9e4ff2c'::uuid, 2, '0e1810e5e6c2198b6f96e1ff0ff44bb5');

  perform 1 from public.amazon_inventory_planning_snapshots s
    join age_recovery_manifest m on m.snapshot_id = s.amazon_inventory_planning_snapshot_id
    for update of s;

  select count(*), sum(m.recovered_units) into v_count, v_units
  from public.amazon_inventory_planning_snapshots s
  join age_recovery_manifest m on m.snapshot_id = s.amazon_inventory_planning_snapshot_id
  where s.amazon_report_run_id = 'dfa3bb43-3560-47b4-8d7b-c3a853a78e71'
    and s.marketplace_id = 'ATVPDKIKX0DER' and s.snapshot_date = '2026-12-25'
    and s.inv_age_365_plus_days = 0
    and md5(s.raw_planning_json::text) = m.raw_md5
    and s.raw_planning_json->>'inv-age-366-to-455-days' ~ '^[0-9]+$'
    and s.raw_planning_json->>'inv-age-456-plus-days' ~ '^[0-9]+$'
    and (s.raw_planning_json->>'inv-age-366-to-455-days')::integer
      + (s.raw_planning_json->>'inv-age-456-plus-days')::integer = m.recovered_units;

  if v_count <> 10 or v_units <> 55 then
    raise exception 'Age recovery precondition failed: rows %, units %; expected 10/55. Reconcile again, do not force.', v_count, v_units;
  end if;

  update public.amazon_inventory_planning_snapshots s
    set inv_age_365_plus_days = m.recovered_units
  from age_recovery_manifest m
  where s.amazon_inventory_planning_snapshot_id = m.snapshot_id;
  get diagnostics v_changed = row_count;
  if v_changed <> 10 then
    raise exception 'Unexpected age recovery update count: %', v_changed;
  end if;

  -- The same report has 956 rows whose six source age cells are all blank.
  -- Preserve uncertainty instead of retaining the old importer's false zeroes.
  create temporary table age_unknown_manifest on commit drop as
  select s.amazon_inventory_planning_snapshot_id
  from public.amazon_inventory_planning_snapshots s
  where s.amazon_report_run_id = 'dfa3bb43-3560-47b4-8d7b-c3a853a78e71'
    and s.marketplace_id = 'ATVPDKIKX0DER' and s.snapshot_date = '2026-12-25'
    and s.inv_age_0_to_90_days = 0 and s.inv_age_91_to_180_days = 0
    and s.inv_age_181_to_270_days = 0 and s.inv_age_271_to_365_days = 0
    and s.inv_age_365_plus_days = 0
    and not exists (
      select 1 from unnest(array['inv-age-0-to-90-days','inv-age-91-to-180-days',
        'inv-age-181-to-270-days','inv-age-271-to-365-days',
        'inv-age-366-to-455-days','inv-age-456-plus-days','inv-age-365-plus-days']) k
      where nullif(btrim(s.raw_planning_json->>k),'') is not null
    ) for update of s;
  select count(*) into v_count from age_unknown_manifest;
  if v_count <> 956 then
    raise exception 'Unknown-age recovery expected 956 rows, found %; reconcile again.', v_count;
  end if;
  update public.amazon_inventory_planning_snapshots s
    set inv_age_0_to_90_days = null, inv_age_91_to_180_days = null,
        inv_age_181_to_270_days = null, inv_age_271_to_365_days = null,
        inv_age_365_plus_days = null
  from age_unknown_manifest m
  where s.amazon_inventory_planning_snapshot_id = m.amazon_inventory_planning_snapshot_id;
  get diagnostics v_changed = row_count;
  if v_changed <> 956 then
    raise exception 'Unexpected unknown-age update count: %', v_changed;
  end if;
end;
$recovery$;

select seller_sku, inv_age_365_plus_days
from public.amazon_inventory_planning_snapshots
where amazon_report_run_id = 'dfa3bb43-3560-47b4-8d7b-c3a853a78e71'
  and inv_age_365_plus_days > 0
order by seller_sku;

rollback;
