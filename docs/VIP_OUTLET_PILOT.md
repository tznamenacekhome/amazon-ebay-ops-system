## Normalized missing-ASIN rerun — December 13, 2026

Reprocessed all 173 missing-ASIN candidates. Confirmed 152 matching ASIN identities; 21 remain unresolved after normalized MBOP searches, normal Amazon storefront discovery and catalog validation. Moved confirmed identities to ASIN Matches Found, populated ASIN links in Amazon Research/Listings and Live New Offers, and left only unresolved records with normalized search links in ASIN Needed. Fifty of 53 unmatched reachable New offers now have matches: 107 of 110 have ASINs; three remain unresolved. Review Shortlist selections and its four provisional financial candidates were preserved; the corrected WWE ASIN still needs economics research.

Seller eligibility for the 152 new matches: 125 eligible, 15 restricted, 12 unknown. Matching is separate from purchase qualification. No new profit evaluation, Keepa tokens, database writes, purchases, deployment or UI/schema changes. Old Amazon/fee/profit evidence is not attributed to new ASINs. Rerun used shared wholesale matching with pilot-specific title cleanup and stricter explicit game-name/platform/New-catalog guards. Clear textual aliases and publisher attribution were normalized; raw supplier titles, candidate rejection reasons, catalog and eligibility evidence remain available. Genuine edition/format conflicts remain unresolved. Manual ASIN fields were reread before writes; existing review selections were retained.

Current evidence: exports/vip-outlet/research-2026-12-12/normalized-rerun/final-report.json, audited-results.json, matching-rerun-raw.json and unresolved.csv. Local complete discovery checkpoint remains in the project export directory. Native readback reconciled 152 moved + 21 unresolved = 173, 434 selected ASINs across 455 research candidates, 107 New-offer ASINs, and all new title/ASIN hyperlinks. Earlier counts below are historical.

## WWE match correction — December 12, 2026

User confirmed WWE 2K23 PS5 ASIN B0BSVF9TDS, superseding B0BSFXSS1H. Old-ASIN Amazon price, fee, sales, eligibility and profit evidence must not be reused for the corrected match. Current outputs clear those economics and mark fresh research pending. There are four financial candidates plus WWE awaiting research; all 110 live New offers remain recorded. Durable product-keyed override: exports/vip-outlet/research-2026-12-12/asin-overrides.json. Prior evidence retained under superseded_match_evidence in full-availability.json for audit only. The five-candidate references below describe the superseded pre-correction result.

# Full supplier availability audit — December 12, 2026

All 455 research candidates now have product-page checks: **110 selected-New offers with Add to Cart enabled, 341 saved product URLs redirecting home, four selected-New variants with NOTIFY ME only**. No candidates remain unchecked. This supersedes the 43-item availability correction below. The three original explicit code-in-box exclusions remain excluded.

The remaining 412 checks found 106 additional reachable New offers, 302 redirects and four Notify Me-only variants. Normal browser navigation only: fresh exact-New Games collection filter retained 458 products across ten pages, but collection membership/card prices did not establish active exact-New product-page offers. The 412 unique pending variant URLs came from those rendered filtered pages. No unfiltered catalog API replay, block bypass, photo inspection, cart modification or purchase action was used. Slow completed navigation was read directly; unclear condition controls were rechecked. Notify Me-only variants: FC 24 PS4, FC 25 PS4, Black Ops 6 PS4/PS5 and Gears 5 Xbox One. A homepage redirect still does not prove the reason or definitively establish out of stock.

Reconciliation with prior MBOP research: 57 of 110 reachable New offers have an accepted ASIN, 53 do not. Five meet existing captured numeric price/profit/ROI and platform rules after recalculating with verified New supplier prices: FC 24 PS5, Wreckfest PS4, Saints Row PS5, Modern Warfare PS4, and WWE 2K23 PS5. The last is an additional numerical candidate uncovered by the full audit. These are not approved purchases. Supplier physical contents, UPC/region, shipping/tax and final checkout availability remain unverified. Prior Amazon/Keepa prices and AFN fee evidence were reused; no additional Keepa tokens or database writes.

Google Sheet updated and read back: **Live New Offers** contains all 110 reachable New offers with titles/ASIN hyperlinks, verified supplier prices and known/unknown economics. Review Shortlist shows five current numerical candidates; the original 43 audit rows remain, plus the additional candidate. Listings X:Z and Amazon Research AH:AN contain current supplier status, price and check time; historical collection stock and original pricing remain labeled historical. Summary reports full-scope counts. All purchase decisions remain HOLD.

Current artifacts: `exports/vip-outlet/research-2026-12-12/full-availability.json`, `full-availability.csv` (455 rows), `live-new-offers.csv` (110 rows), `live-shortlist.csv` (five rows), `availability-report.json`, and `availability-checkpoints/` (variant-keyed browser observation summaries). The earlier `research.csv`, `review-shortlist.csv` and catalog-stock flags are historical, not the current opportunity list. Source ID/variant uniqueness, complete 455-row coverage, current counts and native Sheet values/hyperlinks were verified. No MBOP UI/schema/deployment/scheduler change or automated purchase.

---
# Supplier stock correction — December 12, 2026

The 43-row numerical shortlist was NOT evidence of 43 currently purchasable supplier offers. Direct browser checks of all 43 saved variant URLs completed at 2026-12-13T07:00:48.357Z: 39 redirected to the homepage; four displayed selected New and enabled Add to Cart. A homepage redirect does not establish the reason or prove out of stock. The Dark Pictures Anthology also did not appear in a focused storefront search. No blocks were bypassed and no purchases/cart actions were performed.

Reachable New listings: FC 24 PS5 $33 (captured $22), Wreckfest PS4 $18 (captured $15), Saints Row PS5 $22, Call of Duty Modern Warfare PS4 $17. Recomputed estimates use these displayed New prices, existing Amazon/Keepa price and fee evidence, and canonical MBOP economics. All remain HOLD; physical contents, UPC, region, supplier shipping/tax and final checkout availability are unverified. Four still meet current numerical thresholds, which is not purchase qualification.

The sheet now labels capture-only stock, adds live verification status/price/timestamp, blanks actionable supplier/profit fields for redirected shortlist rows, and filters Review Shortlist to the four reachable New listings. The 39 redirected rows remain for audit. Amazon Research original estimates are historical; live/revised fields are AH:AN. The other 412 research candidates have not had product-page stock verified.

Use `stock-recheck.json`, `live-shortlist.csv` and the updated Google Sheet for current supplier checks. Earlier `review-shortlist.csv`, `research.csv`, collection in-stock flags and the 43 original numerical passes are historical evidence, not a current opportunity list. Collection-card enumeration alone is insufficient supplier qualification. A future usable sourcing pilot must validate the exact New product-page offer, price and availability before promotion.

---
# VIP Outlet Amazon research — December 12, 2026

Read-only research completed for all 455 storefront candidates; the three original digital-code exclusions remain excluded. This section supersedes the earlier Phase 2 deferral below. Physical-product and purchase qualification remain incomplete.

- Selected title/platform ASINs: 282 rows, 278 unique ASINs. Matching statuses: `{"identity_review": 120, "identity_review_missing_platform": 14, "matched": 282, "no_candidates": 16, "restricted_no_eligible": 23}`. Missing supplier platforms remain identity review, even if the underlying wholesale matcher returned a candidate.
- Research outcomes: `{"complete_estimate": 36, "incomplete_evidence": 10, "not_evaluated_no_approved_match": 173, "partial_estimate": 236}`. Current numeric threshold passes: 43; 90-day passes: 11; review shortlist: 43. Every row is HOLD, not a buy approval.
- Reuses `WholesaleEnrichmentService`, shared title cleaning, compatibility/ranking, seller/marketplace New eligibility, Keepa current-price fallback, exact-price AFN fee estimates, versioned wholesale economics, sourcing settings and shared platform policy. Wholesale 25% ROI qualification is reported separately from sourcing thresholds ($20.99 price, $5 profit, 40% ROI). No quantities or purchase capacity are recommended.
- The local repository adapter redirects enrichment state/cache writes into checkpoint files. A read-only database facade rejects insert, upsert, update, delete and RPC methods. Bounded keyed cache/history reads only; no DB mutations, UI/schema/deployment/scheduler changes or automated purchases.
- Keepa budget: 150 tokens maximum, 150-token balance reserve; charged 140 tokens (140 measured). Reused snapshots within three days and exact-price fee evidence within seven days. Missing data is unknown. A bounded offers=20 check covered 8 preliminary high-margin ASINs; affected estimates were recomputed with refreshed prices and fees.
- Supplier prices/stock remain the December 10 capture. UPC absent, physical contents and region unverified, stock quantity unknown, supplier shipping/tax unknown. Profit uses merchandise cost plus canonical Amazon fees and inbound/return/storage allowances; this is not fully landed profitability. Low New/FBA/MF fallback quotes and rank-drop sales estimates can reflect thin markets. Operator purchase checks remain required; no photograph inspection was performed.
- Discovery queries over Amazon's 20-keyword limit use a bounded first-term query retaining the platform, with the original query retained in local search context. Full source identity still governs compatibility. A transient Windows checkpoint lock was recovered from the intact temporary file at item 419; atomic saves now retry that condition. Ten pilot regression tests plus 73 existing matching/enrichment/economics tests passed (83 total). Selected candidates all have compatible and eligible evidence, no source-platform conflicts; CSV/JSON cover exactly 455 unique source IDs. No unresolved matching/provider errors.
- Evidence and CSV/JSON outputs: `exports/vip-outlet/research-2026-12-12/`. `state.json` and `economics-state.json` preserve raw normalized catalog/eligibility/Keepa/fee evidence and resumable local caches; avoid committing bulky raw payloads. The existing Google Sheet was updated in place: Listings columns V/W, Amazon Research, Review Shortlist and Summary.
- Sheet: https://docs.google.com/spreadsheets/d/1X5QJ4uF2BMdEXDa-RyBj6IpQpbOlM_ZKpa31Tle4Qvg/edit

Reproducible independent phases (use the same input/output for each):

```powershell
$vipInput = 'exports/vip-outlet/storefront-2026-12-10/normalized.json'
$vipOutput = 'exports/vip-outlet/research-2026-12-12'
.\.venv\Scripts\python.exe integrations/vip_outlet_research.py --input $vipInput --output $vipOutput
.\.venv\Scripts\python.exe integrations/vip_outlet_research_economics.py --input $vipInput --output $vipOutput
.\.venv\Scripts\python.exe integrations/vip_outlet_research_offers.py --output $vipOutput
.\.venv\Scripts\python.exe integrations/vip_outlet_research_economics.py --input $vipInput --output $vipOutput
.\.venv\Scripts\python.exe integrations/vip_outlet_research_export.py --input $vipInput --output $vipOutput
```

Matching supports `--limit` and `--retry-errors`. Economics runs once over saved matches by default; optional `--watch` follows an active matching checkpoint. Exports are offline; native Sheet publishing uses the connected Sheets tool and preserves the original source columns. Existing unrelated MF COGS changes were untouched. No commit or deployment was made.

---
# VIP Outlet storefront collection — December 10, 2026

Current status: full enumeration of the storefront's exact New-filtered Games collection succeeded. This supersedes the earlier enumeration blocker below. Physical-product qualification and profitability research remain incomplete.

- Browser UI: select exact New in Games, then Show 48. Observed public filter is `gf_118045=New`; Next links preserve it. No unfiltered catalog feed, internal API replay, block bypass, photo analysis or automated purchases.
- Fresh working tab was required: a stale tab showed empty placeholders and filter-widget JavaScript errors. The earlier capture was lost during a local save-tool timeout; all ten pages were recaptured and written to disk. Earlier claims that in-memory rows were preserved did not mean a durable file existed.
- Saved run: `exports/vip-outlet/storefront-2026-12-10/` contains raw DOM-derived JSON, storefront brand-prefix reference, normalized JSON/CSV, and report JSON.
- Counts: 458 expected; 10 pages (9 x 48 + 26); 458 unique product IDs and 458 unique variant IDs; all exact New and in stock in captured variant controls; no pagination/deduplication errors. All 458 selected-variant card prices parsed. Quantity remains unknown.
- Three explicit code-in-box listings excluded: Nickelodeon Karts Collection, Nickelodeon All Star Brawl 2, Family Feud. Remaining 455 are research candidates pending physical format and contents verification, not approved buys. Fortnite/Just Dance and ambiguous platforms receive review flags.
- Publisher prefix parsed for 450 rows; platform unresolved for 14. UPCs remain unknown because this working card DOM does not expose barcode. Do not derive UPC from supplier SKU. Preserve raw titles, edition/platform/region wording and all review flags.
- Validation: page sequence and terminal-page checks, source total agreement, selected variant/URL price agreement, exact condition availability, unique product/variant IDs, and independent CSV row/price/stock checks passed. Exporter exits 0 for collection enumeration only; `physical_game_qualification_complete` is false.
- Offline exporter uses existing MBOP system/identity parsers: `.\.venv\Scripts\python.exe integrations/vip_outlet_storefront.py exports/vip-outlet/storefront-2026-12-10`.
- No UI/schema/deployment/scheduler/database changes. No Keepa tokens, ASIN research, fees or profitability calculations. Existing unrelated working changes preserved.

---
# VIP Outlet pilot — Phase 1 partial implementation

As of December 8, 2026 (Pacific), bounded live discovery succeeded through
Shopify's official UCP client. Five exact New, in-stock variants were batch
verified and exported. **Full catalog extraction is incomplete.** Exact
server-side New/category filtering remains unverified at the storefront; the
global catalog's structured filtered probes returned zero results. No matched
ASINs or profitable buys have been established.

## Live discovery follow-up

The earlier blanket access blocker was too broad: the supported UCP endpoint
accepts the official client's Shopify-managed capability profile. That is not
proof of Web Bot Auth signing or permission for a broad HTML crawl. No signed
HTML collector was established, and no collection-filter crawl was performed.

Used `npm exec --yes --package=@shopify/ucp-cli@0.9.1 -- ucp ...` temporarily;
no MBOP dependency/lockfile change or global install. Client doctor passed its
readiness checks with one managed-profile document-drift warning. Discovery
and tool schemas were checked before product probes. Both applicable public
terms and the UCP profile were read; the profile explicitly advertises the
myshopify.com endpoint used by the client (not a fallback after a block).

| Approach | Product requests | Result |
| --- | ---: | --- |
| Storefront: detailed natural-language New physical-game query, available=true, limit=3 | 1 | Three products, all with New variants in stock; includes other condition variants in payload. Not proof of exact filtering. |
| Storefront: shorter New physical-game query, available=true, limit=5 | 1 | Four game candidates plus a used Switch console with New unavailable; rejected for broad pagination. |
| Global catalog: condition=[new], available=true, category=so-3, VIP shop GID; then documented merchant-domain scope | 2 | Both empty, no messages. Not proof the store has zero New games or complete global coverage. |
| Storefront lookup: five exact New variant IDs, available=true | 1 | All five returned as exact New, in stock, USD prices. No UPC/barcode fields supplied. |

Five product-data operations total; discovery/doctor/schema requests additional.
No observed 403, 429, challenge or access-denied response. Calls were sequential,
without proxy rotation, browser impersonation or rapid retries. One Windows
JSON quoting error failed locally before dispatch; individual CLI arguments
corrected it. No catalog pages were followed after the tests demonstrated that
the hard New/game constraints could not be verified.

Raw evidence and plans are in `exports/vip-outlet/discovery-2026-12-08/`.
The final export is `exports/vip-outlet/sample-2026-12-08-v2/normalized.csv`; its
`report.json` correctly reports incomplete and exit status 2. Source capture
is the adapter envelope; the original UCP response is retained separately as
`discovery-2026-12-08/new-variant-verification.json`.

| Supplier title | Exact New price (USD) |
| --- | ---: |
| Rockstar Games Grand Theft Auto V (PS5) | 16.00 |
| PlayStation Horizon Forbidden West: Launch Edition (PlayStation 4) | 26.00 |
| 2K WWE 2K25 PlayStation 5 Video Game - Epic Gameplay, Intergender Wrestling, Online Multiplayer | 17.00 |
| Nintendo Marvel vs. Capcom Fighting Collection: Arcade Classics (Nintendo Switch) | 20.00 |
| Ubisoft Just Dance 2023 Edition (Ps5) | 19.00 |

These are observations, not purchase recommendations. One row is in review
(Horizon explicitly says Software Format: Physical); four are excluded from
the verified physical-game set until format is established. Shipping-required,
packaging dimensions, or the word physical in a song/comic description are not
proof of a physical game. All five UPCs remain unknown; none was inferred from
the supplier SKU. Region/edition unknowns remain review reasons. Normalized
publisher uses supplier-attributed Manufacturer metadata when supplied, otherwise
bounded known title prefixes, not an independently verified rights-holder claim.
The exact-variant response omits Manufacturer tags on these observations.
No fees, shipping, tax, sell price or profitability
has been inferred.

`integrations/vip_outlet_ucp.py` is a pure adapter for exact-variant lookup
responses. It rejects missing/unrequested/duplicate IDs, merchant mismatches,
upstream failures and messages; checks structured condition against the variant
title; converts minor USD units; and always labels ranked samples incomplete.
`vip_outlet_pilot.py` now preserves upstream sample errors and unverified
server-filter status. Focused tests: **24 passed** across both pilot modules.
The v2 export adds tested Rockstar Games/PlayStation/2K title prefixes and
preserves Launch Edition and year-named Edition labels. The original export
is retained as an earlier parser run.

Remaining collection gate: verify a supported exact condition/category route
with meaningful VIP inventory coverage, or obtain a supplier-authorized targeted
feed. Do not expand a demonstrably imprecise natural-language search into a
full-catalog download. Phase 2 stays deferred.

## Verified discovery and access constraints

Public discovery used four successful direct HTTP reads: robots.txt, agents.md,
policies/terms-of-service, and the Games collection. Two earlier requests failed DNS before
escalated network access. Web search also inspected cached collection pages.
No product detail pages, photographs or catalog feeds were downloaded.

- https://vipoutlet.com/robots.txt permits public HTML but disallows collection
  URLs matching `/collections/*filter*&*filter*` and sort/tag crawl traps.
- https://vipoutlet.com/agents.md requires Web Bot Auth for server-to-server
  agent requests and recommends supported UCP discovery. The initial policy
  discovery requests identified themselves as `MBOP-VIP-Pilot/1.0`; they did
  not implement Web Bot Auth. Do not continue catalog requests with User-Agent
  identification alone.
- `/collections/category-electronics-video-games-games` includes Globo filter
  integration and collection ID 442879050008. Cached public Games and Video
  Games views both contain accessories/consoles. Category membership alone
  cannot establish physical-game identity. No New-only server-side filter
  parameter or pagination contract has yet been verified.
- `/policies/terms-of-service` was retrieved, but the storefront also links
  `/pages/terms-conditions`. Full applicable terms review is still pending.

Next: establish compliant agent authentication; inspect the supported UCP
profile/tool schemas and applicable terms, verify server-side New + video-game
filtering and stock targeting. If unsupported, obtain an authorized targeted
supplier feed. Never bypass robots through parameter encodings, alternate
hosts, private APIs, proxy rotation or unfiltered catalog download. Stop on
403/challenges; defer on 429 and respect Retry-After. A future collector must
cache/resume pages, use a conservative rate and retain raw permitted responses.

## Implemented offline contract

`integrations/vip_outlet_pilot.py` accepts a JSON capture envelope, validates
variant facts and exports a fresh run directory containing byte-identical
`raw.json`, `normalized.json`, Google Sheets-friendly `normalized.csv` and
`report.json` (SHA-256, counts, errors, completeness). It has no network,
database, provider-token, marketplace-write or purchase paths. It refuses to
overwrite an existing output directory and escapes spreadsheet formulas.

Envelope shape (synthetic example, not actual supplier data):

```json
{
  "provenance": {
    "observed_at": "2026-12-09T00:00:00Z",
    "filter_evidence": "path to inspected supported filter evidence",
    "auth_evidence": "non-secret authentication verification reference",
    "robots_evidence": "path to policy snapshot",
    "terms_evidence": "path to reviewed applicable terms",
    "filters": {"condition": "New", "category": "Video Games", "in_stock": true}
  },
  "expected_product_count": 1,
  "pages": [{
    "cursor": null, "next_cursor": null,
    "products": [{
      "id": "supplier-product-id",
      "title": "Electronic Arts FIFA 22 Standard Edition (PS5)",
      "product_type": "Video Game", "format": "Physical",
      "edition": "Standard", "region": "US",
      "variants": [{
        "id": "supplier-variant-id", "condition": "New", "available": true,
        "upc": "045496906023", "price": "12.00", "currency": "USD",
        "url": "https://vipoutlet.com/products/example?variant=example"
      }]
    }]
  }]
}
```

An eventual source adapter must produce this envelope from supported raw
supplier responses; the envelope is not claimed to be a VIP/UCP native schema.
Evidence reference presence validates structure only, not authenticity. Do not
put credentials or authenticated headers in capture artifacts. Supplier UPC
must be preserved as a string, not repaired or inferred from SKU. Quantity is
optional: `available: true` means in stock, not a known number of units.

Raw titles remain intact; publisher removal uses structured publisher or a
bounded known-prefix list. Shared MBOP system and game identity parsers are
reused. Edition/platform wording remains in the supplier game title; explicit
edition/region are retained and unknowns require review. Conflicting platform
or duplicate variant evidence never becomes an automatic match. Exclusions
and ambiguous variants remain auditable rows. A complete capture can contain
review/excluded rows; `capture_verified` means envelope checks passed, not that
every row qualifies to buy or supplier evidence was independently authenticated.

```powershell
.\.venv\Scripts\python.exe integrations/vip_outlet_pilot.py --capture <permitted-envelope.json> --output exports/vip-outlet/<unique-run>
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_vip_outlet_pilot.py -v
```

Exit 2 means incomplete capture; exit 0 means envelope checks passed. Invalid
JSON/shape is a process error; no live completeness claim is emitted.

## Phase 2 gate

Not started because Phase 1 live extraction/verification is incomplete.
`wholesale_matching.py` exposes deterministic matching, while
`wholesale_enrichment.py` orchestration saves eligibility/matching state and
must not simply be launched as a read-only pilot. A future adapter must use
bounded cache reads, seller/marketplace-scoped fresh New eligibility, existing
fee/profit/buy policies and explicit Keepa plan/token budgeting. Do not replace
those rules with pilot heuristics. Google Sheet publishing and credential
inspection were deferred with Phase 2. CSV export is implemented.

No UI/schema/deployment/scheduler changes. Existing unrelated MF COGS working
changes were left intact. No git commit was made while the phase is partial.
