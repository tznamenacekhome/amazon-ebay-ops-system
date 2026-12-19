"""Adapt supported UCP evidence to the offline VIP pilot contract.

This adapter cannot assert full-catalog completeness from ranked search samples.
No network, credentials, purchases or database calls are made here.
"""
from __future__ import annotations

import argparse
import json
import re
from decimal import Decimal
from pathlib import Path
from datetime import datetime, timezone

GAME_COLLECTION = "gid://shopify/Collection/442879050008"


def capture_from_lookup(envelope, observed_at, requested_ids):
    if envelope.get("business") != "https://vipoutlet.com":
        raise ValueError("Unexpected merchant")
    if envelope.get("ucp", {}).get("status") != "success":
        raise ValueError("UCP operation did not succeed")
    result = envelope.get("result", {})
    if result.get("messages"):
        raise ValueError("UCP messages require review")
    products, found = [], set()
    for p in result.get("products", []):
        description = re.sub(r"<[^>]+>", " ", p.get("description", {}).get("html", ""))
        publishers = [t[len("Manufacturer-"):] for t in p.get("tags", []) if t.startswith("Manufacturer-")]
        collections = {c.get("id") for c in p.get("collections", [])}
        variants = []
        for v in p.get("variants", []):
            if v.get("id") not in requested_ids:
                raise ValueError("Lookup returned an unrequested variant")
            if v["id"] in found:
                raise ValueError("Lookup returned duplicate variant")
            found.add(v["id"])
            condition = [o.get("label") for o in v.get("options", []) if o.get("name", "").casefold() == "condition"]
            # Require agreement between variant title and the structured option.
            exact_new = condition == ["New"] and v.get("title") == "New"
            money = v.get("price", {})
            amount = money.get("amount")
            price = str(Decimal(amount) / 100) if type(amount) is int and money.get("currency") == "USD" else None
            vid = v["id"].rsplit("/", 1)[-1]
            variants.append({"id": v["id"], "title": v.get("title"),
                "condition": "New" if exact_new else "Unknown",
                "available": v.get("availability", {}).get("available"),
                "upc": v.get("barcode"), "price": price, "currency": money.get("currency"),
                "url": p.get("url", "") + "?variant=" + vid})
        products.append({"id": p.get("id"), "title": p.get("title"),
            "publisher": publishers[0] if len(publishers) == 1 else None,
            "product_type": "Video Game" if GAME_COLLECTION in collections else "Unknown",
            "format": "Physical" if re.search(r"Software\s+Format\s*:\s*Physical\b", description, re.I) else "Unknown",
            "variants": variants})
    missing = set(requested_ids) - found
    if missing:
        raise ValueError("Requested variants missing from lookup: " + ", ".join(sorted(missing)))
    return {"provenance": {"observed_at": observed_at,
        "filter_evidence": "exact New variant IDs selected from bounded targeted search; full server-side New filter unverified",
        "auth_evidence": "Official @shopify/ucp-cli@0.9.1 managed UCP capability profile; no Web Bot Auth signing established",
        "robots_evidence": "public policy inspected; no collection filter crawl performed",
        "terms_evidence": "pages/terms-conditions reviewed for private research and bandwidth constraints",
        "filters": {"condition": "New", "category": "Video Games", "in_stock": True},
        "server_side_targeting_verified": False,
        "source": "new-variant-verification.json; original raw UCP envelope retained separately"},
        "expected_product_count": None,
        "source_errors": ["ranked_search_sample_only", "full_catalog_and_exact_server_new_filter_unverified"],
        "pages": [{"cursor": None, "next_cursor": None, "products": products}]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lookup", required=True)
    parser.add_argument("--request", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    source = Path(args.lookup)
    envelope = json.loads(source.read_text(encoding="utf-8-sig"))
    request = json.loads(Path(args.request).read_text(encoding="utf-8-sig"))
    observed = datetime.fromtimestamp(source.stat().st_mtime, timezone.utc).isoformat()
    capture = capture_from_lookup(envelope, observed, request["ids"])
    with Path(args.output).open("x", encoding="utf-8") as output:
        json.dump(capture, output, indent=2)


if __name__ == "__main__":
    main()
