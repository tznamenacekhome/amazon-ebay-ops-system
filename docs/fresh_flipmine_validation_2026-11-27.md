# Fresh Flipmine production validation — November 27, 2026 Pacific

## Executive summary

**Sheet2 is durably Complete.** 100 valid source rows/100 unique listing–ASIN pairs/100 listing IDs/87 ASINs; no duplicate source pairs. 44 pairs reused saved evaluations; 56 are genuinely new. The fresh export therefore is not a wholly independent100-pair test: its independent discovery cohort is56 pairs. Final mutually exclusive source outcomes: **16 evaluated,40 excluded,44 reused;0 failed/pending/invalid**.

The normal presentation contains **11 Buy List (7 Buy Now,4 conditional Best Offer)** and **16 Closest Excluded**. Six Buy List listings are genuinely new (3 Buy Now,3 Best Offer); five were already actionable and merely gain Sheet2 provenance. No purchases, bids or offers were submitted. No engine, pricing, demand, platform, quota, cache, schedule, infrastructure or deployment changes were made. Runtime remains **d818acfe76f9 / worker184 / web239**.

## Preflight and execution

Exact source: [Sheet2](https://docs.google.com/spreadsheets/d/1pRD6d11nOPo0aF19iOkfV8L9A3ywfkMSnTmPbBnwgDI/edit#gid=635185335), gid635185335;1000×24 bounded grid,100 nonblank data rows. Source SHA256 `37a97259e7d3a30d5fcda01da09a1a4b137c7baae46a376ec07bd6b47d1f843e`. Existing Sheet1 fingerprint and558 source rows were verified unchanged. Preflight found44 prior listing/pair evaluations,56 new pairs,48 cached catalog ASINs and six already-known excluded-platform pairs. Full processing resolved one additional PS1 exclusion.

At 5:40 p.m. Pacific, eBay Analytics reported Browse280/5000 used (4720 remaining) and shared Trading3300 remaining of 5000, including GetItem count960 and GetItemShipping660. Per-method Trading counts share the same remaining pool; they must not be added as separate allowances. Reset: **November 28, 12:00 a.m. Pacific /08:00UTC**. The more conservative admission ledger initially held4686 Browse and3281 Trading remaining; normal operational reserves, fair-share gates and provider priorities remained active. Expected work was existing-pair reuse plus at most56 new listing enrichments, catalog/eligibility refreshes and only stale/missing Keepa evidence.

Normal manual lease/run `cb3f46ef-3d51-45b5-9355-b72725136e5a`; durable tab `37cb56ed-1a99-45e8-b127-99e292eeea20`. Worker used immutable production image184 and the existing CLI. A read-only request-family counter wrapper initially failed to add the importer module path, before any source/provider processing; that stopped task was recovered using the **same run ID**, not a second import. Successful task `58037192ce174d62b2bac2bcfec61f21` processed approximately 5:45–5:50 p.m.; normal status/presentation completion followed at 5:51 p.m. No source reimport, reset or deployment occurred.

## Source outcomes, eligibility and identity

| Measure | Fresh export | Genuinely new56 | Reused44 |
|---|---:|---:|---:|
|Policy-confirmed eligible platform|91|52|39|
|Excluded platform|7|2|5|
|Unresolved platform|2|2|0|
|Stored identity Match|29|14|15|
|Stored identity Review|16|5|11|
|Stored identity Non-match|38|20|18|
|No persisted identity evaluation|17|17|0|
|Buy List|11|6|5|
|Closest Excluded|16|6|10|

Seven platform exclusions: PS1×1,DS×4,GameCube×2. Dreamcast/SegaCD and other excluded platforms remain prohibited, but none occur as newly identified exclusions in this export. Normal eligibility for3DS/Vita/PSP/PC/Switch/Switch2 and the other approved platforms is unchanged. Two novel pairs were platform-excluded before listing calls; another eight novel pairs were excluded before listing retrieval by existing catalog eligibility/inventory/velocity/block rules. Seven more listings were unavailable (four ended/sold and three unavailable after Browse404);39 novel pairs reached persisted identity evaluation. These17 early/unavailable rows are not matching failures.

Stored verdicts include reused historical decisions; they are not a forced regrade of44 existing pairs. Current identity parsing was also run **offline only**, on identical retained candidate/seed evidence for83 pairs (39 novel,44 reused), with network requests forbidden. Phase3A baseline8e37e5f7c68f:28 Match/15 Review/40 Non-match; current:30/15/38. All83 material hashes unchanged. Both Non-match→Match changes are previously seen pairs (Hip Hop Dance Experience and Sonic Riders); **the39 novel retained captures have no baseline-to-current identity delta**. This validates operation on new material but does not independently demonstrate a Phase3B matching-accuracy improvement. No production reevaluation or promotion resulted from this comparison.

## Conversion comparison

Denominators are unique source listing–ASIN pairs. Eligible means current centralized policy Pass using retained seed/catalog/candidate evidence; unresolved platforms are reported separately and omitted from eligible-only denominators. Original-platform composition:407 eligible/133 excluded/18 unresolved; fresh91/7/2.

| Measure | Original558 before fresh import | Fresh100 | Novel56 only |
|---|---:|---:|---:|
|Raw Buy List conversion|40/558=7.17%|11/100=11.00%|6/56=10.71%|
|Eligible-platform Buy List|40/407=9.83%|11/91=12.09%|6/52=11.54%|
|Raw Closest Excluded conversion|76/558=13.62%|16/100=16.00%|6/56=10.71%|
|Exact-pair reuse|5 source duplicate outcomes/558=0.90%|44/100=44.00%|0/56|

The actual original-tab live baseline was40/76, versus the previous dated receipt40/75; presentation can change with retained live intelligence. The later original-tab snapshot is39/75. The Buy List decrement is the verified duplicate replacement below; the one-item Closest Excluded membership change is not attributed to that replacement (Division2 disappeared from the original-tab view while remaining in the fresh-tab view under normal global ranking/source filtering). One **unreviewed** original Mighty No.9 opportunity (eBay900099910655) was automatically dismissed in favor of the higher-ranked fresh listing336916958544 under the existing duplicate policy; its historical matching evaluation is unchanged. All558 original source rows are identical and all168 linked original diagnostic hashes are unchanged.

Original stored identities:101 Match/113 Review/233 Non-match/111 without identity, compared with29/16/38/17 for Sheet2. These are mixed-history stored outcomes, not accuracy labels. Composition differs substantially: original23.84% excluded platforms versus fresh7%, and fresh44% previously evaluated pairs. Do **not** attribute uncontrolled conversion differences to matching improvements.

### Retained condition, contents and business-gate comparison

Counts below are per source pair, using persisted diagnostic evidence. They overlap and cannot be summed into an exclusion total. Missing diagnostics are not a pass. No original-cohort reevaluation was performed.

| Recorded gate | Original558 | Fresh100 |
|---|---:|---:|
|Has an identity assessment|447|83|
|Confirmed condition block|43|7|
|Condition review|6|2|
|Required-contents review|7|8|
|Primary profitability reason|40|17|
|Explicit minimum-profit failure|9|6|
|Explicit minimum-ROI failure|43|10|
|Shipping missing/not passing|136|32|
|Explicit inventory-hold failure|2|1|
|Explicit ROI-hold failure|0|1|
|Generic eligibility/inventory/velocity/block exclusion|95|8|
|Source row explicitly marked listing unavailable|22|7|

A generic pre-enrichment error does not identify which demand or eligibility rule failed; this data cannot support an exact demand-only exclusion comparison. The original cohort has not had a fresh full availability survey. Fresh novel pairs were checked by the normal provider path; reused pairs retain their existing evaluation and availability evidence under the existing reuse policy.

## Genuinely new actionable listings

Estimates are the normal saved/presented asking-price economics, not realizable-price guarantees. Best Offer entries are conditional; the suggested item offer excludes separately recorded shipping. These six are new to the shared candidate model; existing manual decisions were not reset.

| Game | eBay ID / ASIN | Type | Landed$ | Est.profit$ | ROI | Item offer$ |
|---|---|---|---:|---:|---:|---:|
|Wanted: Weapons of Fate - Xbox 360|336920176096 / B001DYXGUI|buy_now|34.99|26.35|75.30%|—|
|NBA Live 16 - PlayStation 4|128219280601 / B00ZGI8MEW|best_offer|16.80|10.39|61.80%|9.49|
|Mighty No. 9 - PlayStation 4|336916958544 / B00VZAQ2X8|best_offer|13.19|9.42|71.40%|12.53|
|Crash: Mind Over Mutant - PlayStation 2|840163291925 / B0018YDK8Q|buy_now|107.13|48.27|45.10%|—|
|Agatha Christie: Hercule Poirot - The First Cases - Nintendo Switch|940119452796 / B09CLX3K3Q|buy_now|40.15|19.29|48.00%|—|
|Nascar 09 - PlayStation 2|128134163144 / B0014487CE|best_offer|17.99|19.78|109.90%|17.09|

Five reused Buy List entries: Saints Row2,Hasbro Family Game Night,Tony Hawk’s Pro Skater5,Pac-Man and the Ghostly Adventures,and Hitman3. Their existing evaluations and lifecycle histories were reused, not independently refreshed.

### Text review of the six novel Open listings

All six were reviewed using retained text and structured condition/contents/purchase-unit evidence. **Wanted: Weapons of Fate (336920176096/B001DYXGUI) requires operator attention.** Its cosmetic-condition block says “This game is BRAND NEW and SEALED!” but also describes “light to moderate wear from use including some small stains, creases, or tears” on the case/box. The current condition evaluator records Pass. This is separate from neutral generic testing or wiped-data store boilerplate. It remains unresolved whether that cosmetic paragraph is an affirmative item disclosure or an inapplicable seller template; do not treat the Open status as resolution of that conflict. No outcome or hold was changed in this validation task.

The other five novel Open listings contain no comparable affirmative opening/use/case-damage conflict in the inspected text. NASCAR09 describes a mark and sticker residue on its shrink wrap, without explicitly claiming opening or a broken seal. NBA Live16 has sparse description text referring to photos, but the factory-sealed title/structured New condition remain the textual evidence; no photographic requirement or penalty was introduced. This review is not physical authentication.

Recommended separate condition investigation: item-scoped cosmetic disclosures versus generic retail-store templates, preserving testing neutrality, clear sealed-New positive controls, and the existing minor-wrapping review versus unacceptable-condition distinction. No condition implementation is included here.

## Closest Excluded and remaining exclusions

Closest Excluded16: profitability9,edition corroboration3,required contents2,review threshold2. This includes LEGO Dimensions Starter Pack,Wii Fit contents questions and several missing/weak shipping or economics cases. Missing shipping is not waived to make an item actionable.

Primary stored reason distribution below counts89 non-Buy-List source pairs once each. These labels are presentation summaries, not a diagnosis of matching defects; identity comparisons, condition, contents and business gates were inspected separately.

| Primary reason | Count |
|---|---:|
|game_name_conflict|32|
|profitability|17|
|Excluded by existing catalog eligibility, inventory/velocity or blocked-ASIN rules|8|
|unsupported_platform|5|
|condition_unacceptable|4|
|ListingUnavailable: Listing ended or sold|4|
|edition_not_corroborated|3|
|ListingUnavailable: Listing unavailable from eBay|3|
|historical_exact_negative|2|
|incomplete_product|2|
|Platform excluded by operator sourcing preference.|2|
|contents_not_corroborated|2|
|review_threshold|2|
|watching|2|
|dismissed|1|

Independent recorded condition results:7 blocked,76 pass,17 without a condition evaluation. Contents:8 review,73 pass,19 without a separate contents result. These overlap identity/economic blockers and must not be summed as mutually exclusive failures. Eight generic pre-enrichment exclusions do not retain a sufficiently specific reason to distinguish eligibility,inventory/velocity and blocklist causes; report that attribution gap rather than inventing a demand conclusion. Four linked historical lifecycle states remain: two Watching,one Inventory Snoozed,one Dismissed.

## Bounded sixteen-case textual investigation

Three **strong apparent false identity exclusions** also pass the historical asking-price financial checks: Yu-Gi-Oh3-card retail contents,GTAIV Complete Edition PS3GH,and Michael Jackson Move-compatible software. These are investigation findings, not permission to buy or automatic recovery. No corrective matching rule was implemented.

| Row / listing / ASIN | Classification and retained evidence | Model profit / ROI |
|---|---|---|
|2 / 327480929081 / B084RLFBHM|**genuine non-product exclusion** — Bonus stickers, not the catalog PS4 game. Good historical model economics do not make the accessory a match.|17.08 / 117.90%|
|3 / 327480929023 / B084RLFBHM|**genuine game/platform/accessory mismatch** — Dragon Quest Builders 2 Switch magnetic stickers were proposed against Sakura Wars PS4. An incidental used verb also hit condition; the independent incompatibility remains decisive.|— / —%|
|6 / 128220221094 / B00KAEIS6O|**genuine platform mismatch** — Xbox One offering against Xbox 360 ASIN. Preserve rejection, irrespective of shared Diablo title.|— / —%|
|9 / 880155694858 / B00160PA80|**genuine condition/contents exclusion** — DISC ONLY and missing tracking text are explicit; identity cleanup cannot establish acceptable sealed complete New product or known shipping.|— / —%|
|10 / 287761546181 / B00ZGRLJJS|**likely title-role normalization defect with independent blockers** — Slight tear entered core game identity. Seller says sealed with small tear in top corner. ROI34.2% fails40%; condition damage still needs its own interpretation/review before any admission. Current condition diagnostics do not independently flag this wording.|48.55 / 34.20%|
|12 / 168888753703 / B00VMB5VFK|**valid required-contents uncertainty** — LEGO Dimensions Wii U sealed does not establish the Starter Pack contents. Financial checks pass, but this is not a confirmed false purchasing exclusion.|21.80 / 148.90%|
|13 / 168887539271 / B07S1DBGMZ|**strong apparent false identity exclusion** — Trailing 3 CARDS entered core identity. Full structured Game Name/platform agree; Amazon explicitly describes the three cards included with the physical retail release, and seller says new sealed with3 exclusive cards. Model profit30.36/ROI46.7% passes. Reusable direction: catalog-corroborated included-content roles, retaining independent contents/seal checks.|30.36 / 46.70%|
|14 / 377677596461 / B00VMB5RDQ|**genuine exact-ASIN package incompatibility** — Explicit software/game only cannot establish Amazon Starter Pack. Do not strip package distinctions into an ordinary game match.|— / —%|
|17 / 377677004011 / B09GJMG6TJ|**condition/digital-content concern remains** — Seal Broke In The Front entered core identity; separate condition diagnostics currently pass. Amazon describes in-game currency/cosmetics. Retain exclusion; future title cleanup must not waive seal or physical/digital-content safeguards.|16.17 / 57.60%|
|23 / 287756338667 / B00DWXV07E|**likely licensed-brand/title-role defect with missing evidence** — New Nickelodeon entered core identity despite structured TMNT Game Name and matching Nintendo3DS platform/year. Description says sealed TMNT game. Missing shipping and edition corroboration remain; publisher metadata is not enough to authorize a generic brand-removal rule.|— / —%|
|47 / 257862955183 / B0045U01OG|**strong apparent false identity exclusion** — PS3GH and residual article the entered core comparison. Description explicitly confirms GTAIV plus Episodes, Complete Edition, Greatest Hits, PS3 and factory sealed with no tears. Model profit68.25/ROI42.6% passes. Reusable direction: independently corroborated joined platform/marketing-package token and title-role handling; retain all package evidence.|68.25 / 42.60%|
|78 / 840105871136 / B0D5T7H93L|**normalization issue plus independent collector/financial blockers** — Greek delta versus Delta and Collectors ED attribution need structured handling. Collector contents remain uncorroborated and ROI9.1% fails. No automatic release on an alias correction.|6.81 / 9.10%|
|81 / 307268313442 / B07FYN3JDL|**incomplete structured name / exact-kit uncertainty** — Nintendo LABO Toy-Con03 is compatible with the family but does not establish the exact Vehicle Kit contents. High model profit55.41/ROI308% is not proof of a full kit; do not recover through title alias alone.|55.41 / 308.00%|
|83 / 206675978496 / B0B31JPFZX|**material edition/region mismatch risk** — Amazon is 2nd Coming collectors edition; seller offers ordinary Reprobed and explicitly PAL. Model profit129.22/ROI587.4% prices an unproven special edition. Preserve exclusion.|129.22 / 587.40%|
|88 / 960141403034 / B0047ORROW|**strong apparent false identity exclusion** — Move Compatible remains in title and structured core. Exact catalog bullet explicitly describes PlayStationMove support, so compatibility is corroborated software metadata, not another game. Model profit8.13/ROI45.2% passes. Any correction must distinguish compatible software from controller/accessory-only listings.|8.13 / 45.20%|
|93 / 147649449010 / B0D4F9PJ4L|**collection-notation issue plus independent Deluxe blocker** — I-III versus I II III and Starring Lara Croft need collection-aware parsing. Amazon Deluxe Edition is not established by seller text. Preserve package/edition exclusion regardless of title equivalence.|— / —%|

## Preliminary profitability and demand audit

Of the11 presented listings,10 have zero recorded own-account90-day sales. Hitman3 has two recorded units and latest observed sale$60.93 onNovember20 Pacific. **All six novel actionable pairs have zero recorded own-account90-day sales.** This does not mean zero marketplace demand: retained Keepa rank-drop counts are positive, but rank drops are not verified New-condition unit sales or sale prices. No product has a populated monthlySold metric in the retained audit snapshots.

Only one of the six newly actionable listings has asking ROI above100%: NASCAR09,109.9%. None has estimated asking profit above$50. Across the full presented11, reused Saints Row2 is the second ROI>100% entry (407.8%) and the only profit>$50 entry ($84.53). Four of11 opportunities are conditional Best Offer; Tony Hawk5,for example,has only25.1% asking ROI and remains an offer scenario,not a threshold-passing asking-price buy.

**Highest-priority pricing concern: reused Saints Row2.** Saved target$140.08,landed$20.73,profit$84.53,ROI407.8%; no recorded own sale. Latest retained current New ask is$140.08 with one New offer and no current Buy Box,while90-day Buy Box average is$49.98 — target is2.80× that reference. Rank drops4/30days and18/90days do not substantiate a $140 realized sale. Saved evaluation pricing diagnostics contain only the old seed price,with missing Keepa corroborator values. This task preserves its current outcome and holds; the discrepancy is a priority for the separate pricing/demand audit.

Crash: Mind Over Mutant ($204.36 target,$107.13 landed) has no recorded own sale; the latest retained snapshot has one New offer,no current Buy Box and no populated Buy Box90-day average. Its stored evaluation did have a$204.36 reference; newer retained snapshots need careful source/metric attribution. Hercule Poirot ($81.33 target) similarly has no own sale and no current/average Buy Box in the latest snapshot. Wanted’s$83.77 basis is corroborated by current/average reference prices,but is still an offer-price estimate,not a completed-sale observation.

Four reused Keepa-priced opportunities retain incomplete saved corroborator fields; Hitman3 also lacks these fields but has actual own-sales support. The11 targets cannot generally be compared to recent observed completed-sale prices:10 have no retained own sale at all. Hitman’s$60.93 target equals the most recent observed own sale; no case with both comparable recent own-sale evidence and an inflated target was established. No new external price/history requests were made for this audit.

| Presented item | New/reused | Target$ | Own90d units | Latest rank drops30/90 | Latest current Buy Box$ | Latest90d Buy Box avg$ |
|---|---|---:|---:|---|---:|---:|
|128134163144 / B0014487CE|new|53.55|0|9/18|—|53.54|
|336920176096 / B001DYXGUI|new|83.77|0|4/12|83.77|84.27|
|366817233237 / B08MG5FYS6|reused|60.93|2|11/53|—|54.29|
|336911334552 / B000ZKDOV2|reused|140.08|0|4/18|—|49.98|
|377668366221 / B0019R4VF8|reused|79.99|0|9/26|—|—|
|940119452796 / B09CLX3K3Q|new|81.33|0|9/35|—|—|
|840163291925 / B0018YDK8Q|new|204.36|0|3/18|—|—|
|860162899901 / B00CSLIYU2|reused|54.91|0|9/44|60.97|55.26|
|128219280601 / B00ZGI8MEW|new|39.99|0|8/38|39.99|42.56|
|336916958544 / B00VZAQ2X8|new|34.12|0|5/19|—|—|
|198814430918 / B00WZWPOZM|reused|47.87|0|13/46|47.87|50.07|

Saved evaluation economics and latest retained snapshots are different timestamps. Concurrent normal background intelligence updates occurred during validation; both sources are retained in the JSON receipt. An old seed price or an available offer is not evidence of a realizable resale price.

## Actual API use and efficiency

| Worker request family | Attempts | Result |
|---|---:|---|
|Trading GetItem|46|46 HTTP200|
|Trading GetItemShipping|14|14 HTTP200|
|Browse listing details|5|2 HTTP200,3 HTTP404/unavailable|
|Browse searches/bulk|0|Not needed/used|
|eBay Analytics/OAuth,parent|2 /4|HTTP200|
|Amazon restrictions/catalog|52 /39|HTTP200|
|Amazon OAuth|1|HTTP200|
|Keepa product/token-status|22 /22|HTTP200|

Shared ledger confirms60 main Trading admissions and5 Browse admissions; the normal buyer-offer-history subprocess added **one GetMyeBayBuying** call and returned0 entries. It does not clear retained history,so existing declines/manual history remain available. Its OAuth request was not instrumented separately. Two preflight Analytics+OAuth pairs occurred (a quota-table column-name preflight error required a read-only retry),plus one final Analytics+OAuth pair; these are additional to worker counters. The startup-failed task made0 provider calls. Google authorization/metadata request totals and unrelated concurrent scheduled traffic are not included in marketplace worker counts.

Listing enrichment consumed65 calls for46 retrieved novel listings: **0.65 calls/source pair**,1.16/novel pair,and1.41/retrieved listing. Browse alone:0.05/source pair. Ten novel pairs were excluded before listing retrieval;44 existing exact pairs reused decisions; no listing-cache hits were recorded. Each of the46 distinct retrieved listings received one GetItem call; five Browse fallbacks provided additional evidence or unavailable confirmation,not repeated same-method listing retries.23 Trading and1 Browse preliminary exclusions were recorded. Fallbacks:2 missing buyer-shipping and3 provider failures. No429/rate-limit events or API-capacity deferrals occurred.

Counterfactual estimate only:46 ordinary Browse-only enrichments would use46 Browse calls,versus5 observed here (41 fewer,89.1% less Browse pressure). Total listing requests are65 rather than46 because Trading shipping/fallbacks cost extra calls. This is not an observed total-call reduction or a measured improvement against the original import. A complete comparable per-run request counter for the original558 lifecycle is unavailable; its multiple recovery/replay phases and early unaccounted requests prevent a defensible API-calls-per-original-row comparison.

Ending eBay Analytics reported4720 Browse and3250 Trading remaining,with the same midnight reset. Those observations lag actual counters (Browse’s reported count did not yet include the five observed requests); shared quota admission remains authoritative for safe new calls. Provider quotas/settings were not altered.

## Preservation, completion and verification limits

- All100 source rows terminal and unique; FM provenance preserved on every bound candidate. No duplicate actionable opportunities across the87 fresh ASINs (normal duplicate planner:12 eligible unreviewed opportunities across12 distinct ASINs,including opportunities outside this tab).
- Original558 source rows exactly unchanged;168 original linked matching diagnostic hashes unchanged;18 prior actions,6 existing ASIN holds and7 existing sales suppressions preserved. The single original Open→Dismissed change is the normal automatic Mighty No.9 duplicate replacement; no manual decision was reset.
- Normal evaluated→presentation→Complete workflow completed after persistence,with no pending/failed rows. Existing14 disposable PostgreSQL acceptance tests passed for leases,snapshots and duplicate/idempotent persistence. No deliberate production interruption or extra reimport was used to test recovery. The startup-only wrapper failure reused one logical run and created no duplicate source/opportunity records.
- **Legacy persisted summary limitation:** `flipmine_tab_evaluated` counts every non-null evaluation as evaluated,including23 excluded rows. Its durable summary therefore says39 evaluated,overlapping40 excluded and44 reused. The authoritative source-row counter and normal status API correctly show16+40+44=100. Complete is valid because no unresolved rows remain. No schema/code correction was made in this operational task; recommend a separately scoped summary-count correction.
- Browser rendering was not authenticated/visually verified. Actual persisted data and normal API/list builders were used. No listing photographs were downloaded,inspected or analyzed; normal image URLs remain intact.
- The production buyer-offer-history call returned0 entries,unlike the previous local replay’s580. Stored history was not cleared. This is not proof of an account-scope fault,but production history freshness/scope deserves a separate small read-only check before treating that empty response as complete evidence.

## Recommended next tasks

1. Before purchasing the newly Open Wanted listing, review the conflicting cosmetic-condition text. Separately prioritize the planned pricing/demand audit: explicit evidence lineage and as-of dates for saved versus current prices; sparse New offers versus realized sales; missing/low own-sales evidence; current Buy Box/average divergence; and conditional-offer economics. Start with Saints Row2,Crash,andHercule Poirot. Keep matching quality separate from resale-price confidence.
2. Separately scope reusable typed-title roles for catalog-corroborated included retail contents,joined platform/Greatest Hits tokens,and software compatibility wording. Regression candidates: Yu-Gi-Oh3 cards,GTAIV PS3GH,Michael Jackson Move Compatible; add software-only/accessory-only,wrong-platform,Collector/Deluxe/kit contents and seal-disclosure negative controls. No broad aliasing or automatic replay is justified by this report.
3. Correct the overlapping durable evaluated summary and improve attribution of generic pre-enrichment exclusions in a separate operational reporting change. Also verify production buyer-offer-history scope/freshness without changing credentials.

Detailed100-pair audit: `fresh_flipmine_candidates_2026-11-27.csv`. Machine-readable outcomes,pricing evidence,offline comparison and the16 investigated cases: `fresh_flipmine_validation_2026-11-27.json`. Unrelated checkout changes remain untouched; these report artifacts are left uncommitted.
