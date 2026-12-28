import os
import base64
import requests
from ebay_trading import post as trading_post
import xml.etree.ElementTree as ET
import argparse
import json
from ebay_browse_budget import EbayQuotaPaused
from ebay_provider_errors import EbayRateLimitedError
from decimal import Decimal, ROUND_HALF_UP
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
from dotenv import load_dotenv
from supabase import create_client

try:
    from ebay_listing_images import attach_listing_images, image_metadata, listing_picture_urls, IMAGE_METADATA_KEY
except ImportError:
    from integrations.ebay_listing_images import attach_listing_images, image_metadata, listing_picture_urls, IMAGE_METADATA_KEY

try:
    from system_detection import detect_system_from_title, normalize_system
except ImportError:
    from integrations.system_detection import detect_system_from_title, normalize_system

try:
    from status_logic import derive_purchase_item_status, has_usable_tracking_number
except ImportError:
    from integrations.status_logic import derive_purchase_item_status, has_usable_tracking_number


try:
    from ebay_purchase_condition import ConditionResolver, refresh_tracked_unknown, KEY as CONDITION_EVIDENCE_KEY
except ImportError:
    from integrations.ebay_purchase_condition import ConditionResolver, refresh_tracked_unknown, KEY as CONDITION_EVIDENCE_KEY

def purchase_condition_snapshot(item_id, purchased_at):
    if not purchased_at:
        return None
    rows = (supabase.table("sourcing_listing_snapshots")
        .select("listing_snapshot_id,ebay_item_id,ebay_condition_id,ebay_condition,captured_at")
        .eq("ebay_legacy_item_id", item_id).lte("captured_at", purchased_at)
        .order("captured_at", desc=True).limit(2).execute().data or [])
    # Non-variation identity only; conflicting evidence stays unresolved.
    rows = [r for r in rows if r.get("ebay_item_id") in (item_id, "v1|"+item_id+"|0")]
    if not rows or len({r.get("ebay_condition_id") for r in rows}) != 1:
        return None
    return rows[0]

CONDITION_RESOLVER = None

DEFAULT_DAYS_BACK = 7
DEFAULT_MISSING_TRACKING_LOOKBACK_DAYS = 90
DEFAULT_MISSING_TRACKING_LIMIT = 250
LOCAL_TIMEZONE = "America/Los_Angeles"
SKIP_EXISTING_ORDERS_WITH_TRACKING = True
WORKFLOW_LOCKED_STATUSES = {
    "cancelled",
    "listed",
    "received",
    "return_opened",
    "return_pending",
}

load_dotenv()
load_dotenv(".env.local", override=True)

client_id = os.environ["EBAY_CLIENT_ID"].strip()
client_secret = os.environ["EBAY_CLIENT_SECRET"].strip()
refresh_token = os.environ["EBAY_REFRESH_TOKEN"].strip()

supabase = create_client(
    os.environ["SUPABASE_URL"],
    os.environ["SUPABASE_SERVICE_ROLE_KEY"]
)

TRADING_ENDPOINT = "https://api.ebay.com/ws/api.dll"
BUY_BROWSE_LEGACY_ITEM_ENDPOINT = "https://api.ebay.com/buy/browse/v1/item/get_item_by_legacy_id"
COMPATIBILITY_LEVEL = "1423"
SITE_ID = "0"
ITEM_ASPECT_CACHE = {}
ITEM_PICTURE_CACHE = {}
MAX_LISTING_IMAGE_LOOKUPS = 25
IMAGE_ENRICHMENT_PAUSE = None
IMAGE_DEFERRED_IDS = set()


def transaction_with_listing_images(transaction, access_token, existing_item):
    global IMAGE_ENRICHMENT_PAUSE
    raw = element_to_dict(transaction)
    item_id = transaction_item_id(transaction)
    saved = image_metadata((existing_item or {}).get("raw_import_json"))
    image_error=None
    if saved and saved.get("ItemID") == item_id and saved.get("PictureURL"):
        raw[IMAGE_METADATA_KEY] = saved
        return raw
    # Bound extra provider work per sync; image failures must never stop ingestion.
    if not IMAGE_ENRICHMENT_PAUSE and item_id not in ITEM_PICTURE_CACHE and len(ITEM_PICTURE_CACHE) < MAX_LISTING_IMAGE_LOOKUPS:
        ITEM_PICTURE_CACHE[item_id] = []
        try:
            ITEM_PICTURE_CACHE[item_id] = listing_picture_urls(access_token, item_id)
        except (EbayQuotaPaused, EbayRateLimitedError) as exc:
            # Optional URL metadata must never spend operational reserves or
            # interrupt required order/line persistence. Stop this background
            # lookup family for the invocation; essential GetOrders is untouched.
            IMAGE_ENRICHMENT_PAUSE = {'reason': exc.reason, 'resource': exc.resource, 'retry_at': exc.retry_at}
            print('Optional listing image metadata deferred; buyer purchase ingestion continues: ' +
                  json.dumps(IMAGE_ENRICHMENT_PAUSE), flush=True)
        except Exception as exc:
            image_error={'reason':'optional_metadata_'+type(exc).__name__,
                'resource':getattr(exc,'resource','buy.browse'),'retry_at':getattr(exc,'retry_at',None)}
            print(f"eBay listing images unavailable for {item_id}: {type(exc).__name__}")
    result = attach_listing_images(raw, item_id, ITEM_PICTURE_CACHE.get(item_id, []))
    if (IMAGE_ENRICHMENT_PAUSE or image_error) and not image_metadata(result):
        IMAGE_DEFERRED_IDS.add(item_id)
        result['mbop_listing_image_lookup'] = dict(IMAGE_ENRICHMENT_PAUSE or image_error, status='deferred', item_id=item_id)
    return result


def iso(dt):
    return (
        dt.astimezone(timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )


def strip_namespace(tag):
    return tag.split("}", 1)[-1] if "}" in tag else tag


def child_text(parent, name):
    if parent is None or name is None:
        return None

    for child in list(parent):
        if strip_namespace(child.tag) == name:
            return child.text

    return None


def find_first(parent, name):
    if parent is None:
        return None

    for elem in parent.iter():
        if strip_namespace(elem.tag) == name:
            return elem

    return None


def find_all(parent, name):
    if parent is None:
        return []

    return [
        elem
        for elem in parent.iter()
        if strip_namespace(elem.tag) == name
    ]


def element_to_dict(elem):
    tag = strip_namespace(elem.tag)
    children = list(elem)

    if not children:
        return elem.text

    result = {}

    for child in children:
        child_tag = strip_namespace(child.tag)
        child_value = element_to_dict(child)

        if child_tag in result:
            if not isinstance(result[child_tag], list):
                result[child_tag] = [result[child_tag]]
            result[child_tag].append(child_value)
        else:
            result[child_tag] = child_value

    return {tag: result}


def parse_money(value):
    if value is None:
        return Decimal("0.00")

    try:
        return Decimal(str(value)).quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP,
        )
    except Exception:
        return Decimal("0.00")


def decimal_to_float(value):
    if value is None:
        return None

    return float(
        Decimal(value).quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP,
        )
    )


def get_access_token():
    credentials = f"{client_id}:{client_secret}"
    encoded = base64.b64encode(
        credentials.encode("utf-8")
    ).decode("utf-8")

    response = requests.post(
        "https://api.ebay.com/identity/v1/oauth2/token",
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
            "Authorization": f"Basic {encoded}",
        },
        data={
            "grant_type": "refresh_token",
            "refresh_token": refresh_token,
            "scope": "https://api.ebay.com/oauth/api_scope",
        },
        timeout=120,
    )

    response.raise_for_status()
    return response.json()["access_token"]


BROWSE_QUOTA_PAUSED = False

def get_browse_item_details(access_token, legacy_item_id):
    global BROWSE_QUOTA_PAUSED
    if BROWSE_QUOTA_PAUSED: return {}
    from ebay_sourcing_search import get_with_retries, EbayRateLimitedError, EbayTransientError
    item_id = str(legacy_item_id or "").strip()
    if not item_id:
        return {}

    if item_id in ITEM_ASPECT_CACHE:
        return ITEM_ASPECT_CACHE[item_id]

    try:
        response, _metrics = get_with_retries(
            BUY_BROWSE_LEGACY_ITEM_ENDPOINT,
            call_type='detail',
            headers={
                "Authorization": f"Bearer {access_token}",
                "X-EBAY-C-MARKETPLACE-ID": "EBAY_US",
            },
            params={"legacy_item_id": item_id},
            timeout=30,
        )
        if not response.ok:
            print(f"eBay Browse item detail skipped for {item_id}: HTTP {response.status_code}")
            ITEM_ASPECT_CACHE[item_id] = {}
            return {}
        detail = response.json()
    except EbayRateLimitedError as exc:
        BROWSE_QUOTA_PAUSED=True
        print(f'eBay Browse enrichment paused; buyer purchase ingestion continues: {exc}',flush=True)
        detail={}
    except (requests.RequestException,EbayTransientError) as exc:
        print(f"eBay Browse item detail skipped for {item_id}: {exc}")
        detail = {}

    ITEM_ASPECT_CACHE[item_id] = detail
    return detail


def system_from_browse_item_details(detail):
    for aspect in detail.get("localizedAspects") or []:
        name = str(aspect.get("name") or "").strip().casefold()
        if name != "platform":
            continue
        system = normalize_system(aspect.get("value"))
        if system:
            return system
    return None


def parse_args():
    parser = argparse.ArgumentParser(description="Sync eBay buyer purchases into MBOP.")
    parser.add_argument(
        "--days-back",
        type=int,
        default=DEFAULT_DAYS_BACK,
        help="Create-time window for new/recent eBay buyer orders.",
    )
    parser.add_argument(
        "--missing-tracking-lookback-days",
        type=int,
        default=DEFAULT_MISSING_TRACKING_LOOKBACK_DAYS,
        help="Local order-date window for existing orders that still need tracking refresh.",
    )
    parser.add_argument(
        "--missing-tracking-limit",
        type=int,
        default=DEFAULT_MISSING_TRACKING_LIMIT,
        help="Maximum existing no-tracking order IDs to refresh by eBay order id.",
    )
    return parser.parse_args()


def get_buyer_orders(access_token, days_back=DEFAULT_DAYS_BACK):
    end = datetime.now(timezone.utc)
    start = end - timedelta(days=days_back)

    headers = {
        "Content-Type": "text/xml",
        "X-EBAY-API-CALL-NAME": "GetOrders",
        "X-EBAY-API-COMPATIBILITY-LEVEL": COMPATIBILITY_LEVEL,
        "X-EBAY-API-SITEID": SITE_ID,
        "X-EBAY-API-IAF-TOKEN": access_token,
    }

    all_orders = []
    page_number = 1
    total_pages = 1

    while page_number <= total_pages:
        print(f"Fetching eBay orders page {page_number} of {total_pages}...")

        xml_body = f"""<?xml version="1.0" encoding="utf-8"?>
<GetOrdersRequest xmlns="urn:ebay:apis:eBLBaseComponents">
  <RequesterCredentials>
    <eBayAuthToken>{access_token}</eBayAuthToken>
  </RequesterCredentials>
  <CreateTimeFrom>{iso(start)}</CreateTimeFrom>
  <CreateTimeTo>{iso(end)}</CreateTimeTo>
  <OrderRole>Buyer</OrderRole>
  <OrderStatus>All</OrderStatus>
  <DetailLevel>ReturnAll</DetailLevel>
  <Pagination>
    <EntriesPerPage>100</EntriesPerPage>
    <PageNumber>{page_number}</PageNumber>
  </Pagination>
</GetOrdersRequest>"""

        response = trading_post(
            TRADING_ENDPOINT,
            headers=headers,
            data=xml_body,
            timeout=120,
        )

        response.raise_for_status()
        root = ET.fromstring(response.text)

        ack = None
        for elem in root.iter():
            if strip_namespace(elem.tag) == "Ack":
                ack = elem.text
                break

        if ack not in ["Success", "Warning"]:
            print("Trading API Ack:", ack)
            for elem in root.iter():
                if strip_namespace(elem.tag) == "LongMessage":
                    print("Error:", elem.text)
            break

        pagination_result = find_first(root, "PaginationResult")
        if pagination_result is not None:
            total_pages_text = child_text(
                pagination_result,
                "TotalNumberOfPages"
            )

            try:
                total_pages = int(total_pages_text)
            except Exception:
                total_pages = 1

        page_orders = []
        for elem in root.iter():
            if strip_namespace(elem.tag) == "Order":
                page_orders.append(elem)

        print(f"Orders retrieved on page {page_number}: {len(page_orders)}")

        all_orders.extend(page_orders)
        page_number += 1

    print(f"Total orders retrieved across all pages: {len(all_orders)}")
    return all_orders


def get_buyer_orders_by_order_ids(access_token, order_ids):
    cleaned_order_ids = [str(order_id).strip() for order_id in order_ids if str(order_id or "").strip()]
    if not cleaned_order_ids:
        return []

    headers = {
        "Content-Type": "text/xml",
        "X-EBAY-API-CALL-NAME": "GetOrders",
        "X-EBAY-API-COMPATIBILITY-LEVEL": COMPATIBILITY_LEVEL,
        "X-EBAY-API-SITEID": SITE_ID,
        "X-EBAY-API-IAF-TOKEN": access_token,
    }

    all_orders = []
    for chunk_start in range(0, len(cleaned_order_ids), 20):
        chunk = cleaned_order_ids[chunk_start:chunk_start + 20]
        order_id_xml = "\n".join(f"    <OrderID>{order_id}</OrderID>" for order_id in chunk)
        print(f"Fetching eBay no-tracking order IDs {chunk_start + 1}-{chunk_start + len(chunk)}...")

        xml_body = f"""<?xml version="1.0" encoding="utf-8"?>
<GetOrdersRequest xmlns="urn:ebay:apis:eBLBaseComponents">
  <RequesterCredentials>
    <eBayAuthToken>{access_token}</eBayAuthToken>
  </RequesterCredentials>
  <OrderIDArray>
{order_id_xml}
  </OrderIDArray>
  <OrderRole>Buyer</OrderRole>
  <OrderStatus>All</OrderStatus>
  <DetailLevel>ReturnAll</DetailLevel>
</GetOrdersRequest>"""

        response = trading_post(
            TRADING_ENDPOINT,
            headers=headers,
            data=xml_body,
            timeout=120,
        )
        response.raise_for_status()
        root = ET.fromstring(response.text)

        ack = None
        for elem in root.iter():
            if strip_namespace(elem.tag) == "Ack":
                ack = elem.text
                break

        if ack not in ["Success", "Warning"]:
            print("Trading API Ack:", ack)
            for elem in root.iter():
                if strip_namespace(elem.tag) == "LongMessage":
                    print("Error:", elem.text)
            continue

        page_orders = [
            elem
            for elem in root.iter()
            if strip_namespace(elem.tag) == "Order"
        ]
        all_orders.extend(page_orders)

    print(f"No-tracking orders retrieved by ID: {len(all_orders)}")
    return all_orders


def get_existing_purchase(order_id):
    result = (
        supabase.table("purchases")
        .select("purchase_id, order_date")
        .eq("supplier_order_id", order_id)
        .limit(1)
        .execute()
    )

    if result.data:
        return result.data[0]

    return None


def get_existing_purchase_by_transaction_line_ids(line_ids):
    cleaned_line_ids = [
        str(line_id or "").strip()
        for line_id in line_ids
        if str(line_id or "").strip()
    ]
    if not cleaned_line_ids:
        return None

    result = (
        supabase.table("purchase_items")
        .select("purchase_id,purchases(purchase_id,order_date,supplier_order_id)")
        .in_("supplier_sku", cleaned_line_ids)
        .limit(5)
        .execute()
    )

    for row in result.data or []:
        purchase = row.get("purchases") or {}
        supplier_order_id = str(purchase.get("supplier_order_id") or "").strip()
        if supplier_order_id and supplier_order_id in cleaned_line_ids:
            return {
                "purchase_id": purchase.get("purchase_id") or row.get("purchase_id"),
                "order_date": purchase.get("order_date"),
                "supplier_order_id": supplier_order_id,
            }

    for row in result.data or []:
        purchase = row.get("purchases") or {}
        return {
            "purchase_id": purchase.get("purchase_id") or row.get("purchase_id"),
            "order_date": purchase.get("order_date"),
            "supplier_order_id": purchase.get("supplier_order_id"),
        }

    return None


def get_existing_purchase_for_order(order, order_id, transactions):
    line_ids = [
        transaction_line_id(transaction)
        for transaction in transactions
        if transaction_line_id(transaction)
    ]
    line_match = get_existing_purchase_by_transaction_line_ids(line_ids)
    if line_match:
        return line_match
    return get_existing_purchase(order_id)


def purchase_has_tracking(purchase_id):
    shipment_result = (
        supabase.table("inbound_shipments")
        .select("inbound_shipment_id,tracking_number")
        .eq("purchase_id", purchase_id)
        .limit(20)
        .execute()
    )

    if any(has_usable_tracking_number(row.get("tracking_number")) for row in shipment_result.data or []):
        return True

    item_result = (
        supabase.table("purchase_items")
        .select("item_id,tracking_number")
        .eq("purchase_id", purchase_id)
        .limit(50)
        .execute()
    )

    return any(has_usable_tracking_number(row.get("tracking_number")) for row in item_result.data or [])


def purchase_tracking_numbers(purchase_id):
    tracking_numbers = set()

    shipment_result = (
        supabase.table("inbound_shipments")
        .select("tracking_number")
        .eq("purchase_id", purchase_id)
        .limit(100)
        .execute()
    )
    for row in shipment_result.data or []:
        tracking_number = clean_tracking_value(row.get("tracking_number"))
        if tracking_number:
            tracking_numbers.add(tracking_number)

    item_result = (
        supabase.table("purchase_items")
        .select("tracking_number")
        .eq("purchase_id", purchase_id)
        .limit(100)
        .execute()
    )
    for row in item_result.data or []:
        tracking_number = clean_tracking_value(row.get("tracking_number"))
        if tracking_number:
            tracking_numbers.add(tracking_number)

    return tracking_numbers


def clean_tracking_value(value):
    tracking_number = str(value or "").strip()
    return tracking_number if has_usable_tracking_number(tracking_number) else None


def purchase_has_all_tracking(purchase_id, tracking_candidates):
    candidate_tracking = {
        tracking_number
        for tracking_number in (
            clean_tracking_value(candidate.get("tracking_number"))
            for candidate in tracking_candidates
        )
        if tracking_number
    }

    if not candidate_tracking:
        return purchase_has_tracking(purchase_id)

    return candidate_tracking.issubset(purchase_tracking_numbers(purchase_id))


def fetch_no_tracking_order_ids(days_back, limit):
    cutoff = (
        datetime.now(ZoneInfo(LOCAL_TIMEZONE)) - timedelta(days=max(days_back, 1))
    ).date().isoformat()

    result = (
        supabase.table("purchases")
        .select("purchase_id,supplier_order_id,order_date,purchase_items(item_id,tracking_number,current_status)")
        .eq("supplier", "eBay")
        .gte("order_date", cutoff)
        .order("order_date", desc=True)
        .limit(max(limit, 1))
        .execute()
    )

    order_ids = []
    for purchase in result.data or []:
        supplier_order_id = str(purchase.get("supplier_order_id") or "").strip()
        if not supplier_order_id:
            continue

        items = purchase.get("purchase_items") or []
        active_items = [
            item for item in items
            if (item.get("current_status") or "").strip().lower()
            not in WORKFLOW_LOCKED_STATUSES
        ]
        if not active_items:
            continue

        if any(has_usable_tracking_number(item.get("tracking_number")) for item in active_items):
            continue

        order_ids.append(supplier_order_id)

    return order_ids


def get_existing_purchase_items(purchase_id):
    result = (
        supabase.table("purchase_items")
        .select(
            "item_id,title,quantity,supplier_sku,raw_import_json,created_at,"
            "asin,target_price,system,tracking_number,condition,"
            "supplier_listing_url,current_status,unit_cost,"
            "manual_title_override,manual_unit_cost_override,manual_split_child"
        )
        .eq("purchase_id", purchase_id)
        .order("created_at")
        .execute()
    )

    return result.data or []


def create_import_batch(days_back):
    result = (
        supabase.table("import_batches")
        .insert({
            "source_name": "eBay Trading API Buyer Purchase Sync",
            "notes": f"Buyer purchase import/update for last {days_back} days plus no-tracking refresh",
        })
        .execute()
    )

    return result.data[0]["import_batch_id"]


def get_order_total(order):
    total = find_first(order, "Total")
    if total is not None and total.text:
        return decimal_to_float(parse_money(total.text))
    return None


def get_order_shipping_cost(order):
    shipping_selected = find_first(order, "ShippingServiceSelected")
    shipping = child_text(shipping_selected, "ShippingServiceCost")

    if shipping:
        return decimal_to_float(parse_money(shipping))

    return None


def get_order_tax_amount(order):
    tax = find_first(order, "TotalTaxAmount")
    if tax is not None and tax.text:
        return decimal_to_float(parse_money(tax.text))
    return None


def get_created_date(order):
    created = child_text(order, "CreatedTime")

    if not created:
        return None

    dt = datetime.fromisoformat(
        created.replace("Z", "+00:00")
    )

    local_dt = dt.astimezone(
        ZoneInfo(LOCAL_TIMEZONE)
    )

    return local_dt.date().isoformat()


def get_order_status(order):
    return child_text(order, "OrderStatus")


def get_checkout_status(order):
    checkout = find_first(order, "CheckoutStatus")
    return child_text(checkout, "Status") if checkout is not None else None


def order_is_incomplete_unpaid_checkout(order):
    checkout_status = (get_checkout_status(order) or "").strip().lower()
    amount_paid = parse_money(child_text(order, "AmountPaid"))
    has_tracking = bool(extract_tracking_candidates(order))
    return checkout_status == "incomplete" and amount_paid <= Decimal("0.00") and not has_tracking


def order_has_shipped_time(order):
    return find_first(order, "ShippedTime") is not None


def extract_tracking(order):
    candidates = extract_tracking_candidates(order)
    if candidates:
        return candidates[0]
    return {"tracking_number": None, "carrier": None}


def extract_tracking_candidates(order):
    candidates = []
    seen = set()

    for elem in order.iter():
        if strip_namespace(elem.tag) != "ShipmentTrackingDetails":
            continue

        tracking = child_text(elem, "ShipmentTrackingNumber")
        carrier = child_text(elem, "ShippingCarrierUsed")
        tracking_number = (tracking or "").strip()

        if not tracking_number or tracking_number in seen:
            continue

        candidates.append({
            "tracking_number": tracking_number,
            "carrier": carrier,
        })
        seen.add(tracking_number)

    return candidates


def extract_delivery_dates(order):
    package_info = find_first(order, "ShippingPackageInfo")

    return {
        "actual_delivery_time": child_text(package_info, "ActualDeliveryTime"),
        "estimated_delivery_min": child_text(package_info, "EstimatedDeliveryTimeMin"),
        "estimated_delivery_max": child_text(package_info, "EstimatedDeliveryTimeMax"),
    }


def extract_transactions(order):
    transactions = []

    for elem in order.iter():
        if strip_namespace(elem.tag) == "Transaction":
            transactions.append(elem)

    return transactions


def transaction_title(transaction):
    item = find_first(transaction, "Item")
    title = child_text(item, "Title")

    return title or "Unknown eBay item"


def transaction_quantity(transaction):
    qty = child_text(transaction, "QuantityPurchased")

    try:
        parsed_qty = int(qty)
        return parsed_qty if parsed_qty > 0 else 1
    except Exception:
        return 1


def transaction_line_id(transaction):
    return (
        child_text(transaction, "OrderLineItemID")
        or child_text(transaction, "InventoryReservationID")
        or child_text(transaction, "TransactionID")
    )


def transaction_item_id(transaction):
    item = find_first(transaction, "Item")
    return child_text(item, "ItemID")


def transaction_listing_url(transaction):
    item_id = transaction_item_id(transaction)
    return f"https://www.ebay.com/itm/{item_id}" if item_id else None


def money_currency(elem):
    if elem is None:
        return None

    return elem.attrib.get("currencyID")


def transaction_has_non_usd_currency(transaction):
    for field in ("TransactionPrice", "ActualShippingCost", "ActualHandlingCost"):
        currency = money_currency(find_first(transaction, field))
        if currency and currency.upper() != "USD":
            return True

    return False


def order_payment_total(order):
    return sum(
        (parse_money(elem.text) for elem in find_all(order, "PaymentAmount")),
        Decimal("0.00"),
    )


def order_refund_total(order):
    return sum(
        (parse_money(elem.text) for elem in find_all(order, "RefundAmount")),
        Decimal("0.00"),
    )


def order_is_fully_refunded(order):
    payment_total = order_payment_total(order)
    refund_total = abs(order_refund_total(order))
    amount_paid = parse_money(child_text(order, "AmountPaid"))

    return (
        refund_total > Decimal("0.00")
        and amount_paid <= Decimal("0.00")
        and refund_total >= payment_total
    )


def order_is_cancelled_or_refunded(order):
    order_status = str(child_text(order, "OrderStatus") or "").strip().lower()
    cancel_status = str(child_text(order, "CancelStatus") or "").strip().lower()

    return (
        order_status in {"cancelled", "canceled"}
        or (
            cancel_status
            and cancel_status not in {"notapplicable", "not_applicable", "none"}
        )
        or order_is_fully_refunded(order)
    )


def transaction_landed_total(transaction):
    quantity = transaction_quantity(transaction)

    price_elem = find_first(transaction, "TransactionPrice")
    item_price_each = parse_money(price_elem.text if price_elem is not None else None)

    actual_shipping = parse_money(child_text(transaction, "ActualShippingCost"))
    actual_handling = parse_money(child_text(transaction, "ActualHandlingCost"))

    landed_total = (
        (item_price_each * Decimal(str(quantity)))
        + actual_shipping
        + actual_handling
    )

    return landed_total.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def unit_cost_from_total(total, quantity):
    unit_cost = (
        total / Decimal(str(quantity))
    ).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP,
    )

    return float(unit_cost)


def transaction_unit_cost(transaction):
    return unit_cost_from_total(
        transaction_landed_total(transaction),
        transaction_quantity(transaction),
    )


def transaction_unit_costs(order, transactions):
    gross_totals = [
        transaction_landed_total(transaction)
        for transaction in transactions
    ]
    gross_order_total = sum(gross_totals, Decimal("0.00"))
    payment_total = order_payment_total(order)
    refund_total = order_refund_total(order)
    net_payment_total = (payment_total + refund_total).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP,
    )
    has_refund = refund_total != Decimal("0.00")
    has_non_usd_currency = any(
        transaction_has_non_usd_currency(transaction)
        for transaction in transactions
    )

    if (refund_total < 0 and len(transactions) > 1
            and not has_non_usd_currency and not order_is_fully_refunded(order)):
        # Allocate the refund itself by merchandise value, not by shipping.
        # Recompute from source totals on every sync; never subtract it from
        # an already-adjusted stored cost. Manual overrides remain protected
        # by the existing item update path.
        weights = [
            parse_money(child_text(transaction, "TransactionPrice"))
            * Decimal(str(transaction_quantity(transaction)))
            for transaction in transactions
        ]
        weight_total = sum(weights, Decimal("0.00"))
        if weight_total <= 0:
            raise ValueError("Cannot allocate an order refund without positive merchandise value")
        adjusted_totals = [
            gross + refund_total * weight / weight_total
            for gross, weight in zip(gross_totals, weights)
        ]
        if any(total < 0 for total in adjusted_totals):
            raise ValueError("Proportional order refund exceeds an item's cost; manual review required")
        return [
            unit_cost_from_total(total, transaction_quantity(transaction))
            for total, transaction in zip(adjusted_totals, transactions)
        ]

    use_net_payment = (
        net_payment_total > Decimal("0.00")
        and (
            has_non_usd_currency
            or (has_refund and len(transactions) == 1)
        )
    )

    if not use_net_payment or gross_order_total <= Decimal("0.00"):
        return [
            transaction_unit_cost(transaction)
            for transaction in transactions
        ]

    if len(transactions) == 1:
        return [
            unit_cost_from_total(
                net_payment_total,
                transaction_quantity(transactions[0]),
            )
        ]

    allocated = []
    allocated_so_far = Decimal("0.00")

    for index, transaction in enumerate(transactions):
        if index == len(transactions) - 1:
            line_total = net_payment_total - allocated_so_far
        else:
            line_total = (
                net_payment_total
                * (gross_totals[index] / gross_order_total)
            ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            allocated_so_far += line_total

        allocated.append(
            unit_cost_from_total(
                line_total,
                transaction_quantity(transaction),
            )
        )

    return allocated


def match_existing_item(existing_items, transaction, used_item_ids):
    line_id = transaction_line_id(transaction)
    title = transaction_title(transaction)
    quantity = transaction_quantity(transaction)

    if line_id:
        for item in existing_items:
            if item.get("item_id") in used_item_ids:
                continue

            if item.get("manual_split_child"):
                continue

            if item.get("supplier_sku") == line_id:
                return item

    for item in existing_items:
        if item.get("item_id") in used_item_ids:
            continue

        if item.get("manual_split_child"):
            continue

        raw = item.get("raw_import_json") or {}
        transaction_raw = raw.get("Transaction") if isinstance(raw, dict) else {}

        if isinstance(transaction_raw, dict):
            raw_line_id = (
                transaction_raw.get("OrderLineItemID")
                or transaction_raw.get("InventoryReservationID")
                or transaction_raw.get("TransactionID")
            )

            if line_id and raw_line_id == line_id:
                return item

    for item in existing_items:
        if item.get("item_id") in used_item_ids:
            continue

        if item.get("manual_split_child"):
            continue

        if item.get("title") == title and int(item.get("quantity") or 1) == quantity:
            return item

    for item in existing_items:
        if item.get("item_id") in used_item_ids:
            continue

        if item.get("manual_split_child"):
            continue

        return item

    return None


def upsert_inbound_shipment(purchase_id, tracking, dates):
    tracking_number = tracking.get("tracking_number")

    if not tracking_number:
        return None

    existing = (
        supabase.table("inbound_shipments")
        .select("inbound_shipment_id")
        .eq("purchase_id", purchase_id)
        .eq("tracking_number", tracking_number)
        .limit(1)
        .execute()
    )

    payload = {
        "purchase_id": purchase_id,
        "tracking_number": tracking_number,
        "carrier": tracking.get("carrier"),
        "shipment_status": (
            "delivered"
            if dates.get("actual_delivery_time")
            else "unknown"
        ),
        "normalized_status": (
            "delivered"
            if dates.get("actual_delivery_time")
            else "unknown"
        ),
        "estimated_delivery_date": dates.get("estimated_delivery_max"),
        "delivered_date": dates.get("actual_delivery_time"),
        "updated_at": iso(datetime.now(timezone.utc)),
    }

    if existing.data:
        shipment_id = existing.data[0]["inbound_shipment_id"]

        supabase.table("inbound_shipments").update(payload).eq(
            "inbound_shipment_id",
            shipment_id
        ).execute()

        return shipment_id

    result = supabase.table("inbound_shipments").insert(payload).execute()

    return result.data[0]["inbound_shipment_id"]


def link_shipment_item(shipment_id, item_id, quantity, notes="Linked from eBay Trading API buyer purchase sync"):
    if not shipment_id or not item_id:
        return

    existing = (
        supabase.table("inbound_shipment_items")
        .select("inbound_shipment_item_id")
        .eq("inbound_shipment_id", shipment_id)
        .eq("item_id", item_id)
        .limit(1)
        .execute()
    )

    if existing.data:
        if quantity is None:
            supabase.table("inbound_shipment_items").update({
                "quantity_expected_in_package": None,
                "notes": notes,
            }).eq(
                "inbound_shipment_item_id",
                existing.data[0]["inbound_shipment_item_id"],
            ).execute()
        return

    supabase.table("inbound_shipment_items").insert({
        "inbound_shipment_id": shipment_id,
        "item_id": item_id,
        "quantity_expected_in_package": quantity,
        "quantity_received_from_package": None,
        "received_verified": False,
        "notes": notes,
    }).execute()


def build_item_payload(
    purchase_id,
    transaction,
    tracking,
    dates,
    import_batch_id,
    access_token,
    existing_item=None,
    calculated_unit_cost=None,
    seller_shipped=False,
    ebay_cancelled=False,
):
    quantity = transaction_quantity(transaction)
    ebay_title = transaction_title(transaction)
    title = (
        existing_item.get("title")
        if existing_item
        and existing_item.get("manual_title_override")
        and existing_item.get("title")
        else ebay_title
    )
    unit_cost = (
        existing_item.get("unit_cost")
        if existing_item
        and existing_item.get("manual_unit_cost_override")
        else calculated_unit_cost
        if calculated_unit_cost is not None
        else transaction_unit_cost(transaction)
    )
    existing_system = normalize_system(existing_item.get("system")) if existing_item else None
    detected_system = detect_system_from_title(ebay_title)
    browse_system = None
    if not existing_system and not detected_system:
        browse_system = system_from_browse_item_details(
            get_browse_item_details(access_token, transaction_item_id(transaction))
        )
    existing_status = (
        (existing_item.get("current_status") or "").strip().lower()
        if existing_item
        else ""
    )

    global CONDITION_RESOLVER
    if CONDITION_RESOLVER is None:
        CONDITION_RESOLVER = ConditionResolver(trading_post)
    resolved_condition = ({"condition": (existing_item or {}).get("condition") or "unknown", "reason": "cancelled_or_refunded"} if ebay_cancelled else CONDITION_RESOLVER.resolve(transaction, access_token, existing_item))
    raw_transaction = transaction_with_listing_images(transaction, access_token, existing_item)
    raw_transaction["mbop_purchase_condition_lookup"] = {"reason": resolved_condition["reason"], "observed_at": datetime.now(timezone.utc).isoformat()}
    saved_condition = ((existing_item or {}).get("raw_import_json") or {}).get(CONDITION_EVIDENCE_KEY)
    receiving_evidence = ((existing_item or {}).get("raw_import_json") or {}).get("mbop_receiving_condition")
    if receiving_evidence:
        raw_transaction["mbop_receiving_condition"] = receiving_evidence
    if resolved_condition.get("evidence") or saved_condition:
        raw_transaction[CONDITION_EVIDENCE_KEY] = resolved_condition.get("evidence") or saved_condition

    return {
        "purchase_id": purchase_id,
        "asin": existing_item.get("asin") if existing_item else None,
        "supplier_sku": transaction_line_id(transaction),
        "title": title,
        "system": existing_system or detected_system or browse_system,
        "quantity": quantity,
        "unit_cost": unit_cost,
        "target_price": existing_item.get("target_price") if existing_item else None,
        "current_status": derive_purchase_item_status(
            current_status=(
                existing_item.get("current_status") if existing_item else None
            ),
            tracking_number=tracking.get("tracking_number"),
            carrier_status=(
                "delivered" if dates.get("actual_delivery_time") else None
            ),
            delivered_date=dates.get("actual_delivery_time"),
            seller_shipped=seller_shipped,
            ebay_cancelled=ebay_cancelled,
        ),
        "condition": resolved_condition["condition"],
        "tracking_number": tracking.get("tracking_number"),
        "supplier_listing_url": (
            existing_item.get("supplier_listing_url")
            if existing_item
            else None
        ) or transaction_listing_url(transaction),
        "manual_title_override": (
            bool(existing_item.get("manual_title_override"))
            if existing_item
            else False
        ),
        "manual_unit_cost_override": (
            bool(existing_item.get("manual_unit_cost_override"))
            if existing_item
            else False
        ),
        "manual_split_child": (
            bool(existing_item.get("manual_split_child"))
            if existing_item
            else False
        ),
        "import_batch_id": import_batch_id,
        "raw_import_json": raw_transaction,
    }


def upsert_purchase_item(
    purchase_id,
    transaction,
    tracking,
    dates,
    import_batch_id,
    access_token,
    existing_items,
    used_item_ids,
    calculated_unit_cost=None,
    seller_shipped=False,
    ebay_cancelled=False,
):
    matched_item = match_existing_item(
        existing_items=existing_items,
        transaction=transaction,
        used_item_ids=used_item_ids,
    )

    payload = build_item_payload(
        purchase_id=purchase_id,
        transaction=transaction,
        tracking=tracking,
        dates=dates,
        import_batch_id=import_batch_id,
        access_token=access_token,
        existing_item=matched_item,
        calculated_unit_cost=calculated_unit_cost,
        seller_shipped=seller_shipped,
        ebay_cancelled=ebay_cancelled,
    )

    if matched_item:
        item_id = matched_item["item_id"]
        used_item_ids.add(item_id)

        supabase.table("purchase_items").update(payload).eq(
            "item_id",
            item_id
        ).execute()

        return item_id

    item_result = supabase.table("purchase_items").insert(payload).execute()

    item_id = item_result.data[0]["item_id"]
    used_item_ids.add(item_id)

    return item_id


def build_unknown_item_payload(
    purchase_id,
    tracking,
    dates,
    import_batch_id,
    raw_order,
    existing_item=None,
    seller_shipped=False,
    ebay_cancelled=False,
):
    title = (
        existing_item.get("title")
        if existing_item
        and (
            existing_item.get("manual_title_override")
            or existing_item.get("title")
        )
        else "Unknown eBay item"
    )
    unit_cost = (
        existing_item.get("unit_cost")
        if existing_item and existing_item.get("manual_unit_cost_override")
        else None
    )
    existing_system = normalize_system(existing_item.get("system")) if existing_item else None
    existing_status = (
        (existing_item.get("current_status") or "").strip().lower()
        if existing_item
        else ""
    )

    return {
        "purchase_id": purchase_id,
        "title": title,
        "quantity": (
            existing_item.get("quantity")
            if existing_item and existing_item.get("quantity")
            else 1
        ),
        "unit_cost": unit_cost,
        "asin": existing_item.get("asin") if existing_item else None,
        "target_price": existing_item.get("target_price") if existing_item else None,
        "system": existing_system or detect_system_from_title(title),
        "current_status": derive_purchase_item_status(
            current_status=(
                existing_item.get("current_status") if existing_item else None
            ),
            tracking_number=tracking.get("tracking_number"),
            carrier_status=(
                "delivered" if dates.get("actual_delivery_time") else None
            ),
            delivered_date=dates.get("actual_delivery_time"),
            seller_shipped=seller_shipped,
            ebay_cancelled=ebay_cancelled,
        ),
        "condition": (
            existing_item.get("condition")
            if existing_item and existing_item.get("condition")
            else "unknown"
        ),
        "tracking_number": tracking.get("tracking_number"),
        "supplier_listing_url": (
            existing_item.get("supplier_listing_url")
            if existing_item
            else None
        ),
        "manual_title_override": (
            bool(existing_item.get("manual_title_override"))
            if existing_item
            else False
        ),
        "manual_unit_cost_override": (
            bool(existing_item.get("manual_unit_cost_override"))
            if existing_item
            else False
        ),
        "manual_split_child": (
            bool(existing_item.get("manual_split_child"))
            if existing_item
            else False
        ),
        "import_batch_id": import_batch_id,
        "raw_import_json": raw_order,
    }


def upsert_purchase(order, import_batch_id, access_token):
    order_id = child_text(order, "OrderID")

    if not order_id:
        return "skipped_missing_order_id"

    if order_is_incomplete_unpaid_checkout(order):
        print(f"Skipping incomplete unpaid eBay checkout order {order_id}")
        return "skipped_incomplete_unpaid_checkout"

    transactions = extract_transactions(order)
    existing_purchase = get_existing_purchase_for_order(order, order_id, transactions)
    tracking_candidates = extract_tracking_candidates(order)
    ebay_cancelled = order_is_cancelled_or_refunded(order)

    if (
        SKIP_EXISTING_ORDERS_WITH_TRACKING
        and existing_purchase
        and not ebay_cancelled
        and order_refund_total(order) == Decimal("0.00")
        and purchase_has_all_tracking(existing_purchase["purchase_id"], tracking_candidates)
    ):
        global CONDITION_RESOLVER
        if CONDITION_RESOLVER is None:
            CONDITION_RESOLVER = ConditionResolver(trading_post)
        def persist_condition_metadata(row, result):
            return bool(supabase.rpc("mbop_record_purchase_condition_lookup", {
                "p_item_id": row["item_id"], "p_expected_raw": row.get("raw_import_json"),
                "p_condition": result["condition"], "p_evidence": result.get("evidence"),
                "p_reason": result["reason"],
            }).execute().data)
        try:
            counts = refresh_tracked_unknown(transactions, get_existing_purchase_items(existing_purchase["purchase_id"]), CONDITION_RESOLVER, access_token, persist_condition_metadata)
        except Exception:
            counts = {"optional_metadata_error": 1}
        print("Optional tracked condition metadata: " + json.dumps(dict(counts)), flush=True)
        return "skipped_existing_with_tracking"

    tracking = tracking_candidates[0] if tracking_candidates else extract_tracking(order)
    dates = extract_delivery_dates(order)
    raw_order = element_to_dict(order)
    seller_shipped = order_has_shipped_time(order)

    purchase_payload = {
        "supplier": "eBay",
        "supplier_order_id": order_id,
        "order_date": get_created_date(order),
        "total_order_cost": get_order_total(order),
        "shipping_cost": get_order_shipping_cost(order),
        "tax_amount": get_order_tax_amount(order),
        "order_status": get_order_status(order),
        "import_batch_id": import_batch_id,
        "raw_import_json": raw_order,
    }

    if existing_purchase:
        purchase_id = existing_purchase["purchase_id"]

        supabase.table("purchases").update(purchase_payload).eq(
            "purchase_id",
            purchase_id
        ).execute()

    else:
        purchase_result = (
            supabase.table("purchases")
            .insert(purchase_payload)
            .execute()
        )

        purchase_id = purchase_result.data[0]["purchase_id"]

    shipment_ids = [
        shipment_id
        for shipment_id in (
            upsert_inbound_shipment(
                purchase_id=purchase_id,
                tracking=tracking_candidate,
                dates=dates,
            )
            for tracking_candidate in (tracking_candidates or [tracking])
        )
        if shipment_id
    ]

    existing_items = get_existing_purchase_items(purchase_id)
    used_item_ids = set()

    calculated_unit_costs = transaction_unit_costs(order, transactions)

    if not transactions:
        existing_item = existing_items[0] if existing_items else None

        item_payload = build_unknown_item_payload(
            purchase_id=purchase_id,
            tracking=tracking,
            dates=dates,
            import_batch_id=import_batch_id,
            raw_order=raw_order,
            existing_item=existing_item,
            seller_shipped=seller_shipped,
            ebay_cancelled=ebay_cancelled,
        )

        if existing_item:
            item_id = existing_item["item_id"]
            supabase.table("purchase_items").update(item_payload).eq(
                "item_id",
                item_id
            ).execute()
        else:
            item_result = supabase.table("purchase_items").insert(
                item_payload
            ).execute()
            item_id = item_result.data[0]["item_id"]

        for shipment_id in shipment_ids:
            link_shipment_item(
                shipment_id=shipment_id,
                item_id=item_id,
                quantity=(
                    item_payload["quantity"]
                    if len(shipment_ids) == 1
                    else None
                ),
                notes=(
                    "Linked from eBay Trading API buyer purchase sync"
                    if len(shipment_ids) == 1
                    else "Linked from eBay Trading API multi-package shipment sync; package quantity unknown"
                ),
            )

        return "updated" if existing_purchase else "inserted"

    for index, transaction in enumerate(transactions):
        quantity = transaction_quantity(transaction)

        item_id = upsert_purchase_item(
            purchase_id=purchase_id,
            transaction=transaction,
            tracking=tracking,
            dates=dates,
            import_batch_id=import_batch_id,
            access_token=access_token,
            existing_items=existing_items,
            used_item_ids=used_item_ids,
            calculated_unit_cost=calculated_unit_costs[index],
            seller_shipped=seller_shipped,
            ebay_cancelled=ebay_cancelled,
        )

        for shipment_id in shipment_ids:
            link_shipment_item(
                shipment_id=shipment_id,
                item_id=item_id,
                quantity=quantity if len(shipment_ids) == 1 else None,
                notes=(
                    "Linked from eBay Trading API buyer purchase sync"
                    if len(shipment_ids) == 1
                    else "Linked from eBay Trading API multi-package shipment sync; package quantity unknown"
                ),
            )

    return "updated" if existing_purchase else "inserted"


def main():
    args = parse_args()
    print("Starting eBay buyer purchase sync...")
    print(f"Recent order lookback days: {args.days_back}")
    print(f"No-tracking refresh lookback days: {args.missing_tracking_lookback_days}")
    print(f"SKIP_EXISTING_ORDERS_WITH_TRACKING: {SKIP_EXISTING_ORDERS_WITH_TRACKING}")

    access_token = get_access_token()
    recent_orders = get_buyer_orders(access_token, days_back=args.days_back)
    no_tracking_order_ids = fetch_no_tracking_order_ids(
        days_back=args.missing_tracking_lookback_days,
        limit=args.missing_tracking_limit,
    )
    recent_order_ids = {
        child_text(order, "OrderID")
        for order in recent_orders
        if child_text(order, "OrderID")
    }
    no_tracking_order_ids = [
        order_id
        for order_id in no_tracking_order_ids
        if order_id not in recent_order_ids
    ]
    no_tracking_orders = get_buyer_orders_by_order_ids(access_token, no_tracking_order_ids)
    orders = recent_orders + no_tracking_orders

    print(f"Buyer orders retrieved: {len(orders)}")
    print(f"Recent orders retrieved: {len(recent_orders)}")
    print(f"No-tracking order IDs checked: {len(no_tracking_order_ids)}")

    import_batch_id = create_import_batch(args.days_back)

    inserted = 0
    updated = 0
    skipped_existing_with_tracking = 0
    skipped_missing_order_id = 0
    skipped_incomplete_unpaid_checkout = 0
    skipped_other = 0

    for index, order in enumerate(orders, start=1):
        try:
            result = upsert_purchase(order, import_batch_id, access_token)
        except Exception as exc:
            # Public identifiers and stage only; never log tokens/provider payloads
            # or convert incomplete required persistence into successful ingestion.
            print('BUYER_PURCHASE_FAILURE ' + json.dumps({'stage': 'persist_order',
                'order_id': child_text(order, 'OrderID'),
                'line_ids': [transaction_line_id(t) for t in extract_transactions(order)],
                'error_type': type(exc).__name__}), flush=True)
            raise

        if result == "inserted":
            inserted += 1
        elif result == "updated":
            updated += 1
        elif result == "skipped_existing_with_tracking":
            skipped_existing_with_tracking += 1
        elif result == "skipped_missing_order_id":
            skipped_missing_order_id += 1
        elif result == "skipped_incomplete_unpaid_checkout":
            skipped_incomplete_unpaid_checkout += 1
        else:
            skipped_other += 1

        if index % 25 == 0:
            print(f"Processed {index} of {len(orders)} orders...")

    print()
    print("eBay buyer purchase sync complete.")
    print(f"Inserted: {inserted}")
    print(f"Updated: {updated}")
    print(f"Skipped existing with tracking: {skipped_existing_with_tracking}")
    print(f"Skipped missing order id: {skipped_missing_order_id}")
    print(f"Skipped incomplete unpaid checkout: {skipped_incomplete_unpaid_checkout}")
    print(f"Skipped other: {skipped_other}")
    if CONDITION_RESOLVER is not None:
        print("Optional purchase condition reasons: " + json.dumps(dict(CONDITION_RESOLVER.stats)), flush=True)
        print(f"Optional condition lookup attempts: {len(CONDITION_RESOLVER.cache)}", flush=True)
    print(f"Deferred optional image lookups: {len(IMAGE_DEFERRED_IDS)}")


if __name__ == "__main__":
    main()
