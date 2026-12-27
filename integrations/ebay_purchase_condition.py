"""Purchase-condition evidence. Never derive physical condition from Amazon or titles."""
from datetime import datetime, timezone
import re
import xml.etree.ElementTree as ET

KEY = 'mbop_purchase_condition'
NS = {'e': 'urn:ebay:apis:eBLBaseComponents'}
# Conservative mapping: eBay Used does not establish Amazon Used-Good grading.
CONDITIONS = {'1000': 'new', '1500': 'open_box', '2000': 'refurbished',
              '2500': 'refurbished', '3000': 'used', '4000': 'used_verygood',
              '5000': 'used_good', '6000': 'used_acceptable', '7000': 'for_parts'}


def child(node, name):
    return next((x for x in list(node) if x.tag.split('}')[-1] == name), None) if node is not None else None

def value(node, name):
    found = child(node, name)
    return found.text if found is not None else None


def evidence(item, item_id, transaction_id, source, observed_at=None):
    if item is None or value(item, 'ItemID') != item_id:
        return None
    condition_id = value(item, 'ConditionID')
    normalized = CONDITIONS.get(condition_id)
    if not normalized:
        return None
    return {'item_id': item_id, 'transaction_id': transaction_id,
            'condition_id': condition_id, 'condition_display': value(item, 'ConditionDisplayName'),
            'normalized': normalized, 'source': source,
            'observed_at': observed_at or datetime.now(timezone.utc).isoformat()}


def preserved(existing):
    """Any existing known condition is protected, including legacy operator corrections."""
    return bool(existing and str(existing.get('condition') or '').lower() not in ('', 'unknown'))


class ConditionResolver:
    """Invocation-bounded optional enrichment through the shared Trading quota gate.

    Request keys include TransactionID; current-listing responses are not substituted
    when the purchase snapshot is unavailable. No broad backfill or Browse requests.
    """
    def __init__(self, post, limit=25, snapshot_lookup=None):
        self.post, self.limit, self.cache, self.paused = post, limit, {}, False
        self.snapshot_lookup = snapshot_lookup

    def resolve(self, transaction, token, existing=None):
        item = child(transaction, 'Item')
        item_id, transaction_id = value(item, 'ItemID'), value(transaction, 'TransactionID')
        result = {'condition': (existing or {}).get('condition') or 'unknown'}
        if preserved(existing):
            return result
        saved = ((existing or {}).get('raw_import_json') or {}).get(KEY)
        if (isinstance(saved, dict) and saved.get('item_id') == item_id
                and saved.get('transaction_id') == transaction_id
                and saved.get('source') in ('ebay_getorders_transaction', 'ebay_getitem_transaction', 'ebay_sourcing_purchase_snapshot')
                and CONDITIONS.get(saved.get('condition_id')) == saved.get('normalized')):
            return {'condition': saved['normalized'], 'evidence': saved}
        if child(item, 'Variation') is not None or child(transaction, 'Variation') is not None:
            return result
        direct = evidence(item, item_id, transaction_id, 'ebay_getorders_transaction')
        if direct:
            return {'condition': direct['normalized'], 'evidence': direct}
        # Variations require variant-specific evidence; item-wide condition is unsafe.
        if (not re.fullmatch(r'\d{9,15}', str(item_id or '')) or not transaction_id
                or item.find('e:Variation', NS) is not None
                or transaction.find('e:Variation', NS) is not None):
            return result
        if self.snapshot_lookup:
            try:
                cached = self.snapshot_lookup(item_id, value(transaction, 'CreatedDate'))
                # A listing-wide pre-purchase observation cannot prove a later
                # transaction's condition after a seller revision.
                if cached and cached.get('transaction_id') == transaction_id:
                    node = ET.Element('{'+NS['e']+'}Item')
                    for name, content in (('ItemID', item_id), ('ConditionID', cached.get('ebay_condition_id')), ('ConditionDisplayName', cached.get('ebay_condition'))):
                        ET.SubElement(node, '{'+NS['e']+'}'+name).text = content
                    found = evidence(node, item_id, transaction_id, 'ebay_sourcing_purchase_snapshot', cached.get('captured_at'))
                    if found:
                        found['snapshot_id'] = cached.get('listing_snapshot_id')
                        return {'condition': found['normalized'], 'evidence': found}
            except Exception:
                pass # Missing cache access cannot interrupt buyer ingestion.
        key = (item_id, transaction_id)
        if key not in self.cache and not self.paused and len(self.cache) < self.limit:
            self.cache[key] = None
            request = ET.Element('GetItemRequest', xmlns=NS['e'])
            ET.SubElement(request, 'ItemID').text = item_id
            ET.SubElement(request, 'TransactionID').text = transaction_id
            for field in ('Item.ItemID', 'Item.ConditionID', 'Item.ConditionDisplayName', 'Item.Variations'):
                ET.SubElement(request, 'OutputSelector').text = field
            try:
                response = self.post('https://api.ebay.com/ws/api.dll', headers={
                    'Content-Type': 'text/xml', 'X-EBAY-API-CALL-NAME': 'GetItem',
                    'X-EBAY-API-COMPATIBILITY-LEVEL': '1423', 'X-EBAY-API-SITEID': '0',
                    'X-EBAY-API-IAF-TOKEN': token},
                    data=ET.tostring(request, encoding='utf-8', xml_declaration=True),
                    timeout=30, priority='background')
                response.raise_for_status()
                root = ET.fromstring(response.content)
                returned = root.find('e:Item', NS)
                if value(root, 'Ack') in ('Success', 'Warning') and returned is not None and returned.find('e:Variations', NS) is None:
                    self.cache[key] = evidence(returned, item_id, transaction_id, 'ebay_getitem_transaction')
            except Exception as exc:
                # Optional metadata cannot stop purchases or leak credentials/provider bodies.
                if getattr(exc, 'resource', None) or type(exc).__name__ in ('EbayQuotaPaused', 'EbayRateLimitedError'):
                    self.paused = True
        found = self.cache.get(key)
        return {'condition': found['normalized'], 'evidence': found} if found else result
