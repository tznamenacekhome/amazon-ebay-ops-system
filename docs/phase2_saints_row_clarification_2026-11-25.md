# Saints Row2 clarification ? November25,2026

This supersedes the Saints Row condition conclusion in the earlier Phase2 failed-gate report. **Generic testing is not a condition exclusion or review.** The previous regression requiring a condition rejection for row43 was incorrect under the clarified operator policy and is replaced.

## Actual retained result

Listing336911334552 /ASIN B000ZKDOV2 /original row43 remains a named-game Match. Condition ID1000 is Brand New. The provider item price is **$14**, matching the description's explicitly **Individually Priced: Saints Row2 ($14)** entry. The fixed-price single-game title, complete named identity and one available unit support an individual purchase, despite the seller's broader inventory/lot template. ?All tested & working? is neutral; it does not prove this offered copy was opened or used.

With the corrected shared matcher and independent safeguards, the frozen normal scorer returns **Open**: landed cost$20.73, estimated profit$57.47, ROI277.2%. These are retained shadow estimates, not current availability, a new production recommendation or realized profit. No live enrichment or production replay occurred.

## Scoped changes

- `integrations/sourcing_purchase_unit.py`: separate typed purchase-unit/price interpretation. Explicit named individual price must agree exactly with the USD provider price, full game identity and available fixed-price unit. Lot totals are never divided or allocated. Conflicting/missing prices, unresolved selections/variations, insufficient availability and unclear specific-game condition in mixed inventory require review.
- `integrations/sourcing_match_rules.py`: generic testing is absent from condition signals. Narrow seller-policy/mixed-inventory boilerplate is separated from specific disclosures; original evidence stays intact. Explicit item opening, opening to test, playing, used condition, seal loss, damage and incomplete contents remain independently checked. Mixed inventory without a specific New statement is handled as unit/condition-association review rather than treating a generic used-inventory phrase as affirmative use of this copy.
- `integrations/sourcing_decision_trace.py`: purchase-unit review has its own reason and evidence, independent of named identity and condition.
- `web/app/api/sourcing/editionPresentation.ts`: the existing near-miss gate allows purchase-unit review only with normal shipping, profit/ROI, availability, identity and hold safeguards. Compact presentation retains the persisted review reason. Ambiguous unit pricing cannot enter Buy List through this review path.
- Updated the actual Saints Row release regression and added positive/negative controls for testing-neutral sealed games, specific opened/played/used copies, bad physical condition, missing contents, named-price conflicts, variation ambiguity, mixed inventory and clearly bound individual New items. No seller/listing allowlist or stock-code exception was added.

## Verification and release status

- Combined relevant Python run: **391 tests;390 passed;1 known failure**. Saints Row and all six new purchase-unit methods pass. The remaining failure is the pre-existing Phase2 Bejeweled visible-case-cracks counterexample; it was not weakened or changed in this follow-up.
- **15 frontend/API files passed**, including actual compact Closest Excluded review with independent shipping/profit/ROI rejection. TypeScript noEmit and whitespace checks passed. No schema or database code changed, so the earlier39 disposable PostgreSQL receipt remains historical rather than being represented as a new run.
- Full frozen shadow rerun: **388 captures** (unchanged original379 plus9 synthetic platform controls). Identity102 Match/41 Review/245 Non-match;45 Open/315 rejected/23 dismissed/4 inventory-snoozed/1 watching. No identity/lifecycle changes from the preceding Phase2 shadow, all material hashes unchanged, all21 confirmed mismatches protected. Saints Row's Open outcome is now valid under the clarified criteria; its earlier unsafe label is withdrawn.
- **Overall Phase2 gate remains FAIL solely on the confirmed Bejeweled condition gap**. The separate Standard/GreatestHits packaging question remains a documented release-review concern. This follow-up does not solve or relax those independent issues.
- All changes remain **uncommitted and undeployed**. No production rows, source pairs, history, manual decisions, schedules, quotas, inventory or marketplace state changed. No purchases, bids, offers, bundle-splitting system or provider calls. Production remains the prior deployment; no fresh production count claim is made here.

Machine receipt: `docs/phase2_saints_row_clarification_2026-11-25.json`. Prior Phase2 receipts remain historical; consult this clarification for the current Saints Row gate criterion. Next step is the independent case-damage correction and complete gate rerun before any combined release/replay.
