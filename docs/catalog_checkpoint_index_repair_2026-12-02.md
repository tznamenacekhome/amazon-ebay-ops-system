# Catalog checkpoint index repair — December 2, 2026

The operator approved the production index repair and catalog restart. Applied
only `20261202213030_mbop_sourcing_opportunities_run_seed_lookup.sql` through the
canonical MBOP Supabase CLI migration workflow. No application deployment or
matching/purchasing-policy change was needed. Runtime remains worker195.

## Confirmed cause

`integrations/sourcing_catalog_recovery.py::acknowledge_scored` reads persisted
opportunities for the current sourcing run and seed chunk, testing the
`matching_diagnostics_json->offer_history_pending` field before acknowledging
normal opportunity persistence. This safeguard must remain intact: unfinished
offer verification cannot be silently treated as successful completion.

The production table had indexes on ASIN, eBay item ID, status, candidate/ASIN and
its primary key, but none supporting the run/seed lookup. The query plan used a
parallel sequential scan over approximately 202,024 opportunity rows. The heap
was approximately 106 MB and the complete relation approximately 2.41 GB including
indexes/TOAST. Reading JSON evidence while scanning unrelated history caused the
Data API request to exceed its statement timeout.

The December 2 scheduled failure's diagnostics identify HTTP500 after **8.113
seconds**, endpoint `/rest/v1/sourcing_opportunities`, caller `acknowledge_scored`,
offset0/limit500. The parent run recorded error57014 and `catalog_parent_failed`.
The preceding manual run and December 1 scheduled run recorded the same error.
Their failed receipts remain unchanged; persisted work and evaluation history
were not discarded. A failed parent's zero aggregate counters do not establish
that its child made no provider calls or persisted no opportunities.

## Applied repair

```sql
CREATE INDEX IF NOT EXISTS sourcing_opportunities_run_seed_lookup
    ON public.sourcing_opportunities (sourcing_run_id, seed_id, opportunity_id);
```

The migration sets a three-second lock timeout and 60-second execution timeout,
then resets both. It changes no rows, constraints, policies, grants, functions,
manual decisions or holds. No catalog executor held the lease and Flipmine had
completed before application. Fresh database capacity checks passed: about
12.9 GB filesystem headroom, 1.44 GB available memory, half the swap free and
PostgreSQL up. The new index is valid/ready and occupies **14,073,856 bytes**.

The linked project was verified as `froeucjkcepuhgwisped`. All **58** existing
shared migration entries matched before creation/application; the dry run had
only this migration pending. The complete ledger was reconciled again immediately
before `db push --linked --yes`. All **59** entries match afterward. No previous
or College Planner migration was modified, repaired or replayed.

## Verification

- Repeated the exact Data API query, including all50 real seed IDs, JSON predicate,
  ordering and500-row pagination, for both recent failed cohorts. Both succeeded:
  **0.170 seconds** and **0.126 seconds**, returning zero unresolved-offer rows.
  These were read-only checks; no synthetic production record was inserted.
- `EXPLAIN (ANALYZE, BUFFERS)` for the corresponding run-scoped query now uses
  **Bitmap Index Scan on sourcing_opportunities_run_seed_lookup**, visiting only
  the43 matching opportunity entries before the JSON test. Database execution
  was **4.823 ms**; that timing excludes the HTTP transport.
- These checks verify the production query/index repair. No application code
  changed, so no application build or unrelated matcher suite was run.

## Restart and preserved imports

Launched one unchanged `sourcing-catalog` schedule target at **1:33 p.m. PST**:

- Scheduler run: `9fffc6be-8c46-4283-b4f6-8ff4ba0b6502`.
- Task: `475536e891974190bdd8084967d4c040`.
- Definition: `mbop-scheduler-task:195`.
- Saved schedule configuration, networking, image, provider priorities and quota
  allocations remain unchanged. Browse250 and Trading500 reserves remain enforced.
- The group's Flipmine saved-checkpoint check succeeded; no pending work existed.

Sheet5 had independently completed all50 source rows before the repair: **35
duplicates/reused,14 excluded,1 evaluated**, zero pending/failed. Its persisted
presentation counts were **0 Buy List /7 Closest Excluded**. Older source tabs
and all original558 pairs remain intact. No tab was reimported or completed
candidate broadly reevaluated for this repair.

At **1:37:49 p.m. PST**, the live worker's previously failing acknowledgement
request returned **HTTP200 in0.096 seconds**. By **1:38 p.m.**, the parent had
acknowledged **50 ASINs as searched** and advanced to the next50 (`searching`),
with100 seed rows persisted. This verifies progress past the actual failure point,
not merely task startup. Child sourcing run:
`ffdbedb3-f933-44c8-92cd-8b3e21ddd611`.

Both provider ledgers increased as work proceeded. At the1:36:59 p.m. observation,
remaining capacity was Browse4940 /Trading4862, compared with4947 /4908 just before
the restart. These are shared ledger balances, including concurrent normal work,
not isolated per-run call totals. The run is continuing in the background; full
quota consumption and final evaluation/opportunity totals have not been verified.

The repair migration and this report remain uncommitted for review. Unrelated
working-tree changes, including the pending platform-policy diff and buyer OAuth
preparation, were preserved and were not deployed.
