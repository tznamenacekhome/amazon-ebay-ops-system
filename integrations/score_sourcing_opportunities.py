"""Score eBay sourcing candidates against Amazon seed ASINs."""

from __future__ import annotations

import argparse
import datetime as dt
import os
import time
from itertools import islice
from typing import Any

from sourcing_common import chunked, fetch_settings, get_supabase_client, paginate_table, to_float
from sourcing_decision_trace import enrich_sourcing_diagnostics
from sourcing_database_guard import guard_if_enabled
from matching_intelligence import build_listing_snapshot
from sourcing_match_rules import evaluate_static_match_rules, meaningful_title_tokens, resolve_seed_system
from system_detection import detect_system_from_title, normalize_system
from title_cleaning import clean_marketplace_title_for_search
from cleanup_sourcing_duplicate_asin_opportunities import enforce_one_open_opportunity_per_asin
from sourcing_automatic_actions import (is_duplicate_compaction, automatically_dismissed,
                                      is_wholesale_seed_cleanup, independent_catalog_provenance)
from sourcing_declined_offers import fetch_declines, is_suppressed


NEED_POINTS = {"critical": 40, "high": 28, "medium": 14, "low": 4}


def main() -> int:
    args = parse_args()
    supabase = get_supabase_client()
    settings = fetch_settings(supabase)
    guard_if_enabled(supabase)
    seed_ids = args.seed_ids.split(",") if args.seed_ids else None
    seeds = fetch_seeds(supabase, args.run_id, seed_ids)
    candidates = fetch_candidates(supabase, args.run_id, seed_ids)
    seed_by_id = {row["seed_id"]: row for row in seeds}
    keepa_prices_by_asin = fetch_keepa_price_context_by_asin(supabase, [row.get("asin") for row in seeds])
    owned_units_by_asin = fetch_owned_units_by_asin(supabase, seeds)
    historical_status_by_key = fetch_historical_status_by_key(supabase)
    matching_context = fetch_matching_context(supabase)
    rows = list(score_candidate_batches(supabase, candidates, seed_by_id, settings,
                                       keepa_prices_by_asin, historical_status_by_key,
                                       matching_context, owned_units_by_asin, verify_offers=not args.dry_run))
    rows = [row for row in rows if row]
    rows.sort(key=lambda row: to_float(row.get("score"), 0), reverse=True)

    print("Sourcing opportunity scoring")
    print("----------------------------")
    print(f"Run ID: {args.run_id}")
    print(f"Candidates scored: {len(rows)}")

    if args.dry_run:
        for row in rows[:15]:
            print(f"{row['asin']} | {row['opportunity_type']} | ${row['profit']} | ROI {row['roi_percent']}% | {row['ai_flags']}")
        return 0

    if args.update_existing:
        updated, inserted = upsert_opportunities(supabase, args.run_id, rows)
        duplicate_cleanup = enforce_one_open_opportunity_per_asin(supabase)
        snapshots = snapshot_new_opportunities(supabase, args.run_id, seed_ids)
        supabase.table("sourcing_runs").update(
            scoring_run_update(opportunity_count(supabase, args.run_id) if seed_ids else len(rows), args.preserve_run_status,
                sum(bool(r['matching_diagnostics_json'].get('offer_history_pending')) for r in rows))
        ).eq("sourcing_run_id", args.run_id).execute()
        print(f"Updated: {updated}")
        print(f"Inserted: {inserted}")
        print(f"Duplicate open ASIN opportunities dismissed: {duplicate_cleanup['dismissed_duplicate_opportunities']}")
        print(f"Initial listing snapshots created: {snapshots}")
        return 0

    if args.replace_run:
        deleted = delete_run_opportunities(supabase, args.run_id)
        print(f"Deleted existing opportunities: {deleted}")
    for batch in chunked(rows, 250):
        supabase.table("sourcing_opportunities").insert(batch).execute()
    duplicate_cleanup = enforce_one_open_opportunity_per_asin(supabase)
    snapshots = snapshot_new_opportunities(supabase, args.run_id, seed_ids)
    supabase.table("sourcing_runs").update(
        scoring_run_update(opportunity_count(supabase, args.run_id) if seed_ids else len(rows), args.preserve_run_status,
            sum(bool(r['matching_diagnostics_json'].get('offer_history_pending')) for r in rows))
    ).eq("sourcing_run_id", args.run_id).execute()
    print(f"Duplicate open ASIN opportunities dismissed: {duplicate_cleanup['dismissed_duplicate_opportunities']}")
    print(f"Initial listing snapshots created: {snapshots}")
    return 0


def identity_matching_context(supabase, candidates, matching_context):
    """The same deployed policy/scoped decisions before enrichment and scoring.

    Call once per bounded ASIN chunk, not once per discovered listing.
    """
    context=dict(matching_context)
    if os.environ.get('MBOP_SOURCING_PHASE3') == '1':
        from sourcing_phase3_refresh import scoped_reviews_for_candidates
        context.update(offline_identity_policy='phase3_shadow',
                       offline_scoped_reviews=scoped_reviews_for_candidates(supabase,candidates),
                       offline_review_cutoff=dt.datetime.now(dt.UTC).isoformat())
    return context


def score_candidate_batches(supabase, candidates, seed_by_id, settings, keepa_prices,
                            historical_status, matching_context, owned_units, *, verify_offers=True):
    iterator = iter(candidates)
    while batch := list(islice(iterator, 100)):
        context = {**identity_matching_context(supabase,batch,matching_context), "declined_offers": fetch_declines(supabase, batch)}
        history_state=None
        for candidate in batch:
            scored=score_candidate(candidate, seed_by_id.get(candidate.get("seed_id")), settings,
                                  keepa_prices, historical_status, context,
                                  owned_units_by_asin=owned_units)
            from ebay_offer_history import demand_history, annotate_history_warning
            if scored and scored.get('status')=='open' and scored.get('opportunity_type')=='best_offer':
                if history_state is None:
                    history_state=demand_history(supabase,candidate,scored) if verify_offers else {
                        'status':'unresolved','reason':'dry_run_no_history_refresh'}
                    if history_state['status']=='fresh':
                        context['declined_offers']=fetch_declines(supabase,batch)
                        scored=score_candidate(candidate,seed_by_id.get(candidate.get('seed_id')),settings,
                            keepa_prices,historical_status,context,owned_units_by_asin=owned_units)
                if history_state['status']!='fresh':scored=annotate_history_warning(scored,history_state)
            yield scored


def scoring_run_update(count: int, preserve_run_status: bool, unresolved: int=0) -> dict[str, Any]:
    update = {"opportunity_count": count}
    if not preserve_run_status:
        update.update(status="partial" if unresolved else "completed", completed_at=dt.datetime.now(dt.UTC).isoformat())
    return update


def delete_run_opportunities(supabase, run_id: str) -> int:
    deleted = 0
    while True:
        response = (
            supabase.table("sourcing_opportunities")
            .select("opportunity_id")
            .eq("sourcing_run_id", run_id)
            .limit(500)
            .execute()
        )
        ids = [row["opportunity_id"] for row in response.data or [] if row.get("opportunity_id")]
        if not ids:
            return deleted
        supabase.table("sourcing_opportunities").delete().in_("opportunity_id", ids).execute()
        deleted += len(ids)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Score MBOP sourcing opportunities.")
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--seed-ids", help="Comma-separated seed IDs for one search chunk; omitted for full rescore.")
    parser.add_argument("--replace-run", action="store_true")
    parser.add_argument("--preserve-run-status", action="store_true",
                        help="Leave completion and timestamps to the owning workflow.")
    parser.add_argument(
        "--update-existing",
        action="store_true",
        help="Update existing opportunities by candidate_id and preserve operator workflow statuses.",
    )
    return parser.parse_args()


def upsert_opportunities(supabase, run_id: str, scored_rows: list[dict[str, Any]]) -> tuple[int, int]:
    existing_rows = fetch_existing_opportunities(supabase, run_id)
    existing_by_candidate_id: dict[str, list[dict[str, Any]]] = {}
    for row in existing_rows:
        candidate_id = row.get("candidate_id")
        if candidate_id:
            existing_by_candidate_id.setdefault(candidate_id, []).append(row)
    update_rows = []
    insert_rows = []
    for row in scored_rows:
        existing_matches = existing_by_candidate_id.get(row.get("candidate_id")) or []
        if existing_matches:
            update_rows.extend(merge_existing_opportunity(existing, row) for existing in existing_matches)
        else:
            insert_rows.append(row)
    update_rows_by_id = {
        row["opportunity_id"]: row
        for row in update_rows
        if row.get("opportunity_id")
    }
    update_rows = list(update_rows_by_id.values())

    updated = 0
    if os.environ.get('MBOP_SOURCING_PHASE3') == '1':
        from sourcing_phase3_refresh import refresh_existing
        for row in update_rows:
            result=refresh_existing(row['opportunity_id'])
            updated += result['result']=='written'
        update_rows=[]
    for batch in chunked(update_rows, 25):
        guard_if_enabled(supabase)
        supabase.table("sourcing_opportunities").upsert(
            batch,
            on_conflict="opportunity_id",
        ).execute()
        updated += len(batch)

    inserted = 0
    for batch in chunked(insert_rows, 25):
        guard_if_enabled(supabase)
        supabase.table("sourcing_opportunities").insert(batch).execute()
        inserted += len(batch)

    return updated, inserted


def fetch_existing_opportunities(supabase, run_id: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    start = 0
    page_size = 1000
    while True:
        end = start + page_size - 1
        response = (
            supabase.table("sourcing_opportunities")
            .select("opportunity_id,candidate_id,status,created_at,sourcing_actions(action_type,dismiss_reason,cleanup_source:raw_action_context->>cleanup_source,kept_opportunity_id:raw_action_context->>kept_opportunity_id,created_at)")
            .eq("sourcing_run_id", run_id)
            .order("opportunity_id")
            .range(start, end)
            .execute()
        )
        batch = response.data or []
        rows.extend(batch)
        if len(batch) < page_size:
            break
        start += page_size
    return rows


def snapshot_new_opportunities(supabase, run_id: str, seed_ids=None) -> int:
    opportunities = fetch_opportunities_for_snapshot(supabase, run_id, seed_ids)
    created = 0
    for opportunity in opportunities:
        candidate = opportunity.get("sourcing_ebay_candidates") or {}
        seed = opportunity.get("sourcing_seed_asins") or {}
        snapshot = build_listing_snapshot(
            opportunity=opportunity,
            candidate=candidate,
            seed=seed,
            event="opportunity_created",
            source="score_sourcing_opportunities",
            raw_context={
                "score": opportunity.get("score"),
                "score_reason": opportunity.get("score_reason"),
                "opportunity_type": opportunity.get("opportunity_type"),
            },
        )
        response = supabase.table("sourcing_listing_snapshots").insert(snapshot).execute()
        snapshot_id = (response.data or [{}])[0].get("listing_snapshot_id")
        if snapshot_id:
            supabase.table("sourcing_opportunities").update(
                {
                    "initial_listing_snapshot_id": snapshot_id,
                    "latest_listing_snapshot_id": snapshot_id,
                }
            ).eq("opportunity_id", opportunity["opportunity_id"]).execute()
            created += 1
    return created


def fetch_opportunities_for_snapshot(supabase, run_id: str, seed_ids=None) -> list[dict[str, Any]]:
    rows = []
    while True:
        guard_if_enabled(supabase)
        query = (supabase.table("sourcing_opportunities")
                 .select("*,sourcing_ebay_candidates (*),sourcing_seed_asins (*)")
                 .eq("sourcing_run_id", run_id)
                 .is_("initial_listing_snapshot_id", "null")
                 .in_("status", ["open", "watching", "roi_snoozed", "inventory_snoozed", "purchased_pending_match"]))
        if seed_ids is not None:
            if not seed_ids:
                return rows
            query = query.in_("seed_id", seed_ids)
        batch = query.order("opportunity_id").range(len(rows), len(rows) + 24).execute().data or []
        rows.extend(batch)
        if len(batch) < 25:
            return rows



def merge_existing_opportunity(existing: dict[str, Any], scored: dict[str, Any]) -> dict[str, Any]:
    preserved_statuses = {
        "dismissed",
        "purchased_pending_match",
        "matched_to_purchase",
    }
    preserve = existing.get("status") in preserved_statuses
    if existing.get('status') == 'dismissed' and automatically_dismissed(existing):
        preserve = False
    status = existing.get("status") if preserve else scored.get("status")
    return {
        **scored,
        "opportunity_id": existing.get("opportunity_id"),
        "status": status,
        "created_at": existing.get("created_at") or scored.get("created_at"),
        "updated_at": dt.datetime.now(dt.UTC).isoformat(),
    }


def fetch_seeds(supabase, run_id: str, seed_ids=None) -> list[dict[str, Any]]:
    return list(iter_run_rows(supabase, "sourcing_seed_asins", run_id, seed_ids=seed_ids))


def fetch_candidates(supabase, run_id: str, seed_ids=None):
    # Score each page before fetching the next; raw eBay payloads need not
    # remain resident after their normalized opportunity has been produced.
    return iter_run_rows(supabase, "sourcing_ebay_candidates", run_id, page_size=100, seed_ids=seed_ids)


def fetch_run_rows(supabase, table_name: str, run_id: str, page_size: int = 1000) -> list[dict[str, Any]]:
    return list(iter_run_rows(supabase, table_name, run_id, page_size))


def iter_run_rows(supabase, table_name: str, run_id: str, page_size: int = 1000, seed_ids=None):
    if seed_ids == []:
        return
    start = 0
    order_column_by_table = {
        "sourcing_seed_asins": "seed_id",
        "sourcing_ebay_candidates": "candidate_id",
    }
    order_column = order_column_by_table.get(table_name)
    while True:
        end = start + page_size - 1
        query = (
            supabase.table(table_name)
            .select("*")
            .eq("sourcing_run_id", run_id)
        )
        if seed_ids is not None:
            query = query.in_("seed_id", seed_ids)
        if order_column:
            query = query.order(order_column)
        response = execute_with_transient_retry(
            lambda: query.range(start, end).execute(),
            f"fetch {table_name} rows",
        )
        batch = response.data or []
        yield from batch
        if len(batch) < page_size:
            return
        start += page_size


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
        "web server is down" in text
        or "error code 521" in text
        or "error code 522" in text
        or "connection refused" in text
        or "cloudflare" in text
        or "json could not be generated" in text
        or "connection" in text
        or "statement timeout" in text
        or "timeout" in text
    )


def fetch_historical_status_by_key(supabase) -> dict[tuple[str, str], dict[str, Any]]:
    rows = paginate_table(
        supabase,
        "sourcing_actions",
        "asin,ebay_item_id,action_type,dismiss_reason,created_at,expected_purchase_cost,required_max_landed_cost,required_roi_percent,raw_action_context",
        order_column="created_at",
        desc=False,
    )
    return historical_status_from_actions(rows)


def historical_status_from_actions(rows) -> dict[tuple[str,str],dict[str,Any]]:
    """Shared by normal scoring and bounded recovery with scoped action reads."""
    status_by_key: dict[tuple[str, str], dict[str, Any]] = {}
    action_status = {
        "dismissed": "dismissed",
        "watching": "watching",
        "purchased": "purchased_pending_match",
        "roi_snoozed": "roi_snoozed",
        "inventory_snoozed": "inventory_snoozed",
    }
    for row in rows:
        if is_duplicate_compaction(row):
            continue
        asin = str(row.get("asin") or "").upper()
        status = action_status.get(str(row.get("action_type") or ""))
        if status == "roi_snoozed" and is_inventory_snooze_action(row):
            status = "inventory_snoozed"
        if asin and status == "inventory_snoozed":
            status_by_key[(asin, "*")] = {**row, "status": status}
        for ebay_item_id in ebay_identity_values(row):
            if asin and ebay_item_id and status:
                previous=status_by_key.get((asin,ebay_item_id))
                saved={**row,"status":status}
                if is_wholesale_seed_cleanup(row):
                    saved['_before_administrative_cleanup']=(previous.get('_before_administrative_cleanup')
                        if previous and is_wholesale_seed_cleanup(previous) else previous)
                status_by_key[(asin, ebay_item_id)] = saved
    return status_by_key


def is_inventory_snooze_action(row: dict[str, Any]) -> bool:
    raw_context = row.get("raw_action_context") or {}
    return isinstance(raw_context, dict) and raw_context.get("actionType") == "inventory_snooze"


def fetch_matching_context(supabase) -> dict[str, Any]:
    examples = paginate_table(
        supabase,
        "matching_intelligence_examples",
        "asin,amazon_system,detected_system,ebay_item_id,ebay_legacy_item_id,ebay_title,match_label,label_type,dismiss_reason,source_weight,evidence_strength,created_at,review_feedback:raw_context_json->matchingFeedback",
        order_column="created_at",
        desc=True,
    )
    seller_rows = paginate_table(
        supabase,
        "sourcing_seller_intelligence",
        "seller_username,seller_status,seller_trust_score,status_reason,product_condition_return_count,purchase_conversion_rate",
    )
    examples_by_key: dict[tuple[str, str], list[dict[str, Any]]] = {}
    examples_by_asin: dict[str, list[dict[str, Any]]] = {}
    for example in examples:
        asin = clean_asin(example.get("asin"))
        if asin:
            examples_by_asin.setdefault(asin, []).append(example)
        for ebay_id in ebay_identity_values(example):
            if asin and ebay_id:
                examples_by_key.setdefault((asin, ebay_id), []).append(example)
    sellers = {
        str(row.get("seller_username") or "").casefold(): row
        for row in seller_rows
        if row.get("seller_username")
    }
    return {"examples_by_key": examples_by_key, "examples_by_asin": examples_by_asin, "sellers": sellers}


def fetch_keepa_price_context_by_asin(supabase, asins: list[Any]) -> dict[str, dict[str, float | None]]:
    unique_asins = sorted({str(asin or "").upper() for asin in asins if asin})
    by_asin: dict[str, dict[str, float | None]] = {}
    for batch in chunked(unique_asins, 100):
        response = (
            supabase.table("vw_latest_keepa_product_snapshot")
            .select("asin,buy_box_price_current_cents,buy_box_price_avg90_cents,new_fba_price_current_cents,new_price_current_cents,raw_keepa_json")
            .in_("asin", batch)
            .execute()
        )
        for row in response.data or []:
            asin = str(row.get("asin") or "").upper()
            if not asin:
                continue
            buy_box_current = cents_to_dollars(row.get("buy_box_price_current_cents"))
            low_fba_current = cents_to_dollars(row.get("new_fba_price_current_cents"))
            new_current = cents_to_dollars(row.get("new_price_current_cents"))
            buy_box_avg90 = cents_to_dollars(row.get("buy_box_price_avg90_cents"))
            new_avg90 = keepa_stats_cents_to_dollars(row.get("raw_keepa_json"), "avg90", 1)
            by_asin[asin] = {
                "avg90_price": buy_box_avg90 if buy_box_avg90 is not None else new_avg90,
                "current_price": buy_box_current if buy_box_current is not None else low_fba_current if low_fba_current is not None else new_current,
            }
    return by_asin


def fetch_owned_units_by_asin(supabase, seeds: list[dict[str, Any]]) -> dict[str, int]:
    asins = sorted({clean_asin(seed.get("asin")) for seed in seeds if clean_asin(seed.get("asin"))})
    pipeline_by_asin = fetch_pipeline_quantity_by_asin(supabase, asins)
    owned_by_asin: dict[str, int] = {}
    for seed in seeds:
        asin = clean_asin(seed.get("asin"))
        if not asin:
            continue
        inventory_units = max(0, int(to_float(seed.get("current_inventory_units"), 0) or 0))
        owned_by_asin[asin] = max(owned_by_asin.get(asin, 0), inventory_units + pipeline_by_asin.get(asin, 0))
    return owned_by_asin


def fetch_pipeline_quantity_by_asin(supabase, asins: list[str]) -> dict[str, int]:
    by_asin: dict[str, int] = {}
    asin_by_listed_item_id: dict[str, str] = {}
    for batch in chunked(asins, 100):
        response = (
            supabase.table("purchase_items")
            .select("item_id,asin,quantity,current_status,marketplace,exclude_from_purchase_reporting")
            .in_("asin", batch)
            .execute()
        )
        for row in response.data or []:
            asin = clean_asin(row.get("asin"))
            item_id = str(row.get("item_id") or "")
            if not asin or not item_id or is_excluded_pipeline_purchase(row):
                continue
            quantity = purchase_item_quantity(row.get("quantity"))
            status = str(row.get("current_status") or "").strip().lower()
            if status in PURCHASED_NOT_RECEIVED_STATUSES or status == "received":
                by_asin[asin] = by_asin.get(asin, 0) + quantity
            elif status == "listed":
                asin_by_listed_item_id[item_id] = asin

    listed_item_ids = list(asin_by_listed_item_id)
    for batch in chunked(listed_item_ids, 100):
        response = (
            supabase.table("fba_shipment_items")
            .select(
                "item_id,quantity,included,outbound_remaining_quantity,received_quantity,available_quantity,"
                "fba_shipments(shipment_code,workflow_status,amazon_status_normalized)"
            )
            .in_("item_id", batch)
            .execute()
        )
        for row in response.data or []:
            item_id = str(row.get("item_id") or "")
            asin = asin_by_listed_item_id.get(item_id)
            if not asin or row.get("included") is False or not is_active_outbound_shipment(row.get("fba_shipments")):
                continue
            quantity = outbound_pipeline_quantity(row)
            if quantity > 0:
                by_asin[asin] = by_asin.get(asin, 0) + quantity
    return by_asin


PURCHASED_NOT_RECEIVED_STATUSES = {
    "ordered",
    "no_tracking",
    "shipped_no_tracking",
    "awaiting_carrier_scan",
    "in_transit",
    "delivered",
}

EXCLUDED_PIPELINE_STATUSES = {
    "cancelled",
    "return_opened",
    "return_pending",
}

CLOSED_OUTBOUND_SHIPMENT_STATUSES = {
    "cancelled",
    "canceled",
    "closed",
    "deleted",
    "voided",
    "abandoned",
}


def is_excluded_pipeline_purchase(row: dict[str, Any]) -> bool:
    status = str(row.get("current_status") or "").strip().lower()
    marketplace = str(row.get("marketplace") or "").strip().lower()
    return row.get("exclude_from_purchase_reporting") is True or status in EXCLUDED_PIPELINE_STATUSES or marketplace == "ebay"


def purchase_item_quantity(value: Any) -> int:
    return max(1, int(to_float(value, 1) or 1))


def is_active_outbound_shipment(value: Any) -> bool:
    shipment = value[0] if isinstance(value, list) and value else value
    if not isinstance(shipment, dict):
        return False
    shipment_code = str(shipment.get("shipment_code") or "").strip().lower()
    if not shipment_code or shipment_code == "legacy_listed_no_shipment_id":
        return False
    statuses = [
        str(shipment.get("workflow_status") or "").strip().lower(),
        str(shipment.get("amazon_status_normalized") or "").strip().lower(),
    ]
    return not any(status in CLOSED_OUTBOUND_SHIPMENT_STATUSES for status in statuses if status)


def outbound_pipeline_quantity(row: dict[str, Any]) -> int:
    outbound_remaining = row.get("outbound_remaining_quantity")
    if outbound_remaining is not None:
        return max(0, int(to_float(outbound_remaining, 0) or 0))
    quantity = max(0, int(to_float(row.get("quantity"), 0) or 0))
    received = max(0, int(to_float(row.get("received_quantity"), 0) or 0))
    available = max(0, int(to_float(row.get("available_quantity"), 0) or 0))
    return max(0, quantity - received - available)


def score_candidate(
    candidate: dict[str, Any],
    seed: dict[str, Any] | None,
    settings,
    keepa_prices_by_asin: dict[str, dict[str, float | None]] | None = None,
    historical_status_by_key: dict[tuple[str, str], dict[str, Any]] | None = None,
    matching_context: dict[str, Any] | None = None,
    *,
    owned_units_by_asin: dict[str, int] | None = None,
) -> dict[str, Any] | None:
    if not seed:
        return None
    title = str(candidate.get("ebay_title") or "")
    matching_diagnostics = matching_diagnostics_for_candidate(candidate, seed, matching_context or {}, settings)
    flags = advisory_flags(title, candidate, seed, settings) + matching_diagnostics["flags"]
    has_excluded_keyword = any("excluded keyword" in flag.lower() for flag in flags)
    has_hard_block = any(flag.startswith("Blocked:") for flag in flags)
    match_recommendation = str(matching_diagnostics.get("recommendation") or "Review")
    is_review_or_non_match = match_recommendation in {"Review", "Probable Non-Match", "Blocked"}

    seed_sale_price = to_float(seed.get("target_sale_price"), 0)
    pricing_reference = sale_price_reference(seed, keepa_prices_by_asin or {}, seed_sale_price)
    sale_price = pricing_reference["reference_price"]
    shipping_status = shipping_quote_status(candidate)
    shipping_unknown = shipping_status.startswith("unknown")
    landed_cost = to_float(candidate.get("landed_cost"), 0) if not shipping_unknown else None
    item_price = to_float(candidate.get("price"), 0)
    raw_context = seed.get("raw_context_json") or {}
    raw_estimated_fees = to_float(raw_context.get("estimated_fee_cost"), 0)
    conservative_fees = conservative_fee_estimate(sale_price)
    estimated_fees = max(raw_estimated_fees, conservative_fees) if raw_estimated_fees > 0 else conservative_fees
    max_profitable_landed_cost = profitability_landed_cap(sale_price, estimated_fees, settings)
    best_offer_sale_price = sale_price
    best_offer_landed_cap = (
        profitability_landed_cap(best_offer_sale_price, estimated_fees, settings)
        if best_offer_sale_price is not None
        else max_profitable_landed_cost
    )
    profit = round(sale_price - estimated_fees - landed_cost, 2) if landed_cost is not None else None
    roi = round((profit / landed_cost) * 100, 1) if profit is not None and landed_cost and landed_cost > 0 else None

    buying_options = candidate.get("buying_options") or []
    quantity_available = int(to_float(candidate.get("available_quantity"), 1) or 1)
    passes = (
        not has_excluded_keyword
        and not has_hard_block
        and not is_review_or_non_match
        and profit is not None
        and roi is not None
        and profit >= settings.min_profit_dollars
        and roi >= settings.min_roi_percent
    )
    best_offer_cap = best_offer_landed_cap if candidate.get("best_offer_enabled") else max_profitable_landed_cost
    opportunity_type = classify(
        candidate,
        buying_options,
        landed_cost,
        best_offer_cap,
        passes,
        settings,
        shipping_unknown,
        has_excluded_keyword or has_hard_block or is_review_or_non_match,
    )
    is_presentable_type = opportunity_type in {"buy_now", "multi_unit", "best_offer", "auction"}
    potential_without_shipping = shipping_unknown and item_price > 0 and item_price <= max_profitable_landed_cost
    status = (
        "open"
        if not has_excluded_keyword
        and not has_hard_block
        and not is_review_or_non_match
        and is_presentable_type
        else "rejected"
    )
    score = opportunity_score(seed, profit, roi, quantity_available, opportunity_type)
    score = max(0, min(100, score + matching_diagnostics["score_adjustment"]))
    displayed_max_landed_cost = best_offer_cap if opportunity_type == "best_offer" else max_profitable_landed_cost
    max_offer_price = suggested_offer(candidate, best_offer_cap, settings)
    required_offer_percent_of_ask = required_offer_percent(candidate, max_offer_price)
    max_bid = suggested_max_bid(candidate, max_profitable_landed_cost, shipping_unknown)
    asin = clean_asin(candidate.get("asin"))
    current_owned_units = (owned_units_by_asin or {}).get(
        asin,
        max(0, int(to_float(seed.get("current_inventory_units"), 0) or 0)),
    )
    historical_status = first_historical_status(historical_status_by_key or {}, candidate,seed)
    if historical_status:
        status = apply_historical_status(
            historical_status,
            status,
            opportunity_type,
            landed_cost,
            item_price,
            max_offer_price,
            displayed_max_landed_cost,
            current_owned_units,
        )
    score_reason = (
        f"{seed.get('inventory_need_level')} need, shipping unknown, max landed cost ${displayed_max_landed_cost}"
        if shipping_unknown
        else f"{seed.get('inventory_need_level')} need, ${profit} profit, {roi}% ROI"
    )
    matching_diagnostics = {
        **matching_diagnostics,
        "pricing_reference": {
            **pricing_reference,
            "estimated_fees": estimated_fees,
            "conservative_fees": conservative_fees,
            "raw_estimated_fees": raw_estimated_fees or None,
        },
    }
    if is_suppressed(candidate, opportunity_type, max_offer_price, (matching_context or {}).get("declined_offers", {})):
        if status == "open":
            status = "rejected"
        flags.append("Previous eBay offer: no higher profitable item offer available")
        matching_diagnostics["declined_offer_suppressed"] = True
        score_reason = "Prior declined or unresolved item offer is at or above the current profitable offer limit"
    # Record outcomes of the existing business policy separately from identity.
    # Reuse classify/suggested_offer; this does not change admission or thresholds.
    economic_passes = profit is not None and roi is not None and profit >= settings.min_profit_dollars and roi >= settings.min_roi_percent
    economic_type = classify(candidate, buying_options, landed_cost, best_offer_cap, economic_passes, settings, shipping_unknown, False)
    economics_block = economic_type not in {"buy_now", "multi_unit", "best_offer", "auction"}
    checked_at = dt.datetime.now(dt.UTC).isoformat()
    checks = []
    def check(code, label, actual, threshold, units, failed, explanation="", scenario="asking price"):
        checks.append(dict(code=code,label=label,actual=actual,threshold=threshold,units=units,
                           result="unknown" if actual is None else "fail" if failed else "pass",blocking=bool(failed),
                           scenario=scenario,evaluatedAt=checked_at,source="score_sourcing_opportunities.business_checks_v1",explanation=explanation))
    check("shipping", "Required shipping cost", candidate.get("shipping_cost") if not shipping_unknown else None, "known", "USD", shipping_unknown, "Shipping cost unavailable" if shipping_unknown else "")
    check("minimum_profit", "Estimated profit", profit, settings.min_profit_dollars, "USD", economics_block and not shipping_unknown and (profit is None or profit < settings.min_profit_dollars), scenario=economic_type)
    check("minimum_roi", "Estimated ROI", roi, settings.min_roi_percent, "%", economics_block and not shipping_unknown and (roi is None or roi < settings.min_roi_percent), scenario=economic_type)
    if candidate.get("best_offer_enabled") and economics_block and not shipping_unknown:
        offer_budget = round(max(best_offer_cap - to_float(candidate.get("shipping_cost"),0),0),2)
        check("offer_floor", "Maximum profitable item offer", offer_budget, round(item_price*settings.best_offer_min_ask_percent/100,2), "USD", max_offer_price is None, scenario="Best Offer item-only policy")
    if historical_status and status in {"roi_snoozed","watching"}:
        check("roi_hold", "Stored price-improvement hold", watch_reference_purchase_cost(opportunity_type,landed_cost,item_price,max_offer_price), historical_status.get("expected_purchase_cost"), "USD", True, "Release requires an improved purchase price or improved sale-price cost cap; original hold retained.", "active operator hold")
    if historical_status and status == "inventory_snoozed":
        inventory_context = (historical_status.get("raw_action_context") or {}).get("inventorySnooze") or {}
        check("inventory_hold", "Inventory sell-through hold", current_owned_units, inventory_context.get("representAtUnits"), "units", True, "Original sell-through release condition retained.", "active operator hold")
    if matching_diagnostics.get("declined_offer_suppressed"):
        check("declined_offer", "Prior eBay offer", max_offer_price, None, "USD", True, "No higher profitable offer is available above the prior declined or unresolved offer.", "previous offer")
    matching_diagnostics["businessEligibilityChecks"] = checks
    matching_diagnostics = enrich_sourcing_diagnostics(
        matching_diagnostics,
        status=status,
        opportunity_type=opportunity_type,
        profit=profit,
        roi_percent=roi,
        listing_status=candidate.get("listing_status"),
    )

    return {
        "sourcing_run_id": candidate["sourcing_run_id"],
        "seed_id": candidate["seed_id"],
        "candidate_id": candidate["candidate_id"],
        "asin": candidate["asin"],
        "ebay_item_id": candidate.get("ebay_item_id"),
        "opportunity_type": opportunity_type,
        "status": status,
        "target_sale_price": sale_price,
        "target_sale_price_source": seed.get("target_sale_price_source"),
        "landed_cost": landed_cost,
        "profit": profit,
        "roi_percent": roi,
        "max_profitable_landed_cost": displayed_max_landed_cost,
        "max_offer_price": max_offer_price,
        "required_offer_percent_of_ask": required_offer_percent_of_ask,
        "max_bid": max_bid if "AUCTION" in buying_options else None,
        "total_profit_opportunity": round(max(profit, 0) * max(quantity_available, 1), 2) if profit is not None else None,
        "inventory_need_level": seed.get("inventory_need_level"),
        "months_of_supply": seed.get("months_of_supply"),
        "monthly_velocity": seed.get("monthly_velocity"),
        "score": score,
        "score_reason": score_reason,
        "warning_flags": seed.get("warning_flags") or [],
        "ai_flags": flags,
        "seller_trust_status": matching_diagnostics.get("seller_status"),
        "seller_trust_score": matching_diagnostics.get("seller_score"),
        "matching_diagnostics_json": matching_diagnostics,
        "created_at": dt.datetime.now(dt.UTC).isoformat(),
        "updated_at": dt.datetime.now(dt.UTC).isoformat(),
    }


def apply_historical_status(
    historical_status: dict[str, Any],
    scored_status: str,
    opportunity_type: str,
    landed_cost: float | None,
    item_price: float,
    max_offer_price: float | None,
    max_landed_cost: float,
    current_owned_units: int,
) -> str:
    status = str(historical_status.get("status") or "")
    if status in {"watching", "roi_snoozed"}:
        if should_reactivate_watched_opportunity(
            historical_status,
            scored_status,
            opportunity_type,
            landed_cost,
            item_price,
            max_offer_price,
            max_landed_cost,
        ):
            return scored_status
        return status
    if status == "inventory_snoozed":
        if should_reactivate_inventory_snoozed(historical_status, scored_status, current_owned_units):
            return scored_status
        return status
    return status or scored_status


def first_historical_status(
    historical_status_by_key: dict[tuple[str, str], dict[str, Any]],
    candidate: dict[str, Any],
    seed: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    asin = str(candidate.get("asin") or "").upper()
    for ebay_item_id in ebay_identity_values(candidate):
        status = historical_status_by_key.get((asin, ebay_item_id))
        if status and is_wholesale_seed_cleanup(status) and independent_catalog_provenance(seed,asin):
            status=status.get('_before_administrative_cleanup')
        if status:
            return status
    return historical_status_by_key.get((asin, "*"))


def should_reactivate_watched_opportunity(
    historical_status: dict[str, Any],
    scored_status: str,
    opportunity_type: str,
    landed_cost: float | None,
    item_price: float,
    max_offer_price: float | None,
    max_landed_cost: float,
) -> bool:
    if scored_status != "open":
        return False

    current_purchase_cost = watch_reference_purchase_cost(opportunity_type, landed_cost, item_price, max_offer_price)
    watched_purchase_cost = nullable_float(historical_status.get("expected_purchase_cost"))
    watched_max_landed_cost = nullable_float(historical_status.get("required_max_landed_cost"))

    price_improved = (
        watched_purchase_cost is not None
        and current_purchase_cost is not None
        and current_purchase_cost < watched_purchase_cost - 0.009
    )
    sell_price_cap_improved = (
        watched_max_landed_cost is not None
        and max_landed_cost > watched_max_landed_cost + 0.009
    )
    return price_improved or sell_price_cap_improved


def should_reactivate_inventory_snoozed(
    historical_status: dict[str, Any],
    scored_status: str,
    current_owned_units: int,
) -> bool:
    if scored_status != "open":
        return False
    raw_context = historical_status.get("raw_action_context") or {}
    inventory_context = raw_context.get("inventorySnooze") if isinstance(raw_context, dict) else {}
    if not isinstance(inventory_context, dict):
        inventory_context = {}
    represent_at_units = nullable_int(inventory_context.get("representAtUnits"))
    baseline_units = nullable_int(inventory_context.get("baselineUnits"))
    if represent_at_units is None and baseline_units is not None:
        represent_at_units = represent_at_units_for_baseline(baseline_units)
    if represent_at_units is None:
        return False
    return current_owned_units <= represent_at_units


def represent_at_units_for_baseline(baseline_units: int) -> int:
    sold_units_required = max(1, int_ceil(baseline_units * 0.1))
    return max(0, baseline_units - sold_units_required)


def int_ceil(value: float) -> int:
    integer = int(value)
    return integer if value == integer else integer + 1


def watch_reference_purchase_cost(
    opportunity_type: str,
    landed_cost: float | None,
    item_price: float,
    max_offer_price: float | None,
) -> float | None:
    if opportunity_type == "best_offer" and max_offer_price is not None:
        return max_offer_price
    if landed_cost is not None:
        return landed_cost
    return item_price if item_price > 0 else None


def nullable_float(value: Any) -> float | None:
    if value is None or value == "":
        return None
    number = to_float(value, 0)
    return number if number > 0 else None


def nullable_int(value: Any) -> int | None:
    if value is None or value == "":
        return None
    parsed = to_float(value, -1)
    number = int(parsed if parsed is not None else -1)
    return number if number >= 0 else None


def best_offer_reference_price(seed: dict[str, Any], keepa_prices_by_asin: dict[str, dict[str, float | None]]) -> float | None:
    sale_price = to_float(seed.get("target_sale_price"), 0)
    return sale_price_reference(seed, keepa_prices_by_asin, sale_price)["reference_price"] or None


def sale_price_reference(
    seed: dict[str, Any],
    keepa_prices_by_asin: dict[str, dict[str, float | None]],
    seed_sale_price: float | None = None,
) -> dict[str, Any]:
    asin = str(seed.get("asin") or "").upper()
    keepa = keepa_prices_by_asin.get(asin) or {}
    seed_price = seed_sale_price if seed_sale_price is not None else to_float(seed.get("target_sale_price"), 0)
    candidates: list[tuple[str, float]] = []
    if seed_price and seed_price > 0:
        candidates.append(("seed_target_sale_price", round(seed_price, 2)))
    for source, price in (
        ("keepa_avg90_price", keepa.get("avg90_price")),
        ("keepa_current_price", keepa.get("current_price")),
    ):
        if isinstance(price, (int, float)) and price > 0:
            candidates.append((source, round(price, 2)))
    if not candidates:
        return {
            "reference_price": 0,
            "source": "none",
            "seed_target_sale_price": seed_price if seed_price and seed_price > 0 else None,
            "keepa_avg90_price": keepa.get("avg90_price"),
            "keepa_current_price": keepa.get("current_price"),
        }
    source, reference_price = min(candidates, key=lambda item: item[1])
    return {
        "reference_price": reference_price,
        "source": source,
        "seed_target_sale_price": round(seed_price, 2) if seed_price and seed_price > 0 else None,
        "keepa_avg90_price": keepa.get("avg90_price"),
        "keepa_current_price": keepa.get("current_price"),
    }


def profitability_landed_cap(sale_price: float, estimated_fees: float, settings) -> float:
    max_buy_cost = max(sale_price - estimated_fees - settings.min_profit_dollars, 0)
    max_buy_for_roi = max((sale_price - estimated_fees) / (1 + settings.min_roi_percent / 100), 0)
    return round(min(max_buy_cost, max_buy_for_roi), 2)


def conservative_fee_estimate(sale_price: float) -> float:
    return round(sale_price * 0.22 + 4.0, 2)


def advisory_flags(title: str, candidate: dict[str, Any], seed: dict[str, Any], settings) -> list[str]:
    flags = []
    shipping_status = shipping_quote_status(candidate)
    if shipping_status == "unknown_no_options":
        flags.append("Unknown shipping estimate: no ZIP shipping option returned")
    elif shipping_status == "unknown_no_cost":
        flags.append("Unknown shipping estimate: eBay returned option without price")
    if to_float(seed.get("current_inventory_units"), 0) <= 0 and to_float(seed.get("monthly_velocity"), 0) > 0:
        flags.append("Out of stock")
    if seed.get("is_suppressed"):
        flags.append("Suppressed listing")
    if seed.get("is_return_heavy"):
        flags.append("Return-heavy ASIN")
    return flags


def matching_diagnostics_for_candidate(
    candidate: dict[str, Any],
    seed: dict[str, Any],
    matching_context: dict[str, Any],
    settings=None,
) -> dict[str, Any]:
    static_rules = evaluate_static_match_rules(
        candidate,
        seed,
        excluded_keywords=list(getattr(settings, "excluded_keywords", []) or []),
        allowed_item_location_countries=list(getattr(settings, "item_location_countries", []) or []),
        identity_policy=matching_context.get("offline_identity_policy", "legacy"),
        scoped_reviews=matching_context.get("offline_scoped_reviews"),
        review_cutoff=matching_context.get("offline_review_cutoff"),
    )
    asin = clean_asin(seed.get("asin") or candidate.get("asin"))
    examples_by_key = matching_context.get("examples_by_key") or {}
    examples = []
    for ebay_id in ebay_identity_values(candidate):
        examples.extend(examples_by_key.get((asin, ebay_id), []))
    exact_example_count = len(examples)
    if not examples:
        examples.extend(title_memory_examples(candidate, seed, matching_context, asin))
    # Phase 2 operator reviews are append-only evidence. Admission consumption
    # is gated by Phase 3 safety validation; never promote on confirmation alone.
    examples = [row for row in dedupe_examples(examples) if not is_explicit_pair_review(row)]
    operator = ((static_rules.get("identity_comparison") or {}).get("evidenceDecision") or {}).get("operatorVerdict") or {}
    if operator.get("result") == "applied" and operator.get("verdict") == "correct":
        # Supersede only older exact-pair memory. Undated/newer evidence is not
        # discarded, and title memory never inherits a v3 pair confirmation.
        cutoff = dt.datetime.fromisoformat(operator["createdAt"].replace("Z", "+00:00"))
        def superseded(row):
            if not exact_example_count: return False
            when = row.get("reviewed_at") or row.get("created_at")
            try:
                return bool(when) and dt.datetime.fromisoformat(str(when).replace("Z", "+00:00")) < cutoff
            except (TypeError, ValueError):
                return False
        examples = [row for row in examples if not superseded(row)]

    positive_examples = [row for row in examples if row.get("match_label") == "match"]
    negative_examples = [
        row
        for row in examples
        if row.get("match_label") in {"non_match", "condition_problem"}
    ]
    business_examples = [
        row
        for row in examples
        if row.get("match_label") == "valid_match_poor_opportunity"
    ]
    availability_examples = [
        row
        for row in examples
        if row.get("match_label") == "availability_system"
    ]

    flags: list[str] = list(static_rules.get("flags") or [])
    score_adjustment = int(static_rules.get("score_adjustment") or 0)
    recommendation = static_rules.get("recommendation") or "Review"
    if negative_examples:
        if operator.get("result") == "applied" and operator.get("verdict") == "correct":
            identity = static_rules["identity_comparison"]
            identity["evidenceDecision"]["productIdentityVerdict"] = "needs_review"
            identity["evidenceDecision"]["operatorVerdict"]["result"] = "needs_review"
            identity["evidenceDecision"]["operatorVerdict"]["reason"] = "Newer or undated negative memory conflicts with the reviewed pair"
            identity["result"] = "review"
            identity["hard_block"] = False
            identity["reason"] = identity["evidenceDecision"]["operatorVerdict"]["reason"]
        label = negative_examples[0].get("match_label")
        reason = negative_examples[0].get("dismiss_reason") or label
        flags.append(f"Blocked: historical {label} ({reason})")
        score_adjustment -= 40
        recommendation = "Blocked"
    elif positive_examples and recommendation != "Blocked":
        flags.append("Historical positive match" if exact_example_count else "Historical positive title/system match")
        score_adjustment += 15
        recommendation = "Strong Match" if recommendation in {"Review", "Probable Match"} else recommendation
    elif business_examples and recommendation != "Blocked":
        flags.append("Historical poor opportunity")
        score_adjustment -= 8
        recommendation = "Probable Match"
    elif availability_examples and recommendation != "Blocked":
        flags.append("Historical availability issue")
        score_adjustment -= 4
        recommendation = "Review"

    seller = seller_context(candidate, matching_context)
    seller_status = seller.get("seller_status")
    seller_score = nullable_float(seller.get("seller_trust_score"))
    if seller_status == "avoid":
        flags.append(f"Seller warning: avoid ({seller.get('status_reason') or 'seller intelligence'})")
        score_adjustment -= 25
    elif seller_status == "watch":
        flags.append(f"Seller warning: watch ({seller.get('status_reason') or 'seller intelligence'})")
        score_adjustment -= 10

    if matching_context.get('offline_identity_policy') == 'phase3_shadow':
        verdict=(static_rules.get('identity_comparison') or {}).get('evidenceDecision',{}).get('productIdentityVerdict')
        if verdict!='match' and recommendation in {'Strong Match','Probable Match'}:
            recommendation=static_rules.get('recommendation') or 'Review'

    return {
        "hard_rule_pass": not negative_examples and not static_rules.get("hard_blocks"),
        "static_rules": static_rules,
        "platform_rule": static_rules.get("platform_rule"),
        "title_overlap": static_rules.get("title_overlap"),
        "excluded_keywords": static_rules.get("excluded_keywords"),
        "digital_download": static_rules.get("digital_download"),
        "condition_mismatch": static_rules.get("condition_mismatch"),
        "category": static_rules.get("category"),
        "normalized_evidence": static_rules.get("normalized_evidence"),
        "game_name": static_rules.get("game_name"),
        "numeric_identity": static_rules.get("numeric_identity"),
        "edition_version": static_rules.get("edition_version"),
        "region": static_rules.get("region"),
        "incomplete_listing": static_rules.get("incomplete_listing"),
        "not_game": static_rules.get("not_game"),
        "delivery": static_rules.get("delivery"),
        "historical_positive_count": len(positive_examples),
        "historical_negative_count": len(negative_examples),
        "historical_business_count": len(business_examples),
        "historical_availability_count": len(availability_examples),
        "historical_exact_example_count": exact_example_count,
        "historical_title_memory_count": 0 if exact_example_count else len(examples),
        "seller_status": seller_status,
        "seller_score": seller_score,
        "seller_reason": seller.get("status_reason"),
        "score_adjustment": score_adjustment,
        "recommendation": recommendation,
        "flags": flags,
    }


def is_explicit_pair_review(row: dict[str, Any]) -> bool:
    context = row.get("raw_context_json") or {}
    feedback = row.get("review_feedback") or (context.get("matchingFeedback") if isinstance(context,dict) else {}) or {}
    return isinstance(feedback,dict) and (feedback.get("evidenceProvenance") == "explicit" or feedback.get("version") == "matching_feedback_v3" and feedback.get("evidenceProvenance") != "legacy_mixed")


def title_memory_examples(
    candidate: dict[str, Any],
    seed: dict[str, Any],
    matching_context: dict[str, Any],
    asin: str | None,
) -> list[dict[str, Any]]:
    if not asin:
        return []

    candidate_key = title_memory_key(candidate.get("ebay_title"))
    if not candidate_key:
        return []

    seed_system, _ = resolve_seed_system(seed, str(seed.get("amazon_title") or ""))
    candidate_system = detect_system_from_title(str(candidate.get("ebay_title") or ""))
    examples = []
    for example in (matching_context.get("examples_by_asin") or {}).get(asin, []):
        if is_explicit_pair_review(example):
            continue
        # A physical copy's condition/availability cannot identify another
        # seller's copy. Exact-pair memory is consumed separately above.
        if example.get("match_label") in {"condition_problem", "availability_system"}:
            continue
        example_key = title_memory_key(example.get("ebay_title"))
        if not example_key or example_key != candidate_key:
            continue

        example_system = normalize_system(str(example.get("amazon_system") or example.get("detected_system") or ""))
        if not systems_compatible(seed_system, candidate_system, example_system):
            continue

        examples.append(example)
    return examples


def systems_compatible(*systems: str | None) -> bool:
    known = {system for system in systems if system}
    return len(known) <= 1


def title_memory_key(value: Any) -> str | None:
    cleaned = clean_marketplace_title_for_search(str(value or ""))
    tokens = meaningful_title_tokens(cleaned)
    if not tokens:
        return None
    return " ".join(sorted(tokens))


def seller_context(candidate: dict[str, Any], matching_context: dict[str, Any]) -> dict[str, Any]:
    seller = str(candidate.get("seller_username") or "").casefold()
    if not seller:
        return {}
    return (matching_context.get("sellers") or {}).get(seller) or {}


def dedupe_examples(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen = set()
    deduped = []
    for row in rows:
        key = (row.get("match_label"), row.get("dismiss_reason"), row.get("created_at"))
        if key in seen:
            continue
        seen.add(key)
        deduped.append(row)
    return deduped


def ebay_identity_values(row: dict[str, Any]) -> list[str]:
    values = [
        row.get("ebay_item_id"),
        row.get("ebay_legacy_item_id"),
        legacy_item_id(row.get("ebay_item_id")),
    ]
    return [value for value in dict.fromkeys(clean_ebay_id(value) for value in values) if value]


def clean_asin(value: Any) -> str:
    return str(value or "").strip().upper()


def clean_ebay_id(value: Any) -> str:
    return str(value or "").strip()


def legacy_item_id(value: Any) -> str:
    text = clean_ebay_id(value)
    if text.startswith("v1|"):
        parts = text.split("|")
        return parts[1] if len(parts) > 1 else text
    return text


def has_shipping_to_buyer(candidate: dict[str, Any]) -> bool:
    return not shipping_quote_status(candidate).startswith("unknown")


def shipping_quote_status(candidate: dict[str, Any]) -> str:
    stored_shipping_cost = candidate.get("shipping_cost")
    if stored_shipping_cost is not None:
        return "known_free" if to_float(stored_shipping_cost, 0) == 0 else "known_paid"

    raw = candidate.get("raw_ebay_json") or {}
    options = raw.get("shippingOptions") or []
    if not options:
        return "unknown_no_options"
    has_option_without_cost = False
    for option in options:
        cost = option.get("shippingCost") or {}
        if cost.get("value") is not None:
            return "known_free" if to_float(cost.get("value"), 0) == 0 else "known_paid"
        has_option_without_cost = True
    return "unknown_no_cost" if has_option_without_cost else "unknown_no_options"


def classify(
    candidate,
    buying_options,
    landed_cost: float | None,
    max_profitable_landed_cost: float,
    passes: bool,
    settings,
    shipping_unknown: bool = False,
    blocked: bool = False,
) -> str:
    if blocked:
        return "no_profitable_source_found"
    if shipping_unknown:
        return "watch"
    if "AUCTION" in buying_options:
        return "auction" if landed_cost is not None and landed_cost <= max_profitable_landed_cost else "watch"
    if candidate.get("best_offer_enabled") and suggested_offer(candidate, max_profitable_landed_cost, settings) is not None:
        return "best_offer"
    if passes and int(to_float(candidate.get("available_quantity"), 1) or 1) > 1:
        return "multi_unit"
    if passes:
        return "buy_now"
    return "no_profitable_source_found"


def suggested_offer(candidate: dict[str, Any], max_profitable_landed_cost: float, settings) -> float | None:
    if not candidate.get("best_offer_enabled"):
        return None
    if shipping_quote_status(candidate).startswith("unknown"):
        return None
    item_price = to_float(candidate.get("price"), 0)
    shipping_price = to_float(candidate.get("shipping_cost"), 0)
    if item_price <= 0:
        return None
    max_item_offer = max(max_profitable_landed_cost - shipping_price, 0)
    # The offer and percentage floor are item-only; full shipping has already
    # been reserved from the profitable landed-cost budget above.
    target_offer = min(max_item_offer, item_price * 0.95)
    if target_offer >= item_price - 0.009:
        return None
    if target_offer < item_price * (settings.best_offer_min_ask_percent / 100):
        return None
    return round(target_offer, 2)


def required_offer_percent(candidate: dict[str, Any], suggested_offer_price: float | None) -> float | None:
    if shipping_quote_status(candidate).startswith("unknown"):
        return None
    if suggested_offer_price is None:
        return None
    item_price = to_float(candidate.get("price"), 0)
    if item_price <= 0:
        return None
    return round(max(suggested_offer_price / item_price, 0) * 100, 1)


def suggested_max_bid(candidate: dict[str, Any], max_profitable_landed_cost: float, shipping_unknown: bool) -> float | None:
    if shipping_unknown:
        return None
    shipping_price = to_float(candidate.get("shipping_cost"), 0)
    return round(max(max_profitable_landed_cost - shipping_price, 0), 2)


def cents_to_dollars(value: Any) -> float | None:
    if value is None or value == "":
        return None
    cents = to_float(value, -1)
    return round(cents / 100, 2) if cents >= 0 else None


def keepa_stats_cents_to_dollars(raw_keepa: Any, stats_key: str, index: int) -> float | None:
    if not isinstance(raw_keepa, dict):
        return None
    stats = raw_keepa.get("stats")
    if not isinstance(stats, dict):
        return None
    values = stats.get(stats_key)
    if not isinstance(values, list) or len(values) <= index:
        return None
    return cents_to_dollars(values[index])


def opportunity_score(seed: dict[str, Any], profit: float | None, roi: float | None, quantity: int, opportunity_type: str) -> int:
    score = NEED_POINTS.get(str(seed.get("inventory_need_level")), 0)
    score += min(int(to_float(seed.get("monthly_velocity"), 0) * 8), 30)
    score += min(int(max(profit or 0, 0) * 3), 35)
    score += min(int(max(roi or 0, 0) / 4), 25)
    score += min(max(quantity - 1, 0) * 4, 20)
    if opportunity_type == "multi_unit":
        score += 15
    elif opportunity_type == "buy_now":
        score += 10
    elif opportunity_type in {"best_offer", "auction"}:
        score += 5
    return min(score, 100)




def opportunity_count(supabase, run_id):
    return supabase.table("sourcing_opportunities").select("opportunity_id", count="exact", head=True).eq("sourcing_run_id", run_id).execute().count

if __name__ == "__main__":
    raise SystemExit(main())
