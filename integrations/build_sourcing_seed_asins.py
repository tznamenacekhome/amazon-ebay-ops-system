"""Build sourcing seed ASINs from Amazon sales or seller listing data."""

from __future__ import annotations

import argparse
import datetime as dt
import os
import uuid
from collections import defaultdict
from typing import Any

from postgrest.exceptions import APIError

from sourcing_common import chunked, fetch_settings, get_supabase_client, paginate_table, to_float
from system_detection import detect_system_from_title, normalize_system
from amazon_sku_identity import fulfillment_method


VIDEO_GAME_PRODUCT_GROUPS = {"video games"}
NON_VIDEO_GAME_PRODUCT_GROUPS = {
    "automotive",
    "baby product",
    "beauty",
    "book",
    "camera",
    "ce",
    "drugstore",
    "grocery",
    "health and beauty",
    "home",
    "home improvement",
    "kitchen",
    "lawn and patio",
    "musical instruments",
    "office product",
    "pet products",
    "sports",
    "toy",
    "toys & games",
}
NON_VIDEO_GAME_CATEGORY_TERMS = (
    "arts crafts & sewing",
    "board games",
    "card games",
    "collectible card games",
    "dishware",
    "dog supplies",
    "home & kitchen",
    "musical instruments",
    "pet supplies",
    "toys & games",
)


def main() -> int:
    args = parse_args()
    supabase = get_supabase_client()
    settings = fetch_settings(supabase)
    run_id = args.run_id or str(uuid.uuid4())
    mode = args.mode

    create_run(supabase, run_id, mode, settings, dry_run=args.dry_run)
    seeds = build_recent_sales_seeds(supabase, settings, args.limit) if mode == "recent_sales" else build_full_listing_seeds(supabase, settings, args.limit)

    print("Sourcing seed ASIN build")
    print("-----------------------")
    print(f"Run ID: {run_id}")
    print(f"Mode: {mode}")
    print(f"Seeds: {len(seeds)}")

    if args.dry_run:
        for seed in seeds[:10]:
            print(f"{seed['asin']} | {seed['amazon_title']} | ${seed['target_sale_price']} | {seed['inventory_need_level']}")
        return 0

    if args.replace_run:
        supabase.table("sourcing_seed_asins").delete().eq("sourcing_run_id", run_id).execute()

    for batch in chunked([{**seed, "sourcing_run_id": run_id} for seed in seeds], 500):
        supabase.table("sourcing_seed_asins").insert(batch).execute()

    supabase.table("sourcing_runs").update(
        {
            "status": "running",
            "source_count": len(seeds),
            "settings_snapshot": settings.__dict__,
        }
    ).eq("sourcing_run_id", run_id).execute()
    return 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create MBOP sourcing seed ASINs.")
    parser.add_argument("--mode", choices=["recent_sales", "full_listings"], default="recent_sales")
    parser.add_argument("--run-id", help="Optional existing sourcing_run_id.")
    parser.add_argument("--limit", type=int, default=5000)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--replace-run", action="store_true", help="Delete existing seeds for the run before writing.")
    return parser.parse_args()


def create_run(supabase, run_id: str, mode: str, settings, *, dry_run: bool) -> None:
    if dry_run:
        return
    supabase.table("sourcing_runs").upsert(
        {
            "sourcing_run_id": run_id,
            "run_type": mode,
            "status": "running",
            "started_at": dt.datetime.now(dt.UTC).isoformat(),
            "settings_snapshot": settings.__dict__,
        },
        on_conflict="sourcing_run_id",
    ).execute()


def build_recent_sales_seeds(supabase, settings, limit: int, *, planning_cache=None) -> list[dict[str, Any]]:
    cutoff = dt.datetime.now(dt.UTC) - dt.timedelta(days=settings.sales_lookback_days)
    orders = paginate_table(
        supabase,
        "amazon_sales_orders",
        "amazon_order_id,purchase_date,order_status",
        order_column="purchase_date",
        desc=True,
        max_rows=12000,
    )
    order_date_by_id = {
        row["amazon_order_id"]: row["purchase_date"]
        for row in orders
        if row.get("purchase_date") and str(row.get("purchase_date")) >= cutoff.isoformat()
    }
    profitability_rows = paginate_table(
        supabase,
        "amazon_sales_profitability",
        "amazon_order_id,asin,seller_sku,title,quantity,sale_price,amazon_fees_excluding_fulfillment,fulfillment_cost,data_status",
        max_rows=20000,
    )
    inventory_by_asin = latest_inventory_by_asin(supabase)
    catalog_by_asin = latest_catalog_context_by_asin(supabase)
    blocked_asins = fetch_blocked_asins(supabase)

    by_asin: dict[str, dict[str, Any]] = {}
    cutoff_60 = dt.datetime.now(dt.UTC) - dt.timedelta(days=60)
    for row in profitability_rows:
        asin = str(row.get("asin") or "").upper()
        sold_at = order_date_by_id.get(str(row.get("amazon_order_id") or ""))
        quantity = int(to_float(row.get("quantity"), 0))
        sale_price = to_float(row.get("sale_price"), 0)
        unit_sale_price = round(sale_price / quantity, 2) if quantity > 0 else 0
        if not asin or not sold_at or quantity <= 0 or unit_sale_price < settings.min_amazon_price:
            continue
        current = by_asin.setdefault(
            asin,
            {
                "asin": asin,
                "amazon_title": row.get("title") or asin,
                "amazon_image_url": None,
                "seller_sku": row.get("seller_sku"),
                "units_sold_60d": 0,
                "units_sold_lookback": 0,
                "last_sold_at": sold_at,
                "target_sale_price": unit_sale_price,
                "fee_samples": [],
            },
        )
        current["units_sold_lookback"] += quantity
        if sold_at >= cutoff_60.isoformat():
            current["units_sold_60d"] += quantity
        if sold_at > current["last_sold_at"]:
            current["last_sold_at"] = sold_at
            current["target_sale_price"] = unit_sale_price
        fees = abs(to_float(row.get("amazon_fees_excluding_fulfillment"), 0)) + abs(to_float(row.get("fulfillment_cost"), 0))
        if fees > 0:
            current["fee_samples"].append(round(fees / quantity, 2))

    planning_by_asin = latest_inventory_planning_by_asin(supabase, by_asin, cache=planning_cache)
    return finalize_seeds(
        by_asin.values(),
        inventory_by_asin,
        settings,
        limit,
        planning_by_asin,
        catalog_by_asin,
        supabase,
        blocked_asins=blocked_asins,
    )


def build_full_listing_seeds(supabase, settings, limit: int, *, planning_cache=None) -> list[dict[str, Any]]:
    listing_rows = paginate_table(
        supabase,
        "amazon_skus",
        (
            "asin,seller_sku,product_name,listing_status,item_status,condition,"
            "fulfillment_channel,marketplace_id,listing_price,last_listing_sync_at,updated_at"
        ),
        max_rows=20000,
        order_column="last_listing_sync_at",
        desc=True,
    )
    listing_context_by_sku = latest_listing_context_by_sku(supabase)
    listing_context_by_asin = latest_listing_context_by_asin(supabase)
    keepa_rows = paginate_table(
        supabase,
        "vw_latest_keepa_product_snapshot",
        "asin,captured_at,new_price_current_cents,buy_box_price_avg90_cents,buy_box_price_current_cents,title",
        max_rows=15000,
    )
    keepa_by_asin = {str(row.get("asin") or "").upper(): row for row in keepa_rows}
    wholesale_candidate_asins = {
        str(row.get("asin") or "").strip().upper()
        for row in paginate_table(
            supabase,
            "wholesale_amazon_candidates",
            "asin",
            max_rows=30000,
        )
        if row.get("asin")
    }
    inventory_by_asin = latest_inventory_by_asin(supabase)
    catalog_by_asin = latest_catalog_context_by_asin(supabase)
    blocked_asins = fetch_blocked_asins(supabase)

    by_asin: dict[str, dict[str, Any]] = {}
    marketplace=os.getenv('AMAZON_SP_API_MARKETPLACE_ID') or os.getenv('AMAZON_MARKETPLACE_ID') or 'ATVPDKIKX0DER'
    # Keep the prior FBA preference when both methods exist for an ASIN. Each
    # chosen SKU retains the method and marketplace of its own observed row.
    listing_rows=sorted(listing_rows,key=lambda row:fulfillment_method(row.get('fulfillment_channel'))!='FBA')
    for row in listing_rows:
        asin = str(row.get("asin") or "").upper()
        if not asin or asin in by_asin:
            continue
        method=fulfillment_method(row.get('fulfillment_channel'))
        if method is None or row.get('marketplace_id')!=marketplace or not row.get('seller_sku'):
            continue

        keepa = keepa_by_asin.get(asin, {})
        keepa_price = keepa_catalog_price(keepa)
        listing_price = to_float(row.get("listing_price"), 0)
        target_sale_price = keepa_price or listing_price
        if target_sale_price < settings.min_amazon_price:
            continue

        seller_sku = str(row.get("seller_sku") or "")
        listing_context = (listing_context_by_sku.get(seller_sku) or listing_context_by_asin.get(asin) or {}) if method=='FBA' else {}
        by_asin[asin] = {
            "asin": asin,
            "amazon_title": row.get("product_name") or keepa.get("title") or asin,
            "amazon_image_url": None,
            "seller_sku": seller_sku or None,
            "units_sold_lookback": 0,
            "last_sold_at": None,
            "target_sale_price": round(target_sale_price, 2),
            "units_sold_60d": 0,
            "fee_samples": [],
            "target_sale_price_source_override": "keepa_new_90d_avg" if keepa_price else "amazon_listing_price",
            "listing_warnings": {
                "issue_count": listing_context.get("issue_count"),
                "issue_severity": listing_context.get("issue_severity"),
                "listing_status": row.get("listing_status"),
                "item_status": row.get("item_status"),
                "fulfillment_channel": row.get("fulfillment_channel"),
            },
            "listing_source": {
                "source_table": "amazon_skus",
                "seller_sku": seller_sku or None,
                "marketplace_id": marketplace,
                "fulfillment_method": method,
                "last_listing_sync_at": row.get("last_listing_sync_at"),
                "updated_at": row.get("updated_at"),
            },
        }

    for asin, keepa in keepa_by_asin.items():
        if asin in by_asin:
            continue
        # Wholesale freshness intentionally fetches Keepa for every discovered
        # candidate, including incompatible and unselected alternatives. Those
        # snapshots are research evidence, not catalog ownership. Valid selected
        # wholesale ASINs enter through build_wholesale_catalog_seeds instead.
        if asin in wholesale_candidate_asins:
            continue
        if not is_recent_keepa_snapshot(keepa):
            continue

        keepa_price = keepa_catalog_price(keepa)
        if keepa_price < settings.min_amazon_price:
            continue

        by_asin[asin] = {
            "asin": asin,
            "amazon_title": keepa.get("title") or asin,
            "amazon_image_url": None,
            "seller_sku": None,
            "units_sold_lookback": 0,
            "last_sold_at": None,
            "target_sale_price": round(keepa_price, 2),
            "units_sold_60d": 0,
            "fee_samples": [],
            "target_sale_price_source_override": "keepa_new_90d_avg",
            "listing_warnings": {
                "listing_status": "known_catalog_keepa_only",
                "item_status": None,
                "fulfillment_channel": None,
            },
            "listing_source": {
                "source_table": "vw_latest_keepa_product_snapshot",
                "captured_at": keepa.get("captured_at"),
            },
        }

    planning_by_asin = latest_inventory_planning_by_asin(supabase, by_asin, cache=planning_cache)
    return finalize_seeds(
        by_asin.values(),
        inventory_by_asin,
        settings,
        limit,
        planning_by_asin,
        catalog_by_asin,
        supabase,
        blocked_asins=blocked_asins,
    )


def build_wholesale_catalog_seeds(supabase, settings, limit: int, *, planning_cache=None) -> list[dict[str, Any]]:
    """Build conservative catalog-priority seeds from current wholesale selections."""
    states = paginate_table(
        supabase,
        "wholesale_match_states",
        "supplier_product_id,marketplace_id,match_status,selected_candidate_id,selection_source",
        max_rows=10000,
    )
    states = [row for row in states if row.get("selected_candidate_id")]
    if not states:
        return []

    candidate_ids = [str(row["selected_candidate_id"]) for row in states]
    candidates: dict[str, dict[str, Any]] = {}
    for batch in chunked(candidate_ids, 100):
        rows = (
            supabase.table("wholesale_amazon_candidates")
            .select(
                "candidate_id,supplier_product_id,marketplace_id,asin,match_sources,"
                "compatibility_status,compatibility_reason_codes"
            )
            .in_("candidate_id", batch)
            .execute()
            .data
            or []
        )
        candidates.update({str(row["candidate_id"]): row for row in rows})

    product_ids = sorted({str(row["supplier_product_id"]) for row in states})
    products: dict[str, dict[str, Any]] = {}
    for batch in chunked(product_ids, 100):
        rows = (
            supabase.table("wholesale_supplier_products")
            .select("supplier_product_id,supplier_id,raw_title,raw_system")
            .in_("supplier_product_id", batch)
            .execute()
            .data
            or []
        )
        products.update({str(row["supplier_product_id"]): row for row in rows})

    supplier_ids = sorted({str(row.get("supplier_id")) for row in products.values() if row.get("supplier_id")})
    suppliers: dict[str, str] = {}
    for batch in chunked(supplier_ids, 100):
        rows = supabase.table("wholesale_suppliers").select("supplier_id,name").in_("supplier_id", batch).execute().data or []
        suppliers.update({str(row["supplier_id"]): str(row.get("name") or row["supplier_id"]) for row in rows})

    active_non_na = {
        str(row.get("supplier_product_id"))
        for row in paginate_table(
            supabase,
            "wholesale_product_classifications",
            "supplier_product_id,classification_code,classification_status",
            max_rows=10000,
        )
        if row.get("classification_code") == "non_na_version" and row.get("classification_status") == "active"
    }
    selected_asins = sorted({
        str(candidate.get("asin") or "").strip().upper()
        for state in states
        if (candidate := candidates.get(str(state.get("selected_candidate_id") or "")))
        and candidate.get("asin")
    })
    evidence = fetch_fresh_new_eligibility_by_asin(supabase, selected_asins)
    blocked_asins = fetch_blocked_asins(supabase)

    keepa_by_asin: dict[str, dict[str, Any]] = {}
    for batch in chunked(selected_asins, 100):
        rows = (
            supabase.table("vw_latest_keepa_product_snapshot")
            .select("asin,captured_at,new_price_current_cents,buy_box_price_avg90_cents,buy_box_price_current_cents,title")
            .in_("asin", batch)
            .execute()
            .data
            or []
        )
        keepa_by_asin.update({str(row.get("asin") or "").upper(): row for row in rows if row.get("asin")})

    by_asin: dict[str, dict[str, Any]] = {}
    for state in states:
        product_id = str(state.get("supplier_product_id") or "")
        candidate = candidates.get(str(state.get("selected_candidate_id") or ""))
        product = products.get(product_id) or {}
        if not wholesale_selection_is_seed_eligible(state, candidate, product_id, active_non_na, evidence, blocked_asins):
            continue
        asin = str(candidate.get("asin") or "").upper()
        keepa = keepa_by_asin.get(asin) or {}
        target_sale_price = keepa_catalog_price(keepa)
        if not is_recent_keepa_snapshot(keepa) or target_sale_price < settings.min_amazon_price:
            continue
        eligibility = evidence[asin]
        provenance = {
            "supplier_product_id": product_id,
            "supplier_id": product.get("supplier_id"),
            "supplier_name": suppliers.get(str(product.get("supplier_id") or "")),
            "selection_source": state.get("selection_source"),
            "selected_candidate_id": state.get("selected_candidate_id"),
            "candidate_match_sources": candidate.get("match_sources") or [],
        }
        current = by_asin.setdefault(
            asin,
            {
                "asin": asin,
                "amazon_title": keepa.get("title") or product.get("raw_title") or asin,
                "seller_sku": None,
                "units_sold_lookback": 0,
                "units_sold_60d": 0,
                "last_sold_at": None,
                "target_sale_price": round(target_sale_price, 2),
                "fee_samples": [],
                "target_sale_price_source_override": "keepa_new_90d_avg",
                "listing_source": {"source_table": "wholesale_match_states"},
                "wholesale_provenance": [],
                "eligibility_checked_at": eligibility.get("checked_at"),
                "eligibility_expires_at": eligibility.get("expires_at"),
                "raw_system": product.get("raw_system"),
            },
        )
        current["wholesale_provenance"].append(provenance)

    catalog_by_asin = latest_catalog_context_by_asin(supabase)
    inventory_by_asin = latest_inventory_by_asin(supabase)
    planning_by_asin = latest_inventory_planning_by_asin(supabase, by_asin, cache=planning_cache)
    provenance = {
        asin: sorted(
            row.pop("wholesale_provenance"),
            key=lambda item: (
                str(item.get("supplier_id") or ""),
                str(item.get("supplier_product_id") or ""),
                str(item.get("selected_candidate_id") or ""),
            ),
        )
        for asin, row in by_asin.items()
    }
    eligibility_times = {
        asin: (row.pop("eligibility_checked_at"), row.pop("eligibility_expires_at"), row.pop("raw_system"))
        for asin, row in by_asin.items()
    }
    seeds = finalize_seeds(
        by_asin.values(),
        inventory_by_asin,
        settings,
        limit,
        planning_by_asin,
        catalog_by_asin,
        supabase,
        blocked_asins=blocked_asins,
    )
    for seed in seeds:
        asin = seed["asin"]
        checked_at, expires_at, raw_system = eligibility_times[asin]
        seed["source_mode"] = "wholesale_catalog"
        seed["inventory_need_level"] = "low"
        seed["raw_context_json"].update({
            "source_modes": ["wholesale_catalog"],
            "wholesale_catalog": {
                "supplier_selections": provenance[asin],
                "eligibility_condition": "new_new",
                "eligibility_status": "eligible",
                "eligibility_checked_at": checked_at,
                "eligibility_expires_at": expires_at,
                "raw_system": raw_system,
                "priority_policy": "catalog_priority_without_invented_sales_velocity",
            },
        })
    return seeds


def wholesale_selection_is_seed_eligible(
    state: dict[str, Any],
    candidate: dict[str, Any] | None,
    product_id: str,
    active_non_na: set[str],
    eligibility_by_asin: dict[str, dict[str, Any]],
    blocked_asins: set[str],
) -> bool:
    if not candidate or state.get("match_status") != "matched":
        return False
    asin = str(candidate.get("asin") or "").strip().upper()
    reason_codes = set(candidate.get("compatibility_reason_codes") or [])
    return bool(
        asin
        and candidate.get("compatibility_status") == "compatible"
        and "identifier_and_platform_compatible" in reason_codes
        and product_id not in active_non_na
        and asin not in blocked_asins
        and (eligibility_by_asin.get(asin) or {}).get("eligibility_status") == "eligible"
    )


def eligibility_scope() -> tuple[str, str]:
    seller_id = str(os.getenv("AMAZON_SP_API_SELLER_ID") or os.getenv("AMAZON_SELLER_ID") or "").strip()
    marketplace_id = str(os.getenv("AMAZON_SP_API_MARKETPLACE_ID") or "").strip()
    if not seller_id or not marketplace_id:
        raise RuntimeError("Amazon seller and marketplace IDs are required for sourcing eligibility gating.")
    return seller_id, marketplace_id


def fetch_fresh_new_eligibility_by_asin(
    supabase,
    asins: list[str],
    *,
    now: dt.datetime | None = None,
    seller_id: str | None = None,
    marketplace_id: str | None = None,
) -> dict[str, dict[str, Any]]:
    if not asins:
        return {}
    if not seller_id or not marketplace_id:
        seller_id, marketplace_id = eligibility_scope()
    now = now or dt.datetime.now(dt.UTC)
    result: dict[str, dict[str, Any]] = {}
    for batch in chunked(sorted({str(asin).upper() for asin in asins if asin}), 100):
        rows = (
            supabase.table("amazon_listing_eligibility_evidence")
            .select("asin,eligibility_status,reason_codes,checked_at,expires_at")
            .eq("seller_id", seller_id)
            .eq("marketplace_id", marketplace_id)
            .eq("condition_type", "new_new")
            .in_("asin", batch)
            .execute()
            .data
            or []
        )
        for row in rows:
            expires_at = parse_datetime_utc(row.get("expires_at"))
            if expires_at and expires_at > now:
                result[str(row.get("asin") or "").upper()] = row
    return result


def fetch_fresh_restricted_asins(
    supabase,
    *,
    now: dt.datetime | None = None,
    seller_id: str | None = None,
    marketplace_id: str | None = None,
) -> set[str]:
    if not seller_id or not marketplace_id:
        seller_id, marketplace_id = eligibility_scope()
    now = now or dt.datetime.now(dt.UTC)
    rows: list[dict[str, Any]] = []
    for start in range(0, 30000, 1000):
        batch = (
            supabase.table("amazon_listing_eligibility_evidence")
            .select("asin,expires_at")
            .eq("seller_id", seller_id)
            .eq("marketplace_id", marketplace_id)
            .eq("condition_type", "new_new")
            .eq("eligibility_status", "restricted")
            .range(start, start + 999)
            .execute()
            .data
            or []
        )
        rows.extend(batch)
        if len(batch) < 1000:
            break
    return {
        str(row.get("asin") or "").upper()
        for row in rows
        if row.get("asin") and (parse_datetime_utc(row.get("expires_at")) or dt.datetime.min.replace(tzinfo=dt.UTC)) > now
    }


def parse_datetime_utc(value: Any) -> dt.datetime | None:
    if not value:
        return None
    try:
        parsed = dt.datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed.replace(tzinfo=dt.UTC) if parsed.tzinfo is None else parsed.astimezone(dt.UTC)


def keepa_catalog_price(keepa: dict[str, Any]) -> float:
    cents = (
        keepa.get("buy_box_price_avg90_cents")
        or keepa.get("buy_box_price_current_cents")
        or keepa.get("new_price_current_cents")
    )
    return to_float(cents, 0) / 100


def is_recent_keepa_snapshot(keepa: dict[str, Any], max_age_days: int = 7) -> bool:
    captured_at = keepa.get("captured_at")
    if not captured_at:
        return False
    try:
        parsed = dt.datetime.fromisoformat(str(captured_at).replace("Z", "+00:00"))
    except ValueError:
        return False
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=dt.UTC)
    return dt.datetime.now(dt.UTC) - parsed.astimezone(dt.UTC) <= dt.timedelta(days=max_age_days)


def latest_listing_context_by_sku(supabase) -> dict[str, dict[str, Any]]:
    rows = paginate_table(
        supabase,
        "vw_latest_amazon_listing_snapshot",
        "asin,seller_sku,issue_count,issue_severity,source,captured_at",
        max_rows=20000,
    )
    context: dict[str, dict[str, Any]] = {}
    for row in rows:
        seller_sku = str(row.get("seller_sku") or "")
        if seller_sku:
            context[seller_sku] = row
    return context


def latest_listing_context_by_asin(supabase) -> dict[str, dict[str, Any]]:
    rows = paginate_table(
        supabase,
        "vw_latest_amazon_listing_snapshot",
        "asin,issue_count,issue_severity,source,captured_at",
        max_rows=20000,
    )
    context: dict[str, dict[str, Any]] = {}
    for row in rows:
        asin = str(row.get("asin") or "").upper()
        if asin and asin not in context:
            context[asin] = row
    return context


def is_fba_listing(value: Any) -> bool:
    return fulfillment_method(value)=='FBA'


def latest_inventory_by_asin(supabase) -> dict[str, float]:
    inventory=latest_fba_inventory_by_asin(supabase)
    for asin,quantity in latest_mf_inventory_by_asin(supabase).items():
        inventory[asin]=inventory.get(asin,0)+quantity
    return inventory


def latest_mf_inventory_by_asin(supabase) -> dict[str,float]:
    marketplace=os.getenv('AMAZON_SP_API_MARKETPLACE_ID') or os.getenv('AMAZON_MARKETPLACE_ID') or 'ATVPDKIKX0DER'
    accounts=(supabase.table('amazon_mf_accounts').select('id').eq('configured',True)
        .eq('marketplace_id',marketplace).execute().data or [])
    ids=[a['id'] for a in accounts]
    inventory=defaultdict(float)
    if not ids:
        return {}
    for start in range(0,20000,1000):
        rows=(supabase.table('vw_mf_inventory_listings').select('account_id,seller_sku,condition,asin,amazon_listed_quantity')
            .in_('account_id',ids).eq('listing_state','in_stock')
            .order('account_id').order('seller_sku').order('condition').range(start,start+999).execute().data or [])
        for row in rows:
            if row.get('asin'):
                inventory[str(row['asin']).upper()]+=max(0,int(to_float(row.get('amazon_listed_quantity'),0)))
        if len(rows)<1000:
            return dict(inventory)
    raise RuntimeError('MF sourcing inventory read bound reached')


def latest_fba_inventory_by_asin(supabase) -> dict[str, float]:
    latest_response = (
        supabase.table("amazon_fba_inventory_snapshots")
        .select("captured_at")
        .order("captured_at", desc=True)
        .limit(1)
        .execute()
    )
    latest_captured_at = (latest_response.data or [{}])[0].get("captured_at")
    if not latest_captured_at:
        return {}

    rows: list[dict[str, Any]] = []
    start = 0
    page_size = 1000
    while True:
        end = start + page_size - 1
        response = (
            supabase.table("amazon_fba_inventory_snapshots")
            .select("asin,fulfillable_quantity")
            .eq("captured_at", latest_captured_at)
            .range(start, end)
            .execute()
        )
        batch = response.data or []
        rows.extend(batch)
        if len(batch) < page_size:
            break
        start += page_size

    inventory: dict[str, float] = defaultdict(float)
    for row in rows:
        asin = str(row.get("asin") or "").upper()
        if asin:
            inventory[asin] += to_float(row.get("fulfillable_quantity"), 0)
    return dict(inventory)


def amazon_images_for_asins(supabase, asins: list[str]) -> dict[str, str]:
    image_by_asin: dict[str, str] = {}
    unique_asins = sorted({asin.upper() for asin in asins if asin})
    for batch in chunked(unique_asins, 100):
        response = (
            supabase.table("vw_latest_amazon_listing_snapshot")
            .select("asin,raw_listing_json")
            .in_("asin", batch)
            .execute()
        )
        for row in response.data or []:
            asin = str(row.get("asin") or "").upper()
            if asin and (image_url := amazon_image_url(row)):
                image_by_asin[asin] = image_url

    missing = [asin for asin in unique_asins if asin not in image_by_asin]
    for batch in chunked(missing, 100):
        response = (
            supabase.table("vw_latest_keepa_product_snapshot")
            .select("asin,raw_keepa_json")
            .in_("asin", batch)
            .execute()
        )
        for row in response.data or []:
            asin = str(row.get("asin") or "").upper()
            if asin and asin not in image_by_asin and (image_url := keepa_image_url(row)):
                image_by_asin[asin] = image_url
    return image_by_asin


def amazon_image_url(row: dict[str, Any]) -> str | None:
    raw = row.get("raw_listing_json") or {}
    if not isinstance(raw, dict):
        return None
    summaries = raw.get("summaries") or []
    if not summaries:
        return None
    image = (summaries[0] or {}).get("mainImage") or {}
    return image.get("link")


def keepa_image_url(row: dict[str, Any]) -> str | None:
    raw = row.get("raw_keepa_json") or {}
    if not isinstance(raw, dict):
        return None
    images = raw.get("images")
    if isinstance(images, list):
        for image in images:
            if not isinstance(image, dict):
                continue
            image_name = image.get("l") or image.get("m") or image.get("s")
            if image_name:
                return f"https://images-na.ssl-images-amazon.com/images/I/{image_name}"
    images_csv = raw.get("imagesCSV")
    if not isinstance(images_csv, str) or not images_csv.strip():
        return None
    image_name = images_csv.split(",")[0].strip()
    if not image_name:
        return None
    return f"https://images-na.ssl-images-amazon.com/images/I/{image_name}"


def latest_inventory_planning_by_asin(supabase, asins, *, cache=None) -> dict[str, dict[str, Any]]:
    # Scope the cache to a single queue build, including ASINs with no report.
    # Never fall back to the historical scan if the RPC is unavailable.
    cache = {} if cache is None else cache
    wanted = sorted({str(asin).strip().upper() for asin in asins if asin and str(asin).strip()})
    for batch in chunked([asin for asin in wanted if asin not in cache], 100):
        rows = supabase.rpc("sourcing_latest_inventory_planning", {"requested_asins": batch}).execute().data
        if not isinstance(rows, list):
            raise ValueError("Invalid sourcing planning response")
        found = {}
        for row in rows:
            asin = row.get("asin")
            if asin not in batch or asin in found:
                raise ValueError("Unexpected or duplicate ASIN in sourcing planning response")
            found[asin] = row
        cache.update({asin: found.get(asin, {}) for asin in batch})
    return {asin: cache[asin] for asin in wanted if cache[asin]}


def latest_catalog_context_by_asin(supabase) -> dict[str, dict[str, Any]]:
    context: dict[str, dict[str, Any]] = {}
    listing_rows = paginate_table(
        supabase,
        "vw_latest_amazon_listing_snapshot",
        "asin,product_name",
        max_rows=15000,
    )
    for row in listing_rows:
        asin = str(row.get("asin") or "").upper()
        if not asin:
            continue
        context.setdefault(asin, {})["listing"] = row

    keepa_rows = paginate_table(
        supabase,
        "vw_latest_keepa_product_snapshot",
        "asin,title,product_group,category_tree_json",
        max_rows=15000,
    )
    for row in keepa_rows:
        asin = str(row.get("asin") or "").upper()
        if not asin:
            continue
        context.setdefault(asin, {})["keepa"] = row
    try:
        catalog_items = paginate_table(
            supabase,
            "amazon_catalog_item_identity_snapshots",
            "asin,product_type,normalized_platform,normalized_edition,normalized_release_date,normalized_release_year,normalized_region,normalized_format,package_quantity,variation_parent_asins,variation_child_asins,variation_theme,relevant_attributes_json,fetched_at,source_version",
            max_rows=15000,
        )
        for row in catalog_items:
            asin = str(row.get("asin") or "").upper()
            if asin:
                context.setdefault(asin, {})["amazon_catalog_item"] = row
    except APIError as error:
        if not is_missing_catalog_item_identity_table(error):
            raise
    return context


def is_missing_catalog_item_identity_table(error: APIError) -> bool:
    payload = getattr(error, "args", [{}])[0]
    text = str(payload)
    return "amazon_catalog_item_identity_snapshots" in text and ("PGRST205" in text or "42P01" in text or "does not exist" in text)


def finalize_seeds(
    rows,
    inventory_by_asin: dict[str, float],
    settings,
    limit: int,
    planning_by_asin: dict[str, dict[str, Any]],
    catalog_by_asin: dict[str, dict[str, Any]],
    supabase,
    *,
    blocked_asins: set[str] | None = None,
) -> list[dict[str, Any]]:
    seeds = []
    stale_stock_skipped = 0
    blocked_skipped = 0
    blocked_asins = blocked_asins or set()
    velocity_suppressions = fetch_active_velocity_suppressions(supabase)
    for row in rows:
        asin = str(row.get("asin") or "").upper()
        if asin in blocked_asins:
            blocked_skipped += 1
            continue
        velocity = to_float(row.get("units_sold_lookback"), 0) / max(settings.sales_lookback_days / 30, 1)
        if velocity_suppression_active_after_evaluation(supabase, velocity_suppressions.get(asin), velocity):
            continue
        inventory_units = inventory_by_asin.get(row["asin"], 0)
        planning = planning_by_asin.get(row["asin"]) or {}
        stale_stock = stale_in_stock_no_recent_sales(row["asin"], inventory_units, planning)
        if stale_stock["skip"]:
            stale_stock_skipped += 1
            continue

        months_supply = inventory_units / velocity if velocity > 0 else None
        need_level = inventory_need_level(months_supply, inventory_units, velocity)
        fee_samples = row.pop("fee_samples", [])
        units_sold_lookback = int(to_float(row.pop("units_sold_lookback", 0), 0))
        units_sold_60d = int(to_float(row.pop("units_sold_60d", 0), 0))
        listing_warnings = row.pop("listing_warnings", {})
        listing_source = row.pop("listing_source", {})
        target_sale_price_source_override = row.pop("target_sale_price_source_override", None)
        warning_flags = row.pop("warning_flags", [])
        estimated_fee_cost = round(sum(fee_samples) / len(fee_samples), 2) if fee_samples else None
        catalog_context = catalog_by_asin.get(row["asin"]) or {}
        platform_context = infer_platform_context(row["asin"], row.get("amazon_title"), catalog_context)
        video_game_context = catalog_video_game_context(catalog_context)
        seed = {
            **row,
            "current_inventory_units": inventory_units,
            "monthly_velocity": round(velocity, 2),
            "months_of_supply": round(months_supply, 2) if months_supply is not None else None,
            "inventory_need_level": need_level,
            "seed_id": str(uuid.uuid4()),
            "source_mode": "recent_sales" if row.get("last_sold_at") else "full_listings",
            "target_sale_price_source": (
                "most_recent_sale"
                if row.get("last_sold_at")
                else target_sale_price_source_override or "keepa_new_90d_avg"
            ),
            "units_sold_60d": units_sold_60d,
            "units_sold_90d": units_sold_lookback,
            "is_restricted": False,
            "is_suppressed": False,
            "is_return_heavy": False,
            "warning_flags": warning_flags,
            "raw_context_json": {
                **video_game_context,
                "estimated_fee_cost": estimated_fee_cost,
                "listing_warnings": listing_warnings,
                "listing_source": listing_source,
                "inferred_system": platform_context.get("system"),
                "inferred_system_source": platform_context.get("source"),
                "inventory_planning": stale_stock,
            },
        }
        if not is_video_game_seed(seed):
            continue
        from sourcing_platform_policy import platform_eligibility
        if platform_eligibility(seed)['result'] != 'pass':
            continue
        seeds.append(seed)
    seeds = sorted(seeds, key=lambda item: need_sort(item["inventory_need_level"], item["monthly_velocity"]), reverse=True)[:limit]
    image_by_asin = amazon_images_for_asins(supabase, [seed["asin"] for seed in seeds])
    for seed in seeds:
        seed["amazon_image_url"] = image_by_asin.get(seed["asin"])
    if stale_stock_skipped:
        print(f"Skipped stale in-stock/no-30-day-sale ASINs: {stale_stock_skipped}")
    if blocked_skipped:
        print(f"Skipped blocked sourcing ASINs: {blocked_skipped}")
    return seeds


def fetch_blocked_asins(supabase) -> set[str]:
    try:
        rows = paginate_table(supabase, "sourcing_blocked_asins", "asin")
    except APIError as error:
        if is_missing_blocked_asins_table(error):
            return set()
        raise
    return {str(row.get("asin") or "").strip().upper() for row in rows if row.get("asin")}


def fetch_active_velocity_suppressions(supabase) -> dict[str, dict[str, Any]]:
    try:
        rows = paginate_table(
            supabase,
            "sourcing_sales_velocity_suppressions",
            "suppression_id,asin,status,required_velocity,current_velocity,metric_window_days",
        )
    except APIError as error:
        if is_missing_velocity_suppressions_table(error):
            return {}
        raise
    return {
        str(row.get("asin") or "").strip().upper(): row
        for row in rows
        if str(row.get("status") or "") == "active" and row.get("asin")
    }


def is_missing_velocity_suppressions_table(error: APIError) -> bool:
    payload = getattr(error, "args", [{}])[0]
    text = str(payload)
    return "sourcing_sales_velocity_suppressions" in text and ("PGRST205" in text or "42P01" in text or "does not exist" in text)


def velocity_suppression_active_after_evaluation(supabase, suppression: dict[str, Any] | None, current_velocity: float) -> bool:
    if not suppression:
        return False
    required_velocity = to_float(suppression.get("required_velocity"), 0)
    now = dt.datetime.now(dt.UTC).isoformat()
    update = {
        "current_velocity": round(current_velocity, 4),
        "last_evaluated_at": now,
        "updated_at": now,
    }
    if current_velocity >= required_velocity:
        update.update({"status": "released", "reactivated_at": now})
        active = False
    else:
        active = True
    supabase.table("sourcing_sales_velocity_suppressions").update(update).eq(
        "suppression_id",
        suppression["suppression_id"],
    ).execute()
    return active


def is_missing_blocked_asins_table(error: APIError) -> bool:
    payload = getattr(error, "args", [{}])[0]
    text = str(payload)
    return "sourcing_blocked_asins" in text and ("PGRST205" in text or "42P01" in text or "does not exist" in text)


def stale_in_stock_no_recent_sales(asin: str, inventory_units: float, planning: dict[str, Any]) -> dict[str, Any]:
    raw = planning.get("raw_planning_json") or {}
    aged_31_to_60 = raw_number(raw.get("inv-age-31-to-60-days"))
    aged_61_to_90 = raw_number(raw.get("inv-age-61-to-90-days"))
    aged_91_to_180 = to_float(planning.get("inv_age_91_to_180_days"), 0)
    aged_181_to_270 = to_float(planning.get("inv_age_181_to_270_days"), 0)
    aged_271_to_365 = to_float(planning.get("inv_age_271_to_365_days"), 0)
    aged_365_plus = to_float(planning.get("inv_age_365_plus_days"), 0)
    aged_over_30 = aged_31_to_60 + aged_61_to_90 + aged_91_to_180 + aged_181_to_270 + aged_271_to_365 + aged_365_plus
    sales_30 = to_float(planning.get("sales_shipped_last_30_days"), 0) or raw_number(raw.get("sales-shipped-last-30-days"))
    skip = inventory_units > 0 and aged_over_30 > 0 and sales_30 <= 0
    return {
        "asin": asin,
        "skip": skip,
        "current_inventory_units": inventory_units,
        "aged_units_over_30_days": aged_over_30,
        "sales_shipped_last_30_days": sales_30,
        "snapshot_date": planning.get("snapshot_date"),
    }


def infer_platform_context(asin: str, amazon_title: Any, context: dict[str, Any]) -> dict[str, str | None]:
    catalog_item = context.get("amazon_catalog_item") or {}
    catalog_platform = normalize_system(str(catalog_item.get("normalized_platform") or ""))
    if catalog_platform:
        return {"system": catalog_platform, "source": "amazon_catalog_item"}

    title_system = detect_system_from_title(str(amazon_title or ""))
    if title_system:
        return {"system": title_system, "source": "amazon_title"}

    listing = context.get("listing") or {}
    keepa = context.get("keepa") or {}
    candidates = [
        ("amazon_listing_product_name", listing.get("product_name")),
        ("keepa_title", keepa.get("title")),
        ("keepa_product_group", keepa.get("product_group")),
        ("keepa_category_tree", flatten_text(keepa.get("category_tree_json"))),
    ]
    for source, value in candidates:
        system = normalize_system(str(value or "")) or detect_system_from_title(str(value or ""))
        if system:
            return {"system": system, "source": source}
    return {"system": None, "source": None}


def catalog_video_game_context(context: dict[str, Any]) -> dict[str, Any]:
    keepa = context.get("keepa") or {}
    catalog_item = context.get("amazon_catalog_item") or {}
    product_group = str(keepa.get("product_group") or "").strip()
    category_tree = flatten_text(keepa.get("category_tree_json"))
    return {
        "amazon_catalog_identity": catalog_item or None,
        "keepa_product_group": product_group or None,
        "keepa_category_tree": category_tree or None,
    }


def is_video_game_seed(seed: dict[str, Any]) -> bool:
    raw_context = seed.get("raw_context_json") if isinstance(seed.get("raw_context_json"), dict) else {}
    product_group = str(raw_context.get("keepa_product_group") or "").strip().casefold()
    category_tree = str(raw_context.get("keepa_category_tree") or "").strip().casefold()

    if product_group in VIDEO_GAME_PRODUCT_GROUPS:
        return True
    if "video games" in category_tree:
        return True
    if product_group in NON_VIDEO_GAME_PRODUCT_GROUPS:
        return False
    if any(term in category_tree for term in NON_VIDEO_GAME_CATEGORY_TERMS):
        return False

    title = str(seed.get("amazon_title") or "")
    inferred_system = normalize_system(str(raw_context.get("inferred_system") or ""))
    return bool(inferred_system or detect_system_from_title(title))


def flatten_text(value: Any) -> str:
    parts: list[str] = []
    collect_text(value, parts)
    return " ".join(parts)


def collect_text(value: Any, parts: list[str]) -> None:
    if value is None:
        return
    if isinstance(value, (str, int, float)):
        parts.append(str(value))
        return
    if isinstance(value, dict):
        for item in value.values():
            collect_text(item, parts)
        return
    if isinstance(value, list):
        for item in value:
            collect_text(item, parts)


def raw_number(value: Any) -> float:
    return to_float(value, 0)


def inventory_need_level(months_supply: float | None, inventory_units: float, velocity: float) -> str:
    if inventory_units <= 0:
        return "critical"
    if velocity <= 0:
        return "low"
    if months_supply is not None and months_supply < 1:
        return "critical"
    if months_supply is not None and months_supply < 2:
        return "high"
    if months_supply is not None and months_supply < 4:
        return "medium"
    return "low"


def need_sort(level: str, velocity: float) -> tuple[int, float]:
    return ({"critical": 4, "high": 3, "medium": 2, "low": 1}.get(level, 0), velocity)


if __name__ == "__main__":
    raise SystemExit(main())
