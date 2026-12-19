"""Offline Phase 1 VIP Outlet evidence validator. No network or database writes.

The live collector is deliberately gated pending authenticated, permitted filters.
See docs/VIP_OUTLET_PILOT.md for the capture contract and access blockers.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.parse import urlsplit

from system_detection import detect_system_from_title, normalize_system
from video_game_identity import general_product_fields, REGION_PATTERNS

PUBLISHERS = sorted(("Electronic Arts", "GameMill Entertainment", "Game Mill",
    "Nighthawk Interactive", "Warner Bros", "Bandai Namco", "Square Enix",
    "Outright Games", "Jackbox Games", "Maximum Games", "Ubisoft", "Activision",
    "Bethesda", "Nintendo", "Microsoft", "Sony", "Sega", "Capcom", "2K Games",
    "Rockstar Games", "PlayStation", "2K"), key=len, reverse=True)
FIELDS = ["product_id", "variant_id", "raw_title", "publisher", "publisher_source",
    "game_title", "system", "edition", "region", "upc", "price", "currency",
    "condition", "available", "stock_quantity", "url", "observed_at", "status", "reasons",
    "asin", "eligibility", "fees", "profit", "buy_decision"]


def valid_upc(value):
    return isinstance(value, str) and bool(re.fullmatch(r"\d{12}", value)) and sum(
        int(n) * (3 if i % 2 == 0 else 1) for i, n in enumerate(value)) % 10 == 0


def safe_url(value):
    try:
        u = urlsplit(value)
        return u.scheme == "https" and u.netloc == "vipoutlet.com" and bool(
            re.fullmatch(r"/products/[a-zA-Z0-9_-]+", u.path)) and not u.fragment
    except (ValueError, TypeError):
        return False


def normalize_variant(product, variant, observed_at):
    title = str(product.get("title") or "")
    publisher = str(product.get("publisher") or "").strip()
    source = "structured" if publisher else "unknown"
    if not publisher:
        publisher = next((p for p in PUBLISHERS if re.match(
            re.escape(p) + r"(?:\s|[:\-])", title, re.I)), "")
        if publisher:
            source = "known_prefix"
    game = re.sub(r"^" + re.escape(publisher) + r"(?:\s+|\s*[:\-]\s*)", "", title,
                  count=1, flags=re.I) if publisher else title
    identity = general_product_fields(game)
    system = normalize_system(product.get("platform")) if product.get("platform") else detect_system_from_title(game)
    reasons = []
    exclusion = []
    if variant.get("condition") != "New":
        exclusion.append("variant_condition_not_exact_new")
    if variant.get("available") is not True:
        exclusion.append("variant_not_in_stock")
    if product.get("product_type") != "Video Game" or product.get("format") != "Physical":
        exclusion.append("not_verified_physical_video_game")
    if re.search(r"\b(damaged\s*box|open\s*box|refurbished|digital|download\s*code|code\s*only|disc\s*only|case\s*only|controller|headset|console)\b", title + " " + str(variant.get("title") or ""), re.I):
        exclusion.append("excluded_listing_wording")
    if not publisher:
        reasons.append("publisher_unknown")
    if not system:
        reasons.append("platform_unknown")
    detected = detect_system_from_title(game)
    if detected and system and detected != system:
        reasons.append("platform_conflict")
    # Explicit dual-platform text must remain manual review even if shared detection picks one.
    if re.search(r"xbox\s*one", game, re.I) and re.search(r"(?:series\s*x|seriesx)", game, re.I):
        reasons.append("multiple_platforms")
    region = product.get("region") or next((label for label, pattern in REGION_PATTERNS if pattern.search(game.casefold())), "")
    parsed_edition = identity.get("edition") or ""
    if isinstance(parsed_edition, list):
        parsed_edition = " / ".join(parsed_edition)
    if not parsed_edition:
        edition_match = re.search(r"\b(?:Launch|Standard|Deluxe|Ultimate|Limited|Special|\d{4})\s+Edition\b", game, re.I)
        parsed_edition = edition_match[0] if edition_match else ""
    edition = product.get("edition") or parsed_edition
    if not region:
        reasons.append("region_unknown")
    if not edition:
        reasons.append("edition_unknown")
    upc = variant.get("upc")
    if not valid_upc(upc):
        reasons.append("upc_missing_or_invalid")
    try:
        if not isinstance(variant.get("price"), str):
            raise InvalidOperation
        price = Decimal(variant["price"])
        if not price.is_finite() or price <= 0 or price != price.quantize(Decimal("0.01")):
            raise InvalidOperation
        price = str(price.quantize(Decimal("0.01")))
    except (InvalidOperation, ValueError):
        price = ""
        reasons.append("invalid_price")
    if variant.get("currency") != "USD":
        reasons.append("currency_not_verified_usd")
    quantity = variant.get("stock_quantity")
    if quantity is not None and (type(quantity) is not int or quantity <= 0):
        reasons.append("stock_quantity_conflict")
    url = variant.get("url") or ""
    if not safe_url(url):
        reasons.append("invalid_product_url")
    if not product.get("id") or not variant.get("id"):
        reasons.append("missing_identity")
    return dict(zip(FIELDS, [product.get("id"), variant.get("id"), title, publisher, source,
        game, system, edition, region, upc, price,
        variant.get("currency"), variant.get("condition"), variant.get("available"), quantity,
        url, observed_at, "excluded" if exclusion else "review" if reasons else "validated",
        exclusion + reasons, "", "unknown", "unknown", "unknown", "research_not_run"]))


def validate_capture(capture):
    """Validate a normalized capture envelope; never implies supplier authenticity."""
    errors, rows, seen = list(capture.get("source_errors") or []), [], {}
    provenance = capture.get("provenance", {})
    if provenance.get("server_side_targeting_verified") is False:
        errors.append("server_side_targeting_unverified")
    for key in ("observed_at", "filter_evidence", "auth_evidence", "robots_evidence", "terms_evidence"):
        if not provenance.get(key):
            errors.append("missing_" + key)
    if provenance.get("filters") != {"condition": "New", "category": "Video Games", "in_stock": True}:
        errors.append("target_filters_not_verified")
    pages = capture.get("pages", [])
    if not pages:
        errors.append("no_pages")
    expected_cursor = None
    cursors = set()
    for index, page in enumerate(pages):
        if page.get("cursor") != expected_cursor:
            errors.append("page_cursor_gap:" + str(index))
        cursor_key = json.dumps(page.get("cursor"), sort_keys=True)
        if cursor_key in cursors:
            errors.append("repeated_page_cursor:" + str(index))
        cursors.add(cursor_key)
        expected_cursor = page.get("next_cursor")
        if index < len(pages) - 1 and expected_cursor is None:
            errors.append("page_after_terminal:" + str(index))
        if page.get("errors"):
            errors.append("supplier_page_errors:" + str(index))
        for p in page.get("products", []):
            if not p.get("variants"):
                errors.append("missing_variants:" + str(p.get("id")))
            for v in p.get("variants", []):
                row = normalize_variant(p, v, provenance.get("observed_at"))
                key = (str(row["product_id"]), str(row["variant_id"]))
                if key in seen:
                    if seen[key] != row:
                        errors.append("conflicting_duplicate:" + "/".join(key))
                    continue
                seen[key] = row
                rows.append(row)
    if expected_cursor is not None:
        errors.append("pagination_incomplete")
    total = capture.get("expected_product_count")
    if type(total) is not int or total != len({r["product_id"] for r in rows}):
        errors.append("product_total_unverified_or_mismatch")
    counts = dict(Counter(r["status"] for r in rows))
    return rows, {"status": "incomplete" if errors else "capture_verified",
        "complete": not errors, "pages": len(pages), "unique_variants": len(rows),
        "unique_products": len({r["product_id"] for r in rows}), "counts": counts,
        "errors": errors, "supplier_authenticity": "requires_review_of_evidence",
        "research_status": "not_run", "keepa_tokens_used": 0}


def export_capture(source, output):
    raw = Path(source).read_bytes()
    capture = json.loads(raw)
    rows, report = validate_capture(capture)
    report.update(source_sha256=hashlib.sha256(raw).hexdigest(),
                  exported_at=datetime.now(timezone.utc).isoformat())
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    (output / "raw.json").write_bytes(raw)
    (output / "normalized.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
    with (output / "normalized.csv").open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        for row in rows:
            values = {k: json.dumps(v) if isinstance(v, list) else v for k, v in row.items()}
            # Prevent spreadsheet formula execution in supplier-controlled text.
            writer.writerow({k: "'" + v if isinstance(v, str) and v.lstrip().startswith(("=", "+", "-", "@")) else v for k, v in values.items()})
    (output / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", required=True, help="Permitted targeted capture envelope JSON")
    parser.add_argument("--output", required=True, help="New output directory (never overwrites a run)")
    args = parser.parse_args()
    report = export_capture(args.capture, args.output)
    print(json.dumps(report, indent=2))
    return 0 if report["complete"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
