# Purchase condition and MF identity repair — December 27, 2026

Status: candidate implementation; production recovery has NOT been applied.
This repair is separate from the unapproved FBA age-normalization working tree.

## Source evidence

Buyer ingestion now reads ConditionID/ConditionDisplayName from the transaction,
then exact non-variation sourcing evidence captured before Transaction.CreatedDate,
then purchase-specific Trading GetItem(ItemID, TransactionID). Known existing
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
Live read-only checks verified Astria 298485678151 from exact pre-purchase sourcing evidence and Injustice 801046938772 through purchase-specific GetItem, both ConditionID 1000 / New. No purchase row was updated by the probe.

## MF ledger

Candidate migration 20261227190000_mbop_mf_condition_identity_recovery.sql adds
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
Supabase linked dry-run selected only the candidate migration; no SQL has been applied yet.
No production ledger mutation has occurred. Regenerate/review the RPC plan after
migration application; verify actual shortage/on-hand/reservation changes before
claiming recovery. Never create opening balances or duplicate purchases/lots.

## Validation / release gates

- 11 pure condition-evidence tests passed (direct, cached, missing/variation,
  wrong identity, preserved override, bounded fallback and quota pause).
- Existing buyer purchase suite: 12 passed.
- Isolated PG acceptance: ten passed, including 64 historical shipment units,
  one reservation, replay, stale/duplicate plans, wrong identity and denied roles.
- Listing API/export/form suites and Receiving helper/dismissal suites passed.
- Pending-visibility/replay cases and web production compilation, TypeScript and page generation passed. Local build includes the existing operator workspace; no claim of hosted behavior follows.

Verified linked project file: froeucjkcepuhgwisped. Read-only migration list
reconciled prior history and shows only this candidate pending. Before applying,
commit the exact migration, repeat migration list and db push --linked --dry-run;
apply only the reviewed file with the documented canonical MBOP workflow.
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
