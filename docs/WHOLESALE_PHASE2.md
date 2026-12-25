# Wholesale Purchasing Phase 2: Amazon Matching and Enrichment

Status: deployed to production on October 3, 2026. The first bounded 10-product run completed after a bulk-upsert invariant was repaired and regression tested.

## Pipeline

Each active supplier product is searched through the existing Amazon Catalog Items client in two independent branches:

1. The exact Phase 1 normalized UPC/EAN is searched when Amazon can accept its type and length. No digit is added, repaired, or removed.
2. The supplier title is decomposed by the shared marketplace title-cleaning path. The worker removes only a recognized leading supplier platform code and platform-only parentheticals, preserves commercial identity terms, and tries at most three deduplicated variants in order: cleaned title plus platform, compact core plus platform, and core-only fallback. The compact form removes only known catalog/search-line labels such as PlayStation Hits or an LRG/LCIF catalog number.

An empty or failed identifier branch does not suppress title discovery, and identifier success does not suppress it either. Title variants stop after the first result set containing a candidate that survives conservative identity checks. Results are merged by ASIN while retaining `identifier`, `title_platform`, and title-only discovery sources. Search keys contain the query type, normalized query text, marketplace, and the title-strategy version; this lets a corrected strategy bypass a still-fresh legacy empty result without invalidating identifier caches. Supplier price is deliberately absent.

Catalog identity is read from or written to the shared `amazon_catalog_item_identity_snapshots` cache. Compatibility then compares title, platform, physical/digital form, named edition/catalog line, bundle, region/language evidence, accessory/game type, and title/installment numbers. Installment extraction reuses the sourcing video-game identity parser, including Roman numeral handling; a title result cannot satisfy a supplier title that requires a missing or different sequel number. Foreign-script candidate titles require region review, and named lines such as PlayStation Hits or Specialist Edition cannot silently match an unmarked supplier product. A clear conflict is `incompatible`; incomplete or ambiguous evidence is `uncertain`; only sufficiently consistent evidence is `compatible`. The stored reason codes and details are intended for the Phase 3 review UI.

The October 3 recall investigation found that the latest 1,050-row Royal import contained only 25 match-state rows: 18 matched, 3 identity review, 4 restricted, and 1,025 products that had never entered enrichment. The low Full Import match count was therefore primarily missing bounded processing, with noisy literal searches such as `P4 Atomic Heart PS 4` as a secondary defect. A live 12-product Catalog diagnostic covered PS4, PS5, Switch, Switch 2, and Xbox. Cleaned first-page queries returned compatible results where the sample exposed one; although some 20-row responses advertised a next page, no sampled compatible result required pagination. The worker remains first-page bounded to protect Catalog quota.

The diagnostic is repeatable without provider calls by default. Add `--live` only for a deliberately bounded Catalog sample:

```powershell
.\.venv\Scripts\python.exe tools\diagnose_wholesale_matching_recall.py --limit 12 --live
```

Migration `20261003223500_mbop_wholesale_title_search_variants.sql` extends the existing search-evidence constraint with the title-only branch. It changes no product, candidate, decision, opportunity, or order data.

## Ranking and eligibility

Only compatible candidates enter selection. Existing `amazon_sales_order_items` data provides the prior-account-sale preference. The shared Keepa snapshot cache provides `sales_rank_drops90`; it is stored with the snapshot timestamp, and missing velocity remains unknown. Known velocity ranks ahead of unknown velocity.

Listings Restrictions is checked for `new_new`. Evidence is keyed by seller, marketplace, ASIN, and condition. Eligible and restricted results are cached for seven days; unknown and error results are retried after six hours. When Catalog returns a compatible exact supplier-identifier match, automatic selection is limited to exact-identifier candidates so an eligible title-only result cannot replace a restricted or pending exact product identity. Without an exact-identifier candidate, a restricted candidate is skipped. Unknown, stale, or error evidence in the applicable selection pool leaves the product in `eligibility_pending`. `restricted_no_eligible` is used when every candidate in that pool has fresh restricted evidence.

The automatic selection order is:

1. compatible exact supplier-identifier candidates, when any exist;
2. fresh, eligible candidates previously sold by this Amazon account;
3. highest Keepa `sales_rank_drops90` within that group;
4. if none were previously sold, highest known Keepa velocity among all fresh eligible candidates;
5. deterministic ASIN tie-break.

## Manual selection and identity changes

`wholesale_set_manual_candidate` accepts only a compatible candidate with fresh eligible evidence. A manual choice remains selected across imports and ranking changes. It is invalidated when the candidate disappears from discovery, becomes incompatible, loses fresh eligibility, or the operator clears it. Clearing requests a rematch.

Matching uses the latest observation's raw title/system/identifier while ignoring price and availability. A changed platform, edition, bundle, accessory type, digital marker, region, or normalized title changes the identity signature. If a previously matched supplier product has a different signature, the prior selection is cleared and the state becomes `identity_review`; the Phase 1 product identity is not rewritten.

## Cache and resumability

- successful Catalog searches: 30 days
- empty Catalog searches: 7 days
- failed Catalog searches: 1 hour
- exact-ASIN catalog snapshots: 30 days
- eligibility eligible/restricted evidence: 7 days
- eligibility unknown/error evidence: 6 hours

`wholesale_enrichment_runs` and `wholesale_enrichment_work_items` persist bounded work. The worker accepts explicit product IDs or resumes up to `--limit` pending/retry items from a run. Each item finishes or returns to retry independently. Amazon client retry/backoff remains authoritative. Keepa calls are not made from page loads; Phase 2 reuses the existing shared cache, leaving absent values unknown for the existing token-aware Keepa sync to fill in batches.

Example local worker command after both migrations are applied:

```powershell
.\.venv\Scripts\python.exe integrations\wholesale_enrichment.py --product-id <UUID> --limit 1
```

## Backend access

`GET /api/wholesale/products/{productId}/matching?marketplaceId=...` returns the supplier product, match state, and all candidates. Authenticated mutation actions on the same route are `select_candidate`, `clear_candidate`, and `request_rematch`. The API uses the server service-role client; frontend code never accesses Supabase directly.

Phase 3 can consume the selected ASIN and full candidate evidence. Phase 2 does not calculate profitability, ROI, fees, opportunity decisions, inventory exposure, risk signals, order quantities, or supplier orders.


### Dec. 25 Royal eligibility backlog recovery

Production diagnosis: 157 of the first 200 current Dec. 24 evaluations were
blocked on stale seller eligibility (October/November evidence), although the
ordinary matching worker reported reused identities. An unchanged matching
identity may reuse prior compatible candidates, but not
expired seller eligibility. Royal's scheduled reuse path refreshes only the
existing selected compatible ASIN using Listings Restrictions for seller,
marketplace and New condition, preserving the selection rather than silently
substituting another ASIN. Fresh evidence is reused. Unknown/error results remain
blocked and use the existing six-hour TTL; restricted evidence remains blocked.
Sequential restriction calls honor the existing SP-API retry/backoff and at most
four calls/second in the worker. The scheduled normal matching budget remains
50 products per run. If the existing queue leaves spare capacity, enqueue only
expired selected compatible products that appear in the latest completed Royal
catalog and lack active work; never revisit older absent products. Existing
evaluation and platform restrictions remain authoritative. This avoids
reimporting the Dec. 24 catalog or forcing extra work outside the normal schedule.

The selected-eligibility correction passed the focused 22 enrichment, 10
opportunity-state, 39 matching and 17 Royal email tests. The production image
was built as a three-file overlay on the validated flexible parser revision
212; only the Royal schedule now targets 213, with its same 15-minute schedule,
existing roles, secrets, command and network. No additional manual run was
launched, no older catalogs were imported and no quota limits were increased.
