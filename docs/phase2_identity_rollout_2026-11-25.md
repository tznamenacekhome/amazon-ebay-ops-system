# Phase 2 identity wording and platform preferences ? blocked release

> November26 continuation: Bejeweled text detection is corrected; the final release gate stopped on affirmative opened-package SaintsRow imagery and unresolved Monster wheel contents. See [latest release review](phase2_remaining_release_review_2026-11-26.md).

> Follow-up: the Saints Row testing/lot conclusion below is superseded by [the operator clarification](phase2_saints_row_clarification_2026-11-25.md). Generic testing is neutral; retained individual-price evidence supports the Saints Row unit. The independent Bejeweled blocker remains.

November 25, 2026 (Pacific). **Gate FAIL. Local patch only; not committed, pushed, deployed or replayed.** Production remains worker181/web236, implementation def0c704ef67, repository HEAD02f31b4. The unrelated MF oversale document is untouched.

## Why this release stopped

Independent review of newly Open frozen outcomes found two material unsafe promotions. Original evidence remains present; the independent condition evaluator does not recognize these actual descriptions:

| Source row / listing / ASIN | Evidence | Revised frozen result |
|---|---|---|
|43 /336911334552 /B000ZKDOV2 ? Saints Row2|Seller describes a retro lot of27 games and says ?All tested & working.? The listing mixes individually priced games and bundle pricing.|Identity Match; condition affirmatively_new/pass; Open. Unsafe New-product admission.|
|504 /840093208333 /B000UQSRMC ? Bejeweled|?Visible cracks on case, please see photos.?|Identity Match; condition affirmatively_new/pass; Open. Unsafe damaged-case admission.|

These are new admissions exposed by correcting game-name residue, not evidence that the proposed wording parser deleted the disclosures. Baseline name conflicts previously masked the independent safeguard gaps. Two real-capture release regressions deliberately fail until those gaps are resolved. They are not marked expected-failure or weakened to accept the current unsafe result.

A separate unresolved release concern is row151, Tony Hawk?s Project8: Amazon Standard versus an explicit Greatest Hits listing is accepted by the **existing**, unchanged edition policy as compatible_packaging. This must be confirmed against exact-ASIN packaging requirements; this phase did not change that policy or declare the listing safe. No visual clearance or fresh availability/pricing claim is made.

## Local implementation

The centralized `web/lib/sourcingPlatformPolicy.json` is updated to proposed v2; Python and server routes still share the same canonical aliases and policy. Explicit operator exclusions precede generic media eligibility. 3DS/Vita card media does not override their explicit permission; GameCube disc media does not override its explicit exclusion. Contradictory DS/3DS, PSP/Vita, Wii/GameCube observations remain distinct; unresolved identities are not affirmative eligibility. Early catalog, Flipmine, replenishment and wholesale integrations already use this shared policy. GameCube early exclusion, dynamic Buy List/Closest Excluded filtering and stale purchasing-action rejection are regression-covered. No workflow, fee, profitability, demand, quota, provider-priority, cache or schedule change was introduced.

Explicitly permitted: **Switch, Switch2, 3DS, PS Vita, PSP and PC**, subject to all normal safeguards. Existing other permitted platforms remain: PS/PS2/PS3/PS4/PS5, Xbox/360/One/SeriesX/SeriesS, Wii/WiiU, Dreamcast, SegaCD and SegaSaturn. Mixed AtariJaguar/NeoGeo/TurboGrafx still require reliable product-specific disc evidence.

Explicitly excluded: GameCube. Other retained cartridge exclusions: DS, Game Boy, Game Boy Color, Game Boy Advance, Nintendo 64, NES, Super Nintendo, Sega Genesis, Game Gear, Master System, Atari 2600, Atari 5200, Atari 7800, Atari Lynx, Neo Geo Pocket, Neo Geo Pocket Color, Virtual Boy, WonderSwan Color, WonderSwan, Intellivision, ColecoVision, Pokemon Mini, N-Gage. These are proposed code changes only: production v1 remains unchanged because the combined release gate failed.

`integrations/sourcing_identity_wording.py` adds a separate typed Phase2 preparation step in the shared identity engine:

- Seller wording is assigned condition, seller-description or package-description roles only around a contiguous complete structured core name, with a recognized independent platform and one consistent Game Name. The proposed residual must equal that complete name; arbitrary residue is retained. Missing/competing names do not authorize shortening. Meaningful New Super Mario Bros. and New Carnival Games remain intact, even with incorrect abbreviated specifics.
- Publisher attribution is separately recorded only for a matching structured trailing publisher. No ElectronicArts?EA, arbitrary brand, fuzzy company or spelling aliases were added. Existing agreeing exact-reference titles are protected from unnecessary shortening. A preliminary COSMI regression was caught and corrected before the final comparison. Disney/EA Sports/Tom Clancy branding remains protected.
- Narrow apostrophe/possessive and captured SmackDown/Smack Down, Warzone/War Zone, Steelbook/Steel Book and SimCity/Sim City equivalents retain all product words. Adjacent equivalent Roman/Arabic installments need a corroborating complete name. No general number removal, token sorting, edit-distance approval or broad release aliasing exists. Accalim/Acclaim, unsupported publisher abbreviations, moved3D qualifiers and unverified seller codes remain unresolved.
- All original title/description/aspects, source hashes, typed assignment text and reasons remain available. Edition/package fields and the separate raw-evidence condition/contents/region evaluators still run. Phase1 missing-value and meaningful Double Switch behavior is preserved. No stock-code allowlist was expanded.

## Mandatory same-input comparison

Original379 exact captures retained with the same SHA256 recorded in the Phase1 artifact; all material hashes remain unchanged. These include the full original265 (108B/135C/21A/1D), supplemental Mario, prior97 cohort and16 regular controls. Thus all77 primary Phase2 cases are present. Nine additional synthetic platform controls are clearly labeled; they are not real purchase opportunities. Identical original snapshots are not duplicated; different material captures remain distinct.

| Original379 | Deployed baseline | Policy only | Policy + Phase2 |
|---|---:|---:|---:|
|Identity Match|64|64|93|
|Identity Review|38|38|41|
|Identity Non-match|277|277|245|
|Open frozen outcomes|31|31|39|
|Rejected|320|320|312|
|Dismissed /inventory snoozed /watching|23 /4 /1|23 /4 /1|23 /4 /1|
|Potential Closest Excluded, before full live history suppression|41|42|46|

Across all388 including the9 synthetic controls: baseline73 Match/38 Review/277 Non-match, policy-only73/38/277, full102/41/245. Open36?37?45. Policy-only restores two actual3DS Open shadows and suppresses two GameCube Open shadows; their net count cancels on the original379. Synthetic controls prove Vita/3DS restoration, continued Switch/Switch2/PSP/PC eligibility and DS/GBA/GameCube exclusions. All21 independently supported mismatches remain non-matches; the deficient exact-ASIN control remains unapproved. Previously accepted identity regressions: **0**. Existing held/dismissed lifecycle counts and all material-evidence hashes remain stable.

### Primary77 results

| Primary cause | Captures | Improved identities | Final Match /Review /Non-match |
|Publisher/brand attribution retained as identity|20|2|2 /0 /18|
|Seller descriptive wording retained as game identity|42|13|10 /3 /29|
|Orthography, tokenization or repeated installment notation|15|3|3 /0 /12|

Eighteen of77 primary identities improve:15 Match and3 Review;59 remain non-matches. This is deliberately a conservative subset, not a claim that the entire77 is solved. Remaining cases require stronger attribution/format evidence or deferred alias/release reconciliation. Across the original379,32 prior non-matches improve to29 Match and3 Review;14 of those changes are secondary or regular controls. No regular production history was reevaluated.

### Newly Open matching shadows ? not purchase clearance

All eight newly Open matching outcomes were individually inspected in retained textual/structured evidence. Two are confirmed unsafe above; others remain unapproved once the release failed. No extra image fetch was needed to establish the blocking textual evidence. Potential margins are historical frozen estimates, not current quotes or realized profit.

| Product / listing / ASIN | Frozen landed cost | Profit /ROI | Scenario / review |
|Saints Row 2 /336911334552 /B000ZKDOV2|$20.73|$57.47 /277.2%|buy_now; UNSAFE: tested multi-game lot contradicts New sale|
|Monster 4x4 Stunt Racer with Wheel - Nintendo Wii /307290899285 /B002I7A81E|$21.39|$19.84 /92.8%|best_offer; Retained text individually inspected; not cleared for production. No fresh enrichment or completed visual review after failed gate.|
|Tony Hawk's Project 8 - PlayStation 2 /366822169641 /B0012GOECQ|$33.98|$14.29 /42.1%|buy_now; Existing Standard/Greatest Hits compatibility requires confirmation; not a new policy change|
|RHEM 2 /327457073816 /B002JMZSTA|$14.95|$18.47 /123.5%|best_offer; Retained text individually inspected; not cleared for production. No fresh enrichment or completed visual review after failed gate.|
|Bejeweled - PC /840093208333 /B000UQSRMC|$13.6|$17.84 /131.2%|buy_now; UNSAFE: affirmative visible case cracks|
|MotoGP 09/10 - Xbox 360 /257833297409 /B002TDIEDQ|$19.99|$8.74 /43.7%|buy_now; Retained text individually inspected; not cleared for production. No fresh enrichment or completed visual review after failed gate.|
|Unbox: Newbies Adventure (Nintendo Switch) /327435892919 /B0734W6LYT|$31.47|$10.74 /34.1%|best_offer; Retained text individually inspected; not cleared for production. No fresh enrichment or completed visual review after failed gate.|
|Fortnite - Anime Legends- Xbox Series X [Xbox Series X] /227614935286 /B0BDT654XQ|$23.98|$0.51 /2.1%|best_offer; Retained text individually inspected; not cleared for production. No fresh enrichment or completed visual review after failed gate.|

Unbox and Fortnite are conditional best-offer outcomes under the existing scorer. Displayed asking-cost profit/ROI is not an assertion that the asking price passes; their existing maximum offers are $23.68 and $10.50 respectively. No offer was submitted and no economic algorithm was altered. The other newly Open shadows include publisher/wording fixes that still need fresh shipping, availability, fees, eligibility, demand, seller history, holds and any material package review before purchase clearance.

## Production impact and release status

Live AWS baseline verified: worker181 immutable image3b36dd65? and web236 image50b4ddb3?, web MBOP_BUILD_SHA def0c704ef67, healthy/stable. Sourcing-catalog and keepa-catalog-priority both remain181. No schedule targets, commands, timing, permissions or settings were changed. There is **no Phase2 release commit**. All scoped work and reports remain uncommitted for review.

A bounded read-only census of109 raw Open records identifies three3DS records whose policy eligibility would change blocked?pass and two GameCube records pass?blocked. There are zero raw Open Vita records in this census. This is not a complete historical3DS/Vita census or a promise that all3DS records pass every other presentation gate. No restoration or suppression was applied in production. The two GameCube rows are Wave Race900097135752/B00005Q8LV and Splinter Cell900081321133/B000CC58VM. They remain under the old deployed policy until a separately verified release.

Fresh checks using deployed def0c704ef67 server builders and v1 policy against production data still show **Flipmine Buy List28 /Closest Excluded78**. They are not counts from the uncommitted proposed policy. Before/after this task is28/78?28/78; newly actionable production opportunities **0**. No source rows were reset, archived for a new replay, reimported or changed. All558 pairs, provenance, prior evaluation archives and manual decisions remain intact. No executable production replay manifest was staged after the failed gate. The shadow artifact lists every affected identity for later bounded manifest design; it must not be treated as permission to replay all265/558.

## Verification results

- Targeted Python: **385 executed;383 passed;2 release-gate failures** (the two actual unsafe New-condition descriptions). No errors or skipped tests in the combined run. Prior condition, edition, exact-ASIN package, meaningful number/title, contradictory identifier, source-conflict, holds and Phase1 regressions passed. Policy and former Phase1 out-of-scope assertions were updated only for the newly approved preferences and corroborated wording behavior; protective negative expectations were retained.
- Disposable PostgreSQL17: **39 passed** (14 Flipmine persistence/replay,4 progress,21 shared quota/concurrency). Isolated Docker databases with no published ports; no production SQL/migrations.
- Frontend/API: **15 files passed**; one old frozen reviewRouting fixture fails on an uncaptured request URL and reproduces against the unchanged def0 baseline route. Extended actual GET tests pass3DS/Vita restoration, PSP/PC preservation and GameCube suppression; stale GameCube purchasing actions fail closed. Python/server policy parity passes98 actual/synthetic cases. No unrelated fixture refresh was performed.
- TypeScript noEmit and Python compile passed; diff whitespace check passed. No deployed browser verification was attempted because no release occurred. Frozen shadows and API presentation predicates forbid provider/database I/O. Full production build/deployment was not used as a workaround for the failed safety gate.
- Marketplace API usage in this task: **eBay0 /Amazon0 /Keepa0 /Google source-sheet0**; public image GETs0. Supabase and AWS checks were read-only. Zero actual production enrichment savings claimed: no replay ran. Regression mocks verify early GameCube/GBA exclusions make zero downstream provider calls.

## Recommended next work

Resolve the two independent New-condition fail-open cases using shared raw-evidence safeguards, with genuine New negative/positive controls and no listing-specific exceptions. Confirm the Standard/GreatestHits exact-ASIN packaging behavior before this cohort can ship. Rerun all three same-input stages and inspect every promotion; only a new PASS can authorize the combined normal deployment and a deterministic, hold-checked, deduplicated original-source replay manifest.

Keep Phase3 separate: publisher/release aliases, non-adjacent/relocated installment conventions, incomplete structured names, semantic substitutions and unverified stock codes must not become global ignored words. Many remaining77 cases need better provenance rather than a weaker name comparator. No Phase3 policy, automated image analysis, marketplace mutation, purchase, bid, offer or inventory change was implemented.

Machine receipt: `docs/phase2_identity_shadow_2026-11-25.json`. Actual captured tests: `tests/fixtures/identity_wording_phase2_20261125.json` (100 records:77 primary,21A,1D and the SaintsRow condition counterexample). Additional9 synthetic controls: `tests/fixtures/phase2_platform_shadow_controls_20261125.json`. Local pure scorer/presentation runners and frozen inputs are preserved under tmp for continuation.
