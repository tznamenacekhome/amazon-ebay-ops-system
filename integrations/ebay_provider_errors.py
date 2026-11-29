"""Canonical provider outcomes shared by executable workers and adapters.

This module deliberately imports no executable integration.
"""
from __future__ import annotations
from contextvars import ContextVar
from contextlib import contextmanager

_attempts = ContextVar('ebay_provider_attempts', default=None)


@contextmanager
def capture_attempts():
    counts = {}
    token = _attempts.set(counts)
    try:
        yield counts
    finally:
        _attempts.reset(token)


def record_attempt(method):
    counts = _attempts.get()
    if counts is not None:
        key = {'GetItem': 'trading_get_item_count',
               'GetItemShipping': 'trading_get_shipping_count'}.get(method, 'trading_other_call_count')
        counts[key] = counts.get(key, 0) + 1


def empty_call_metrics():
    return {key: 0 for key in (
        'search_call_count', 'detail_call_count', 'failed_search_call_count',
        'failed_detail_call_count', 'retry_http_attempt_count',
        'rate_limited_http_attempt_count', 'trading_get_item_count',
        'trading_get_shipping_count')}


class ProviderError(RuntimeError):
    classification = 'systemic'

    def __init__(self, message, metrics=None, *, retry_at=None, resource='buy.browse',
                 provider=None, reason=None, context=None):
        super().__init__(message)
        self.metrics = dict(metrics) if metrics is not None else empty_call_metrics()
        self.retry_at, self.resource = retry_at, resource
        self.provider = provider or resource
        self.reason = reason or self.classification
        self.context = dict(context or {})

    def diagnostic(self):
        return dict(classification=self.classification, message=str(self),
                    provider=self.provider, resource=self.resource, reason=self.reason,
                    retry_at=self.retry_at, **self.context)


class EbayRateLimitedError(ProviderError):
    classification = 'capacity'


class EbayTransientError(ProviderError):
    classification = 'systemic'


class EvidenceUnavailable(ProviderError):
    classification = 'incomplete_evidence'


class ListingUnavailable(ValueError):
    """A positively established unavailable listing; never missing evidence."""
    def __init__(self, message, metrics=None):
        super().__init__(message)
        self.metrics = dict(metrics or {})
