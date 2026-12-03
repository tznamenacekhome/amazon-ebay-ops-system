# B07D767FMV MF oversale investigation — Nov 25, 2026

Read-only investigation. No order, inventory, listing, credential, schedule or
permission was changed. Existing uncommitted edition-matching work was preserved.
Three scoped provider reads were made: two exact-SKU Listings Items GETs and one
non-PII single-order GET, after verifying the configured seller and US marketplace.

## Conclusion

The shortage is on **legacy SKU 1056263378**, not the correctly depleted
**MF-1056263378** listing. One local physical copy was sold/shipped on the prefixed
SKU; a later merchant-fulfilled order arrived on the legacy SKU, with no local lot
available for it. The legacy listing retains a submitted DEFAULT merchant quantity
of 1 alongside AMAZON_NA FBA configuration.

The evidence strongly points to the original merchant listing configuration being
left behind when the same copy was recovered/relisted under the prefixed SKU.
Listing recovery moved local lot ownership without creating another physical unit,
but it did not reconcile/retire the legacy merchant configuration on Amazon.
The exact external writer/upload cannot be identified from MBOP alone; InventoryLab
or Seller Central feed/change history is needed to conclusively attribute it.

This is a duplicate stock commitment across different SKU/channel identities,
not duplicate consumption by the physical ledger. The MF ledger correctly consumed
its single unit once and records the second order's one-unit shortage.

## Timeline — Pacific Time

| Time | Evidence |
|---|---|
| Nov 15, 3:24 p.m. | Original MF batch f35be8e5-f40e-4c12-9cce-05da20048fd4 exported one Battlefield V copy at $17.80 cost. MSKU was blank. |
| Nov 15, 3:58:13 p.m. | Batch completed and physical merchant lot recorded for that single purchase item. |
| Nov 15, 3:58:45 p.m. | Amazon's legacy SKU lastUpdatedDate, verified directly. This is 32 seconds after original batch completion. It now retains DEFAULT quantity 1 plus AMAZON_NA attributes. |
| Nov 20, 9:10 a.m. | Recovery batch aeec25a8-d679-46b5-94ab-30eb1f884f55 reexported that same source purchase item, again one unit with a blank MSKU. The existing physical lot was transferred, not duplicated. |
| Nov 20, 2:26 p.m. | Amazon created MF-1056263378 with one MF unit. |
| Nov 20, 3:51 p.m. | MBOP reconciled the existing merchant lot to MF-1056263378. |
| Nov 22, 4:25 p.m. | Order **113-2414699-4161813**, one unit on MF-1056263378. Amazon reports merchant fulfillment. |
| By Nov 23, 11:51 a.m. | MBOP observed the shipped-unit delta and allocated one shipment against the single physical lot. Its on-hand balance became zero. This is an observation timestamp, not a claimed dispatch time. |
| Nov 24, 1:21 p.m. | Order **113-8909803-2819448**, one unit on **1056263378**. Amazon directly confirms fulfilledBy MERCHANT, fulfillmentStatus UNSHIPPED, US marketplace. No local stock backs that SKU. |

The recovery release notes explicitly say that all recovery MSKUs were blank for
InventoryLab assignment and that no Amazon write/upload was performed by the
recovery itself: [Nov 20 recovery receipt](aws/RELEASE_2026-11-20_MF_BATCH_RECOVERY.md).
Thus the timing links the problem to that listing/recovery workflow, but does not
prove which application or operator submitted each Amazon change.

## Direct Amazon verification

**1056263378:**

- US ASIN B07D767FMV; BUYABLE and DISCOVERABLE.
- Live fulfillmentAvailability reports AMAZON_NA only.
- Submitted fulfillment_availability contains both AMAZON_NA and DEFAULT quantity 1.
- lastUpdatedDate 2026-11-15T23:58:45.965Z.

**MF-1056263378:**

- US ASIN B07D767FMV; DISCOVERABLE, not BUYABLE.
- Live DEFAULT quantity **0**.
- Submitted DEFAULT quantity still **1**, illustrating that submitted quantity
  persists after a sale and is not remaining available inventory.

Do not infer that the legacy SKU currently has one buyable MF unit from the
submitted attribute. Current live data does not expose a DEFAULT quantity for
that SKU. The confirmed merchant order proves the historical MF sale; the
retained submitted attributes corroborate the mixed configuration. BUYABLE can
refer to its FBA offer. Amazon distinguishes submitted listing attributes from
fulfillment availability in its [Listings Items guide](https://developer-docs.amazon.com/sp-api/lang-en_EN/docs/manage-product-listings-guide).

The latest FBA inventory snapshot (Nov 24, 8:31 p.m. Pacific) has **3 fulfillable
units** on 1056263378. The preceding daily snapshot had 3 reserved / 0 fulfillable.
This does not turn the new order into an FBA order or prove precise availability
at the instant it was placed. It may provide a separate fulfillment option after
operator review; no fulfillment action was initiated.

The direct order response places its latest ship-by at **Nov 25, 11:59 p.m.
Pacific**. No customer/buyer/address datasets were requested or recorded here.

## Why MBOP did not make the shortage obvious

1. `integrations/amazon_mf.py:offer` returns None when live availability contains
   AMAZON_NA but no DEFAULT, before addressing a submitted DEFAULT component.
   This preserves the rule against guessing MF inventory from submitted quantity,
   but means the legacy mixed configuration has no MF-offer observation or conflict
   warning. Daily listing reports also classify it as AMAZON_NA/FBA.
2. The order importer correctly retains the exact SKU and merchant fulfillment.
   It does not substitute the prefixed SKU or allocate across FBA/MF identities.
3. The inventory view includes this order-only SKU, with **available -1, shortage
   1, unmatched_sku true**, but derives ASIN/title only from offers or physical lots.
   Since this SKU has neither, **ASIN and title are null despite the order having
   both**. Searching B07D767FMV therefore misses this row.
4. MF Inventory defaults to the In Stock filter, which requires a known in-stock
   MF offer. The unmatched order-only row has no listing state and is not shown by
   that default. Searching the ASIN instead shows only MF-1056263378: zero on hand,
   zero listed, no reservation shortage for that separate identity.
5. MF sync is read-only toward Amazon. Detecting zero physical stock on one SKU
   does not zero or close another merchant configuration automatically.

The single stock lot is 21be3f10-b854-4f45-b6c5-182cb2f63f53, linked to merchant
listing lot 638f662b-76f6-4fd8-86ed-d2fa62fabea0. It has one immutable shipment
allocation of one unit for the first order. There is no stock-creating recovery
duplication or second shipment consumption in the records examined.

## Follow-up recommendations — not executed

- Reconcile the **merchant component** of legacy SKU 1056263378 against its
  prefixed counterpart. Verify its actual MF state/change history before altering
  anything. Do not close/delete the FBA listing wholesale: it has separate FBA stock.
- Surface merchant orders without offer/lot mappings as explicit shortages,
  retaining order-derived ASIN/title for search and surfacing them independently
  of the normal In Stock filter.
- Flag channel contradictions/mixed submitted configuration for review, without
  treating submitted DEFAULT quantity as live available inventory or changing an
  FBA SKU's identity by ASIN fallback.
- Before recovery/relisting under another SKU, require reconciliation of old
  merchant exposure for the same physical allocation. Keep physical lot transfer
  idempotency, but also make the external-offer transition explicit.
- Inspect the original listing upload/change history around Nov 15, 3:58 p.m. and
  Nov 20, 2:26 p.m. to identify the external writer and establish whether the old
  merchant quantity was ever cleared.

These are diagnostic recommendations, not authorization or implementation of an
Amazon listing-write workflow. No production state or application code was changed.
