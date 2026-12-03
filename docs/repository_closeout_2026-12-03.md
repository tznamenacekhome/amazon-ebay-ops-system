# Repository closeout — December 3, 2026

This checkpoint documents and commits the complete reviewed working tree at the
operator's request. It includes the pending original-Xbox policy, manual buyer
OAuth preparation, the expanded support draft, the already applied catalog index
repair and retained reports/evidence from earlier tasks. **No deployment or
production operation is performed by this commit/push task.**

## Resulting behavior and release boundaries

- **Original Xbox:** shared policy v4 excludes canonical Xbox and its existing
  aliases across normal shared consumers. Xbox360, Xbox One and SeriesX/S remain
  eligible. Source-policy, early-exclusion and stale-action tests are committed.
  This change has not been deployed. The separate proposed high-rank/no-New-sales
  rule remains unimplemented because the retained evidence cannot establish
  condition-specific absence of sales. No proxy or missing-evidence-as-zero rule
  is introduced.
- **Buyer OAuth:** the helper retains the original grant, adds only its six
  allowlisted buyer reads, requires explicit operator login/consent, validates
  callback state and account/application identity, and stages a new refresh token
  separately with current-user Windows DPAPI encryption. It has no production
  credential-install operation. The support draft requests twelve read scopes
  plus Browse bulk and Feed v1/Beta access; it is unsubmitted. The helper remains
  limited to six scopes and must be updated/tested separately before an expanded
  consent flow. No authorization, entitlement, credential replacement or GraphQL
  purchase-writer cutover is claimed.
- **Catalog index:** migration20261202213030 was already operator-approved and
  applied December2 through the canonical CLI workflow. All59 shared migrations
  matched afterward. Two formerly failing exact Data API reads passed in0.170s
  and0.126s; the normal live worker's acknowledgement passed in0.096s and advanced
  from50 searched ASINs to its next50. The report records that observation, not a
  claim that the complete run exhausted quota. Migration SQL is retained unchanged.
- **Historical evidence:** the Phase2 blocked/intermediate reports are dated
  snapshots, superseded by the later [text-only release](phase2_text_only_rollout_2026-11-26.md)
  and [permanent project policy](AI_README.md). Their old photographic release
  requirements are not active instructions. Evidence files are retained without
  rewriting historical findings. The Phase3 planning artifacts do not initiate
  another implementation or replay. Fresh Flipmine and MF oversale reports remain
  findings as of their stated dates.

The latest deployment receipt in this checkout remains worker195/web246 under
runtime42fd55ea8258. This repository checkpoint does not change that runtime;
current AWS state was not reinspected for the commit/push task. Completed imports,
manual decisions, operational reserves and schedules are not changed here.

## Checks run for this checkpoint

- **36 Python tests passed:** original-Xbox7, shared platform9, Phase3B platform3
  and buyer OAuth preparation/staging17. All ran offline; encryption used dummy data.
- **Three affected API assertion files passed:** sourcing platform policy,
  blocked-ASIN actions and wholesale platform policy. The parity file checked
  **118 actual/synthetic Python-server cases**.
- **TypeScript:** `tsc --noEmit --incremental false` passed.
- Pending JSON parsed successfully. Credential-signature and structured-secret
  scans found no non-redacted credential values. No environment files, tokens,
  local session/candidate files, ignored diagnostics or temporary scripts are
  included. Diff whitespace checks passed.

Older test/deployment totals inside retained reports are historical receipts;
they are not represented as suites rerun on December3. No Docker rebuild,
production replay, provider lookup, deployment or new migration application was
needed to document and commit this checkpoint.

## Complete file inventory

| File | Included change or evidence |
|---|---|
| [catalog_checkpoint_index_repair_2026-12-02.json](../docs/catalog_checkpoint_index_repair_2026-12-02.json) | Sanitized applied-migration, query timing and live restart receipt. |
| [catalog_checkpoint_index_repair_2026-12-02.md](../docs/catalog_checkpoint_index_repair_2026-12-02.md) | Explain the timeout, approved index, ledger reconciliation and verified restart. |
| [ebay_buyer_graphql_authorization_2026-12-01.json](../docs/ebay_buyer_graphql_authorization_2026-12-01.json) | Sanitized current-grant, quota and requested-scope evidence. |
| [ebay_buyer_graphql_authorization_2026-12-01.md](../docs/ebay_buyer_graphql_authorization_2026-12-01.md) | Keyset blocker, safe staging procedure and pending read acceptance plan. |
| [ebay_buyer_graphql_support_request_2026-12-01.md](../docs/ebay_buyer_graphql_support_request_2026-12-01.md) | Unsubmitted request for twelve buyer reads, Browse bulk and Feed access. |
| [fresh_flipmine_candidates_2026-11-27.csv](../docs/fresh_flipmine_candidates_2026-11-27.csv) | Retained per-candidate fresh-export validation evidence. |
| [fresh_flipmine_validation_2026-11-27.json](../docs/fresh_flipmine_validation_2026-11-27.json) | Historical Sheet2 production validation receipt. |
| [fresh_flipmine_validation_2026-11-27.md](../docs/fresh_flipmine_validation_2026-11-27.md) | Historical Sheet2 outcomes, reused pairs and presentation findings. |
| [mf_oversale_B07D767FMV_2026-11-25.md](../docs/mf_oversale_B07D767FMV_2026-11-25.md) | Read-only diagnosis of the duplicate legacy/prefixed MF SKU stock commitment. |
| [phase2_identity_rollout_2026-11-25.md](../docs/phase2_identity_rollout_2026-11-25.md) | Historical blocked Phase2 release assessment; later text-only release supersedes its gates. |
| [phase2_identity_shadow_2026-11-25.json](../docs/phase2_identity_shadow_2026-11-25.json) | Frozen historical Phase2 shadow results and protected controls. |
| [phase2_remaining_release_review_2026-11-26.json](../docs/phase2_remaining_release_review_2026-11-26.json) | Historical intermediate condition/package release-gate evidence. |
| [phase2_remaining_release_review_2026-11-26.md](../docs/phase2_remaining_release_review_2026-11-26.md) | Historical intermediate release findings; photographic gate is superseded. |
| [phase2_saints_row_clarification_2026-11-25.json](../docs/phase2_saints_row_clarification_2026-11-25.json) | Retained testing-neutral condition and purchase-unit clarification evidence. |
| [phase2_saints_row_clarification_2026-11-25.md](../docs/phase2_saints_row_clarification_2026-11-25.md) | Historical Saints Row2 clarification and regression findings. |
| [phase3_matching_candidates_2026-11-26.csv](../docs/phase3_matching_candidates_2026-11-26.csv) | Per-candidate retained-evidence Phase3 planning inventory. |
| [phase3_matching_proposed_fixtures_2026-11-26.json](../docs/phase3_matching_proposed_fixtures_2026-11-26.json) | Proposed captured and synthetic identity-normalization controls. |
| [phase3_matching_review_2026-11-26.json](../docs/phase3_matching_review_2026-11-26.json) | Detailed historical Different Game Name reconciliation and planning evidence. |
| [phase3_matching_review_2026-11-26.md](../docs/phase3_matching_review_2026-11-26.md) | Phase3 planning findings and recovery-cohort constraints. |
| [sourcing_demand_xbox_policy_2026-11-28.json](../docs/sourcing_demand_xbox_policy_2026-11-28.json) | Original-Xbox shadow and unsupported condition-specific demand-rule evidence. |
| [sourcing_demand_xbox_policy_2026-11-28.md](../docs/sourcing_demand_xbox_policy_2026-11-28.md) | Original-Xbox implementation and low-demand evidence/deployment limitation. |
| [ebay_buyer_read_auth.py](../scripts/ebay_buyer_read_auth.py) | Manual six-scope OAuth preparation and encrypted candidate staging; no credential installer. |
| [20261202213030_mbop_sourcing_opportunities_run_seed_lookup.sql](../supabase/migrations/20261202213030_mbop_sourcing_opportunities_run_seed_lookup.sql) | Canonical migration for the already approved/applied catalog checkpoint index. |
| [original_xbox_B00008KTMX_20261128.json](../tests/fixtures/original_xbox_B00008KTMX_20261128.json) | Retained Battlestar Galactica catalog-platform fixture. |
| [test_ebay_buyer_read_auth.py](../tests/test_ebay_buyer_read_auth.py) | Seventeen consent/staging safety regressions, including dummy DPAPI encryption. |
| [test_sourcing_original_xbox_policy.py](../tests/test_sourcing_original_xbox_policy.py) | Seven original-Xbox policy and early-enrichment exclusion regressions. |
| [test_sourcing_phase3b_platforms.py](../tests/test_sourcing_phase3b_platforms.py) | Update the eligible-platform regression for the original-Xbox exclusion. |
| [test_sourcing_platform_policy.py](../tests/test_sourcing_platform_policy.py) | Verify original Xbox is excluded before provider enrichment. |
| [blockedAsins.test.mjs](../web/app/api/sourcing/blockedAsins.test.mjs) | Block stale original-Xbox purchasing actions while preserving review actions. |
| [platformPolicy.test.mjs](../web/app/api/sourcing/platformPolicy.test.mjs) | Cover original-Xbox aliases, retained fixture and later-generation parity. |
| [platformPolicy.test.mjs](../web/app/api/wholesale/platformPolicy.test.mjs) | Reject stale original-Xbox wholesale commitments; retain later generations. |
| [sourcingPlatformPolicy.json](../web/lib/sourcingPlatformPolicy.json) | Advance to v4 and explicitly exclude original Xbox; not deployed. |

This closeout document is the additional inventory file. The previously dirty
`docs/sourcing_job_degradation_review_2026-11-28.md` had only a line-ending/index
normalization difference and contributes no substantive change to this commit.
No original applied migration or other application's migration was edited.
