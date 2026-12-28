"""Read-only validation of exact InventoryLab sale-cost evidence. No database writes."""
from __future__ import annotations
from collections import Counter
from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo
PACIFIC = ZoneInfo("America/Los_Angeles")
DATE_FORMAT = "%m/%d/%Y %I:%M:%S %p"
REPORT_SOURCE = "amazon_spapi_report_GET_FLAT_FILE_ALL_ORDERS_DATA_BY_ORDER_DATE_GENERAL"

def review_dates(order, row, *, reviewed_collapsed_accounting_basis=False, exported_at):
    """Retain both timestamps; a reviewed accounting event never replaces purchase date."""
    purchase = datetime.fromisoformat(order["purchase_date"])
    if purchase.tzinfo is None or exported_at.tzinfo is None:
        raise ValueError("Timestamp timezone required")
    placed, shipped, posted = [datetime.strptime(row[k], DATE_FORMAT) for k in ("Order Placed", "Order Shipped", "Date Posted")]
    canonical = purchase.astimezone(PACIFIC).replace(tzinfo=None)
    if placed == canonical:
        basis = "exact_pacific_purchase_timestamp"
    else:
        raw = order.get("raw_order_json") or {}
        if not reviewed_collapsed_accounting_basis or order.get("source") != REPORT_SOURCE:
            raise ValueError("Accounting date basis not reviewed")
        if datetime.fromisoformat(raw.get("purchase-date", "")) != purchase:
            raise ValueError("Canonical/raw purchase timestamp conflict")
        if not placed == shipped == posted:
            raise ValueError("Unexplained separate date fields")
        event = posted.replace(tzinfo=PACIFIC)
        if event < purchase or event > exported_at:
            raise ValueError("Accounting timestamp outside purchase/export chronology")
        basis = "reviewed_collapsed_pacific_accounting_timestamp"
    return {"basis": basis, "canonical_purchase_date": order["purchase_date"],
            "source_order_placed": row["Order Placed"], "source_order_shipped": row["Order Shipped"],
            "source_date_posted": row["Date Posted"], "source_timezone": "America/Los_Angeles"}

def line_cost(row):
    value = Decimal(row["Buy Cost"].replace(",", "").replace("(", "-").replace(")", ""))
    value = abs(value)
    if not value.is_finite() or value <= 0:
        raise ValueError("Positive documented cost required")
    return value

def reviewed_export_sku(source, canonical, *, reviewed_leading_zero_wrapper=False, quoted_variant_exists=False):
    """Accept only a specifically reviewed leading-zero export quote wrapper."""
    if source == canonical:
        return canonical
    if (reviewed_leading_zero_wrapper and not quoted_variant_exists
            and canonical.startswith("0") and '"' not in canonical
            and source == '"' + canonical + '"'):
        return canonical
    raise ValueError("Exact MSKU conflict or unreviewed wrapper")

def match_exact_group(order, items, exports, *, positive_item_ids=(), reviewed_leading_zero_wrapper=False, quoted_variant_exists=False):
    """Match complete order/SKU groups; zero canceled siblings never consume cost."""
    if order.get("is_replacement_order"):
        raise ValueError("Replacement order")
    channel = {"AFN": "FBA", "AMAZON": "FBA", "MFN": "MFN", "MERCHANT": "MFN"}.get(order["fulfillment_channel"].upper())
    if not channel or not items or not exports:
        raise ValueError("Missing scoped evidence")
    first = items[0]
    key = (order["amazon_order_id"], first["seller_sku"], first["asin"])
    shipped = []
    for item in items:
        if (item["amazon_order_id"], item["seller_sku"], item["asin"]) != key:
            raise ValueError("Mixed raw identity")
        status = (item.get("raw_order_item_json") or {}).get("item-status", "")
        qty = item["quantity_shipped"]
        if qty == 0 and item["quantity_ordered"] == 0 and status.lower() in ("cancelled", "canceled"):
            continue
        if qty <= 0 or (status and status.lower() != "shipped"):
            raise ValueError("Unverified shipped quantity")
        if item["amazon_order_item_id"] in positive_item_ids:
            raise ValueError("Preserve existing positive cost")
        shipped.append(item)
    if len({i["amazon_order_item_id"] for i in shipped}) != len(shipped):
        raise ValueError("Duplicate raw identity")
    if len({(e["file_sha256"],e["line"]) for e in exports}) != len(exports):
        raise ValueError("Duplicate source record")
    for e in exports:
        r = e["row"]
        export_sku = reviewed_export_sku(r["MSKU"], first["seller_sku"], reviewed_leading_zero_wrapper=reviewed_leading_zero_wrapper, quoted_variant_exists=quoted_variant_exists)
        if (r["Order ID"],export_sku,r["ASIN"]) != key or e["channel"] != channel:
            raise ValueError("Exact export identity/channel conflict")
        if int(r["Quantity Shipped"]) <= 0:
            raise ValueError("Nonpositive export quantity")
        line_cost(r)
    if Counter(i["quantity_shipped"] for i in shipped) != Counter(int(e["row"]["Quantity Shipped"]) for e in exports):
        raise ValueError("Incomplete or conflicting group quantities")
    pairs = []
    for qty in sorted({i["quantity_shipped"] for i in shipped}):
        left = sorted((i for i in shipped if i["quantity_shipped"] == qty),key=lambda i:i["amazon_order_item_id"])
        right = sorted((e for e in exports if int(e["row"]["Quantity Shipped"]) == qty),key=lambda e:e["line"])
        if len(right)>1 and len({line_cost(e["row"]) for e in right}) != 1:
            raise ValueError("Ambiguous unequal costs for identical quantity")
        pairs.extend(zip(left,right))
    return pairs

def reported_refund_identity(items, total_reported_quantity):
    """Bound reported refund identity only; never infer physical return or net profit."""
    candidates = [i for i in items if not (i.get("quantity_shipped") == 0
        and i.get("quantity_ordered") == 0
        and ((i.get("raw_order_item_json") or {}).get("item-status") or "").lower() in ("cancelled", "canceled"))]
    if len(candidates) != 1 or total_reported_quantity < 0:
        return None
    item = candidates[0]
    if str(item.get("amazon_order_item_id") or "") in ("", "0") or not item.get("quantity_shipped") or total_reported_quantity > item["quantity_shipped"]:
        return None
    return item
