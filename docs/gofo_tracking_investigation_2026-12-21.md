# GOFO inbound tracking investigation — December 21, 2026

## Immediate delivery correction

The operator explicitly requested that eBay purchase `17-15550-62845` be marked
delivered before investigation. MBOP records one inbound package with tracking
`GFUS01088991770624`, carrier `Gofo Express`, and five units of Fight Night Round 3
(PS3), ASIN `B000JHMJDU`. The purchase item was awaiting_carrier_scan; no EasyPost
tracker, carrier scan, tracking URL or delivery timestamp had been recorded.

Applied the guarded, order/item/package-specific DML in
`sql/2026-12-21_mark_gofo_order_delivered.sql` to verified MBOP project
`froeucjkcepuhgwisped`. No schema migration was needed. Shipment and item status
now read Delivered, and the operational dashboard view returns the item as
Delivered. The package has a non-null delivered_date, satisfying Receiving's
package eligibility check.

The date is the **operator confirmation timestamp**, December 21 at
12:56:22 PM PST (20:56:22 UTC), not a claimed carrier scan time. The original
status and null carrier delivery time are retained under
`raw_tracking_json.manual_delivery_confirmation`; carrier_status remains null.
Quantity is still five, received_date is null and package received_verified is
false. No receiving confirmation, listing, cost, quantity, marketplace, return
or shipment-content change was performed.

## Confirmed production failure

The December 21 12:20 PM PST tracking run is
`7dc5f8c1-3b97-426a-962e-b191b421f1f0`, task
`eac64263ab2f47bfb4979a180a3c8f24`. Its CloudWatch stream is
`/ecs/mbop-scheduler` /
`scheduled/mbop-scheduler/eac64263ab2f47bfb4979a180a3c8f24`.
The actual target's two messages show a retry without carrier after supplying
`Gofo Express`, followed by an error that the tracking number does not match a
supported carrier format and a carrier should be specified. This order was
attempted; its failure was not merely inferred from the lack of a tracker ID.

`integrations/easypost_sync_shipments.py::normalize_carrier` maps USPS, UPS and
FedEx aliases, plus a specific DHL/USPS handoff. GOFO aliases are not mapped,
so eBay's `Gofo Express` is passed unchanged. `create_tracker` retries unsupported
carrier or credential failures using automatic detection. That fallback failed
for this GFUS number. No successful tracker was persisted.

Two read-only EasyPost requests inspected configured carrier accounts and
current GOFO metadata. The key used was compared in memory to the deployed
worker 206 secret and matched; neither key was emitted or saved. Production
has neither GofoAccount nor GofoWalletAccount configured. Live metadata lists
`gofo` / GofoAccount and `gofowallet` / GofoWalletAccount, with tracking supported
for both. No new account, tracker or charge-producing tracking probe was created.

EasyPost's [standalone tracking guidance](https://support.easypost.com/hc/en-us/articles/360044353091-Understanding-Trackers)
specifically lists Gofo among carriers requiring customer credentials for
standalone tracking. Its [Wallet guide](https://docs.easypost.com/carriers/gofo-wallet-guide)
provides a setup option without separately supplied GOFO credentials; the
[BYOCA guide](https://docs.easypost.com/carriers/gofo-byoca-guide) instead uses a
GOFO shipper account. Wallet shipping support alone is not proof that the account
can retrieve scans for labels purchased by unrelated eBay sellers.

## Additional findings

- The same production job reports `status=ok` while its metrics contain five
  individual errors: 136 candidates, 128 processed, two trackers created, 126
  reused and three skipped. The Python loop prints/catches per-shipment failures
  but does not return a failing exit code. Scheduler success currently does not
  mean all shipments tracked successfully.
- Normal eBay buyer ingestion intentionally skips existing orders that already
  have their tracking, absent cancellation/refund changes. Existing delivery
  extraction can accept eBay ActualDeliveryTime, but it is not a live fallback
  for all already-tracked unsupported-carrier orders under that policy.
- Delivered packages are excluded from ordinary undelivered EasyPost selection.
  Received/Listed purchase statuses are separately workflow-protected. The manual
  marker added here is audit metadata, not a newly implemented global sync
  override: an explicit legacy tracking refresh or full re-import can replace
  delivery fields. A future manual-delivery feature should preserve the operator
  confirmation across those writers until reconciliation.
- The order's imported carrier establishes that its seller supplied GOFO data to
  eBay. Public community discussions are inconsistent and no authoritative new
  eBay GOFO rollout date was verified. Do not infer scan coverage from accepting
  a carrier name or tracking number.

## Recommended implementation sequence

1. Keep EasyPost as the main tracking owner. Add explicit GOFO/Gofo Express alias
   handling using its canonical metadata names, retain the original eBay carrier
   value for audit, and stop repeatedly falling back to auto-detection after a
   known GOFO credential/configuration failure.
2. Validate GOFO Wallet/BYOCA eligibility for **incoming GFUS shipments whose
   labels were purchased by third-party eBay sellers**. The concrete support
   question is whether GofoWalletAccount permits standalone tracking for those
   labels, and which tracker carrier name/account association to use. Then run
   one bounded, explicitly authorized production tracker pilot. Validate a real
   event/delivery timestamp and webhook before enabling broader automation.
3. If EasyPost cannot supply those scans, evaluate a GOFO-specific fallback.
   [TrackingMore's GOFO Express API](https://www.trackingmore.com/gofoexpress-tracking-api)
   documents tracking, periodic checks and webhooks. Confirm this GFUS service
   and third-party-label coverage in a pilot before subscribing or integrating.
   GOFO also [announced its 17TRACK partnership](https://www.linkedin.com/posts/gofoglobal_gofoexpress-17track-ecommercedelivery-activity-7356700242085400576-Oh_3),
   making that another candidate. Similarly named GOFO/CIRRO/Parcll integrations
   should not be assumed interchangeable without a real GFUS test.
4. Show an actionable tracking-configuration failure in MBOP and mark runs with
   row failures degraded. Persist a bounded retry/backoff state so permanently
   unsupported carriers do not repeatedly consume new-tracker slots. Preserve
   operator confirmations and provider provenance. If adding another provider,
   explicitly design its ownership boundary with the current EasyPost-owned
   normalization/webhook workflow before implementation.

Manual reference: [GOFO's official tracking page](https://www.gofo.com/us/track).
No account was activated, support message sent, subscription started, provider
integration changed, scheduler launched, schedule edited or deployment performed
in this investigation. Existing pending FBA/MF generation changes are preserved.
