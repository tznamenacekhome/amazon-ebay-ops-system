"""Run the unified daily MBOP sourcing coverage cycle."""

from __future__ import annotations

import argparse
import copy
import os
import datetime as dt
import subprocess
import sys
import time
import uuid
from pathlib import Path
from typing import Any

from sourcing_database_guard import wait_for_database, DatabasePressureError
from ebay_api_limits import browse_call_budget, fetch_browse_quota, quota_summary
from ebay_browse_budget import pending_import_reserve
from run_sourcing_workflow import (
    refresh_buyer_offer_history,
    clean_ebay_key,
    complete_batch,
    create_batch,
    fetch_ebay_search_summary,
    select_unbatched_open_opportunities,
    summarize_funnel,
    write_batch_items,
)
from sourcing_common import chunked, fetch_settings, get_supabase_client
from sourcing_coverage_cycle import (
    PRIORITY_CATALOG_REMAINING,
    PRIORITY_PURCHASED_NOT_SENT,
    PRIORITY_RECENTLY_SOLD,
    build_unified_priority_queue,
    clean_asin,
    dismiss_open_opportunities_for_restricted_asins,
    mark_restricted_cycle_items,
    merge_seed_provenance,
    refresh_cycle_metrics,
    paginate_cycle_items,
    seed_row_for_run,
)
from build_sourcing_seed_asins import fetch_fresh_restricted_asins


ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    args = parse_args()
    supabase = get_supabase_client()
    settings = fetch_settings(supabase)
    # Shared admission now balances saved imports across Browse and Trading;
    # reserving every pending import row exclusively in Browse would starve search.
    quota = fetch_browse_quota()
    quota_snapshot = quota_summary(quota)
    budget = browse_call_budget(quota, args.browse_quota_reserve)
    if args.max_api_calls is not None:
        budget = min(budget if budget is not None else args.max_api_calls, args.max_api_calls)

    if args.plan_only:
        queue = build_unified_priority_queue(supabase, settings, limit=args.queue_limit)
        print("Daily catalog sourcing plan")
        print("---------------------------")
        print(f"Eligible ASINs: {len(queue.rows)}")
        print(f"Recently sold: {queue.counts[PRIORITY_RECENTLY_SOLD]}")
        print(f"Purchased not sent to Amazon: {queue.counts[PRIORITY_PURCHASED_NOT_SENT]}")
        print(f"Catalog remaining: {queue.counts[PRIORITY_CATALOG_REMAINING]}")
        print(f"Browse quota remaining: {quota_snapshot.get('remaining')}")
        print(f"Browse quota reserve: {args.browse_quota_reserve}")
        print(f"Usable Browse call budget: {budget}")
        print(f"Browse quota resets: {quota_snapshot.get('reset')}")
        return 0

    args.run_id = args.run_id or str(uuid.uuid4())
    acquired = supabase.rpc('catalog_executor_lease', {'p_owner':args.run_id,'p_action':'claim'}).execute().data
    if not acquired:
        raise RuntimeError('Another catalog executor holds the lease')
    try:
        return execute_catalog(args, supabase, settings, quota, quota_snapshot, budget)
    except Exception as error:
        record_catalog_failure(supabase,args.run_id,error)
        raise
    finally:
        supabase.rpc('catalog_executor_lease', {'p_owner':args.run_id,'p_action':'release'}).execute()


def record_catalog_failure(db,run_id,error):
    """Keep unexpected parent failures visible without erasing the child receipt."""
    message=f'{type(error).__name__}: {error}'[:2000]
    try:
        db.table('sourcing_runs').update({'status':'failed','completed_at':now_iso(),
            'error_message':message,'stop_reason':'catalog_parent_failed'}).eq('sourcing_run_id',run_id).execute()
        if db.rpc('catalog_executor_lease',{'p_owner':run_id,'p_action':'renew'}).execute().data:
            seeds=db.table('sourcing_seed_asins').select('coverage_cycle_item_id').eq('sourcing_run_id',run_id).execute().data or []
            ids=[r['coverage_cycle_item_id'] for r in seeds if r.get('coverage_cycle_item_id')]
            for batch in chunked(ids,100):
                db.table('sourcing_coverage_cycle_items').update({'processing_status':'retryable_failed',
                    'last_error':message,'updated_at':now_iso()}).in_('cycle_item_id',batch).eq('processing_status','searching').execute()
    except Exception as cleanup_error:
        print(f'Catalog failure context persistence unavailable: {type(cleanup_error).__name__}',flush=True)


def execute_catalog(args, supabase, settings, quota, quota_snapshot, budget):
    os.environ["MBOP_CATALOG_DATABASE_GUARD"] = "1"
    wait_for_database(supabase)
    run_id = args.run_id or str(uuid.uuid4())
    searched_asins_this_run: set[str] = set()
    attempted_asins_this_run: set[str] = set()
    headroom_deferred: set[str] = set()
    restricted_asins = fetch_fresh_restricted_asins(supabase)
    dismissed_restricted = dismiss_open_opportunities_for_restricted_asins(supabase, restricted_asins)
    cycle = get_or_create_active_cycle(supabase, settings, args.queue_limit, searched_asins_this_run)
    recover_abandoned_searches(supabase, cycle["coverage_cycle_id"])
    marked_restricted = mark_restricted_cycle_items(supabase, cycle["coverage_cycle_id"], restricted_asins)
    added_count = refresh_active_cycle_queue(
        supabase,
        cycle["coverage_cycle_id"],
        settings,
        args.queue_limit,
        searched_asins_this_run,
    )
    create_daily_run(supabase, run_id, cycle["coverage_cycle_id"], settings, quota_snapshot, args.browse_quota_reserve)
    from sourcing_catalog_recovery import retire_cycle_history_waits
    retired_history_items=retire_cycle_history_waits(supabase,run_id,cycle['coverage_cycle_id'])
    if retired_history_items:
        print(f'Retired obsolete offer-history waits on {retired_history_items} cycle items; fresh evaluation required.',flush=True)
    if dismissed_restricted or marked_restricted:
        print(
            f"Fresh New-condition restrictions: dismissed opportunities={dismissed_restricted}, "
            f"ineligible cycle items={marked_restricted}",
            flush=True,
        )

    batch = create_batch(supabase, run_id, 1, 0)
    batch_id = batch["batch_id"]
    searched_total = 0
    api_calls_used = 0
    stop_reason = "no_pending_asins"
    last_queue_position = None
    ebay_search_summary = empty_ebay_search_summary()
    cycles_touched: list[dict[str, Any]] = []
    quota_refreshes: list[dict[str, Any]] = []

    while True:
        try:
            wait_for_database(supabase)
        except DatabasePressureError:
            stop_reason = "database_pressure"
            break
        remaining_budget = None if budget is None else max(budget - api_calls_used, 0)
        if remaining_budget == 0:
            budget, remaining_budget = refresh_budget_from_live_quota(
                args.browse_quota_reserve,
                api_calls_used,
                budget,
                quota_refreshes,
                reason="parent_budget_exhausted",
            )

        pending = fetch_pending_cycle_items(
            supabase,
            cycle["coverage_cycle_id"],
            max(1,min(args.seed_chunk_size, remaining_budget)) if remaining_budget is not None else args.seed_chunk_size,
            deferred_item_ids=headroom_deferred,
        )
        if not pending:
            if headroom_deferred:
                # Visit other due work (including saved details), but never cycle
                # through the same headroom-only searches in this invocation.
                stop_reason = "enrichment_headroom"
                ebay_search_summary["message"] = (
                    f"Enrichment headroom retained for {len(headroom_deferred)} cycle items; "
                    "retry deadlines and quota admission remain authoritative."
                )
                break
            from sourcing_catalog_recovery import reconcile_resolved_cycle_items
            reconcile_resolved_cycle_items(supabase, run_id, cycle['coverage_cycle_id'])
            outstanding = refresh_cycle_metrics(supabase, cycle["coverage_cycle_id"], run_id=run_id)
            review_closed=False
            if outstanding.get("remaining_count", 0) > 0:
                review_closed=supabase.rpc('catalog_close_review_cycle',{'p_owner':run_id,'p_cycle':cycle['coverage_cycle_id']}).execute().data
                if not review_closed:
                    stop_reason = "unresolved_listing_work"
                    break
            cycle_metrics = refresh_cycle_metrics(
                supabase,
                cycle["coverage_cycle_id"],
                run_id=run_id,
                stop_reason="listing_exceptions_retained" if review_closed else "cycle_completed",
            )
            cycles_touched.append(
                {
                    "coverage_cycle_id": cycle["coverage_cycle_id"],
                    "status": "completed_with_exceptions" if review_closed else "completed",
                    "searched_count": cycle_metrics.get("searched_count"),
                    "remaining_count": cycle_metrics.get("remaining_count"),
                }
            )
            if args.single_chunk:
                stop_reason = "manual_chunk_limit"
                break
            next_cycle = create_new_cycle(
                supabase,
                settings,
                args.queue_limit,
                searched_asins_this_run | attempted_asins_this_run,
                created_from="run_daily_catalog_sourcing_continuation",
            )
            if not next_cycle:
                stop_reason = "cycle_completed"
                break
            cycle = next_cycle
            added_count += int(cycle.get("total_eligible_asins") or 0)
            last_queue_position = None
            continue

        if remaining_budget == 0:
            stop_reason = "quota_reserve_reached"
            break

        if not supabase.rpc("catalog_executor_lease", {"p_owner":run_id,"p_action":"renew"}).execute().data:
            raise RuntimeError("Catalog executor lease lost")
        mark_items_status(supabase, [row["cycle_item_id"] for row in pending], "searching")
        chunk_seed_ids = insert_seed_rows(supabase, pending, run_id, cycle["coverage_cycle_id"])
        offset = searched_total
        search_limit = len(pending)
        search_step = [
            "integrations/ebay_sourcing_search.py",
            "--run-id",
            run_id,
            "--offset",
            str(offset),
            "--limit",
            str(search_limit),
            "--max-results-per-asin",
            str(args.max_results_per_asin),
        ]
        if remaining_budget is not None:
            search_step.extend(["--max-api-calls", str(remaining_budget)])
        search_step.extend(["--seed-ids", ",".join(chunk_seed_ids)])
        search_failed = False
        try:
            run_python(search_step)
        except subprocess.CalledProcessError as error:
            search_failed = True
            print(f"Daily catalog sourcing search chunk failed: {error}", flush=True)

        search_summary = fetch_ebay_search_summary(supabase, run_id)
        if search_summary.get("offset") != offset:
            search_summary = {
                **empty_ebay_search_summary(),
                "offset": offset,
                "requested_seed_count": search_limit,
                "searched_seed_count": 0,
                "api_call_count": 0,
                "stop_reason": "ebay_child_failed",
                "message": f"Search chunk failed before writing a summary at offset {offset}",
            }
        merge_ebay_search_summary(ebay_search_summary, search_summary)
        explicit = search_summary.get('completed_seed_ids')
        completed_ids = set(explicit) if explicit is not None else set(chunk_seed_ids[:int_value(search_summary.get('searched_seed_count'),0)])
        attempted_ids = set(search_summary.get('attempted_seed_ids') or chunk_seed_ids[:len(completed_ids)])
        searched_items = [item for item, sid in zip(pending,chunk_seed_ids) if sid in completed_ids]
        searched_this_chunk = len(searched_items)
        calls_this_chunk = int_value(search_summary.get('api_call_count'),0)
        api_calls_used += calls_this_chunk
        attempted_asins_this_run.update(clean_asin(row.get('asin')) for row,sid in zip(pending,chunk_seed_ids) if sid in attempted_ids and clean_asin(row.get('asin')))
        try:
            # Also score valid discoveries from ASINs with an unresolved listing.
            score_chunk(supabase,run_id,chunk_seed_ids)
            from sourcing_catalog_recovery import acknowledge_scored
            deferred=acknowledge_scored(supabase,run_id,pending,set(chunk_seed_ids),search_summary.setdefault('diagnostics',[]))
            if deferred:
                completed_ids-=deferred
                search_summary['stop_reason']='offer_history_pending'
        except (subprocess.CalledProcessError,DatabasePressureError):
            mark_items_status(supabase,[row['cycle_item_id'] for row in pending],'retryable_failed')
            stop_reason='scoring_chunk_failed'
            break
        headroom_deferred.update(headroom_deferred_items(pending, chunk_seed_ids, search_summary, completed_ids))
        searched_items=[item for item,sid in zip(pending,chunk_seed_ids) if sid in completed_ids]
        searched_this_chunk=len(searched_items)
        searched_total+=searched_this_chunk
        searched_asins_this_run.update(clean_asin(row.get('asin')) for row in searched_items if clean_asin(row.get('asin')))
        last_queue_position=searched_items[-1]['queue_position'] if searched_items else last_queue_position
        update_cycle_items_after_chunk(supabase,run_id,[item for item,sid in zip(pending,chunk_seed_ids) if sid in attempted_ids],calls_this_chunk,completed_ids=completed_ids,seed_metrics=search_summary.get("seed_metrics"))
        for item,sid in zip(pending,chunk_seed_ids):
            if sid in completed_ids:continue
            status='paused' if sid in attempted_ids and explicit is not None else 'retryable_failed'
            context=next((d for d in search_summary.get('diagnostics',[]) if d.get('cycle_item_id')==item['cycle_item_id']),None)
            values={'processing_status':status,'updated_at':now_iso()}
            if search_summary.get('stop_reason') and sid in attempted_ids:
                values['next_retry_at']=(context or {}).get('retry_at') or (dt.datetime.now(dt.UTC)+dt.timedelta(minutes=5)).isoformat()
            if context:
                import json
                values.update(last_error=json.dumps(context)[:2000],last_ebay_checked_at=now_iso())
            supabase.table('sourcing_coverage_cycle_items').update(values).eq('cycle_item_id',item['cycle_item_id']).execute()
        refresh_cycle_metrics(supabase,cycle['coverage_cycle_id'],run_id=run_id)
        if search_failed or search_summary.get("stop_reason") == "ebay_child_failed":
            stop_reason = str(search_summary.get("stop_reason") or "ebay_child_failed")
            if not daily_run_failed(stop_reason):
                stop_reason = "ebay_child_failed"
            break
        if search_summary.get("stop_reason") == "ebay_out_of_quota":
            budget, remaining_budget = refresh_budget_from_live_quota(
                args.browse_quota_reserve,
                api_calls_used,
                budget,
                quota_refreshes,
                reason="child_budget_exhausted",
            )
            if remaining_budget == 0:
                stop_reason = "quota_reserve_reached"
                break
            continue
        if search_summary.get("rate_limited"):
            budget, remaining_budget = refresh_budget_from_live_quota(
                args.browse_quota_reserve,
                api_calls_used,
                budget,
                quota_refreshes,
                reason="child_rate_limited",
            )
            stop_reason = (
                "quota_reserve_reached"
                if remaining_budget == 0
                else "ebay_rate_limited"
            )
            break
        if search_summary.get("stop_reason") == "ebay_transient_error":
            stop_reason = "ebay_transient_error"
            break
        if args.single_chunk:
            stop_reason = "manual_chunk_limit"
            break

    selected = select_unbatched_open_opportunities(supabase, run_id, 0)
    write_batch_items(supabase, batch_id, run_id, selected)
    funnel = summarize_funnel(supabase, run_id, batch_id)
    source_count = count_rows(supabase, "sourcing_seed_asins", run_id)
    complete_batch(
        supabase,
        batch_id,
        run_id,
        1,
        0,
        selected,
        funnel,
        searched_total,
        searched_total,
        max(source_count - searched_total, 0),
        api_calls_used,
        stop_reason,
        quota,
        args.browse_quota_reserve,
        preserve_run_status=True,
    )
    finish_daily_run(
        supabase,
        run_id,
        cycle["coverage_cycle_id"],
        batch_id,
        stop_reason,
        quota,
        args.browse_quota_reserve,
        searched_total,
        api_calls_used,
        last_queue_position=last_queue_position,
        added_count=added_count,
        ebay_search_summary=ebay_search_summary,
        cycles_touched=cycles_touched,
        quota_refreshes=quota_refreshes,
    )
    print("Daily catalog sourcing")
    print("----------------------")
    print(f"Run ID: {run_id}")
    print(f"Coverage cycle: {cycle['coverage_cycle_id']}")
    print(f"ASINs searched: {searched_total}")
    print(f"Browse calls used: {api_calls_used}")
    print(f"Opportunities found: {len(selected)}")
    print(f"Stop reason: {stop_reason}")
    return 1 if daily_run_failed(stop_reason) else 0


def score_chunk(supabase, run_id, seed_ids):
    if not seed_ids:
        return
    command = ["integrations/score_sourcing_opportunities.py", "--run-id", run_id,
               "--update-existing", "--preserve-run-status", "--seed-ids", ",".join(seed_ids)]
    # Re-read existing candidates on each attempt: a lost response may have committed.
    # Never retry a blind INSERT using the old in-memory existence map.
    for attempt in range(3):
        wait_for_database(supabase)
        try:
            run_python(command)
            return
        except subprocess.CalledProcessError:
            if attempt == 2:
                raise
            print(f"Retrying saved scoring chunk after capacity check ({attempt + 1}/2)", flush=True)
            time.sleep(30)


def recover_abandoned_searches(supabase, cycle_id):
    # Do not steal work from another scheduler. Hard-killed telemetry must first
    # be reconciled against ECS by the existing recovery tool.
    running = supabase.table("scheduler_runs").select("run_id").eq("group_name", "sourcing-catalog").eq("status", "running").execute().data or []
    if any(row["run_id"] != os.getenv("MBOP_RUN_ID") for row in running):
        raise RuntimeError("Another catalog run is active or requires ECS telemetry reconciliation")
    cutoff = (dt.datetime.now(dt.UTC) - dt.timedelta(hours=6)).isoformat()
    rows = (supabase.table("sourcing_coverage_cycle_items").select("cycle_item_id")
            .eq("coverage_cycle_id", cycle_id).eq("processing_status", "searching")
            .lt("updated_at", cutoff).limit(1000).execute().data or [])
    for row in rows:
        (supabase.table("sourcing_coverage_cycle_items")
         .update({"processing_status": "retryable_failed", "last_error": "Recovered abandoned search chunk", "updated_at": now_iso()})
         .eq("cycle_item_id", row["cycle_item_id"]).eq("processing_status", "searching")
         .lt("updated_at", cutoff).execute())
    print(f"Recovered abandoned searching items: {len(rows)}", flush=True)


def daily_run_failed(stop_reason: str) -> bool:
    return stop_reason in {"ebay_transient_error", "ebay_child_failed", "database_pressure", "scoring_chunk_failed", "unresolved_listing_work"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run unified daily quota-driven MBOP sourcing.")
    parser.add_argument("--run-id")
    parser.add_argument("--queue-limit", type=int, default=20000)
    parser.add_argument("--seed-chunk-size", type=int, default=50)
    parser.add_argument("--max-results-per-asin", type=int, default=200)
    parser.add_argument("--browse-quota-reserve", type=int, default=0)
    parser.add_argument("--max-api-calls", type=int, default=None, help="Diagnostic cap only; production uses live quota.")
    parser.add_argument("--single-chunk", action="store_true", help="Diagnostic mode for one chunk only.")
    parser.add_argument("--plan-only", action="store_true", help="Read-only plan: build the queue and quota summary without writing rows.")
    return parser.parse_args()


def get_or_create_active_cycle(supabase, settings, queue_limit: int, exclude_asins: set[str] | None = None) -> dict[str, Any]:
    response = execute_with_transient_retry(
        lambda: (
            supabase.table("sourcing_coverage_cycles")
            .select("*")
            .eq("status", "active")
            .order("started_at", desc=True)
            .limit(1)
            .execute()
        ),
        "select active sourcing coverage cycle",
    )
    if response.data:
        return response.data[0]
    cycle = create_new_cycle(supabase, settings, queue_limit, exclude_asins, created_from="run_daily_catalog_sourcing")
    if not cycle:
        raise RuntimeError("No eligible ASINs found for a new sourcing coverage cycle.")
    return cycle


def create_new_cycle(
    supabase,
    settings,
    queue_limit: int,
    exclude_asins: set[str] | None = None,
    *,
    created_from: str,
) -> dict[str, Any] | None:
    queue = build_unified_priority_queue(supabase, settings, limit=queue_limit, exclude_asins=exclude_asins)
    if not queue.rows:
        return None
    cycle_response = execute_with_transient_retry(
        lambda: (
            supabase.table("sourcing_coverage_cycles")
            .insert(
                {
                    "status": "active",
                    "total_eligible_asins": len(queue.rows),
                    "priority_1_count": queue.counts[PRIORITY_RECENTLY_SOLD],
                    "priority_2_count": queue.counts[PRIORITY_PURCHASED_NOT_SENT],
                    "priority_3_count": queue.counts[PRIORITY_CATALOG_REMAINING],
                    "remaining_count": len(queue.rows),
                    "raw_metrics_json": {
                        "created_from": created_from,
                        "excluded_same_run_asins": len(exclude_asins or set()),
                    },
                }
            )
            .execute()
        ),
        "insert sourcing coverage cycle",
    )
    cycle = cycle_response.data[0]
    insert_cycle_items(supabase, cycle["coverage_cycle_id"], queue.rows)
    refresh_cycle_metrics(supabase, cycle["coverage_cycle_id"])
    return cycle


def refresh_active_cycle_queue(
    supabase,
    cycle_id: str,
    settings,
    queue_limit: int,
    exclude_asins: set[str] | None = None,
) -> int:
    queue = build_unified_priority_queue(supabase, settings, limit=queue_limit, exclude_asins=exclude_asins)
    existing = {
        str(row.get("asin") or "").upper(): row
        for row in paginate_cycle_item_keys(supabase, cycle_id)
    }
    max_position = max([int(row.get("queue_position") or 0) for row in existing.values()] or [0])
    new_rows = []
    provenance_updates = []
    for row in queue.rows:
        asin = str(row.get("asin") or "").upper()
        if asin in existing:
            current = existing[asin]
            before = copy.deepcopy(current.get("seed_snapshot_json"))
            merge_seed_provenance(current, row.get("seed_snapshot_json") or {})
            if current.get("seed_snapshot_json") != before:
                provenance_updates.append(current)
            continue
        max_position += 1
        new_rows.append({**row, "queue_position": max_position})
    upsert_cycle_item_batches(
        supabase,
        provenance_updates,
        description="refresh sourcing coverage cycle provenance",
    )
    insert_cycle_items(supabase, cycle_id, new_rows)
    execute_with_transient_retry(
        lambda: refresh_cycle_metrics(supabase, cycle_id),
        "refresh sourcing coverage cycle metrics",
    )
    return len(new_rows)


def paginate_cycle_item_keys(supabase, cycle_id: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    start = 0
    while True:
        response = execute_with_transient_retry(
            lambda start=start: (
                supabase.table("sourcing_coverage_cycle_items")
                .select("*")
                .eq("coverage_cycle_id", cycle_id)
                .order("queue_position")
                .range(start, start + 999)
                .execute()
            ),
            f"read sourcing coverage cycle items offset {start}",
        )
        batch = response.data or []
        rows.extend(batch)
        if len(batch) < 1000:
            return rows
        start += 1000


def insert_cycle_items(supabase, cycle_id: str, rows: list[dict[str, Any]]) -> None:
    payload = [{**row, "coverage_cycle_id": cycle_id} for row in rows]
    upsert_cycle_item_batches(supabase, payload, description="insert sourcing coverage cycle items")


def upsert_cycle_item_batches(
    supabase,
    rows: list[dict[str, Any]],
    *,
    description: str,
) -> None:
    for batch_number, batch in enumerate(chunked(rows, 250), start=1):
        execute_with_transient_retry(
            lambda batch=batch: (
                supabase.table("sourcing_coverage_cycle_items")
                .upsert(batch, on_conflict="coverage_cycle_id,asin")
                .execute()
            ),
            f"{description} batch {batch_number}",
        )


def headroom_deferred_items(items, seed_ids, summary, completed_ids):
    """Only defer exact attempted, unfinished headroom pauses for this invocation."""
    attempted = set(summary.get('attempted_seed_ids') or [])
    blocked = {d.get('cycle_item_id') for d in summary.get('diagnostics') or []
               if d.get('reason') == 'enrichment_headroom'}
    return {item['cycle_item_id'] for item, sid in zip(items, seed_ids)
            if sid in attempted and sid not in completed_ids and item['cycle_item_id'] in blocked}


def fetch_pending_cycle_items(supabase, cycle_id: str, limit: int, *, deferred_item_ids=None) -> list[dict[str, Any]]:
    deferred = deferred_item_ids or set()
    selected = []
    page_size = max(limit, 100) if deferred else limit
    # Client-side exclusion avoids an ever-growing PostgREST URL. Stable queue
    # ordering and a fixed cutoff keep pagination deterministic and bounded.
    cutoff = now_iso()
    for offset in range(0, 20000, page_size):
        response = (
            supabase.table("sourcing_coverage_cycle_items")
            .select("*")
            .eq("coverage_cycle_id", cycle_id)
            .or_(f"processing_status.in.(pending,retryable_failed),and(processing_status.eq.paused,next_retry_at.lte.{cutoff}),and(processing_status.eq.paused,next_retry_at.is.null,discovery_completed_at.is.null)")
            .order("queue_position")
            .range(offset, min(offset + page_size - 1, 19999))
            .execute()
        )
        rows = response.data or []
        selected.extend(row for row in rows if row['cycle_item_id'] not in deferred)
        if len(selected) >= limit:
            return selected[:limit]
        if len(rows) < page_size:
            return selected
    raise RuntimeError("Pending catalog selection exceeded the 20000-item safety bound")


def insert_seed_rows(supabase, items: list[dict[str, Any]], run_id: str, cycle_id: str) -> list[str]:
    seeds = [seed_row_for_run(item, run_id, cycle_id) for item in items]
    for batch in chunked(seeds, 250):
        supabase.table("sourcing_seed_asins").insert(batch).execute()
    supabase.table("sourcing_runs").update({"source_count": count_rows(supabase, "sourcing_seed_asins", run_id)}).eq("sourcing_run_id", run_id).execute()
    return [row["seed_id"] for row in seeds]


def update_cycle_items_after_chunk(supabase, run_id: str, items: list[dict[str, Any]], calls_used: int, *, completed_ids=None, seed_metrics=None) -> None:
    if not items:
        return
    seed_rows = (
        supabase.table("sourcing_seed_asins")
        .select("seed_id,coverage_cycle_item_id")
        .eq("sourcing_run_id", run_id)
        .in_("coverage_cycle_item_id", [row["cycle_item_id"] for row in items])
        .execute()
        .data
        or []
    )
    seed_id_by_item_id = {row["coverage_cycle_item_id"]: row["seed_id"] for row in seed_rows}
    candidate_counts = count_by_seed(supabase, "sourcing_ebay_candidates", run_id, seed_id_by_item_id.values())
    opportunity_counts = qualifying_counts_by_cycle_item(supabase, [row['cycle_item_id'] for row in items])
    base_item_calls = calls_used // len(items) if items else 0
    remainder_calls = calls_used % len(items) if items else 0
    updates = []
    for index, item in enumerate(items):
        seed_id = seed_id_by_item_id.get(item["cycle_item_id"])
        updates.append(
            {
                "cycle_item_id": item["cycle_item_id"],
                "processing_status": "searched" if completed_ids is None or seed_id in completed_ids else "paused",
                "last_ebay_checked_at": now_iso(),
                "browse_calls_used": int_value(item.get("browse_calls_used"),0) + (sum((seed_metrics or {}).get(seed_id,{}).get(k,0) for k in ("search_call_count","detail_call_count")) if seed_metrics is not None else base_item_calls + (1 if index < remainder_calls else 0)),
                "candidate_count": int_value(item.get("candidate_count"),0) + candidate_counts.get(seed_id, 0),
                # Recount current actionable rows across this item's runs. A
                # retry must not add the same opportunity again, and a later
                # dismissal/hold must not remain counted as qualifying.
                "qualifying_opportunity_count": opportunity_counts.get(item['cycle_item_id'], 0),
                "last_error": None if completed_ids is None or seed_id in completed_ids else item.get("last_error"),
                "updated_at": now_iso(),
            }
        )
    for update in updates:
        item_id = update.pop("cycle_item_id")
        if update["processing_status"] != "searched":
            update.pop("last_error",None)
        else:
            update["next_retry_at"]=None
        supabase.table("sourcing_coverage_cycle_items").update(update).eq("cycle_item_id", item_id).execute()


def qualifying_counts_by_cycle_item(supabase, item_ids):
    counts = {}
    for batch in chunked(item_ids, 100):
        for offset in range(0, 100000, 1000):
            rows = (supabase.table('sourcing_opportunities')
                    .select('opportunity_id,sourcing_seed_asins!inner(coverage_cycle_item_id)')
                    .eq('status', 'open').in_('opportunity_type', ['buy_now', 'multi_unit', 'best_offer', 'auction'])
                    .in_('sourcing_seed_asins.coverage_cycle_item_id', batch)
                    .order('opportunity_id').range(offset,offset+999).execute().data or [])
            for row in rows:
                item_id = (row.get('sourcing_seed_asins') or {}).get('coverage_cycle_item_id')
                if item_id: counts[item_id] = counts.get(item_id, 0) + 1
            if len(rows) < 1000: break
        else:
            raise RuntimeError('Qualifying count exceeded bounded page limit')
    return counts


def count_by_seed(supabase, table_name: str, run_id: str, seed_ids) -> dict[str, int]:
    output: dict[str, int] = {}
    seed_ids = [str(seed_id) for seed_id in seed_ids if seed_id]
    for seed_batch in chunked(seed_ids, 100):
        rows = (
            supabase.table(table_name)
            .select("seed_id")
            .eq("sourcing_run_id", run_id)
            .in_("seed_id", seed_batch)
            .execute()
            .data
            or []
        )
        for row in rows:
            seed_id = str(row.get("seed_id") or "")
            output[seed_id] = output.get(seed_id, 0) + 1
    return output


def create_daily_run(supabase, run_id: str, cycle_id: str, settings, quota: dict[str, Any], reserve: int) -> None:
    supabase.table("sourcing_runs").insert(
        {
            "sourcing_run_id": run_id,
            "run_type": "daily_catalog_sourcing",
            "status": "running",
            "started_at": now_iso(),
            "coverage_cycle_id": cycle_id,
            "settings_snapshot": settings.__dict__,
            "starting_browse_quota_limit": quota.get("limit"),
            "starting_browse_quota_count": quota.get("count"),
            "starting_browse_quota_remaining": quota.get("remaining"),
            "browse_quota_reserve": reserve,
            "browse_quota_reset_at": quota.get("reset"),
        }
    ).execute()


def refresh_budget_from_live_quota(
    reserve: int,
    api_calls_used: int,
    current_budget: int | None,
    quota_refreshes: list[dict[str, Any]],
    *,
    reason: str,
) -> tuple[int | None, int | None]:
    quota = fetch_browse_quota()
    live_budget = browse_call_budget(quota, reserve)
    snapshot = quota_summary(quota)
    if live_budget is None:
        quota_refreshes.append(
            {
                "reason": reason,
                "checked_at": now_iso(),
                "live_quota": snapshot,
                "previous_effective_budget": current_budget,
                "new_effective_budget": None,
                "remaining_budget": None,
            }
        )
        return None, None

    new_budget = api_calls_used + live_budget
    # A zero live balance is authoritative. Do not retain stale headroom from
    # the parent's earlier estimate, or expected daily quota exhaustion can be
    # misreported as an unexpected rate-limit failure.
    if current_budget is not None and live_budget > 0:
        new_budget = max(current_budget, new_budget)
    remaining_budget = max(new_budget - api_calls_used, 0)
    quota_refreshes.append(
        {
            "reason": reason,
            "checked_at": now_iso(),
            "live_quota": snapshot,
            "previous_effective_budget": current_budget,
            "new_effective_budget": new_budget,
            "remaining_budget": remaining_budget,
        }
    )
    return new_budget, remaining_budget


def finish_daily_run(
    supabase,
    run_id: str,
    cycle_id: str,
    batch_id: str,
    stop_reason: str,
    quota,
    reserve: int,
    searched_total: int,
    api_calls_used: int,
    *,
    last_queue_position: int | None = None,
    added_count: int = 0,
    ebay_search_summary: dict[str, Any] | None = None,
    cycles_touched: list[dict[str, Any]] | None = None,
    quota_refreshes: list[dict[str, Any]] | None = None,
) -> None:
    metrics = refresh_cycle_metrics(supabase, cycle_id, run_id=run_id, stop_reason=stop_reason)
    bucket = fetch_bucket_progress(supabase, cycle_id)
    opportunity_type_counts = fetch_opportunity_type_counts(supabase, run_id)
    end_quota = quota_summary(fetch_browse_quota())
    unresolved=supabase.rpc("catalog_unresolved_summary",{}).execute().data
    if not isinstance(unresolved,dict):raise RuntimeError("Invalid unresolved catalog summary")
    had_incomplete_cycles=bool(unresolved.get("total",0)) or any(c.get("status") in {"failed","completed_with_exceptions"} and c.get("remaining_count",0)>0 for c in cycles_touched or [])
    update = {
        "status": "failed" if stop_reason in {"ebay_transient_error","ebay_child_failed","database_pressure","scoring_chunk_failed"} else "partial" if metrics.get("remaining_count",0)>0 or had_incomplete_cycles else "completed",
        "completed_at": now_iso(),
        "stop_reason": stop_reason,
        "error_message": ((ebay_search_summary or {}).get("message") or "Unfinished catalog coverage retained: " + stop_reason) if metrics.get("remaining_count",0)>0 or had_incomplete_cycles or daily_run_failed(stop_reason) else None,
        "ending_browse_quota_remaining": end_quota.get("remaining"),
        "asins_searched_this_run": searched_total,
        "cumulative_asins_searched": metrics.get("searched_count"),
        "asins_remaining_in_cycle": metrics.get("remaining_count"),
        "priority_1_searched": bucket[PRIORITY_RECENTLY_SOLD]["searched"],
        "priority_1_remaining": bucket[PRIORITY_RECENTLY_SOLD]["remaining"],
        "priority_2_searched": bucket[PRIORITY_PURCHASED_NOT_SENT]["searched"],
        "priority_2_remaining": bucket[PRIORITY_PURCHASED_NOT_SENT]["remaining"],
        "priority_3_searched": bucket[PRIORITY_CATALOG_REMAINING]["searched"],
        "priority_3_remaining": bucket[PRIORITY_CATALOG_REMAINING]["remaining"],
        "buy_now_opportunity_count": opportunity_type_counts.get("buy_now", 0),
        "best_offer_opportunity_count": opportunity_type_counts.get("best_offer", 0),
        "auction_opportunity_count": opportunity_type_counts.get("auction", 0),
        "multi_unit_opportunity_count": opportunity_type_counts.get("multi_unit", 0),
        "coverage_percentage": metrics.get("completion_percentage"),
        "last_processed_queue_position": last_queue_position,
        "api_call_count": api_calls_used,
        "raw_summary_json": {
            "ebay_search": ebay_search_summary or {},
            "daily_catalog_sourcing": {
                "coverage_cycle_id": cycle_id,
                "batch_id": batch_id,
                "stop_reason": stop_reason,
                "added_to_cycle_count": added_count,
                "starting_quota": quota_summary(quota),
                "ending_quota": end_quota,
                "quota_reserve": reserve,
                "quota_refreshes": quota_refreshes or [],
                "bucket_progress": bucket,
                "cycles_touched": cycles_touched or [],
                "unresolved_listing_work": unresolved,
            }
        },
    }
    supabase.table("sourcing_runs").update(update).eq("sourcing_run_id", run_id).execute()
    supabase.table("sourcing_coverage_cycles").update(
        {
            "last_run_id": run_id,
            "last_stop_reason": stop_reason,
            "last_quota_reset_at": (quota_summary(quota) or {}).get("reset"),
            "updated_at": now_iso(),
        }
    ).eq("coverage_cycle_id", cycle_id).execute()


def empty_ebay_search_summary() -> dict[str, Any]:
    return {
        "chunks": [],
        "search_call_count": 0,
        "detail_call_count": 0,
        "trading_get_item_count": 0,
        "trading_get_shipping_count": 0,
        "trading_other_call_count": 0,
        "failed_enrichment_count": 0,
        "retry_http_attempt_count": 0,
        "rate_limited_http_attempt_count": 0,
        "failed_search_call_count": 0,
        "failed_detail_call_count": 0,
        "query_variant_count": 0,
        "search_results_returned_count": 0,
        "summary_filtered_count": 0,
        "skipped_unsourced_seed_count": 0,
        "summary_profitability_filtered_count": 0,
        "detail_eligible_count": 0,
        "detail_calls_skipped_shipping_known_count": 0,
        "detail_calls_skipped_not_needed_count": 0,
        "detail_calls_success_count": 0,
        "detail_calls_missing_data_resolved_count": 0,
        "detail_calls_missing_data_not_resolved_count": 0,
        "detail_calls_changed_decision_count": 0,
        "detail_calls_no_decision_change_count": 0,
        "detail_calls_candidate_rejected_afterward_count": 0,
        "detail_calls_candidate_retained_count": 0,
        "duplicate_item_count": 0,
        "duplicate_detail_calls_prevented_count": 0,
        "api_call_count": 0,
        "detail_reason_counts": {},
        "detail_reason_breakdown": {},
        "detail_call_records": [],
    }


def merge_ebay_search_summary(target: dict[str, Any], chunk: dict[str, Any]) -> None:
    if not chunk:
        return
    counts = target.setdefault('exclusion_reason_counts', {})
    for reason, count in (chunk.get('exclusion_reason_counts') or {}).items():
        key = reason if reason in counts or len(counts) < 40 else 'other'
        counts[key] = counts.get(key, 0) + int(count)
    samples = target.setdefault('exclusion_samples', [])
    samples.extend((chunk.get('exclusion_samples') or [])[:max(0,20-len(samples))])
    target["chunks"].append(
        {
            "offset": chunk.get("offset"),
            "requested_seed_count": chunk.get("requested_seed_count"),
            "searched_seed_count": chunk.get("searched_seed_count"),
            "api_call_count": chunk.get("api_call_count"),
            "search_call_count": chunk.get("search_call_count"),
            "detail_call_count": chunk.get("detail_call_count"),
            "rate_limited": chunk.get("rate_limited"),
            "stop_reason": chunk.get("stop_reason"),
        }
    )
    for key, value in chunk.items():
        if type(value) is int and (key in target or key.endswith('_count') or key.endswith('_attempts')):
            target[key] = int(target.get(key) or 0) + value
    reason_counts = chunk.get("detail_reason_counts") or {}
    if isinstance(reason_counts, dict):
        target_counts = target.setdefault("detail_reason_counts", {})
        for reason, count in reason_counts.items():
            target_counts[reason] = int(target_counts.get(reason) or 0) + int(count or 0)
    reason_breakdown = chunk.get("detail_reason_breakdown") or {}
    if isinstance(reason_breakdown, dict):
        target_breakdown = target.setdefault("detail_reason_breakdown", {})
        for reason, values in reason_breakdown.items():
            if not isinstance(values, dict):
                continue
            row = target_breakdown.setdefault(
                reason,
                {"calls": 0, "missing_data_resolved": 0, "decision_changed": 0, "candidate_retained": 0},
            )
            for key in ("calls", "missing_data_resolved", "decision_changed", "candidate_retained"):
                row[key] += int(values.get(key) or 0)
    if chunk.get("message"):
        target["message"] = chunk["message"]
    target.setdefault("diagnostics", []).extend(chunk.get("diagnostics", [])[:max(0,100-len(target.get("diagnostics",[])))])
    records = chunk.get("detail_call_records") or []
    if isinstance(records, list):
        target_records = target.setdefault("detail_call_records", [])
        remaining = max(500 - len(target_records), 0)
        target_records.extend(records[:remaining])


def fetch_bucket_progress(supabase, cycle_id: str) -> dict[str, dict[str, int]]:
    rows = paginate_cycle_items(supabase,cycle_id,columns="priority_bucket,processing_status")
    result = {
        PRIORITY_RECENTLY_SOLD: {"total": 0, "searched": 0, "remaining": 0},
        PRIORITY_PURCHASED_NOT_SENT: {"total": 0, "searched": 0, "remaining": 0},
        PRIORITY_CATALOG_REMAINING: {"total": 0, "searched": 0, "remaining": 0},
    }
    for row in rows:
        bucket = row.get("priority_bucket")
        if bucket not in result:
            continue
        result[bucket]["total"] += 1
        if row.get("processing_status") == "searched":
            result[bucket]["searched"] += 1
        if row.get("processing_status") in {"pending", "retryable_failed", "paused", "searching"}:
            result[bucket]["remaining"] += 1
    return result


def fetch_opportunity_type_counts(supabase, run_id: str) -> dict[str, int]:
    rows = (
        supabase.table("sourcing_opportunities")
        .select("opportunity_type,status,ebay_item_id")
        .eq("sourcing_run_id", run_id)
        .eq("status", "open")
        .execute()
        .data
        or []
    )
    counts: dict[str, int] = {}
    seen: set[str] = set()
    for row in rows:
        key = clean_ebay_key(row.get("ebay_item_id")) if row.get("ebay_item_id") else None
        if key and key in seen:
            continue
        if key:
            seen.add(key)
        value = str(row.get("opportunity_type") or "")
        counts[value] = counts.get(value, 0) + 1
    return counts


def mark_items_status(supabase, item_ids: list[str], status: str) -> None:
    if not item_ids:
        return
    for batch in chunked(item_ids, 100):
        supabase.table("sourcing_coverage_cycle_items").update({"processing_status": status, "updated_at": now_iso()}).in_("cycle_item_id", batch).execute()


def count_rows(supabase, table_name: str, run_id: str) -> int:
    response = supabase.table(table_name).select("sourcing_run_id", count="exact").eq("sourcing_run_id", run_id).limit(1).execute()
    return int(response.count or 0)


def run_python(step: list[str]) -> None:
    print(f"\n--- python {' '.join(step)} ---", flush=True)
    subprocess.run([sys.executable, *step], cwd=ROOT, check=True)


def execute_with_transient_retry(action, description: str, attempts: int = 4):
    for attempt in range(1, attempts + 1):
        try:
            return action()
        except Exception as exc:
            if not is_transient_supabase_error(exc) or attempt == attempts:
                raise
            wait_seconds = attempt * 3
            print(
                f"Transient Supabase error during {description}; retrying in {wait_seconds}s ({attempt}/{attempts}): {exc}",
                flush=True,
            )
            time.sleep(wait_seconds)
    raise RuntimeError(f"Retry loop exhausted during {description}.")


def is_transient_supabase_error(error: Exception) -> bool:
    text = str(error).lower()
    return (
        "pgrst002" in text
        or "schema cache" in text
        or "could not query the database" in text
        or "web server is down" in text
        or "error code 521" in text
        or "error code 522" in text
        or "connection refused" in text
        or "cloudflare" in text
        or "json could not be generated" in text
        or "connection" in text
        or "statement timeout" in text
        or "canceling statement due to statement timeout" in text
        or "timeout" in text
    )


def int_value(value: Any, fallback: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return fallback


def now_iso() -> str:
    return dt.datetime.now(dt.UTC).isoformat()


if __name__ == "__main__":
    raise SystemExit(main())
