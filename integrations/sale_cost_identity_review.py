"""Read-only sale identity and monetary-basis review. Never allocates or writes costs."""
from decimal import Decimal
from collections import Counter
from integrations.inventorylab_sale_cost_evidence import reviewed_export_sku

def amount(value):
    if value is None or str(value).strip() == "":
        return None
    parsed = Decimal(str(value).replace("$", "").replace(",", "").replace("(", "-").replace(")", "").strip())
    if not parsed.is_finite():
        raise ValueError("Finite money required")
    return abs(parsed)

def review_identity(item, exports, *, reviewed_leading_zero_wrapper=False, quoted_variant_exists=False):
    """Cost is an output of identity matching, never part of its key.

    Different quantities in a complete order/SKU group are legitimate siblings.
    Repeated same-quantity export rows remain ambiguous for this narrow review.
    Original amount strings and source rows stay available to the caller.
    """
    matches = []
    for export in exports:
        try:
            sku = reviewed_export_sku(export["MSKU"], item["seller_sku"],
                reviewed_leading_zero_wrapper=reviewed_leading_zero_wrapper,
                quoted_variant_exists=quoted_variant_exists)
        except ValueError:
            continue
        if (export["Order ID"], sku, export["ASIN"], int(export["Quantity Shipped"])) == (
                item["amazon_order_id"], item["seller_sku"], item["asin"], item["quantity_shipped"]):
            matches.append(export)
    if not matches:
        return {"identity": "missing", "matches": []}
    if len(matches) != 1:
        return {"identity": "ambiguous_same_quantity", "matches": matches}
    return {"identity": "exact", "matches": matches}

def review_cost_basis(recognized, consumption, exported):
    """Preserve distinct amounts; a one-cent difference is not silently corrected."""
    old, used, reported = map(amount, (recognized, consumption, exported))
    if old is None or reported is None:
        status = "missing_monetary_evidence"
    elif old == reported:
        status = "exact_cost_agreement"
    elif abs(old - reported) <= Decimal("0.01"):
        status = "one_cent_basis_difference"
    elif used == reported:
        status = "profitability_differs_from_consumption_and_export"
    elif used == old:
        status = "recognized_consumption_agree_export_differs"
    else:
        status = "three_way_monetary_disagreement"
    return {"status": status, "recognized": old, "consumption": used,
            "exported": reported, "delta": None if old is None or reported is None else old - reported}

def complete_quantity_group(items, exports):
    """Check full positive-shipped group before reviewing distinct quantity siblings."""
    expected = Counter(i["quantity_shipped"] for i in items if i["quantity_shipped"] > 0)
    actual = Counter(int(e["Quantity Shipped"]) for e in exports if int(e["Quantity Shipped"]) > 0)
    return bool(expected) and expected == actual
