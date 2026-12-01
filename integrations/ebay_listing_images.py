"""Read listing image URL metadata only; never retrieve image bytes."""
import re
import xml.etree.ElementTree as ET

import requests
from ebay_trading import post as trading_post

IMAGE_METADATA_KEY = "mbop_listing_images"


def trading_picture_urls(access_token, item_id):
    if not re.fullmatch(r"\d{9,15}", str(item_id or "")):
        return []
    root = ET.Element("GetItemRequest", xmlns="urn:ebay:apis:eBLBaseComponents")
    ET.SubElement(root, "ItemID").text = str(item_id)
    ET.SubElement(root, "OutputSelector").text = "Item.ItemID"
    ET.SubElement(root, "OutputSelector").text = "Item.PictureDetails"
    response = trading_post(
        "https://api.ebay.com/ws/api.dll",
        headers={
            "Content-Type": "text/xml",
            "X-EBAY-API-CALL-NAME": "GetItem",
            "X-EBAY-API-COMPATIBILITY-LEVEL": "1423",
            "X-EBAY-API-SITEID": "0",
            "X-EBAY-API-IAF-TOKEN": access_token,
        },
        data=ET.tostring(root, encoding="utf-8", xml_declaration=True),
        timeout=30,
        priority='background',
    )
    response.raise_for_status()
    result = ET.fromstring(response.content)
    ns = {"e": "urn:ebay:apis:eBLBaseComponents"}
    if result.findtext("e:Ack", namespaces=ns) not in {"Success", "Warning"}:
        return []
    if result.findtext("e:Item/e:ItemID", namespaces=ns) != str(item_id):
        return []
    urls = []
    for picture in result.findall("e:Item/e:PictureDetails/e:PictureURL", ns):
        url = (picture.text or "").strip()
        if url.startswith("https://") and url not in urls:
            urls.append(url)
    return urls[:12]


_operational_router=None
_operational_router_at=0


def listing_picture_urls(access_token,item_id):
    """Browse-first optional metadata; the caller still owns failure isolation."""
    import time
    from types import SimpleNamespace
    from ebay_listing_evidence import router_for
    from refresh_sourcing_listing_availability import get_access_token
    global _operational_router,_operational_router_at
    if not re.fullmatch(r'\d{9,15}',str(item_id or '')):return []
    if _operational_router is None or time.monotonic()-_operational_router_at>300:
        # Application OAuth for public Browse evidence; existing user OAuth for
        # the transitional Trading fallback. Neither grants new permissions.
        _operational_router=router_for(get_access_token(),SimpleNamespace(
            buyer_country='US',buyer_zip='',quantity_for_shipping_estimate=1),operational=True)
        _operational_router_at=time.monotonic()
    _operational_router.user_token=access_token
    return _operational_router.picture_urls(item_id)


def image_metadata(raw):
    if not isinstance(raw, dict):
        return None
    metadata = raw.get(IMAGE_METADATA_KEY)
    return metadata if isinstance(metadata, dict) else None


def attach_listing_images(raw, item_id, urls):
    """Add small normalized metadata without replacing the eBay transaction."""
    result = dict(raw) if isinstance(raw, dict) else {}
    if urls:
        result[IMAGE_METADATA_KEY] = {
            "ItemID": str(item_id), "PictureURL": urls, "source": "ebay_shared_listing_metadata",
        }
    return result
