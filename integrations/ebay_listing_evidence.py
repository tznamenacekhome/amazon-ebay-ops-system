"""Shared listing evidence router. Matching and economics stay in the sourcing engine."""
from __future__ import annotations

import copy
import datetime as dt
import json
import os
import re
import time
from decimal import Decimal, InvalidOperation
from xml.sax.saxutils import escape

import requests

from ebay_browse_budget import production_budget, EbayQuotaPaused, RESOURCE, TRADING_RESOURCE
from ebay_trading import call, text, elements, TradingError


from ebay_provider_errors import ListingUnavailable, EvidenceUnavailable, EbayRateLimitedError, EbayTransientError


def number(value):
    try:
        result = Decimal(str(value))
        return result if result.is_finite() and result >= 0 else None
    except (InvalidOperation, TypeError):
        return None


def integer(value):
    value = number(value)
    return int(value) if value is not None and value == int(value) else None


def money(node):
    if node is None or number(node.text) is None or not node.get('currencyID'):
        return None
    return {'value':str(number(node.text)), 'currency':node.get('currencyID')}


def child(node, path):
    values = elements(node, path)
    return values[0] if values else None


def buyer(settings):
    return (str(getattr(settings,'buyer_country','US')), str(getattr(settings,'buyer_zip','')),
            max(int(getattr(settings,'quantity_for_shipping_estimate',1)),1))


def shipping_options(root, settings, *, quoted=False):
    country, zipcode, quantity = buyer(settings)
    detail = child(root,'ShippingDetails')
    if detail is None:
        return []
    exclusions = [e.text for e in elements(detail,'ExcludeShipToLocation')]
    # Flat domestic rates are reusable only when applicability is established.
    included={str(e.text or '').casefold() for e in elements(root,'ShipToLocations')}
    if not quoted and (country != 'US' or text(root,'Country') != 'US' or exclusions or not included.intersection({'us','worldwide'})):
        return []
    shipping_type = text(detail,'ShippingType','')
    if not quoted and shipping_type not in ('Flat','FlatDomesticCalculatedInternational'):
        return []
    options=[]
    for service in elements(detail,'ShippingServiceOptions'):
        name=text(service,'ShippingService','')
        if 'pickup' in name.lower():
            continue
        surcharge=number(text(service,'ShippingSurcharge'))
        if not quoted and surcharge is not None and surcharge>0:continue
        cost=money(child(service,'ShippingServiceCost'))
        if cost is None or cost['currency']!='USD':
            continue
        if quantity>1 and not quoted:
            extra=money(child(service,'ShippingServiceAdditionalCost'))
            if extra is None or extra['currency'] != cost['currency']:
                continue
            cost={**cost,'value':str(Decimal(cost['value'])+(quantity-1)*Decimal(extra['value']))}
        import_cost=money(child(service,'ImportCharge'))
        if import_cost and Decimal(import_cost['value'])>0:
            continue  # Imports require buyer-specific Browse verification.
        options.append({'shippingCost':cost,'shippingCostType':'FIXED', 'shippingServiceCode':name,
                        'mbopBuyerContext':{'country':country,'postalCode':zipcode,'quantity':quantity}})
    return options


def normalize_item(root, settings):
    """Convert public Trading fields into the existing Browse evidence contract."""
    item=child(root,'Item')
    if item is None:
        raise EvidenceUnavailable('Trading response has no item')
    legacy=text(item,'ItemID')
    if not legacy or not legacy.isdigit():
        raise EvidenceUnavailable('Trading response has invalid listing identity')
    quantity,sold=integer(text(item,'Quantity')),integer(text(item,'SellingStatus/QuantitySold'))
    available=max(quantity-sold,0) if quantity is not None and sold is not None else None
    status=text(item,'SellingStatus/ListingStatus')
    ended=status in ('Completed','Ended') or available==0 or text(item,'ListingOnHold')=='true' or text(item,'SellingStatus/ListingOnHold')=='true'
    try:
        end=dt.datetime.fromisoformat(text(item,'ListingDetails/EndTime','').replace('Z','+00:00'))
        if end.tzinfo and end<=dt.datetime.now(dt.UTC):ended=True
    except ValueError:
        pass
    listing_type=text(item,'ListingType')
    options=[]
    auction=listing_type in ('Chinese','Dutch')
    if auction:options.append('AUCTION')
    if listing_type in ('FixedPriceItem','StoresFixedPrice') or text(item,'ListingDetails/BuyItNowAvailable')=='true':options.append('FIXED_PRICE')
    if text(item,'BestOfferDetails/BestOfferEnabled')=='true':options.append('BEST_OFFER')
    images=[{'imageUrl':e.text} for e in elements(item,'PictureDetails/PictureURL') if e.text]
    gallery=text(item,'PictureDetails/GalleryURL')
    if not images and gallery:images=[{'imageUrl':gallery}]
    aspects=[{'name':text(e,'Name'),'value':'; '.join(v.text or '' for v in elements(e,'Value'))}
             for e in elements(item,'ItemSpecifics/NameValueList') if text(e,'Name')]
    price=money(child(item,'SellingStatus/CurrentPrice'))
    bin_price=money(child(item,'BuyItNowPrice'))
    payload={'itemId':f'v1|{legacy}|0','legacyItemId':legacy,'title':text(item,'Title'),
      'description':text(item,'Description'),'conditionId':text(item,'ConditionID'),
      'condition':text(item,'ConditionDisplayName'),'conditionDescription':text(item,'ConditionDescription'),
      'localizedAspects':aspects,'categoryId':text(item,'PrimaryCategory/CategoryID'),
      'categories':[{'categoryId':text(item,'PrimaryCategory/CategoryID'),'categoryName':text(item,'PrimaryCategory/CategoryName')}],
      'categoryPath':text(item,'PrimaryCategory/CategoryName'),'image':images[0] if images else {},
      'additionalImages':images[1:],'seller':{'username':text(item,'Seller/UserID'),
        'feedbackScore':integer(text(item,'Seller/FeedbackScore')),'feedbackPercentage':text(item,'Seller/PositiveFeedbackPercent')},
      'itemLocation':{'country':text(item,'Country'),'postalCode':text(item,'PostalCode'),'city':text(item,'Location')},
      'price':bin_price if auction and 'FIXED_PRICE' in options else price,
      'buyingOptions':options,'itemEndDate':text(item,'ListingDetails/EndTime'),
      'itemWebUrl':text(item,'ListingDetails/ViewItemURL'),
      'estimatedAvailabilities':[{'estimatedAvailabilityStatus':'OUT_OF_STOCK' if ended else 'IN_STOCK' if status=='Active' and available is not None else 'UNKNOWN',
                                 'estimatedAvailableQuantity':available}],
      'shippingOptions':shipping_options(item,settings), 'shipToLocations':{'regionIncluded':[{'regionName':e.text} for e in elements(item,'ShipToLocations')],
         'regionExcluded':[{'regionName':e.text} for e in elements(item,'ShippingDetails/ExcludeShipToLocation')]},
      'mbopEvidence':{'provider':'trading','schemaVersion':1,'listingStatus':status,'ended':ended,'shippingType':text(item,'ShippingDetails/ShippingType'),
                      'revision':text(item,'ReviseStatus/ItemRevised'),'variationUnverified':child(item,'Variations') is not None}}
    if auction:
        payload['currentBidPrice']=price
        payload['bidCount']=integer(text(item,'SellingStatus/BidCount'))
    if child(item,'Variations') is not None:
        payload['itemGroupHref']='trading:variation-requires-browse'
    return payload


SELECTORS=('ItemID','Title','Description','ConditionID','ConditionDisplayName','ConditionDescription','ItemSpecifics',
 'PrimaryCategory','PictureDetails','Seller','Country','PostalCode','Location','SellingStatus','Quantity','ListingType',
 'ListingDetails','BestOfferDetails','BuyItNowPrice','Variations','ShippingDetails','ShipToLocations','ListingOnHold','ReviseStatus')


class ListingRouter:
    def __init__(self, token, settings, *, gate=None, operational=False):
        self.token,self.settings=token,settings
        self.operational=operational
        # Operational reads are outside sourcing class shares, but remain
        # nonessential and cannot consume the protected operational reserve.
        self.priority='operational' if operational else None
        self.gate=gate if gate is not None else production_budget()
        self.user_token=None
        self.cache={}

    def event(self,event,resource=RESOURCE):
        if self.gate:self.gate.event(event,resource)

    def check(self):
        if not self.gate:return
        pauses=[]
        resources=[TRADING_RESOURCE,RESOURCE] if self.enabled() else [RESOURCE]
        for resource in resources:
            try:return self.gate.reserve(resource,peek=True)
            except EbayQuotaPaused as error:pauses.append(error)
        raise self.pause(pauses)

    def enabled(self):
        return os.getenv('MBOP_EBAY_TRADING_ENRICHMENT','false').lower() in ('1','true')

    @staticmethod
    def pause(pauses):
        from ebay_browse_budget import parsed
        return min(pauses,key=lambda e:parsed(e.retry_at) if e.retry_at else __import__('datetime').datetime.max.replace(tzinfo=__import__('datetime').UTC))

    def key(self,item_id):
        from ebay_sourcing_search import end_user_context_header
        country,zipcode,quantity=buyer(self.settings)
        context=end_user_context_header(self.settings)
        if quantity!=1:context+=f'|quantity={quantity}'
        return {'app_key':self.gate.app if self.gate else '', 'marketplace':'EBAY_US','item_id':item_id,'buyer_context':context}

    def remember(self,key,payload):
        """Save provider observations, never an ASIN-specific evaluation verdict."""
        payload=copy.deepcopy(payload)
        payload.setdefault('mbopObservation',{'fetchedAt':dt.datetime.now(dt.UTC).isoformat(),
            'buyerContext':key['buyer_context'],'marketplace':key['marketplace']})
        # Reusing a search quote must not give that older quote a new lifetime.
        times=[payload['mbopObservation']['fetchedAt']]+[
            s['mbopShippingObservation']['fetchedAt'] for s in payload.get('shippingOptions') or []
            if s.get('mbopShippingObservation')]
        payload['mbopObservation']['fetchedAt']=min(times,key=lambda t:dt.datetime.fromisoformat(t.replace('Z','+00:00')))
        self.cache[json.dumps(key,sort_keys=True)]=(time.monotonic(),payload)
        if self.gate:
            response=requests.Response();response.status_code=200
            response._content=json.dumps(payload).encode();self.gate.save(key,response)
        return payload

    def reuse_search_shipping(self,payload,summary):
        """Reuse only fresh, request-scoped quotes for this exact offered item."""
        if not summary or summary.get('itemId')!=payload.get('itemId') or payload.get('itemGroupHref') or summary.get('itemGroupHref'):return False
        observed=summary.get('_mbopSearchObservation') or {}
        country,zipcode,quantity=buyer(self.settings)
        if observed.get('buyer')!={'country':country,'postalCode':zipcode,'quantity':quantity} or observed.get('marketplace')!='EBAY_US':return False
        try:
            at=dt.datetime.fromisoformat(str(observed['fetchedAt']).replace('Z','+00:00'))
            age=(dt.datetime.now(dt.UTC)-at).total_seconds()
            if age<0 or age>=max(30,min(int(os.getenv('MBOP_EBAY_EVIDENCE_TTL_SECONDS','900')),900)):return False
        except (KeyError,TypeError,ValueError):return False
        if any(summary.get(k)!=payload.get(k) for k in ('title','conditionId')):return False
        if (summary.get('seller') or {}).get('username')!=(payload.get('seller') or {}).get('username'):return False
        p,s=payload.get('price') or {},summary.get('price') or {}
        if p.get('currency')!='USD' or s.get('currency')!='USD' or number(p.get('value')) is None or number(p.get('value'))!=number(s.get('value')):return False
        if (payload.get('itemLocation') or {}).get('country')!=country or (summary.get('itemLocation') or {}).get('country')!=country:return False
        if (payload.get('shipToLocations') or {}).get('regionExcluded') or (summary.get('shipToLocations') or {}).get('regionExcluded'):return False
        if set(payload.get('buyingOptions') or [])!=set(summary.get('buyingOptions') or []):return False
        options=[]
        for option in summary.get('shippingOptions') or []:
            cost=option.get('shippingCost') or {};destination=option.get('shipToLocationUsedForEstimate') or {}
            if option.get('shippingCostType')!='FIXED' or cost.get('currency')!='USD' or number(cost.get('value')) is None:continue
            if (destination.get('country') and destination['country']!=country) or (destination.get('postalCode') and str(destination['postalCode'])!=zipcode):continue
            if option.get('mbopBuyerContext') and option['mbopBuyerContext']!=observed['buyer']:continue
            if any(option.get(k) for k in ('importCharges','importCharge')):continue
            if 'pickup' in str(option.get('shippingServiceCode','')).lower():continue
            options.append({**copy.deepcopy(option),'mbopBuyerContext':observed['buyer'],
                'mbopShippingObservation':{'source':'browse_search','fetchedAt':observed['fetchedAt']}})
        if not options:return False
        payload['shippingOptions']=options
        return True

    @staticmethod
    def summary_conflicts(cached,summary):
        if not summary:return False
        for key in ('title','conditionId','conditionDescription','itemEndDate'):
            if summary.get(key) is not None and summary[key]!=cached.get(key):return True
        for key in ('price','currentBidPrice'):
            if summary.get(key) is not None:
                a,b=summary[key],cached.get(key) or {}
                if a.get('currency')!=b.get('currency') or number(a.get('value')) is None or number(a.get('value'))!=number(b.get('value')):return True
        if (summary.get('seller') or {}).get('username') and str(summary['seller']['username']).casefold()!=str((cached.get('seller') or {}).get('username','')).casefold():return True
        if summary.get('buyingOptions') is not None and set(summary['buyingOptions'])!=set(cached.get('buyingOptions') or []):return True
        if summary.get('estimatedAvailabilities') is not None and summary['estimatedAvailabilities']!=cached.get('estimatedAvailabilities'):return True
        if summary.get('shippingOptions'):
            offered=next((s.get('shippingCost') for s in summary['shippingOptions'] if s.get('shippingCost')),None)
            known=next((s.get('shippingCost') for s in cached.get('shippingOptions') or [] if s.get('shippingCost')),None)
            if offered and known and (offered.get('currency')!=known.get('currency') or number(offered.get('value'))!=number(known.get('value'))):return True
        return False

    def browse(self,item_id):
        from ebay_sourcing_search import get_with_retries, end_user_context_header
        quantity=buyer(self.settings)[2]
        response,metrics=get_with_retries(f'https://api.ebay.com/buy/browse/v1/item/{item_id}',call_type='detail',
          headers={'Authorization':f'Bearer {self.token}','X-EBAY-C-MARKETPLACE-ID':'EBAY_US',
                   'X-EBAY-C-ENDUSERCTX':end_user_context_header(self.settings)},
          params={'quantity_for_shipping_estimate':str(quantity)},timeout=30, priority=self.priority,
          bypass_cache=True)
        # The router already attempted evidence reuse. A fallback needs the real
        # Browse observation, not its own just-persisted partial Trading payload.
        if response.status_code in (404,410):raise ListingUnavailable('Listing unavailable from eBay',metrics)
        if not response.ok:raise EbayTransientError(f'Browse HTTP {response.status_code}',metrics)
        return response.json(),metrics

    def trading_call(self,method,fields):
        # Cached GetItem evidence can reach a shipping quote before this router
        # has made any Trading request. Authenticate every live Trading path.
        if self.user_token is None:
            from refresh_sourcing_listing_availability_trading_fallback import get_access_token
            self.user_token=get_access_token()
        return call(self.user_token,method,fields,priority=self.priority)

    def trading(self,legacy):
        fields=f'<ItemID>{legacy}</ItemID><DetailLevel>ReturnAll</DetailLevel><IncludeItemSpecifics>true</IncludeItemSpecifics>'
        fields+=''.join(f'<OutputSelector>{s}</OutputSelector>' for s in SELECTORS)
        return normalize_item(self.trading_call('GetItem',fields),self.settings)

    def picture_urls(self,item_id):
        """Optional URL metadata only; never retrieve or interpret image bytes.

        Ended purchases may be absent from Browse, so preserve Trading fallback.
        This path cannot certify availability or purchase eligibility.
        """
        if not re.fullmatch(r'\d{9,15}',str(item_id or '')):return []
        rest_id=f'v1|{item_id}|0'
        key=self.key(rest_id)
        cached=self.gate.cached(key) if self.gate else None
        payload=cached.json() if cached is not None else None
        errors=[]
        providers=[RESOURCE]+([TRADING_RESOURCE] if self.enabled() else [])
        for provider in ([None] if payload else [])+providers:
            try:
                if provider==RESOURCE:payload,_=self.browse(rest_id)
                elif provider==TRADING_RESOURCE:payload=self.trading(str(item_id))
                if not payload or payload.get('itemId')!=rest_id:continue
                urls=[]
                for entry in [payload.get('image') or {},*(payload.get('additionalImages') or [])]:
                    url=entry.get('imageUrl','')
                    if isinstance(url,str) and url.startswith('https://') and url not in urls:urls.append(url)
                if urls:
                    if provider is not None and self.gate:
                        response=requests.Response();response.status_code=200
                        response._content=json.dumps(payload).encode();self.gate.save(key,response)
                    return urls[:12]
            except (ListingUnavailable,EvidenceUnavailable,TradingError,requests.RequestException,
                    EbayQuotaPaused,EbayRateLimitedError,EbayTransientError) as error:
                errors.append(error)
        if errors:raise errors[-1]
        return []

    @staticmethod
    def terminal(payload):
        from refresh_sourcing_listing_availability import listing_is_available
        return bool((payload.get('mbopEvidence') or {}).get('ended')) or not listing_is_available(payload)[0]

    @staticmethod
    def missing(payload,required):
        from ebay_availability import quantity_evidence
        if payload.get('itemGroupHref') and (str(payload.get('itemId','')).endswith('|0') or (payload.get('mbopEvidence') or {}).get('variationUnverified')):
            return ['exact_variation']
        missing=[]
        paths={'conditionId':payload.get('conditionId'),'seller':(payload.get('seller') or {}).get('username'),
               'country':(payload.get('itemLocation') or {}).get('country'),'price':(payload.get('price') or {}).get('value'),
               'availability':quantity_evidence(payload)[0]}
        for key,value in paths.items():
            if value is None or value=='':missing.append(key)
        if (payload.get('price') or {}).get('currency')!='USD':missing.append('currency')
        if not payload.get('buyingOptions'):missing.append('buying_options')
        availability=next(iter(payload.get('estimatedAvailabilities') or [{}]))
        if availability.get('estimatedAvailabilityStatus')=='UNKNOWN':missing.append('availability_status')
        aspects={a.get('name','').lower():a.get('value') for a in payload.get('localizedAspects') or []}
        for key in required:
            if key.startswith('localizedAspects.') and not aspects.get(key.split('.',1)[1].lower()):missing.append(key)
        return missing

    def shipping_verified(self, payload):
        from decimal import Decimal, InvalidOperation
        country,zipcode,quantity = buyer(self.settings)
        for option in payload.get('shippingOptions') or []:
            cost = option.get('shippingCost') or {}
            if cost.get('value') is None:
                continue
            try:
                amount = Decimal(str(cost['value']))
            except (InvalidOperation,ValueError):
                return False
            destination = option.get('shipToLocationUsedForEstimate') or {}
            scoped=option.get('mbopBuyerContext')
            if scoped and scoped!={'country':country,'postalCode':zipcode,'quantity':quantity}:return False
            return (cost.get('currency') == 'USD' and amount.is_finite() and amount >= 0
                    and (not destination.get('country') or destination['country'] == country)
                    and (not destination.get('postalCode') or str(destination['postalCode']) == str(zipcode)))
        return False

    def get(self, item_id, **kwargs):
        from ebay_provider_errors import capture_attempts, ProviderError
        with capture_attempts() as attempts:
            try:
                payload, metrics = self._get(item_id, **kwargs)
                metrics.update(attempts)
                return payload, metrics
            except ProviderError as error:
                error.metrics.update(attempts)
                error.context.setdefault('ebay_item_id', str(item_id))
                raise
            except ListingUnavailable as error:
                error.metrics.update(attempts)
                raise

    def _get(self,item_id,*,summary=None,required=(),viable=None,shipping=True):
        if str(item_id).isdigit():item_id=f'v1|{item_id}|0'
        match=re.fullmatch(r'v1\|(\d+)\|(\d+)',str(item_id))
        if not match:raise EvidenceUnavailable('Invalid eBay listing ID')
        key=self.key(item_id);memory_key=json.dumps(key,sort_keys=True)
        metrics={};entry=self.cache.get(memory_key)
        cached=entry[1] if entry and time.monotonic()-entry[0]<max(30,min(int(os.getenv('MBOP_EBAY_EVIDENCE_TTL_SECONDS','900')),900)) else None
        if cached is None and self.gate:
            response=self.gate.cached(key)
            if response is not None:cached=response.json()
        if cached and (cached.get('mbopEvidence') or {}).get('provider')=='trading' and cached['mbopEvidence'].get('schemaVersion')!=1:cached=None
        if cached and cached.get('mbopObservation'):
            try:
                age=(dt.datetime.now(dt.UTC)-dt.datetime.fromisoformat(cached['mbopObservation']['fetchedAt'].replace('Z','+00:00'))).total_seconds()
                if age<0 or age>=max(30,min(int(os.getenv('MBOP_EBAY_EVIDENCE_TTL_SECONDS','900')),900)):cached=None
            except (KeyError,TypeError,ValueError):cached=None
        # Fresh contradictory search evidence invalidates the full cached observation.
        if cached and self.summary_conflicts(cached,summary):cached=None
        if cached and self.terminal(cached):
            self.event('cache_hit');metrics['duplicate_detail_calls_prevented_count']=1
            return copy.deepcopy(cached),metrics
        if cached and not cached.get('itemGroupHref') and not self.missing(cached,required) and (cached.get('price') or {}).get('currency')=='USD' and viable is not None and not viable(cached):
            self.event('cache_hit');metrics['duplicate_detail_calls_prevented_count']=1
            return copy.deepcopy(cached),metrics
        if cached and not cached.get('itemGroupHref') and not self.missing(cached,required) and (not shipping or self.shipping_verified(cached) or self.terminal(cached)):
            self.event('cache_hit');metrics['duplicate_detail_calls_prevented_count']=1
            return copy.deepcopy(cached),metrics
        preferred=[TRADING_RESOURCE,RESOURCE] if self.enabled() and match[2]=='0' else [RESOURCE]
        if self.operational:preferred=list(reversed(preferred))
        pauses=[];failures=[];incomplete=[];systemic=[];attempts=[]
        for provider in preferred:
            try:
                if self.gate:
                    state=self.gate.reserve(provider,peek=True,priority=self.priority)
                    expected=2 if provider==TRADING_RESOURCE and shipping and not (cached or summary or {}).get('shippingOptions') else 1
                    if isinstance(state,dict) and state.get('remaining',expected)-state.get('protected',0)<expected:
                        raise EbayQuotaPaused('Insufficient headroom for detail and shipping',state.get('reset'),provider)
                if provider==TRADING_RESOURCE:
                    if cached and (cached.get('mbopEvidence') or {}).get('provider')=='trading':
                        payload=copy.deepcopy(cached);self.event('cache_hit',provider)
                    else:
                        payload=self.trading(match[1])
                else:
                    payload,calls=self.browse(item_id)
                    for k,v in calls.items():metrics[k]=metrics.get(k,0)+v
                if payload.get('itemId')!=item_id or not payload.get('title'):
                    raise EvidenceUnavailable('Provider returned mismatched or missing listing identity')
                # Never apply identity/economic screening to an unverified parent
                # variation or treat a foreign currency as US dollars.
                if payload.get('itemGroupHref') and match[2]=='0' and not (
                    (payload.get('mbopEvidence') or {}).get('listingStatus') in ('Completed','Ended')):
                    if provider==TRADING_RESOURCE:
                        payload=self.remember(key,payload)
                        self.event('fallback_missing_exact_variation',provider)
                        failures.append('Trading variation requires Browse verification')
                        incomplete.append('exact_variation')
                        attempts.append({'provider':provider,'classification':'incomplete_evidence','missing_fields':['exact_variation']})
                        continue
                    raise EvidenceUnavailable('Exact purchasable variation requires review')
                if (payload.get('price') or {}).get('currency')!='USD' and not self.terminal(payload):
                    if provider==TRADING_RESOURCE:
                        payload=self.remember(key,payload)
                        self.event('fallback_missing_currency',provider)
                        failures.append('Trading currency requires Browse verification')
                        incomplete.append('currency')
                        attempts.append({'provider':provider,'classification':'incomplete_evidence','missing_fields':['currency']})
                        continue
                    raise EvidenceUnavailable('US pricing currency remains unverified')
                if self.terminal(payload):
                    payload=self.remember(key,payload)
                    return payload,metrics
                if provider==TRADING_RESOURCE and not self.shipping_verified(payload) and self.reuse_search_shipping(payload,summary):
                    self.event('search_shipping_reused',provider)
                # Never inherit a summary's stale commercial values over Trading unknowns.
                # Complete requested identity evidence before applying the final
                # policy. A partial provider response may need corroboration from
                # the fallback and must not become a new early false exclusion.
                missing=self.missing(payload,required)
                reject=not missing and viable is not None and not viable(payload)
                if reject:
                    payload=self.remember(key,payload)
                    self.event('preliminary_exclusion',provider)
                    return payload,metrics
                if provider==TRADING_RESOURCE and not missing and shipping and not self.shipping_verified(payload):
                    if 'Calculated' in (payload.get('mbopEvidence') or {}).get('shippingType',''):
                        country,zipcode,quantity=buyer(self.settings)
                        if zipcode:
                            fields=f'<ItemID>{match[1]}</ItemID><DestinationCountryCode>{escape(country)}</DestinationCountryCode><DestinationPostalCode>{escape(zipcode)}</DestinationPostalCode><QuantitySold>{quantity}</QuantitySold>'
                            try:
                                quote=self.trading_call('GetItemShipping',fields)
                            except (EbayQuotaPaused,EbayRateLimitedError,EbayTransientError,TradingError,requests.RequestException):
                                self.remember(key,payload)
                                raise
                            payload['shippingOptions']=shipping_options(quote,self.settings,quoted=True)
                    if not self.shipping_verified(payload):missing.append('buyer_shipping')
                if missing and provider==TRADING_RESOURCE:
                    payload=self.remember(key,payload)
                    self.event('fallback_missing_'+missing[0],provider)
                    incomplete.extend(missing)
                    failures.append('Trading incomplete: '+','.join(missing))
                    attempts.append({'provider':provider,'classification':'incomplete_evidence','missing_fields':missing})
                    continue
                if shipping and not self.shipping_verified(payload):
                    missing.append('buyer_shipping')
                if payload.get('itemGroupHref') and match[2]=='0':
                    raise EvidenceUnavailable('Exact purchasable variation requires review')
                if missing:raise EvidenceUnavailable('Required evidence remains unknown: '+','.join(missing), context={'missing_fields':missing})
                payload=self.remember(key,payload)
                return payload,metrics
            except (EbayQuotaPaused,EbayRateLimitedError) as error:
                is_systemic=getattr(error, 'reason', '') in ('provider_transport_failure', 'provider_server_failure', 'provider_api_system_failure', 'provider_authorization_failure')
                if is_systemic:
                    systemic.append(error)
                else:
                    pauses.append(error)
                if isinstance(error,EbayRateLimitedError):
                    for k,v in error.metrics.items():metrics[k]=metrics.get(k,0)+v
                attempts.append({'provider':provider,'classification':'systemic' if is_systemic else 'capacity','reason':getattr(error,'reason',str(error)),'retry_at':error.retry_at})
                self.event('fallback_provider_failure' if is_systemic else 'fallback_capacity',provider)
            except EvidenceUnavailable as error:
                incomplete.extend(error.context.get('missing_fields',[]))
                for k,v in error.metrics.items():metrics[k]=metrics.get(k,0)+v
                failures.append(str(error))
                attempts.append({'provider':provider,'classification':'incomplete_evidence','message':str(error)})
                self.event('fallback_incomplete_evidence',provider)
            except (TradingError,requests.RequestException,EbayTransientError) as error:
                # eBay documents 17 as item-level inaccessibility (including
                # wrong ID/environment), not proof of an account-wide outage.
                if isinstance(error,TradingError) and error.codes and set(error.codes)=={'17'}:
                    incomplete.append('listing_access')
                    failures.append(str(error))
                    attempts.append({'provider':provider,'classification':'incomplete_evidence','codes':error.codes})
                    continue
                systemic.append(error);failures.append(str(error))
                if isinstance(error,EbayTransientError):
                    for k,v in error.metrics.items():metrics[k]=metrics.get(k,0)+v
                attempts.append({'provider':provider,'classification':'systemic','message':str(error)})
                self.event('fallback_provider_failure',provider)
        context={'ebay_item_id':item_id,'missing_fields':sorted(set(incomplete)), 'provider_attempts':attempts}
        metrics['failed_enrichment_count']=metrics.get('failed_enrichment_count',0)+1
        if systemic:
            error=systemic[-1]
            raise EbayTransientError('; '.join(failures) or str(error),metrics,context=context,
                retry_at=getattr(error,'retry_at',None),resource=getattr(error,'resource','buy.browse'),
                reason=getattr(error,'reason','provider_failure'))
        if pauses and not failures:
            error=self.pause(pauses)
            self.event('awaiting_capacity',error.resource)
            raise EbayRateLimitedError('Listing evidence pending: '+str(error),metrics,
                retry_at=error.retry_at,resource=error.resource,reason=getattr(error,'reason',None),context=context)
        retry=self.pause(pauses).retry_at if pauses else None
        raise EvidenceUnavailable('; '.join(failures) or 'Required listing evidence unavailable',metrics,
            retry_at=retry,reason='provider_capacity_with_incomplete_evidence' if pauses else 'missing_evidence',context=context)



_routers={}


def router_for(token,settings,*,operational=False):
    key=(token,buyer(settings),operational)
    if key not in _routers:
        if len(_routers)>4:_routers.clear()
        _routers[key]=ListingRouter(token,settings,operational=operational)
    return _routers[key]
