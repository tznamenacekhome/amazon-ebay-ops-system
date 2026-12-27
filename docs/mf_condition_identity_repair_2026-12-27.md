# Purchase condition and MF identity repair â€” December 27, 2026

Status: implemented and deployed December 27; reviewed production recovery verified.
This repair is separate from the unapproved FBA age-normalization working tree.

## Source evidence

Buyer ingestion now reads ConditionID/ConditionDisplayName from the transaction,
then exact transaction-bound cached evidence, then purchase-specific Trading
GetItem(ItemID, TransactionID). Listing-wide pre-purchase sourcing observations
are contextual evidence only and cannot establish a transaction condition. Known existing
condition is preserved, including legacy receiver/operator corrections. Missing,
unknown, conflicting or variation-specific evidence stays unresolved. GetItem is
limited to 25 unique transaction identities per invocation; its existing shared
Trading transport uses background quota priority and pauses optional enrichment
when the provider/quota gate blocks it. No Browse fallback, new credentials,
Amazon order writes or title-based condition inference is introduced.

Raw evidence is kept in purchase_items.raw_import_json.mbop_purchase_condition
with ID, display, exact item/transaction identity, source and timestamp. Receiving
can explicitly confirm/correct observed condition when saving actual received
units, separately under mbop_receiving_condition. The unchanged choice preserves
the imported value. Partial/missing remainder rows retain their original source
condition; only physically received units get the explicit correction. Both
provenance records survive subsequent buyer sync. Existing export snapshots and
listing completion source-condition/cost conflict checks remain authoritative.

Official purchase snapshot semantics:
https://developer.ebay.com/Devzone/xml/docs/reference/ebay/GetItem.html
Live read-only checks originally resolved Astria 298485678151 from pre-purchase sourcing evidence (later
tightened: such listing-wide context alone is no longer used as purchase proof) and Injustice 801046938772 through purchase-specific GetItem, both ConditionID 1000 / New. No purchase row was updated by the probe.

## MF ledger

Applied migration 20261227190000_mbop_mf_condition_identity_recovery.sql adds
separate observed listing-condition evidence. It does NOT rewrite unknown eBay
purchase condition, frozen exports, purchase costs, quantities or receipt lineage.
Known-condition forward registration uses the exact frozen exported SKU when
available and a fresh complete post-listing same-account/ASIN/condition MF offer.
Unknown/ambiguous identities remain visible pending reconciliation. No SKU prefix
or Amazon live quantity is treated as physical inventory evidence.

The bounded preview/recovery RPC requires a reviewed exact plan (at most 500 lots),
locks account/lots and rejects changed evidence. Only complete configured US MF
New-offer identities can recover unknown historical source condition in this
initial reviewed scope. It registers original acquisition lots once, then calls
the existing immutable-event allocator: historical shipments consume stock before
current reservations. Existing shipment allocations are never removed. Exact
replay adds no lots or units. Three missing-offer lots remain pending.

Read-only production preview at December 27 returned 202 unknown lots / 255
acquisition units; 199 lots / 252 units satisfy exact observed listing identity.
These are NOT all on-hand units. Existing matching order baseline: 64 shipment
shortage units and one reservation shortage, across 100 order lines. Battlefield
order 111-2518534-7675440 / MF-1056263378 / B07D767FMV has one unreserved unit;
source lot a9f7844b-3776-496d-9847-d5c9b486dff3 costs $15.98. Astria lot
 a58f6085-91fc-4f99-a0f1-75cea6c1c5b1 retains SKU 1072567047 and $17;
Injustice 80860e2b-2021-4e01-a793-226d07cac605 retains MF-42-6MLB-ATKD and $12.98.
All three are preview-ready. Two B0019R4VF8 lots and one B001D8PFIK lot lack the
exact complete post-listing offer and must not be forced.

Local create-only preview: tmp/mf-condition-preview-baseline-20261227.json,
SHA256 31488aff1a3fc2e6cbd58f1f56db2f2abc621b13679d41f872e24bd58d85564d.
Supabase linked dry-run selected only this migration, subsequently applied through
the canonical linked migration workflow. The production recovery receipt below
supersedes the initial preview. No opening balances or duplicate purchases/lots
were created.

## Validation / release gates

- 13 pure condition-evidence tests passed (direct, cached, missing/variation,
  wrong identity, preserved override, bounded fallback and quota pause).
- Existing buyer purchase suite: 13 passed, including receiving correction replay.
- Isolated PG acceptance: ten passed, including 64 historical shipment units,
  one reservation, replay, stale/duplicate plans, wrong identity and denied roles.
- Listing API/export/form suites and Receiving helper/dismissal suites passed.
- Pending-visibility/replay cases and web production compilation, TypeScript and page generation passed. Local build includes the existing operator workspace; no claim of hosted behavior follows.

Verified linked project file: froeucjkcepuhgwisped. Read-only migration list
reconciled prior history and now confirms 20261227190000 applied on both sides.
No production data recovery before exact preview, isolated tests and action-specific
approval. Deploy scoped committed web and scheduler images through docs/aws workflow,
verify ECS build/image/health and authenticated Receiving/List on Amazon screens.
No real receiving/listing submission should be used as a test. No Amazon listing,
quantity, price, fulfillment or order write is part of this repair.

## Transaction snapshot parity (June 2027 buyer migration)

Official eBay revision guidance confirms that GetItem without TransactionID may
return a revised listing, whereas a buyer's own ItemID + TransactionID identifies
the purchase-time snapshot, available up to 90 days after creation:
https://developer.ebay.com/api-docs/user-guides/static/trading-user-guide/revise-fixed-price.html
Condition/provenance is keyed by transaction line. A listing-wide sourcing or
current Browse observation alone cannot prove a later purchase condition. A cache
must explicitly bind the same transaction; otherwise use bounded GetItem or leave
unknown. The future June 2027 buyer migration must preserve this evidence contract,
raw seller condition, receiving overrides and replay safety. This repair does not
implement that migration.

## Production recovery receipt, December 27

Migration 20261227190000 is verified installed. Exact RPC review found one already
registered exception, 198 ready lots / 251 original acquisition units / $5,291.64,
and three missing-offer lots. Reviewed normalized manifest SHA256:
867b9db2a71ea64d2aabdfa9a473bfdc9894dbe216c4a252148a2831721a6faf.
Supported action approval permitted recovery: registered 198; allocated 64 prior
shipment units; current reservations increased 0 to 1. Independent live reads across
100 affected order lines show shipment shortage 64 to 0 and reservation shortage
1 to 0. Battlefield order 111-2518534-7675440 now reserved 1, not shipped. Exact
replay returned registered 0 / replayed true. Original unknown purchase condition
was preserved; separate observed listing evidence was recorded. Three absent-offer
lots remain unresolved. Local receipts are under tmp/mf-condition-recovery-*.
The earlier candidate-only statements above describe the pre-release checkpoint.

## Release and entry-point verification

Code source 16aca8528f2633bf9b7ee17042cd701ccca37cdb was pushed and built from a
clean local release clone, excluding the unrelated FBA age working tree. Web271
completed rollout with desired/running 1, pending 0. Web image digest:
sha256:72f1a0a3bdbedc1d666807c60f516b1e0e197078f2476662e9b0654d664bb231.
Worker214 image digest:
sha256:53bf16ec11806b023e199d92e72616fd12d4dd805cffc323e98c0e35265edf35.
Only mbop-purchase-ingestion-hourly and mbop-purchase-ingestion-catchup moved
206 to 214; cadence, timezone, state, environment, secret references and task role
were independently verified unchanged. No manual sync/job was launched. The
released image's condition helper passed an isolated no-network smoke test.

Authenticated Chrome verification at Tim's actual MBOP URL showed build 16aca85,
the Receiving observed-condition selector defaulting to Keep imported: unknown,
and intact List on Amazon / completed MF batch history (Dec26: 32 units/$704.21).
Receiving detail was closed without saving. MF Orders visibly showed Battlefield
reserved 1, demand 1, shortage 0. No real receiving, export or Mark Listed mutation
was performed as a test. One transient page reload failed during rollout and
succeeded on the page's Reload control; no persistent failure was observed.

Independent lot-balance verification: the 198 recovered lots retain 251 original
units/$5,291.64, 64 shipped, 187 on hand, 1 order-reserved, 186 available. Astria
and Injustice each show one available at $17 and $12.98; Battlefield shows one
on hand, one reserved, zero available at $15.98. All original merchant purchase
conditions remain unknown with separate New listing-condition provenance.

Remaining verification limits: the next naturally scheduled buyer-ingestion run
has not yet been observed on worker214; no job was forced. Three absent-offer lots
remain pending, and no guessed purchase-time condition was backfilled. Future
buyer migration parity is documented above, not implemented here.

## Inactive residual listings: corrected diagnosis and discrete plan

Follow-up retained reads confirm the three residual lots were not absent offers.
Seller A3ILKLL5K4GVWX / US ATVPDKIKX0DER completed MF sync fad30110-98a1-483a-9a82-f95fcf35df99
at 2026-12-27 19:52:08Z; 1429 listings read, 220 MF observations. Both exact SKUs
were observed 19:50:57Z as New, inactive, status DISCOVERABLE: Family Game Night
B0019R4VF8 / MF-6071593915356000231696590757 quantity2; Sonic B001D8PFIK /
MF-1044639018 quantity1. Retained ALL_DATA 04:33:25Z and INACTIVE_DATA 04:34:03Z
reports independently match exact SKU/ASIN, condition11 (New), DEFAULT MF channel
and quantities2/1. No new Amazon call/report was needed. Tim reports pricing-error
deactivation; stored observations prove inactivity, not the specific error reason.

The reconciliation SQL incorrectly filtered inactive observations. Additive migration
20261227210000 accepts an exact frozen exported SKU with positive observed MF
quantity even when inactive. Missing/ambiguous identity, inactive zero/unknown
quantity and condition conflicts remain pending. It does not change buyability or
Amazon quantities, create purchases/opening balances, or guess physical condition.
The existing full Listings Items discovery and all/inactive reports are canonical
available sources; no new inventory source/access is required for this correction.

Discrete pre-write plan: existing manual-confirmed lots
7f093e69-d026-4142-bafd-8d99726db0bd ($33.67 Family),
a4fb0e1d-fd72-49c1-9276-5e848a878a51 ($35.44 Family),
8db446e0-59b3-43ae-8876-2774bab990e5 ($31.99 Sonic), one original unit each,
$101.10 total. Exact source ledger query returned no matching registered lots;
order view returned no matching lines, so expected new shipment/reservation
allocation is zero and three on-hand/available units. Purchase condition remains
unknown, separate observed listing condition New; inactive status retained.

### Applied inactive recovery receipt

Code c705d00 pushed. All 15 isolated PostgreSQL acceptance cases passed (24 inherited
cases intentionally skipped). Canonical linked dry-run selected only migration
20261227210000; it applied successfully. Supabase CLI emitted a post-apply pg-delta
catalog-cache certificate-file warning; no retry/bypass was attempted. Installed RPC
read independently confirmed the new inactive fields and all three ready entries.
Reviewed plan SHA256 9d0bf65ebccede9332ac51d7de25c8739384fbdc154ab43835a50220188725fc.
Action-specific approval permitted the exact three-lot recovery: registered3,
shipment units added0, reservations1 before/1 after. Exact replay registered0,
replayedtrue. Independent balances show each original lot quantity1, onhand1,
available1, shipped0, reserved0, at its original $33.67/$35.44/$31.99 cost.
Source purchase conditions remain unknown; listing evidence separately records
New, inactive, quantities2/1 and exact observed account/time. Offers remain
inactive/DISCOVERABLE with Amazon quantities2/1; no Amazon call or mutation occurred.
Local create-only plan/receipt: tmp/mf-inactive-*-20261227.json.
This is a database-function release; no web/worker rebuild or schedule change was
needed. Existing worker214 calls the corrected canonical registration function.

Actual authenticated MF Inventory entry point was checked after recovery. It loads
successfully and reports the 11:52AM complete sync. Its existing All filter explicitly
excludes inactive listings, and exact Sonic SKU search therefore returns0. Ledger
recovery is independently verified, but these rows are not exposed by that current
buyability-oriented screen. An inactive inventory UI option is separate remaining
presentation work; this repair does not mark the listings active to make them show.

## Owned inactive stock display correction

Migration 20261227223000 broadens only the MF listing display view: current
inactive/DISCOVERABLE rows with positive MBOP on-hand stock are included. Stale
observations and inactive deleted/unidentified statuses remain excluded; physical
ledger stock is unchanged. All includes these owned inactive rows; the explicit
Inactive owned stock filter provides direct access. Each row states Inactive —
not buyable on Amazon, and the available column is labeled Physical available.
Default In stock and Out of stock retain their existing semantics. No listing,
quantity, price, order, opening-balance or inventory allocation write is added.

Downstream inventory consumers inspected: web _amazonItemContext (Receiving and
sourcing) and integrations/build_sourcing_seed_asins explicitly require
listing_state=in_stock. Their eligibility and active quantity totals stay scoped;
the broader display view does not make inactive listings active. Stock lineage
continues to show original per-lot costs. Isolated PG regression verifies inactive
owned visibility, in_stock exclusion, preserved cost/stock, and deleted/stale
exclusion. Frontend filter, sourcing and Receiving regressions and production
build are required before release; authenticated exact-SKU checks follow rollout.

### Display release verification

Source 06864963bd842b5d41eaca30e41805a8d3033ae5 committed/pushed and deployed from
a clean clone as web272, image
sha256:e5ee994b1aeecb811e1a090c4980d510f36fd17f5f7a66d8f4cec02bbab7a3be.
The display migration is verified recorded locally/remotely. Sixteen isolated PG
acceptance cases passed (24 inherited skipped); filter, sourcing and Receiving
context regressions passed, plus local and clean Docker production builds.
A Windows encoding error in the initial build was fixed before release.
Sourcing210, receipt206, ZFI195 pins preserved; no scheduler image/schedule change.

Authenticated Chrome at /mf-inventory showed build0686496 and both exact SKUs in
Inactive owned stock: Family Game Night 2 Amazon-observed/2 onhand/2 physically
available; Sonic 1/1/1, both New and explicitly Inactive - not buyable on Amazon,
zero reservations. Family lineage showed original per-unit costs35.44 and33.67
and original purchase/batch IDs. All + exact Sonic SKU also returned its inactive
row. The page was left with Inactive owned stock selected and search cleared.
No Refresh from Amazon or mutation control was used. Production view reads also
confirmed both rows and an in_stock query returned neither. Existing stock and
Amazon status/quantity remain unchanged. The earlier UI limitation is resolved.
