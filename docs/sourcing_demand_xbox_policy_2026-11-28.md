# Sourcing demand evidence and original Xbox policy — November 28, 2026 Pacific

## Result and deployment boundary

The original-Xbox exclusion is implemented and verified locally. The low-demand rule is **not implemented**: current evidence does not support the required distinction between New-condition sales indications and general product demand. Missing evidence has not been converted to zero sales, and no rank-drop/offer-price proxy was introduced.

Production remains runtime **d818acfe76f9**, worker **184**, web **239**, with a stable healthy web target. The patch and report are uncommitted. No deployment has occurred because the task explicitly conditions deployment on supported New-condition demand evidence. A decision was requested on deploying the independently verified Xbox exclusion alone. No import was initiated.

## Demand policy: exact requested logic and evidence limitation

The requested Boolean is strictly **rank >50,000 AND supported available evidence showing no meaningful New-condition sales indications**. A rank of25,000 or exactly50,000 must not trigger it. A rank of75,000 or250,000 cannot alone trigger it. Positive condition-specific New-sales indications would prevent this exclusion even at a high rank. Missing/stale rank or missing/stale/insufficient condition-specific evidence must remain Unknown; zero own-account sales cannot establish zero marketplace sales.

Inspected77 retained Keepa snapshots supporting84 current Closest Excluded opportunities. All77 are within the existing7-day freshness horizon used by regular seed freshness and Flipmine context.37 have rank above50,000; four have no rank.19 retain offer objects, but **zero have New-offer stock histories**, zero retain CSV history series and zero have monthlySold populated. A bounded90-day normalized-history lookup for five high-rank sample ASINs returned no points. This is an evidence-coverage limitation, not a finding that these37 products have zero New sales.

Fields and meanings reviewed:

- `sales_rank_current`: current ASIN rank, not condition-specific demand. The requested threshold would apply to the current valid rank, not an average or rank-drop count.
- `sales_rank_drops30/90/180` / raw `stats.salesRankDrops*`: general product rank changes, with30/90/180-day observation windows. They do not identify the condition of a unit sold. Existing90-day calculations remain unchanged.
- `new_price_current_cents`, `new_fba_price_current_cents`, raw New price histories, `offer_count_current` / New offer-count history: availability and asking-price observations, not unit-sale records. A changed price or offer count cannot safely become a New-unit sale count.
- `monthlySold` / `monthlySoldHistory`: Amazon product/variation purchase badges in bracketed ranges, without a condition breakdown in the documented field. Missing values are not zero.
- `offers[].condition == 1`: identifies a New offer, not a sale. `stockCSV`, `stockLimit`, `lastSeen`, `lastStockUpdate`, `offersSuccessful`, and coverage across offers would be necessary to assess inventory observations. Stock history is not guaranteed, can reflect purchase caps, and offer collection is incomplete/gapped; a stock decrease is not a documented transaction ledger. None of the inspected snapshots retains New-offer stock history anyway.

Official references: [Keepa Statistics Object](https://keepa.com/api-docs/statistics-object.html), [Product Object](https://keepa.com/api-docs/product-object.html), [Offer Object](https://keepa.com/api-docs/offer-object.html). The ingestion mapping also confirms that normalized history points are price/rank/offer-count/rating/review metrics, not New-unit sales.

No additional Keepa requests were made to manufacture this signal. Existing7-day freshness and90-day observation conventions were inspected, not changed. There is no honest supported positive/negative New-sales classifier to add across regular/Flipmine/replenishment/wholesale, so no unused threshold configuration, SQL migration or synthetic always-unknown production policy was added. Demand-rule regression execution and demand-only exclusion counts are **not applicable**, not a claim that a new demand rule passed tests or found zero eligible exclusions. Missing evidence remains governed by existing safeguards.

## Original Xbox implementation

`web/lib/sourcingPlatformPolicy.json` advances to `sourcing_platform_policy_v4`, adds canonical `Xbox` to `explicitExcludedPlatforms`, and removes it from `discOrComputerPlatforms`. Existing aliases already resolve Microsoft Xbox, Original Xbox, Original Microsoft Xbox, Xbox(Original), OG Xbox and Xbox Classic to canonical Xbox; no parser-wide alias rewrite was needed. Xbox360/One/SeriesX/SeriesS remain eligible. Titles/descriptions mentioning original Xbox history or backward compatibility do not override an otherwise explicit eligible offered platform.

Actual retained fixture: **B00008KTMX, Battlestar Galactica — Xbox**, catalog `normalized_platform=Xbox`, saved in `tests/fixtures/original_xbox_B00008KTMX_20261128.json`. There is no ASIN-specific production exception.

The existing shared consumers enforce the change at seed finalization, sourcing coverage, pre-eBay discovery, Flipmine catalog preflight, shared scoring, wholesale evaluation, normal Buy List/Closest Excluded presentation, and stale sourcing/wholesale purchasing-action guards. Identity reviews remain available and cannot waive business platform policy. No current opportunities, purchases, marketplace listings, orders, inventory, manual decisions or historical evaluations were rewritten.

## Verification and bounded shadow

- 448 Python regressions pass, including seven new original-Xbox tests covering actual catalog evidence, aliases, later Xbox generations, backward-compatibility references, contradictory offered-platform disclosure, early no-provider exclusion and wholesale early exclusion.
- 16 frontend/API test files pass, including Python/server policy parity, stale buying-action denial and wholesale stale draft-action denial.
- TypeScript noEmit and whitespace checks pass. Existing platform/condition/edition/package/profitability tests remain intact. No demand, pricing or matching algorithms were changed.
- Frozen170-opportunity shadow:84 currently presented Closest Excluded records plus86 raw status-Open records. Raw status Open is not equivalent to actionable Buy List; normal presentation currently returns0 Buy List. Only three eligibility results change;167 are unchanged. Frozen input hash is unchanged. No scoring/persistence was performed.

| Policy effect | Buy List | Closest Excluded |
|---|---:|---:|
|Before, current normal presentation|0|84|
|Original-Xbox-only model|0|81|
|Low-demand rule|Not implemented; impact not inferable|Not implemented; impact not inferable|
|Full combined rollout|Not available: demand evidence gate unmet|Not available: demand evidence gate unmet|

Xbox-only suppressed entries in the frozen model:

- **Demon Stone - Xbox** — ASIN `B00021KBKG`, opportunity `0176ac93-a250-4871-9415-147a9cf84d1d`; currently Closest Excluded, unchanged stored status `rejected`.
- **Bible Game - Xbox** — ASIN `B000A87T4M`, opportunity `4d27bef0-f848-4cd3-8e96-3d57ca2593d2`; currently Closest Excluded, unchanged stored status `rejected`.
- **SWAT: Global Strike Team** — ASIN `B001IUU9KW`, opportunity `dc18274e-d719-46df-a702-db9eec16d618`; currently Closest Excluded, unchanged stored status `rejected`.

The normal current-data builder independently reproduces0/81 under the edited local policy. This is a model/static verification result, not a deployed policy or authenticated production browser result. A before/after display census will be repeated after any authorized independent deployment. All prior non-Xbox platform eligibility results in the frozen cohort remain unchanged. Existing regressions verify unchanged eligible purchasing outcomes; no previously accepted opportunity was rescored or edited.

## Manual Flipmine workflow verification — no import started

Use **Import Flipmine** on **Sourcing / Opportunities (`/sourcing`)**, directly below the Sourcing Workspace heading and above its workspace tabs. The button posts to `/api/sourcing/flipmine` with the existing same-origin/CSRF-authenticated browser flow. Production has `CLOUD_DEPLOYMENT=true`, `LOCAL_SYNC_ENABLED=false`, configured Google credentials/sheet, and the existing ECS worker family. The latest import is Complete, so there is no active-import lock preventing the button’s normal use.

The manually started normal worker lists tabs in the configured sheet. A completed tab’s claim returns null before source processing, so existing Sheet1/Sheet2 are skipped and unprocessed tabs are discovered. Exact eBay listing-ID+ASIN pairs with saved opportunities are linked as reused provenance; their manual lifecycle/evaluation is not blindly rescored. In-tab candidate uniqueness, durable source snapshots, leases, checkpoints, shared quota admission, provider routing, cache freshness, full normal evaluation and guarded opportunity writers remain the existing mechanisms. Automatic due-checkpoint recovery reads only saved unfinished tabs; it does not discover/import new tabs.

Monitor the inline status and **Flipmine progress / history**, including per-tab completed/remaining counts, errors and Buy List/Closest Excluded results. Running status polls normally every5seconds, paused every30seconds; existing error retries apply. Complete follows evaluation and presentation persistence. The previously identified legacy durable `evaluated` counter can overlap excluded rows; the status API overlays authoritative exclusive row counts. This reporting limitation does not block a new manual import.

**Affected reference drift:** manual starts resolve the latest active worker184, and sourcing-catalog references184. Keepa-catalog-priority, which can also resume saved Flipmine work, still references182. Wholesale-email-ingestion, which performs wholesale evaluation, references167. A consistent independent Xbox release must update affected worker image/task references while preserving each schedule’s command, cadence, networking and permissions; no automatic discovery or new scheduling is required. These old references do not block starting a manual import, but a later recovery/evaluation could otherwise use older policy code.

The button was not clicked and no import, new tab discovery job, replay or marketplace mutation was initiated. Verification used deployed source/configuration, saved run state and existing regression tests. Authenticated browser rendering/click-through was not verified.

## API consumption, deployment and next step

Marketplace API calls in this task: **eBay0, Amazon0, Keepa0, GoogleSheets0; photograph requests/analysis0**. Work used bounded Supabase/AWS reads and official documentation pages. No source policy was deployed, no schedules/permissions/credentials were changed, and unrelated uncommitted reports were preserved.

The original-Xbox patch is ready for independent release if approved. The deployment condition from section4 of the request cannot be satisfied for the low-demand feature with the available condition-specific evidence. The broader profitability/demand audit remains deferred. Do not claim the requested low-demand rule is active or substitute zero rank drops, zero own sales, missing monthlySold, missing stock history or unchanged New offers for a supported New-sales absence finding.
