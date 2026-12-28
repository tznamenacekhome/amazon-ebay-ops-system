"""Purchase-condition evidence. Never derive physical condition from Amazon or titles."""
from datetime import datetime, timezone
import re
from collections import Counter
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
        self.post, self.limit, self.cache, self.paused = post, min(25, max(0, int(limit))), {}, False
        self.snapshot_lookup = snapshot_lookup
        self.reasons, self.stats = {}, Counter()
        self.pause_reason = "trading_pause"

    def _result(self, condition, reason, found=None):
        self.stats[reason] += 1
        result = {'condition': condition, 'reason': reason}
        if found:
            result['evidence'] = found
        return result

    def resolve(self, transaction, token, existing=None):
        current = (existing or {}).get('condition') or 'unknown'
        raw = (existing or {}).get('raw_import_json') or {}
        if 'mbop_receiving_condition' in raw:
            return self._result(current, 'manual_receiving')
        if preserved(existing):
            return self._result(current, 'known_condition')
        status = str((existing or {}).get('current_status') or '').lower()
        if 'cancel' in status or 'refund' in status:
            return self._result(current, 'cancelled_or_refunded')
        item = child(transaction, 'Item')
        item_id, transaction_id = value(item, 'ItemID'), value(transaction, 'TransactionID')
        if any(child(n,k) is not None for n in (item,transaction) for k in ('Variation','Variations')):
            return self._result(current, 'variation')
        if not re.fullmatch(r'\d{9,15}', str(item_id or '')) or not re.fullmatch(r'\d{1,25}', str(transaction_id or '')):
            return self._result(current, 'missing_identity')
        saved = raw.get(KEY)
        if (isinstance(saved, dict) and saved.get('item_id') == item_id and saved.get('transaction_id') == transaction_id
                and saved.get('source') in ('ebay_getorders_transaction', 'ebay_getitem_transaction')
                and CONDITIONS.get(saved.get('condition_id')) == saved.get('normalized')):
            return self._result(saved['normalized'], 'saved_evidence', saved)
        direct = evidence(item, item_id, transaction_id, 'ebay_getorders_transaction')
        if direct:
            return self._result(direct['normalized'], 'getorders_condition', direct)
        # Listing/sourcing observations are not purchase-time transaction proof.
        key = (item_id, transaction_id)
        if key not in self.cache:
            if self.paused:
                return self._result(current, self.pause_reason)
            if len(self.cache) >= self.limit:
                return self._result(current, 'call_limit')
            self.cache[key] = None
            self.reasons[key] = 'lookup_error'
            request = ET.Element('GetItemRequest', xmlns=NS['e'])
            ET.SubElement(request, 'ItemID').text = item_id
            ET.SubElement(request, 'TransactionID').text = transaction_id
            for field in ('Item.ItemID', 'Item.ConditionID', 'Item.ConditionDisplayName', 'Item.Variations'):
                ET.SubElement(request, 'OutputSelector').text = field
            try:
                response = self.post('https://api.ebay.com/ws/api.dll', headers={
                    'Content-Type':'text/xml', 'X-EBAY-API-CALL-NAME':'GetItem',
                    'X-EBAY-API-COMPATIBILITY-LEVEL':'1423', 'X-EBAY-API-SITEID':'0',
                    'X-EBAY-API-IAF-TOKEN':token}, data=ET.tostring(request,encoding='utf-8',xml_declaration=True),timeout=30,priority='background')
                response.raise_for_status()
                root = ET.fromstring(response.content)
                items = [n for n in list(root) if n.tag.split('}')[-1]=='Item']
                if value(root,'Ack') != 'Success' or child(root,'Errors') is not None:
                    self.reasons[key]='provider_error'
                elif len(items)!=1:
                    self.reasons[key]='provider_ambiguous_response' if items else 'provider_missing_condition'
                else:
                    returned=items[0]
                    if value(returned,'ItemID')!=item_id or (value(root,'TransactionID') and value(root,'TransactionID')!=transaction_id):
                        self.reasons[key]='provider_identity_mismatch'
                    elif child(returned,'Variations') is not None or child(returned,'Variation') is not None:
                        self.reasons[key]='variation'
                    elif not value(returned,'ConditionID'):
                        self.reasons[key]='provider_missing_condition'
                    elif value(returned,'ConditionID') not in CONDITIONS:
                        self.reasons[key]='provider_unmapped_condition'
                    else:
                        self.cache[key]=evidence(returned,item_id,transaction_id,'ebay_getitem_transaction')
                        self.reasons[key]='getitem_condition'
            except Exception as exc:
                # Never persist/log exception text, tokens or provider bodies.
                if getattr(exc,'resource',None) or type(exc).__name__ in ('EbayQuotaPaused','EbayRateLimitedError'):
                    self.paused=True
                    self.pause_reason='trading_reserve' if getattr(exc,'reason',None)=='protected_operational_capacity' else 'trading_pause'
                    self.reasons[key]=self.pause_reason
        found=self.cache.get(key)
        return self._result(found['normalized'] if found else current,self.reasons.get(key,'lookup_error'),found)


def stored_transaction_identity(existing):
    root=existing.get('raw_import_json') or {}
    if not isinstance(root,dict):
        return '', ''
    raw=root.get('Transaction') or {}
    if not isinstance(raw,dict):
        return '', ''
    item=raw.get('Item') or {}
    if not isinstance(item,dict):
        return '', ''
    if isinstance(item.get('Item'),dict):
        item=item['Item']
    return str(item.get('ItemID') or ''),str(raw.get('TransactionID') or '')


def refresh_tracked_unknown(transactions, existing_items, resolver, token, persist):
    """Optional metadata only, within orders already fetched by normal ingestion."""
    stats=Counter()
    for tx in transactions:
        item_id,tx_id=value(child(tx,'Item'),'ItemID'),value(tx,'TransactionID')
        matches=[r for r in existing_items if not r.get('manual_split_child') and stored_transaction_identity(r)==(str(item_id or ''),str(tx_id or ''))]
        if not item_id or not tx_id or len(matches)!=1:
            stats['missing_identity' if not item_id or not tx_id or not matches else 'ambiguous_existing_identity']+=1
            continue
        row=matches[0];raw=row.get('raw_import_json') or {};status=str(row.get('current_status') or '').lower()
        if preserved(row) or 'mbop_receiving_condition' in raw or 'cancel' in status or 'refund' in status:
            stats['protected_existing']+=1
            continue
        result=resolver.resolve(tx,token,row)
        try:
            applied=persist(row,result)
            stats['metadata_recorded' if applied else 'concurrent_or_protected']+=1
        except Exception:
            stats['metadata_persist_error']+=1
    return stats
